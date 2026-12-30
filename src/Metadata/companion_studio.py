"""Small local editor over the same sources used by the companion CLI."""
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Event, Thread
from queue import Empty, Queue
import tkinter as tk
from tkinter import filedialog, ttk

from tk_ui import BG, GOLD, MUTED, RED, MessageBox as messagebox, SimpleDialog as simpledialog
from tk_ui import dark_window, highlight_json, report_view, setup

import companion_project as projects
from companion_scaffold import ID_RE
import dialog_editor


class Source:
    def __init__(self, manifest, name):
        self.manifest = manifest.resolve()
        self.path = self.manifest.parent / name
        self.original = self.path.read_bytes()
        self.text = self.original.decode("utf-8-sig")
        self.draft = self.path.with_name("." + self.path.name + ".draft")
        self.base = hashlib.sha256(self.original).hexdigest()

    def recover(self):
        if self.draft.exists():
            record = json.loads(self.draft.read_text(encoding="utf-8"))
            if record["base"] != self.base:
                raise ValueError(f"Источник изменён. Сверьте сохранённый черновик вручную — {self.draft}")
            return record["text"]

    def checkpoint(self, content):
        if content == self.text:
            self.draft.unlink(missing_ok=True)
            return
        with TemporaryDirectory(dir=self.path.parent) as tmp:
            stage = Path(tmp) / "draft"
            stage.write_text(json.dumps(dict(base=self.base, text=content), ensure_ascii=False), encoding="utf-8")
            stage.replace(self.draft)

    def save(self, content):
        if content == self.text:
            return
        self.checkpoint(content)
        with TemporaryDirectory(dir=self.manifest.parent) as tmp:
            data = json.loads(self.manifest.read_text(encoding="utf-8-sig"))
            registry = self.manifest.parent / data["registry"] if "registry" in data else None
            sync = "spec" in data and "dialog" in data and registry is not None and self.path != registry
            candidate = projects.copy_project(self.manifest, Path(tmp))
            if sync:
                registry_before = (candidate.parent / data["registry"]).read_bytes()
            stage = candidate.parent / self.path.relative_to(self.manifest.parent)
            stage.write_bytes(content.encode())
            projects.read_project(candidate, sync=sync)
            if self.path.read_bytes() != self.original:
                raise ValueError(f"Файл изменён извне. Черновик оставлен в {self.draft}")
            if sync:
                updated = candidate.parent / data["registry"]
                if updated.read_bytes() != registry.read_bytes():
                    if registry.read_bytes() != registry_before:
                        raise ValueError("Реестр изменён извне")
                    updated.replace(registry)
            stage.replace(self.path)
        self.text, self.original = content, content.encode()
        self.base = hashlib.sha256(self.original).hexdigest()
        self.draft.unlink(missing_ok=True)


class ProjectDialog(dialog_editor.Document):
    def __init__(self, manifest):
        self.project = manifest
        self.data_files = projects.read_project(manifest)["manifest"]
        super().__init__(manifest.parent / self.data_files["dialog"], manifest.parent / self.data_files["registry"])
        self.original_ids = self.registry.read_bytes()

    def validate(self, draft, save=False):
        if self.path.read_bytes() != self.original or self.registry.read_bytes() != self.original_ids:
            raise ValueError("Диалог или реестр изменён извне. Откройте проект заново.")
        with TemporaryDirectory(dir=self.project.parent) as tmp:
            path = projects.copy_sources(self.project, Path(tmp), self.data_files)
            candidate = path.parent / self.data_files["dialog"]
            content = (json.dumps(draft, ensure_ascii=False, indent=2) + "\n").encode()
            candidate.write_bytes(content)
            projects.read_project(path, sync=True)
            if save:
                if self.path.read_bytes() != self.original or self.registry.read_bytes() != self.original_ids:
                    raise ValueError("Конфликт при записи")
                # Append-only keys can safely precede the dialogue even if its replacement is interrupted.
                registry = path.parent / self.data_files["registry"]
                new_ids = registry.read_bytes()
                if new_ids != self.original_ids:
                    registry.replace(self.registry)
                    self.original_ids = new_ids
                candidate.replace(self.path)
                self.original = content
                self.saved = draft


def play_route(manifest, slot, choices, hire, cancel, progress, work):
    """Keep the owning PowerShell runner alive until the game and test profile are released."""
    import companion_build as builder
    import re
    import subprocess

    if not re.fullmatch("[0-9A-F]{64}", slot):
        raise ValueError("Нужен SHA-256 проверенной ручной копии WotR")
    if not choices or any(not re.fullmatch("[A-Za-z][A-Za-z0-9_]*", k) for k in choices + ([hire] if hire else [])):
        raise ValueError("Введите ключи ответов через пробел")
    package = builder.build(manifest, work.parent / "builds", progress=progress)
    progress("WotR · проверка ответов и перезапуск. Отмена в ближайшей безопасной точке.")
    command = ["pwsh", "-NoProfile", "-File", str(builder.REPO / "checks/CompanionRoute.ps1"),
               "-Manifest", str(manifest), "-SaveId", slot, "-Package", package["folder"],
               "-Choices", " ".join(choices), "-ReportName", work.name]
    if hire:
        command += ["-Hire", hire]
    log = work.with_suffix(".log")
    with log.open("xb") as output, subprocess.Popen(command, cwd=builder.REPO, stdout=output,
            stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW) as process:
        while process.poll() is None:
            if cancel.is_set() and work.is_dir() and not (work / "cancel").exists():
                (work / "cancel").touch(exist_ok=True)
            try:
                process.wait(timeout=0.5)
            except subprocess.TimeoutExpired:
                continue
    report = work / "result.json"
    if not report.is_file():
        raise RuntimeError(f"Нет отчёта. Проверьте завершение сеанса и журнал {log}")
    result = json.loads(report.read_text(encoding="utf-8-sig"))
    if process.returncode or result["status"] != "passed":
        label = result.get("node") or result["phase"]
        detail = result.get("reason") or result["status"]
        raise RuntimeError(f"{label} · {detail}\n{report}")
    return f"Проверены выборы и холодная загрузка · {report}"


# Keep the messages emitted by model and build code stable for CLI callers.
MESSAGES = {
    "Источник изменён. Сверьте сохранённый черновик вручную": "Source changed. Compare the saved draft manually",
    "Файл изменён извне. Черновик оставлен в": "File changed externally. Draft saved in",
    "Реестр изменён извне": "Registry changed externally",
    "Диалог или реестр изменён извне. Откройте проект заново.": "Dialogue or registry changed externally. Reopen the project.",
    "Конфликт при записи": "Write conflict",
    "Нужен SHA-256 проверенной ручной копии WotR": "Enter the SHA-256 of a verified WotR manual save copy",
    "Введите ключи ответов через пробел": "Separate answer keys with spaces",
    "WotR · проверка ответов и перезапуск. Отмена в ближайшей безопасной точке.":
        "WotR · Testing choices and restarting. Cancellation takes effect at the next safe point.",
    "Нет отчёта. Проверьте завершение сеанса и журнал": "Missing report. Check session cleanup and the log",
    "Проверены выборы и холодная загрузка": "Choices and cold load verified",
    "Проверка проекта, GUID и ссылок WotR": "Checking project, GUIDs and WotR references",
    "Сборка Release для UMM": "Building UMM mod in Release mode",
    "Упаковка ресурсов": "Packaging assets",
    "Проверка результата": "Verifying output",
    "Прогон отменён": "Test cancelled",
    "Сборка отменена": "Build cancelled",
    "Архив для UMM": "UMM archive",
    "Сначала создайте индекс WotR": "Build the WotR index first",
    "Для запуска нужны ID копии и полный путь до выхода из разговора":
        "Enter the save copy ID and all choices up to the end of the conversation",
    "Укажите ответ с действием recruit_companion": "Choose an answer with the recruit_companion action",
}


def english(message):
    for ru, en in MESSAGES.items():
        if message.startswith(ru):
            return en + message[len(ru):]
    return message


class Studio:
    def __init__(self, root):
        self.root, self.source, self.manifest = root, None, None
        self.cancel = None
        self.closing = False
        self.pending = None
        self.ui = ui = setup(root)
        root.title("Pathfinder Companion Studio")
        root.geometry(f"{min(1140, root.winfo_screenwidth()-40)}x{min(780, root.winfo_screenheight()-90)}")
        root.minsize(830, 540)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.bind("<Control-s>", lambda _: self.save())
        root.bind("<Control-o>", lambda _: self.open())
        root.bind("<Control-n>", lambda _: self.new())

        header = ui.header(root, "Студия спутников", "Companion Studio")
        self.files = ttk.Frame(header)
        for ru, en, action in (("Новый…", "New…", self.new), ("Открыть…", "Open…", self.open),
                               ("Копия…", "Make a copy…", lambda: self.new(copy=True))):
            button = ui.text(ttk.Button(self.files, command=action), ru, en)
            button.pack(side="left", padx=(10, 0))

        self.status = tk.StringVar(root)
        self.status_label = ttk.Label(root, textvariable=self.status, justify="left", padding=(14, 8),
                                      wraplength=760, style="Hint.TLabel")
        self.status_label.pack(side="bottom", fill="x")
        self.status_label.bind("<Configure>", lambda e: e.widget.configure(wraplength=max(200, e.width-32)))
        self.notify("Ctrl+N   Новый проект      Ctrl+O   Открыть проект", "Ctrl+N   New project      Ctrl+O   Open project")

        self.welcome = tk.Frame(root, bg=BG)
        self.welcome.pack(fill="both", expand=True)
        intro = tk.Frame(self.welcome, bg=BG)
        intro.place(relx=.5, rely=.45, anchor="center")
        ui.text(tk.Label(intro, bg=BG, fg=GOLD, font=("Segoe UI", 19, "bold")),
                "Спутник для WotR", "A companion for WotR").pack(anchor="w")
        ui.text(tk.Label(intro, bg=BG, fg=MUTED, justify="left", wraplength=515, font=("Segoe UI", 11)),
                "Создайте проект или откройте файл *.companion.json, чтобы настроить персонажа, "
                "написать диалоги и собрать мод.",
                "Create a project or open a *.companion.json file to edit your character, write dialogue "
                "and build the mod.").pack(anchor="w", pady=(6, 20))
        ui.text(ttk.Button(intro, command=self.open, style="Primary.TButton"),
                "Открыть проект…", "Open project…").pack(side="left", padx=(0, 8))
        ui.text(ttk.Button(intro, command=self.new), "Новый проект…", "New project…").pack(side="left")

        self.panes = tk.PanedWindow(root, bg=BG, sashwidth=6, relief="flat", borderwidth=0)
        left = ttk.Frame(self.panes)
        right = ttk.Frame(self.panes)
        self.panes.add(left, width=258, minsize=200, stretch="never")
        self.panes.add(right, minsize=470)
        self.owner = ttk.Label(left, style="Section.TLabel", padding=(13, 12), wraplength=217)
        self.owner.pack(fill="x")
        self.tree = ttk.Treeview(left, show="tree", selectmode="browse")
        self.tree.column("#0", width=226, minwidth=100)
        self.tree.bind("<<TreeviewSelect>>", self.select)
        tools = ttk.Frame(left, padding=(10, 10))
        tools.pack(side="bottom", fill="x")
        self.project_tools = []
        for ru, en, action in (("Проверить проект", "Check project", self.preview),
                               ("Маршруты диалога…", "Dialogue routes…", self.routes),
                               ("Открыть журнал WotR…", "Open WotR log…", lambda: self.preview(log=True)),
                               ("Собрать мод UMM…", "Build UMM mod…", self.build)):
            button = ui.text(ttk.Button(tools, command=action), ru, en)
            button.pack(fill="x", pady=3)
            self.project_tools.append(button)
        bar = ttk.Scrollbar(left, command=self.tree.yview)
        bar.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=bar.set)
        self.tree.pack(fill="both", expand=True)

        commands = ttk.Frame(right, padding=(12, 8))
        commands.pack(fill="x")
        self.file_label = ttk.Label(commands, style="Section.TLabel", width=1)
        self.file_label.pack(side="left", fill="x", expand=True)
        self.save_button = ui.text(ttk.Button(commands, command=self.save, style="Primary.TButton"),
                                   "Сохранить", "Save")
        self.save_button.pack(side="right")
        self.revert_button = ui.text(ttk.Button(commands, command=self.revert), "Отменить правки", "Revert")
        self.revert_button.pack(side="right", padx=6)
        self.dialog_button = ui.text(ttk.Button(commands, command=self.dialog), "Диалог…", "Dialogue…")
        self.dialog_button.pack(side="right")
        self.editor = tk.Text(right, font=("Consolas", 11), undo=True, wrap="word", padx=14, pady=10,
                              state="disabled", background=BG)
        scroll = ttk.Scrollbar(right, command=self.editor.yview)
        scroll.pack(side="right", fill="y")
        self.editor.configure(yscrollcommand=scroll.set)
        self.editor.pack(fill="both", expand=True)
        self.editor.bind("<<Modified>>", self.changed)

    def notify(self, ru, en=None, *, error=False):
        if error and en is None and ru.startswith("dialog/registry: ["):
            ru, en = dialog_editor.problem_text(ru)
        self.status_label.configure(foreground=RED if error else MUTED)
        self.status_label.ui_update = lambda: self.status.set(self.ui.tr(ru, en or english(ru)))
        self.status_label.ui_update()

    def content(self):
        return self.editor.get("1.0", "end-1c")

    def changed(self, _=None):
        if not self.editor.edit_modified():
            return
        self.editor.edit_modified(False)
        if self.pending:
            self.root.after_cancel(self.pending)
        self.pending = self.root.after(350, self.checkpoint)

    def checkpoint(self):
        self.pending = None
        if self.source:
            try:
                self.source.checkpoint(self.content())
                if self.source.path.suffix.lower() == ".json":
                    highlight_json(self.editor)
                if self.content() != self.source.text:
                    self.notify("Черновик · Ctrl+S для сохранения", "Draft · Press Ctrl+S to save")
                else:
                    self.notify("Без изменений", "No changes")
            except OSError as exc:
                self.notify(str(exc), error=True)

    def save(self):
        if self.source:
            try:
                content = self.content()
                if self.pending:
                    self.root.after_cancel(self.pending)
                    self.pending = None
                    if self.source.path.suffix.lower() == ".json":
                        highlight_json(self.editor)
                    if content == self.source.text:
                        self.source.checkpoint(content)
                self.source.save(content)
                self.notify(f"Проверено и сохранено — {self.source.path}", f"Validated and saved — {self.source.path}")
            except (ValueError, OSError) as exc:
                self.notify(str(exc), error=True)
                return False
        return True

    def leave(self):
        if self.source and self.content() != self.source.text:
            name = self.source.path.name
            choice = messagebox.askyesnocancel(self.ui.tr("Несохранённые изменения", "Unsaved changes"),
                                               self.ui.tr(f"Сохранить изменения в {name}?", f"Save changes to {name}?"),
                                               parent=self.root)
            if choice is None:
                return False
            if choice:
                return self.save()
            self.revert()
        return True

    def revert(self):
        if self.source:
            self.show(self.source.text, self.source.path != self.manifest)
            self.source.checkpoint(self.source.text)
            self.notify("Правки отменены", "Changes reverted")

    def show(self, text, editable=True):
        if self.pending:
            self.root.after_cancel(self.pending)
            self.pending = None
        for button in (self.save_button, self.revert_button):
            button.state(["!disabled" if editable else "disabled"])
        self.editor.configure(state="normal")
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", text)
        if self.source and self.source.path.suffix.lower() == ".json":
            highlight_json(self.editor)
        self.editor.edit_reset()
        self.editor.edit_modified(False)
        if not editable:
            self.editor.configure(state="disabled")

    def select(self, _=None):
        selection = self.tree.selection()
        if not selection:
            return
        name = selection[0]
        if self.source:
            old = self.source.path.relative_to(self.manifest.parent).as_posix()
            if name == old:
                return
            if not self.leave():
                self.tree.selection_set(old)
                return
        self.source = None
        try:
            src = Source(self.manifest, name)
            draft = src.recover()
            if draft is not None and messagebox.askyesno(
                    self.ui.tr("Черновик", "Draft"),
                    self.ui.tr(f"Восстановить изменения в {name}? При отказе черновик будет удалён.",
                               f"Restore changes to {name}? Choosing No will delete the draft."),
                    parent=self.root) is False:
                src.checkpoint(src.text)
                draft = None
            self.source = src
            self.show(src.text if draft is None else draft, name != self.manifest.name)
            self.file_label.configure(text=name)
            if draft is not None:
                self.notify("Восстановлен черновик", "Draft restored")
            elif name == self.manifest.name:
                self.notify("Манифест проекта · только чтение", "Project manifest · read-only")
            else:
                self.notify(str(src.path), str(src.path))
        except (ValueError, OSError, KeyError, TypeError) as exc:
            self.file_label.configure(text=name)
            self.show("", False)
            self.notify(str(exc), error=True)

    def load(self, path):
        project = projects.read_project(path)
        self.manifest, self.data = path.resolve(), project["manifest"]
        self.root.title(f'{project["owner"]} — Pathfinder Companion Studio')
        self.welcome.pack_forget()
        self.panes.pack(fill="both", expand=True, pady=(6, 0))
        self.files.pack(side="left")
        self.owner.configure(text=project["owner"])
        for button in self.project_tools:
            button.state(["!disabled" if "spec" in self.data else "disabled"])
        self.dialog_button.state(["!disabled" if "dialog" in self.data else "disabled"])
        self.source = None
        self.tree.delete(*self.tree.get_children())
        for name in [path.name, *projects.sources(self.data)]:
            self.tree.insert("", "end", iid=name, text=name)
        self.tree.selection_set(self.data.get("spec") or self.data["dialog"])

    def open(self):
        if not self.leave():
            return
        path = filedialog.askopenfilename(parent=self.root, title=self.ui.tr("Открыть проект", "Open project"),
                                          filetypes=[(self.ui.tr("Проект WotR", "WotR project"), "*.companion.json")])
        if path:
            try:
                self.load(Path(path))
            except (OSError, ValueError) as exc:
                self.notify(str(exc), error=True)

    def new(self, copy=False):
        if not self.leave() or (copy and not self.manifest):
            return
        owner = None if copy else simpledialog.askstring(
            self.ui.tr("Новый спутник", "New companion"),
            self.ui.tr("Уникальный ID мода, например MiraBeacon. Начните с латинской буквы.",
                       "Choose a unique mod ID, e.g. MiraBeacon. Start with a Latin letter."), parent=self.root)
        if not copy and not owner:
            return
        if not copy and not ID_RE.fullmatch(owner):
            self.notify("ID мода должен содержать 3–49 латинских букв, цифр или знаков _. Начните с буквы. "
                        "Зарезервированные имена устройств Windows недоступны.",
                        "Use 3–49 Latin letters, digits or underscores for the mod ID. Start with a letter. "
                        "Windows device names are reserved.", error=True)
            return
        title = (self.ui.tr("Папка копии с теми же GUID", "Copy project with the same GUIDs") if copy else
                 self.ui.tr("Имя новой папки проекта", "Name the new project folder"))
        folder = filedialog.asksaveasfilename(parent=self.root, title=title,
                                              initialfile=self.manifest.stem + "-copy" if copy else owner)
        if folder:
            try:
                self.load(projects.create(Path(folder), owner, copy_from=self.manifest if copy else None))
            except (OSError, ValueError) as exc:
                if str(exc).startswith("Destination already exists:"):
                    self.notify(f"Путь уже занят. Выберите новую папку — {folder}",
                                f"This path already exists. Choose a new folder — {folder}", error=True)
                else:
                    self.notify(str(exc), error=True)

    def dialog(self):
        if not self.manifest or "dialog" not in self.data:
            self.notify("Откройте проект с реестром и диалогом", "Open a project with a registry and dialogue")
            return
        if not self.leave():
            return
        root = self.manifest.parent
        try:
            doc = (ProjectDialog(self.manifest) if "spec" in self.data else
                   dialog_editor.Document(root / self.data["dialog"], root / self.data["registry"]))
            window = tk.Toplevel(self.root)
            original = doc.original
            dialog_editor.Editor(window, doc)
            window.grab_set()
            self.root.wait_window(window)
            if doc.original != original:
                selected = self.tree.selection()
                self.load(self.manifest)
                if selected and self.tree.exists(selected[0]):
                    self.tree.selection_set(selected)
                    self.tree.see(selected[0])
        except (OSError, ValueError) as exc:
            self.notify(str(exc), error=True)

    def preview(self, log=False):
        import companion_build as builder
        import companion_content
        if not self.manifest or "spec" not in self.data:
            self.notify("Откройте проект с персонажем", "Open a project with a character")
            return
        if not self.leave():
            return
        try:
            if not builder.INDEX.is_file():
                raise ValueError(f"Сначала создайте индекс WotR — {builder.INDEX}")
            project = projects.read_project(self.manifest, index=builder.INDEX)
            if log:
                path = filedialog.askopenfilename(parent=self.root, title=self.ui.tr("Журнал WotR", "WotR log"),
                                                  filetypes=[("Player.log", "*.log")])
                if not path:
                    return
                view = companion_content.explain(project, Path(path))
            else:
                view = companion_content.preview(self.manifest, project, builder.INDEX)
            window = tk.Toplevel(self.root)
            dark_window(window)
            title = (("Условия и события WotR", "WotR conditions and events") if log else
                     ("Ссылки и требования WotR", "WotR references and requirements"))
            self.ui.title(window, *title)
            self.ui.header(window, *title)
            if not log:
                self.ui.text(ttk.Label(window, padding=10), "Проверьте итоговый уровень в игре.",
                             "Verify the final level in the game.").pack(fill="x")
            text = report_view(window, 32)
            text.insert("1.0", json.dumps(view, ensure_ascii=False, indent=2))
            highlight_json(text)
            text.configure(state="disabled")
            self.notify("Проверено · зависимости игрока — WotR и Unity Mod Manager",
                        "Validated · Players need WotR and Unity Mod Manager")
        except (ValueError, KeyError, OSError) as exc:
            self.notify(str(exc), error=True)

    def routes(self):
        import companion_build as builder
        import companion_routes
        import companion_simulation
        from uuid import uuid4

        if self.cancel or not self.manifest or "spec" not in self.data:
            self.notify("Для проверки откройте проект спутника", "Open a companion project to test routes")
            return
        if not self.leave():
            return
        window = tk.Toplevel(self.root)
        dark_window(window)
        ui = self.ui
        title = ("Маршруты личного диалога · WotR", "Personal dialogue routes · WotR")
        ui.title(window, *title)
        ui.header(window, *title)
        window.minsize(730, 410)
        window.grab_set()
        args = ttk.Frame(window, padding=10)
        args.pack(fill="x")
        args.columnconfigure(1, weight=1)
        slot, hire, choices = (tk.StringVar(window) for _ in range(3))
        for i, (ru, en, var) in enumerate((("ID копии WotR", "WotR save copy ID", slot),
                                           ("Ответ для найма", "Recruitment answer", hire),
                                           ("Ответы после найма", "Answers after recruitment", choices))):
            ui.text(ttk.Label(args), ru, en).grid(row=i, column=0, sticky="w", padx=(0, 8))
            ttk.Entry(args, textvariable=var).grid(row=i, column=1, sticky="ew", pady=2)
        ui.text(ttk.Label(args, wraplength=700, style="Hint.TLabel"),
                "Для нового найма укажите Join. Для уже нанятого оставьте поле пустым. Ключи ответов разделите пробелом.",
                "Enter Join to recruit a companion, or leave the field empty if already recruited. "
                "Separate answer keys with spaces.").grid(row=3, columnspan=2, sticky="w", pady=5)
        actions = ttk.Frame(window, padding=6)
        actions.pack(fill="x")
        summary = ttk.Label(window, style="Section.TLabel", padding=(12, 8), wraplength=700)
        summary.pack(fill="x")
        output = report_view(window)

        def show(data):
            if data.get("mode") == "structure":
                total, found, errors = data["nodes"], data["reachable"], len(data["errors"])
                ui.text(summary, f"Достижимо узлов · {found} из {total}      Ошибок · {errors}",
                        f"Reachable nodes · {found} of {total}      Errors · {errors}")
            elif stop := data.get("firstStop"):
                ui.text(summary, f"Прогноз остановлен · строка {stop['line']}",
                        f"Simulation stopped · line {stop['line']}")
            elif data.get("mode") == "personal_dialogue":
                ui.text(summary, f"Прогноз · проверено состояний {data['states']}",
                        f"Simulation · {data['states']} states checked")
            else:
                ui.text(summary, "Проверка не выполнена", "Could not complete the check")
            output.configure(state="normal")
            output.delete("1.0", "end")
            output.insert("1.0", json.dumps(data, ensure_ascii=False, indent=2))
            highlight_json(output)
            output.configure(state="disabled")

        def check(mode):
            output.ui_update = lambda: None
            jump.configure(state="disabled")
            try:
                project = projects.read_project(self.manifest)
                graph = companion_routes.graph(project)
                if mode == "graph" or graph["errors"]:
                    show(graph)
                    if graph["errors"]:
                        jump.configure(state="normal", command=lambda: go(graph["errors"][0]["line"]))
                    return
                save = slot.get().strip().upper()
                keys = choices.get().replace(",", " ").split()
                recruit = hire.get().strip()
                result = companion_simulation.simulate(project, "new" if recruit or not save else save, keys)
                show(result)
                if result.get("firstStop"):
                    jump.configure(state="normal", command=lambda: go(result["firstStop"]["line"]))
                    return
                if mode != "play":
                    return
                if not save or not keys or not result["steps"][-1]["end"]:
                    raise ValueError("Для запуска нужны ID копии и полный путь до выхода из разговора")
                if recruit and recruit not in result["recruitment"]:
                    raise ValueError("Укажите ответ с действием recruit_companion")
                work = builder.REPO / "artifacts/marathon" / ("route-" + uuid4().hex)
                window.destroy()
                self.background(("WotR · два изолированных запуска", "WotR · Two isolated runs"), lambda manifest, cancel, progress:
                                play_route(manifest, save, keys, recruit, cancel, progress, work), work)
            except (OSError, ValueError, KeyError, RuntimeError) as exc:
                def display_error(value=str(exc)):
                    show({ui.tr("Ошибка", "Error"): ui.tr(value, english(value))})
                output.ui_update = display_error
                display_error()

        def go(line):
            window.destroy()
            self.focus_source(self.data["dialog"], line)

        for ru, en, mode in (("Структура", "Structure", "graph"), ("Прогноз", "Simulate", "forecast"),
                             ("Собрать и запустить WotR", "Build and run WotR", "play")):
            ui.text(ttk.Button(actions, command=lambda m=mode: check(m)), ru, en).pack(side="left", padx=3)
        jump = ui.text(ttk.Button(actions, state="disabled"), "К первой ошибке", "Go to first error")
        jump.pack(side="right", padx=3)
        check("graph")

    def focus_source(self, name, line):
        if name and line and self.tree.exists(name):
            self.tree.selection_set(name)
            self.select()
            if self.source and self.source.path == self.manifest.parent / name:
                self.editor.mark_set("insert", f"{line}.0")
                self.editor.see("insert")
                self.editor.focus_set()

    def build(self):
        import companion_build as builder
        if self.cancel or not self.manifest or "spec" not in self.data:
            self.notify("Для сборки откройте проект с персонажем", "Open a project with a character to build the mod")
            return
        if not self.leave():
            return
        folder = filedialog.askdirectory(parent=self.root, title=self.ui.tr(
            "Папка для сборок вне исходного проекта", "Choose an output folder outside the source project"))
        if not folder:
            return
        def build_package(path, cancel, progress):
            result = builder.build(path, Path(folder), progress=progress)
            return f"Архив для UMM — {result['archive']}"
        self.background(("Сборка для WotR · Unity Mod Manager", "Build for WotR · Unity Mod Manager"), build_package)

    def background(self, title, task, work=None):
        window = tk.Toplevel(self.root)
        dark_window(window)
        self.ui.title(window, *title)
        info = tk.StringVar(window, self.ui.tr("Подготовка…", "Preparing…"))
        ttk.Label(window, textvariable=info, padding=12, width=60, wraplength=410).pack()
        busy = ttk.Progressbar(window, mode="indeterminate")
        busy.pack(fill="x", padx=14)
        busy.start()
        queue, cancel, path = Queue(), Event(), self.manifest
        self.cancel = cancel

        def stop():
            cancel.set()
            info.set(self.ui.tr("Отмена после текущего шага…", "Cancelling after this step…"))
            stop_button.state(["disabled"])

        def progress(stage):
            if cancel.is_set():
                raise InterruptedError("Прогон отменён" if work else "Сборка отменена")
            queue.put(("stage", stage))

        def run():
            try:
                queue.put(("ok", task(path, cancel, progress)))
            except Exception as exc:
                queue.put(("error", str(exc)))

        def poll():
            try:
                kind, value = queue.get_nowait()
            except Empty:
                self.root.after(80, poll)
                return
            if kind == "stage":
                if not cancel.is_set():
                    info.set(self.ui.tr(value, english(value)))
                self.root.after(10, poll)
                return
            self.cancel = None
            busy.stop()
            window.destroy()
            self.notify(value, error=kind == "error")
            if self.closing:
                self.close()
            elif kind == "error" and not cancel.is_set():
                if work and (work / "result.json").is_file():
                    try:
                        result = json.loads((work / "result.json").read_text(encoding="utf-8-sig"))
                        self.focus_source(result.get("source"), result.get("line"))
                    except (ValueError, OSError):
                        self.notify(f"{value} · Отчёт не читается", f"{english(value)} · Cannot read report", error=True)
                messagebox.showerror(self.ui.tr(*title), self.status.get(), parent=self.root)

        stop_button = self.ui.text(ttk.Button(window, command=stop), "Отменить", "Cancel")
        stop_button.pack(pady=10)
        window.protocol("WM_DELETE_WINDOW", stop)
        window.grab_set()
        Thread(target=run).start()
        self.root.after(10, poll)

    def close(self):
        if self.cancel:
            self.closing = True
            self.cancel.set()
            return
        if self.leave():
            if self.pending:
                self.root.after_cancel(self.pending)
            self.root.destroy()


def main():
    root = tk.Tk()
    studio = Studio(root)
    if len(sys.argv) > 1:
        try:
            studio.load(Path(sys.argv[1]))
        except (OSError, ValueError) as exc:
            studio.notify(str(exc), error=True)
    root.mainloop()


if __name__ == "__main__":
    main()

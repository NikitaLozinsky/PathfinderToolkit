"""Windows release entry point. The editors keep their own processes and shared UI language."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import NamedTemporaryFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ARTIFACTS = ROOT / "artifacts"
SETTINGS = ARTIFACTS / "paths.local.json"
KEYS = {game + suffix for game in ("WOTR", "KM") for suffix in ("_PATH", "_BLUEPRINTS")}
APPS = {
    "studio": ("companion_studio", "Студия спутников", "Companion Studio"),
    "dialog": ("dialog_editor", "Редактор диалогов", "Dialog Editor"),
    "blueprints": ("viewer", "Блюпринты", "Blueprints"),
    "atlas": ("story_viewer", "Сюжетный атлас", "Story Atlas"),
}


def load_paths():
    if not SETTINGS.is_file():
        return {}
    data = json.loads(SETTINGS.read_text(encoding="utf-8"))
    if isinstance(data, dict) and isinstance(data.get("WOTR_BLUEPRINTS"), str):
        cache = Path(data["WOTR_BLUEPRINTS"])
        if cache.parent == Path("artifacts/wotr") and cache.name != "..":
            data["WOTR_BLUEPRINTS"] = str(ROOT / cache)
    if not isinstance(data, dict) or any(k not in KEYS or not isinstance(v, str) or not Path(v).is_absolute()
                                        for k, v in data.items()):
        raise ValueError(f"Invalid file / Проверьте файл {SETTINGS}")
    return data


def save_paths(paths):
    ARTIFACTS.mkdir(exist_ok=True)
    if Path(paths.get("WOTR_BLUEPRINTS", "")).parent == ARTIFACTS / "wotr":
        paths = {**paths, "WOTR_BLUEPRINTS": os.path.relpath(paths["WOTR_BLUEPRINTS"], ROOT)}
    with NamedTemporaryFile(dir=ARTIFACTS, mode="w", encoding="utf-8", delete=False) as tmp:
        json.dump(paths, tmp, ensure_ascii=False, indent=2)
    try:
        os.replace(tmp.name, SETTINGS)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def command(args):
    if not args or args[0] in ("--help", "-h"):
        print("Pathfinder Toolkit / Windows x64\n"
              "pfkit.exe <module> [arguments]\n"
              "  companion_project  companion_package  dialog_builder  modcheck\n"
              "  prepare_wotr  blueprints  story_atlas  api  discovery  companion_scaffold\n"
              "  mcp  (stdio)\n"
              "Example: pfkit.exe companion_project --help")
        return 0
    mod, *rest = args
    if mod == "mcp":
        server = ROOT / "src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll"
        return subprocess.call([ROOT / "runtime/dotnet/dotnet.exe", server,
                                "--repo", ROOT, *rest], cwd=ROOT)
    if not mod.isidentifier() or mod == "desktop" or not (HERE / (mod + Path(__file__).suffix)).is_file():
        print(f"Unknown module: {mod}. See pfkit.exe --help", file=sys.stderr)
        return 2
    sys.argv = [mod, *rest]
    runpy.run_module(mod, run_name="__main__", alter_sys=True)
    return 0


def dashboard(paths):
    import tkinter as tk
    from tkinter import filedialog, ttk
    from tk_ui import setup, MessageBox, LINE

    root = tk.Tk()
    ui = setup(root)
    root.title("Pathfinder Toolkit")
    ui.header(root, "Pathfinder Toolkit", "Pathfinder Toolkit")
    frame = ttk.Frame(root, padding=(21, 16))
    frame.pack(fill="both", expand=True)
    frame.columnconfigure((0, 1), weight=1, uniform="tools")
    parent_exe = ROOT / "Pathfinder Toolkit.exe"

    def report(error):
        MessageBox.showerror("Pathfinder Toolkit", str(error), parent=root)

    def launch(key):
        try:
            subprocess.Popen([parent_exe, key], cwd=ROOT)
        except OSError as error:
            report(error)

    def caption(row, ru, en):
        label = ttk.Label(frame, style="Section.TLabel")
        ui.text(label, ru, en).grid(row=row, column=0, columnspan=2, sticky="w", pady=(2, 9))

    caption(0, "Создание и исследование", "Create and explore")
    for i, (key, (_, ru, en)) in enumerate(APPS.items()):
        button = ttk.Button(frame, command=lambda k=key: launch(k), padding=(12, 13))
        ui.text(button, ru, en).grid(row=1 + i // 2, column=i % 2, sticky="ew", padx=(0, 6) if i % 2 == 0 else (6, 0), pady=4)
    hint = ttk.Label(frame, style="Hint.TLabel")
    ui.text(hint, "Блюпринты и Атлас открываются в браузере на этом компьютере.",
            "Blueprints and Story Atlas open in your browser on this PC.")
    hint.grid(row=3, columnspan=2, sticky="w", pady=(6, 8))
    tk.Frame(frame, bg=LINE, height=1).grid(row=4, columnspan=2, sticky="ew", pady=(6, 14))

    game = tk.StringVar(root, value="WOTR")
    caption(5, "Данные игры", "Game data")
    games = ttk.Frame(frame)
    games.grid(row=5, column=1, sticky="e")
    status = ttk.Label(frame, style="Hint.TLabel", wraplength=440)
    entries = {}
    actions = []
    busy = None

    def update():
        title = game.get()
        prepare.state(["!disabled" if title == "WOTR" and busy is None else "disabled"])
        for suffix, label in entries.items():
            label.config(text=paths.get(title + suffix) or os.environ.get(title + suffix)
                         or ui.tr("Папка не выбрана", "No folder selected"))
        if busy is None:
            found = [name for name, folder in (("Blueprints", "blueprints"), ("Atlas", "story-atlas"))
                     if (ARTIFACTS / folder / (title + ".sqlite")).is_file()]
            status.config(text=(ui.tr("Индексы на диске", "Indexes on disk") + "  ·  " + " + ".join(found))
                          if found else ui.tr("Подготовьте индексы для поиска.", "Prepare the indexes for search."))

    def choose(suffix):
        which = game.get()
        key = which + suffix
        folder = filedialog.askdirectory(parent=root, title=key, mustexist=True)
        if not folder:
            return
        try:
            path = Path(folder).resolve()
            if suffix == "_PATH":
                exe = "Wrath.exe" if which == "WOTR" else "Kingmaker.exe"
                if not (path / exe).is_file():
                    raise ValueError(ui.tr("Нужна папка с ", "Choose the folder containing ") + exe)
            else:
                if which == "WOTR" and path.name.lower() == "blueprints" and not (path / "blueprints").is_dir():
                    path = path.parent
                data = path / "blueprints" if which == "WOTR" else path
                if not data.is_dir() or not any(data.rglob("*.jbp" if which == "WOTR" else "*.json")):
                    raise ValueError(ui.tr("В дампе нет файлов ", "No dump files found for ") + which)
            save_paths({**paths, key: str(path)})
            paths[key] = os.environ[key] = str(path)
            update()
        except (OSError, ValueError) as error:
            report(error)

    for label, value in (("WotR", "WOTR"), ("Kingmaker", "KM")):
        b = ttk.Radiobutton(games, text=label, value=value, variable=game, style="Toolbutton", command=update)
        b.pack(side="left", padx=(4, 0))
        actions.append(b)
    for row, suffix, ru, en in [(6, "_PATH", "Папка игры…", "Game folder…"),
                                (7, "_BLUEPRINTS", "Дамп данных…", "Blueprint dump…")]:
        line = ttk.Frame(frame)
        line.grid(row=row, columnspan=2, sticky="ew", pady=5)
        b = ttk.Button(line, command=lambda s=suffix: choose(s), width=18)
        ui.text(b, ru, en).pack(side="left")
        actions.append(b)
        label = ttk.Label(line, wraplength=410, justify="left")
        label.pack(side="left", padx=(12, 0))
        entries[suffix] = label
    bar = ttk.Progressbar(frame)

    def build(mod):
        nonlocal busy
        which = game.get()
        if mod == "prepare_wotr":
            if not os.environ.get("WOTR_PATH"):
                report(ui.tr("Выберите папку с Wrath.exe.", "Choose the folder containing Wrath.exe."))
                return
            args = [mod, "--atlas"]
        elif not os.environ.get(which + "_BLUEPRINTS"):
            report(ui.tr("Сначала выберите дамп данных.", "Select your blueprint dump first."))
            return
        else:
            args = [mod, which, "build"]
        try:
            ARTIFACTS.mkdir(exist_ok=True)
            log = ARTIFACTS / f"{which}-{mod}.log"
            with log.open("wb") as output:
                busy = subprocess.Popen([ROOT / "pfkit.exe", *args], cwd=ROOT,
                                        stdout=output, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
        except OSError as error:
            report(error)
            return
        for b in actions:
            b.state(["disabled"])
        bar.config(mode="indeterminate")
        bar.start(12)
        status.config(text=ui.tr("Идёт индексация, дождитесь окончания…", "Indexing, please wait…"))

        def poll():
            nonlocal busy
            if busy.poll() is None:
                try:
                    with log.open("rb") as stream:
                        stream.seek(max(0, log.stat().st_size - 300))
                        last = stream.read().decode("utf-8", "replace").splitlines()
                    if last and last[-1].startswith(("WOTR ", "KM ", "story_atlas ")) and len(last[-1]) < 55:
                        status.config(text=last[-1])
                except OSError:
                    pass
                root.after(500, poll)
                return
            code = busy.returncode
            busy = None
            bar.stop()
            bar.config(mode="determinate", value=0)
            for b in actions:
                b.state(["!disabled"])
            paths.update(load_paths())
            os.environ.update(paths)
            update()
            if code:
                report(ui.tr("Ошибка индексации. Журнал", "Indexing failed. Log") + f"\n{log}")
            else:
                status.config(text=ui.tr("Индекс готов. Откройте окно заново.", "Index ready. Reopen the viewer."))
        root.after(500, poll)

    for col, mod, ru, en in [(0, "blueprints", "Индекс блюпринтов", "Build blueprint index"),
                              (1, "story_atlas", "Индекс Атласа", "Build Atlas index")]:
        b = ttk.Button(frame, command=lambda m=mod: build(m))
        ui.text(b, ru, en).grid(row=8, column=col, sticky="ew", padx=(0, 6) if not col else (6, 0), pady=(12, 7))
        actions.append(b)
    prepare = ttk.Button(frame, command=lambda: build("prepare_wotr"), style="Primary.TButton")
    ui.text(prepare, "Подготовить оба индекса из папки WotR", "Prepare both indexes from the WotR folder")
    prepare.grid(row=9, columnspan=2, sticky="ew", pady=(4, 7))
    actions.append(prepare)
    bar.grid(row=10, columnspan=2, sticky="ew", pady=(5, 9))
    status.grid(row=11, columnspan=2, sticky="w", padx=(0, 136))
    link = ttk.Button(frame, command=lambda: os.startfile(ROOT / "START.html"))
    ui.text(link, "Инструкция", "Quick start").grid(row=11, column=1, sticky="e")
    status.ui_update = update
    update()
    root.protocol("WM_DELETE_WINDOW", lambda: root.destroy() if busy is None else
                  report(ui.tr("Дождитесь окончания индексации.", "Wait for indexing to finish.")))
    root.update_idletasks()
    root.minsize(max(660, root.winfo_reqwidth()), root.winfo_reqheight())
    root.mainloop()


def main():
    args = sys.argv[1:]
    cli = args[:1] == ["--cli"]
    try:
        paths = load_paths()
        os.environ.update(paths)
        if cli:
            return command(args[1:])
        if not args:
            dashboard(paths)
        elif args[0] in APPS:
            module = APPS[args[0]][0]
            sys.argv = [module, *args[1:]]
            runpy.run_module(module, run_name="__main__")
        else:
            raise ValueError("Use studio, dialog, atlas or blueprints")
    except Exception as error:
        if cli:
            raise
        from ui_language import show_launch_error
        show_launch_error("Не удалось открыть Toolkit.", "Could not open Toolkit.", error)
        return 1


if __name__ == "__main__":
    sys.exit(main())

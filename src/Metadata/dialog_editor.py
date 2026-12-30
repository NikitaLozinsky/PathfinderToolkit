"""WotR dialogue editor. Only the validated authoring JSON is written."""
from collections import defaultdict, deque
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import tkinter as tk
from tkinter import filedialog, font as tkfont, ttk

from tk_ui import BG, ERROR, GOLD, INK, LINE, MUTED, PANEL, RED, SELECT, TEAL
from tk_ui import MessageBox as messagebox, SimpleDialog as simpledialog, setup

import dialog_builder as builder

PROJECT = Path(__file__).resolve().parents[1] / "TestCompanion"
SPEC = PROJECT / "dialogs/recruitment.dialog.json"
REGISTRY = PROJECT / "blueprint-ids.json"
CUE = builder.CUE_TARGET_KINDS
ANS = builder.ANSWER_TARGET_KINDS
PORTS = {"dialog": {"firstCues": CUE}, "answer": {"nextCues": CUE},
         "cue": {"answers": ANS, "continue": CUE}, "answers_list": {"answers": ANS},
         "check": {"success": CUE, "fail": CUE}, "flag": {}}
LABELS = {"firstCues": ("Начало", "Start"), "nextCues": ("Далее", "Next"), "answers": ("Ответы", "Answers"),
          "continue": ("Продолжение", "Continue"), "success": ("Успех", "Success"), "fail": ("Провал", "Failure")}
KINDS = {"dialog": ("Начало", "Start"), "answer": ("Ответ", "Answer"), "cue": ("Реплика", "Line"),
         "answers_list": ("Выбор", "Choice"), "check": ("Проверка", "Check"), "flag": ("Флаг", "Flag")}
RULES = {"dialog": ("conditions", "startActions", "finishActions"),
         "cue": ("conditions", "onShow", "onStop"),
         "answer": ("showConditions", "selectConditions", "onSelect"),
         "check": ("conditions",), "answers_list": ("conditions",)}
RULE_NAMES = dict(conditions=("Доступность", "Availability"), showConditions=("Видимость ответа", "Show answer"),
                  selectConditions=("Выбор ответа", "Allow selection"), startActions=("В начале", "On start"),
                  finishActions=("В конце", "On finish"), onShow=("При показе", "On display"),
                  onStop=("После реплики", "After line"), onSelect=("При выборе", "On selection"))
ERRORS = {
    "Сложность проверки должна быть целым неотрицательным числом.": "Enter a non-negative integer for the DC.",
    "Неизвестный узел": "Unknown node",
    "Узел используется": "Node is still in use",
    "Файл изменён извне. Откройте его заново.": "File changed externally. Reopen it.",
    "Диалог или реестр изменён извне. Откройте проект заново.": "Dialogue or registry changed externally. Reopen the project.",
    "Конфликт при записи": "Write conflict",
}


def targets(node, port):
    value = node.get(port, [])
    if isinstance(value, dict):
        return value["cues"]
    return [value] if isinstance(value, str) else value


def layout(doc):
    graph = {n["key"]: [t for p in PORTS[n["kind"]] for t in targets(n, p)]
             for n in doc["nodes"] if n["kind"] != "flag"}
    depth = {n["key"]: 0 for n in doc["nodes"] if n["kind"] == "dialog"}
    queue = deque(depth)
    while queue:
        key = queue.popleft()
        for target in graph[key]:
            if target not in depth:
                depth[target] = depth[key] + 1
                queue.append(target)
    # An edge belongs to a cycle exactly when its target can reach its source.
    cycles = set()
    for key in graph:
        pending, seen = list(graph[key]), set()
        while pending:
            other = pending.pop()
            if other == key:
                cycles.add(key)
                break
            if other not in seen:
                seen.add(other)
                pending.extend(graph[other])
    # Keep shared continuations below their longest forward branch.
    order, visited = [], set()
    for start in list(depth):
        stack = [(start, False)]
        while stack:
            key, done = stack.pop()
            if done:
                order.append(key)
            elif key not in visited:
                visited.add(key)
                stack.append((key, True))
                stack.extend((target, False) for target in reversed(graph[key]))
    rank = {key: i for i, key in enumerate(reversed(order))}
    for key in reversed(order):
        for target in graph[key]:
            if rank[key] < rank[target]:
                depth[target] = max(depth[target], depth[key] + 1)
    return depth, cycles, graph.keys() - depth.keys()


def issue_text(issue):
    return f"{issue['node'] or ''}  {issue['field'] or ''}  {issue['code']} — {issue['message']}"


def problem_text(text):
    # The project validator reports an array. Show the first actionable field, like the standalone editor.
    if text.startswith("dialog/registry: ["):
        try:
            text = issue_text(json.loads(text.partition(": ")[2])[0])
        except (ValueError, TypeError, KeyError, IndexError):
            return text, text
    prefix, sep, detail = text.partition(" — ")
    if prefix.endswith("BROKEN_REF"):
        return "Проверьте ссылку на узел · " + text, text
    if prefix.endswith("MISSING_LOCALIZATION"):
        return "Заполните обе версии текста · " + text, text
    return text, ERRORS.get(prefix, prefix) + sep + detail


def compile_spec(path, registry):
    manifest, source, errors = builder.validate_and_compile(path, registry, base_dir=registry.parent)
    if errors:
        raise ValueError(issue_text(errors[0]))
    return manifest, source


class Document:
    project = None
    def __init__(self, path, registry=REGISTRY):
        self.path, self.registry = path.resolve(), registry.resolve()
        self.original = self.path.read_bytes()
        compile_spec(self.path, self.registry)
        self.data = json.loads(self.original.decode("utf-8-sig"))
        self.saved = deepcopy(self.data)
        self.history = []

    def update(self, node):
        for i, old in enumerate(self.data["nodes"]):
            if old["key"] == node["key"]:
                if old == node:
                    return
                draft = deepcopy(self.data)
                draft["nodes"][i] = node
                self.validate(draft)
                self.history.append((old["key"], self.data))
                self.data = draft
                return
        raise ValueError("Неизвестный узел")

    def undo(self):
        key, self.data = self.history.pop()
        return key

    def uses(self, key):
        def refs(value):
            if isinstance(value, dict):
                return value.get("target") == key or any(refs(v) for v in value.values())
            return isinstance(value, list) and any(refs(v) for v in value)
        return [n["key"] for n in self.data["nodes"]
                if any(key in targets(n, port) for port in PORTS[n["kind"]]) or refs(n)]

    def change_nodes(self, key, new=None):
        draft = deepcopy(self.data)
        if new:
            draft["nodes"].append(new)
        else:
            used = self.uses(key)
            if used or key == self.data["dialog"]:
                raise ValueError("Узел используется — " + ", ".join(used or ["dialog"]))
            draft["nodes"] = [n for n in draft["nodes"] if n["key"] != key]
        self.validate(draft)
        self.history.append((key, self.data))
        self.data = draft

    def validate(self, draft, save=False):
        with TemporaryDirectory(dir=self.path.parent if save else None) as tmp:
            candidate = Path(tmp) / self.path.name
            content = (json.dumps(draft, ensure_ascii=False, indent=2) + "\n").encode()
            candidate.write_bytes(content)
            compile_spec(candidate, self.registry)
            if save:
                if self.path.read_bytes() != self.original:
                    raise ValueError("Файл изменён извне. Откройте его заново.")
                candidate.replace(self.path)
                self.original = content
                self.saved = deepcopy(draft)


class Editor:
    def __init__(self, root, document):
        self.root, self.doc = root, document
        self.ui = ui = setup(root)
        root.geometry(f"{min(1360, root.winfo_screenwidth()-32)}x{min(960, root.winfo_screenheight()-100)}")
        root.minsize(910, 610)
        top = ui.header(root, "Редактор диалогов", "Dialogue editor")
        for ru, en, action in (("Открыть…", "Open…", self.open), ("Отменить", "Undo", self.undo),
                               ("Сохранить", "Save", self.save)):
            if document.project and action == self.open:
                continue
            style = "Primary.TButton" if action == self.save else "TButton"
            ui.text(ttk.Button(top, command=action, style=style), ru, en).pack(side="left", padx=(8, 0))
        bar = ttk.Frame(root, padding=(14, 8))
        bar.pack(fill="x")
        ui.text(ttk.Label(bar, style="Hint.TLabel"), "Перейти к узлу", "Jump to node").pack(side="left")
        self.jump = ttk.Combobox(bar, state="readonly", width=24)
        self.jump.pack(side="left", padx=(8, 10))
        self.jump.bind("<<ComboboxSelected>>", lambda event: self.select(self.jump.get()))
        if document.project:
            self.menu = menu = ui.text(ttk.Menubutton(bar), "Узел", "Node")
            menu.pack(side="left", padx=4)
            actions = tk.Menu(menu, tearoff=False)
            menu.configure(menu=actions)
            for kind in ("cue", "answer", "dialog", "check", "flag"):
                ru, en = KINDS[kind]
                ui.item(actions, "Добавить · " + ru, "Add · " + en, command=lambda k=kind: self.add_node(k))
            actions.add_separator()
            ui.item(actions, "Удалить узел", "Delete node", command=self.remove_node)
        # Graph text and interface language are independent choices.
        self.lang = tk.StringVar(root, value=ui.lang)
        for lang in ("en", "ru"):
            ttk.Radiobutton(bar, text=lang.upper(), value=lang, variable=self.lang,
                            command=lambda: self.draw(False), style="Toolbutton").pack(side="right", padx=1)
        ui.text(ttk.Label(bar, style="Hint.TLabel"), "Текст в графе", "Graph text").pack(side="right", padx=6)
        self.status = tk.Label(root, anchor="w", padx=15, pady=8, wraplength=875, justify="left", bg=PANEL, fg=INK)
        self.status.pack(side="bottom", fill="x")
        self.status.bind("<Configure>", lambda e: e.widget.configure(wraplength=max(200, e.width-35)))
        panel = ttk.Frame(root, width=378)
        panel.pack(side="right", fill="y")
        panel.pack_propagate(False)
        ui.text(ttk.Button(panel, command=self.apply), "Применить к графу", "Apply to graph").pack(
            side="bottom", fill="x", padx=12, pady=10)
        side = tk.Canvas(panel, bg=PANEL, highlightthickness=0, width=350)
        scroll = ttk.Scrollbar(panel, command=side.yview)
        scroll.pack(side="right", fill="y")
        side.configure(yscrollcommand=scroll.set)
        side.pack(fill="both", expand=True)
        self.form = tk.Frame(side, bg=PANEL, padx=14, pady=8)
        self.form_id = side.create_window(0, 0, anchor="nw", window=self.form, width=358)
        self.form.bind("<Configure>", lambda e: side.configure(scrollregion=side.bbox("all")))
        side.bind("<Configure>", lambda e: side.itemconfigure(self.form_id, width=e.width))
        self.side = side
        self.canvas = c = tk.Canvas(root, bg=BG, highlightthickness=0)
        self.name_font = tkfont.Font(root=root, family="Segoe UI", size=10, weight="bold")
        self.body_font = tkfont.Font(root=root, family="Segoe UI", size=9)
        c.ui_update = lambda: self.draw(False)
        for orient, axis in (("vertical", "right"), ("horizontal", "bottom")):
            bar = ttk.Scrollbar(root, orient=orient, command=c.yview if axis == "right" else c.xview)
            bar.pack(side=axis, fill="y" if axis == "right" else "x")
            c.configure(**{("yscrollcommand" if axis == "right" else "xscrollcommand"): bar.set})
        c.pack(fill="both", expand=True)
        c.bind("<Configure>", lambda e: self.draw(False))
        c.bind("<Map>", lambda _: self.reveal())
        c.tag_bind("node", "<Button-1>", self.pick_node)
        c.tag_bind("node", "<Enter>", lambda _: c.configure(cursor="hand2"))
        c.tag_bind("node", "<Leave>", lambda _: c.configure(cursor=""))
        c.bind("<MouseWheel>", lambda e: c.yview_scroll(-int(e.delta/120), "units"))
        c.bind("<Shift-MouseWheel>", lambda e: c.xview_scroll(-int(e.delta/120), "units"))
        root.bind("<Control-s>", lambda e: self.save())
        root.bind("<Control-z>", lambda e: self.undo())
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.select(document.data["dialog"], initial=True)

    def add_node(self, kind):
        if not self.apply():
            return
        name = simpledialog.askstring(self.ui.tr("Новый узел", "New node"),
                                      self.ui.tr("Постоянный ключ латиницей", "Permanent key in Latin characters"),
                                      parent=self.root)
        if not name:
            return
        node = dict(key=name, kind=kind)
        if kind in ("cue", "answer"):
            node.update(text=dict(ru=name, en=name), locKey=name)
        if kind == "answer":
            node.update(expectedEffect="Завершение диалога", nextCues=[])
        if kind in ("dialog", "check"):
            cue = next(n["key"] for n in self.doc.data["nodes"] if n["kind"] == "cue")
            if kind == "dialog":
                node["firstCues"] = dict(strategy="First", cues=[cue])
            else:
                node.update(stat="SkillPerception", dc=10, success=cue, fail=cue)
        try:
            self.doc.change_nodes(self.key, node)
            self.select(name, initial=True)
        except (ValueError, OSError) as exc:
            self.problem(exc)

    def remove_node(self):
        if self.apply() and messagebox.askyesno(self.ui.tr("Удалить узел", "Delete node"),
                                                     self.key + "?", parent=self.root):
            try:
                self.doc.change_nodes(self.key)
                self.select(self.doc.data["dialog"], initial=True)
            except (ValueError, OSError) as exc:
                self.problem(exc)

    def message(self, ru, en, error=False):
        self.ui.text(self.status, ru, en)
        self.status.configure(fg=RED if error else MUTED, bg=ERROR if error else PANEL)

    def problem(self, exc):
        self.message(*problem_text(str(exc)), error=True)

    def select(self, key, initial=False):
        if not initial and self.pending() and not self.apply():
            self.jump.set(self.key)
            return
        self.jump.configure(values=[n["key"] for n in self.doc.data["nodes"]])
        self.jump.set(key)
        self.key = key
        self.node = next(n for n in self.doc.data["nodes"] if n["key"] == key)
        for child in self.form.winfo_children():
            child.destroy()
        self.side.yview_moveto(0)
        self.texts, self.ports = {}, {}

        def label(ru, en, color=INK):
            widget = tk.Label(self.form, wraplength=325, justify="left", bg=PANEL,
                              fg=color, font=("Segoe UI", 10, "bold"))
            self.ui.text(widget, ru, en).pack(anchor="w", pady=(7, 3))

        ru, en = KINDS[self.node["kind"]]
        label(f"{ru}   /   {key}", f"{en}   /   {key}", TEAL)
        if self.doc.project:
            label("Название в графе", "Graph label")
            self.alias = ttk.Entry(self.form)
            self.alias.insert(0, self.node.get("label", ""))
            self.alias.pack(fill="x")
            used = self.doc.uses(key)
            if used:
                label("Используется в", "Referenced by")
                usage = ttk.Combobox(self.form, state="readonly", values=used)
                usage.current(0)
                usage.pack(fill="x")
                usage.bind("<<ComboboxSelected>>", lambda _: self.select(usage.get()))
        for field, ru, en in (("ru", "Русский текст", "Russian text"), ("en", "Английский текст", "English text"),
                              ("expectedEffect", "Ожидаемый эффект", "Expected outcome")):
            source = self.node if field == "expectedEffect" else self.node.get("text", {})
            if field in source or (field == "expectedEffect" and self.node["kind"] == "answer"):
                label(ru, en)
                box = tk.Text(self.form, height=4, wrap="word", relief="flat", borderwidth=0,
                              padx=6, pady=4, fg=INK, font=("Segoe UI", 10))
                box.insert("1.0", source.get(field, ""))
                box.pack(fill="x")
                self.texts[field] = box
        if self.node["kind"] == "check":
            label("Проверка и сложность", "Skill check and DC")
            self.stat = ttk.Combobox(self.form, state="readonly", values=sorted(builder.ALLOWED_CHECK_STATS))
            self.stat.set(self.node["stat"])
            self.stat.pack(fill="x")
            self.dc = ttk.Entry(self.form)
            self.dc.insert(0, str(self.node["dc"]))
            self.dc.pack(fill="x")
        for port, allowed in PORTS[self.node["kind"]].items():
            label(*LABELS[port])
            options = [n["key"] for n in self.doc.data["nodes"] if n["kind"] in allowed and n["key"] != key]
            values = list(targets(self.node, port))
            if port not in ("success", "fail"):
                values.append("")
            self.ports[port] = []
            for value in values:
                combo = ttk.Combobox(self.form, values=[""] + options)
                combo.set(value)
                combo.pack(fill="x", pady=2)
                self.ports[port].append(combo)
        if any(p not in ("success", "fail") for p in self.ports):
            label("Для нового перехода выберите цель в пустой строке. Для удаления очистите цель.",
                  "Choose a target in the blank row to add a link. Clear the field to remove a link.", TEAL)
        if self.doc.project and self.node["kind"] in ("answer", "cue", "check"):
            self.once = tk.BooleanVar(self.root, value=self.node.get("showOnce", False))
            self.ui.text(ttk.Checkbutton(self.form, variable=self.once),
                         "Показать один раз", "Show only once").pack(anchor="w")
        if self.doc.project:
            for field in RULES.get(self.node["kind"], ()):
                self.rule_menu(field)
        for field in (*RULE_NAMES, "showOnce", "showOnceCurrentDialog"):
            if self.node.get(field):
                label(field, field, GOLD)
                tk.Label(self.form, text=json.dumps(self.node[field], ensure_ascii=False), anchor="w",
                         bg=PANEL, fg=MUTED, wraplength=325, justify="left").pack(fill="x")
        for child in self.form.winfo_children():
            child.bind("<MouseWheel>", self.scroll_fields)
        self.draw()
        self.reveal()

    def pick_node(self, _):
        for tag in self.canvas.gettags("current"):
            if tag.startswith("node_"):
                self.select(tag[5:])
                break

    def scroll_fields(self, event):
        if isinstance(event.widget, tk.Text) and event.widget.yview() != (0.0, 1.0):
            return
        self.side.yview_scroll(-int(event.delta/120), "units")
        return "break"

    def reveal(self):
        c = self.canvas
        if not c.winfo_ismapped():
            return
        x, y, right, bottom = c.bbox("node_" + self.key)
        width, height = map(float, c.cget("scrollregion").split()[2:])
        if y < c.canvasy(0) or bottom > c.canvasy(c.winfo_height()):
            c.yview_moveto(max(0, y-55)/height)
        if x < c.canvasx(0) or right > c.canvasx(c.winfo_width()):
            c.xview_moveto(max(0, (x+right-c.winfo_width())/2)/width)

    def rule_menu(self, field):
        button = self.ui.text(ttk.Menubutton(self.form), *RULE_NAMES[field])
        button.pack(fill="x", pady=2)
        menu = tk.Menu(button, tearoff=False)
        button.configure(menu=menu)
        current = self.node.get(field, [])
        items = current["items"] if isinstance(current, dict) else current
        condition = field.lower().endswith("conditions")
        kinds = ([("flag", "Флаг открыт", "Flag unlocked", "flag_unlocked"),
                  ("answer", "Ответ выбран", "Answer selected", "answer_selected")] if condition else
                 [("flag", "Задать флаг", "Set flag", "unlock_flag"),
                  ("flag", "Изменить на", "Change by", "increment_flag")])
        for kind, ru, en, action in kinds:
            targets = [n["key"] for n in self.doc.data["nodes"] if n["kind"] == kind]
            for negate in ([False, True] if condition else [False]):
                sub = tk.Menu(menu, tearoff=False)
                self.ui.item(menu, ("Не · " if negate else "") + ru, ("Not · " if negate else "") + en,
                             menu=sub, state="normal" if targets else "disabled")
                for key in targets:
                    sub.add_command(label=key, command=lambda k=key, a=action, neg=negate:
                                    self.change_rule(field, dict(type=a, target=k, **({"not": True} if neg else {}))))
        if field == "onSelect":
            self.ui.item(menu, "Нанять спутника", "Recruit companion", command=lambda: self.change_rule(
                field, dict(type="recruit_companion", companion="Companion", matchPlayerXpExactly=True)))
        if condition and items:
            any_of = isinstance(current, dict) and current.get("operation") == "Or"
            self.ui.item(menu, "Требовать все условия" if any_of else "Достаточно одного условия",
                         "Require all conditions" if any_of else "Require any condition",
                         command=lambda: self.change_rule(field, "And" if any_of else "Or"))
        if items:
            menu.add_separator()
            for i, item in enumerate(items):
                name = f"{i+1} · {item['type']} {item.get('target', '')}"
                self.ui.item(menu, "Удалить " + name, "Remove " + name,
                             command=lambda pos=i: self.change_rule(field, pos))

    def change_rule(self, field, change):
        try:
            node = self.draft()
            current = node.setdefault(field, [])
            items = current["items"] if isinstance(current, dict) else current
            if isinstance(change, int):
                items.pop(change)
            elif isinstance(change, str):
                if isinstance(current, list):
                    node[field] = {"items": items}
                node[field]["operation"] = change
            else:
                if change["type"] in ("unlock_flag", "increment_flag"):
                    value = simpledialog.askinteger(self.ui.tr(*RULE_NAMES[field]), change["target"], initialvalue=1,
                                                    minvalue=-2147483648, maxvalue=2147483647, parent=self.root)
                    if value is None:
                        return
                    change["value"] = value
                items.append(change)
            self.doc.update(node)
            self.select(self.key, initial=True)
            self.message("Изменения внесены в граф · сохраните проект", "Graph updated · Save your project")
        except (ValueError, OSError) as exc:
            self.problem(exc)

    def draft(self):
        node = deepcopy(self.node)
        if self.doc.project:
            if self.alias.get() or "label" in node:
                node["label"] = self.alias.get()
            if node["kind"] in ("cue", "answer", "check") and (self.once.get() or "showOnce" in node):
                node["showOnce"] = self.once.get()
        for field, box in self.texts.items():
            source = node if field == "expectedEffect" else node["text"]
            text = box.get("1.0", "end-1c")
            if text or field in source:
                source[field] = text
        if node["kind"] == "check":
            if not self.dc.get().isdecimal():
                raise ValueError("Сложность проверки должна быть целым неотрицательным числом.")
            node["dc"] = int(self.dc.get())
            node["stat"] = self.stat.get()
        for port, boxes in self.ports.items():
            values = [b.get().strip() for b in boxes if b.get().strip()]
            if values == targets(node, port):
                continue
            if port in ("success", "fail"):
                node[port] = values[0] if values else ""
            elif isinstance(node.get(port), dict):
                node[port]["cues"] = values
            else:
                node[port] = values
        return node

    def apply(self):
        try:
            node = self.draft()
            self.doc.update(node)
            self.select(self.key, initial=True)
            return True
        except (ValueError, OSError) as exc:
            self.problem(exc)
            for port, boxes in self.ports.items():
                if port in str(exc):
                    for i, box in enumerate(boxes):
                        if f"{port}[{i}]" in str(exc) or len(boxes) == 1:
                            box.configure(style="Error.TCombobox")
                            box.focus_set()
                            box.selection_range(0, "end")
                            break
            return False

    def save(self):
        if not self.apply():
            return
        try:
            if self.doc.saved != self.doc.data:
                self.doc.validate(self.doc.data, save=True)
            self.draw()
            self.message(f"Проверено и сохранено · {self.doc.path}", f"Validated and saved · {self.doc.path}")
        except (ValueError, OSError) as exc:
            self.problem(exc)

    def pending(self):
        try:
            return self.draft() != self.node
        except ValueError:
            return True

    def undo(self):
        if self.pending():
            self.select(self.key, initial=True)
        elif self.doc.history:
            self.select(self.doc.undo(), initial=True)

    def discard(self):
        return (not self.pending() and self.doc.saved == self.doc.data or
                messagebox.askyesno(self.ui.tr("Несохранённые изменения", "Unsaved changes"),
                                    self.ui.tr("Отбросить изменения?", "Discard changes?"), parent=self.root))

    def close(self):
        if self.discard():
            self.root.destroy()

    def open(self):
        path = filedialog.askopenfilename(parent=self.root, initialdir=self.doc.path.parent,
                                          title=self.ui.tr("Открыть диалог", "Open dialogue"),
                                          filetypes=[(self.ui.tr("Диалог", "Dialogue"), "*.json")])
        if path and self.discard():
            try:
                self.doc = Document(Path(path), self.doc.registry)
            except (ValueError, OSError) as exc:
                self.problem(exc)
                return
            self.select(self.doc.data["dialog"], initial=True)
            self.canvas.yview_moveto(0)
            self.canvas.xview_moveto(0)
            self.reveal()

    @staticmethod
    def fit(text, font, width):
        if font.measure(text) <= width:
            return text
        while text and font.measure(text + "…") > width:
            text = text[:-1]
        return text + "…"

    def draw(self, update_message=True):
        c = self.canvas
        c.delete("all")
        doc = self.doc.data
        dirty = self.doc.saved != doc
        self.root.title(("* " if dirty else "") + self.doc.path.name + "   ·   Pathfinder Dialog Editor")
        depth, cycles, lost = layout(doc)
        rows = defaultdict(list)
        for n in doc["nodes"]:
            rows[depth.get(n["key"], max(depth.values()) + 1)].append(n)
        line = self.body_font.metrics("linespace")
        card_w = max(212, 14 * line)
        h = 24 + line * 3 + self.name_font.metrics("linespace")
        stride = card_w + 22
        half = card_w // 2
        step = h + 40
        width = max(c.winfo_width(), stride * max(map(len, rows.values())) + 72)
        pos = {n["key"]: (width/2 + (i-(len(row)-1)/2)*stride, 18+y*step)
               for y, row in rows.items() for i, n in enumerate(row)}
        for n in doc["nodes"]:
            key = n["key"]
            x, y = pos[key]
            for port in PORTS[n["kind"]]:
                for target in targets(n, port):
                    tx, ty = pos[target]
                    active = self.key in (key, target)
                    color = TEAL if active else "#587083"
                    if ty <= y:
                        lane = 16 if x <= width/2 else width-16
                        points = (x, y+h, x, y+h+18, lane, y+h+18, lane, ty+h/2,
                                  tx+(-half if lane < tx else half), ty+h/2)
                        color = GOLD
                    elif ty - y > step:
                        lane = 32 if x < width/2 else width-32
                        points = (x, y+h, x, y+h+14, lane, y+h+14, lane, ty-12, tx, ty-12, tx, ty)
                    else:
                        points = (x, y+h, x, y+h+20, tx, ty-20, tx, ty)
                    c.create_line(*points, arrow="last", width=2 if active else 1, fill=color)
                    if port in ("success", "fail"):
                        c.create_text(tx+8, ty-11, text=self.ui.tr(*LABELS[port]), anchor="w",
                                      fill=TEAL if port == "success" else RED, font=self.body_font)
        for n in doc["nodes"]:
            key = n["key"]
            x, y = pos[key]
            color = RED if key in lost else GOLD if key in cycles else TEAL
            mark = (self.ui.tr(" · Нет пути", " · Unreachable") if key in lost else
                    self.ui.tr(" · Цикл", " · Loop") if key in cycles else "")
            tag = ("node_" + key, "node")
            left = x-half+12
            selected = key == self.key
            c.create_rectangle(x-half, y, x+half, y+h, fill=SELECT if selected else PANEL,
                               outline=TEAL if selected else LINE, width=2 if selected else 1, tags=tag)
            c.create_line(x-half+3, y+3, x-half+3, y+h-3, width=3, fill=color, tags=tag)
            c.create_text(left, y+7, anchor="nw", text=self.ui.tr(*KINDS[n["kind"]]) + mark,
                          fill=color, font=self.body_font, tags=tag)
            name = self.fit(n.get("label") or key, self.name_font, card_w-22)
            c.create_text(left, y+9+line, anchor="nw", text=name, fill=INK, font=self.name_font, tags=tag)
            text = n.get("text", {}).get(self.lang.get(), "")
            if selected and self.lang.get() in self.texts:
                text = self.texts[self.lang.get()].get("1.0", "end-1c")
            if n["kind"] == "check":
                text = f"{n['stat']}  ·  DC {n['dc']}"
            elif n["kind"] == "answers_list":
                text = self.ui.tr("Вариантов", "Choices") + f" · {len(n['answers'])}"
            elif n["kind"] == "dialog":
                text = doc["owner"]
            elif n["kind"] == "flag":
                text = self.ui.tr("Состояние диалога", "Dialogue state")
            if n.get("conditions"):
                text = "◇ " + text
            text = " ".join(text.split())
            body_y = y+h-2*line-8
            item = c.create_text(left, body_y, anchor="nw", text=text[:48] + ("…" if len(text)>48 else ""),
                                 fill=INK if selected else MUTED, font=self.body_font, width=card_w-22, tags=tag)
            if c.bbox(item)[3] > y+h:
                # The canvas wraps at word boundaries. Clip the final visible line, not the text in the editor.
                cut = c.index(item, f"@{int(left)},{int(body_y+line+1)}")
                if cut > 0:
                    rest = self.fit(text[cut:cut+48] + "…", self.body_font, card_w-28)
                    c.itemconfigure(item, text=text[:cut].rstrip() + "\n" + rest)
        c.configure(scrollregion=(0, 0, width, step*(max(rows)+1)))
        if not update_message or self.pending():
            return
        count = len(doc["nodes"])
        self.message(f"Узлов · {count}     В циклах · {len(cycles)}     Нет пути · {len(lost)}     "
                     + ("Есть несохранённые изменения" if dirty else self.doc.path.name),
                     f"Nodes · {count}     In loops · {len(cycles)}     Unreachable · {len(lost)}     "
                     + ("Unsaved changes" if dirty else self.doc.path.name))


def main():
    window = tk.Tk()
    try:
        Editor(window, Document(SPEC))
    except (ValueError, OSError) as error:
        window.withdraw()
        ui = setup(window)
        messagebox.showerror(ui.tr("Не удалось открыть диалог", "Could not open dialogue"),
                             ui.tr(*problem_text(str(error))), parent=window)
        window.destroy()
    else:
        window.mainloop()


if __name__ == "__main__":
    main()

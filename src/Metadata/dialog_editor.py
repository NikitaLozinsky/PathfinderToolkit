"""WotR dialogue editor. Only the validated authoring JSON is written."""
from collections import defaultdict, deque
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import dialog_builder as builder

PROJECT = Path(__file__).resolve().parents[1] / "TestCompanion"
SPEC = PROJECT / "dialogs/recruitment.dialog.json"
REGISTRY = PROJECT / "blueprint-ids.json"
CUE = builder.CUE_TARGET_KINDS
ANS = builder.ANSWER_TARGET_KINDS
PORTS = {"dialog": {"firstCues": CUE}, "answer": {"nextCues": CUE},
         "cue": {"answers": ANS, "continue": CUE}, "answers_list": {"answers": ANS},
         "check": {"success": CUE, "fail": CUE}, "flag": {}}
LABELS = {"firstCues": "Начало", "nextCues": "Далее", "answers": "Ответы",
          "continue": "Продолжение", "success": "Успех", "fail": "Провал"}
KINDS = {"dialog": "НАЧАЛО", "answer": "ОТВЕТ", "cue": "РЕПЛИКА",
         "answers_list": "ВЫБОР", "check": "ПРОВЕРКА", "flag": "ФЛАГ"}
INK, BG, TEAL, RED, GOLD = "#192e37", "#eff2f1", "#006c65", "#ad302b", "#965500"


def targets(node, port):
    value = node.get(port, [])
    if isinstance(value, dict):
        return value["cues"]
    return [value] if isinstance(value, str) else value


def layout(doc):
    graph = {n["key"]: [t for p in PORTS[n["kind"]] for t in targets(n, p)]
             for n in doc["nodes"] if n["kind"] != "flag"}
    depth = {doc["dialog"]: 0}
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


def compile_spec(path, registry):
    manifest, source, errors = builder.validate_and_compile(path, registry, base_dir=registry.parent)
    if errors:
        e = errors[0]
        raise ValueError(f"{e['node'] or ''}  {e['field'] or ''}  {e['code']} — {e['message']}")
    return manifest, source


class Document:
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
                self.history.append((i, old))
                self.data = draft
                return
        raise ValueError("Неизвестный узел")

    def undo(self):
        i, node = self.history.pop()
        self.data["nodes"][i] = node
        return node["key"]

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
        root.geometry(f"{min(1360, root.winfo_screenwidth()-32)}x{min(960, root.winfo_screenheight()-100)}")
        root.minsize(920, 650)
        root.configure(bg=BG)
        ttk.Style(root).configure("Error.TCombobox", foreground=RED)
        root.option_add("*Font", "{Segoe UI} 10")
        top = tk.Frame(root, bg=INK, padx=16, pady=12)
        top.pack(fill="x")
        tk.Label(top, text="WOTR   /   Диалоги", font=("Segoe UI", 15, "bold"),
                 bg=INK, fg="white").pack(side="left")
        self.jump = ttk.Combobox(top, state="readonly", width=25)
        self.jump.pack(side="left", padx=14)
        self.jump.bind("<<ComboboxSelected>>", lambda event: self.select(self.jump.get()))
        self.lang = tk.StringVar(value="ru")
        for lang in ("ru", "en"):
            ttk.Radiobutton(top, text=lang.upper(), value=lang, variable=self.lang,
                            command=self.draw, style="Toolbutton").pack(side="left", padx=5)
        for caption, action in (("Сохранить", self.save), ("Отменить", self.undo), ("Открыть…", self.open)):
            ttk.Button(top, text=caption, command=action).pack(side="right", padx=4)
        self.status = tk.Label(root, anchor="w", padx=15, pady=8, wraplength=875, justify="left")
        self.status.pack(side="bottom", fill="x")
        panel = tk.Frame(root, bg="white", width=384)
        panel.pack(side="right", fill="y")
        panel.pack_propagate(False)
        ttk.Button(panel, text="Применить к графу", command=self.apply).pack(side="bottom", fill="x", padx=15, pady=14)
        side = tk.Canvas(panel, bg="white", highlightthickness=0)
        scroll = ttk.Scrollbar(panel, command=side.yview)
        scroll.pack(side="right", fill="y")
        side.configure(yscrollcommand=scroll.set)
        side.pack(fill="both", expand=True)
        self.form = tk.Frame(side, bg="white", padx=14, pady=8)
        side.create_window(0, 0, anchor="nw", window=self.form, width=362)
        self.form.bind("<Configure>", lambda e: side.configure(scrollregion=side.bbox("all")))
        self.side = side
        self.canvas = c = tk.Canvas(root, bg=BG, highlightthickness=0)
        for orient, axis in (("vertical", "right"), ("horizontal", "bottom")):
            bar = ttk.Scrollbar(root, orient=orient, command=c.yview if axis == "right" else c.xview)
            bar.pack(side=axis, fill="y" if axis == "right" else "x")
            c.configure(**{("yscrollcommand" if axis == "right" else "xscrollcommand"): bar.set})
        c.pack(fill="both", expand=True)
        c.bind("<Configure>", lambda e: self.draw())
        c.bind("<MouseWheel>", lambda e: c.yview_scroll(-int(e.delta/120), "units"))
        c.bind("<Shift-MouseWheel>", lambda e: c.xview_scroll(-int(e.delta/120), "units"))
        root.bind("<Control-s>", lambda e: self.save())
        root.bind("<Control-z>", lambda e: self.undo())
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.select(document.data["dialog"], initial=True)

    def message(self, text, error=False):
        self.status.configure(text=text, fg=RED if error else INK, bg="#ffe5df" if error else "#d9e6e4")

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

        def label(value, color=INK):
            tk.Label(self.form, text=value, wraplength=325, justify="left", bg="white",
                     fg=color, font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(7, 3))

        label(KINDS[self.node["kind"]] + "   /   " + key, TEAL)
        for field, title in (("ru", "Русский"), ("en", "English"), ("expectedEffect", "Ожидаемый эффект")):
            source = self.node if field == "expectedEffect" else self.node.get("text", {})
            if field in source or (field == "expectedEffect" and self.node["kind"] == "answer"):
                label(title)
                box = tk.Text(self.form, height=4, wrap="word", relief="solid", borderwidth=1,
                              padx=6, pady=4, fg=INK, font=("Segoe UI", 10))
                box.insert("1.0", source.get(field, ""))
                box.pack(fill="x")
                self.texts[field] = box
        if self.node["kind"] == "check":
            label(self.node["stat"] + "  ·  Сложность")
            self.dc = ttk.Entry(self.form)
            self.dc.insert(0, str(self.node["dc"]))
            self.dc.pack(fill="x")
        for port, allowed in PORTS[self.node["kind"]].items():
            label(LABELS[port])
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
            label("Для нового перехода выберите цель в пустой строке. Для удаления очистите цель.", TEAL)
        for field in ("conditions", "startActions", "finishActions", "onShow", "onStop", "onSelect", "showOnce", "showOnceCurrentDialog"):
            if self.node.get(field):
                label(field, GOLD)
                tk.Label(self.form, text=json.dumps(self.node[field], ensure_ascii=False), anchor="w",
                         bg="white", wraplength=325, justify="left").pack(fill="x")
        self.draw()
        if not initial:
            x, y, _, _ = self.canvas.bbox("node_" + key)
            width, height = map(float, self.canvas.cget("scrollregion").split()[2:])
            if not self.canvas.canvasy(0) <= y <= self.canvas.canvasy(self.canvas.winfo_height()-90):
                self.canvas.yview_moveto(max(0, y-60)/height)
            if not self.canvas.canvasx(0) <= x <= self.canvas.canvasx(self.canvas.winfo_width()-210):
                self.canvas.xview_moveto(max(0, x-40)/width)

    def draft(self):
        node = deepcopy(self.node)
        for field, box in self.texts.items():
            source = node if field == "expectedEffect" else node["text"]
            text = box.get("1.0", "end-1c")
            if text or field in source:
                source[field] = text
        if node["kind"] == "check":
            if not self.dc.get().isdecimal():
                raise ValueError("Сложность проверки должна быть целым неотрицательным числом.")
            node["dc"] = int(self.dc.get())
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
            self.message(str(exc), True)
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
            self.message("Проверено и сохранено   ·   " + str(self.doc.path))
        except (ValueError, OSError) as exc:
            self.message(str(exc), True)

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
                messagebox.askyesno("Несохранённые изменения", "Отбросить изменения?"))

    def close(self):
        if self.discard():
            self.root.destroy()

    def open(self):
        path = filedialog.askopenfilename(initialdir=self.doc.path.parent, filetypes=[("Диалог", "*.json")])
        if path and self.discard():
            try:
                self.doc = Document(Path(path), self.doc.registry)
            except (ValueError, OSError) as exc:
                self.message(str(exc), True)
                return
            self.select(self.doc.data["dialog"], initial=True)
            self.canvas.yview_moveto(0)
            self.canvas.xview_moveto(0)

    def draw(self):
        c = self.canvas
        c.delete("all")
        doc = self.doc.data
        dirty = self.doc.saved != doc
        self.root.title(("* " if dirty else "") + self.doc.path.name + "   ·   Pathfinder Toolkit")
        depth, cycles, lost = layout(doc)
        rows = defaultdict(list)
        for n in doc["nodes"]:
            rows[depth.get(n["key"], max(depth.values()) + 1)].append(n)
        width = max(c.winfo_width(), 218 * max(map(len, rows.values())) + 72)
        pos = {n["key"]: (width/2 + (i-(len(row)-1)/2)*218, 16+y*116)
               for y, row in rows.items() for i, n in enumerate(row)}
        for n in doc["nodes"]:
            key = n["key"]
            x, y = pos[key]
            for port in PORTS[n["kind"]]:
                for target in targets(n, port):
                    tx, ty = pos[target]
                    active = self.key in (key, target)
                    color = TEAL if active else "#8a9ea4"
                    if ty <= y:
                        lane = 16 if x <= width/2 else width-16
                        points = (x, y+82, x, y+98, lane, y+98, lane, ty+41,
                                  tx+(-101 if lane < tx else 101), ty+41)
                        color = GOLD
                    elif ty - y > 116:
                        lane = 32 if x < width/2 else width-32
                        points = (x, y+82, x, y+94, lane, y+94, lane, ty-10, tx, ty-10, tx, ty)
                    else:
                        points = (x, y+82, x, y+98, tx, ty-18, tx, ty)
                    c.create_line(*points, arrow="last", width=2 if active else 1, fill=color)
                    if port in ("success", "fail"):
                        c.create_text(tx+8, ty-10, text=LABELS[port], anchor="w", fill=INK)
        for n in doc["nodes"]:
            key = n["key"]
            x, y = pos[key]
            color = RED if key in lost else GOLD if key in cycles else TEAL
            mark = " · НЕТ ПУТИ" if key in lost else " · ЦИКЛ" if key in cycles else ""
            tag = "node_" + key
            c.create_rectangle(x-100, y, x+100, y+82, fill="#ddf4ed" if key == self.key else "white",
                               outline=color, width=3 if key == self.key else 1, tags=tag)
            c.create_text(x-91, y+13, anchor="w", text=KINDS[n["kind"]] + mark, fill=color,
                          font=("Segoe UI", 8, "bold"), tags=tag)
            c.create_text(x-91, y+33, anchor="w", text=key, fill=INK, font=("Segoe UI", 10, "bold"), tags=tag)
            text = n.get("text", {}).get(self.lang.get(), "")
            if key == self.key and self.lang.get() in self.texts:
                text = self.texts[self.lang.get()].get("1.0", "end-1c")
            if n["kind"] == "check":
                text = f"{n['stat']}  ·  DC {n['dc']}"
            elif n["kind"] == "answers_list":
                text = f"Вариантов: {len(n['answers'])}"
            elif n["kind"] == "dialog":
                text = doc["owner"]
            elif n["kind"] == "flag":
                text = "Состояние диалога"
            if n.get("conditions"):
                text = "◇ " + text
            text = " ".join(text.split())
            c.create_text(x-91, y+48, anchor="nw", text=text[:38] + ("…" if len(text)>38 else ""),
                          fill=INK, font=("Segoe UI", 9), width=185, tags=tag)
            c.tag_bind(tag, "<Button-1>", lambda e, k=key: self.select(k))
        c.configure(scrollregion=(0, 0, width, 116*(max(rows)+1)))
        if self.pending():
            return
        self.message(f"{len(doc['nodes'])} узлов    /    В циклах: {len(cycles)}    /    Нет пути: {len(lost)}"
                     + ("    /    Есть несохранённые изменения" if dirty else "    /    " + self.doc.path.name))


def main():
    window = tk.Tk()
    try:
        Editor(window, Document(SPEC))
    except (ValueError, OSError) as error:
        messagebox.showerror("Не удалось открыть диалог", str(error))
        window.destroy()
    else:
        window.mainloop()


if __name__ == "__main__":
    main()

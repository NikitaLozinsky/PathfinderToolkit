"""Dark Tk chrome shared by Companion Studio and the dialogue editor."""
import re
import sys
import tkinter as tk
from tkinter import ttk

import ui_language


BG, PANEL, LINE = "#10171f", "#192530", "#344554"
INK, MUTED, TEAL, GOLD, RED = "#edf2f6", "#adbfcd", "#67c9bb", "#e1b875", "#ff9b91"
FIELD, SELECT, HOVER, ERROR = "#111d27", "#24514f", "#2b414f", "#43292e"
FONT = ("Segoe UI", 10)


def dark_window(window):
    window.configure(bg=BG)
    # Only the title bars owned by this application. Older Windows keeps its native title bar.
    if sys.platform == "win32" and sys.getwindowsversion().build >= 17763:
        import ctypes
        def paint(event):
            if event.widget is window:
                value = ctypes.c_int(1)
                hwnd = ctypes.c_void_p(int(window.frame(), 0))
                attr = 20 if sys.getwindowsversion().build >= 18985 else 19
                ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(value), ctypes.sizeof(value))
        window.bind("<Map>", paint, add=True)


def theme(root):
    root.option_add("*Menu.Font", "{Segoe UI} 10")
    root.option_add("*Listbox.Font", "{Segoe UI} 10")
    for widget in ("Menu", "Listbox", "Text"):
        for option, color in (("background", FIELD), ("foreground", INK), ("activeBackground", SELECT),
                              ("activeForeground", INK), ("selectBackground", SELECT),
                              ("selectForeground", INK), ("insertBackground", INK),
                              ("highlightBackground", LINE), ("highlightColor", TEAL)):
            root.option_add(f"*{widget}.{option}", color)
    root.option_add("*Text.relief", "flat")
    root.option_add("*Text.highlightThickness", 1)
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", font=FONT, background=PANEL, foreground=INK, fieldbackground=FIELD, troughcolor=BG,
                    bordercolor=LINE, lightcolor=LINE, darkcolor=LINE, arrowcolor=MUTED, focuscolor=TEAL,
                    selectbackground=SELECT, selectforeground=INK, insertcolor=INK)
    style.configure("Heading.TLabel", font=("Segoe UI", 14, "bold"))
    style.configure("Section.TLabel", font=("Segoe UI", 10, "bold"), foreground=TEAL)
    style.configure("Hint.TLabel", foreground=MUTED)
    style.configure("Horizontal.TProgressbar", background=TEAL, lightcolor=TEAL, darkcolor=TEAL, troughcolor=BG)
    for name in ("TButton", "TMenubutton", "Toolbutton"):
        style.configure(name, background="#233542", padding=(10, 6), relief="flat", borderwidth=1)
        style.map(name, foreground=[("disabled", "#8398a7"), ("selected", BG)],
                  background=[("disabled", PANEL), ("selected", TEAL), ("pressed", SELECT), ("active", HOVER)],
                  bordercolor=[("focus", TEAL), ("active", MUTED)])
    style.configure("Toolbutton", padding=(8, 5), font=("Segoe UI", 9, "bold"))
    style.configure("Primary.TButton", foreground=BG, background=GOLD, bordercolor=GOLD,
                    darkcolor=GOLD, lightcolor=GOLD, font=("Segoe UI", 10, "bold"), focuscolor=BG)
    style.map("Primary.TButton", background=[("disabled", LINE), ("pressed", "#c89b57"), ("active", "#f6d596")],
              bordercolor=[("disabled", LINE), ("focus", INK)])
    style.configure("TCheckbutton", indicatorbackground=FIELD, padding=4)
    style.map("TCheckbutton", background=[("active", HOVER)], indicatorbackground=[("selected", TEAL)])
    for name in ("TEntry", "TCombobox"):
        style.configure(name, padding=5)
        style.map(name, foreground=[("readonly", INK)], fieldbackground=[("readonly", FIELD)],
                  bordercolor=[("focus", TEAL)], background=[("active", HOVER), ("readonly", PANEL)],
                  selectbackground=[("readonly", SELECT)], selectforeground=[("readonly", INK)])
    style.configure("Error.TCombobox", foreground=RED, fieldbackground=ERROR)
    style.map("Error.TCombobox", bordercolor=[("focus", RED)])
    style.configure("Treeview", rowheight=31, background=PANEL, fieldbackground=PANEL, borderwidth=0)
    style.map("Treeview", background=[("selected", SELECT)], foreground=[("selected", INK)])
    for axis in ("Vertical", "Horizontal"):
        name = axis + ".TScrollbar"
        style.configure(name, background=LINE, arrowsize=13)
        style.map(name, background=[("active", "#536c7c"), ("pressed", TEAL)])


class UI:
    """Refresh captions in place. Rebuilding forms would discard drafts and undo state."""
    def __init__(self, root):
        self.root = root
        self.lang = ui_language.get_locale()
        self.selected = tk.StringVar(root, value=self.lang)
        theme(root)

    def tr(self, ru, en):
        return en if self.lang == "en" else ru

    def text(self, widget, ru, en):
        widget.ui_text = (ru, en)
        widget.configure(text=self.tr(ru, en))
        return widget

    def title(self, window, ru, en):
        window.ui_title = (ru, en)
        window.title(self.tr(ru, en))

    def item(self, target, ru, en, **options):
        add = target.add_cascade if "menu" in options else target.add_command
        add(label=self.tr(ru, en), **options)
        if not hasattr(target, "ui_items"):
            target.ui_items = {}
        target.ui_items[target.index("end")] = (ru, en)

    def header(self, window, ru, en):
        parent = ttk.Frame(window, padding=(14, 10))
        parent.pack(fill="x")
        # A branching path is shared by the project and the dialogue editors.
        mark = tk.Canvas(parent, width=31, height=33, highlightthickness=0, background=PANEL)
        mark.create_line(15, 6, 15, 17, 5, 26, fill=TEAL, width=2)
        mark.create_line(15, 17, 25, 26, fill=TEAL, width=2)
        for x, y, radius, color in ((15, 7, 6, GOLD), (5, 26, 4, TEAL), (25, 26, 4, TEAL)):
            mark.create_polygon(x, y-radius, x+radius, y, x, y+radius, x-radius, y, fill=color)
        mark.pack(side="left", padx=(0, 10))
        self.text(ttk.Label(parent, style="Heading.TLabel"), ru, en).pack(side="left", padx=(0, 7))
        self.switcher(parent).pack(side="right")
        tk.Frame(window, height=1, bg=LINE).pack(fill="x")
        return parent

    def switcher(self, parent):
        frame = ttk.Frame(parent)
        self.text(ttk.Label(frame, style="Hint.TLabel"), "Язык", "Language").pack(side="left", padx=(0, 6))
        for code in ("ru", "en"):
            ttk.Radiobutton(frame, text=code.upper(), variable=self.selected, value=code, style="Toolbutton",
                            command=lambda: self.switch(parent, self.selected.get())).pack(side="left", padx=1)
        return frame

    def switch(self, parent, code):
        try:
            self.lang = ui_language.set_locale(code)
        except OSError as error:
            self.selected.set(self.lang)
            MessageBox.showerror(self.tr("Не удалось сохранить язык", "Could not save language"),
                                 str(error), parent=parent.winfo_toplevel())
            return
        self.selected.set(self.lang)
        self.refresh(self.root)

    def refresh(self, widget):
        if hasattr(widget, "ui_text"):
            widget.configure(text=self.tr(*widget.ui_text))
        if hasattr(widget, "ui_title"):
            widget.title(self.tr(*widget.ui_title))
        for index, caption in getattr(widget, "ui_items", {}).items():
            widget.entryconfigure(index, label=self.tr(*caption))
        if hasattr(widget, "ui_update"):
            widget.ui_update()
        for child in widget.winfo_children():
            self.refresh(child)


def setup(window):
    root = window._root()
    if not hasattr(root, "toolkit_ui"):
        root.toolkit_ui = UI(root)
        if sys.platform == "win32" and __file__.endswith(".pyc"):
            from pathlib import Path
            icon = Path(sys.executable).with_name("Windows.ico")
            if icon.is_file():
                root.iconbitmap(default=str(icon))
    dark_window(window)
    return root.toolkit_ui


JSON_TOKENS = re.compile(r'"(?:[^"\\]|\\.)*"(?P<key>(?=\s*:))?|(?P<number>-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)')


def highlight_json(text):
    """Tk tags leave the author's bytes, insertion point and undo stack intact."""
    for tag, color in (("key", TEAL), ("number", GOLD)):
        text.tag_configure(tag, foreground=color)
        text.tag_remove(tag, "1.0", "end")
    spans = {"key": [], "number": []}
    for line, row in enumerate(text.get("1.0", "end-1c").split("\n"), 1):
        for match in JSON_TOKENS.finditer(row):
            if match.lastgroup:
                # Tk 8.6 counts surrogate pairs twice in columns, once in character offsets.
                spans[match.lastgroup].extend((f"{line}.0+{match.start()}c", f"{line}.0+{match.end()}c"))
    for tag, ranges in spans.items():
        if ranges:
            text.tag_add(tag, *ranges)
    text.tag_raise("sel")


def report_view(parent, height=24):
    frame = ttk.Frame(parent)
    frame.pack(fill="both", expand=True, padx=10, pady=10)
    text = tk.Text(frame, width=96, height=height, wrap="word", padx=12, pady=10, font=("Consolas", 10))
    scroll = ttk.Scrollbar(frame, command=text.yview)
    text.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y")
    text.pack(fill="both", expand=True)
    return text


def _prompt(parent, title, message, choices, initial=None, bounds=None):
    ui = parent._root().toolkit_ui
    modal = tk.Toplevel(parent)
    dark_window(modal)
    modal.withdraw()
    modal.title(title)
    if parent.winfo_viewable():
        modal.transient(parent)
    modal.resizable(False, False)
    frame = ttk.Frame(modal, padding=18)
    frame.pack(fill="both", expand=True)
    if len(message) > 480:
        log = report_view(frame, 14)
        log.insert("1.0", message)
        log.configure(state="disabled")
    else:
        ttk.Label(frame, text=message, justify="left", wraplength=430).pack(anchor="w", pady=(0, 10))
    entry = None
    if initial is not None:
        entry = ttk.Entry(frame, width=45)
        entry.insert(0, initial)
        entry.select_range(0, "end")
        entry.pack(fill="x", pady=(0, 8))
        warning = ttk.Label(frame, foreground=RED)
        warning.pack(anchor="w")
    actions = ttk.Frame(frame)
    actions.pack(fill="x")
    result = None

    def finish(answer=None):
        nonlocal result
        if entry and answer:
            answer = entry.get()
            if bounds:
                try:
                    answer = int(answer)
                    if not bounds[0] <= answer <= bounds[1]:
                        raise ValueError
                except ValueError:
                    warning.configure(text=ui.tr("Введите целое число", "Enter a whole number") +
                                      f" ({bounds[0]} … {bounds[1]})")
                    entry.focus_set()
                    return
        result = answer
        modal.destroy()

    for ru, en, answer in choices:
        button = ttk.Button(actions, text=ui.tr(ru, en), command=lambda a=answer: finish(a),
                            style="Primary.TButton" if answer else "TButton")
        button.pack(side="right", padx=(6, 0), pady=(8, 0))
        button.bind("<Return>", lambda e: e.widget.invoke())
    if entry:
        entry.bind("<Return>", lambda _: finish(True))
    modal.bind("<Escape>", lambda _: finish())
    modal.protocol("WM_DELETE_WINDOW", finish)
    modal.update_idletasks()
    x = parent.winfo_rootx() + (parent.winfo_width() - modal.winfo_reqwidth()) // 2
    y = parent.winfo_rooty() + (parent.winfo_height() - modal.winfo_reqheight()) // 2
    if not parent.winfo_viewable():
        x = (parent.winfo_screenwidth() - modal.winfo_reqwidth()) // 2
        y = (parent.winfo_screenheight() - modal.winfo_reqheight()) // 2
    modal.geometry(f"+{max(0, x)}+{max(0, y)}")
    old = parent.grab_current()
    modal.deiconify()
    modal.grab_set()
    (entry or button).focus_set()
    parent.wait_window(modal)
    if old and old.winfo_exists():
        old.grab_set()
    return result


CANCEL = ("Отмена", "Cancel", None)


class MessageBox:
    @staticmethod
    def askyesnocancel(title, message, *, parent):
        return _prompt(parent, title, message, [("Сохранить", "Save", True), ("Не сохранять", "Discard", False), CANCEL])

    @staticmethod
    def askyesno(title, message, *, parent):
        return _prompt(parent, title, message, [("Да", "Yes", True), ("Нет", "No", False)])

    @staticmethod
    def showerror(title, message, *, parent):
        _prompt(parent, title, message, [("Закрыть", "Close", True)])


class SimpleDialog:
    @staticmethod
    def askstring(title, prompt, *, parent):
        return _prompt(parent, title, prompt, [("Продолжить", "Continue", True), CANCEL], "")

    @staticmethod
    def askinteger(title, prompt, *, parent, initialvalue, minvalue, maxvalue):
        return _prompt(parent, title, prompt, [("Применить", "Apply", True), CANCEL],
                       initialvalue, (minvalue, maxvalue))


def show_launch_error(ru, en, error):
    root = tk.Tk()
    root.withdraw()
    try:
        ui = setup(root)
        MessageBox.showerror("Pathfinder Toolkit", f"{ui.tr(ru, en)}\n{error}", parent=root)
    finally:
        root.destroy()

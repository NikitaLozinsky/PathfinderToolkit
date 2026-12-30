"""Shared UI preference for the local Toolkit windows, independent of game and project text."""
import os
from pathlib import Path
from tempfile import mkstemp


def _path() -> Path:
    base = os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share"
    return Path(base) / "PathfinderToolkit" / "ui-language.txt"


def get_locale() -> str:
    try:
        with _path().open("rb") as file:
            return "en" if file.read(3) == b"en" else "ru"
    except OSError:
        return "ru"


def set_locale(language: str) -> str:
    if language not in ("ru", "en"):
        raise ValueError("Expected ru or en")
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)
    # Several editors and local servers can save preferences at once.
    fd, name = mkstemp(dir=path.parent, prefix="ui-")
    temp = Path(name)
    try:
        with os.fdopen(fd, "wb") as file:
            file.write(language.encode("ascii"))
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
    return language


def show_launch_error(ru: str, en: str, error: Exception) -> None:
    """Keep a native fallback for a broken or absent Tk installation on Windows."""
    try:
        import tkinter
        import tk_ui
    except (ImportError, OSError):
        pass
    else:
        try:
            tk_ui.show_launch_error(ru, en, error)
            return
        except (tkinter.TclError, OSError, RuntimeError):
            pass
    import ctypes
    title = en if get_locale() == "en" else ru
    ctypes.windll.user32.MessageBoxW(None, f"{title}\n{error}", "Pathfinder Toolkit", 16)

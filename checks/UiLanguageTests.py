"""Language preference smoke tests with a private LOCALAPPDATA."""
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import ctypes

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/Metadata"))
import ui_language


def main():
    with TemporaryDirectory() as temp, patch.dict(os.environ, LOCALAPPDATA=temp):
        folder = Path(temp) / "PathfinderToolkit"
        path = folder / "ui-language.txt"
        assert ui_language.get_locale() == "ru" and not folder.exists()
        for language in ("en", "ru", "en"):
            assert ui_language.set_locale(language) == ui_language.get_locale() == language
        for bad in ("EN", "de", None, 0, ["ru"]):
            try:
                ui_language.set_locale(bad)
            except ValueError:
                pass
            else:
                raise AssertionError(bad)
        with patch.object(Path, "replace", side_effect=PermissionError):
            try:
                ui_language.set_locale("ru")
            except PermissionError:
                pass
            else:
                raise AssertionError("Write error hidden")
        assert ui_language.get_locale() == "en" and list(folder.iterdir()) == [path]
        with patch.dict(sys.modules, tkinter=None), patch.object(ctypes, "windll", create=True) as windows:
            ui_language.show_launch_error("Ошибка", "Failed", OSError("test"))
            windows.user32.MessageBoxW.assert_called_once_with(None, "Failed\ntest", "Pathfinder Toolkit", 16)
        path.write_bytes(b"\xff")
        assert ui_language.get_locale() == "ru"
    print("PASS default, persistence, validation, interrupted save, invalid preference")


if __name__ == "__main__":
    main()

#! python3.13
"""Open the WotR dialogue editor from Windows Explorer."""
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent / "src/Metadata"))
try:
    import dialog_editor
    dialog_editor.main()
except Exception as error:
    from ui_language import show_launch_error
    show_launch_error("Не удалось открыть редактор диалогов.", "Could not open Dialogue Editor.", error)

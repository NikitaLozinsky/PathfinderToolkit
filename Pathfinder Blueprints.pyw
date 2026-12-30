#! python3.13
"""Open the local blueprint browser from Windows Explorer."""
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent / "src/Metadata"))
import ui_language

try:
    import viewer
    viewer.main()
except Exception as error:
    ui_language.show_launch_error("Не удалось запустить просмотрщик.", "Could not start the blueprint browser.", error)

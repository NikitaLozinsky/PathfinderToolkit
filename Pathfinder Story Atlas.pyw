#! python3.13
"""Open the local Story Atlas web interface from Windows Explorer."""
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent / "src/Metadata"))
try:
    import story_viewer
    story_viewer.main()
except Exception as error:
    from ui_language import show_launch_error
    show_launch_error("Не удалось запустить Сюжетный Атлас.", "Could not open Story Atlas.", error)

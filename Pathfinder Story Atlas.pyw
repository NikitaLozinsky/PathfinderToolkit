#! python3.13
"""Open the local Story Atlas web interface from Windows Explorer."""
import ctypes
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent / "src/Metadata"))
try:
    import story_viewer
    story_viewer.main()
except Exception as error:
    ctypes.windll.user32.MessageBoxW(None, f"Не удалось запустить Сюжетный Атлас.\n{error}", "Pathfinder Toolkit", 16)

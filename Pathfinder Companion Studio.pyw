#! python3.13
"""Open a WotR companion source project."""
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent / "src/Metadata"))
try:
    import companion_studio
    companion_studio.main()
except Exception as error:
    from ui_language import show_launch_error
    show_launch_error("Не удалось открыть студию спутников.", "Could not open Companion Studio.", error)

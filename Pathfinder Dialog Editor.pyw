#! python3.13
"""Open the WotR dialogue editor from Windows Explorer."""
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent / "src/Metadata"))
import dialog_editor

dialog_editor.main()

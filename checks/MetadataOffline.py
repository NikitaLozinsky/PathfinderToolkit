"""Exercise the same reader and SQLite builder as api.py without a game install."""
from pathlib import Path
import json
import subprocess
import shutil
import sqlite3
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/Metadata"))
import api
import patch_map

with TemporaryDirectory() as tmp:
    folder = Path(tmp)
    shutil.copyfile(api.READER, folder / "Assembly-CSharp.dll")
    # Exercise the reader modes used by modcheck and patch_map on a clean Release build.
    dll = folder / "Assembly-CSharp.dll"
    refs = json.loads(subprocess.check_output(["dotnet", api.READER, "--references", dll]))
    assert any(ref["assembly"] == "System.Runtime" for ref in refs)
    assert patch_map.extract_dll_maps([dll])[str(dll)]["ok"]
    target = folder / "offline.sqlite"
    api.build("WOTR", folder, target)
    db = sqlite3.connect(target)
    try:
        assert db.execute("select assembly from assemblies").fetchone()[0].startswith("Metadata,")
        assert db.execute("select count(*) from members").fetchone()[0] > 0
    finally:
        db.close()
print("PASS Metadata -> SQLite")

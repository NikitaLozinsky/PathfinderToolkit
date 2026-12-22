"""Anonymized session fixtures, using the local API indexes."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/Metadata"))
from logcheck import diagnose

with TemporaryDirectory() as temp:
    root = Path(temp)
    base = root / "control"
    base.mkdir()
    error = "[Demo] [Error] HarmonyLib.HarmonyException: patch\n ---> System.IO.FileNotFoundException: assembly C:\\Users\\Private\\mod.dll\n  at Demo.Entry.Load () in C:\\Users\\Private\\Entry.cs:42\n"
    (base / "Log.txt").write_text(error)
    (root / "Log.txt").write_text("BadImageFormatException: old\n[Manager] Initialize.\n" + error * 2)
    (root / "Player-prev.log").write_text("OldException: rotated")
    for game, name in [("WOTR", "Player.log"), ("KM", "output_log.txt")]:
        path = root / name
        (base / name).write_text("")
        path.write_text("JsonSerializationException: missing resource\n ---> NullReferenceException\n  at Demo.Trunc")
        rows = diagnose(game, root, base)
        assert len(rows) == 2
        mod = next(r for r in rows if r["possible_mod"])
        assert (mod["possible_mod"], mod["count"], mod["background"], mod["new"]) == ("Demo", 2, 1, 1)
        assert mod["categories"] == ["harmony", "assembly"]
        other = next(r for r in rows if not r["possible_mod"])
        assert other["partial"] and other["new"] == 1 and not other["frames"]
        assert set(other["categories"]) == {"serialization", "resource", "object"}
        assert "Private" not in json.dumps(rows)
        path.unlink()
print("PASS both games, nested errors, rotation, redaction, counts and truncation")

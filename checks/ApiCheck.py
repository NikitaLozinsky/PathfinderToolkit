"""Acceptance checks for both previously built API indexes."""
from hashlib import file_digest
from pathlib import Path
import sqlite3
import shutil
import sys
from unittest.mock import patch
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/Metadata"))
from api import FOLDERS, build, database, managed, search


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").digest()


for game in FOLDERS:
    owner = "Kingmaker.RuleSystem.Rules.RuleAttackRoll"
    assert search(game, owner)[0]["source"] == "type_declaration"
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "Properties").mkdir()
        (root / "Properties/AssemblyInfo.cs").write_text('[assembly: AssemblyVersion("99.0.0.0")]')
        with patch.dict("os.environ", {game + "_DECOMPILED": tmp}):
            assert search(game, owner)[0]["source"] == "version_mismatch"
        with patch("api.managed", return_value=root):
            assert search(game, owner)[0]["dll"] == "missing"
            (root / "Assembly-CSharp.dll").write_bytes(b"changed")
            row = search(game, owner)[0]
            assert row["dll"] == "stale" and "file" not in row
    ctors = search(game, ".ctor", owner)
    assert len(ctors) == 2 and ctors[0]["id"] != ctors[1]["id"]
    for row in ctors:
        assert not row["inherited"] and row["dll"] == "current"
        assert search(game, row["signature"]) == [row]
        assert not search(game, row["signature"] + "x")
    assert any(r["inherited"] and r["id"][3].endswith(".RulebookTargetEvent")
               for r in search(game, "GetRuleTarget", owner))
    assert search(game, "TryOvercomeTargetConcealmentAndMissChance", owner)[0]["flags"].startswith("Private")
    with sqlite3.connect(database(game).as_uri() + "?mode=ro", uri=True) as db:
        assert not db.execute("select 1 from members group by assembly,owner,kind,signature having count(*)>1").fetchone()
        print(game, db.execute("select count(*) from types").fetchone()[0], "types")
    other = database("KM" if game == "WOTR" else "WOTR")
    before = digest(other)
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        target = folder / database(game).name
        shutil.copyfile(managed(game) / "Assembly-CSharp.dll", folder / "Assembly-CSharp.dll")
        build(game, folder, target)
        assert search(game, ".ctor", owner, path=target) == ctors
        previous = digest(target)
        (folder / "Assembly-CSharp.dll").write_bytes(b"MZ broken")
        try:
            build(game, folder, target)
        except ValueError as error:
            assert "Cannot read" in str(error)
        else:
            raise AssertionError("accepted corrupt DLL")
        assert digest(target) == previous
        assert search(game, ".ctor", owner, path=target) == ctors
    assert digest(other) == before
    print(game, "PASS")

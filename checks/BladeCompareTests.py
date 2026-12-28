# /// script
# requires-python = ">=3.13"
# dependencies = ["pillow>=11,<14"]
# ///
"""Regression checks on an isolated -BladeAlbedo run with a different albedo."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from urllib.parse import unquote

from BladeCompare import compare

ALBEDO = "Assets/Models/SingingBladeWeaponB_Albedo.png"


def hashes(root):
    return {p: sha256(p.read_bytes()).digest() for p in root.rglob("*") if p.is_file()}


root = Path(sys.argv[1]).resolve()
first, second = root / "poses", root / "variant"
before = hashes(first) | hashes(second)
with TemporaryDirectory(dir=root) as tmp:
    work = Path(tmp)
    same = compare(first, first, work / "same")
    assert same["counts"] == {"same": 10, "changed": 0, "noise": 0, "excluded": 0}, same["counts"]
    out = work / "material"
    material = compare(first, second, out)
    assert material["hashes"]["A"][ALBEDO] != material["hashes"]["B"][ALBEDO]
    assert material["counts"] == {"same": 2, "changed": 8, "noise": 0, "excluded": 0}, material["counts"]
    for row in material["rows"]:
        assert (out / row["diff"]).is_file()
        for side in ("A", "B"):
            for field in ("image", "metadata"):
                link = Path(unquote(row[side][field]))
                assert not link.is_absolute() and (out / link).is_file()
        if "belt" not in row["id"]:
            assert row["strong"] > 0
    copy = work / "other"
    shutil.copytree(second, copy)
    shutil.copyfile(root / "blade-inputs.json", work / "blade-inputs.json")
    for key, field in [("hero-attack0", "phase"), ("second-idle0", "zoom"), ("hero-belt0", "intensity")]:
        path = copy / (key + ".json")
        data = json.loads(path.read_text())
        data[field] += .01
        path.write_text(json.dumps(data))
    (copy / "second-belt0.png").unlink()
    (copy / "hero-idle0.json").write_text("{")
    mismatch = compare(first, copy, work / "excluded")
    bad = [r for r in mismatch["rows"] if r["status"] == "excluded"]
    assert len(bad) == 5 and all("pixels" not in r and "diff" not in r for r in bad), bad
    assert all(any(field in row["reasons"] for row in bad) for field in ("phase", "zoom", "intensity"))
    try:
        compare(first, second, out)
    except FileExistsError:
        pass
    else:
        raise AssertionError("existing report overwritten")
assert hashes(first) | hashes(second) == before
print("PASS identical, material, exclusions, relative links, originals")

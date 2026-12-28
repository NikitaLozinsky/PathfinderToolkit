"""Regression checks for the hierarchy report, optionally against a live snapshot."""
import json
import sys
from pathlib import Path

from BladeHierarchy import BLADE, diagnose

sample = {"attachment": "Hand[0]", "issues": [], "nodes": [
    {"path": "Hand[0]/Sword[1]", "renderers": [{"materials": [{"shader": "Lit"}]}]}]}
if len(sys.argv) > 1:
    rows = json.loads(Path(sys.argv[1]).read_text("utf-8-sig"))
    sample = next(w for row in rows if (w := row.get("weapon")) and w["guid"] == BLADE)
assert not diagnose(sample), diagnose(sample)
assert 0 < len(sample["nodes"]) <= 32
assert sample["nodes"][0]["path"].startswith(sample["attachment"] + "/")
node = next(n for n in sample["nodes"] if n["renderers"])
renderer = node["renderers"][0]
for materials, issue in [([], "missing_material"), ([None], "missing_material"),
                         ([{"shader": None}], "missing_shader")]:
    renderer["materials"] = materials
    assert diagnose(sample) == [issue + ":" + node["path"]]
print("PASS hierarchy, empty slot list, missing material, missing shader", node["path"])

"""Negative checks on copies of a real pose series."""
import json
from pathlib import Path
import shutil
import sys
import tempfile

from BladePoseReport import inspect

source = Path(sys.argv[1])
report = inspect(source)
assert not report["partial"], report["issues"]
with tempfile.TemporaryDirectory() as tmp:
    copy = Path(tmp) / "poses"
    shutil.copytree(source, copy)
    shutil.copyfile(source.parent / "blade-inputs.json", copy.parent / "blade-inputs.json")
    path = copy / "hero-idle0.json"
    row = json.loads(path.read_text())
    row["position"][0] += .15
    path.write_text(json.dumps(row))
    attack = copy / "second-attack1.json"
    attack.write_text(json.dumps(dict(json.loads(attack.read_text()), clip="Common_Idle")))
    scene = copy / "hero-belt0.json"
    scene.write_text(json.dumps(dict(json.loads(scene.read_text()), studio=False)))
    hidden = copy / "second-idle0.json"
    hidden.write_text(json.dumps(dict(json.loads(hidden.read_text()), weaponPixels=0)))
    (copy / "second-belt0.json").unlink()
    (copy / "hero-attack0.png").write_bytes(b"invalid")
    changed = inspect(copy)
    assert changed["partial"]
    assert changed["issues"] == {"hero-idle0": ["grip_shift"], "second-belt": ["pose_unavailable"],
                                 "hero-belt0": ["uncontrolled_scene"],
                                 "second-idle0": ["weapon_not_resolved"],
                                 "second-attack1": ["phase_unavailable"], "hero-attack0": ["invalid_png"]}, changed["issues"]
    assert inspect(source) == report
print("PASS studio, displaced grip, unavailable pose, wrong clip, hidden weapon, damaged frame")

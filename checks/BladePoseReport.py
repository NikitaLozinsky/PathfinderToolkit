"""Validate the isolated CustomB capture. No game files or frames are changed."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import struct
import sys

from BladeAssets import REFERENCE
from BladeHierarchy import BLADE


def validate(row, pose):
    errors = []
    held = pose != "belt"
    part = "WeaponB" if held else "BeltHilt"
    if (row["guid"] != BLADE or row["IsMismatched"] or
            row["mesh"] != "SingingBlade_SingingBlade" + part or "CustomB" not in (row["model"] or "")):
        errors.append("unexpected_model")
    if not row.get("studio") or row.get("elevation") not in (6, 18):
        errors.append("uncontrolled_scene")
    elif row.get("weaponPixels", 0) < 100:
        errors.append("weapon_not_resolved")
    if not row["visible"]:
        errors.append("renderer_not_visible")
    if row["IsInHand"] != held or row["attached"] != held or not row["bone"]:
        errors.append("wrong_attachment")
    action = "attack" if pose == "attack" else "idle"
    if row["pose"] != pose or action not in (row["clip"] or "").lower() or not 0 <= row["phase"] < 1:
        errors.append("phase_unavailable")
    x, y, z = row["screen"]
    if not (0 < x < row["width"] and 0 < y < row["height"] and z > 0):
        errors.append("outside_frame")
    # CustomB exports its grip pivot at the origin. Tolerance in weapon-bone local units.
    if held and not math.dist(row["position"], [0, 0, 0]) <= .05:
        errors.append("grip_shift")
    return errors


def inspect(directory):
    issues, frames = {}, {}
    for actor in ("hero", "second"):
        for pose in ("belt", "idle", "attack"):
            prefix = actor + "-" + pose
            skip = directory / (prefix + ".skip")
            shots = sorted(directory.glob(prefix + "[0-9].json"))
            if not shots:
                issues[prefix] = [skip.read_text() if skip.exists() else "pose_unavailable"]
            phases = []
            for path in shots:
                try:
                    row = json.loads(path.read_text(encoding="utf-8-sig"))
                    errors = validate(row, pose)
                    if not isinstance(row["frame"], int) or not isinstance(row["gender"], str):
                        raise ValueError("frame metadata")
                except (KeyError, ValueError, TypeError, AttributeError):
                    issues[path.stem] = ["invalid_metadata"]
                    continue
                png = path.with_suffix(".png")
                data = png.read_bytes() if png.exists() else b""
                if (not data.startswith(b"\x89PNG\r\n\x1a\n") or len(data) < 32 or
                        struct.unpack(">II", data[16:24]) != (row["width"], row["height"]) or
                        not data.endswith(b"IEND\xaeB`\x82")):
                    errors.append("invalid_png")
                if errors:
                    issues[path.stem] = errors
                frames[png.name] = row
                phases.append(row["phase"])
            if pose == "attack" and shots and (len(phases) != 3 or any(a >= b for a, b in zip(phases, phases[1:]))):
                issues[prefix] = ["incomplete_swing"]
    if len({r["gender"] for r in frames.values()}) != 2:
        issues["body"] = ["second_body_unconfirmed"]
    result = directory / "result.json"
    error = json.loads(result.read_text())["error"] if result.exists() else "session_incomplete"
    if error:
        issues["session"] = [error]
    inputs = json.loads(REFERENCE.read_text(encoding="utf-8"))
    expected = {name: info["sha256"] for name, info in inputs.items()}
    assets = directory.parent / "blade-inputs.json"
    captured = json.loads(assets.read_text(encoding="utf-8-sig")) if assets.exists() else {}
    hashes = {name: info["sha256"] for name, info in captured.get("files", {}).items()}
    if not captured.get("ok") or hashes != expected:
        issues["inputs"] = ["missing_or_changed_assets"]
    override = directory / "albedo.png"
    if override.is_file():
        hashes["Assets/Models/SingingBladeWeaponB_Albedo.png"] = sha256(override.read_bytes()).hexdigest()
    elif directory.name == "variant":
        issues["inputs"] = ["missing_albedo"]
    return dict(partial=bool(issues), issues=issues, frames=frames, hashes=hashes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    report = inspect(args.directory)
    print(json.dumps(report, indent=2))
    sys.exit(int(report["partial"]))

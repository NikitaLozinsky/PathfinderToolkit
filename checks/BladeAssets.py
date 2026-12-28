"""Read-only regression check for the installed SingingBlade weapon set."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys

REFERENCE = Path(__file__).with_name("fixtures") / "SingingBlade.json"
PARTS = ("WeaponA", "WeaponB", "BeltHilt", "Sheath")


def mesh(data, part):
    rows = {"v": [], "vt": [], "vn": []}
    faces = []
    for line in data.decode("utf-8-sig").splitlines():
        fields = line.partition("#")[0].split()
        if not fields:
            continue
        key, *values = fields
        if key in rows:
            point = list(map(float, values))
            if len(point) != (2 if key == "vt" else 3) or not all(map(math.isfinite, point)):
                raise ValueError(f"invalid {key}")
            if key == "vt" and not all(0 <= x <= 1 for x in point):
                raise ValueError("UV outside atlas")
            if key == "vn" and not any(point):
                raise ValueError("zero normal")
            rows[key].append(point)
        elif key == "f":
            faces.append(values)
    if not faces:
        raise ValueError("empty mesh")
    for face in faces:
        if len(face) != 3:
            raise ValueError("expected triangles")
        for corner in face:
            for index, pool in zip(corner.split("/"), rows.values(), strict=True):
                if not 1 <= int(index) <= len(pool):
                    raise ValueError("invalid vertex/UV/normal index")
    vertices = rows["v"]
    axes = list(zip(*vertices))
    size = [round(max(a) - min(a), 8) for a in axes]
    if size.index(max(size)) != 1:
        raise ValueError("expected longitudinal Y axis")
    result = dict(counts={k: len(v) for k, v in rows.items()}, triangles=len(faces),
                  size=size, minimum=list(map(min, axes)), maximum=list(map(max, axes)))
    if part != "Sheath":
        # Fourth grip ring in this export, centered close to the hand origin.
        segments = 12 if part == "WeaponB" else 24
        ring = vertices[3 * segments:4 * segments]
        if len(ring) != segments:
            raise ValueError("missing grip ring")
        result["grip"] = [round(sum(a) / segments, 8) for a in zip(*ring)]
    return result


def inspect(root):
    files, errors = {}, []
    paths = ["Info.json", "SingingBlade.dll"]
    for part in PARTS:
        stem = "Assets/Models/SingingBlade" + part
        paths.append(stem + ".obj")
        if part != "BeltHilt":
            paths.extend(stem + "_" + name + ".png" for name in ("Albedo", "Normal", "Mask"))
    for name in paths:
        try:
            data = (root / name).read_bytes()
            entry = files[name] = {"sha256": hashlib.sha256(data).hexdigest()}
            if name.endswith(".obj"):
                entry.update(mesh(data, Path(name).stem.removeprefix("SingingBlade")))
            elif name.endswith(".png"):
                if not data.startswith(b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR") or len(data) < 24:
                    raise ValueError("invalid PNG")
                entry["pixels"] = list(struct.unpack(">II", data[16:24]))
            elif name == "Info.json":
                info = json.loads(data.decode("utf-8-sig"))
                entry.update({k: info[k] for k in ("Id", "Version", "AssemblyName", "ManagerVersion", "Requirements")})
        except (OSError, ValueError, TypeError, KeyError) as exc:
            errors.append(f"{name}: {exc}")
    return files, errors


# Direct references of the pinned Release DLL, relative to Wrath_Data/Managed.
DEPENDENCIES = ("mscorlib", "System", "System.Core", "Assembly-CSharp",
                "UnityEngine.CoreModule", "UnityEngine.IMGUIModule",
                "UnityEngine.ImageConversionModule", "UnityModManager/UnityModManager",
                "UnityModManager/0Harmony")


def check(root, managed):
    expected = json.loads(REFERENCE.read_text(encoding="utf-8"))
    files, errors = inspect(root)
    for dep in DEPENDENCIES:
        if not (managed / (dep + ".dll")).is_file():
            errors.append(f"missing dependency: {dep}.dll")
    for name, fields in expected.items():
        for key, value in fields.items():
            if name in files and files[name].get(key) != value:
                errors.append(f"{name}: {key} changed")
    return {"ok": not errors, "errors": errors, "files": files}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path)
    parser.add_argument("--managed", type=Path, help="Wrath_Data/Managed directory")
    args = parser.parse_args()
    if not (args.root and args.managed) and not os.getenv("WOTR_PATH"):
        parser.error("provide mod directory and --managed or set WOTR_PATH")
    game = Path(os.getenv("WOTR_PATH", "."))
    report = check(args.root or game / "Mods/SingingBlade",
                   args.managed or game / "Wrath_Data/Managed")
    print(json.dumps(report, indent=2))
    sys.exit(0 if report["ok"] else 1)

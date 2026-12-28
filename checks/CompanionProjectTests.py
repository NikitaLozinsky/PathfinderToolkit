"""Portable companion manifests, including failures before any write."""
import json
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src/Metadata"))
from companion_project import read_project


def snapshot(root):
    return {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}


def reject(path, field):
    before = snapshot(path.parent)
    try:
        read_project(path)
    except ValueError as exc:
        assert field in str(exc), exc
    else:
        raise AssertionError(f"Accepted invalid {field}")
    assert before == snapshot(path.parent)


def check(source, root):
    expected = read_project(source)
    data = expected["manifest"]
    for name in [source.name, *data.get("extensions", []),
                 *(data[k] for k in ("spec", "registry", "dialog") if k in data)]:
        dest = root / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source.parent / name, dest)
    path = root / source.name
    before = snapshot(root)
    assert read_project(path) == expected
    assert snapshot(root) == before
    for field, invalid in [("schema", 2), ("game", "KM"), ("extensions", ["../outside.cs"]),
                           ("extensions", ["C:\\outside.cs"]), ("extensions", ["missing.cs"])]:
        path.write_text(json.dumps({**data, field: invalid}), encoding="utf-8")
        reject(path, field)
    path.write_text(json.dumps(data), encoding="utf-8")
    if "spec" in data:
        spec = root / data["spec"]
        value = json.loads(spec.read_text(encoding="utf-8"))
        value["guids"] = dict.fromkeys(["MeetingNpc", "Companion"], "1" * 32)
        spec.write_text(json.dumps(value), encoding="utf-8")
        reject(path, "spec.guids.Companion")
    else:
        registry = root / data["registry"]
        value = json.loads(registry.read_text(encoding="utf-8"))
        value["objects"][1]["guid"] = value["objects"][0]["guid"]
        registry.write_text(json.dumps(value), encoding="utf-8")
        reject(path, "Duplicate registry GUID")
    print("PASS", expected["owner"], len(expected["guids"]))


with tempfile.TemporaryDirectory() as directory:
    base = Path(directory)
    (base / "outside.cs").touch()
    check(REPO / "recipes/scout.companion.json", base / "Разведчик")
    check(REPO / "src/TestCompanion/sentry.companion.json", base / "Дозорная")

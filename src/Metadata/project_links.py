"""Trace one WotR GUID through an unpacked source project without loading its code."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import sqlite3

import blueprints as bp

SKIP = {".git", "bin", "obj", "artifacts", "graphify-out", "node_modules", ".idea", ".vs"}


def trace(project, guid, limit=20):
    guid = guid.lower()
    if not bp.GUID.fullmatch(guid) or not 1 <= limit <= 100:
        raise ValueError("invalid arguments")
    project = project.absolute()
    if bp.linked(project) or project.resolve() != project or not project.is_dir():
        raise ValueError("invalid project")
    issues, items, definitions, declarations = [], [], [], []
    digest = hashlib.sha256()

    def load(file, path):
        if bp.linked(file) or not file.is_file():
            raise ValueError("missing or linked input")
        raw = file.read_bytes()
        digest.update(path.encode() + b"\0" + hashlib.sha256(raw).digest())
        return raw.decode("utf-8-sig")

    info = json.loads(load(project / "Info.json", "Info.json"))
    owner, version = info["Id"], info["Version"]
    if not all(isinstance(v, str) and v for v in (owner, version)):
        raise ValueError("invalid manifest")
    registry = project / "blueprint-ids.json"
    if registry.is_symlink() or registry.is_junction():
        raise ValueError("linked registry")
    if registry.exists():
        data = json.loads(load(registry, registry.name))
        if data["schema"] != 1 or data["owner"] != owner:
            raise ValueError("invalid registry")
        for i, obj in enumerate(data["objects"]):
            if (not bp.GUID.fullmatch(obj["guid"]) or not isinstance(obj["retired"], bool)
                    or not isinstance(obj["names"], list) or not all(isinstance(n, str) and n for n in obj["names"])):
                raise ValueError("invalid declaration")
            if obj["guid"].lower() == guid:
                declarations.append(dict(path=registry.name, field=f"objects[{i}].guid",
                                         key=obj["key"], retired=obj["retired"], names=obj["names"]))
    symbols = {guid}
    for obj in declarations:
        symbols.update(["Id_" + obj["key"], *obj["names"]])
    pattern = re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, sorted(symbols))) + r")(?!\w)", re.I)

    def scan(folder, prefix="", tests=False):
        for file in sorted(folder.iterdir()):
            path = prefix + file.name
            if file.name.lower() in SKIP:
                continue
            if bp.linked(file):
                issues.append(dict(path=path, reason="linked"))
                continue
            test = tests or file.name.lower() in ("tests", "checks", "test") or file.stem.lower().endswith(("test","tests"))
            if file.is_dir():
                try:
                    scan(file, path + "/", test)
                except OSError:
                    issues.append(dict(path=path, reason="unreadable_directory"))
                continue
            ext = file.suffix.lower()
            if ext not in (".jbp", ".cs", ".py", ".ps1", ".js", ".cjs"):
                continue
            try:
                text = load(file, path)
                if ext == ".jbp" and not test:
                    doc = bp.decode("WOTR", file, json.loads(text))
                    if not doc:
                        raise ValueError()
                    source, name, kind, fields = doc
                    if source == guid:
                        definitions.append(dict(path=path, field="AssetId", name=name, kind=kind))
                    for field, target, confirmed in bp.references("WOTR", fields, "Data"):
                        if confirmed and target == guid:
                            items.append(dict(role="consumer", path=path, field=field, source=source, kind=kind))
                else:
                    for number, line in enumerate(text.splitlines(), 1):
                        for match in pattern.finditer(line):
                            items.append(dict(role="test" if test else "source_candidate",
                                              path=path, line=number, field=match[0]))
            except (ValueError, OSError, RecursionError):
                issues.append(dict(path=path, reason="unreadable_or_invalid"))

    scan(project)
    checks = bp.ROOT / "checks"
    if project.parent == bp.ROOT / "src":
        if checks.is_dir() and not bp.linked(checks):
            scan(checks, "checks/", True)
        else:
            issues.append(dict(path="checks", reason="tests_unavailable"))
    revision = None
    try:
        snap = bp.query("WOTR", "get", guid, limit=2)
        revision = snap["revision"]
        if snap["partial"]:
            issues.append(dict(reason="partial_index"))
        for item in snap["items"]:
            definitions.append(dict(path=item["path"], field="AssetId", kind=item["kind"],
                                    name=item["name"], origin="WOTR"))
    except (OSError, ValueError, sqlite3.Error, KeyError):
        issues.append(dict(reason="index_unavailable"))
    if len(definitions) > 1 or len(declarations) > 1 or (definitions and declarations and
            (declarations[0]["retired"] or definitions[0].get("origin"))):
        state = "conflict"
    elif definitions:
        state = "game" if definitions[0].get("origin") else "project"
    elif declarations:
        state = "retired" if declarations[0]["retired"] else "runtime_candidate"
    else:
        state = "unknown" if issues else "missing"
    # Only typed references establish an edge. Text matches are leads for review.
    for item in items:
        if item["role"] == "consumer":
            item["impact"] = {"project": "breaks_on_delete", "missing": "broken", "retired": "broken",
                              "game": "external"}.get(state, "review")
    items.sort(key=lambda item: item["role"])
    return dict(game="WOTR", guid=guid, owner=owner, version=version, revision=revision,
                sourceRevision=digest.hexdigest(), state=state, declarations=declarations[:limit],
                definitions=definitions[:limit], items=items[:limit], issues=issues[:limit],
                partial=bool(issues), truncated=any(len(rows)>limit for rows in (definitions, declarations, items, issues)),
                counts={role: sum(i["role"] == role for i in items) for role in ("consumer","source_candidate","test")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("guid")
    parser.add_argument("--limit", type=int, default=20)
    args = parser.parse_args()
    try:
        print(json.dumps(trace(args.project, args.guid, args.limit)))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
        sys.exit("Invalid project, manifest, registry or arguments")

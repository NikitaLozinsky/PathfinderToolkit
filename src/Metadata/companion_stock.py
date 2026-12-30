"""Build a narrow standalone WotR companion patch. All unlisted properties stay untouched."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import re
import sqlite3
import sys

import companion_build
from companion_content import check_prefab
import companion_scaffold as scaffold


def validate(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or data.get("schema") != 1 or data.get("game") != "WOTR":
        raise ValueError("Expected WOTR schema 1")
    if not scaffold.ID_RE.fullmatch(data.get("id", "")) or not re.fullmatch(
            r"\d{1,5}(?:\.\d{1,5}){2,3}", data.get("version", "")):
        raise ValueError("Invalid package id or version")
    unknown = data.keys() - {"schema", "game", "id", "version", "displayName", "targetGuid", "changes"}
    if unknown:
        raise ValueError(f"Unknown fields {sorted(unknown)}")
    edits = data.get("changes")
    if not isinstance(edits, dict) or not edits:
        raise ValueError("changes: expected nonempty object")
    with closing(sqlite3.connect(companion_build.INDEX.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        def find(key, guid):
            if not isinstance(guid, str) or not scaffold.GUID_RE.fullmatch(guid):
                raise ValueError(f"{key}: expected GUID")
            row = db.execute("SELECT kind,path,name FROM objects WHERE guid=?", (guid,)).fetchone()
            if not row:
                raise ValueError(f"{key}: unresolved reference {guid}")
            return row
        kind, source, target = find("targetGuid", data.get("targetGuid"))
        if kind != "BlueprintUnit" or not source.startswith("Units/Companions/"):
            raise ValueError("targetGuid: expected WotR companion unit")
        for field, value in edits.items():
            if field in ("portraitGuid", "voiceGuid", "primaryHandGuid", "secondaryHandGuid", "armorGuid"):
                if find(field, value)[0] not in scaffold.KINDS[field]:
                    raise ValueError(f"{field}: expected {scaffold.KINDS[field]}")
            elif field == "name":
                if not isinstance(value, dict) or not all(isinstance(value.get(lang), str) and value[lang].strip()
                                                         for lang in ("ru", "en")):
                    raise ValueError("name: expected ru and en")
            elif field == "prefabAssetId":
                check_prefab(value)
            elif field == "alignment":
                if value not in scaffold.ALIGNMENTS:
                    raise ValueError("alignment: invalid alignment")
            elif field == "stats":
                if not isinstance(value, dict) or not value or any(
                        k.capitalize() not in scaffold.ATTRIBUTES or k.lower() != k or
                        type(v) is not int or not 1 <= v <= 100 for k, v in value.items()):
                    raise ValueError("stats: expected lowercase attribute names and integer values 1..100")
            else:
                raise ValueError(f"Unsupported change {field}")
    return data, target


def generate(path, work):
    data, target = validate(path)
    owner = data["id"]
    code = Path(__file__).with_name("StockPatch.cs").read_text(encoding="utf-8")
    code = code.replace("namespace StockPatch;", f"namespace {owner};").replace("/*SPEC*/null", scaffold.cs_str(
        json.dumps(dict(target=target, **data), ensure_ascii=False, sort_keys=True)))
    for name, value in ((f"{owner}.csproj", scaffold.render_csproj(data, scaffold.REPO_ROOT, work, dialogs=False)),
                        ("Info.json", scaffold.render_info(data)), ("Entry.cs", code)):
        (work / name).write_text(value, encoding="utf-8", newline="\n")
    return dict(manifest={}, owner=owner)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("patch", type=Path)
    parser.add_argument("--build", type=Path)
    args = parser.parse_args()
    try:
        if args.build:
            print(json.dumps(companion_build.build(args.patch, args.build, generator=generate), indent=2))
        else:
            print(validate(args.patch)[1])
    except (ValueError, TypeError, OSError, sqlite3.Error) as ex:
        sys.exit(str(ex))

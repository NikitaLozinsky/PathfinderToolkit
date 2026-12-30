"""Compare independently resolved blueprints and API snapshots without inferring compatibility."""
import argparse
from contextlib import closing, contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3

import api
import blueprints
import discovery

GUID = re.compile("[0-9a-fA-F]{32}")
LIMIT = 20


def connect(path):
    return closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=2))


def candidates(db, query, kind=None):
    """Names are not keys. Never choose a random row among equally ranked candidates."""
    by_id = GUID.fullmatch(query)
    predicate = "id=?" if by_id else "name=?"
    params = [query.lower() if by_id else query]
    if kind:
        if "." in kind:
            predicate += " AND kind=?"
            params.append(kind)
        else:
            predicate += " AND (kind=? OR substr(kind,-length(?)-1)='.'||?)"
            params.extend([kind] * 3)
    rows = db.execute(f"SELECT id,name,kind,file FROM nodes WHERE {predicate} ORDER BY id LIMIT ?",
                      (*params, LIMIT + 1)).fetchall()
    return [dict(zip(("id", "name", "kind", "file"), row)) for row in rows]


def match(db, source, forced=None):
    if forced:
        return "explicit", candidates(db, forced)
    for reason, key, kind in (("guid", source["id"], None),
                              ("name_type", source["name"], source["kind"].split(".")[-1]),
                              ("name_only", source["name"], None)):
        found = candidates(db, key, kind)
        if found:
            return reason, found
    return "not_found", []


def difference(a, b):
    return {"leftOnly": sorted(a.keys() - b.keys()), "rightOnly": sorted(b.keys() - a.keys()),
            "changed": sorted(k for k in a.keys() & b.keys() if a[k] != b[k])}


def summary(value):
    if isinstance(value, (dict, list)) or isinstance(value, str) and len(value) > 200:
        blob = json.dumps(value, ensure_ascii=False, sort_keys=True).encode()
        return {"type": type(value).__name__, "length": len(value), "sha256": hashlib.sha256(blob).hexdigest()}
    return value


def read_api(game, kind, path):
    matches = [x for x in api.search(game, kind, path=path, limit=100) if x["id"][4] == "type"]
    if len(matches) != 1:
        return {"status": "ambiguous" if matches else "not_found", "types": [x["name"] for x in matches]}
    row = matches[0]
    _, assembly, digest, owner, _, _ = row["id"]
    with connect(path) as db:
        signatures = [s for s, in db.execute(
            "SELECT signature FROM members WHERE assembly=? AND owner=? ORDER BY kind, signature",
            (assembly, owner))]
    return dict(status=row["dll"], assembly=assembly, sha256=digest, owner=owner, source=row["source"],
                file=row.get("file"), base=row.get("parentType"), signatures=signatures)


@contextmanager
def open_index(paths, game, key):
    path = paths[key]
    with connect(path) as db:
        if discovery.schema(db) != discovery.SCHEMAS[key][2 if game == "KM" else 3]:
            raise ValueError(f"{key}: unexpected schema for {game}")
        yield db


def record(game, node, paths, db):
    root = Path(os.environ[game + "_BLUEPRINTS"]).resolve(strict=True)
    file = (root / node["file"]).resolve(strict=True)
    if not file.is_relative_to(root) or file.stat().st_size > 64 * 1024 * 1024:
        raise ValueError("Invalid blueprint path or size")
    blob = file.read_bytes()
    digest = hashlib.sha256(blob).hexdigest()
    if game == "WOTR" and db.execute("SELECT hash FROM files WHERE file=? AND id=?",
                                     (node["file"], node["id"])).fetchone() != (digest,):
        raise ValueError("Stale blueprint index")
    parsed = blueprints.decode(game, file, json.loads(blob.decode("utf-8-sig")))
    if not parsed or parsed[:3] != (node["id"], node["name"], node["kind"]):
        raise ValueError("Blueprint does not match the indexed record")
    data = parsed[3]
    fields = {k: summary(v) for k, v in data.items() if k not in {"$type", "$id", "Components", "m_AssetGuid", "name"}}
    components = []
    for component in data.get("Components") or []:
        tag = component.get("$type", "") if isinstance(component, dict) else ""
        components.append(tag.split(",")[-1 if game == "WOTR" else 0].strip().split(".")[-1])
    result = dict(**node, game=game, identity=[game, node["id"]], sha256=digest, fields=fields,
                  components=components, translations={}, issues=[])
    try:
        with open_index(paths, game, "localization") as loc:
            for field, key, fallback in blueprints.strings(data):
                translation = loc.execute("SELECT ru,en FROM translations WHERE key=?", (key,)).fetchone() if key else None
                ru, en = translation or (None, None)
                result["translations"][field] = {"key": key, "ru": ru, "en": en, "embedded": fallback}
    except (OSError, KeyError, ValueError, sqlite3.Error):
        result["issues"].append("localization_unavailable")
    try:
        result["api"] = read_api(game, node["kind"], paths["api"])
        if result["api"]["status"] != "current":
            result["issues"].append("api_" + result["api"]["status"])
    except (OSError, KeyError, ValueError, sqlite3.Error):
        result["issues"].append("api_unavailable")
    try:
        version = api.managed(game).parent / "StreamingAssets" / "Version.info"
        result["installedBuild"] = version.read_text(encoding="utf-8-sig").splitlines()[0].strip()
    except (OSError, KeyError, ValueError, IndexError):
        result["issues"].append("build_unavailable")
    return result


def side(game, query=None, kind=None, source=None, forced=None):
    result = {"game": game}
    try:
        paths, result["revision"] = discovery.snapshot(game)
        with open_index(paths, game, "blueprints") as db:
            if source is None:
                reason, rows = "source", candidates(db, query, kind)
            else:
                reason, rows = match(db, source, forced)
            result.update(reason=reason, candidates=rows[:LIMIT], truncated=len(rows) > LIMIT)
            if len(rows) != 1:
                return dict(**result, status="ambiguous" if rows else "not_found")
            r = record(game, rows[0], paths, db)
            return dict(**result, record=r, status="partial" if r["issues"] else "ok")
    except (OSError, KeyError, ValueError, sqlite3.Error) as e:
        return dict(**result, status="unavailable", error=str(e))


def compare(game, query, kind=None, forced=None):
    other = "WOTR" if game == "KM" else "KM"
    left = side(game, query, kind)
    a = left.get("record")
    right = side(other, source=a, forced=forced) if a else {"game": other, "status": "unresolved_source"}
    out = dict(version=1, left=left, right=right, compatibility="unverified")
    b = right.get("record")
    if not a or not b:
        return out
    aa, bb = a.get("api", {}), b.get("api", {})
    out["match"] = {"sameGuid": a["id"] == b["id"], "sameName": a["name"] == b["name"],
                    "sameShortType": a["kind"].split(".")[-1] == b["kind"].split(".")[-1],
                    "sameClass": aa["owner"] == bb["owner"] if "owner" in aa and "owner" in bb else None}
    if not out["match"]["sameShortType"] or out["match"]["sameClass"] is False:
        out["compatibility"] = "type_conflict"
    diff = {"fields": difference(a["fields"], b["fields"]), "componentsChanged": a["components"] != b["components"]}
    if all("localization_unavailable" not in x["issues"] for x in (a, b)):
        diff["translations"] = difference(*({k: (v["ru"], v["en"]) for k, v in x["translations"].items()} for x in (a, b)))
    if all("signatures" in x for x in (aa, bb)):
        diff["signatures"] = difference(dict.fromkeys(aa["signatures"]), dict.fromkeys(bb["signatures"]))
        diff["baseClassChanged"] = aa["base"] != bb["base"]
    out["diff"] = diff
    return out


def render(report):
    for side_name in ("left", "right"):
        view = report[side_name]
        print(view["game"], view["status"], view.get("reason", ""), view.get("revision", ""))
        if "record" not in view:
            for row in view.get("candidates", []):
                print(" ", row["id"], row["kind"], row["name"])
            if view.get("error"):
                print(view["error"])
            continue
        r = view["record"]
        print(" ", r["id"], r["name"], r["kind"], r["file"])
        print(" ", r.get("installedBuild", "Сборка неизвестна"))
        print("  Компоненты", ", ".join(r["components"]))
        typ = r.get("api", {})
        print("  Класс", typ.get("owner"), typ.get("base"), typ.get("status"), typ.get("sha256", "")[:12])
        for field, text in r["translations"].items():
            print(" ", field, text["ru"] or "—", "/", text["en"] or "—")
        if r["issues"]:
            print(" ", ", ".join(r["issues"]))
    if "diff" in report:
        print("Сопоставление", json.dumps(report["match"], ensure_ascii=False))
        for group in ("fields", "translations", "signatures"):
            for key, values in report["diff"].get(group, {}).items():
                if values:
                    print(group, key, len(values), ", ".join(values[:12]), "…" if len(values) > 12 else "")
        for key in report["diff"]["fields"]["changed"][:8]:
            print(" ", key, report["left"]["record"]["fields"][key], "→", report["right"]["record"]["fields"][key])
    if report["compatibility"] == "type_conflict":
        print("Типы или классы конфликтуют. Использовать как прямую замену нельзя.")
    else:
        print("Совместимость требует отдельной проверки.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", choices=["KM", "WOTR"])
    parser.add_argument("query")
    parser.add_argument("--type", dest="kind")
    parser.add_argument("--target")
    parser.add_argument("--text", action="store_true")
    args = parser.parse_args()
    for value in (args.query, args.kind, args.target):
        if value is not None and (not value.strip() or len(value) > 256 or not value.isprintable()):
            parser.error("Expected a name, type or GUID up to 256 characters")
    report = compare(args.game, args.query, args.kind, args.target)
    if args.text:
        render(report)
    else:
        print(json.dumps(report, ensure_ascii=False))
    return 1 if any(report[k]["status"] in ("unavailable", "partial") for k in ("left", "right")) else 0


if __name__ == "__main__":
    raise SystemExit(main())

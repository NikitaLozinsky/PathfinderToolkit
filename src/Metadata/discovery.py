"""Read-only discovery across game-specific local indexes."""
import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sqlite3

import api

SCHEMAS = {
    "localization": ("BLUEPRINTS", "graphify-out/localization.sqlite", "8696df996b", "828c6a063d"),
    "blueprints": ("BLUEPRINTS", "graphify-out/bp.sqlite", "2ab25982f4", "b2075eb769"),
    "story": ("BLUEPRINTS", "graphify-out/story/story.sqlite", "c87f9718d7", "c87f9718d7"),
    "code": ("DECOMPILED", "graphify-out/km.sqlite", "68f25f9c91", "6e2f8f0a3b"),
    "libs": ("DECOMPILED_LIBS", "graphify-out/libs.sqlite", None, "95fedf7871"),
    "mods": ("REFS", "decompiled/graphify-out/mods.sqlite", "e09d466bf3", "e09d466bf3"),
    "installed": ("REFS", "installed/graphify-out/graph.json", "G1", "G1"),
}
SOURCES = (*SCHEMAS, "api")


def inputs(game):
    paths = {"api": api.database(game)}
    for key, (suffix, rel, km, wotr) in SCHEMAS.items():
        if game == "KM" and not km:
            continue
        if key == "code" and game == "WOTR":
            suffix, rel = "BLUEPRINTS", "graphify-out/code.sqlite"
        root = os.getenv(game + "_" + suffix)
        paths[key] = Path(root) / rel if root else None
    return paths


def schema(db):
    ddl = db.execute("select name,sql from sqlite_schema where type='table' order by name").fetchall()
    return sha256(json.dumps(ddl).encode()).hexdigest()[:10]


def snapshot(game, filename="current.json"):
    base = api.database(game).parent / game
    pointer = base / filename
    if filename == "current.json" and not pointer.exists():
        return inputs(game), "external"
    manifest = json.loads(pointer.read_bytes())
    if manifest["game"] != game or not re.fullmatch("[a-f0-9]{32}", manifest["revision"]):
        raise ValueError("wrong game")
    paths = {}
    for key, generation in manifest["files"].items():
        if key not in SOURCES or not re.fullmatch("[a-f0-9]{32}", generation):
            raise ValueError("invalid snapshot")
        paths[key] = base / generation / key
    return paths, manifest["revision"]


def lookup(game, query, source="all", limit=5, page=1, override=None):
    if game not in api.FOLDERS or source not in ("all", *SOURCES) or not 1 <= limit <= 20 or not 1 <= page <= 100:
        raise ValueError("invalid options")
    q = query.strip()
    if not q or len(q) > 256 or any(ord(c) < 32 for c in q):
        raise ValueError("invalid query")
    paths, revision = snapshot(game)
    if override:
        paths.update(override)
    offset = (page - 1) * limit
    statuses, hits, more = {}, [], []
    guid = q.lower() if re.fullmatch("[a-fA-F0-9]{32}", q) else q
    keys, ids = [q], [guid]
    selected = list(inputs(game)) if source == "all" else [source]
    needed = set(selected)
    if needed.intersection(("mods", "story", "blueprints")):
        needed.update(("localization", "blueprints"))

    def rows(db, sql, args, join_keys=False):
        # Collect join keys independently of the requested page.
        return db.execute(sql + " limit ?", (*args, 2001 if join_keys else offset + limit + 1))

    def matches(key, path, stack):
        if not path or not path.is_file():
            raise FileNotFoundError()
        if key == "api":
            for item in api.search(game, q, limit=limit + 1, path=path, offset=offset):
                signature = item.get("signature", item["name"])
                if item["id"][4] == "type":
                    ctors = api.search(game, ".ctor", item["name"], 2, path)
                    signature = next((c["signature"] for c in ctors if c["id"][1] == item["id"][1]), signature)
                yield dict(id=item["id"], name=item["name"], signature=signature, dll=item["dll"],
                           file=item.get("file"), line=item.get("line"), match="metadata")
            return
        if key == "installed":
            graph = json.loads(path.read_bytes())
            if graph["graph"]["schema_version"] != 1:
                raise ValueError()
            for n in graph["nodes"]:
                if q.casefold() in (n["label"].casefold(), n["id"].casefold()):
                    yield dict(id=n["id"], name=n["label"], file=n.get("source_file"), enabled=n.get("enabled"), match="name")
            return
        db = stack.enter_context(closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=1)))
        if schema(db) != SCHEMAS[key][2 if game == "KM" else 3]:
            raise ValueError()
        if key == "localization":
            for k, ru, en in rows(db, "select key,ru,en from translations where key=? or ru=? or en=? order by key", (q,q,q), join_keys=True):
                keys.append(k)
                yield dict(id=k, name=(ru or en or "")[:160], match="key" if k == q else "text")
        elif key == "blueprints":
            sql = """select id,name,file,null,null from nodes where id=? or name=?
                     union all select n.id,n.name,n.file,s.path,s.key from strings s join nodes n on n.id=s.src
                     where s.key in (select value from json_each(?))
                     union all select n.id,n.name,n.file,e.path,e.dst from edges e join nodes n on n.id=e.src where e.dst=?"""
            for i, name, file, field, ref in rows(db, sql, (guid,q,json.dumps(keys),guid), join_keys=True):
                match = "reference" if ref == guid and field and len(guid)==32 else "key" if field else "guid" if i == guid else "name"
                if match != "reference":
                    ids.append(i)
                yield dict(id=i, name=name, file=file, field=field, target=ref, match=match)
        elif key == "story":
            sql = """select id,name,file,null,null from objects where id in (select value from json_each(?)) or name=?
                     union all select o.id,o.name,o.file,t.path,t.key from texts t join objects o on o.id=t.src
                     where t.key in (select value from json_each(?))
                     union all select o.id,o.name,o.file,l.path,l.dst from links l join objects o on o.id=l.src where l.dst=?"""
            for i, name, file, field, ref in rows(db, sql, (json.dumps(ids),q,json.dumps(keys),guid)):
                yield dict(id=i, name=name, file=file, field=field, target=ref, match="link" if field else "guid" if i in ids else "name")
        elif key == "mods":
            sql = """select f.mod,f.path,g.line,g.guid from guids g join files f on f.id=g.fileid
                     where g.guid in (select value from json_each(?))
                     union all select f.mod,f.path,r.line,null from refs r join files f on f.id=r.fileid where r.word=?"""
            for mod, file, line, ref in rows(db, sql, (json.dumps(ids),q)):
                yield dict(id=f"{file}:{line}", name=mod, file=file, line=line, target=ref, match="guid" if ref else "word")
        else:
            table = "symbols" if key == "code" and game == "WOTR" else "nodes"
            sql = f"select label,file,line from {table} where label=?"
            if key == "libs":
                sql += " and scope='libs'"
            for label, file, line in rows(db, sql, (q,)):
                yield dict(id=f"{file}:{line}", name=label, file=file, line=line, match="name")

    for key in SOURCES:
        if key not in needed:
            continue
        try:
            with ExitStack() as stack:
                found = list(matches(key, paths.get(key), stack))
            statuses[key] = "ok" if found else "empty"
            if key not in selected:
                continue
            start = 0 if key == "api" else offset
            if len(found) > start + limit:
                more.append(key)
            for row in found[start:start + limit]:
                if row.get("file") and (Path(row["file"]).is_absolute() or ".." in Path(row["file"]).parts):
                    row["file"] = None
                    if key in ("mods", "code", "libs"):
                        row["id"] = sha256(row["id"].encode()).hexdigest()
                if key != "api":
                    row["id"] = [game, key, row["id"]]
                hits.append(dict(source=key, **row))
        except FileNotFoundError:
            statuses[key] = "missing"
        except (ValueError, KeyError, TypeError, sqlite3.Error, OSError):
            statuses[key] = "invalid"
    return dict(version=1, game=game, revision=revision, page=page, more=more, sources=statuses,
                partial=any(v in ("missing","invalid") for v in statuses.values()), results=hits)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("game", choices=api.FOLDERS)
    p.add_argument("query")
    reports = ("effects", "strategy", "strategy-in", "equipment", "ai")
    p.add_argument("--source", default="all", choices=("all", *reports, *SOURCES))
    p.add_argument("--limit", type=int, default=5)
    p.add_argument("--page", type=int, default=1)
    p.add_argument("--text", action="store_true")
    args = vars(p.parse_args())
    if args["source"] in reports:
        from mechanics import search_report
        if args["text"] or args["page"] != 1 or args["limit"] != 5:
            p.error("This source returns one JSON report without pagination")
        try:
            print(json.dumps(search_report(args["game"], args["query"], args["source"])))
        except (ValueError, OSError, KeyError, sqlite3.Error) as exc:
            p.error(str(exc))
        raise SystemExit
    brief = args.pop("text")
    try:
        result = lookup(**args)
    except (ValueError, OSError, KeyError):
        p.error("Invalid arguments or snapshot. Check game, query, limits and current.json.")
    if brief:
        print(result["game"], result["sources"], "more", result["more"])
        for row in result["results"]:
            print(row["source"], row["name"], row.get("signature", row["id"][-1]), row.get("file") or "", row.get("field") or "")
    else:
        print(json.dumps(result))

"""Build a local, versioned WotR or Kingmaker blueprint snapshot."""
import argparse
from collections import deque
from contextlib import closing
import hashlib
import json
import msvcrt
import os
from pathlib import Path
import re
import sqlite3
import sys
from tempfile import TemporaryDirectory
import time

from api import ROOT

FORMAT = 2
CACHE = ROOT / "artifacts/blueprints"
GUID = re.compile(r"[0-9a-fA-F]{32}")


def linked(path):
    return path.is_symlink() or path.is_junction()


def sources(game):
    base = Path(os.environ[game + "_BLUEPRINTS"]).absolute()
    root = base / "blueprints" if game == "WOTR" else base
    if linked(base) or linked(root) or not root.is_dir():
        raise ValueError("missing or linked blueprint root")
    loc = base / "graphify-out/localization.sqlite"
    if linked(loc.parent) or linked(loc) or not loc.is_file():
        loc = None
    return root, loc


def files(directory, extension):
    with os.scandir(directory) as entries:
        ordered = sorted(entries, key=lambda e: e.name)
    for item in ordered:
        if item.name == "graphify-out":
            continue
        if item.is_symlink() or item.is_junction():
            yield Path(item.path), True
        elif item.is_dir(follow_symlinks=False):
            yield from files(item.path, extension)
        elif item.name.lower().endswith(extension) and item.is_file(follow_symlinks=False):
            yield Path(item.path), False


def decode(game, path, doc):
    if not isinstance(doc, dict):
        return None
    if game == "WOTR":
        data = doc.get("Data")
        guid = doc.get("AssetId")
        name = path.stem
    else:
        data = doc
        name, _, guid = path.stem.rpartition(".")
        internal = data.get("m_AssetGuid", guid)
        if not isinstance(internal, str) or internal.lower() != guid.lower():
            return None
    if not isinstance(guid, str) or not GUID.fullmatch(guid) or not isinstance(data, dict):
        return None
    raw = data.get("$type")
    if not isinstance(raw, str) or "," not in raw:
        return None
    kind = raw.split(",", 1)[1 if game == "WOTR" else 0].strip()
    if not name or not kind:
        return None
    return guid.lower(), name, kind, data


def strings(data):
    for field, value in data.items():
        if isinstance(value, dict):
            shared = value.get("Shared")
            key = value.get("m_Key") or (shared.get("stringkey") if isinstance(shared, dict) else None)
            if isinstance(key, str) and key:
                yield field, key, None
        elif isinstance(value, str) and value.startswith("LocalizedString:"):
            key, _, text = value[16:].partition(":")
            if text.startswith("[unknown key:"):
                text = ""
            if key or text:
                yield field, key, text or None


KM_REF = re.compile(r"Blueprint:([0-9a-fA-F]{32}):.*", re.DOTALL)
NON_LINKS = {"$type", "ParentAsset", "m_OwnerString", "m_AssetGuid", "assetguid",
             "ResourceAssetIds", "AssetId", "m_Key", "stringkey"}


def references(game, value, path):
    if isinstance(value, dict):
        for key, child in value.items():
            if key not in NON_LINKS:
                yield from references(game, child, f"{path}.{key}" if path else key)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from references(game, child, f"{path}[{index}]")
    elif isinstance(value, str):
        if game == "WOTR" and value.startswith("!bp_") and GUID.fullmatch(value[4:]):
            yield path, value[4:].lower(), 1
        elif game == "KM" and (match := KM_REF.fullmatch(value)):
            yield path, match[1].lower(), 1
        elif GUID.fullmatch(value):
            yield path, value.lower(), 0


def scan(game, db=None, cancel=None):
    root, loc = sources(game)
    digest = hashlib.sha256(f"{game}:{FORMAT}".encode())
    if loc:
        with loc.open("rb") as stream:
            digest.update(hashlib.file_digest(stream, "sha256").digest())
    counts = dict(found=0, parsed=0, unsupported=0, damaged=0, skipped_links=0)
    for path, skip in files(root, ".jbp" if game == "WOTR" else ".json"):
        if cancel and cancel():
            raise KeyboardInterrupt
        rel = path.relative_to(root).as_posix()
        digest.update(rel.encode() + b"\0")
        if skip:
            digest.update(b"link")
            counts["skipped_links"] += 1
            continue
        counts["found"] += 1
        if counts["found"] % 10000 == 0:
            print(game, "import" if db else "verify", counts["found"], file=sys.stderr, flush=True)
        raw = path.read_bytes()
        digest.update(hashlib.sha256(raw).digest())
        if db is None:
            continue
        try:
            row = decode(game, path, json.loads(raw))
        except (ValueError, RecursionError):
            reason = "damaged"
        else:
            if row:
                guid, name, kind, data = row
                item = db.execute("insert into objects(path,guid,name,kind) values(?,?,?,?)",
                                  (rel, guid, name, kind)).lastrowid
                db.executemany("insert into strings(object_id,field,key,embedded) values(?,?,?,?)",
                               ((item, *s) for s in strings(data)))
                db.executemany("insert into links values(?,?,?,?)",
                               ((item, *ref) for ref in references(game, data, "Data" if game == "WOTR" else "")))
                counts["parsed"] += 1
                continue
            reason = "unsupported"
        counts[reason] += 1
        db.execute("insert into issues values(?,?)", (rel, reason))
    if not counts["found"]:
        raise ValueError("empty dump")
    return digest.hexdigest(), counts, loc


def status(game, verify=False):
    file = CACHE / (game + ".sqlite")
    if not file.exists():
        return dict(game=game, state="missing")
    with closing(sqlite3.connect(file.as_uri() + "?mode=ro", uri=True)) as db:
        meta = json.loads(db.execute("select value from metadata").fetchone()[0])
    if meta["game"] != game or meta["format"] != FORMAT:
        meta["state"] = "incompatible"
    elif verify:
        meta["state"] = "current" if scan(game)[0] == meta["revision"] else "stale"
    else:
        meta["state"] = "unchecked"
    return meta


def build(game, cancel=None, *, expected=None):
    CACHE.mkdir(parents=True, exist_ok=True)
    with (CACHE / (game + ".lock")).open("a+b") as lock, TemporaryDirectory(dir=CACHE) as work:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        temp = Path(work) / "new.sqlite"
        with closing(sqlite3.connect(temp.as_uri(), uri=True)) as db:
            db.executescript("""
                create table objects(id integer primary key, path text unique, guid text, name text, kind text);
                create table strings(object_id integer, field text, key text, embedded text, ru text, en text);
                create table issues(path text primary key, reason text);
                create table metadata(value text);
                create table links(source integer, field text, target text, confirmed integer);
            """)
            revision, counts, loc = scan(game, db, cancel)
            if expected is not None and (counts["parsed"] != expected or counts["found"] != expected or counts["skipped_links"]):
                raise ValueError(f"Incomplete import, previous index retained. Expected {expected}, got {counts}")
            if not counts["parsed"]:
                raise ValueError("no supported objects")
            if loc:
                db.execute("attach database ? as loc", (loc.as_uri() + "?mode=ro",))
                db.execute("""update strings set (ru,en)=(select ru,en from loc.translations t
                              where t.key=strings.key) where key<>''""")
            db.execute("create index by_guid on objects(guid)")
            db.execute("create index outgoing on links(source,confirmed,field)")
            db.execute("create index incoming on links(target,confirmed,source,field)")
            db.execute("create index by_object on strings(object_id)")
            duplicates = db.execute("select count(*) from (select guid from objects group by guid having count(*)>1)").fetchone()[0]
            meta = dict(game=game, format=FORMAT, revision=revision, counts=counts,
                        ambiguous_guids=duplicates, localization=bool(loc),
                        partial=counts["found"] != counts["parsed"] or bool(counts["skipped_links"]))
            db.execute("insert into metadata values(?)", (json.dumps(meta),))
            db.commit()
            if db.execute("pragma main.quick_check").fetchone()[0] != "ok":
                raise ValueError("invalid snapshot")
        if scan(game, cancel=cancel)[0] != revision:
            raise ValueError("dump changed during import")
        if cancel and cancel():
            raise KeyboardInterrupt
        os.replace(temp, CACHE / (game + ".sqlite"))
        return dict(meta, state="current")


def objects(db, action, term, offset, limit, kind=None):
    order = "id"
    if action == "get" or GUID.fullmatch(term):
        condition = "guid=?"
        params = (term.lower(),)
    else:
        db.create_function("fold", 1, str.casefold)
        order = """case when fold(name)=?1 then 0 when fold(kind)=?1 then 1
                   when exists (select 1 from strings s where s.object_id=o.id
                       and ?1 in (fold(coalesce(s.ru,'')),fold(coalesce(s.en,'')),
                                  fold(coalesce(s.embedded,'')))) then 2
                   when instr(fold(name),?1) then 3 else 4 end, id"""
        condition = """instr(fold(name),?1) or instr(fold(kind),?1) or id in (
            select object_id from strings where instr(fold(coalesce(ru,'')),?1)
            or instr(fold(coalesce(en,'')),?1) or instr(fold(coalesce(embedded,'')),?1))"""
        params = (term.casefold(),)
    if kind:
        condition = f"({condition}) and kind=?2"
        params += (kind,)
    rows = db.execute(f"""select id,guid,path,name,kind,
        (select count(*) from objects x where x.guid=o.guid) as definitions
        from objects o where {condition} order by {order} limit ? offset ?""", (*params, limit + 1, offset))
    result = []
    for row in rows:
        record = dict(row)
        item = record.pop("id")
        if action == "get":
            record["strings"] = [dict(s) for s in db.execute(
                "select field,key,embedded,ru,en from strings where object_id=? order by field", (item,))]
        result.append(record)
    return result


def neighbors(db, guid, direction, depth, candidates, offset, limit):
    # Expand a GUID once, retaining every incoming edge including parallel paths.
    queue = deque([(guid, 1)])
    seen = {guid}
    result = []
    truncated = False
    skipped = 0
    predicate = "l.target=?" if direction == "in" else "o.guid=?"
    sql = f"""select o.guid as source,o.path,l.field,l.target,l.confirmed,
        (select count(*) from objects x where x.guid=l.target) as definitions
        from links l join objects o on o.id=l.source where {predicate}
        and l.confirmed=? order by l.source,l.field,l.target"""
    while queue:
        node, level = queue.popleft()
        for row in db.execute(sql, (node, int(not candidates))):
            if skipped < offset:
                skipped += 1
            else:
                state = "unconfirmed" if candidates else (
                    "missing" if not row["definitions"] else
                    "ambiguous" if row["definitions"] > 1 else "resolved")
                result.append(dict(row, depth=level, state=state))
                if len(result) > limit:
                    return result, truncated
            child = row["source"] if direction == "in" else row["target"]
            if candidates or child in seen or (direction == "out" and not row["definitions"]):
                continue
            if level == depth or len(seen) >= 500:
                if not truncated:
                    truncated = db.execute(f"""select 1 from links l join objects o on o.id=l.source
                        where {predicate} and l.confirmed=1 limit 1""", (child,)).fetchone() is not None
                continue
            seen.add(child)
            queue.append((child, level + 1))
    return result, truncated


def query(game, action, term, *, direction="out", depth=1, candidates=False, limit=20, cursor=None,
          revision=None, kind=None):
    if game not in ("WOTR", "KM") or action not in ("search", "get", "refs", "classes", "mechanics"):
        raise ValueError("invalid game or operation")
    if not term.strip() or len(term) > 256 or (action not in ("search", "classes", "mechanics") and not GUID.fullmatch(term)):
        raise ValueError("invalid query or GUID")
    if direction not in ("in", "out") or not 1 <= depth <= 5 or not 1 <= limit <= 100:
        raise ValueError("invalid direction, depth or limit")
    if action != "refs" and (direction != "out" or depth != 1 or candidates):
        raise ValueError("graph options require refs")
    file = CACHE / (game + ".sqlite")
    if not file.is_file():
        raise ValueError("index missing")
    with closing(sqlite3.connect(file.as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        meta = json.loads(db.execute("select value from metadata").fetchone()[0])
        if meta["game"] != game or meta["format"] != FORMAT:
            raise ValueError("incompatible index, rebuild required")
        if revision is not None and revision != meta["revision"]:
            raise ValueError("stale revision")
        scope = [game, meta["revision"], action, term, direction, depth, candidates]
        if action in ("classes", "mechanics"):
            if action == "classes":
                from progressions import class_context
                rows, details = class_context(game, meta["revision"], term)
            else:
                from class_lab import mechanic_context
                rows, details = mechanic_context(game, db, term)
            meta.update(details)
            scope.append(details.get("profileVersion"))
        if kind:
            scope.append(kind)
        token = hashlib.sha256(json.dumps(scope).encode()).hexdigest()
        offset = 0
        if cursor is not None:
            if not re.fullmatch(token + r":[1-9][0-9]{0,8}", cursor):
                raise ValueError("stale or invalid cursor")
            offset = int(cursor.split(":")[1])
        truncated = False
        if action in ("classes", "mechanics"):
            meta["remaining"] = max(0, len(rows) - offset - limit)
            rows = rows[offset:offset + limit + 1]
        elif action == "refs":
            rows, truncated = neighbors(db, term.lower(), direction, depth, candidates, offset, limit)
        else:
            rows = objects(db, action, term, offset, limit, kind)
        more = len(rows) > limit
        return dict(meta, action=action, items=rows[:limit], truncated=truncated or more,
                    next_cursor=f"{token}:{offset + limit}" if more else None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", choices=["KM", "WOTR"])
    actions = parser.add_subparsers(dest="action", required=True)
    for name in ("build", "status", "verify", "search", "get", "refs", "classes", "mechanics"):
        command = actions.add_parser(name)
        if name in ("search", "get", "refs", "classes", "mechanics"):
            command.add_argument("term")
            command.add_argument("--limit", type=int, default=20)
            command.add_argument("--cursor")
            command.add_argument("--revision")
        if name == "refs":
            command.add_argument("--direction", choices=["in", "out"], default="out")
            command.add_argument("--depth", type=int, default=1)
            command.add_argument("--candidates", action="store_true")
    args = parser.parse_args()
    start = time.monotonic()
    try:
        if args.action in ("search", "get", "refs", "classes", "mechanics"):
            result = query(**vars(args))
        else:
            result = build(args.game) if args.action == "build" else status(args.game, args.action == "verify")
    except (KeyboardInterrupt, OSError, ValueError, sqlite3.Error, KeyError) as error:
        print(str(error) or "Cancelled", file=sys.stderr)
        if args.action == "build":
            try:
                print(json.dumps(status(args.game)))
            except (OSError, ValueError, sqlite3.Error, KeyError) as failure:
                print(str(failure), file=sys.stderr)
        sys.exit({"index missing": 3, "incompatible index, rebuild required": 3,
                  "stale revision": 4, "stale or invalid cursor": 5}.get(str(error), 1))
    print(json.dumps(dict(result, seconds=round(time.monotonic() - start, 4)),
                     ensure_ascii=not sys.stdout.isatty()))

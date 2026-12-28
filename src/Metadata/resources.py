"""Local Unity metadata. The published SQLite file is replaced only after a clean build."""
import argparse
import json
import os
from pathlib import Path
import re
import sqlite3
from contextlib import closing

import blueprints as bp
from progressions import _bp_root_dir, _load_doc

GUID = re.compile("[0-9a-fA-F]{32}")
CACHE = bp.CACHE.parent / "resources"


def references(value, field=""):
    if isinstance(value, dict):
        guid = value.get("guid")
        if isinstance(guid, str) and GUID.fullmatch(guid) and ("fileid" in value or "fileID" in value):
            yield field, "unity", guid.lower(), str(value.get("fileid", value.get("fileID")))
        typ = str(value.get("$type", "")).split(",")[0]
        if typ.startswith("UnityEngine.") and isinstance(value.get("name"), str) and value["name"]:
            yield field, typ, value["name"], ""
        for key, child in value.items():
            yield from references(child, f"{field}.{key}" if field else key)
    elif isinstance(value, list):
        for i, child in enumerate(value):
            yield from references(child, f"{field}[{i}]")
    elif isinstance(value, str):
        if value.startswith("Resource:"):
            guid = value.split(":", 2)[1]
            if GUID.fullmatch(guid):
                yield field, "asset", guid.lower(), ""
        elif (field.split(".")[-1] == "AssetId" or re.search(r"ResourceAssetIds\[\d+\]$", field)) and GUID.fullmatch(value):
            yield field, "asset", value.lower(), ""


def packages(game, folder, db):
    db.execute("delete from packages")
    db.execute("delete from issues where stage='package'")
    if game == "KM":
        paths = sorted(folder.glob("*.manifest"))
    else:
        paths = sorted(p for p in folder.glob("*") if p.suffix in (".unit", ".fx", ".animations", ".worldtex"))
    if not paths:
        db.execute("insert into issues values('package',?,?)", (folder.name, "no packages"))
    for path in paths:
        bundle = path.with_suffix("") if game == "KM" else path
        try:
            with bundle.open("rb") as stream:
                if stream.read(8) != b"UnityFS\0":
                    raise ValueError("invalid UnityFS header")
            assets = []
            if game == "KM":
                lines = path.read_text(encoding="utf-8-sig").splitlines()
                if path.name == "Bundles.manifest" and "AssetBundleManifest:" in lines:
                    continue
                if "Assets:" not in lines and "Assets: []" not in lines:
                    raise ValueError("missing Assets section")
                if "Assets:" in lines:
                    for line in lines[lines.index("Assets:")+1:]:
                        if not line.startswith("- "):
                            break
                        assets.append(line[2:])
            guid = bundle.name.removeprefix("resource_").lower()
            key = guid if game == "KM" and bundle.name.startswith("resource_") and GUID.fullmatch(guid) else None
            for asset in assets or [""]:
                db.execute("insert into packages values(?,?,?,?)", (bundle.name, key, asset, Path(asset).stem))
        except (ValueError, OSError) as exc:
            db.execute("insert into issues values('package',?,?)", (bundle.name, str(exc)))


def build(game, source, root, folder, dest, batch=1000, checkpoint=None):
    dest.parent.mkdir(parents=True, exist_ok=True)
    work = dest.with_suffix(".work.sqlite")
    with closing(sqlite3.connect(source.as_uri()+"?mode=ro", uri=True)) as src, closing(sqlite3.connect(work)) as db:
        meta = json.loads(src.execute("select value from metadata").fetchone()[0])
        if meta["game"] != game:
            raise ValueError("wrong game")
        db.executescript("""
          create table if not exists state(revision text, last integer);
          create table if not exists refs(owner text,name text,kind text,path text,field text,type text,id text,fileid text);
          create table if not exists issues(stage text,path text,error text);
          create table if not exists packages(package text,guid text,asset text,stem text collate nocase);
        """)
        state = db.execute("select revision,last from state").fetchone()
        if state and state[0] != meta["revision"]:
            raise ValueError(f"Changed blueprint revision. Archive stale checkpoint {work}")
        if not state:
            db.execute("insert into state values(?,0)", (meta["revision"],))
        last = state[1] if state else 0
        cursor = src.execute("select id,guid,name,kind,path from objects where id>? order by id",(last,))
        while rows := cursor.fetchmany(batch):
            for oid, guid, name, kind, path in rows:
                try:
                    data = _load_doc(game, root, path)
                    refs = list(references(data, "Data" if game == "WOTR" else ""))
                    db.executemany("insert into refs values(?,?,?,?,?,?,?,?)",
                                   [(guid,name,kind,path,*ref) for ref in refs])
                except (ValueError, OSError, RecursionError) as exc:
                    db.execute("insert into issues values('blueprint',?,?)",(path,str(exc)))
            db.execute("update state set last=?", (rows[-1][0],))
            db.commit()
            if checkpoint:
                checkpoint(rows[-1][0])
        packages(game, folder, db)
        db.commit()
        for table, column in (("refs","owner"),("refs","name"),("refs","id"),("packages","guid"),("packages","stem"),("packages","package")):
            db.execute(f"create index if not exists ix_{table}_{column} on {table}({column})")
        counts = {t:db.execute("select count(*) from "+t).fetchone()[0] for t in ("refs","packages","issues")}
        counts["distinctPackages"] = db.execute("select count(distinct package) from packages").fetchone()[0]
        db.commit()
    partial = dest.with_suffix(".partial.sqlite")
    output = partial if counts["issues"] else dest
    work.replace(output)
    if output == dest:
        partial.unlink(missing_ok=True)
    return dict(game=game, revision=meta["revision"], resumedAfter=last, partial=bool(counts["issues"]),
                catalog=output.name, **counts)


def query(game, catalog, action, term, *, kind=None, package=None, fileid=None, ref_type=None):
    with closing(sqlite3.connect(catalog.as_uri()+"?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        issues = [dict(row) for row in db.execute("select * from issues")]
        result = dict(game=game, revision=db.execute("select revision from state").fetchone()[0],
                      partial=bool(issues), issues=issues, results=[])
        if action == "packages":
            sql = "select * from packages where (package=? or asset=? or stem=? or guid=?)"
            params = [term,term,Path(term).stem,term]
        else:
            sql = """select r.*,p.package,p.asset,
                case when p.package is null then 'unresolved'
                     when r.type='asset' then 'manifest' else 'name_candidate' end as resolution
                from refs r left join packages p on
                (r.type='asset' and p.guid=r.id) or
                (r.type like 'UnityEngine.%' and p.stem=r.id)
                where """
            if action == "object":
                sql += "(r.owner=? or r.name=?)"
                params = [term.lower(),term]
            else:
                sql += "r.id=?"
                params = [term.lower() if GUID.fullmatch(term) else term]
            for key, value in (("r.kind",kind),("p.package",package),("r.fileid",fileid),("r.type",ref_type)):
                if value is not None:
                    sql += " and "+key+"=?"
                    params.append(value)
        result["results"] = [dict(row) for row in db.execute(sql,params)]
        if not result["results"] and package and not db.execute(
                "select 1 from packages where package=?", (package,)).fetchone():
            result["issues"].append(dict(stage="query",path=package,error="package not indexed"))
            result["partial"] = True
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("build","object","resource","packages"):
        command = commands.add_parser(action)
        command.add_argument("game", choices=("WOTR","KM"))
        if action != "build":
            command.add_argument("term")
            command.add_argument("--partial", action="store_true")
        if action in ("object","resource"):
            for flag in ("kind","package","fileid","ref-type"):
                command.add_argument("--"+flag)
    args = vars(parser.parse_args())
    game, action = args.pop("game"), args.pop("action")
    dest = CACHE / f"{game}.sqlite"
    try:
        if action == "build":
            folder = Path(os.environ[game+"_PATH"]) / ("Bundles" if game=="WOTR" else "Kingmaker_Data/StreamingAssets/Bundles")
            result = build(game,bp.CACHE/f"{game}.sqlite",_bp_root_dir(game),folder,dest)
        else:
            if args.pop("partial"):
                dest = dest.with_suffix(".partial.sqlite")
            result = query(game,dest,action,**args)
        print(json.dumps(result,indent=2))
    except (OSError, ValueError, KeyError, sqlite3.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

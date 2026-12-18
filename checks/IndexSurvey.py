"""11.1.1: read-only snapshot of local index shapes. No game content in the report."""
import argparse
from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sqlite3
from tempfile import TemporaryDirectory

OUTPUT = Path(__file__).resolve().parents[1] / "artifacts" / "indexes"


def sources(game):
    yield "src", "DECOMPILED", "graphify-out/graph.json"
    if game == "KM":
        yield "symbols", "DECOMPILED", "graphify-out/km.sqlite"
    else:
        yield "libs", "DECOMPILED_LIBS", "graphify-out/libs.sqlite"
        yield "symbols", "BLUEPRINTS", "graphify-out/code.sqlite"
    for key, name in (("blueprints", "bp"), ("localization", "localization"), ("story", "story/story")):
        yield key, "BLUEPRINTS", f"graphify-out/{name}.sqlite"
    yield "decompiled", "REFS", "decompiled/graphify-out/mods.sqlite"
    yield "installed", "REFS", "installed/graphify-out/graph.json"


def sqlite_shape(path):
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        schema = db.execute("select name,sql from sqlite_schema where type='table' order by name").fetchall()
        if not schema:
            raise ValueError("empty database")
        tables = {}
        for name, _ in schema:
            if name.startswith(("sqlite_", "search_")):
                continue
            columns = [r[0] for r in db.execute("select name from pragma_table_info(?)", (name,))]
            quoted = name.replace('"', '""')
            count = db.execute(f'SELECT count(*) FROM "{quoted}"').fetchone()[0]
            tables[name] = {"columns": columns, "rows": count}
        return {"user_version": db.execute("pragma user_version").fetchone()[0],
                "ddl_sha256": sha256(json.dumps(schema).encode()).hexdigest(), "tables": tables}


def graph_shape(path):
    graph = json.loads(path.read_bytes())
    meta = graph["graph"]
    return {"schema": meta.get("schema_version"), "graphify": meta.get("graphify_version"),
            "nodes": len(graph["nodes"]), "links": len(graph["links"])}


def survey(game, overrides=None):
    report = {}
    for key, suffix, relative in sources(game):
        env = game + "_" + suffix
        row = report[key] = {"env": env, "relative": relative}
        if not os.getenv(env):
            row["status"] = "unset"
            continue
        path = (overrides or {}).get(key, Path(os.environ[env]).resolve() / relative)
        try:
            stat = path.stat()
            row["bytes"] = stat.st_size
            row["modified_utc"] = datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat()
            row.update(sqlite_shape(path) if path.suffix == ".sqlite" else graph_shape(path))
            row["status"] = "readable" if path.stat().st_mtime_ns == stat.st_mtime_ns else "changed"
        except FileNotFoundError:
            row["status"] = "missing"
        except (OSError, sqlite3.Error, ValueError, KeyError, TypeError, AttributeError) as error:
            row.update(status="unreadable", error=type(error).__name__)
    return report


def check_missing(game, baseline):
    key = "story"
    row = baseline[key]
    if row["status"] != "readable":
        raise RuntimeError(f"{game}: missing baseline for {key}")
    with TemporaryDirectory(dir=OUTPUT) as folder:
        copy = Path(folder) / "story.sqlite"
        shutil.copy2(Path(os.environ[row["env"]]) / row["relative"], copy)
        if sqlite_shape(copy)["ddl_sha256"] != row["ddl_sha256"]:
            raise RuntimeError("copy schema differs")
        copy.rename(copy.with_suffix(".offline"))
        partial = survey(game, {key: copy})
        if partial[key]["status"] != "missing" or copy.exists():
            raise RuntimeError("missing copy not detected")
        if any(partial[k] != baseline[k] for k in baseline if k != key):
            raise RuntimeError("other sources changed during the test")
        return partial


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-missing", action="store_true")
    args = parser.parse_args()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    failed = False
    for game in ("KM", "WOTR"):
        report = survey(game)
        (OUTPUT / f"{game}.json").write_text(json.dumps(report, indent=2), encoding="utf8")
        for key, row in report.items():
            print(game, key, row["status"], row.get("bytes"), row.get("ddl_sha256", "")[:10],
                  {k:v["rows"] for k,v in row["tables"].items()} if "tables" in row else row.get("nodes"))
            failed |= row["status"] != "readable"
        if args.check_missing and all(x["status"] == "readable" for x in report.values()):
            partial = check_missing(game, report)
            (OUTPUT / f"{game}-offline.json").write_text(json.dumps(partial, indent=2), encoding="utf8")
            print(game, "story missing, other sources unchanged:", len(report)-1)
    raise SystemExit(int(failed))

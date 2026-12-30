"""Offline API index. Build from the Managed directory, never load game code."""
import argparse
from contextlib import closing
from hashlib import file_digest
import json
import os
import re
from pathlib import Path
import sqlite3
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
READER = ROOT / "src/Metadata/bin/Release/net8.0/Metadata.dll"
FOLDERS = {"KM": "Kingmaker_Data", "WOTR": "Wrath_Data"}


def build_reader():
    if READER.is_file() and not (ROOT / "src/Metadata/Metadata.csproj").exists():
        return
    subprocess.run(["dotnet", "build", ROOT / "src/Metadata", "-c", "Release"], check=True)


def managed(game):
    return Path(os.environ[game + "_PATH"]) / FOLDERS[game] / "Managed"


def database(game):
    return ROOT / "artifacts/indexes" / (game + "-api.sqlite")


def read_dll(db, dll):
    host = ROOT / "runtime/dotnet/dotnet.exe"
    with subprocess.Popen([host if host.is_file() else "dotnet", READER, dll], stdout=subprocess.PIPE) as proc:
        try:
            line = proc.stdout.readline()
            if not line:
                raise ValueError(f"Cannot read {dll.name}")
            header = json.loads(line)
            assembly = header["assembly"]
            db.execute("insert into assemblies values(?,?,?)", (assembly, dll.name, header["sha256"]))
            count = methods = 0
            for line in proc.stdout:
                t = json.loads(line)
                count += 1
                methods += len(t["methods"])
                owner = t["name"]
                for group in ("methods", "fields", "properties"):
                    db.executemany("insert into members values(?,?,?,?,?,?)",
                                   ((assembly, owner, group, m["name"], m["signature"], json.dumps(m))
                                    for m in t.pop(group)))
                db.execute("insert into types values(?,?,?,?)",
                           (assembly, owner, owner.split("/")[-1].split(".")[-1], json.dumps(t)))
            if proc.wait() or (count, methods) != (header["types"], header["methods"]):
                raise ValueError(f"Incomplete export of {dll.name}")
        except BaseException:
            proc.kill()
            raise


def build(game, folder, target):
    files = sorted(folder.glob("*.dll"))
    if folder / "Assembly-CSharp.dll" not in files:
        raise FileNotFoundError("Missing Assembly-CSharp.dll")
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as tmp:
        candidate = Path(tmp) / "api.sqlite"
        with closing(sqlite3.connect(candidate)) as db:
            db.executescript("""
                pragma user_version=1;
                create table snapshot(game text);
                create table assemblies(assembly text primary key, file text, sha256 text);
                create table types(assembly text, owner text, name text, data text, primary key(assembly,owner));
                create table members(assembly text, owner text, kind text, name text, signature text, data text);
            """)
            db.execute("insert into snapshot values(?)", (game,))
            for dll in files:
                read_dll(db, dll)
            db.executescript("""
                create index by_type on types(name);
                create index by_owner on types(owner);
                create index by_name on members(name);
                create index by_signature on members(signature);
                create index by_member on members(assembly,owner,name);
            """)
            if db.execute("pragma integrity_check").fetchall() != [("ok",)]:
                raise ValueError("Invalid database")
            print(game, len(files), db.execute("select count(*) from members").fetchone()[0])
        candidate.replace(target)


def source_type(game, assembly, declaring):
    if not assembly.startswith("Assembly-CSharp, ") or "/" in declaring:
        return {"source": "unverified"}
    namespace, _, name = declaring.partition("`")[0].rpartition(".")
    if not re.fullmatch(r"\w+(?:\.\w+)*", namespace) or not name.isidentifier():
        return {"source": "unverified"}
    try:
        root = Path(os.environ[game + "_DECOMPILED"])
        info = (root / "Properties/AssemblyInfo.cs").read_text(encoding="utf-8-sig")
        version = re.search(r'AssemblyVersion\("([\d.]+)"\)', info)
        if not version:
            return {"source": "unverified"}
        if f", Version={version[1]}," not in assembly:
            return {"source": "version_mismatch"}
        relative = f"{namespace}/{name}.cs"
        code = (root / relative).read_text(encoding="utf-8-sig")
    except (KeyError, OSError, UnicodeError):
        return {"source": "unverified"}
    if f"namespace {namespace};" in code:
        for line, text in enumerate(code.splitlines(), 1):
            if re.match(rf"^(?:\w+ )*(?:class|struct|interface|enum) {name}\b", text):
                return {"source": "type_declaration", "file": relative, "line": line}
    return {"source": "unverified"}


def search(game, query, owner=None, limit=20, path=None, offset=0):
    if not query or not 1 <= limit <= 100 or offset < 0 or (owner and offset):
        raise ValueError("Expected a query and limit 1..100")
    with closing(sqlite3.connect((path or database(game)).as_uri() + "?mode=ro", uri=True)) as db:
        if db.execute("pragma user_version").fetchone() != (1,) or db.execute(
                "select game from snapshot").fetchall() != [(game,)]:
            raise ValueError("Wrong API schema or game")
        results = []
        freshness = {}

        def add(assembly, declaring, kind, signature, data, inherited=False):
            file, digest = db.execute("select file,sha256 from assemblies where assembly=?", (assembly,)).fetchone()
            if file not in freshness:
                try:
                    with (managed(game) / file).open("rb") as stream:
                        actual = file_digest(stream, "sha256").hexdigest().upper()
                    freshness[file] = "current" if actual == digest else "stale"
                except (OSError, KeyError):
                    freshness[file] = "missing"
            source = source_type(game, assembly, declaring) if kind == "type" and freshness[file] == "current" else {"source": "unverified"}
            results.append(dict(id=[game, assembly, digest, declaring, kind, signature],
                                inherited=inherited, dll=freshness[file], **source, **json.loads(data)))

        if not owner:
            for row in db.execute("""
                    select assembly,owner,'type',owner,data from types where name=? or owner=?
                    union all
                    select assembly,owner,kind,signature,data from members where name=? or signature=?
                    limit ? offset ?""", (query, query, query, query, limit, offset)):
                add(*row)
            return results

        for assembly, declaring, data in db.execute(
                "select assembly,owner,data from types where owner=? or name=?", (owner, owner)):
            seen = set()
            while len(results) < limit and (assembly, declaring) not in seen:
                for kind, signature, member in db.execute(
                        "select kind,signature,data from members where assembly=? and owner=? "
                        "and (name=? or signature=?)", (assembly, declaring, query, query)):
                    if seen and json.loads(member)["name"] in (".ctor", ".cctor"):
                        continue
                    add(assembly, declaring, kind, signature, member, bool(seen))
                    if len(results) == limit:
                        return results
                seen.add((assembly, declaring))
                t = json.loads(data)
                parent = db.execute("select assembly,owner,data from types where assembly=? and owner=?",
                                    (t["parentAssembly"], t["parentType"])).fetchone()
                if not parent:
                    break
                assembly, declaring, data = parent
        return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("game", choices=FOLDERS)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("build")
    find = actions.add_parser("find")
    find.add_argument("query")
    find.add_argument("--owner")
    find.add_argument("--limit", type=int, default=20)
    args = parser.parse_args()
    if args.action == "build":
        build_reader()
        build(args.game, managed(args.game), database(args.game))
    else:
        print(json.dumps(search(args.game, args.query, args.owner, args.limit), indent=2))

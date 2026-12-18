"""Publish immutable local index generations. External source trees remain read-only."""
from contextlib import closing
from hashlib import file_digest, sha256
import json
import msvcrt
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4

import api
from discovery import inputs, schema, SCHEMAS, snapshot

# Only run the inspected local exporters, never an arbitrary script from a dump.
EXPORTERS = {
    "KM": "21e2698faa6fa0ce64b6d7b436d17ba27ba56f5bc38c2a3cfff0295e5fca0892",
    "WOTR": "3cf9e3b4f28e685d77e0c870e12c4ebd5d48d0d0db2435436a5a8df94825239d",
    "story": "b27df810ea5b4fc243a5e0ab62596a0ab70adc1db3c3adce8fbc483350fd6fcd",
    "installed": "d3f03cf75ed59af6d72d9e0da3f4816b7ba3fddbbca1c0f6ab780eaed7a7e9fb",
    "metadata": "09516d4e207e28a88f45d7cc5e361285db856f1a9c9d5086bef9ad7390318fd7",
}


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def tree(root, extensions, content=False):
    h = sha256()
    def visit(folder):
        with os.scandir(folder) as entries:
            for e in sorted(entries, key=lambda item: item.name):
                if e.is_symlink() or e.is_junction():
                    continue
                if e.is_dir():
                    if e.name != "graphify-out":
                        visit(e.path)
                elif e.name.lower().endswith(extensions):
                    s = e.stat()
                    stamp = digest(Path(e.path)) if content else (s.st_size, s.st_mtime_ns)
                    h.update(json.dumps([os.path.relpath(e.path, root), stamp]).encode())
    visit(root)
    return h.hexdigest()


def fingerprints(game):
    paths = inputs(game)
    managed = api.managed(game)
    bp = paths["blueprints"].parents[1]
    refs = paths["mods"].parents[2]
    src = Path(os.environ[game + "_DECOMPILED"])
    loc = managed.parent / "StreamingAssets/Localization"
    dlls = {f.name: digest(f) for f in sorted(managed.glob("*.dll"))}
    settings = {"umm": digest(managed / "UnityModManager/Params.xml"),
                "mods": tree(managed.parents[1] / "Mods", ("info.json", ".dll"), True)}
    if game == "WOTR":
        low = Path.home() / "AppData/LocalLow/Owlcat Games/Pathfinder Wrath Of The Righteous"
        settings.update(omm=digest(low / "OwlcatModificationManagerSettings.json"),
                        modifications=tree(low / "Modifications", (".json", ".dll"), True))
    blueprint = {"bp.sqlite": digest(paths["blueprints"]), "dump": tree(bp, (".jbp",) if game=="WOTR" else (".json",))}
    translations = {p.name: digest(p) for lang in ("ruRU","enGB") for p in sorted(loc.glob(lang+"*.json"))}
    code = {"src.graph": digest(src / "graphify-out/graph.json"), "source": tree(src, (".cs",))}
    deps = {
        "api": {"managed": sha256(json.dumps(dlls).encode()).hexdigest()},
        "localization": translations, "blueprints": blueprint,
        "story": {**translations, **blueprint},
        "code": {**code, "symbols.sqlite": digest(paths["code"])},
        "mods": {"mod_source": tree(refs / "decompiled", (".cs",)), "mods.sqlite": digest(paths["mods"])},
        "installed": {**settings, **blueprint}
    }
    if game == "WOTR":
        deps["libs"] = {**code, "libraries": tree(paths["libs"].parents[1], (".cs",)), "libs.sqlite": digest(paths["libs"])}
    return deps


def plan(previous, current):
    result = {}
    for name, deps in current.items():
        old = previous.get(name, {})
        changed = sorted(k for k in old.keys() | deps.keys() if old.get(k) != deps.get(k))
        if changed or name not in previous:
            result[name] = changed or ["new"]
    return result


def verify(game, key, path, live=True):
    if key == "installed":
        graph = json.loads(path.read_bytes())
        if graph["graph"]["schema_version"] != 1 or not graph["nodes"]:
            raise ValueError(key)
        return
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro", uri=True)) as db:
        if db.execute("pragma integrity_check").fetchall() != [("ok",)]:
            raise ValueError(key)
        if key == "api":
            if db.execute("select game from snapshot").fetchall() != [(game,)] or db.execute("pragma user_version").fetchone() != (1,):
                raise ValueError(key)
            actual = {f: h.lower() for f,h in db.execute("select file,sha256 from assemblies")}
            if live and actual != {p.name: digest(p) for p in api.managed(game).glob("*.dll")}:
                raise ValueError("API differs from game")
        elif schema(db) != SCHEMAS[key][2 if game == "KM" else 3]:
            raise ValueError("unknown schema " + key)


def exporter(src, folder, key):
    folder.mkdir(parents=True, exist_ok=True)
    script = Path(shutil.copyfile(src, folder / src.name))
    if digest(script) != EXPORTERS[key]:
        raise ValueError("review changed exporter: " + key)
    return script


def rebuild(game, stage, paths, changed, old):
    sources = inputs(game)
    work = stage / "work"
    work.mkdir()
    for key in sorted(changed, key=lambda k: k == "story"):
        reasons = changed[key]
        target = stage / key
        print("Building", key, flush=True)
        if key == "api":
            if not old and sources[key].exists():
                shutil.copyfile(sources[key], target)
                try:
                    verify(game, key, target)
                    continue
                except (ValueError, sqlite3.Error):
                    target.unlink()
            subprocess.run(["dotnet","build",api.ROOT / "src/Metadata"], check=True)
            api.build(game, api.managed(game), target)
        elif key == "localization":
            script = exporter(sources[key].with_name("loc.py"), work, game)
            subprocess.run([sys.executable, "-I", script, "--build"], check=True)
            (work / "localization.sqlite").replace(target)
        elif key == "story":
            for name, file in (("blueprints","bp.sqlite"), ("localization","localization.sqlite")):
                shutil.copyfile(paths[name], work / file)
            script = exporter(sources[key].with_name("build.py"), work / "story", key)
            subprocess.run([sys.executable, "-I", script], check=True)
            (work / "story/story.sqlite").replace(target)
            for topic in ["dialogs", "flags", "quests"] + (["etudes"] if game == "WOTR" else []):
                graph = json.loads((work / "story" / (topic+".json")).read_bytes())
                if not graph["nodes"] or not graph["links"]:
                    raise ValueError(topic)
            (work / "story").rename(stage / "graphs")
        elif key == "installed":
            folder = work / "installed"
            (folder / "graphify-out").mkdir(parents=True)
            src = sources[key].parents[1]
            script = exporter(src / "build.py", folder, key)
            exporter(src / "metadata.ps1", folder, "metadata")
            env = dict(os.environ)
            env[game+"_REFS"] = str(work)
            subprocess.run([sys.executable, "-I", script], env=env, check=True, stdout=subprocess.DEVNULL)
            (folder / "graphify-out/graph.json").replace(target)
        else:
            if old and "missing" not in reasons and not any(r.endswith(".sqlite") for r in reasons):
                raise ValueError("Re-export external index before publishing: " + key)
            shutil.copyfile(sources[key], target)
        verify(game, key, target)
    shutil.rmtree(work)


def refresh(game, apply=False, rollback=False):
    base = api.database(game).parent / game
    pointer = base / "current.json"
    if apply or rollback:
        base.mkdir(parents=True, exist_ok=True)
        with (base / "update.lock").open("a+b") as lock:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            if rollback:
                paths, revision = snapshot(game, "previous.json")
                if set(paths) != set(inputs(game)):
                    raise ValueError("Incomplete backup")
                for key, path in paths.items():
                    verify(game, key, path, live=False)
                with TemporaryDirectory(dir=base) as tmp:
                    candidate = Path(tmp) / "restore.json"
                    shutil.copyfile(base / "previous.json", candidate)
                    candidate.replace(pointer)
                print("Restored", revision)
                return
            return update(game, base, pointer, True)
    return update(game, base, pointer, False)


def update(game, base, pointer, apply):
    old = json.loads(pointer.read_bytes()) if pointer.exists() else {}
    paths, _ = snapshot(game)
    before = fingerprints(game)
    changed = plan(old.get("inputs", {}), before)
    for key in before:
        if not paths.get(key) or not paths[key].exists():
            changed.setdefault(key, ["missing"])
    print(json.dumps({k: v if len(v) < 10 else [f"{len(v)} translation files"] for k,v in changed.items()}))
    if not changed or not apply:
        return changed
    revision = uuid4().hex
    files = dict(old.get("files", {}))
    with TemporaryDirectory(dir=base) as temp:
        stage = Path(temp) / revision
        stage.mkdir()
        for key in changed:
            paths[key] = stage / key
            files[key] = revision
        rebuild(game, stage, paths, changed, old)
        if before != fingerprints(game):
            raise RuntimeError("Inputs changed during build. Retry.")
        manifest = dict(game=game, revision=revision, inputs=before, files=files)
        candidate = Path(temp) / "current.json"
        candidate.write_text(json.dumps(manifest), encoding="utf8")
        if old:
            backup = Path(temp) / "previous.json"
            shutil.copyfile(pointer, backup)
            backup.replace(base / "previous.json")
        stage.rename(base / revision)
        candidate.replace(pointer)
    return changed


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("game", choices=api.FOLDERS)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--apply", action="store_true")
    actions.add_argument("--rollback", action="store_true")
    args = parser.parse_args()
    refresh(args.game, args.apply, args.rollback)

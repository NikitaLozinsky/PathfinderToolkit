"""Prepare local WotR indexes from the game's blueprints.zip, without distributing game data."""
import argparse
from contextlib import closing
import hashlib
import json
import msvcrt
import os
from pathlib import Path
import shutil
import sqlite3
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import blueprints


def extract(archive, output):
    seen = set()
    size = 0
    for info in archive.infolist():
        name = info.filename
        if info.is_dir() or not name.lower().endswith(".jbp"):
            continue
        parts = name.split("/")
        size += info.file_size
        if (any(not p or p.endswith((".", " ")) or os.path.isreserved(p) or "\\" in p or ":" in p for p in parts)
                or name.casefold() in seen or len(seen) >= 1000000 or size > 8 * 1024**3):
            raise ValueError(f"Unsafe, duplicate or oversized blueprint entry: {name}")
        seen.add(name.casefold())
        dest = output.joinpath(*parts)
        dest.parent.mkdir(parents=True, exist_ok=True)
        with archive.open(info) as src, dest.open("xb") as dst:
            shutil.copyfileobj(src, dst)
        if len(seen) % 10000 == 0:
            print("WOTR unpack", len(seen), flush=True)
    if not seen:
        raise ValueError("No .jbp files in blueprints.zip")
    return len(seen)


def import_game(game, cache):
    source = game / "blueprints.zip"
    if not source.is_file() or not (game / "Wrath.exe").is_file():
        raise ValueError("Select a WotR folder with Wrath.exe and blueprints.zip, or use a separate blueprint dump.")
    with source.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256")
    strings = {}
    for key in ("ruRU", "enGB"):
        path = game / "Wrath_Data/StreamingAssets/Localization" / (key + ".json")
        if path.is_file():
            data = path.read_bytes()
            digest.update(key.encode())
            digest.update(hashlib.sha256(data).digest())
            strings[key] = json.loads(data)["strings"]
    cache.mkdir(parents=True, exist_ok=True)
    target = cache / digest.hexdigest()[:16]
    if target.exists():
        loc = target / "graphify-out/localization.sqlite"
        if (blueprints.linked(target) or not (target / "blueprints").is_dir()
                or (strings and (not loc.is_file() or blueprints.linked(loc) or blueprints.linked(loc.parent)))):
            raise ValueError(f"Incomplete or linked cache. Move this folder aside and retry: {target}")
        with ZipFile(source) as archive:
            count = sum(item.filename.lower().endswith(".jbp") for item in archive.infolist())
        return target, count
    with TemporaryDirectory(dir=cache) as work:
        staging = Path(work) / "data"
        with ZipFile(source) as archive:
            count = extract(archive, staging / "blueprints")
        if strings:
            db = staging / "graphify-out/localization.sqlite"
            db.parent.mkdir()
            ru, en = strings.get("ruRU", {}), strings.get("enGB", {})
            with closing(sqlite3.connect(db)) as conn:
                conn.execute("CREATE TABLE translations(key TEXT PRIMARY KEY, ru TEXT, en TEXT)")
                conn.executemany("INSERT INTO translations VALUES (?,?,?)",
                                 ((k, ru.get(k), en.get(k)) for k in sorted(ru.keys() | en.keys())))
                conn.commit()
        print("WOTR blueprints", count, "locales", list(strings), flush=True)
        staging.rename(target)
    return target, count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", type=Path, default=os.environ.get("WOTR_PATH"), help="Directory containing Wrath.exe")
    parser.add_argument("--atlas", action="store_true", help="Also build Story Atlas")
    args = parser.parse_args()
    if not args.game:
        parser.error("Select the game in Pathfinder Toolkit or pass --game")
    from desktop import ARTIFACTS, load_paths, save_paths
    game = args.game.resolve()
    ARTIFACTS.mkdir(exist_ok=True)
    with (ARTIFACTS / "prepare.lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        path, count = import_game(game, ARTIFACTS / "wotr")
        os.environ["WOTR_BLUEPRINTS"] = str(path)
        print(json.dumps(blueprints.build("WOTR", expected=count)), flush=True)
        save_paths({**load_paths(), "WOTR_PATH": str(game), "WOTR_BLUEPRINTS": str(path)})
        if args.atlas:
            import story_atlas
            print(json.dumps(story_atlas.build("WOTR")), flush=True)


if __name__ == "__main__":
    main()

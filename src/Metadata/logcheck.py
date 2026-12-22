"""Offline exception summary for a captured Toolkit session."""
import argparse
from collections import Counter
from contextlib import closing
import hashlib
import json
from pathlib import Path
import re
import sqlite3

import api

LOGS = ("Player.log", "GameLogFull.txt", "Log.txt", "output_log.txt")
ERROR = re.compile(r"(?:[\w.]*Exception\b|SAVINGERROR|\[Error\]|Failed to load\b|Could not load\b)", re.I)
FRAME = re.compile(r"^\s*(?:at )?([\w.+`]+)[.:]([\w<>]+)\s*\(")
START = re.compile(r"^(?:\[Manager\] Initialize\.|Initialize engine version:|\[0[,.]\d+ - Default\]: Swapping particles)")
CATEGORIES = {"assembly": r"FileLoad|BadImageFormat|ReflectionTypeLoad|assembly|\.dll",
              "harmony": r"Harmony|PatchException", "serialization": r"Json|Serializ",
              "resource": r"Resource|AssetBundle|FileNotFound",
              "object": r"NullReference|MissingReference|KeyNotFound|MissingObject"}


def events(path):
    current = None
    with path.open(encoding="utf-8-sig", errors="replace") as stream:
        for line in stream:
            if START.match(line):
                current = None
                yield None
                continue
            body = re.sub(r"^(?:\[[^\]]+\]\s*:?\s*)+", "", line).strip()
            frame = FRAME.match(body)
            if frame and current:
                if len(current["frames"]) < 8:
                    current["frames"].append(frame.groups())
            elif body.startswith(("at ", "--- End of inner", "Rethrow as ")):
                if current and body.startswith("at "):
                    current["partial"] = True
            elif ERROR.match(body) or "[Error]" in line or body.startswith("--->"):
                if not body.startswith("--->"):
                    if current:
                        yield current
                    tag = re.match(r"^\[([A-Za-z_]\w*(?:\.\w+)*)\]", line)
                    mod = tag[1] if tag and tag[1] not in ("Manager", "Error", "Unity", "Default") else None
                    current = dict(log=path.name, possible_mod=mod, errors=[], categories=[], frames=[], partial=False)
                if current:
                    current["errors"].extend(re.findall(r"\b[\w.]*Exception\b", body) or ["Error"])
                    for name, pattern in CATEGORIES.items():
                        if name == "resource" and re.search(CATEGORIES["assembly"], body, re.I):
                            continue
                        if re.search(pattern, body, re.I) and name not in current["categories"]:
                            current["categories"].append(name)
                    current["message"] = current.get("message", "") + body
            elif current and body:
                yield current
                current = None
            if current and not line.endswith("\n"):
                current["partial"] = True
    if current:
        yield current


def collect(folder):
    found = {}
    counts = Counter()
    for name in LOGS:
        path = folder / name
        if not path.is_file() or path.is_symlink():
            continue
        records = []
        for event in events(path):
            if event is None:
                records.clear()
            else:
                records.append(event)
        for event in records:
            message = re.sub(r"(?:[A-Za-z]:[\\/]|/).*", "<path>", event.pop("message"))
            key = hashlib.sha256(json.dumps([event, message]).encode()).hexdigest()
            counts[key] += 1
            found[key] = event
    if not any((folder / name).is_file() and not (folder / name).is_symlink() for name in LOGS):
        raise ValueError("no session logs")
    return found, counts


def diagnose(game, folder, baseline=None):
    records, counts = collect(folder)
    background = collect(baseline)[1] if baseline else Counter()
    index = api.database(game)
    with closing(sqlite3.connect(index.as_uri() + "?mode=ro", uri=True)) as db:
        if db.execute("select game from snapshot").fetchone() != (game,):
            raise ValueError("wrong API index")
        for key, item in records.items():
            item.update(count=counts[key], background=min(background[key], counts[key]),
                        new=max(0, counts[key]-background[key]) if baseline and (baseline / item["log"]).is_file() else None)
            frames = []
            for owner, method in item["frames"]:
                frame = dict(owner=owner, method=method)
                rows = db.execute("""select distinct assembly from members
                    where owner=? and name=? and kind='methods' limit 2""", (owner, method)).fetchall()
                if len(rows) == 1:
                    frame.update(index_assembly=rows[0][0], declaration=api.source_type(game, rows[0][0], owner))
                frames.append(frame)
            item["frames"] = frames
            item["partial"] |= not frames
    return list(records.values())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", choices=["WOTR", "KM"])
    parser.add_argument("session", type=Path)
    parser.add_argument("--baseline", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(diagnose(args.game, args.session, args.baseline), indent=2))
    except (OSError, sqlite3.Error, ValueError):
        parser.error("check session logs and matching API index")

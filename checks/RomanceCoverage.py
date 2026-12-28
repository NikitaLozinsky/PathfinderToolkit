"""Aggregate dialogue evidence without emitting paths, slot names or save contents."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from zipfile import BadZipFile, ZipFile

ROOT = Path(__file__).resolve().parents[1]


def inspect(folder, game):
    routes = {}
    for source in sorted((ROOT / "src/Metadata").glob(f"decisions_{game}*.json")):
        routes.update(json.loads(source.read_bytes()))
    if len(routes) != 8:
        raise ValueError("Expected eight romance routes")
    meta = {}
    for token in routes:
        html = (ROOT / "artifacts/companions" / game / (token + ".html")).read_text(encoding="utf8")
        data = json.JSONDecoder().raw_decode(html, html.index("const data=") + len("const data="))[0]
        if data.get("decisions") != routes[token]:
            raise ValueError(f"Rebuild dossier for {token}")
        meta[token] = data["progress"]
    counts = Counter()
    chapters = Counter()
    hashes = {}
    for path in folder.glob("*.zks"):
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").digest()
        if digest in hashes.values():
            counts["duplicate"] += 1
            hashes[path] = digest
            continue
        hashes[path] = digest
        try:
            with ZipFile(path) as archive:
                if archive.getinfo("player.json").file_size > 128 * 1048576:
                    raise ValueError("Oversized player data")
                player = json.loads(archive.read("player.json"))
        except (BadZipFile, KeyError, ValueError):
            counts["unreadable"] += 1
            continue
        if ("PersistentQuests" in player["m_QuestBook"]) != (game == "KM"):
            raise ValueError("Wrong game")
        chapters[player["Chapter"]] += 1
        answers = player["m_Dialog"].get("SelectedAnswers")
        if not isinstance(answers, list):
            counts["unknown"] += 1
            continue
        selected = set(answers)
        flags = {row["Key"]: row["Value"] for row in player["m_UnlockableFlags"]["m_UnlockedFlags"]}
        stages = {row["Key"]: row["Value"] for row in player.get("EtudesSystem", {}).get("m_EtudesData", [])}
        for token, pairs in routes.items():
            for i, pair in enumerate(pairs, 1):
                a, b = pair["bad"] in selected, pair["good"] in selected
                route = meta[token]
                if a and not b:
                    if game == "KM" and flags.get(route["counter"], 0) < 0:
                        counts[token, i, "locked"] += 1
                    if game == "WOTR" and any(stages.get(route[key]) == "Completed" for key in ("start", "active")):
                        counts[token, i, "ended"] += 1
                counts[token, i, "both" if a and b else "bad" if a else "good" if b else "none"] += 1
    if not chapters:
        raise ValueError("No readable saves")
    if set(folder.glob("*.zks")) != set(hashes):
        raise ValueError("Save inventory changed")
    for path, digest in hashes.items():
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").digest() != digest:
                raise ValueError("Save changed during audit")
    print(game, len(hashes), "files unchanged", dict(sorted(chapters.items())))
    print("duplicate, unreadable, unknown", *(counts[k] for k in ("duplicate", "unreadable", "unknown")))
    print("token pair first second both neither locked ended")
    for token, pairs in routes.items():
        for i in range(1, len(pairs) + 1):
            print(token, i, *(counts[token, i, k] for k in ("bad", "good", "both", "none", "locked", "ended")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", choices=["KM", "WOTR"])
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    inspect(args.folder, args.game)

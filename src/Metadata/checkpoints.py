"""Story checkpoints and decision search in local save libraries."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CATALOG = ROOT / "recipes/checkpoints/wotr.json"
DEFAULT_SAVES = ROOT / "artifacts/saves"
STORY_DLL = ROOT / "src/Story/bin/Release/net8.0-windows/PathfinderStory.dll"


def load_catalog(path=DEFAULT_CATALOG):
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if data.get("schemaVersion") != 1 or data.get("game") != "WOTR":
        raise ValueError("Unsupported checkpoint catalog schema or game")
    return data


def _summarize_gaps(checkpoint, report):
    gaps = []
    candidates = report.get("candidates") or []
    excluded = report.get("excluded") or []
    unknowns = checkpoint["targetSpec"].get("unknownConditions") or []

    if report.get("status") == "no_base_found" or not candidates:
        gaps.append(
            f"Нет подходящей ручной копии для '{checkpoint['id']}' "
            f"(глава {checkpoint['chapterLabel']}, область {checkpoint['area']['name']})."
        )
        if report.get("reason"):
            gaps.append(report["reason"])
        counts = {}
        for item in excluded:
            code = item.get("reasonCode") or "unknown"
            counts[code] = counts.get(code, 0) + 1
        if counts:
            parts = ", ".join(f"{k}={v}" for k, v in sorted(counts.items()))
            gaps.append(f"Причины исключения слотов: {parts}.")
        req_names = [
            f"{'NOT ' if c.get('not') else ''}{c.get('kind')}({c.get('targetName') or c.get('targetGuid')})"
            for c in checkpoint["targetSpec"].get("requiredConditions") or []
        ]
        if req_names:
            gaps.append("Недостающие обязательные условия: " + "; ".join(req_names) + ".")
    else:
        best = candidates[0]
        if not best.get("exactMatch"):
            diffs = best.get("diffs") or []
            if diffs:
                diff_desc = "; ".join(
                    f"{d.get('kind')}:{d.get('targetName') or d.get('targetGuid')} "
                    f"(ожидалось {d.get('expected')}, фактически {d.get('actual')})"
                    for d in diffs
                )
                gaps.append("Лучшая копия имеет несовпадения: " + diff_desc)
            if best.get("unknownCount"):
                gaps.append(
                    "Есть непроверяемые по .zks условия (partial): "
                    + "; ".join(best.get("unknownConditions") or [])
                )
        elif unknowns:
            gaps.append(
                "Точное совпадение по .zks, но часть условий требует проверки после загрузки: "
                + "; ".join(u.get("unknownReason") or u.get("targetName") or "" for u in unknowns)
            )
    return gaps


def rank_checkpoint(checkpoint, saves_dir, *, story_dll=STORY_DLL, limit=5):
    if not story_dll.is_file():
        raise FileNotFoundError(f"Missing PathfinderStory.dll: {story_dll}")
    saves_path = Path(saves_dir)
    if not saves_path.is_dir():
        raise FileNotFoundError(f"Saves directory not found: {saves_path}")

    with NamedTemporaryFile("w", suffix=".json", encoding="utf-8", delete=False) as tmp:
        json.dump(checkpoint["targetSpec"], tmp, ensure_ascii=False, indent=2)
        spec_path = Path(tmp.name)

    try:
        proc = subprocess.run(
            ["dotnet", str(story_dll), "rank", str(spec_path), "--saves", str(saves_path)],
            capture_output=True,
            encoding="utf-8",
        )
    finally:
        spec_path.unlink(missing_ok=True)

    if proc.returncode not in (0, 1) or not proc.stdout.strip():
        raise RuntimeError(f"PathfinderStory rank failed ({proc.returncode}): {proc.stderr.strip()}")

    report = json.loads(proc.stdout)
    candidates = report.get("candidates") or []
    excluded = report.get("excluded") or []
    excluded_summary = {}
    for item in excluded:
        code = item.get("reasonCode") or "unknown"
        excluded_summary[code] = excluded_summary.get(code, 0) + 1

    return {
        "checkpoint": {
            "id": checkpoint["id"],
            "stage": checkpoint["stage"],
            "title": checkpoint["title"],
            "chapter": checkpoint["chapter"],
            "chapterLabel": checkpoint["chapterLabel"],
            "mod": checkpoint["mod"],
            "quest": checkpoint["quest"],
            "romance": checkpoint["romance"],
            "area": checkpoint["area"],
            "expectationSource": checkpoint["expectationSource"],
            "driveMode": checkpoint["driveMode"],
        },
        "status": report.get("status"),
        "scannedCount": report.get("scannedCount", 0),
        "candidateCount": len(candidates),
        "excludedCount": len(excluded),
        "excludedSummary": excluded_summary,
        "bestCandidate": candidates[0] if candidates else None,
        "candidates": candidates[:limit],
        "excludedSample": excluded[:limit],
        "gaps": _summarize_gaps(checkpoint, report),
    }


def list_checkpoints(catalog):
    return {
        "schemaVersion": catalog["schemaVersion"],
        "game": catalog["game"],
        "campaign": catalog["campaign"],
        "checkpoints": [
            {
                "id": cp["id"],
                "stage": cp["stage"],
                "title": cp["title"],
                "chapter": cp["chapter"],
                "chapterLabel": cp["chapterLabel"],
                "mod": cp["mod"],
                "quest": cp["quest"],
                "romance": cp["romance"],
                "area": cp["area"],
                "expectationSource": cp["expectationSource"],
                "driveMode": cp["driveMode"],
                "requiredConditions": len(cp["targetSpec"].get("requiredConditions") or []),
                "unknownConditions": len(cp["targetSpec"].get("unknownConditions") or []),
                "irreversiblePoints": len(cp["targetSpec"].get("irreversiblePoints") or []),
            }
            for cp in catalog["checkpoints"]
        ],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", default=str(DEFAULT_CATALOG))
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("list")
    decision = sub.add_parser("decision", help="Find copies before a choice in a generated companion dossier")
    decision.add_argument("game", choices=("KM", "WOTR"))
    decision.add_argument("token", help="Dossier name, e.g. Kanerah or Arueshalae")
    decision.add_argument("answer", help="GUID of the rejected choice (bad)")
    decision.add_argument("current", help="SHA-256 of the reference copy")
    decision.add_argument("--saves", type=Path)
    r_parser = sub.add_parser("rank")
    r_parser.add_argument("checkpoint_id", nargs="?")
    r_parser.add_argument("--all", action="store_true")
    r_parser.add_argument("--saves", default=str(DEFAULT_SAVES))
    r_parser.add_argument("--limit", type=int, default=5)
    args = parser.parse_args(argv)

    if args.action == "decision":
        folder = args.saves or (DEFAULT_SAVES if args.game == "WOTR" else ROOT / "artifacts/kingmaker/saves")
        try:
            return subprocess.run(["node", Path(__file__).with_name("checkpoint_decision.cjs"),
                                   args.game, args.token, args.answer, args.current, folder]).returncode
        except OSError as exc:
            parser.error(f"Node.js required for decision search: {exc}")

    catalog = load_catalog(args.catalog)
    if args.action == "list":
        print(json.dumps(list_checkpoints(catalog), ensure_ascii=not sys.stdout.isatty(), indent=2))
        return 0

    if not args.all and not args.checkpoint_id:
        parser.error("rank requires <checkpoint_id> or --all")

    selected = catalog["checkpoints"] if args.all else [
        cp for cp in catalog["checkpoints"] if cp["id"] == args.checkpoint_id
    ]
    if not selected:
        print(f"Unknown checkpoint: {args.checkpoint_id}", file=sys.stderr)
        return 2

    results = [rank_checkpoint(cp, args.saves, limit=args.limit) for cp in selected]
    payload = {"game": catalog["game"], "savesDir": str(args.saves), "results": results}
    print(json.dumps(payload, ensure_ascii=not sys.stdout.isatty(), indent=2))
    if not args.all and results[0]["status"] != "ok":
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

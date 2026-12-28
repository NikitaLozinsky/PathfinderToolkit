"""Join a WotR -WeaponModels snapshot to local model references and SingingBlade inputs."""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import sys

from BladeAssets import check

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/Metadata"))
from resources import CACHE, query

BLADE = "c82273d736bd4e38a149cde7e2ad71ca"
FIELD = "Data.m_VisualParameters.m_WeaponModel.AssetId"


def diagnose(weapon):
    issues = list(weapon["issues"])
    if not weapon["attachment"]:
        issues.append("no_attachment")
    surfaces = 0
    for node in weapon["nodes"]:
        for renderer in node["renderers"]:
            surfaces += 1
            mats = renderer["materials"]
            if not mats or None in mats:
                issues.append("missing_material:" + node["path"])
            if any(m and not m["shader"] for m in mats):
                issues.append("missing_shader:" + node["path"])
    if not surfaces:
        issues.append("no_renderer")
    return sorted(set(issues))


def compare(rows, game, catalog):
    assets = check(game / "Mods/SingingBlade", game / "Wrath_Data/Managed")
    problems = assets["errors"].copy()
    found = set()
    revision = None
    for row in rows:
        weapon = row.get("weapon")
        if not weapon:
            problems.append(row["issue"])
            continue
        guid = weapon["guid"]
        if not guid:
            if weapon["nodes"] or "item_mismatch" in weapon["issues"]:
                problems.append("visible_item_unavailable")
            continue
        weapon["issues"] = diagnose(weapon)
        refs = []
        try:
            result = query("WOTR", catalog, "object", guid)
            revision = result["revision"]
            if result["partial"]:
                problems.append("partial_index")
            refs = [r for r in result["results"] if r["field"] == FIELD and r["owner"] == guid]
        except sqlite3.Error as exc:
            problems.append("index_unavailable:" + str(exc))
        row["references"] = refs
        if guid == BLADE:
            row["source"] = "SingingBlade"
            if not any(m and "SingingBlade" in m["name"] for n in weapon["nodes"]
                       for r in n["renderers"] for m in r["materials"]):
                weapon["issues"].append("custom_material_unconfirmed")
        elif refs:
            row["source"] = "game"
        else:
            weapon["issues"].append("no_direct_weapon_reference")
        if weapon["issues"]:
            problems.extend(guid + ":" + i for i in weapon["issues"])
        else:
            found.add(row["source"])
    problems.extend("missing_example:" + key for key in sorted({"SingingBlade", "game"} - found))
    return dict(comparisonComplete={"SingingBlade", "game"} <= found, partial=bool(problems), issues=sorted(set(problems)), revision=revision,
                inputs={k: v["sha256"] for k, v in assets["files"].items()}, rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    args = parser.parse_args()
    report = compare(json.loads(args.snapshot.read_text("utf-8-sig")), Path(os.environ["WOTR_PATH"]),
                     CACHE / "WOTR.sqlite")
    print(json.dumps(report, indent=2))
    sys.exit(int(report["partial"]))

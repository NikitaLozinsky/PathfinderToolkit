"""Replay WotR martial builds against local Class Lab selections, without starting the game."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path
import sqlite3

from class_power import check_triggers, curve, multiclass
from class_lab import Reports, bp, components, default_progression_path, extract_guid

DEFAULT = Path(__file__).resolve().parents[2] / "recipes/class-builds.json"


def requirements(report, feature, stats, known, character, level):
    alternatives = []
    for _, kind, c in components(report, feature):
        if not kind.startswith("Prerequisite"):
            continue
        if kind == "PrerequisiteStatValue":
            passed = stats[c["Stat"]] >= c["Value"]
        elif kind in ("PrerequisiteFeature", "PrerequisiteNoFeature"):
            passed = (extract_guid(c["m_Feature"]) in known) == (kind == "PrerequisiteFeature")
        elif kind == "PrerequisiteClassLevel":
            passed = extract_guid(c["m_CharacterClass"]) == character and level >= c["Level"]
        elif kind in ("PrerequisiteArchetypeLevel", "PrerequisiteNoArchetype"):
            passed = kind == "PrerequisiteNoArchetype"
        else:
            raise ValueError(f"Unsupported prerequisite {kind}")
        if c["Group"] == "Any":
            alternatives.append(passed)
        elif c["Group"] != "All" or not passed:
            raise ValueError(f"{kind} failed")
    if alternatives and not any(alternatives):
        raise ValueError("No alternative prerequisite passed")


def replay(report, index, recipe, character):
    if (recipe["game"] != report.game or report.game != "WOTR" or
            recipe["revision"] != report.revision or report.revision != index["versions"]["blueprintRevision"]):
        raise ValueError("Game or blueprint revision mismatch")
    if character not in ("FighterClass", "BarbarianClass") or recipe["race"] != "HalfOrc":
        raise ValueError("Only base half-orc fighter and barbarian plans are supported")
    cls, = (c for c in index["classes"].values() if c["name"] == character)
    _, raw = report.read(cls["guid"])
    tables = {key: report.read(extract_guid(raw["m_" + key]))[1]["Bonuses"]
              for key in ("BaseAttackBonus", "WillSave", "FortitudeSave", "ReflexSave")}
    basic, = (p for p in index["progressions"].values() if p["name"] == "BasicFeatsProgression")
    grants = defaultdict(list)
    for e in basic["entries"]:
        if index["selections"].get(e["guid"], {}).get("name") == "BasicFeatSelection":
            grants[e["level"]].append(e["guid"])
    for e in index["progressions"][cls["progressionGuid"]]["entries"]:
        grants[e["level"]].append(e["guid"])

    choices = dict(recipe["builds"][character], BasicFeatSelection=recipe["BasicFeatSelection"])
    if not all(isinstance(items, list) and all(isinstance(s, str) for s in items)
               for items in choices.values()):
        raise ValueError("Expected lists of feature names")
    names = {s.split(":")[0] for items in choices.values() for s in items}
    ids = {}
    for name, guid in report.db.execute("select name,guid from objects where name in (" +
                                        ",".join("?" for _ in names) + ")", tuple(names)):
        if name in ids:
            raise ValueError(f"Ambiguous feature {name}")
        ids[name] = guid
    stats = recipe["stats"].copy()
    attributes = {"Strength", "Dexterity", "Constitution", "Intelligence", "Wisdom", "Charisma"}
    if (set(stats) != attributes or recipe["increase"] not in stats or
            any(type(v) is not int or not 7 <= v <= 20 for v in stats.values())):
        raise ValueError("Invalid initial attributes or level increase")
    used, known, saves = Counter(), Counter(), Counter()
    rows = []
    for level in range(1, 21):
        if level % 4 == 0:
            stats[recipe["increase"]] += 1
        stats["BaseAttackBonus"] = tables["BaseAttackBonus"][level]
        selected, automatic = [], []
        for slot in grants[level]:
            info, selection = report.read(slot)
            key = info["name"]
            if slot not in index["selections"]:
                automatic.append(key)
                known[slot] += 1
                continue
            if used[key] >= len(choices.get(key, [])):
                raise ValueError(f"Level {level}: missing {key}")
            pick = choices[key][used[key]]
            used[key] += 1
            name, _, param = pick.partition(":")
            guid = ids.get(name)
            if not guid or "!bp_" + guid not in selection["m_AllFeatures"]:
                raise ValueError(f"Level {level}: {pick} outside {key}")
            _, feature = report.read(guid)
            if param != ("Greatsword" if name == "WeaponMasteryParametrized" else ""):
                raise ValueError(f"Level {level}: unsupported parameter {pick}")
            if (known[guid] >= feature["Ranks"] or
                    (key == "WeaponTrainingSelection" and known[guid]) or
                    (key == "WeaponTrainingRankUpSelection" and not known[guid])):
                raise ValueError(f"Level {level}: invalid rank {pick}")
            try:
                requirements(report, feature, stats, known, cls["guid"], level)
            except ValueError as exc:
                raise ValueError(f"Level {level}: {pick}: {exc}") from exc
            known[guid] += 1
            selected.append(pick)
            for _, kind, c in components(report, feature):
                if kind == "AddStatBonus" and c["Stat"] in ("SaveWill", "SaveReflex", "SaveFortitude"):
                    saves[c["Stat"]] += c["Value"]
        rows.append(dict(heroLevel=level, classLevel=level, casterLevel=None, stats=stats.copy(),
                         automatic=automatic, choices=selected, ranks={n: known[ids[n]] for n in sorted(ids) if known[ids[n]]},
                         basePlusFeatSaves={k: tables[k+"Save"][level] + saves["Save"+k]
                                            for k in ("Will", "Fortitude", "Reflex")}))
    if any(used[k] != len(v) for k, v in choices.items()):
        raise ValueError("Unused choices after level 20")
    return rows


def compare(report, index, recipe, profiles):
    required = {"budget", "party", "difficulty", "rest", "buffs", "targets", "rounds"}
    if set(recipe["conditions"]) != required:
        raise ValueError("Expected conditions: " + ", ".join(sorted(required)))
    sides = []
    warnings = []
    for character, profile in zip(("FighterClass", "BarbarianClass"), profiles, strict=True):
        settings = recipe["profiles"][profile]
        conditions = recipe["conditions"].copy()
        if set(settings) - {"weapon", *conditions}:
            raise ValueError(f"Unknown condition in {profile}")
        weapon = settings["weapon"]
        if weapon["game"] != report.game:
            raise ValueError(f"{profile}: weapon from another game")
        trace = report.trace(weapon["guid"], "equipment")
        root = trace["nodes"][trace["root"]]
        _, raw = report.read(trace["root"])
        if root["kind"] != "BlueprintItemWeapon" or not any(
                link["field"] == "Data.m_Type" and link["name"] == "Greatsword" for link in root["links"]):
            raise ValueError("Expected a greatsword for this comparison")
        conditions.update({k: settings[k] for k in conditions if k in settings})
        if (type(conditions["budget"]) is not int or conditions["budget"] < 0 or
                type(conditions["rounds"]) is not int or conditions["rounds"] < 1 or
                not isinstance(conditions["buffs"], list) or not conditions["targets"] or
                not all(conditions[k] for k in ("party", "difficulty", "rest"))):
            raise ValueError(f"Invalid comparison conditions in {profile}")
        if raw["m_Cost"] > conditions["budget"]:
            warnings.append(f"{profile}: weapon exceeds budget")
        item = dict(game=report.game, guid=root["guid"], name=root["name"], cost=raw["m_Cost"],
                    enchantments=[x["name"] for x in root["links"] if "m_Enchantments[" in x["field"]])
        sides.append(dict(character=character, profile=profile, inputs=dict(conditions, weapon=item),
                          levels=replay(report, index, recipe, character)))
    left, right = (side["inputs"] for side in sides)
    differences = {key: [left[key], right[key]] for key in left if left[key] != right[key]}
    if differences:
        warnings.append("Unequal inputs: " + ", ".join(differences))
    return dict(recipe=recipe, builds=sides, differences=differences, warnings=warnings)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("character", choices=["FighterClass", "BarbarianClass", "compare", "curve", "dip"])
    parser.add_argument("--profiles", nargs=2, metavar=("FIGHTER", "BARBARIAN"))
    parser.add_argument("--recipe", type=Path, default=DEFAULT)
    args = parser.parse_args()
    try:
        recipe = json.loads(args.recipe.read_text(encoding="utf-8-sig"))
        index = json.loads(default_progression_path("WOTR").read_text(encoding="utf8"))
        with closing(sqlite3.connect((bp.CACHE / "WOTR.sqlite").as_uri() + "?mode=ro", uri=True)) as db:
            report = Reports("WOTR", db)
            if args.character in ("compare", "curve", "dip"):
                result = compare(report, index, recipe, args.profiles or ("baseline", "baseline"))
                if args.character == "curve":
                    for build in result["builds"]:
                        build.update(curve(build))
                elif args.character == "dip":
                    reference = json.loads(DEFAULT.read_text(encoding="utf8"))
                    if any(recipe[k] != reference[k] for k in ("BasicFeatSelection", "builds", "conditions", "profiles")):
                        raise ValueError("Use the reference choices and conditions for dip")
                    (guid,), = db.execute("select guid from objects where name='FastMovement'")
                    speed, = [c for _, kind, c in components(report, report.read(guid)[1])
                              if kind == "SpeedBonusInArmorCategory"]
                    if not speed["NoArmor"] or speed["Category"] != ["Heavy"]:
                        raise ValueError("FastMovement restrictions changed")
                    result = dict(recipe=recipe, comparison=multiclass(result, speed["Bonus"]),
                                  triggers=check_triggers(recipe["triggers"]))
            else:
                if args.profiles:
                    parser.error("--profiles requires compare or curve")
                result = dict(recipe=recipe, character=args.character, levels=replay(report, index, recipe, args.character))
        print(json.dumps(result, indent=2))
    except (ValueError, KeyError, OSError, TypeError, AttributeError, sqlite3.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

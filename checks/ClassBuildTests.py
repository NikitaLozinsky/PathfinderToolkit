"""Check the WotR class comparisons against the local progression index and dump."""
import json
import sqlite3
from copy import deepcopy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/Metadata"))
from class_power import check_triggers, curve, multiclass, swing
from class_build import DEFAULT, Reports, bp, compare, replay
from progressions import default_progression_path, diff_class_and_archetype

index = json.loads(default_progression_path("WOTR").read_text(encoding="utf8"))


def changes(archetype):
    rows = diff_class_and_archetype(index, "FighterClass", archetype)["levels"]
    assert sum(x["name"] == "FighterFeatSelection" for row in rows for x in row["retained"]) == 11
    return {row["level"]: ([x["name"] for x in row["removed"]], [x["name"] for x in row["added"]])
            for row in rows if row["hasDifference"]}


two = changes("TwoHandedFighterArchetype")
assert min(two) == 2 and two[2] == (["Bravery"], ["TwoHandedFighterStrongGrip"])
assert two[3] == (["ArmorTraining"], ["TwoHandedFighterOverhandChop"])
assert two[7] == (["ArmorTraining"], ["TwoHandedFighterBackswing"])
mutation = changes("MutationWarriorArchetype")
assert min(mutation) == 3 and mutation[3] == (["ArmorTraining"], ["MutationWarriorMutagenFeature"])
assert mutation[7] == (["ArmorTraining"], ["MutationWarriorDiscoverySelection"])
print("WOTR fighter replacements and retained bonus feats OK")


db = sqlite3.connect((bp.CACHE / "WOTR.sqlite").as_uri() + "?mode=ro", uri=True)
report = Reports("WOTR", db)
assert report.revision == index["versions"]["blueprintRevision"]


def data(name):
    (guid,), = db.execute("select guid from objects where name=?", (name,))
    return report.read(guid)[1]


assert data("FighterClass")["m_BaseAttackBonus"] == data("BarbarianClass")["m_BaseAttackBonus"]
rage = data("StandartRageActivateableAbility")["Components"]
assert any(c.get("SpendType") == "NewRound" and c["m_RequiredResource"] ==
           "!bp_24353fcf8096ea54684a72bf58dedbc9" for c in rage)
for stat in ("Strength", "Dexterity", "Constitution"):
    ability = data("Mutagen" + stat)
    assert ability["ActionType"] == "Standard"
    assert any(c.get("m_RequiredResource") == "!bp_3b163587f010382408142fc8a97852b6"
               and c["m_IsSpendResource"] and c["Amount"] == 1 for c in ability["Components"])
for name, full, first in [("OverhandChop", "Not", "Only"), ("Backswing", "Only", "Not")]:
    bonus, = data("TwoHandedFighter" + name)["Components"]
    assert (bonus["FullAttack"], bonus["FirstAttack"], bonus["CheckTwoHanded"]) == (full, first, True)
print("WOTR attack conditions, rage and mutagen OK")

recipe = json.loads(DEFAULT.read_text(encoding="utf8"))
fighter = replay(report, index, recipe, "FighterClass")
barbarian = replay(report, index, recipe, "BarbarianClass")
for rows in (fighter, barbarian):
    assert len(rows) == 20
    for level, row in enumerate(rows, 1):
        assert row["heroLevel"] == row["classLevel"] == row["stats"]["BaseAttackBonus"] == level
        assert row["casterLevel"] is None and row["stats"]["Strength"] == 18 + level // 4
    assert rows[-1]["basePlusFeatSaves"] == {"Will": 8, "Reflex": 8, "Fortitude": 14}
assert fighter[-1]["ranks"]["WeaponTrainingHeavyBlades"] == 4
assert barbarian[-1]["ranks"]["IncreasedDamageReductionFeature"] == 3

early = deepcopy(recipe)
picks = early["builds"]["FighterClass"]["FighterFeatSelection"]
picks[3], picks[6] = picks[6], picks[3]
try:
    replay(report, index, early, "FighterClass")
except ValueError as exc:
    assert "Level 6: CriticalFocus: PrerequisiteStatValue" in str(exc), exc
else:
    raise AssertionError("CriticalFocus accepted at BAB 6")

changed = deepcopy(recipe)
changed["BasicFeatSelection"][5] = "PointBlankShot"
updated = replay(report, index, changed, "FighterClass")
assert fighter[:10] == updated[:10]
for old, new in zip(fighter[10:], updated[10:]):
    assert old["basePlusFeatSaves"]["Will"] - new["basePlusFeatSaves"]["Will"] == 2
    assert "PointBlankShot" in new["ranks"] and "IronWill" not in new["ranks"]
print("WOTR two 20-level builds, early rejection and recalculation OK")

baseline = compare(report, index, recipe, ["baseline", "baseline"])
assert not baseline["warnings"] and not baseline["differences"]
assert [s["levels"] for s in baseline["builds"]] == [fighter, barbarian]
mixed = compare(report, index, recipe, ["baseline", "optimized"])
assert set(mixed["differences"]) == {"weapon"} and mixed["warnings"]
left, right = mixed["differences"]["weapon"]
assert (left["cost"], right["cost"]) == (50, 400)
assert right["enchantments"] == ["Masterwork"]
other = deepcopy(recipe)
other["profiles"]["optimized"].update(difficulty="Hard", budget=100)
unequal = compare(report, index, other, ["baseline", "optimized"])
assert "difficulty" in unequal["differences"] and len(unequal["warnings"]) == 2
other["profiles"]["optimized"]["weapon"]["game"] = "KM"
try:
    compare(report, index, other, ["baseline", "optimized"])
except ValueError as exc:
    assert "another game" in str(exc)
else:
    raise AssertionError("Accepted KM weapon")

fighter_curve, barbarian_curve = [curve(b)["levels"] for b in baseline["builds"]]
for rows in (fighter_curve, barbarian_curve):
    assert [r["level"] for r in rows if r["extraAttack"]] == [6, 11, 16]
assert fighter_curve[4]["attacks"] == [10] and fighter_curve[5]["attacks"] == [11, 6]
assert fighter_curve[4]["targets"][0]["firstRound"] == 8.47
assert fighter_curve[5]["targets"][0]["series"] == 43.89
assert fighter_curve[5]["hp"] == 52 and barbarian_curve[5]["hp"] == 59
assert fighter_curve[5]["ac"] == 13 and fighter_curve[5]["saves"]["Fortitude"] == 7
assert fighter_curve[13]["fortitudeDC"] == {"StaggeringCriticalFeature": 24}
assert swing(0, 30, 10, 0, False)["critical"] == 0
assert swing(0, 30, 10, 0, True)["critical"] == 0.05
assert swing(40, 10, 10, 0, False)["miss"] == 0.05
assert curve(mixed["builds"][1])["levels"][5]["attacks"] == [11, 6]
print("WOTR full attacks, saves, critical rolls and damage OK")
speed = data("FastMovement")["Components"][0]
assert speed["Bonus"] == 10 and speed["NoArmor"] and speed["Category"] == ["Heavy"]
five, six = multiclass(baseline, speed["Bonus"])["levels"]
assert five["pure"]["attacks"] == [10] and five["mixed"]["attacks"] == [9]
assert five["mixed"]["hp"] == 45 and five["pure"]["hp"] == 44
assert five["mixed"]["saves"]["Fortitude"] == 8 and five["pure"]["saves"]["Fortitude"] == 6
assert six["mixed"]["attacks"] == six["pure"]["attacks"] == [11, 6]
assert six["mixed"]["meanHit"] == six["pure"]["meanHit"] == 14
assert six["mixed"]["saves"] == {"Will": 2, "Reflex": 3, "Fortitude": 8}
edges = recipe["triggers"]
assert not any(check_triggers(edges).values())
loop = check_triggers(edges + [["SpendRage", "NewRound"]])
assert loop["cycle"] == ["NewRound", "SpendRage", "NewRound"] and not loop["observed"]
direct = ["WeaponTrainingHeavyBlades", "WeaponGroupAttackBonus"]
double = check_triggers(edges + [direct, [direct[0], "RankAgain"], ["RankAgain", direct[1]]])
assert double["repeatedEdges"] == [direct] and double["convergingPaths"] == [direct]
assert not double["cycle"]
print("WOTR equal-level dip, scaling and trigger paths OK")
db.close()
print("WOTR equal inputs, equipment diff, budget and game boundaries OK")

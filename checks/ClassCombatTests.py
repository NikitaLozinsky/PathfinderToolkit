"""Static WotR examples from docs/CLASS_LAB.md. Run without -O."""
import json
import os
from pathlib import Path

classes = Path(os.environ["WOTR_BLUEPRINTS"]) / "blueprints/Classes"
source = Path(os.environ["WOTR_DECOMPILED"])
pool = classes / "Magus/ArcanePool"
mode = classes / "Magus/SpellCombat"


def blueprint(folder, name):
    return json.loads((folder / (name + ".jbp")).read_text(encoding="utf-8-sig"))


def component(data, kind):
    result, = (c for c in data["Components"] if c["$type"].endswith(", " + kind))
    return result


grant = component(blueprint(pool, "ArcanePoolFeature")["Data"], "AddAbilityResources")
assert grant["RestoreAmount"] and not grant["RestoreOnLevelUp"]
assert grant["m_Resource"] == "!bp_" + blueprint(pool, "ArcanePoolResourse")["AssetId"]
toggle = blueprint(mode, "SpellCombatAbility")
facts = component(blueprint(mode, "SpellCombatFeature")["Data"], "AddFacts")
assert "!bp_" + toggle["AssetId"] in facts["m_Facts"]
assert not facts["DoNotRestoreMissingFacts"] and not toggle["Data"]["DoNotTurnOffOnRest"]

# Two grants of one resource. Removing the first must leave the shared entry.
collection = (source / "Kingmaker.UnitLogic/UnitAbilityResourceCollection.cs").read_text(encoding="utf-8-sig")
assert "unitAbilityResource.Retain();" in collection
assert "resource.Release();" in collection and "if (resource.RetainCount < 1)" in collection
assert collection.index("resource.RetainCount < 1") < collection.index("m_Resources.Remove(blueprint)")
print("WOTR lifecycle: resource retention and toggle checked")


def capacity(folder, name, owner, stat, bonus):
    resource = blueprint(folder, name)
    data = resource["Data"]
    scale = data["m_MaxAmount"]
    assert scale["m_ClassDiv"] == ["!bp_" + blueprint(classes / owner, owner + "Class")["AssetId"]]
    assert scale["IncreasedByStat"] and scale["ResourceBonusStat"] == stat
    assert scale["IncreasedByLevelStartPlusDivStep"] and not scale["IncreasedByLevel"]
    assert not data["m_UseMax"] and 4 >= scale["StartingLevel"]
    steps = (4 - scale["StartingLevel"]) * scale["PerStepIncrease"] // scale["LevelStep"]
    return resource["AssetId"], scale["BaseValue"] + bonus + max(
        scale["StartingIncrease"] + steps, scale["MinClassLevelIncrease"])


def spend(folder, name, resource):
    data = blueprint(folder, name)["Data"]
    logic = component(data, "AbilityResourceLogic")
    assert logic["m_IsSpendResource"] and not logic["CostIsCustom"]
    assert logic["m_RequiredResource"] == "!bp_" + resource
    return logic["Amount"]


def series(limit, costs):
    amount = limit
    results = []
    for cost in costs:
        if cost is None:  # Full rest
            amount = limit
            results.append((None, amount))
            continue
        allowed = amount >= cost
        if allowed:
            amount -= cost
        results.append((allowed, amount))
    return results


arcane, magus = capacity(pool, "ArcanePoolResourse", "Magus", "Intelligence", 3)
hands = classes / "Paladin/LayOnHands"
healing, paladin = capacity(hands, "LayOnHandsResource", "Paladin", "Charisma", 2)
weapon = spend(pool, "ArcaneWeaponSwitchAbility", arcane)
heal = spend(hands, "LayOnHandsSelf", healing)
channel = spend(hands.parent / "ChannelEnergyPaladin", "ChannelEnergyPaladinHeal", healing)
assert (magus, paladin, weapon, heal, channel) == (5, 4, 1, 1, 2)
assert series(magus, [weapon] * 6) == [(True, n) for n in (4, 3, 2, 1, 0)] + [(False, 0)]
assert series(paladin, [channel, heal, channel, heal, heal]) == [
    (True, 2), (True, 1), (False, 1), (True, 0), (False, 0)]
restore = collection
assert "restoreFull ? maxAmount" in restore and "restoreFull: true" in restore
assert series(magus, [weapon] * 6 + [None, weapon])[-2:] == [(None, 5), (True, 4)]
assert series(paladin, [channel, channel, heal, None, channel])[-2:] == [(None, 4), (True, 2)]
print("WOTR level 4: Magus 5, Paladin 4, exhaustion and fresh pools checked")

power = classes.parent / "Feats/PowerAttack"
feat = blueprint(power, "PowerAttackFeature")["Data"]
switch = blueprint(power, "PowerAttackToggleAbility")
assert "!bp_" + switch["AssetId"] in component(feat, "AddFacts")["m_Facts"]
assert switch["Data"]["IsOnByDefault"] and switch["Data"]["ActivationType"] == "Immediately"
effect = blueprint(power, "PowerAttackBuffEffect")["Data"]
assert component(effect, "WeaponParametersAttackBonus")["AttackBonus"] < 0
assert component(effect, "WeaponParametersDamageBonus")["DamageBonus"] > 0
assert blueprint(pool, "ArcaneWeaponSwitchAbility")["Data"]["ActionType"] == "Swift"

# One explicit attack order each round. Target changes are included in that order.
for targets, fighter_modes, expected in [("AAA", (False, False, False), (4, 1, 0)),
                                         ("ABC", (True, True, False), (4, 1, 2))]:
    changes = sum(a != b for a, b in zip(targets, targets[1:]))
    switches = sum(a != b for a, b in zip((True,) + fighter_modes, fighter_modes))
    assert (len(targets) + switches, switches, changes) == expected
    for remaining, orders in [(1, 4), (0, 3)]:
        assert len(targets) + int(remaining >= weapon) == orders
print("WOTR three-round plans: single target and group checked")

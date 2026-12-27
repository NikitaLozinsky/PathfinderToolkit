"""Static, unbuffed WotR greatsword benchmarks for class_build.py."""


from graphlib import CycleError, TopologicalSorter


def check_triggers(edges):
    incoming, repeated = {}, []
    for edge in edges:
        if not isinstance(edge, list) or len(edge) != 2 or not all(isinstance(x, str) and x for x in edge):
            raise ValueError("Expected pairs of trigger and effect names")
        source, effect = edge
        parents = incoming.setdefault(effect, [])
        if source in parents:
            repeated.append(edge)
        else:
            parents.append(source)
    # Check convergence only for acyclic graphs. Two paths warrant review, not a second bonus.
    origins, overlaps = {}, []
    try:
        for effect in TopologicalSorter(incoming).static_order():
            roots = set()
            for parent in incoming.get(effect, ()):
                for root in sorted(roots & origins[parent]):
                    overlaps.append([root, effect])
                roots.update(origins[parent])
            origins[effect] = roots or {effect}
        cycle = []
    except CycleError as exc:
        cycle = exc.args[1]
    return dict(cycle=cycle, repeatedEdges=repeated, convergingPaths=overlaps, observed=False)


def swing(attack, ac, damage, focus, mastery):
    # Confirmation uses a direct comparison, unlike the initial attack roll.
    hit = min(19, max(1, 21 + attack - ac)) / 20
    threat = min(hit, 0.1)
    confirm = 1 if mastery else min(20, max(0, 21 + attack + focus - ac)) / 20
    critical = threat * confirm
    return dict(attack=attack, miss=round(1-hit, 4), critical=round(critical, 4),
                expected=damage * (hit + critical * (2 if mastery else 1)))


def curve(build):
    inputs = build["inputs"]
    weapon = inputs["weapon"]
    if (weapon["name"] not in ("StandardGreatsword", "MasterworkGreatsword") or
            inputs["buffs"] or inputs["party"] != "solo" or inputs["difficulty"] != "Core"):
        raise ValueError("Curve requires solo Core, no buffs and a standard or masterwork greatsword")
    die = {"FighterClass": 10, "BarbarianClass": 12}[build["character"]]
    result = []
    for row in build["levels"]:
        level, ranks = row["heroLevel"], row["ranks"]
        mod = {k: (v - 10) // 2 for k, v in row["stats"].items()}
        bab = row["stats"]["BaseAttackBonus"]
        strength = mod["Strength"]
        if strength < 0:
            raise ValueError("Benchmark requires nonnegative Strength modifier")
        training = ranks.get("WeaponTrainingHeavyBlades", 0)
        attack = bab + strength + training + int("Masterwork" in weapon["enchantments"])
        damage = 7 + 3 * strength // 2 + training
        hp = die + (level-1) * (die//2 + 1) + level * mod["Constitution"]
        if "Toughness" in ranks:
            hp += max(3, level)
        saves = {key: row["basePlusFeatSaves"][key] + mod[stat] for key, stat in
                 (("Will", "Wisdom"), ("Reflex", "Dexterity"), ("Fortitude", "Constitution"))}
        effects = {name: 10 + bab for name in ("StaggeringCriticalFeature", "BlindingCriticalFeature")
                   if name in ranks}
        attacks = list(range(attack, attack - bab, -5))
        targets = []
        for target in inputs["targets"]:
            if type(target["ac"]) is not int or type(target["count"]) is not int or target["count"] < 1:
                raise ValueError("Expected integer AC and positive target count")
            rolls = [swing(a, target["ac"], damage, 4 if "CriticalFocus" in ranks else 0,
                           "WeaponMasteryParametrized" in ranks) for a in attacks]
            expected = sum(r["expected"] for r in rolls)
            targets.append(dict(target=target, rolls=rolls, firstRound=round(expected, 4),
                                series=round(expected * inputs["rounds"], 4)))
        previous = result[-1]["attacks"] if result else []
        result.append(dict(level=level, attacks=attacks, extraAttack=bool(previous and len(attacks)>len(previous)),
                           meanHit=damage, hp=hp, ac=10 + mod["Dexterity"] + int("Dodge" in ranks),
                           saves=saves, fortitudeDC=effects, choices=row["choices"], targets=targets))
    return dict(levels=result, scope="stationary full attacks against one surviving target per AC; no armor",
                excluded=["rage and stances", "Power Attack and Combat Expertise", "Hammer the Gap chains",
                          "cleave, kills and reactions", "conditional defenses, DR and status effects",
                          "racial, background and difficulty modifiers"])

def multiclass(comparison, speed):
    """One barbarian level at hero level 5, then resume fighter."""
    fighter, barbarian = comparison["builds"]
    first = barbarian["levels"][0]
    if not {"RageFeature", "FastMovement"}.issubset(first["automatic"]):
        raise ValueError("Barbarian level 1 grants changed")
    if comparison["warnings"] or fighter["inputs"]["weapon"]["name"] != "StandardGreatsword":
        raise ValueError("Use equal baseline inputs for the dip benchmark")
    pure = curve(fighter)["levels"]
    pairs = []
    for level in (5, 6):
        base = fighter["levels"][level-1]
        previous = fighter["levels"][level-2]
        if base["choices"][0] != ("CleavingFinish" if level == 5 else "GreaterTrip"):
            raise ValueError("Dip benchmark needs the reference feat order")
        # Keep hero feats at odd levels. Only the fighter class track is delayed.
        mixed = dict(previous, heroLevel=level, stats=base["stats"].copy(),
                     choices=base["choices"][:1] if level == 5 else ["WeaponTrainingHeavyBlades"],
                     ranks=previous["ranks"].copy())
        if level == 5:
            mixed["ranks"]["CleavingFinish"] = 1
        mixed["stats"]["BaseAttackBonus"] = previous["stats"]["BaseAttackBonus"] + first["stats"]["BaseAttackBonus"]
        mixed["basePlusFeatSaves"] = {k: v + first["basePlusFeatSaves"][k]
                                     for k, v in previous["basePlusFeatSaves"].items()}
        pairs.append(dict(heroLevel=level, fighterLevels=level-1, barbarianLevels=1,
                          pure=pure[level-1], mixed=mixed))
    mixed_rows = curve(dict(fighter, levels=[fighter["levels"][3]] + [p["mixed"] for p in pairs]))["levels"][1:]
    for pair, row in zip(pairs, mixed_rows):
        # The fifth level grants 7 HP from d12 instead of 6 from d10.
        row["hp"] += 1
        pair["mixed"] = row
    return dict(levels=pairs, speedBonusFeet=speed, gained=first["automatic"],
                delayed={"WeaponTrainingHeavyBlades": [5, 6], "GreaterTrip": [6, 7], "BraveryRank2": [6, 7]},
                scope="fighter 4 / barbarian 1 / fighter +1, no rage, no heavy armor")

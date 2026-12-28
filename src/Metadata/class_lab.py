"""Static Class Lab reports over the per-game progression and blueprint indexes."""
import argparse
from contextlib import closing
import json
import sqlite3

from mechanics import Reports, bp, extract_guid
from progressions import _resolve_entity, _short_type, _annotate_grant, default_progression_path


def components(report, data):
    for i, component in enumerate(data.get("Components") or []):
        yield report.prefix + f"Components[{i}]", _short_type(component.get("$type")), component


def facts(report, data):
    for path, kind, component in components(report, data):
        if kind == "AddFacts":
            key = report.ref + "Facts"
            for i, value in enumerate(component.get(key) or []):
                yield f"{path}.{key}[{i}]", extract_guid(value)


def dossier(report, index, character):
    matches = _resolve_entity(index["classes"], character)
    if len(matches) != 1:
        raise ValueError("Expected one class, use its GUID")
    cls = matches[0]
    source, data = report.read(cls["guid"])
    progression = index["progressions"][cls["progressionGuid"]]
    book = report.spellbook(cls["guid"], index=index)
    levels = {}
    nodes, unresolved = {}, []
    prefix = report.prefix
    for n in range(1, 21):
        levels[n] = {"stats": {}, "grants": []}
    for stat in ("BaseAttackBonus", "FortitudeSave", "ReflexSave", "WillSave"):
        key = report.ref + stat
        guid = extract_guid(data.get(key))
        try:
            table, values = report.read(guid)
            bonuses = values["Bonuses"]
            for n, row in levels.items():
                row["stats"][stat] = dict(source=table, reference=prefix + key,
                    field=f"{prefix}Bonuses[{n}]", total=bonuses[n], delta=bonuses[n]-bonuses[n-1])
        except (ValueError, OSError, KeyError, IndexError):
            unresolved.append(dict(field=prefix + key, guid=guid, reason="incomplete_stat_table"))
    for row in book.pop("levels", []):
        levels[row["classLevel"]]["casting"] = row

    def expand(guid, ancestors, field):
        if guid in ancestors or len(ancestors) >= 16:
            unresolved.append(dict(guid=guid, field=field, chain=ancestors,
                                   reason="cycle" if guid in ancestors else "depth"))
            return
        if guid in nodes:
            return
        try:
            info, raw = report.read(guid)
            nodes[guid] = info
            kind = _short_type(raw.get("$type"))
            info["kind"] = kind
            if kind == "BlueprintAbility":
                result = report.effects(guid, include_code=False)
                info["effects"] = result["nodes"][guid]["mechanics"]
                for target in result["nodes"].values():
                    for link in target["links"]:
                        if link.get("status") in ("missing", "limit", "unreadable"):
                            unresolved.append(dict(link, owner=target["guid"]))
                return
            if guid in index["selections"]:
                options = {}
                for key in ("AllFeatures", "Features"):
                    key = report.ref + key
                    for i, value in enumerate(raw.get(key) or []):
                        target = extract_guid(value)
                        option = index["features"].get(target, {})
                        path = f"{prefix}{key}[{i}]"
                        if not option:
                            unresolved.append(dict(owner=guid, field=path, guid=target, reason="unindexed_option"))
                        options.setdefault(target, dict(guid=target, name=option.get("name"),
                            guaranteed=False, fields=[]))["fields"].append(path)
                info["options"] = list(options.values())
            info["proficiencies"] = {path: comp for path, name, comp in components(report, raw)
                                     if name in ("AddProficiencies", "ArcaneArmorProficiency")}
            children = {}
            for path, target in facts(report, raw):
                children.setdefault(target, []).append(path)
                expand(target, ancestors + [guid], path)
            info["facts"] = [dict(guid=k, fields=v) for k, v in children.items()]
            if kind not in ("BlueprintFeature", "BlueprintFeatureSelection"):
                unresolved.append(dict(guid=guid, field=field, reason="partial_" + kind))
        except (ValueError, KeyError, OSError) as exc:
            unresolved.append(dict(guid=guid, field=field, chain=ancestors, reason=str(exc)))

    seen = {}
    for entry in progression["entries"]:
        n, guid = entry["level"], entry["guid"]
        if (n, guid) in seen:
            seen[n, guid]["otherReferences"].append(entry["fieldPath"])
            continue
        grant = dict(_annotate_grant(index, entry), otherReferences=[])
        seen[n, guid] = grant
        levels.setdefault(n, {"grants": []})["grants"].append(grant)
        expand(guid, [], entry["fieldPath"])
    return dict(character=source, progression={k: progression[k] for k in ("guid", "name", "path")},
                base={prefix+k: data.get(k) for k in ("HitDie", "SkillPoints", "ClassSkills")},
                book=book, levels=levels, nodes=nodes, unresolved=unresolved,
                scope="base class; direct progression, AddFacts, unselected options and ability actions")


def coverage(report, index):
    from class_registry import default_registry_path
    from progressions import _extract_level_entries

    registry = json.loads(default_registry_path(report.game).read_text(encoding="utf8"))
    for snapshot in (registry, index):
        if snapshot["game"] != report.game or snapshot["versions"]["blueprintRevision"] != report.revision:
            raise ValueError("Rebuild class registry and progressions for this index")
    rows = []
    for entry in registry["classes"]:
        guid = entry["guid"]
        row = dict(guid=guid, name=entry["name"], category=entry["category"])
        rows.append(row)
        try:
            result = dossier(report, index, guid)
            progression = result["progression"]["guid"]
            _, raw = report.read(guid)
            if extract_guid(raw.get(report.ref + "Progression")) != progression:
                raise ValueError("Progression differs from class blueprint")
            _, data = report.read(progression)
            expected = _extract_level_entries(data, report.game, "LevelEntries", report.prefix)
            actual = {field: (level, grant["guid"]) for level, level_data in result["levels"].items()
                      for grant in level_data["grants"]
                      for field in [grant["fieldPath"], *grant["otherReferences"]]}
            original = {x["fieldPath"]: (x["level"], x["guid"]) for x in expected}
            changed = sorted(k for k in original.keys() | actual.keys() if original.get(k) != actual.get(k))
            row.update(status="partial" if result["unresolved"] or changed else "ok",
                       changed=changed, unresolved=result["unresolved"], grants=len(actual))
        except (KeyError, ValueError, OSError, IndexError) as exc:
            row.update(status="gap", reason=f"{type(exc).__name__}: {exc}")
    return dict(classes=rows, versions=registry["versions"],
                scope="dump only; DLC entitlement and runtime availability unknown")


def classify(report, data, function):
    wrath = report.game == "WOTR"
    for path, kind, comp in components(report, data):
        if function == "resource-spend":
            flag = report.ref + "IsSpendResource"
            key = report.ref + "RequiredResource"
            resource = extract_guid(comp.get(key))
            if kind != "AbilityResourceLogic" or comp.get(flag) is not True or not resource:
                continue
            yield dict(field=path + "." + flag, component=kind, trigger="ability use",
                       conditions="spending enabled; actual cost evaluated at runtime",
                       cost=dict(resource=resource, field=path+"."+key, base=comp.get("Amount", 1),
                                 amountField=path+".Amount" if "Amount" in comp else None,
                                 custom=comp.get("CostIsCustom", False),
                                 modifiers=comp.get("ResourceCostIncreasingFacts", [])),
                       result="Resources.Spend", reason="Enabled resource logic with a required resource",
                       code=["AbilityData", "AbilityResourceLogic", "UnitAbilityResourceCollection"]
                            + (["AbilityCastRateUtils"] if wrath else []),
                       engine=dict(entry="AbilityData.Spend()",
                                   dispatch=("AbilityCastRateUtils.SpendResources(AbilityData) -> "
                                             "SpendSpellResource(AbilityData) -> IAbilityResourceLogic.Spend(AbilityData)"
                                             if wrath else "Blueprint.GetComponent<AbilityResourceLogic>()?.Spend(this)"),
                                   boundary="ResourceLogic may be overridden" if wrath else "virtual Spend",
                                   defaultHandler="AbilityResourceLogic.Spend(AbilityData)",
                                   guards=["caster exists", "!IsCheater", "IsAbilityRestrictionPassed" if wrath
                                           else "IsAvailableFor", "IsSpendResource"],
                                   mutation="UnitAbilityResourceCollection.Spend(BlueprintScriptableObject, int): "
                                            "resource.Amount -= amount (capped at available amount)",
                                   observed=False))
        elif kind == "AddMechanicsFeature" and comp.get("m_Feature") == "DuelistRiposte":
            yield dict(field=path+".m_Feature", component=kind, trigger="parry",
                       conditions="owner parries successfully with DuelistRiposte enabled",
                       cost="attack of opportunity", result="ForceAttackOfOpportunity against initiator",
                       reason="DuelistParry checks the exact flag granted by AddMechanicsFeature",
                       code=["AddMechanicsFeature", "DuelistParry", "UnitCombatEngagementController"],
                       engine=dict(entry=("AddMechanicsFeature.Runtime" if wrath else "AddMechanicsFeature")
                                         + ".OnTurnOn() -> DuelistRiposte.Retain()",
                                   subscription="DuelistParry : IGlobalRulebookHandler<RuleAttackRoll>",
                                   dispatch="DuelistParry.OnEventDidTrigger(RuleAttackRoll)",
                                   guards=["parry initiator is owner", "IsTriggered", "Parried",
                                           "DuelistRiposte", "IsEngage(target)"],
                                   mutation="UnitCombatEngagementController.ForceAttackOfOpportunity"
                                            + ("(UnitEntityData, UnitEntityData, bool = false)" if wrath
                                               else "(UnitEntityData, UnitEntityData)")
                                            + " -> m_ForceAttackOfOpportunity.Add",
                                   boundary="queued request only; active subscriber and execution order unknown",
                                   observed=False))
        elif kind == "AddTargetAttackRollTrigger":
            for i, branch in enumerate((comp.get("ActionsOnAttacker") or {}).get("Actions", [])):
                if _short_type(branch.get("$type")) != "Conditional":
                    continue
                base = f"{path}.ActionsOnAttacker.Actions[{i}]"
                for j, action in enumerate((branch.get("IfTrue") or {}).get("Actions", [])):
                    if _short_type(action.get("$type")) != "ContextActionProvokeAttackFromCaster":
                        continue
                    yield dict(field=f"{base}.IfTrue.Actions[{j}].$type", component=kind,
                               trigger="incoming attack roll", conditions=dict(onlyHit=comp.get("OnlyHit", True),
                               onlyMelee=comp.get("OnlyMelee", False), field=base+".ConditionsChecker",
                               checks=branch.get("ConditionsChecker")), cost="attack of opportunity",
                               result="ForceAttackOfOpportunity against initiator",
                               reason="ActionsOnAttacker targets the attacker and IfTrue provokes a caster attack",
                               code=["AddTargetAttackRollTrigger", "ContextActionProvokeAttackFromCaster"])


def reverse(report, index, query, *, include_code=True):
    from functools import cache
    from discovery import lookup

    functions = {"counterattack": "counterattack", "контратака": "counterattack",
                 "контратаки": "counterattack", "resource-spend": "resource-spend",
                 "расход ресурса": "resource-spend"}
    function = functions.get(query.strip().lower())
    if not function:
        raise ValueError("Use counterattack or resource-spend")
    matches, missing, code = [], [], {}

    @cache
    def load(guid):
        try:
            info, raw = report.read(guid)
            return info, list(classify(report, raw, function)), list(facts(report, raw))
        except (ValueError, OSError) as exc:
            missing.append(dict(guid=guid, reason=str(exc)))
            return None

    def scan(guid, owner, chain, seen):
        if len(chain) >= 32:
            missing.append(dict(guid=guid, reason="depth", owner=owner))
            return
        if guid in seen:
            return
        seen.add(guid)
        record = load(guid)
        if not record:
            return
        info, actions, children = record
        for action in actions:
            matches.append(dict(owner=owner, chain=chain, source=info, **action))
            for symbol in action["code"] + (["AddFacts"] if chain else []):
                if include_code and symbol not in code:
                    code[symbol] = lookup(report.game, symbol, "code")["results"]
        for field, child in children:
            scan(child, owner, chain + [dict(**info, field=field)], seen)

    for cls in index["classes"].values():
        progress = index["progressions"].get(cls["progressionGuid"])
        sources = [progress] if progress else []
        sources.extend(index["archetypes"][g] for g in cls["archetypeGuids"] if g in index["archetypes"])
        for source in sources:
            for entry in source.get("entries", source.get("addFeatures", [])):
                owner = dict(character=cls["name"], guid=cls["guid"], level=entry["level"],
                             archetype=None if source is progress else source["name"],
                             source=source["path"], field=entry["fieldPath"])
                scan(entry["guid"], owner, [], set())
    return dict(function=function, matches=matches, code=code, unresolved=missing,
                scope="base progression and archetype additions via AddFacts; excludes optional selections")


def mechanic_context(game, db, term):
    import api
    import hashlib
    from class_build import DEFAULT, compare, curve

    mode, _, value = term.partition(":")
    info = dict(observed=False, unknown=[], advice=[])
    rows = []
    try:
        if mode == "code":
            owner, _, method = value.partition(".")
            hits = api.search(game, method or owner, owner if method else None, limit=100)
            for hit in hits:
                if not method and hit["id"][4] != "type":
                    continue
                source = api.source_type(game, hit["id"][1], hit["id"][3]) if hit["dll"] == "current" else {}
                rows.append(dict(evidence=hit["id"], dll=hit["dll"], **source))
                if not source.get("file") and "source_unverified" not in info["unknown"]:
                    info["unknown"].append("source_unverified")
        elif mode in ("find", "compare", "formula"):
            report = Reports(game, db)
            index = json.loads(default_progression_path(game).read_bytes())
            if index["game"] != game or index["versions"]["blueprintRevision"] != report.revision:
                return [], dict(info, warning="profile_outdated")
            if mode == "find":
                result = reverse(report, index, value, include_code=False)
                info.update(scope=result["scope"], unresolved=len(result["unresolved"]))
                if result["unresolved"]:
                    info["unknown"].append("incomplete_sources")
                for match in result["matches"]:
                    rows.append(dict(match, evidence=[match["source"]["guid"], match["field"]]))
            elif game == "WOTR" and value.isdecimal() and 1 <= int(value) <= 20:
                recipe = json.loads(DEFAULT.read_text(encoding="utf-8-sig"))
                builds = compare(report, index, recipe, ("baseline", "baseline"))
                n = int(value) - 1
                info["recipe"] = hashlib.sha256(json.dumps(recipe, sort_keys=True).encode()).hexdigest()
                for build in builds["builds"]:
                    model = curve(build)
                    info.update(scope=model["scope"], unknown=model["excluded"])
                    level = model["levels"][n]
                    ranks = build["levels"][n]["ranks"]
                    mastery = "WeaponMasteryParametrized" in ranks
                    row = dict(character=build["character"], level=n+1, mastery=mastery,
                               training=ranks.get("WeaponTrainingHeavyBlades", 0),
                               focus=4 if "CriticalFocus" in ranks else 0,
                               evidence=[report.revision, build["inputs"]["weapon"]["guid"]],
                               implementation="code:WeaponMasteryParametrized.OnEventAboutToTrigger" if mastery else None)
                    if mastery:
                        row["effects"] = ["auto critical confirmation", "+1 critical multiplier"]
                        row["condition"] = "weapon category matches selected mastery"
                    if mode == "compare":
                        row.update(hp=level["hp"], attacks=level["attacks"],
                                   damage=level["meanHit"], targets=[dict(ac=t["target"]["ac"],
                                   expected=t["firstRound"]) for t in level["targets"]])
                    else:
                        row.update(attacks=level["attacks"], damage=level["meanHit"], targets=level["targets"])
                        info["formula"] = ("hit=clamp(21+attack-ac,1,19)/20; confirm=1 if mastery else "
                                           "clamp(21+attack+focus-ac,0,20)/20; expected=damage*"
                                           "(hit+min(hit,0.1)*confirm*(2 if mastery else 1)); sum per round")
                    rows.append(row)
            else:
                info["unknown"].append("requires_wotr_baseline_level_1_to_20")
        else:
            raise ValueError("invalid mechanics query")
    except (OSError, KeyError, sqlite3.Error, ValueError):
        info["unknown"].append("source_or_query_unavailable")
    info["profileVersion"] = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
    return rows, info


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["dossier", "find", "coverage"])
    parser.add_argument("game", choices=["KM", "WOTR"])
    parser.add_argument("query", nargs="?")
    args = parser.parse_args()
    if (args.command == "coverage") != (args.query is None):
        parser.error("dossier and find require a query, coverage takes only the game")
    try:
        uri = (bp.CACHE / f"{args.game}.sqlite").as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as db:
            report = Reports(args.game, db)
            index = json.loads(default_progression_path(args.game).read_text(encoding="utf8"))
            if index["game"] != args.game or index["versions"]["blueprintRevision"] != report.revision:
                raise ValueError("Rebuild progressions for this index")
            if args.command == "coverage":
                result = coverage(report, index)
            else:
                run = dossier if args.command == "dossier" else reverse
                result = run(report, index, args.query)
            print(json.dumps(dict(game=args.game, revision=report.revision, **result)))
    except (ValueError, KeyError, OSError, sqlite3.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

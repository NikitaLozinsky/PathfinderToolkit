"""Read-only class and ability reports from the local blueprint index."""
import argparse
from contextlib import closing
import json
import sqlite3

import blueprints as bp
from class_registry import extract_guid
from progressions import _bp_root_dir, _load_doc, default_progression_path


class Reports:
    def __init__(self, game, db):
        self.game, self.db = game, db
        self.root = _bp_root_dir(game)
        meta = json.loads(db.execute("select value from metadata").fetchone()[0])
        if meta["game"] != game:
            raise ValueError("Wrong game index")
        self.revision = meta["revision"]
        self.prefix = "Data." if game == "WOTR" else ""
        self.ref = "m_" if game == "WOTR" else ""

    def read(self, guid):
        rows = self.db.execute("select name,path from objects where guid=?", (guid,)).fetchall()
        if len(rows) != 1:
            raise ValueError(f"Expected one blueprint for {guid}, found {len(rows)}")
        name, path = rows[0]
        return {"guid": guid, "name": name, "path": path}, _load_doc(self.game, self.root, path)

    def trace(self, query, source):
        from collections import deque
        from discovery import lookup
        from progressions import _short_type

        equipment = source == "equipment"
        roots = ("BlueprintItemWeapon", "BlueprintItemArmor") if equipment else ("BlueprintUnit",)
        matches = [(g, k.split(".")[-1]) for g, k in self.db.execute(
            "select guid,kind from objects where guid=? or name=?", (query.lower(), query))
            if k.split(".")[-1] in roots]
        if len(matches) != 1:
            raise ValueError(f"Expected one {source} object, use its GUID")
        root = matches[0][0]
        queue = deque(matches)
        seen = {root}
        nodes, code = {}, {}
        while queue:
            guid, kind = queue.popleft()
            try:
                node, data = self.read(guid)
            except (ValueError, OSError) as exc:
                if guid == root:
                    raise
                nodes[guid] = dict(status="unreadable", error=str(exc))
                continue
            nodes[guid] = node
            node.update(kind=kind, links=[])
            if equipment and guid == root:
                icon = data.get("m_Icon") or {}
                node["icon"] = icon
                node["iconGuid"] = extract_guid(icon.get("guid")) if isinstance(icon, dict) else None
                if node["iconGuid"]:
                    node["iconReferences"] = [dict(guid=g, name=n, field=f) for g, n, f in self.db.execute(
                        """select o.guid,o.name,l.field from links l join objects o on o.id=l.source
                           where l.target=? and l.field='Data.m_Icon.guid' order by o.guid""",
                        (node["iconGuid"],))]
                node["activation"] = {self.prefix + k: data[k] for k in (
                    self.ref + "Ability", self.ref + "ActivatableAbility", "Charges",
                    "SpendCharges", "CasterLevel", "SpellLevel", "DC") if k in data}
                node["enchantments"] = data.get("m_Enchantments")
            if kind in ("BlueprintArmorType", "BlueprintWeaponType") or equipment and guid == root:
                node["intrinsic"] = {self.prefix + k: v for k, v in data.items()
                                     if k.startswith(("m_Base", "m_Damage", "m_Critical", "m_OverrideDamage"))
                                     or k in ("m_Type", "m_Size", "m_Enchantments", "m_ArmorBonus",
                                              "m_ArmorChecksPenalty", "m_HasDexterityBonusLimit",
                                              "m_MaxDexterityBonus", "m_ProficiencyGroup", "m_ArcaneSpellFailureChance")}
            if kind.endswith("Enchantment"):
                node["items"] = [dict(guid=g, name=n, field=f) for g, n, f in self.db.execute(
                    """select o.guid,o.name,l.field from links l join objects o on o.id=l.source
                       where l.target=? and l.confirmed=1 and l.field like '%m_Enchantments[%'
                       and o.kind like '%BlueprintItem%'
                       order by o.name,o.guid""", (guid,))]
            if equipment:
                groups = {}
                for i, component in enumerate(data.get("Components") or []):
                    name = _short_type(component.get("$type"))
                    group = "components"
                    if "OnlyHit" in component or "OnlyOnFirstHit" in component:
                        group = "attackTriggers"
                    elif name.startswith("EquipmentRestriction") or name.endswith("Equipment"):
                        group = "wear"
                    groups.setdefault(group, {})[f"{self.prefix}Components[{i}]"] = component
                node.update(groups)
            elif kind.startswith("BlueprintAi") or kind.endswith("Consideration"):
                node["parameters"] = {self.prefix + k: v for k, v in data.items()
                                      if k not in ("$type", "m_Overrides", "PrototypeLink", "Comment")}
                node["computedPriority"] = None
                if kind not in code:
                    code[kind] = lookup(self.game, kind, "code")["results"]
            for field, target, confirmed in bp.references(self.game, data, self.prefix.rstrip(".")):
                if not confirmed:
                    continue
                row = self.db.execute("select name,kind from objects where guid=?", (target,)).fetchone()
                link = dict(field=field, guid=target)
                node["links"].append(link)
                if not row:
                    link["status"] = "missing"
                    continue
                name, child = row[0], row[1].split(".")[-1]
                link.update(name=name, kind=child)
                if equipment:
                    expand = child in ("BlueprintWeaponEnchantment", "BlueprintArmorEnchantment",
                                       "BlueprintEquipmentEnchantment",
                                       "BlueprintAbility", "BlueprintActivatableAbility", "BlueprintBuff",
                                       "BlueprintFeature", "BlueprintArmorType", "BlueprintWeaponType")
                else:
                    expand = (child in ("BlueprintBrain", "BlueprintUnitTemplate")
                              or child.startswith("BlueprintAi") or child.endswith("Consideration")
                              or child == "BlueprintFeature" and "AddFacts[" in field)
                if expand and target not in seen:
                    if len(seen) >= 128:
                        link["status"] = "limit"
                    else:
                        seen.add(target)
                        queue.append((target, child))
        return dict(game=self.game, revision=self.revision, scope="static_only",
                    root=root, nodes=nodes, code=code)

    def strategy(self, query, reverse=False):
        kinds = ("BlueprintKingdomEvent", "BlueprintKingdomProject", "BlueprintArmyPreset")
        if self.game == "KM":
            kinds = tuple("Kingmaker.Kingdom.Blueprints." + k for k in kinds[:2])
        rows = self.db.execute("select guid,kind from objects where guid=? or name=?",
                               (query, query)).fetchall()
        if len(rows) != 1:
            raise ValueError("Expected one local blueprint, use its GUID")
        guid, kind = rows[0]
        report = dict(game=self.game, revision=self.revision, guid=guid, kind=kind, scope="static_only")
        if reverse:
            report["referencedBy"] = [
                dict(guid=g, name=n, kind=k, field=f) for g, n, k, f in self.db.execute(
                    """select o.guid,o.name,o.kind,l.field from links l join objects o on o.id=l.source
                       where l.target=? and l.confirmed=1 order by o.guid,l.field""", (guid,))
                if k in kinds]
            return report
        if kind not in kinds:
            raise ValueError("Unsupported strategic type for this game")
        source, data = self.read(guid)
        report.update(source)
        report["links"] = [dict(field=f, target=t) for f, t in self.db.execute(
            """select l.field,l.target from links l join objects o on o.id=l.source
               where o.guid=? and l.confirmed=1 order by l.field""", (guid,))]
        if kind == "BlueprintArmyPreset":
            fields = ("Squads", "m_Leader", "m_ArmyType", "Morale")
        else:
            fields = ("ProjectType", "TriggerCondition", "ResolutionTime", "ResolutionDC",
                      "SkipRoll", "AutoResolveResult", "Solutions", "Components")
            key = "ProjectStartBPCost" if self.game == "KM" else "ProjectStartCost"
            cost = data.get(key)
            report["cost"] = dict(field=self.prefix + key, value=cost,
                                  status="unknown" if cost is None else "declared")
        report["fields"] = {self.prefix + k: data[k] for k in fields if k in data}
        return report

    def spellbook(self, character, archetype=None, level=None, *, index=None):
        if index is None:
            index = json.loads(default_progression_path(self.game).read_text(encoding="utf8"))
        if index["game"] != self.game or index["versions"]["blueprintRevision"] != self.revision:
            raise ValueError("Rebuild progressions for this index")
        matches = [x for x in index["classes"].values() if character in (x["guid"], x["name"])]
        if len(matches) != 1:
            raise ValueError("Expected one class, use its GUID")
        cls = matches[0]
        source, data = self.read(cls["guid"])
        key = self.ref + "Spellbook"
        guid = extract_guid(data.get(key))
        result = {"class": source, "progression": cls["progressionGuid"],
                  "field": self.prefix + key, "baseBook": guid, "book": None}
        if archetype:
            variants = [index["archetypes"][a] for a in cls["archetypeGuids"]]
            matches = [a for a in variants if archetype in (a["name"], a["guid"])]
            if len(matches) != 1:
                raise ValueError("Expected one archetype of this class")
            result["archetype"], variant = self.read(matches[0]["guid"])
            key = self.ref + "ReplaceSpellbook"
            if str(variant.get("RemoveSpellbook")).lower() == "true":
                result["overrideField"], guid = self.prefix + "RemoveSpellbook", None
            elif variant.get(key):
                result["overrideField"], guid = self.prefix + key, extract_guid(variant[key])
        if not guid:
            return dict(result, status="no_own_spellbook")
        result["book"], book = self.read(guid)
        tables = {}
        for name in ("SpellsPerDay", "SpellsKnown", "SpellSlots"):
            field = self.ref + name
            if book.get(field):
                source, table = self.read(extract_guid(book[field]))
                tables[name] = (source, table["Levels"])
        modifier = int(book.get("CasterLevelModifier", 0))
        rows = []
        for n in ([level] if level else range(1, 21)):
            caster = max(0, min(n + modifier, len(tables["SpellsPerDay"][1]) - 1))
            row = {"classLevel": n, "casterLevel": caster}
            for name, (_, levels) in tables.items():
                i = min(caster, len(levels) - 1) if self.game == "WOTR" else caster
                row[name] = ({"field": f"{self.prefix}Levels[{i}].Count",
                              "byCircle": levels[i]["Count"]} if 0 <= i < len(levels) else None)
            rows.append(row)
        return dict(result, status="base_only", bonusSlotsIncluded=False,
                    casting="spontaneous" if str(book.get("Spontaneous")).lower() == "true" else "prepared",
                    attribute=book.get("CastingAttribute"), casterLevelModifier=modifier,
                    allSpellsKnown=str(book.get("AllSpellsKnown")).lower() == "true",
                    spellsPerLevel=int(book.get("SpellsPerLevel", 0)),
                    spellList=extract_guid(book.get(self.ref + "SpellList")),
                    tables={self.prefix + self.ref + k: v[0] for k, v in tables.items()}, levels=rows)


    def effects(self, query, *, include_code=True):
        from discovery import lookup
        from progressions import _short_type

        rows = self.db.execute("""select guid from objects where (name=? or guid=?)
            and (kind='BlueprintAbility' or kind like '%.BlueprintAbility')""",
            (query, query.lower())).fetchall()
        if len(rows) != 1:
            raise ValueError("Expected one ability by name or GUID")
        root = rows[0][0]
        nodes, code = {}, {}

        def visit(guid, depth):
            info, data = self.read(guid)
            nodes[guid] = info
            info["translations"] = [
                dict(field=field, key=key, ru=ru, en=en) for field, key, ru, en in self.db.execute(
                    """select field,key,ru,en from strings join objects on objects.id=object_id
                       where guid=? order by field""", (guid,))]
            fields, links = {}, []
            info.update(fields=fields, links=links)

            def walk(value, path, branches=()):
                if isinstance(value, dict) and value:
                    for key, child in value.items():
                        if key in ("$id", "name", "PrototypeLink", "m_Overrides", "m_Flags"):
                            continue
                        nested = branches
                        if key in ("Succeed", "Failed", "IfTrue", "IfFalse", "ConditionsChecker"):
                            nested += (key,)
                        walk(child, path + "." + key if path else key, nested)
                elif isinstance(value, list) and value:
                    for i, child in enumerate(value):
                        walk(child, f"{path}[{i}]", branches)
                elif value is not None:
                    entry = fields[path] = {"value": value}
                    if branches:
                        entry["conditional"] = branches
                    if path.endswith(".$type"):
                        kind = _short_type(value)
                        entry["type"] = kind
                        if include_code and kind not in code:
                            code[kind] = lookup(self.game, kind, "code")["results"]
                    for _, target, confirmed in bp.references(self.game, value, path):
                        if not confirmed:
                            continue
                        link = dict(field=path, guid=target)
                        links.append(link)
                        row = self.db.execute("select name,kind,path from objects where guid=?",
                                              (target,)).fetchone()
                        if not row:
                            link["status"] = "missing"
                            continue
                        name, kind, file = row
                        link.update(name=name, kind=kind, path=file)
                        if kind.split(".")[-1] not in ("BlueprintBuff", "BlueprintAbility"):
                            continue
                        if target in nodes:
                            link["status"] = "already_seen"
                        elif depth >= 5 or len(nodes) >= 32:
                            link["status"] = "limit"
                        else:
                            try:
                                visit(target, depth + 1)
                            except (ValueError, OSError) as exc:
                                link.update(status="unreadable", error=str(exc))

            for key, value in data.items():
                if key in ("Components", "ActionType", "Type", "SpellResistance", "Range",
                           "IsFullRoundAction", "m_Parent", "Parent", "MaterialComponent"):
                    walk(value, self.prefix + key)

            summary = []
            info["mechanics"] = summary
            for path, entry in fields.items():
                kind = entry.get("type")
                if not kind:
                    continue
                base = path.removesuffix(".$type")
                item = dict(field=base, type=kind)
                if "conditional" in entry:
                    item["conditional"] = entry["conditional"]

                def get(key, default=None):
                    return fields.get(base + "." + key, {}).get("value", default)

                if kind == "SpellListComponent":
                    item.update(circle=get("SpellLevel"), spellList=extract_guid(get(self.ref + "SpellList")))
                elif kind == "AbilityResourceLogic":
                    item.update(amount=get("Amount"), spend=get(self.ref + "IsSpendResource"),
                                resource=extract_guid(get(self.ref + "RequiredResource")))
                elif kind == "ContextRankConfig":
                    # KM omits zero-valued enums in the dump.
                    item.update(rank=get("m_Type", "Default"), scale=get("m_BaseValueType", "CasterLevel"),
                                progression=get("m_Progression", "AsIs"),
                                cap=get("m_Max") if get("m_UseMax") else None)
                elif kind == "AbilityEffectRunAction":
                    item["save"] = get("SavingThrowType")
                elif kind == "ContextActionDealDamage":
                    item.update(die=get("Value.DiceType"), count=get("Value.DiceCountValue.ValueType"),
                                rank=get("Value.DiceCountValue.ValueRank", "Default"),
                                halfIfSaved=get("HalfIfSaved", False))
                    if get("DamageType.Type") == "Energy":
                        item["energy"] = get("DamageType.Energy", "Fire" if self.game == "KM" else None)
                elif kind == "ContextActionApplyBuff":
                    item["buff"] = extract_guid(get(self.ref + "Buff"))
                elif not kind.startswith(("ContextAction", "AbilityTarget", "Conditional", "AbilityVariants")):
                    continue
                summary.append(item)

        visit(root, 0)
        sources = [dict(guid=g, name=n, kind=k, field=f) for g, n, k, f in self.db.execute(
            """select o.guid,o.name,o.kind,l.field from links l join objects o on o.id=l.source
               where l.target=? and l.confirmed=1 and (o.kind like '%BlueprintSpellList'
               or o.kind like '%BlueprintFeature' or o.kind like '%BlueprintAbility')
               order by o.guid,l.field""", (root,))]
        return dict(game=self.game, revision=self.revision, ability=root, referencedBy=sources,
                    nodes=nodes, code=code, scope="static_only", actualDamage=None)


def search_report(game, query, source):
    uri = (bp.CACHE / f"{game}.sqlite").as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        reports = Reports(game, db)
        if source == "effects":
            return reports.effects(query)
        if source in ("equipment", "ai"):
            return reports.trace(query, source)
        return reports.strategy(query, reverse=source == "strategy-in")

def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    books = commands.add_parser("spellbook")
    books.add_argument("game", choices=["WOTR", "KM"])
    books.add_argument("character")
    books.add_argument("--archetype")
    books.add_argument("--level", type=int, choices=range(1, 21))
    args = parser.parse_args()
    uri = (bp.CACHE / f"{args.game}.sqlite").as_uri() + "?mode=ro"
    try:
        with closing(sqlite3.connect(uri, uri=True)) as db:
            reports = Reports(args.game, db)
            report = reports.spellbook(args.character, args.archetype, args.level)
            print(json.dumps(dict(game=args.game, revision=reports.revision, **report), indent=2))
    except (ValueError, KeyError, OSError, sqlite3.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

"""Character progressions, prerequisites, archetype diffs & reverse feature lookup (card 12.1.2).

Links races, classes, archetypes, features, selections, progressions and
WotR mythic paths strictly within each game (WOTR or KM), distinguishing
guaranteed grants from optional feature selections and marking unsupported
cross-game mechanics explicitly.
"""
import argparse
import hashlib
from collections import defaultdict
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import sys

import api
import blueprints as bp
import class_registry as cr

SCHEMA_VERSION = 1
DEFAULT_DIR = api.ROOT / "artifacts/classes"


def default_progression_path(game):
    return DEFAULT_DIR / f"{game}-progressions.json"


def _bp_root_dir(game, bp_root_override=None):
    if bp_root_override is not None:
        return Path(bp_root_override)
    base = Path(os.environ[game + "_BLUEPRINTS"]).absolute()
    return base / "blueprints" if game == "WOTR" else base


def _load_doc(game, bp_root, rel_path):
    doc = json.loads((bp_root / rel_path).read_text(encoding="utf-8-sig"))
    if game == "WOTR":
        data = doc.get("Data") if isinstance(doc, dict) else None
    else:
        data = doc if isinstance(doc, dict) else None
    if not isinstance(data, dict):
        raise ValueError(f"Invalid blueprint payload: {rel_path}")
    return data


def _short_type(raw):
    if not isinstance(raw, str):
        return ""
    if "," in raw:
        parts = raw.split(",", 1)
        # WotR: "<guid>, Kingmaker...Type"; KM: "Kingmaker...Type, Assembly-CSharp"
        cand = parts[1].strip() if len(parts[0].strip()) == 32 else parts[0].strip()
        return cand.rsplit(".", 1)[-1]
    return raw.rsplit(".", 1)[-1]


def parse_prerequisites(data, game):
    """Extract Prerequisites components grouped into allOf (required) and anyOf (alternatives)."""
    prefix = "Data." if game == "WOTR" else ""
    all_of = []
    any_of = []
    for idx, comp in enumerate(data.get("Components") or []):
        if not isinstance(comp, dict):
            continue
        raw_type = str(comp.get("$type") or "")
        if "Prerequisite" not in raw_type:
            continue
        ptype = _short_type(raw_type)
        group = str(comp.get("Group") or "All")
        entry = {
            "type": ptype,
            "group": group,
            "fieldPath": f"{prefix}Components[{idx}]",
            "checkInProgression": bool(comp.get("CheckInProgression")),
        }
        # Extract common structured prerequisite targets
        for k in ("m_CharacterClass", "CharacterClass", "m_Feature", "Feature", "m_Archetype", "Archetype", "m_Race", "Race"):
            g = cr.extract_guid(comp.get(k))
            if g:
                entry["targetGuid"] = g
                break
        for lk in ("m_Features", "Features", "m_CharacterClasses", "CharacterClasses"):
            if isinstance(comp.get(lk), list):
                guids = [g for x in comp[lk] if (g := cr.extract_guid(x))]
                if guids:
                    entry["targetGuids"] = guids
                    break
        for nk in ("Level", "Value", "Amount", "Stat", "Alignment", "Not"):
            if nk in comp and comp[nk] is not None:
                entry[nk[0].lower() + nk[1:]] = comp[nk]

        if group == "Any":
            any_of.append(entry)
        else:
            all_of.append(entry)
    return {"allOf": all_of, "anyOf": any_of}


def _extract_level_entries(data, game, list_key, field_prefix):
    """Parse LevelEntries / AddFeatures / RemoveFeatures into a list of grant records."""
    feat_key = "m_Features" if game == "WOTR" else "Features"
    entries = []
    for idx, le in enumerate(data.get(list_key) or []):
        if not isinstance(le, dict):
            continue
        lvl = int(le.get("Level") or 0)
        raw_feats = le.get(feat_key) or le.get("m_Features") or le.get("Features") or []
        for fidx, ref in enumerate(raw_feats):
            g = cr.extract_guid(ref)
            if not g:
                continue
            entries.append({
                "level": lvl,
                "guid": g,
                "fieldPath": f"{field_prefix}{list_key}[{idx}].{feat_key}[{fidx}]",
            })
    return entries


def build_progression_index(game, bp_db_path=None, bp_root_dir=None, registry_path=None):
    if game not in api.FOLDERS:
        raise ValueError(f"Unsupported game: {game}")

    b_db = Path(bp_db_path) if bp_db_path else (bp.CACHE / f"{game}.sqlite")
    if not b_db.is_file():
        raise FileNotFoundError(f"Missing blueprint index: {b_db}")
    bp_root = _bp_root_dir(game, bp_root_dir)
    if not bp_root.is_dir():
        raise FileNotFoundError(f"Missing blueprint dump dir: {bp_root}")

    prefix = "Data." if game == "WOTR" else ""

    with closing(sqlite3.connect(b_db.as_uri() + "?mode=ro", uri=True)) as db:
        meta_row = db.execute("select value from metadata").fetchone()
        if not meta_row:
            raise ValueError(f"Missing metadata in {b_db}")
        meta = json.loads(meta_row[0])
        if meta.get("game") != game or meta.get("format") != bp.FORMAT:
            raise ValueError(f"Blueprint index mismatch for {game}")

        # Preload basic metadata (guid -> {name, kind, path}) for all objects
        obj_meta = {}
        for oid, guid, name, kind, rel in db.execute("select id, guid, name, kind, path from objects"):
            g = guid.lower()
            if g not in obj_meta:
                obj_meta[g] = {"id": oid, "guid": g, "name": name, "kind": kind, "path": rel}

        # Preload display names for features/classes/archetypes/races/selections/progressions
        loc_names = {}
        for oid, field, ru, en, emb in db.execute(
            "select object_id, field, ru, en, embedded from strings where field in ('m_DisplayName', 'LocalizedName')"
        ):
            if oid not in loc_names or field == "LocalizedName":
                loc_names[oid] = {"ru": ru or None, "en": en or emb or None}

    def _ref_info(guid):
        m = obj_meta.get(guid)
        if not m:
            return {"guid": guid, "name": None, "kind": None, "path": None, "localizedName": {"ru": None, "en": None}, "isSelection": False}
        is_sel = "BlueprintFeatureSelection" in (m["kind"] or "")
        return {
            "guid": guid,
            "name": m["name"],
            "kind": m["kind"],
            "path": m["path"],
            "localizedName": loc_names.get(m["id"], {"ru": None, "en": None}),
            "isSelection": is_sel,
        }

    # Load BlueprintRoot.Progression for mythic list (WotR only)
    mythic_guids = set()
    root_entry = next(
        (m for m in obj_meta.values() if m["name"] == "BlueprintRoot" and "BlueprintRoot" in (m["kind"] or "")),
        None,
    )
    if root_entry and game == "WOTR":
        try:
            rdata = _load_doc(game, bp_root, root_entry["path"])
            prog = rdata.get("Progression") or {}
            mythic_guids = {g for x in (prog.get("m_CharacterMythics") or []) if (g := cr.extract_guid(x))}
        except Exception:
            mythic_guids = set()

    # 1. Selections (optional choices — NEVER guaranteed!)
    selections = {}
    for m in obj_meta.values():
        if "BlueprintFeatureSelection" not in (m["kind"] or ""):
            continue
        try:
            data = _load_doc(game, bp_root, m["path"])
        except Exception:
            continue
        opt_guids = []
        seen_opt = set()
        for fk in ("m_AllFeatures", "AllFeatures", "m_Features", "Features"):
            for ref in (data.get(fk) or []):
                g = cr.extract_guid(ref)
                if g and g not in seen_opt:
                    seen_opt.add(g)
                    opt_guids.append(g)
        selections[m["guid"]] = {
            "guid": m["guid"],
            "name": m["name"],
            "path": m["path"],
            "localizedName": loc_names.get(m["id"], {"ru": None, "en": None}),
            "prerequisites": parse_prerequisites(data, game),
            "optionGuids": opt_guids,
        }

    # 2. Progressions
    progressions = {}
    for m in obj_meta.values():
        if "BlueprintProgression" not in (m["kind"] or ""):
            continue
        try:
            data = _load_doc(game, bp_root, m["path"])
        except Exception:
            continue
        entries = _extract_level_entries(data, game, "LevelEntries", prefix)
        progressions[m["guid"]] = {
            "guid": m["guid"],
            "name": m["name"],
            "path": m["path"],
            "localizedName": loc_names.get(m["id"], {"ru": None, "en": None}),
            "prerequisites": parse_prerequisites(data, game),
            "entries": entries,
        }

    # 3. Classes
    classes = {}
    arch_to_classes = defaultdict(list)
    for m in obj_meta.values():
        if not (m["kind"] or "").endswith("BlueprintCharacterClass"):
            continue
        try:
            data = _load_doc(game, bp_root, m["path"])
        except Exception:
            continue
        prog_guid = cr.extract_guid(data.get("m_Progression") or data.get("Progression"))
        arch_guids = [g for x in (data.get("m_Archetypes") or data.get("Archetypes") or []) if (g := cr.extract_guid(x))]
        for ag in arch_guids:
            arch_to_classes[ag].append(m["guid"])
        is_mythic = (game == "WOTR") and (m["guid"] in mythic_guids or bool(data.get("IsMythic")))
        classes[m["guid"]] = {
            "guid": m["guid"],
            "name": m["name"],
            "path": m["path"],
            "localizedName": loc_names.get(m["id"], {"ru": None, "en": None}),
            "isPrestige": bool(data.get("PrestigeClass")),
            "isMythic": is_mythic,
            "inCharacterMythics": m["guid"] in mythic_guids,
            "progressionGuid": prog_guid,
            "archetypeGuids": arch_guids,
            "prerequisites": parse_prerequisites(data, game),
        }

    # 4. Archetypes
    archetypes = {}
    for m in obj_meta.values():
        if not (m["kind"] or "").endswith("BlueprintArchetype"):
            continue
        try:
            data = _load_doc(game, bp_root, m["path"])
        except Exception:
            continue
        add_entries = _extract_level_entries(data, game, "AddFeatures", prefix)
        rem_entries = _extract_level_entries(data, game, "RemoveFeatures", prefix)
        archetypes[m["guid"]] = {
            "guid": m["guid"],
            "name": m["name"],
            "path": m["path"],
            "localizedName": loc_names.get(m["id"], {"ru": None, "en": None}),
            "parentClassGuids": arch_to_classes.get(m["guid"], []),
            "prerequisites": parse_prerequisites(data, game),
            "addFeatures": add_entries,
            "removeFeatures": rem_entries,
        }

    # 5. Races
    races = {}
    for m in obj_meta.values():
        if not (m["kind"] or "").endswith("BlueprintRace"):
            continue
        try:
            data = _load_doc(game, bp_root, m["path"])
        except Exception:
            continue
        feat_key = "m_Features" if game == "WOTR" else "Features"
        raw_feats = data.get(feat_key) or data.get("m_Features") or data.get("Features") or []
        feats = []
        for idx, ref in enumerate(raw_feats):
            g = cr.extract_guid(ref)
            if g:
                feats.append({
                    "level": 0,
                    "guid": g,
                    "fieldPath": f"{prefix}{feat_key}[{idx}]",
                })
        races[m["guid"]] = {
            "guid": m["guid"],
            "name": m["name"],
            "path": m["path"],
            "localizedName": loc_names.get(m["id"], {"ru": None, "en": None}),
            "prerequisites": parse_prerequisites(data, game),
            "features": feats,
        }

    # 6. Collect minimal feature index (only features referenced in progressions/archetypes/races/selections)
    referenced_guids = set()
    for p in progressions.values():
        for e in p["entries"]:
            referenced_guids.add(e["guid"])
    for a in archetypes.values():
        for e in a["addFeatures"] + a["removeFeatures"]:
            referenced_guids.add(e["guid"])
    for r in races.values():
        for e in r["features"]:
            referenced_guids.add(e["guid"])
    for s in selections.values():
        for g in s["optionGuids"]:
            referenced_guids.add(g)

    features = {}
    for g in sorted(referenced_guids):
        info = _ref_info(g)
        prereqs = {"allOf": [], "anyOf": []}
        if info["path"]:
            try:
                fdata = _load_doc(game, bp_root, info["path"])
                prereqs = parse_prerequisites(fdata, game)
            except Exception:
                pass
        features[g] = {
            **info,
            "prerequisites": prereqs,
        }

    if game == "WOTR":
        mythic_block = {
            "supported": True,
            "reason": None,
            "entries": sorted(
                [
                    {
                        "guid": c["guid"],
                        "name": c["name"],
                        "localizedName": c["localizedName"],
                        "inCharacterMythics": c["inCharacterMythics"],
                        "progressionGuid": c["progressionGuid"],
                        "path": c["path"],
                    }
                    for c in classes.values()
                    if c["isMythic"]
                ],
                key=lambda x: (not x["inCharacterMythics"], x["name"].lower()),
            ),
        }
    else:
        mythic_block = {
            "supported": False,
            "reason": f"mythic_paths_not_supported_in_{game}",
            "entries": [],
        }

    return {
        "schema": SCHEMA_VERSION,
        "game": game,
        "versions": {
            "blueprintRevision": meta.get("revision"),
            "blueprintFormat": meta.get("format"),
        },
        "scope": {
            "source": "static_blueprint_dump_and_index",
            "mythicPathsSupported": game == "WOTR",
            "optionalSelectionsMarkedNonGuaranteed": True,
            "notes": [
                "Прямые выдачи LevelEntries / AddFeatures / Race.Features имеют grantMode='guaranteed'.",
                "Варианты внутри BlueprintFeatureSelection имеют grantMode='optional_selection' (guaranteed=false).",
                "Мифические пути поддерживаются только в WotR; для KM возвращается supported=false.",
            ],
        },
        "summary": {
            "classes": len(classes),
            "archetypes": len(archetypes),
            "progressions": len(progressions),
            "selections": len(selections),
            "races": len(races),
            "referencedFeatures": len(features),
            "mythicPaths": len(mythic_block["entries"]),
        },
        "mythicPaths": mythic_block,
        "classes": classes,
        "archetypes": archetypes,
        "progressions": progressions,
        "selections": selections,
        "races": races,
        "features": features,
    }


def _resolve_entity(bucket, query):
    q = query.strip().lower()
    matches = []
    for item in bucket.values():
        loc = item.get("localizedName") or {}
        if (
            item["guid"].lower() == q
            or (item.get("name") or "").lower() == q
            or (loc.get("en") or "").lower() == q
            or (loc.get("ru") or "").lower() == q
        ):
            matches.append(item)
    return sorted(matches, key=lambda x: ((x.get("name") or "").lower(), x["guid"]))


def _annotate_grant(index, entry):
    g = entry["guid"]
    f = index["features"].get(g) or {"guid": g, "name": None, "kind": None, "isSelection": False, "localizedName": {"ru": None, "en": None}}
    is_sel = bool(f.get("isSelection"))
    return {
        "level": entry["level"],
        "guid": g,
        "name": f.get("name"),
        "kind": f.get("kind"),
        "localizedName": f.get("localizedName"),
        "isSelection": is_sel,
        "grantMode": "selection_slot" if is_sel else "guaranteed",
        "guaranteed": not is_sel,
        "fieldPath": entry["fieldPath"],
    }


def class_context(game, revision, term):
    try:
        raw = default_progression_path(game).read_bytes()
        index = json.loads(raw)
    except (OSError, ValueError):
        return [], dict(warning="profile_unavailable")
    if (index.get("schema") != SCHEMA_VERSION or index.get("game") != game or
            index.get("versions", {}).get("blueprintRevision") != revision):
        return [], dict(warning="profile_outdated")
    info = dict(profileVersion=hashlib.sha256(raw).hexdigest())

    def summary(obj):
        return {key: obj.get(key) for key in ("guid", "name", "localizedName")}

    branch, sep, level = term.partition(":")
    guid, _, arch = branch.partition("/")
    classes = index["classes"]
    if guid not in classes:
        matches = classes.values() if term == "*" else _resolve_entity(classes, term)
        return [summary(c) for c in matches], info
    cls = classes[guid]
    options = cls.get("archetypeGuids", [])
    arches = index["archetypes"]
    if arch and (arch not in options or arch not in arches):
        raise ValueError("invalid archetype")
    if sep and (not level.isdecimal() or int(level) > 999):
        raise ValueError("invalid level")
    info.update(character=summary(cls), archetypes=[summary(arches[a]) for a in options if a in arches])
    prog = index["progressions"].get(cls.get("progressionGuid"))
    if not prog or any(a not in arches for a in options):
        info["warning"] = "partial_profile"
    groups = [("base", prog, "entries")]
    if arch:
        groups.extend([("remove", arches[arch], "removeFeatures"), ("add", arches[arch], "addFeatures")])
    levels = {}
    rows = []
    for change, source, key in groups:
        for entry in source.get(key, []) if source else []:
            number = entry["level"]
            levels[number] = levels.get(number, 0) + 1
            if level and number == int(level):
                grant = _annotate_grant(index, entry)
                if not grant["name"]:
                    info["warning"] = "partial_profile"
                rows.append(dict(grant, change=change, source=source["guid"], path=source["path"]))
    if not level:
        rows = [dict(level=n, count=levels[n]) for n in sorted(levels)]
    return rows, info


def diff_class_and_archetype(index, class_query, arch_query, level=None):
    c_matches = _resolve_entity(index["classes"], class_query)
    if not c_matches:
        raise KeyError(f"Class not found: {class_query}")
    cls = c_matches[0]

    a_matches = _resolve_entity(index["archetypes"], arch_query)
    if not a_matches:
        raise KeyError(f"Archetype not found: {arch_query}")
    # Prefer an archetype belonging to this class if name collides (e.g. DivineHunterArchetype)
    arch = next((a for a in a_matches if cls["guid"] in (a.get("parentClassGuids") or [])), a_matches[0])

    prog = index["progressions"].get(cls.get("progressionGuid") or "")
    base_entries = prog["entries"] if prog else []

    by_level_base = defaultdict(list)
    for e in base_entries:
        by_level_base[e["level"]].append(_annotate_grant(index, e))

    by_level_rem = defaultdict(list)
    for e in arch["removeFeatures"]:
        by_level_rem[e["level"]].append(_annotate_grant(index, e))

    by_level_add = defaultdict(list)
    for e in arch["addFeatures"]:
        by_level_add[e["level"]].append(_annotate_grant(index, e))

    all_levels = sorted(set(by_level_base) | set(by_level_rem) | set(by_level_add))
    if level is not None:
        all_levels = [lvl for lvl in all_levels if lvl == level]

    levels_diff = []
    total_removed = 0
    total_added = 0
    for lvl in all_levels:
        b_list = by_level_base.get(lvl, [])
        r_list = by_level_rem.get(lvl, [])
        a_list = by_level_add.get(lvl, [])
        rem_guids = {x["guid"] for x in r_list}
        retained = [x for x in b_list if x["guid"] not in rem_guids]
        removed = []
        for r in r_list:
            matched_base = [b for b in b_list if b["guid"] == r["guid"]]
            removed.append({
                **r,
                "baseFieldPaths": [b["fieldPath"] for b in matched_base],
                "matchedInBaseProgression": bool(matched_base),
            })
        total_removed += len(removed)
        total_added += len(a_list)
        levels_diff.append({
            "level": lvl,
            "hasDifference": bool(removed or a_list),
            "retained": retained,
            "removed": removed,
            "added": a_list,
        })

    return {
        "schema": SCHEMA_VERSION,
        "game": index["game"],
        "versions": index["versions"],
        "class": {
            "guid": cls["guid"],
            "name": cls["name"],
            "path": cls["path"],
            "progressionGuid": cls["progressionGuid"],
            "progressionPath": prog["path"] if prog else None,
        },
        "archetype": {
            "guid": arch["guid"],
            "name": arch["name"],
            "path": arch["path"],
            "belongsToClass": cls["guid"] in (arch.get("parentClassGuids") or []),
            "prerequisites": arch["prerequisites"],
        },
        "levelFilter": level,
        "summary": {
            "levelsInspected": len(levels_diff),
            "levelsChanged": sum(1 for x in levels_diff if x["hasDifference"]),
            "totalRemoved": total_removed,
            "totalAdded": total_added,
        },
        "levels": levels_diff,
    }


def who_grants_feature(index, feature_query):
    matches = _resolve_entity(index["features"], feature_query)
    if not matches:
        return {"game": index["game"], "query": feature_query, "count": 0, "results": []}

    # Build lookup: progressionGuid -> [classes], selectionGuid -> [(sourceKind, source, level, fieldPath)]
    prog_to_classes = defaultdict(list)
    for c in index["classes"].values():
        if c.get("progressionGuid"):
            prog_to_classes[c["progressionGuid"]].append(c)

    selection_providers = defaultdict(list)
    for c in index["classes"].values():
        prog = index["progressions"].get(c.get("progressionGuid") or "")
        if not prog:
            continue
        for e in prog["entries"]:
            if e["guid"] in index["selections"]:
                selection_providers[e["guid"]].append({
                    "sourceKind": "class",
                    "sourceGuid": c["guid"],
                    "sourceName": c["name"],
                    "level": e["level"],
                    "fieldPath": e["fieldPath"],
                })
    for a in index["archetypes"].values():
        for e in a["addFeatures"]:
            if e["guid"] in index["selections"]:
                selection_providers[e["guid"]].append({
                    "sourceKind": "archetype",
                    "sourceGuid": a["guid"],
                    "sourceName": a["name"],
                    "level": e["level"],
                    "fieldPath": e["fieldPath"],
                })
    for r in index["races"].values():
        for e in r["features"]:
            if e["guid"] in index["selections"]:
                selection_providers[e["guid"]].append({
                    "sourceKind": "race",
                    "sourceGuid": r["guid"],
                    "sourceName": r["name"],
                    "level": 0,
                    "fieldPath": e["fieldPath"],
                })

    results = []
    for feat in matches:
        fg = feat["guid"]
        direct = []
        optional = []
        removed_by = []

        # Direct from classes / progressions
        for p in index["progressions"].values():
            owners = prog_to_classes.get(p["guid"], [])
            for e in p["entries"]:
                if e["guid"] != fg:
                    continue
                if owners:
                    for c in owners:
                        direct.append({
                            "sourceKind": "mythic_class" if c["isMythic"] else "class",
                            "sourceGuid": c["guid"],
                            "sourceName": c["name"],
                            "progressionGuid": p["guid"],
                            "progressionPath": p["path"],
                            "level": e["level"],
                            "grantMode": "guaranteed",
                            "guaranteed": True,
                            "fieldPath": e["fieldPath"],
                            "sourcePrerequisites": c["prerequisites"],
                        })
                else:
                    direct.append({
                        "sourceKind": "progression",
                        "sourceGuid": p["guid"],
                        "sourceName": p["name"],
                        "progressionGuid": p["guid"],
                        "progressionPath": p["path"],
                        "level": e["level"],
                        "grantMode": "guaranteed",
                        "guaranteed": True,
                        "fieldPath": e["fieldPath"],
                        "sourcePrerequisites": p["prerequisites"],
                    })

        # Direct from archetypes (AddFeatures) and removals (RemoveFeatures)
        for a in index["archetypes"].values():
            for e in a["addFeatures"]:
                if e["guid"] == fg:
                    direct.append({
                        "sourceKind": "archetype",
                        "sourceGuid": a["guid"],
                        "sourceName": a["name"],
                        "parentClassGuids": a["parentClassGuids"],
                        "level": e["level"],
                        "grantMode": "guaranteed",
                        "guaranteed": True,
                        "fieldPath": e["fieldPath"],
                        "sourcePrerequisites": a["prerequisites"],
                    })
            for e in a["removeFeatures"]:
                if e["guid"] == fg:
                    removed_by.append({
                        "archetypeGuid": a["guid"],
                        "archetypeName": a["name"],
                        "parentClassGuids": a["parentClassGuids"],
                        "level": e["level"],
                        "fieldPath": e["fieldPath"],
                    })

        # Direct from races
        for r in index["races"].values():
            for e in r["features"]:
                if e["guid"] == fg:
                    direct.append({
                        "sourceKind": "race",
                        "sourceGuid": r["guid"],
                        "sourceName": r["name"],
                        "level": 0,
                        "grantMode": "guaranteed",
                        "guaranteed": True,
                        "fieldPath": e["fieldPath"],
                        "sourcePrerequisites": r["prerequisites"],
                    })

        # Optional via BlueprintFeatureSelection (NEVER guaranteed!)
        for sel in index["selections"].values():
            if fg in sel["optionGuids"]:
                optional.append({
                    "selectionGuid": sel["guid"],
                    "selectionName": sel["name"],
                    "selectionPath": sel["path"],
                    "grantMode": "optional_selection",
                    "guaranteed": False,
                    "providers": selection_providers.get(sel["guid"], []),
                })

        results.append({
            "feature": {
                "guid": feat["guid"],
                "name": feat["name"],
                "kind": feat["kind"],
                "path": feat["path"],
                "localizedName": feat["localizedName"],
                "prerequisites": feat["prerequisites"],
            },
            "summary": {
                "directGrants": len(direct),
                "optionalSelections": len(optional),
                "removedByArchetypes": len(removed_by),
            },
            "directGrants": direct,
            "optionalGrants": optional,
            "removedByArchetypes": removed_by,
        })

    return {
        "schema": SCHEMA_VERSION,
        "game": index["game"],
        "versions": index["versions"],
        "query": feature_query,
        "count": len(results),
        "results": results,
    }


def _emit(data, out_path=None):
    text = json.dumps(data, indent=2, ensure_ascii=False)
    if out_path:
        p = Path(out_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text + "\n", encoding="utf-8")
    else:
        sys.stdout.buffer.write((text + "\n").encode("utf-8"))


def _load_index(game, index_path=None):
    p = Path(index_path) if index_path else default_progression_path(game)
    if not p.is_file():
        raise FileNotFoundError(f"Progression index not found: {p}. Run `build {game}` first.")
    return json.loads(p.read_text(encoding="utf-8-sig"))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Character progressions, archetype diffs & feature lookup (card 12.1.2).")
    sub = parser.add_subparsers(dest="action", required=True)

    p_build = sub.add_parser("build", help="Build progression index JSON for WOTR, KM, or ALL.")
    p_build.add_argument("game", choices=["WOTR", "KM", "ALL"])
    p_build.add_argument("--bp-db", type=Path)
    p_build.add_argument("--bp-root", type=Path)
    p_build.add_argument("--output", type=Path)

    p_diff = sub.add_parser("diff-archetype", help="Compare base class progression vs archetype additions/removals.")
    p_diff.add_argument("game", choices=["WOTR", "KM"])
    p_diff.add_argument("class_query")
    p_diff.add_argument("archetype_query")
    p_diff.add_argument("--level", type=int)
    p_diff.add_argument("--index", type=Path)
    p_diff.add_argument("--output", type=Path)

    p_who = sub.add_parser("who-grants", help="Reverse lookup: who grants (guaranteed vs optional) or removes a feature.")
    p_who.add_argument("game", choices=["WOTR", "KM"])
    p_who.add_argument("feature_query")
    p_who.add_argument("--index", type=Path)
    p_who.add_argument("--output", type=Path)

    p_myth = sub.add_parser("mythic-paths", help="List mythic paths (WotR) or explicitly report unsupported (KM).")
    p_myth.add_argument("game", choices=["WOTR", "KM"])
    p_myth.add_argument("--index", type=Path)

    args = parser.parse_args(argv)

    if args.action == "build":
        games = ["WOTR", "KM"] if args.game == "ALL" else [args.game]
        summaries = []
        for g in games:
            idx = build_progression_index(
                g,
                bp_db_path=args.bp_db if len(games) == 1 else None,
                bp_root_dir=args.bp_root if len(games) == 1 else None,
            )
            out = args.output if (args.output and len(games) == 1) else default_progression_path(g)
            _emit(idx, out)
            summaries.append({"game": g, "out": str(out), "versions": idx["versions"], "summary": idx["summary"]})
        _emit(summaries[0] if len(summaries) == 1 else summaries)
        return 0

    idx = _load_index(args.game, args.index)
    if args.action == "diff-archetype":
        res = diff_class_and_archetype(idx, args.class_query, args.archetype_query, level=args.level)
        _emit(res, args.output)
        return 0
    if args.action == "who-grants":
        res = who_grants_feature(idx, args.feature_query)
        _emit(res, args.output)
        return 0 if res["count"] > 0 else 2
    if args.action == "mythic-paths":
        _emit({"game": idx["game"], "versions": idx["versions"], "mythicPaths": idx["mythicPaths"]})
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())

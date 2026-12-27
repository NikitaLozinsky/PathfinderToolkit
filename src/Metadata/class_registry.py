"""Game class & archetype registry with explicit coverage boundaries (card 23.1.1).

Builds separate, read-only registries for WotR and Kingmaker from local
blueprint SQLite indexes and raw blueprint dumps without merging duplicate
names across GUIDs or across games.
"""
import argparse
from collections import defaultdict
from contextlib import closing
import json
import os
from pathlib import Path
import re
import sqlite3
import sys

import api
import blueprints as bp

SCHEMA_VERSION = 1
DEFAULT_DIR = api.ROOT / "artifacts/classes"
GUID_RE = re.compile(r"^[0-9a-fA-F]{32}$")


def extract_guid(val):
    if not isinstance(val, str):
        return None
    if val.startswith("!bp_") and len(val) == 36 and GUID_RE.fullmatch(val[4:]):
        return val[4:].lower()
    if val.startswith("Blueprint:"):
        parts = val.split(":")
        if len(parts) >= 2 and GUID_RE.fullmatch(parts[1]):
            return parts[1].lower()
    if GUID_RE.fullmatch(val):
        return val.lower()
    return None


def default_registry_path(game):
    return DEFAULT_DIR / f"{game}-registry.json"


def _read_api_version(game, api_db_path):
    if not api_db_path or not Path(api_db_path).is_file():
        return None, None
    try:
        with closing(sqlite3.connect(Path(api_db_path).as_uri() + "?mode=ro", uri=True)) as db:
            if db.execute("pragma user_version").fetchone() != (1,):
                return None, None
            if db.execute("select game from snapshot").fetchall() != [(game,)]:
                return None, None
            row = db.execute(
                "select assembly, sha256 from assemblies where file='Assembly-CSharp.dll'"
            ).fetchone()
            if not row:
                return None, None
            asm_full, sha = row
            m = re.search(r"Version=([\d.]+)", asm_full)
            return (m.group(1) if m else None), sha
    except sqlite3.DatabaseError:
        return None, None


def _read_bp_root_dir(game, bp_root_override=None):
    if bp_root_override is not None:
        return Path(bp_root_override)
    base = Path(os.environ[game + "_BLUEPRINTS"]).absolute()
    return base / "blueprints" if game == "WOTR" else base


def _load_raw_doc(game, bp_root, rel_path):
    full = bp_root / rel_path
    doc = json.loads(full.read_text(encoding="utf-8-sig"))
    if game == "WOTR":
        data = doc.get("Data") if isinstance(doc, dict) else None
        shadow = bool((doc.get("Meta") or {}).get("ShadowDeleted")) if isinstance(doc, dict) else False
    else:
        data = doc if isinstance(doc, dict) else None
        shadow = False
    if not isinstance(data, dict):
        raise ValueError(f"Invalid blueprint payload in {rel_path}")
    return data, shadow


def _classify_class(
    game,
    guid,
    data,
    shadow,
    root_found,
    char_classes,
    mythic_classes,
    pet_classes,
    special_mythics,
):
    is_mythic_flag = bool(data.get("IsMythic"))
    is_prestige = bool(data.get("PrestigeClass"))
    in_char = guid in char_classes
    in_mythic = guid in mythic_classes
    in_pet = guid in pet_classes

    if shadow:
        return "service", "shadow_deleted", None
    if not root_found:
        return "uncertain", None, "missing_blueprint_root"

    if in_mythic:
        subtype = special_mythics.get(guid, "playable_mythic")
        return "mythic", subtype, None
    if is_mythic_flag and not in_mythic:
        return "service", "monster_mythic", None
    if in_char and is_prestige:
        return "prestige", "playable_prestige", None
    if in_char and not is_prestige:
        return "base", "playable_base", None
    if in_pet:
        return "service", "pet", None
    if is_prestige and not in_char:
        return "uncertain", None, "prestige_flag_outside_blueprint_root"
    return "service", "npc_or_monster", None


def build_registry(game, bp_db_path=None, bp_root_dir=None, api_db_path=None):
    if game not in api.FOLDERS:
        raise ValueError(f"Unsupported game: {game}")

    b_db = Path(bp_db_path) if bp_db_path else (bp.CACHE / f"{game}.sqlite")
    if not b_db.is_file():
        raise FileNotFoundError(f"Missing blueprint index: {b_db}")

    bp_root = _read_bp_root_dir(game, bp_root_dir)
    if not bp_root.is_dir():
        raise FileNotFoundError(f"Missing blueprint dump directory: {bp_root}")

    a_db = Path(api_db_path) if api_db_path else api.database(game)
    api_version, game_asm_sha = _read_api_version(game, a_db)

    with closing(sqlite3.connect(b_db.as_uri() + "?mode=ro", uri=True)) as db:
        meta_row = db.execute("select value from metadata").fetchone()
        if not meta_row:
            raise ValueError(f"Missing metadata table entry in {b_db}")
        meta = json.loads(meta_row[0])
        if meta.get("game") != game or meta.get("format") != bp.FORMAT:
            raise ValueError(f"Blueprint index mismatch for {game}: {meta}")

        # 1. Load BlueprintRoot.Progression membership lists
        root_row = db.execute(
            "select guid, path from objects where name='BlueprintRoot' and kind like '%BlueprintRoot' limit 1"
        ).fetchone()
        root_found = False
        root_guid = None
        root_path = None
        char_classes = set()
        mythic_classes = set()
        pet_classes = set()
        special_mythics = {}

        if root_row:
            root_guid, root_path = root_row
            try:
                root_data, _ = _load_raw_doc(game, bp_root, root_path)
                prog = root_data.get("Progression") or {}
                char_classes = {
                    g for x in (prog.get("m_CharacterClasses") or prog.get("CharacterClasses") or [])
                    if (g := extract_guid(x))
                }
                mythic_classes = {
                    g for x in (prog.get("m_CharacterMythics") or [])
                    if (g := extract_guid(x))
                }
                pet_classes = {
                    g for x in (prog.get("m_PetClasses") or [])
                    if (g := extract_guid(x))
                }
                animal_comp = extract_guid(prog.get("m_AnimalCompanion") or prog.get("AnimalCompanion"))
                if animal_comp:
                    pet_classes.add(animal_comp)
                for field, label in (
                    ("m_MythicStartingClass", "mythic_starting"),
                    ("m_MythicCompanionClass", "mythic_companion"),
                    ("m_MythicLegenFake", "mythic_legend_fake"),
                ):
                    g = extract_guid(prog.get(field))
                    if g:
                        special_mythics[g] = label
                root_found = bool(char_classes)
            except Exception:
                root_found = False

        # 2. Preload LocalizedName strings for all classes and archetypes
        class_rows = db.execute(
            "select id, guid, name, path from objects where kind like '%BlueprintCharacterClass' order by name, guid"
        ).fetchall()
        arch_rows = db.execute(
            "select id, guid, name, path from objects where kind like '%BlueprintArchetype' order by name, guid"
        ).fetchall()

        obj_ids = [r[0] for r in class_rows] + [r[0] for r in arch_rows]
        loc_by_id = {}
        if obj_ids:
            # Chunk queries to stay well under SQLite variable limits
            for i in range(0, len(obj_ids), 400):
                chunk = obj_ids[i:i + 400]
                placeholders = ",".join("?" for _ in chunk)
                for oid, ru, en, emb in db.execute(
                    f"select object_id, ru, en, embedded from strings where object_id in ({placeholders}) and field='LocalizedName'",
                    chunk,
                ):
                    loc_by_id[oid] = {
                        "ru": ru or None,
                        "en": en or emb or None,
                    }

        # 3. Build class entries (keyed strictly by (game, guid))
        classes = []
        class_by_guid = {}
        arch_parents = defaultdict(list)

        for oid, guid, name, rel_path in class_rows:
            g = guid.lower()
            loc = loc_by_id.get(oid, {"ru": None, "en": None})
            try:
                data, shadow = _load_raw_doc(game, bp_root, rel_path)
            except Exception as exc:
                entry = {
                    "key": f"{game}:{g}",
                    "game": game,
                    "guid": g,
                    "name": name,
                    "localizedName": loc,
                    "path": rel_path,
                    "category": "uncertain",
                    "subtype": None,
                    "uncertaintyReason": f"unreadable_blueprint:{exc}",
                    "signals": {},
                    "archetypeGuids": [],
                }
                classes.append(entry)
                class_by_guid[g] = entry
                continue

            raw_archs = data.get("m_Archetypes") or data.get("Archetypes") or []
            arch_guids = []
            for ra in raw_archs:
                ag = extract_guid(ra)
                if ag:
                    arch_guids.append(ag)
                    arch_parents[ag].append((g, name))

            category, subtype, reason = _classify_class(
                game,
                g,
                data,
                shadow,
                root_found,
                char_classes,
                mythic_classes,
                pet_classes,
                special_mythics,
            )

            prog_ref = extract_guid(data.get("m_Progression") or data.get("Progression"))
            spellbook_ref = extract_guid(data.get("m_Spellbook") or data.get("Spellbook"))
            entry = {
                "key": f"{game}:{g}",
                "game": game,
                "guid": g,
                "name": name,
                "localizedName": loc,
                "path": rel_path,
                "category": category,
                "subtype": subtype,
                "uncertaintyReason": reason,
                "signals": {
                    "inCharacterClasses": g in char_classes,
                    "inCharacterMythics": g in mythic_classes,
                    "inPetClasses": g in pet_classes,
                    "isPrestigeClass": bool(data.get("PrestigeClass")),
                    "isMythicFlag": bool(data.get("IsMythic")),
                    "hideIfRestricted": bool(data.get("HideIfRestricted")),
                    "shadowDeleted": shadow,
                    "hitDie": data.get("HitDie"),
                    "skillPoints": data.get("SkillPoints"),
                    "hasSpellbook": spellbook_ref is not None,
                    "spellbookGuid": spellbook_ref,
                    "progressionGuid": prog_ref,
                    "archetypeCount": len(arch_guids),
                },
                "archetypeGuids": arch_guids,
            }
            classes.append(entry)
            class_by_guid[g] = entry

        # 4. Build archetype entries (keyed strictly by (game, guid))
        archetypes = []
        for oid, guid, name, rel_path in arch_rows:
            g = guid.lower()
            loc = loc_by_id.get(oid, {"ru": None, "en": None})
            parents = arch_parents.get(g, [])
            parent_guids = [pg for pg, _ in parents]
            parent_names = [pn for _, pn in parents]

            try:
                data, shadow = _load_raw_doc(game, bp_root, rel_path)
            except Exception as exc:
                archetypes.append({
                    "key": f"{game}:{g}",
                    "game": game,
                    "guid": g,
                    "name": name,
                    "localizedName": loc,
                    "path": rel_path,
                    "category": "uncertain",
                    "uncertaintyReason": f"unreadable_blueprint:{exc}",
                    "parentClassGuids": parent_guids,
                    "parentClassNames": parent_names,
                    "signals": {},
                })
                continue

            if shadow:
                arch_cat = "service"
                arch_reason = None
            elif not parents:
                arch_cat = "uncertain"
                arch_reason = "unlinked_archetype"
            else:
                parent_cats = {class_by_guid[pg]["category"] for pg in parent_guids if pg in class_by_guid}
                playable_cats = parent_cats & {"base", "prestige", "mythic"}
                if len(parent_cats) == 1:
                    arch_cat = next(iter(parent_cats))
                    arch_reason = None if arch_cat != "uncertain" else class_by_guid[parent_guids[0]]["uncertaintyReason"]
                elif len(playable_cats) == 1 and parent_cats <= (playable_cats | {"service"}):
                    arch_cat = next(iter(playable_cats))
                    arch_reason = None
                else:
                    arch_cat = "uncertain"
                    arch_reason = "multi_parent_category_mismatch"

            replace_sb = extract_guid(data.get("m_ReplaceSpellbook") or data.get("ReplaceSpellbook"))
            add_levels = len(data.get("AddFeatures") or [])
            rem_levels = len(data.get("RemoveFeatures") or [])
            archetypes.append({
                "key": f"{game}:{g}",
                "game": game,
                "guid": g,
                "name": name,
                "localizedName": loc,
                "path": rel_path,
                "category": arch_cat,
                "uncertaintyReason": arch_reason,
                "parentClassGuids": parent_guids,
                "parentClassNames": parent_names,
                "signals": {
                    "hideIfRestricted": bool(data.get("HideIfRestricted")),
                    "shadowDeleted": shadow,
                    "replacesSpellbook": replace_sb is not None,
                    "replaceSpellbookGuid": replace_sb,
                    "addFeatureLevels": add_levels,
                    "removeFeatureLevels": rem_levels,
                },
            })

    # 5. Sort deterministically and detect name collisions without merging
    cat_order = {"base": 0, "prestige": 1, "mythic": 2, "service": 3, "uncertain": 4}
    classes.sort(key=lambda x: (cat_order.get(x["category"], 9), x["name"].lower(), x["guid"]))
    archetypes.sort(key=lambda x: (cat_order.get(x["category"], 9), x["name"].lower(), x["guid"]))

    def _find_collisions(entries, kind_label):
        by_name = defaultdict(list)
        by_loc_en = defaultdict(list)
        for e in entries:
            by_name[e["name"]].append(e)
            en = (e.get("localizedName") or {}).get("en")
            if en:
                by_loc_en[en].append(e)
        name_dups = [
            {
                "kind": kind_label,
                "name": nm,
                "count": len(items),
                "entries": [
                    {
                        "guid": it["guid"],
                        "category": it["category"],
                        "path": it["path"],
                        "parentClassNames": it.get("parentClassNames", []),
                    }
                    for it in items
                ],
            }
            for nm, items in sorted(by_name.items())
            if len(items) > 1
        ]
        loc_dups = [
            {
                "kind": kind_label,
                "localizedEn": en,
                "count": len(items),
                "entries": [
                    {
                        "guid": it["guid"],
                        "name": it["name"],
                        "category": it["category"],
                        "parentClassNames": it.get("parentClassNames", []),
                    }
                    for it in items
                ],
            }
            for en, items in sorted(by_loc_en.items())
            if len(items) > 1
        ]
        return name_dups, loc_dups

    cls_name_dups, cls_loc_dups = _find_collisions(classes, "class")
    arch_name_dups, arch_loc_dups = _find_collisions(archetypes, "archetype")

    def _count_cats(entries):
        counts = {k: 0 for k in ("base", "prestige", "mythic", "service", "uncertain")}
        for e in entries:
            counts[e["category"]] = counts.get(e["category"], 0) + 1
        return counts

    return {
        "schema": SCHEMA_VERSION,
        "game": game,
        "versions": {
            "blueprintRevision": meta.get("revision"),
            "blueprintFormat": meta.get("format"),
            "apiAssemblyVersion": api_version,
            "gameAssemblySha256": game_asm_sha,
        },
        "scope": {
            "source": "static_blueprint_dump_and_index",
            "blueprintRootFound": root_found,
            "blueprintRootGuid": root_guid,
            "blueprintRootPath": root_path,
            "includedKinds": ["BlueprintCharacterClass", "BlueprintArchetype"],
            "excluded": [
                "runtime_mod_patches",
                "dlc_entitlement_checks",
                "live_character_creation_ui",
            ],
            "mergeDuplicateNames": False,
            "notes": [
                "Реестр строится отдельно для каждой игры (WOTR и KM не объединяются).",
                "Одинаковые внутренние и локализованные имена не объединяются; первичный ключ — (game, guid).",
                "Категории определяются по BlueprintRoot.Progression и полям BlueprintCharacterClass без запуска игры.",
                "Архетипы вне списков m_Archetypes/Archetypes всех классов помечаются как uncertain (unlinked_archetype).",
            ],
        },
        "summary": {
            "totalClasses": len(classes),
            "classesByCategory": _count_cats(classes),
            "totalArchetypes": len(archetypes),
            "archetypesByCategory": _count_cats(archetypes),
            "duplicateClassNames": len(cls_name_dups),
            "duplicateArchetypeNames": len(arch_name_dups),
            "duplicateClassLocalizedNames": len(cls_loc_dups),
            "duplicateArchetypeLocalizedNames": len(arch_loc_dups),
        },
        "nameCollisions": {
            "classNames": cls_name_dups,
            "archetypeNames": arch_name_dups,
            "classLocalizedEn": cls_loc_dups,
            "archetypeLocalizedEn": arch_loc_dups,
        },
        "classes": classes,
        "archetypes": archetypes,
    }


def find_entries(registry, query):
    q = query.strip().lower()
    matches = []
    for kind, bucket in (("class", registry.get("classes") or []), ("archetype", registry.get("archetypes") or [])):
        for item in bucket:
            loc = item.get("localizedName") or {}
            if (
                item["guid"].lower() == q
                or item["name"].lower() == q
                or (loc.get("en") or "").lower() == q
                or (loc.get("ru") or "").lower() == q
            ):
                matches.append({"kind": kind, **item})
    return matches


def _emit(data, out_path=None):
    text = json.dumps(data, indent=2, ensure_ascii=False)
    if out_path:
        p = Path(out_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text + "\n", encoding="utf-8")
    else:
        sys.stdout.buffer.write((text + "\n").encode("utf-8"))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build and inspect WotR/KM class & archetype registries (card 23.1.1).")
    sub = parser.add_subparsers(dest="action", required=True)

    p_build = sub.add_parser("build", help="Build registry JSON for WOTR, KM, or ALL.")
    p_build.add_argument("game", choices=["WOTR", "KM", "ALL"])
    p_build.add_argument("--bp-db", type=Path, help="Override blueprint SQLite path (single game only)")
    p_build.add_argument("--bp-root", type=Path, help="Override raw blueprint dump root (single game only)")
    p_build.add_argument("--api-db", type=Path, help="Override API SQLite path (single game only)")
    p_build.add_argument("--output", type=Path, help="Output JSON path (default: artifacts/classes/<GAME>-registry.json)")
    p_build.add_argument("--stdout", action="store_true", help="Print full registry JSON to stdout instead of summary")

    p_sum = sub.add_parser("summary", help="Print compact summary of a built registry.")
    p_sum.add_argument("game", choices=["WOTR", "KM"])
    p_sum.add_argument("--registry", type=Path, help="Path to registry JSON")

    p_ins = sub.add_parser("inspect", help="Inspect all entries matching exact GUID or name (never merges duplicates).")
    p_ins.add_argument("game", choices=["WOTR", "KM"])
    p_ins.add_argument("query", help="GUID, internal name, or RU/EN localized name")
    p_ins.add_argument("--registry", type=Path, help="Path to registry JSON")

    args = parser.parse_args(argv)

    if args.action == "build":
        games = ["WOTR", "KM"] if args.game == "ALL" else [args.game]
        results = []
        for g in games:
            reg = build_registry(
                g,
                bp_db_path=args.bp_db if len(games) == 1 else None,
                bp_root_dir=args.bp_root if len(games) == 1 else None,
                api_db_path=args.api_db if len(games) == 1 else None,
            )
            out = args.output if (args.output and len(games) == 1) else default_registry_path(g)
            _emit(reg, out)
            if args.stdout and len(games) == 1:
                _emit(reg)
                return 0
            results.append({
                "game": g,
                "out": str(out),
                "versions": reg["versions"],
                "summary": reg["summary"],
            })
        _emit(results[0] if len(results) == 1 else results)
        return 0

    reg_path = args.registry or default_registry_path(args.game)
    if not reg_path.is_file():
        raise FileNotFoundError(f"Registry not found: {reg_path}. Run `build {args.game}` first.")
    reg = json.loads(reg_path.read_text(encoding="utf-8-sig"))

    if args.action == "summary":
        _emit({
            "game": reg["game"],
            "versions": reg["versions"],
            "scope": reg["scope"],
            "summary": reg["summary"],
            "nameCollisions": reg["nameCollisions"],
        })
        return 0

    matches = find_entries(reg, args.query)
    _emit({"game": reg["game"], "query": args.query, "count": len(matches), "matches": matches})
    return 0 if matches else 2


if __name__ == "__main__":
    sys.exit(main())

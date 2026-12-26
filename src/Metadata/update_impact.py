"""Game update impact report for mods (card 13.3.2).

Compares a previous (baseline) and new snapshot of API, blueprints
(including localization), and mod patches within the same game (WOTR or KM).
Never mutates user mod profiles, game files, or SQLite indexes.
"""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import sys

import api
import blueprints as bp
import patch_map as pm

SCHEMA_VERSION = 1
DEFAULT_DIR = api.ROOT / "artifacts/update-impact"
GUID_RE = re.compile(r"^[0-9a-fA-F]{32}$")


def short_assembly_name(assembly_full):
    if not assembly_full:
        return ""
    return str(assembly_full).split(",", 1)[0].strip()


def api_track_key(assembly_name, owner, member_name):
    return f"{short_assembly_name(assembly_name)}|{owner}|{member_name}"


def default_baseline_path(game):
    return DEFAULT_DIR / game / "baseline.json"


def _inspect_api_db(game, api_db_path, tracked_keys):
    info = {
        "status": "missing",
        "path": str(api_db_path) if api_db_path else None,
        "assemblyVersion": None,
        "gameAssemblySha256": None,
        "assemblyCount": 0,
        "typeCount": 0,
        "memberCount": 0,
        "assemblies": {},
    }
    tracked = {}
    if not api_db_path or not Path(api_db_path).is_file():
        return info, tracked

    try:
        with closing(sqlite3.connect(Path(api_db_path).as_uri() + "?mode=ro", uri=True)) as db:
            ver = db.execute("pragma user_version").fetchone()
            snap = db.execute("select game from snapshot").fetchall()
            if ver != (1,) or snap != [(game,)]:
                info["status"] = "invalid"
                info["error"] = f"schema_or_game_mismatch:version={ver},snapshot={snap}"
                return info, tracked

            asm_rows = db.execute("select assembly, file, sha256 from assemblies order by file").fetchall()
            type_count = db.execute("select count(*) from types").fetchone()[0]
            member_count = db.execute("select count(*) from members").fetchone()[0]

            assemblies_by_file = {}
            asm_full_by_short = {}
            game_asm_sha = None
            game_asm_ver = None
            for asm_full, fname, digest in asm_rows:
                assemblies_by_file[fname] = digest
                asm_full_by_short.setdefault(short_assembly_name(asm_full), []).append(asm_full)
                if fname == "Assembly-CSharp.dll":
                    game_asm_sha = digest
                    m = re.search(r"Version=([\d.]+)", asm_full)
                    if m:
                        game_asm_ver = m.group(1)

            info["assemblyCount"] = len(asm_rows)
            info["typeCount"] = type_count
            info["memberCount"] = member_count
            info["assemblies"] = assemblies_by_file
            info["gameAssemblySha256"] = game_asm_sha
            info["assemblyVersion"] = game_asm_ver

            if len(asm_rows) == 0 or type_count == 0 or member_count == 0 or game_asm_sha is None:
                info["status"] = "incomplete"
                info["error"] = "empty_or_missing_assembly_csharp"
                return info, tracked

            info["status"] = "ok"

            for key in sorted(set(tracked_keys)):
                parts = key.split("|", 2)
                if len(parts) != 3:
                    continue
                asm_short, owner, member_name = parts
                full_names = asm_full_by_short.get(asm_short, [])
                if not full_names:
                    tracked[key] = {
                        "assemblyShort": asm_short,
                        "owner": owner,
                        "name": member_name,
                        "assemblyExists": False,
                        "typeExists": False,
                        "signatures": [],
                        "kinds": [],
                    }
                    continue

                placeholders = ",".join("?" for _ in full_names)
                type_row = db.execute(
                    f"select assembly, owner from types where assembly in ({placeholders}) and owner=?",
                    (*full_names, owner),
                ).fetchone()
                type_exists = type_row is not None

                mem_rows = db.execute(
                    f"select kind, signature from members where assembly in ({placeholders}) and owner=? and name=? order by signature",
                    (*full_names, owner, member_name),
                ).fetchall()
                sigs = sorted({r[1] for r in mem_rows})
                kinds = sorted({r[0] for r in mem_rows})
                tracked[key] = {
                    "assemblyShort": asm_short,
                    "owner": owner,
                    "name": member_name,
                    "assemblyExists": True,
                    "typeExists": type_exists,
                    "signatures": sigs,
                    "kinds": kinds,
                }
    except sqlite3.DatabaseError as exc:
        info["status"] = "invalid"
        info["error"] = str(exc)

    return info, tracked


def _inspect_bp_db(game, bp_db_path, tracked_guids):
    info = {
        "status": "missing",
        "path": str(bp_db_path) if bp_db_path else None,
        "revision": None,
        "format": None,
        "objectCount": 0,
        "stringCount": 0,
        "localizationDigest": None,
    }
    tracked = {}
    if not bp_db_path or not Path(bp_db_path).is_file():
        return info, tracked

    try:
        with closing(sqlite3.connect(Path(bp_db_path).as_uri() + "?mode=ro", uri=True)) as db:
            meta_row = db.execute("select value from metadata").fetchone()
            if not meta_row:
                info["status"] = "invalid"
                info["error"] = "missing_metadata"
                return info, tracked
            meta = json.loads(meta_row[0])
            if meta.get("game") != game or meta.get("format") != bp.FORMAT:
                info["status"] = "invalid"
                info["error"] = f"metadata_mismatch:game={meta.get('game')},format={meta.get('format')}"
                return info, tracked

            obj_count = db.execute("select count(*) from objects").fetchone()[0]
            str_count = db.execute("select count(*) from strings").fetchone()[0]
            info["revision"] = meta.get("revision")
            info["format"] = meta.get("format")
            info["objectCount"] = obj_count
            info["stringCount"] = str_count

            if obj_count == 0:
                info["status"] = "incomplete"
                info["error"] = "zero_objects"
                return info, tracked

            loc_hash = hashlib.sha256()
            for guid, field, key, embedded, ru, en in db.execute(
                """select o.guid, s.field, coalesce(s.key, ''), coalesce(s.embedded, ''),
                          coalesce(s.ru, ''), coalesce(s.en, '')
                   from strings s join objects o on o.id = s.object_id
                   order by o.guid, s.field, s.key"""
            ):
                loc_hash.update(f"{guid}\0{field}\0{key}\0{embedded}\0{ru}\0{en}\n".encode("utf-8"))
            info["localizationDigest"] = loc_hash.hexdigest()
            info["status"] = "ok"

            clean_guids = sorted({g.lower() for g in tracked_guids if isinstance(g, str) and GUID_RE.fullmatch(g)})
            for g in clean_guids:
                obj_row = db.execute(
                    "select id, guid, name, kind, path from objects where guid=? order by id limit 1",
                    (g,),
                ).fetchone()
                if not obj_row:
                    tracked[g] = None
                    continue
                obj_id, guid_val, name, kind, rel_path = obj_row
                str_rows = db.execute(
                    """select field, coalesce(key, ''), coalesce(embedded, ''),
                              coalesce(ru, ''), coalesce(en, '')
                       from strings where object_id=? order by field, key""",
                    (obj_id,),
                ).fetchall()
                tracked[g] = {
                    "guid": guid_val,
                    "name": name,
                    "kind": kind,
                    "path": rel_path,
                    "strings": [
                        {
                            "field": r[0],
                            "key": r[1],
                            "embedded": r[2],
                            "ru": r[3],
                            "en": r[4],
                        }
                        for r in str_rows
                    ],
                }
    except (sqlite3.DatabaseError, ValueError, KeyError) as exc:
        info["status"] = "invalid"
        info["error"] = str(exc)

    return info, tracked


def _extract_consumers_from_patch_map(report, extra_consumers=None):
    mods = {}
    for m in report.get("mods") or []:
        mid = m.get("modId")
        if mid:
            mods[mid] = {
                "modId": mid,
                "manager": m.get("manager"),
                "version": m.get("version"),
                "state": m.get("state", "unknown"),
            }

    harmony = []
    for target in (report.get("harmony") or {}).get("targets") or []:
        asm_full = target.get("declaringAssembly") or ""
        asm_short = short_assembly_name(asm_full)
        owner = target.get("declaringType") or ""
        method_name = target.get("methodName") or ""
        signature = target.get("signature") or ""
        tkey = target.get("targetKey") or ""
        for p in target.get("patches") or []:
            harmony.append({
                "modId": p.get("modId"),
                "modState": p.get("modState", "unknown"),
                "patchClass": p.get("patchClass"),
                "patchMethod": p.get("patchMethod"),
                "patchKinds": list(p.get("patchKinds") or []),
                "declaringAssembly": asm_full,
                "assemblyShort": asm_short,
                "declaringType": owner,
                "methodName": method_name,
                "signature": signature,
                "targetKey": tkey,
                "trackKey": api_track_key(asm_short, owner, method_name),
            })

    unresolved = []
    for u in (report.get("harmony") or {}).get("unresolvedPatches") or []:
        unresolved.append({
            "modId": u.get("modId"),
            "modState": u.get("modState", "unknown"),
            "patchClass": u.get("patchClass"),
            "patchMethod": u.get("patchMethod"),
            "targetType": u.get("targetType"),
            "targetMethod": u.get("targetMethod"),
            "reason": u.get("reason"),
        })

    lost_args = []
    for la in (report.get("harmony") or {}).get("lostArguments") or []:
        lost_args.append({
            "modId": la.get("modId"),
            "modState": la.get("modState", "unknown"),
            "patchClass": la.get("patchClass"),
            "patchMethod": la.get("patchMethod"),
            "targetKey": la.get("targetKey"),
            "missingArguments": list(la.get("missingArguments") or []),
        })

    owlcat = []
    for entry in (report.get("owlcat") or {}).get("targets") or []:
        guid = (entry.get("guid") or "").lower()
        if not GUID_RE.fullmatch(guid):
            continue
        for t in entry.get("touches") or []:
            owlcat.append({
                "modId": t.get("modId"),
                "modState": t.get("modState", "unknown"),
                "guid": guid,
                "mode": t.get("mode"),
                "file": t.get("file"),
                "fields": [f.get("path") for f in (t.get("fields") or []) if isinstance(f, dict) and f.get("path")],
            })

    extra_api = []
    extra_bp = []
    for item in extra_consumers or []:
        if not isinstance(item, dict):
            continue
        mid = item.get("modId") or item.get("consumerId")
        if mid and mid not in mods:
            mods[mid] = {
                "modId": mid,
                "manager": item.get("manager", "external"),
                "version": item.get("version"),
                "state": item.get("modState", "enabled"),
            }
        kind = item.get("kind")
        if kind == "api":
            asm_short = short_assembly_name(item.get("assembly") or "Assembly-CSharp")
            owner = item.get("declaringType") or ""
            mname = item.get("methodName") or item.get("memberName") or ""
            sig = item.get("signature") or ""
            extra_api.append({
                "modId": mid,
                "modState": item.get("modState", "enabled"),
                "patchClass": item.get("patchClass") or item.get("source") or "",
                "patchMethod": item.get("patchMethod") or "",
                "patchKinds": list(item.get("patchKinds") or ["reference"]),
                "declaringAssembly": item.get("assembly") or asm_short,
                "assemblyShort": asm_short,
                "declaringType": owner,
                "methodName": mname,
                "signature": sig,
                "targetKey": f"{asm_short}|{owner}|{sig}",
                "trackKey": api_track_key(asm_short, owner, mname),
            })
        elif kind == "blueprint":
            g = (item.get("guid") or "").lower()
            if GUID_RE.fullmatch(g):
                extra_bp.append({
                    "modId": mid,
                    "modState": item.get("modState", "enabled"),
                    "guid": g,
                    "mode": item.get("mode", "reference"),
                    "file": item.get("file") or "",
                    "fields": list(item.get("fields") or []),
                })

    return {
        "mods": mods,
        "harmony": harmony + extra_api,
        "harmonyUnresolved": unresolved,
        "harmonyLostArguments": lost_args,
        "owlcat": owlcat + extra_bp,
    }


def capture_snapshot(
    game,
    api_db=None,
    bp_db=None,
    patch_map_data=None,
    patch_map_path=None,
    umm_dirs=None,
    umm_params=None,
    omm_dirs=None,
    omm_settings=None,
    managed_dir=None,
    decompiled_dir=None,
    filter_mods=None,
    extra_api_keys=None,
    extra_bp_guids=None,
    extra_consumers=None,
):
    a_db = Path(api_db) if api_db else api.database(game)
    b_db = Path(bp_db) if bp_db else (bp.CACHE / f"{game}.sqlite")

    pm_info = {"status": "ok", "source": "live_build", "totalMods": 0, "harmonyTargets": 0, "owlcatTargets": 0}
    report = None
    if patch_map_data is not None:
        report = patch_map_data
        pm_info["source"] = "inline"
    elif patch_map_path is not None:
        p = Path(patch_map_path)
        pm_info["source"] = str(p)
        if not p.is_file():
            pm_info["status"] = "missing"
        else:
            try:
                report = json.loads(p.read_text(encoding="utf-8-sig"))
                if report.get("game") and report.get("game") != game:
                    pm_info["status"] = "invalid"
                    pm_info["error"] = f"patch_map_game_mismatch:{report.get('game')}"
                    report = None
            except Exception as exc:
                pm_info["status"] = "invalid"
                pm_info["error"] = str(exc)
    else:
        report = pm.build_patch_map(
            game,
            umm_dirs=umm_dirs,
            umm_params=umm_params,
            omm_dirs=omm_dirs,
            omm_settings=omm_settings,
            api_db=a_db,
            bp_db=b_db,
            managed_dir=managed_dir,
            decompiled_dir=decompiled_dir,
            filter_mods=filter_mods,
            only_overlaps=False,
            verify_bp=False,
            live_bridge=False,
        )

    consumers = _extract_consumers_from_patch_map(report or {}, extra_consumers=extra_consumers)
    if report is not None:
        pm_info["totalMods"] = len(consumers["mods"])
        pm_info["harmonyTargets"] = len(consumers["harmony"])
        pm_info["owlcatTargets"] = len(consumers["owlcat"])

    api_keys = set(extra_api_keys or [])
    for h in consumers["harmony"]:
        if h["assemblyShort"] and h["declaringType"] and h["methodName"]:
            api_keys.add(h["trackKey"])

    bp_guids = set(extra_bp_guids or [])
    for o in consumers["owlcat"]:
        bp_guids.add(o["guid"])

    api_info, tracked_api = _inspect_api_db(game, a_db, api_keys)
    bp_info, tracked_bp = _inspect_bp_db(game, b_db, bp_guids)

    return {
        "schema": SCHEMA_VERSION,
        "game": game,
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "inputs": {
            "api": api_info,
            "blueprints": bp_info,
            "patchMap": pm_info,
        },
        "trackedApi": tracked_api,
        "trackedBlueprints": tracked_bp,
        "consumers": consumers,
    }


def _string_map(bp_entry):
    out = {}
    if not bp_entry:
        return out
    for s in bp_entry.get("strings") or []:
        ident = (s.get("field") or "", s.get("key") or "")
        out[ident] = {
            "field": s.get("field") or "",
            "key": s.get("key") or "",
            "embedded": s.get("embedded") or "",
            "ru": s.get("ru") or "",
            "en": s.get("en") or "",
        }
    return out


def _recommended_steps(game, mod_id, api_breaking, bp_breaking, loc_only):
    steps = []
    if api_breaking:
        steps.append(f"py -3.13 -B src/Metadata/modcheck.py {game} <project> <package>")
        steps.append(f"py -3.13 -B src/Metadata/patch_map.py {game} --mod {mod_id}")
        steps.append("Обновить сигнатуры/перегрузки Harmony в исходниках мода и пересобрать DLL")
        steps.append("Прогнать изолированный рецепт проверки на ручной копии сейва без изменения рабочего профиля")
    elif bp_breaking:
        steps.append(f"py -3.13 -B src/Metadata/patch_map.py {game} --mod {mod_id}")
        steps.append("Проверить удалённые или сменившие тип GUID в Owlcat .patch/.jbp")
        steps.append("Прогнать изолированный рецепт проверки на ручной копии сейва без изменения рабочего профиля")
    elif loc_only:
        steps.append("Проверить текстовые правки локализации при необходимости (пересборка API не требуется)")
    return steps


def compare_snapshots(before, after, command=None):
    if before.get("game") != after.get("game"):
        raise ValueError(f"Cross-game comparison is not allowed: {before.get('game')} vs {after.get('game')}")
    game = before["game"]

    b_in = before.get("inputs") or {}
    a_in = after.get("inputs") or {}
    b_api = b_in.get("api") or {}
    a_api = a_in.get("api") or {}
    b_bp = b_in.get("blueprints") or {}
    a_bp = a_in.get("blueprints") or {}
    b_pm = b_in.get("patchMap") or {}
    a_pm = a_in.get("patchMap") or {}

    input_issues = []
    api_comparable = True
    bp_comparable = True

    if b_api.get("status") != "ok":
        api_comparable = False
        input_issues.append({
            "domain": "api",
            "side": "before",
            "status": b_api.get("status", "missing"),
            "error": b_api.get("error"),
            "message": "В базовом снимке отсутствует или повреждён API-индекс; массовое удаление не засчитывается.",
        })
    if a_api.get("status") != "ok":
        api_comparable = False
        input_issues.append({
            "domain": "api",
            "side": "after",
            "status": a_api.get("status", "missing"),
            "error": a_api.get("error"),
            "message": "В новом снимке отсутствует или повреждён API-индекс; массовое удаление не засчитывается.",
        })

    if b_bp.get("status") != "ok":
        bp_comparable = False
        input_issues.append({
            "domain": "blueprints",
            "side": "before",
            "status": b_bp.get("status", "missing"),
            "error": b_bp.get("error"),
            "message": "В базовом снимке отсутствует или повреждён индекс блюпринтов; массовое удаление не засчитывается.",
        })
    if a_bp.get("status") != "ok":
        bp_comparable = False
        input_issues.append({
            "domain": "blueprints",
            "side": "after",
            "status": a_bp.get("status", "missing"),
            "error": a_bp.get("error"),
            "message": "В новом снимке отсутствует или повреждён индекс блюпринтов; массовое удаление не засчитывается.",
        })

    if b_pm.get("status") != "ok":
        input_issues.append({
            "domain": "patchMap",
            "side": "before",
            "status": b_pm.get("status", "missing"),
            "error": b_pm.get("error"),
            "message": "В базовом снимке отсутствует или повреждена карта патчей.",
        })
    if a_pm.get("status") != "ok":
        input_issues.append({
            "domain": "patchMap",
            "side": "after",
            "status": a_pm.get("status", "missing"),
            "error": a_pm.get("error"),
            "message": "В новом снимке отсутствует или повреждена карта патчей.",
        })

    changes = []
    changed_assemblies = []

    b_cons = before.get("consumers") or {}
    a_cons = after.get("consumers") or {}
    mods_meta = {}
    mods_meta.update(b_cons.get("mods") or {})
    mods_meta.update(a_cons.get("mods") or {})

    # 1. API comparison (only when both sides are valid & complete)
    if api_comparable:
        b_asms = b_api.get("assemblies") or {}
        a_asms = a_api.get("assemblies") or {}
        for fname in sorted(set(b_asms) | set(a_asms)):
            if b_asms.get(fname) != a_asms.get(fname):
                changed_assemblies.append({
                    "file": fname,
                    "beforeSha256": b_asms.get(fname),
                    "afterSha256": a_asms.get(fname),
                })

        a_tracked_api = after.get("trackedApi") or {}
        b_tracked_api = before.get("trackedApi") or {}

        # Group confirmed Harmony consumers by (trackKey, signature)
        harmony_by_target = {}
        for h in b_cons.get("harmony") or []:
            tkey = h.get("trackKey") or api_track_key(h.get("assemblyShort"), h.get("declaringType"), h.get("methodName"))
            sig = h.get("signature") or ""
            harmony_by_target.setdefault((tkey, sig), []).append(h)

        for (tkey, sig), h_list in sorted(harmony_by_target.items()):
            after_entry = a_tracked_api.get(tkey)
            if after_entry is None:
                continue
            new_sigs = list(after_entry.get("signatures") or [])
            if sig in new_sigs:
                continue

            consumer_refs = [
                {
                    "modId": h.get("modId"),
                    "modState": h.get("modState", "unknown"),
                    "patchClass": h.get("patchClass"),
                    "patchMethod": h.get("patchMethod"),
                    "patchKinds": h.get("patchKinds") or [],
                }
                for h in h_list
            ]
            before_entry = b_tracked_api.get(tkey) or {}
            asm_short = after_entry.get("assemblyShort") or before_entry.get("assemblyShort")
            owner = after_entry.get("owner") or before_entry.get("owner")
            mname = after_entry.get("name") or before_entry.get("name")

            if not after_entry.get("typeExists", False):
                change_kind = "api_type_removed"
            elif new_sigs:
                change_kind = "api_signature_changed"
            else:
                change_kind = "api_member_removed"

            changes.append({
                "kind": change_kind,
                "domain": "api",
                "severity": "error",
                "breaksApi": True,
                "breaksBlueprint": False,
                "assembly": asm_short,
                "declaringType": owner,
                "memberName": mname,
                "oldSignature": sig,
                "newSignatures": new_sigs,
                "consumers": consumer_refs,
            })

        # Detect newly unresolved Harmony patches or newly lost arguments
        b_unres_set = {
            (u.get("modId"), u.get("patchClass"), u.get("patchMethod"), u.get("targetType"), u.get("targetMethod"))
            for u in (b_cons.get("harmonyUnresolved") or [])
        }
        for u in a_cons.get("harmonyUnresolved") or []:
            ident = (u.get("modId"), u.get("patchClass"), u.get("patchMethod"), u.get("targetType"), u.get("targetMethod"))
            if ident not in b_unres_set:
                changes.append({
                    "kind": "harmony_patch_unresolved",
                    "domain": "api",
                    "severity": "error",
                    "breaksApi": True,
                    "breaksBlueprint": False,
                    "declaringType": u.get("targetType"),
                    "memberName": u.get("targetMethod"),
                    "reason": u.get("reason"),
                    "consumers": [{
                        "modId": u.get("modId"),
                        "modState": u.get("modState", "unknown"),
                        "patchClass": u.get("patchClass"),
                        "patchMethod": u.get("patchMethod"),
                    }],
                })

        b_lost_set = {
            (la.get("modId"), la.get("patchClass"), la.get("patchMethod"), la.get("targetKey"), tuple(la.get("missingArguments") or []))
            for la in (b_cons.get("harmonyLostArguments") or [])
        }
        for la in a_cons.get("harmonyLostArguments") or []:
            ident = (la.get("modId"), la.get("patchClass"), la.get("patchMethod"), la.get("targetKey"), tuple(la.get("missingArguments") or []))
            if ident not in b_lost_set:
                changes.append({
                    "kind": "harmony_argument_lost",
                    "domain": "api",
                    "severity": "error",
                    "breaksApi": True,
                    "breaksBlueprint": False,
                    "targetKey": la.get("targetKey"),
                    "missingArguments": la.get("missingArguments") or [],
                    "consumers": [{
                        "modId": la.get("modId"),
                        "modState": la.get("modState", "unknown"),
                        "patchClass": la.get("patchClass"),
                        "patchMethod": la.get("patchMethod"),
                    }],
                })

    # 2. Blueprint & Localization comparison (only when both sides are valid & complete)
    loc_changes_recorded = False
    if bp_comparable:
        b_tracked_bp = before.get("trackedBlueprints") or {}
        a_tracked_bp = after.get("trackedBlueprints") or {}

        owlcat_by_guid = {}
        for o in b_cons.get("owlcat") or []:
            g = (o.get("guid") or "").lower()
            if g:
                owlcat_by_guid.setdefault(g, []).append({
                    "modId": o.get("modId"),
                    "modState": o.get("modState", "unknown"),
                    "mode": o.get("mode"),
                    "file": o.get("file"),
                    "fields": o.get("fields") or [],
                })

        for g in sorted(b_tracked_bp.keys()):
            b_entry = b_tracked_bp.get(g)
            if b_entry is None:
                continue
            a_entry = a_tracked_bp.get(g)
            cons = owlcat_by_guid.get(g, [])

            if a_entry is None:
                changes.append({
                    "kind": "blueprint_removed",
                    "domain": "blueprints",
                    "severity": "error",
                    "breaksApi": False,
                    "breaksBlueprint": True,
                    "guid": g,
                    "name": b_entry.get("name"),
                    "oldKind": b_entry.get("kind"),
                    "consumers": cons,
                })
                continue

            if b_entry.get("kind") != a_entry.get("kind"):
                changes.append({
                    "kind": "blueprint_kind_changed",
                    "domain": "blueprints",
                    "severity": "warning",
                    "breaksApi": False,
                    "breaksBlueprint": True,
                    "guid": g,
                    "name": a_entry.get("name"),
                    "oldKind": b_entry.get("kind"),
                    "newKind": a_entry.get("kind"),
                    "consumers": cons,
                })

            b_strs = _string_map(b_entry)
            a_strs = _string_map(a_entry)
            for ident in sorted(set(b_strs) | set(a_strs)):
                bs = b_strs.get(ident)
                as_ = a_strs.get(ident)
                if bs != as_:
                    loc_changes_recorded = True
                    changes.append({
                        "kind": "localization_changed",
                        "domain": "localization",
                        "severity": "info",
                        "breaksApi": False,
                        "breaksBlueprint": False,
                        "guid": g,
                        "name": a_entry.get("name"),
                        "field": ident[0],
                        "key": ident[1],
                        "before": bs,
                        "after": as_,
                        "consumers": cons,
                    })

        if (
            not loc_changes_recorded
            and b_bp.get("localizationDigest")
            and a_bp.get("localizationDigest")
            and b_bp.get("localizationDigest") != a_bp.get("localizationDigest")
        ):
            changes.append({
                "kind": "localization_changed",
                "domain": "localization",
                "severity": "info",
                "breaksApi": False,
                "breaksBlueprint": False,
                "scope": "global_localization",
                "beforeDigest": b_bp.get("localizationDigest"),
                "afterDigest": a_bp.get("localizationDigest"),
                "consumers": [],
            })

    # 3. Aggregate affected mods & recheck order
    by_mod = {}
    for ch in changes:
        for c in ch.get("consumers") or []:
            mid = c.get("modId")
            if not mid:
                continue
            entry = by_mod.setdefault(mid, {
                "modId": mid,
                "modState": (mods_meta.get(mid) or {}).get("state", c.get("modState", "unknown")),
                "manager": (mods_meta.get(mid) or {}).get("manager"),
                "apiBreaking": False,
                "blueprintBreaking": False,
                "localizationChanged": False,
                "reasons": set(),
                "affectedTargets": [],
            })
            entry["reasons"].add(ch["kind"])
            if ch.get("breaksApi"):
                entry["apiBreaking"] = True
            if ch.get("breaksBlueprint"):
                entry["blueprintBreaking"] = True
            if ch["kind"] == "localization_changed":
                entry["localizationChanged"] = True
            target_desc = {
                "changeKind": ch["kind"],
                "severity": ch["severity"],
            }
            if ch.get("declaringType"):
                target_desc["declaringType"] = ch["declaringType"]
                target_desc["memberName"] = ch.get("memberName")
            if ch.get("oldSignature"):
                target_desc["oldSignature"] = ch["oldSignature"]
                target_desc["newSignatures"] = ch.get("newSignatures", [])
            if ch.get("guid"):
                target_desc["guid"] = ch["guid"]
                target_desc["name"] = ch.get("name")
            if c.get("patchClass"):
                target_desc["patchClass"] = c["patchClass"]
                target_desc["patchMethod"] = c.get("patchMethod")
            if c.get("file"):
                target_desc["file"] = c["file"]
            entry["affectedTargets"].append(target_desc)

    affected_mods = []
    for mid, entry in by_mod.items():
        loc_only = entry["localizationChanged"] and not entry["apiBreaking"] and not entry["blueprintBreaking"]
        affected_mods.append({
            "modId": mid,
            "modState": entry["modState"],
            "manager": entry["manager"],
            "apiBreaking": entry["apiBreaking"],
            "blueprintBreaking": entry["blueprintBreaking"],
            "localizationOnly": loc_only,
            "reasons": sorted(entry["reasons"]),
            "affectedCount": len(entry["affectedTargets"]),
            "affectedTargets": entry["affectedTargets"],
            "recommendedSteps": _recommended_steps(game, mid, entry["apiBreaking"], entry["blueprintBreaking"], loc_only),
        })

    def _recheck_rank(item):
        is_disabled = 1 if item["modState"] == "disabled" else 0
        if item["apiBreaking"]:
            sev = 0
        elif item["blueprintBreaking"]:
            sev = 1
        else:
            sev = 2
        return (is_disabled, sev, -item["affectedCount"], item["modId"].lower())

    affected_mods.sort(key=_recheck_rank)
    recheck_order = [
        {
            "order": idx + 1,
            "modId": m["modId"],
            "modState": m["modState"],
            "priority": (
                "critical_api" if m["apiBreaking"]
                else ("high_blueprint" if m["blueprintBreaking"] else "low_localization")
            ),
            "reasons": m["reasons"],
            "steps": m["recommendedSteps"],
        }
        for idx, m in enumerate(affected_mods)
    ]

    api_breaking_count = sum(1 for c in changes if c.get("breaksApi"))
    bp_breaking_count = sum(1 for c in changes if c.get("breaksBlueprint"))
    loc_changed_count = sum(1 for c in changes if c["kind"] == "localization_changed")

    if input_issues:
        status = "incomplete_input"
    elif changes:
        status = "impacted"
    else:
        status = "clean"

    return {
        "schema": SCHEMA_VERSION,
        "game": game,
        "status": status,
        "profileMutated": False,
        "command": command,
        "versions": {
            "before": {
                "createdAt": before.get("createdAt"),
                "apiVersion": b_api.get("assemblyVersion"),
                "gameAssemblySha256": b_api.get("gameAssemblySha256"),
                "blueprintRevision": b_bp.get("revision"),
            },
            "after": {
                "createdAt": after.get("createdAt"),
                "apiVersion": a_api.get("assemblyVersion"),
                "gameAssemblySha256": a_api.get("gameAssemblySha256"),
                "blueprintRevision": a_bp.get("revision"),
            },
        },
        "summary": {
            "apiStatus": "unverified" if not api_comparable else ("broken" if api_breaking_count else "ok"),
            "blueprintStatus": "unverified" if not bp_comparable else ("broken" if bp_breaking_count else "ok"),
            "totalChanges": len(changes),
            "apiBreakingChanges": api_breaking_count,
            "blueprintBreakingChanges": bp_breaking_count,
            "localizationChanges": loc_changed_count,
            "changedAssemblies": len(changed_assemblies),
            "affectedMods": len(affected_mods),
            "inputIssues": len(input_issues),
        },
        "inputIssues": input_issues,
        "changedAssemblies": changed_assemblies,
        "changes": changes,
        "affectedMods": affected_mods,
        "recheckOrder": recheck_order,
    }


def _no_baseline_report(game, baseline_path, command=None):
    return {
        "schema": SCHEMA_VERSION,
        "game": game,
        "status": "no_baseline",
        "profileMutated": False,
        "command": command,
        "baselinePath": str(baseline_path),
        "message": "Базовый снимок для сравнения отсутствует (первый запуск). Зафиксируйте базу командой snapshot.",
        "summary": {
            "apiStatus": "unverified",
            "blueprintStatus": "unverified",
            "totalChanges": 0,
            "apiBreakingChanges": 0,
            "blueprintBreakingChanges": 0,
            "localizationChanges": 0,
            "changedAssemblies": 0,
            "affectedMods": 0,
            "inputIssues": 0,
        },
        "inputIssues": [],
        "changedAssemblies": [],
        "changes": [],
        "affectedMods": [],
        "recheckOrder": [],
    }


def _write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _emit_json(data, output_path=None):
    text = json.dumps(data, indent=2, ensure_ascii=False)
    if output_path:
        _write_json(output_path, data)
    else:
        sys.stdout.buffer.write((text + "\n").encode("utf-8"))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Game update impact report for mods (card 13.3.2).")
    sub = parser.add_subparsers(dest="action", required=True)

    def add_common_inputs(p):
        p.add_argument("game", choices=sorted(api.FOLDERS.keys()))
        p.add_argument("--api-db", type=Path, help="Override path to <GAME>-api.sqlite")
        p.add_argument("--bp-db", type=Path, help="Override path to <GAME>.sqlite")
        p.add_argument("--patch-map", type=Path, help="Use existing patch_map.py JSON instead of scanning profile")
        p.add_argument("--umm-dir", action="append", type=Path, help="UMM Mods directory (repeatable)")
        p.add_argument("--umm-params", type=Path, help="Path to UnityModManager Params.xml")
        p.add_argument("--omm-dir", action="append", type=Path, help="OMM Modifications directory (repeatable)")
        p.add_argument("--omm-settings", type=Path, help="Path to OwlcatModificationManagerSettings.json")
        p.add_argument("--managed-dir", type=Path, help="Override Managed DLL directory")
        p.add_argument("--decompiled", type=Path, help="Override decompiled C# root directory")
        p.add_argument("--mod", action="append", dest="mods", help="Restrict to specific ModId (repeatable)")
        p.add_argument("--consumers", type=Path, help="Optional JSON file with extra confirmed API/blueprint consumers")

    p_snap = sub.add_parser("snapshot", help="Capture a baseline snapshot for later comparison.")
    add_common_inputs(p_snap)
    p_snap.add_argument("--out", type=Path, help="Output snapshot JSON path (default: artifacts/update-impact/<GAME>/baseline.json)")

    p_cmp = sub.add_parser("compare", help="Compare baseline snapshot with a new snapshot or current local indexes.")
    add_common_inputs(p_cmp)
    p_cmp.add_argument("--before", type=Path, help="Baseline snapshot JSON (default: artifacts/update-impact/<GAME>/baseline.json)")
    p_cmp.add_argument("--after", type=Path, help="Second pre-captured snapshot JSON (if omitted, reads current local indexes)")
    p_cmp.add_argument("--output", type=Path, help="Write JSON report to file instead of stdout")

    args = parser.parse_args(argv)
    cmd_str = " ".join(["py -3.13 -B src/Metadata/update_impact.py"] + (argv if argv is not None else sys.argv[1:]))

    extra_consumers = None
    if args.consumers:
        extra_consumers = json.loads(args.consumers.read_text(encoding="utf-8-sig"))

    if args.action == "snapshot":
        out_path = args.out or default_baseline_path(args.game)
        snap = capture_snapshot(
            args.game,
            api_db=args.api_db,
            bp_db=args.bp_db,
            patch_map_path=args.patch_map,
            umm_dirs=args.umm_dir,
            umm_params=args.umm_params,
            omm_dirs=args.omm_dir,
            omm_settings=args.omm_settings,
            managed_dir=args.managed_dir,
            decompiled_dir=args.decompiled,
            filter_mods=args.mods,
            extra_consumers=extra_consumers,
        )
        _write_json(out_path, snap)
        summary = {
            "schema": SCHEMA_VERSION,
            "action": "snapshot",
            "game": args.game,
            "out": str(out_path),
            "profileMutated": False,
            "inputs": {
                "api": snap["inputs"]["api"]["status"],
                "blueprints": snap["inputs"]["blueprints"]["status"],
                "patchMap": snap["inputs"]["patchMap"]["status"],
            },
            "trackedApiCount": len(snap["trackedApi"]),
            "trackedBlueprintsCount": len(snap["trackedBlueprints"]),
        }
        _emit_json(summary)
        return 0 if all(v == "ok" for v in summary["inputs"].values()) else 2

    # compare
    before_path = args.before or default_baseline_path(args.game)
    if not before_path.is_file():
        report = _no_baseline_report(args.game, before_path, command=cmd_str)
        _emit_json(report, args.output)
        return 0

    before = json.loads(before_path.read_text(encoding="utf-8-sig"))
    if args.after:
        if not args.after.is_file():
            after = {
                "schema": SCHEMA_VERSION,
                "game": args.game,
                "createdAt": None,
                "inputs": {
                    "api": {"status": "missing", "path": str(args.after)},
                    "blueprints": {"status": "missing", "path": str(args.after)},
                    "patchMap": {"status": "missing", "path": str(args.after)},
                },
                "trackedApi": {},
                "trackedBlueprints": {},
                "consumers": {},
            }
        else:
            after = json.loads(args.after.read_text(encoding="utf-8-sig"))
    else:
        after = capture_snapshot(
            args.game,
            api_db=args.api_db,
            bp_db=args.bp_db,
            patch_map_path=args.patch_map,
            umm_dirs=args.umm_dir,
            umm_params=args.umm_params,
            omm_dirs=args.omm_dir,
            omm_settings=args.omm_settings,
            managed_dir=args.managed_dir,
            decompiled_dir=args.decompiled,
            filter_mods=args.mods,
            extra_api_keys=list((before.get("trackedApi") or {}).keys()),
            extra_bp_guids=list((before.get("trackedBlueprints") or {}).keys()),
            extra_consumers=extra_consumers,
        )

    report = compare_snapshots(before, after, command=cmd_str)
    _emit_json(report, args.output)
    if report["status"] == "incomplete_input":
        return 2
    if report["summary"]["apiBreakingChanges"] > 0 or report["summary"]["blueprintBreakingChanges"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

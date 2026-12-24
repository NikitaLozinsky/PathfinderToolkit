"""Compare a WotR runtime blueprint snapshot (Bridge blueprint_state) with the local .jbp dump."""
import argparse
from contextlib import closing
import json
import math
from pathlib import Path
import re
import sqlite3
import sys

import blueprints as bp

GUID_RE = re.compile(r"^[0-9a-fA-F]{32}$")
LOCALIZED_EDITOR_KEYS = frozenset({"m_OwnerString", "m_OwnerPropertyPath", "m_JsonPath"})
COMPONENT_EDITOR_KEYS = frozenset({"PrototypeLink", "m_Overrides"})
ROOT_EDITOR_KEYS = frozenset({"AssetGuid", "m_Overrides", "ResourceAssetIds"})
NON_LINK_KEYS = bp.NON_LINKS
FLOAT_TOL = 1e-5


def _short_type(raw_type):
    if not isinstance(raw_type, str):
        return ""
    if "," in raw_type:
        return raw_type.split(",", 1)[1].strip()
    return raw_type.strip()


def _is_localized_string(obj):
    return isinstance(obj, dict) and "m_Key" in obj and "Shared" in obj


def _is_empty_ref(val):
    if val is None or val == "":
        return True
    if isinstance(val, dict) and set(val.keys()) == {"AssetId"} and not val["AssetId"]:
        return True
    return False


def _normalize_flags(val):
    if val in (0, "0", "None", ""):
        return 0
    return val


def _normalize_node(value, path, is_root=False, is_component=False, stripped=None):
    if isinstance(value, dict):
        out = {}
        is_loc = _is_localized_string(value)
        for key, child in value.items():
            child_path = f"{path}.{key}"
            if is_root and key in ROOT_EDITOR_KEYS:
                if stripped is not None:
                    stripped.add(child_path)
                continue
            if is_component and key in COMPONENT_EDITOR_KEYS:
                if stripped is not None:
                    stripped.add(child_path)
                continue
            if is_loc and key in LOCALIZED_EDITOR_KEYS:
                if stripped is not None:
                    stripped.add(child_path)
                continue
            if is_loc and key == "Shared" and isinstance(child, dict):
                shared_out = {}
                for sk, sv in child.items():
                    if sk == "assetguid":
                        if stripped is not None:
                            stripped.add(f"{child_path}.assetguid")
                        continue
                    shared_out[sk] = sv
                out[key] = shared_out
                continue
            if is_root and key == "PrototypeLink" and _is_empty_ref(child):
                out[key] = None
                continue
            if is_root and key == "Comment" and (child is None or child == ""):
                out[key] = ""
                continue
            if is_component and key == "m_Flags":
                out[key] = _normalize_flags(child)
                continue
            if is_root and key == "Components" and isinstance(child, list):
                out[key] = [
                    _normalize_node(c, f"{child_path}[{idx}]", is_component=True, stripped=stripped)
                    for idx, c in enumerate(child)
                ]
                continue
            out[key] = _normalize_node(child, child_path, stripped=stripped)
        if is_loc:
            # WotR's blueprints-pack.bbp inlines Shared.stringkey into m_Key and clears Shared.
            shared = out.get("Shared")
            shared_key = shared.get("stringkey") if isinstance(shared, dict) else None
            if not out.get("m_Key") and isinstance(shared_key, str) and shared_key:
                out["m_Key"] = shared_key
                out["Shared"] = None
                if stripped is not None:
                    stripped.add(f"{path}.Shared->m_Key")
        return out
    if isinstance(value, list):
        return [_normalize_node(item, f"{path}[{idx}]", stripped=stripped) for idx, item in enumerate(value)]
    return value


def _extract_links(data, prefix="Data"):
    links = {}
    for field, target, confirmed in bp.references("WOTR", data, prefix):
        if confirmed == 1:
            links[field] = target
    return links


def _values_equal(a, b):
    if a is b:
        return True
    if _is_empty_ref(a) and _is_empty_ref(b):
        return True
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(float(a), float(b), rel_tol=FLOAT_TOL, abs_tol=FLOAT_TOL)
    return a == b


def _matches_filter(path, filters):
    if not filters:
        return True
    for prefix in filters:
        if path == prefix or path.startswith(prefix + ".") or path.startswith(prefix + "["):
            return True
    return False


def _diff_values(dump_val, run_val, path, changes):
    if _values_equal(dump_val, run_val):
        return
    if isinstance(dump_val, dict) and isinstance(run_val, dict):
        # Treat UnityEngine.Object descriptors as leaf values so guid/fileid vs unityObject stays intact.
        if ({"guid", "fileid"} <= dump_val.keys() or {"unityObject", "unityType"} <= run_val.keys()):
            changes.append({"path": path, "kind": "changed", "dump": dump_val, "runtime": run_val})
            return
        keys = sorted(set(dump_val.keys()) | set(run_val.keys()))
        for key in keys:
            sub = f"{path}.{key}"
            in_dump = key in dump_val
            in_run = key in run_val
            if in_dump and not in_run:
                changes.append({"path": sub, "kind": "removed", "dump": dump_val[key], "runtime": None})
            elif in_run and not in_dump:
                changes.append({"path": sub, "kind": "added", "dump": None, "runtime": run_val[key]})
            else:
                _diff_values(dump_val[key], run_val[key], sub, changes)
        return
    if isinstance(dump_val, list) and isinstance(run_val, list):
        common = min(len(dump_val), len(run_val))
        for i in range(common):
            _diff_values(dump_val[i], run_val[i], f"{path}[{i}]", changes)
        for i in range(common, len(dump_val)):
            changes.append({"path": f"{path}[{i}]", "kind": "removed", "dump": dump_val[i], "runtime": None})
        for i in range(common, len(run_val)):
            changes.append({"path": f"{path}[{i}]", "kind": "added", "dump": None, "runtime": run_val[i]})
        return
    changes.append({"path": path, "kind": "changed", "dump": dump_val, "runtime": run_val})


def _diff_components(dump_data, run_data, runtime_comp_meta):
    dump_list = dump_data.get("Components") if isinstance(dump_data, dict) else []
    run_list = run_data.get("Components") if isinstance(run_data, dict) else []
    dump_list = dump_list if isinstance(dump_list, list) else []
    run_list = run_list if isinstance(run_list, list) else []
    meta_by_index = {c["index"]: c for c in (runtime_comp_meta or []) if isinstance(c, dict) and "index" in c}

    def comp_key(comp, idx, names_count):
        name = comp.get("name") if isinstance(comp, dict) else ""
        if isinstance(name, str) and name and names_count.get(name, 0) == 1:
            return ("name", name)
        ctype = _short_type(comp.get("$type")) if isinstance(comp, dict) else ""
        return ("type_pos", ctype, idx)

    dump_name_counts = {}
    for c in dump_list:
        if isinstance(c, dict) and isinstance(c.get("name"), str) and c["name"]:
            dump_name_counts[c["name"]] = dump_name_counts.get(c["name"], 0) + 1
    run_name_counts = {}
    for c in run_list:
        if isinstance(c, dict) and isinstance(c.get("name"), str) and c["name"]:
            run_name_counts[c["name"]] = run_name_counts.get(c["name"], 0) + 1

    dump_by_name = {}
    dump_unmatched = []
    for i, c in enumerate(dump_list):
        k = comp_key(c, i, dump_name_counts)
        if k[0] == "name":
            dump_by_name[k[1]] = (i, c)
        else:
            dump_unmatched.append((i, c))

    used_dump = set()
    results = []

    def match_unmatched(run_comp):
        rtype = _short_type(run_comp.get("$type")) if isinstance(run_comp, dict) else ""
        for idx, dc in dump_unmatched:
            if idx in used_dump:
                continue
            dtype = _short_type(dc.get("$type")) if isinstance(dc, dict) else ""
            if dtype == rtype:
                used_dump.add(idx)
                return idx, dc
        return None

    for r_idx, rc in enumerate(run_list):
        meta = meta_by_index.get(r_idx, {})
        rk = comp_key(rc, r_idx, run_name_counts)
        matched = None
        if rk[0] == "name" and rk[1] in dump_by_name and dump_by_name[rk[1]][0] not in used_dump:
            d_idx, dc = dump_by_name[rk[1]]
            used_dump.add(d_idx)
            matched = (d_idx, dc)
        elif rk[0] != "name":
            matched = match_unmatched(rc)

        r_name = rc.get("name") if isinstance(rc, dict) else meta.get("name")
        r_type = meta.get("type") or (_short_type(rc.get("$type")) if isinstance(rc, dict) else "")
        r_disabled = meta.get("disabled", bool(_normalize_flags(rc.get("m_Flags")) != 0) if isinstance(rc, dict) else False)
        if matched is None:
            results.append({
                "status": "added",
                "name": r_name or "",
                "type": r_type,
                "dumpIndex": None,
                "runtimeIndex": r_idx,
                "dumpDisabled": None,
                "runtimeDisabled": r_disabled,
                "assembly": meta.get("assembly"),
                "modId": meta.get("modId"),
                "modVersion": meta.get("modVersion"),
                "fieldChanges": [],
            })
        else:
            d_idx, dc = matched
            d_disabled = bool(_normalize_flags(dc.get("m_Flags")) != 0) if isinstance(dc, dict) else False
            c_changes = []
            _diff_values(dc, rc, f"Data.Components[{r_idx}]", c_changes)
            results.append({
                "status": "changed" if c_changes else "unchanged",
                "name": r_name or (dc.get("name") if isinstance(dc, dict) else "") or "",
                "type": r_type,
                "dumpIndex": d_idx,
                "runtimeIndex": r_idx,
                "dumpDisabled": d_disabled,
                "runtimeDisabled": r_disabled,
                "assembly": meta.get("assembly"),
                "modId": meta.get("modId"),
                "modVersion": meta.get("modVersion"),
                "fieldChanges": c_changes,
            })

    for d_idx, dc in enumerate(dump_list):
        if d_idx in used_dump:
            continue
        d_name = dc.get("name") if isinstance(dc, dict) else ""
        d_type = _short_type(dc.get("$type")) if isinstance(dc, dict) else ""
        d_disabled = bool(_normalize_flags(dc.get("m_Flags")) != 0) if isinstance(dc, dict) else False
        results.append({
            "status": "removed",
            "name": d_name or "",
            "type": d_type,
            "dumpIndex": d_idx,
            "runtimeIndex": None,
            "dumpDisabled": d_disabled,
            "runtimeDisabled": None,
            "assembly": None,
            "modId": None,
            "modVersion": None,
            "fieldChanges": [],
        })

    return results


def _diff_links(dump_links, run_links, filters):
    all_fields = sorted(set(dump_links.keys()) | set(run_links.keys()))
    diffs = []
    unchanged = 0
    for field in all_fields:
        if not _matches_filter(field, filters):
            continue
        dt = dump_links.get(field)
        rt = run_links.get(field)
        if dt == rt:
            unchanged += 1
        elif dt is None:
            diffs.append({"status": "added", "field": field, "dumpTarget": None, "runtimeTarget": rt})
        elif rt is None:
            diffs.append({"status": "removed", "field": field, "dumpTarget": dt, "runtimeTarget": None})
        else:
            diffs.append({"status": "changed", "field": field, "dumpTarget": dt, "runtimeTarget": rt})
    return diffs, unchanged


def _build_provenance(status, snap):
    evidence = snap.get("evidence") or []
    attributed = []
    seen = set()

    for ev in evidence:
        kind = ev.get("kind")
        mod_id = ev.get("modId")
        if kind in ("omm_blueprint", "omm_patch") and mod_id:
            key = (kind, mod_id, ev.get("detail") or "")
            if key not in seen:
                seen.add(key)
                attributed.append({
                    "modId": mod_id,
                    "modVersion": ev.get("modVersion"),
                    "evidenceKind": kind,
                    "scope": "blueprint",
                    "detail": ev.get("detail"),
                })
        elif kind in ("blueprint_type_assembly", "component_type_assembly", "element_type_assembly") and mod_id:
            scope = kind.split("_", 1)[0]
            key = (kind, mod_id, ev.get("typeName") or "")
            if key not in seen:
                seen.add(key)
                attributed.append({
                    "modId": mod_id,
                    "modVersion": ev.get("modVersion"),
                    "evidenceKind": kind,
                    "scope": scope,
                    "typeName": ev.get("typeName"),
                    "assembly": ev.get("assembly"),
                    "detail": ev.get("detail"),
                })

    if status == "unchanged":
        attribution = "vanilla" if snap.get("inPack") is True and not attributed else "none"
        note = "Runtime blueprint matches dump on compared fields, components and links."
    elif status == "runtime_only":
        if attributed:
            attribution = "proven"
            note = "Created in memory; provenance backed by OMM registration or custom CLR type assembly."
        else:
            attribution = "unknown"
            note = "Created in memory without OMM registration or custom mod assembly; owner cannot be attributed from runtime state."
    elif status == "modified":
        has_bp_level = any(a["scope"] == "blueprint" for a in attributed)
        has_sub_level = any(a["scope"] in ("component", "element") for a in attributed)
        if has_bp_level:
            attribution = "proven_omm_patch"
            note = "OMM blueprint patch is registered for this GUID; additional unattributed UMM edits remain possible."
        elif has_sub_level:
            attribution = "partial_component_only"
            note = "Only custom component/element types have assembly evidence; vanilla field mutations remain unattributed."
        else:
            attribution = "unknown"
            note = "No runtime provenance evidence links this change to a specific mod; sessionContext lists loaded mods for reference only."
    elif status == "removed_at_runtime":
        attribution = "unknown"
        note = "Blueprint exists in dump but returned null from ResourcesLibrary.TryGetBlueprint."
    else:
        attribution = "none"
        note = "Blueprint absent from both dump and runtime."

    return {
        "runtimeStatus": snap.get("provenance") or "unknown",
        "inPack": snap.get("inPack"),
        "wasLoaded": snap.get("wasLoaded"),
        "attribution": attribution,
        "attributedMods": attributed,
        "evidence": evidence,
        "note": note,
    }


def _load_dump_entry(guid, index_path=None, blueprints_root=None, dump_file=None, verify_index=False):
    conflicts = []
    warnings = []
    dump_meta = {"source": None, "revision": None, "path": None, "name": None, "kind": None, "partial": False}

    if dump_file is not None:
        path = Path(dump_file)
        dump_meta["source"] = "direct_file"
        if not path.is_file():
            conflicts.append({"code": "dump_file_missing", "detail": str(path)})
            return None, dump_meta, conflicts, warnings
        try:
            doc = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as exc:
            conflicts.append({"code": "dump_file_invalid", "detail": f"{path}: {exc}"})
            return None, dump_meta, conflicts, warnings
        decoded = bp.decode("WOTR", path, doc)
        if not decoded:
            conflicts.append({"code": "dump_file_invalid", "detail": f"Unsupported WotR .jbp structure: {path}"})
            return None, dump_meta, conflicts, warnings
        d_guid, d_name, d_kind, d_data = decoded
        if d_guid != guid:
            conflicts.append({"code": "dump_guid_mismatch", "detail": f"expected {guid}, file has {d_guid}"})
            return None, dump_meta, conflicts, warnings
        dump_meta.update(path=str(path), name=d_name, kind=d_kind)
        return d_data, dump_meta, conflicts, warnings

    idx = Path(index_path) if index_path else (bp.CACHE / "WOTR.sqlite")
    dump_meta["source"] = "sqlite_index"
    if not idx.is_file():
        conflicts.append({"code": "dump_index_missing", "detail": str(idx)})
        return None, dump_meta, conflicts, warnings

    try:
        with closing(sqlite3.connect(idx.as_uri() + "?mode=ro", uri=True)) as db:
            db.row_factory = sqlite3.Row
            meta = json.loads(db.execute("select value from metadata").fetchone()[0])
            if meta.get("game") != "WOTR" or meta.get("format") != bp.FORMAT:
                conflicts.append({"code": "dump_index_incompatible", "detail": f"game={meta.get('game')} format={meta.get('format')}"})
                return None, dump_meta, conflicts, warnings
            dump_meta["revision"] = meta.get("revision")
            dump_meta["partial"] = bool(meta.get("partial"))
            if dump_meta["partial"]:
                warnings.append("dump_index_partial")
            if verify_index:
                st = bp.status("WOTR", verify=True)
                if st.get("state") != "current":
                    conflicts.append({"code": "dump_index_stale", "detail": f"state={st.get('state')}"})
                    return None, dump_meta, conflicts, warnings
            rows = [dict(r) for r in db.execute("select path,name,kind from objects where guid=?", (guid,))]
    except (OSError, sqlite3.Error, ValueError, KeyError) as exc:
        conflicts.append({"code": "dump_index_error", "detail": str(exc)})
        return None, dump_meta, conflicts, warnings

    if len(rows) > 1:
        conflicts.append({
            "code": "ambiguous_dump_guid",
            "detail": [r["path"] for r in rows],
        })
        return None, dump_meta, conflicts, warnings

    if not rows:
        if dump_meta["partial"]:
            conflicts.append({
                "code": "uncertain_dump_absence",
                "detail": "GUID not in dump index, but index is partial",
            })
        return None, dump_meta, conflicts, warnings

    row = rows[0]
    dump_meta.update(path=row["path"], name=row["name"], kind=row["kind"])

    try:
        root = Path(blueprints_root) if blueprints_root else bp.sources("WOTR")[0]
    except (KeyError, ValueError, OSError) as exc:
        conflicts.append({"code": "dump_root_unavailable", "detail": str(exc)})
        return None, dump_meta, conflicts, warnings

    jbp_path = root / row["path"]
    if not jbp_path.is_file():
        conflicts.append({"code": "dump_file_missing", "detail": str(jbp_path)})
        return None, dump_meta, conflicts, warnings
    try:
        doc = json.loads(jbp_path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        conflicts.append({"code": "dump_file_invalid", "detail": f"{jbp_path}: {exc}"})
        return None, dump_meta, conflicts, warnings
    decoded = bp.decode("WOTR", jbp_path, doc)
    if not decoded or decoded[0] != guid:
        conflicts.append({"code": "dump_guid_mismatch", "detail": str(jbp_path)})
        return None, dump_meta, conflicts, warnings
    return decoded[3], dump_meta, conflicts, warnings


def compare_snapshot(
    reply,
    *,
    index_path=None,
    blueprints_root=None,
    dump_file=None,
    verify_index=False,
    expected_game_version=None,
    fields=None,
):
    conflicts = []
    warnings = []
    filters = [f.strip() for f in (fields or []) if f and f.strip()]

    if not isinstance(reply, dict):
        return {"status": "conflict", "conflicts": [{"code": "invalid_snapshot", "detail": "Expected JSON object"}]}

    if reply.get("adapter") != "WotR":
        conflicts.append({"code": "wrong_adapter", "detail": str(reply.get("adapter"))})
    if reply.get("state") not in ("area_ready", "menu_ready"):
        conflicts.append({"code": "runtime_not_ready", "detail": f"state={reply.get('state')} reason={reply.get('reason')}"})

    game_version = reply.get("game")
    if expected_game_version and game_version != expected_game_version:
        conflicts.append({
            "code": "game_version_mismatch",
            "detail": f"expected={expected_game_version} runtime={game_version}",
        })

    snap = reply.get("blueprint")
    if not isinstance(snap, dict) or not isinstance(snap.get("guid"), str) or not GUID_RE.fullmatch(snap["guid"]):
        conflicts.append({"code": "invalid_snapshot", "detail": "Missing or invalid blueprint.guid"})
        return {"status": "conflict", "conflicts": conflicts, "fields": [], "components": [], "links": []}

    guid = snap["guid"].lower()
    snap_issues = snap.get("issues") or []
    if snap_issues:
        conflicts.append({"code": "runtime_partial", "detail": list(snap_issues)})

    run_data_raw = None
    if snap.get("found"):
        data_json = snap.get("dataJson")
        if not isinstance(data_json, str) or not data_json.strip():
            conflicts.append({"code": "runtime_partial", "detail": ["missing_data_json"]})
        else:
            try:
                run_data_raw = json.loads(data_json)
                if not isinstance(run_data_raw, dict):
                    conflicts.append({"code": "runtime_data_invalid", "detail": "dataJson is not an object"})
            except ValueError as exc:
                conflicts.append({"code": "runtime_data_invalid", "detail": str(exc)})

    dump_data_raw, dump_meta, dump_conflicts, dump_warnings = _load_dump_entry(
        guid,
        index_path=index_path,
        blueprints_root=blueprints_root,
        dump_file=dump_file,
        verify_index=verify_index,
    )
    conflicts.extend(dump_conflicts)
    warnings.extend(dump_warnings)

    session_context = {
        "gameVersion": game_version,
        "adapter": reply.get("adapter"),
        "bridgeBuild": reply.get("build"),
        "bridgeHash": reply.get("hash"),
        "frame": reply.get("frame"),
        "area": reply.get("area"),
        "loadedUmmMods": snap.get("loadedUmmMods") or [],
        "loadedOmmMods": snap.get("loadedOmmMods") or [],
    }

    if conflicts:
        return {
            "guid": guid,
            "status": "conflict",
            "conflicts": conflicts,
            "warnings": warnings,
            "dump": dump_meta,
            "runtime": {
                "found": bool(snap.get("found")),
                "name": snap.get("name"),
                "type": snap.get("type"),
                "typeFullName": snap.get("typeFullName"),
                "assembly": snap.get("assembly"),
                "inPack": snap.get("inPack"),
                "wasLoaded": snap.get("wasLoaded"),
            },
            "fields": [],
            "components": [],
            "links": [],
            "sessionContext": session_context,
        }

    found_runtime = bool(snap.get("found"))
    found_dump = dump_data_raw is not None

    runtime_summary = {
        "found": found_runtime,
        "name": snap.get("name"),
        "type": snap.get("type"),
        "typeFullName": snap.get("typeFullName"),
        "typeId": snap.get("typeId"),
        "assembly": snap.get("assembly"),
        "inPack": snap.get("inPack"),
        "wasLoaded": snap.get("wasLoaded"),
    }

    if not found_dump and not found_runtime:
        status = "missing_both"
        return {
            "guid": guid,
            "status": status,
            "warnings": warnings,
            "dump": dump_meta,
            "runtime": runtime_summary,
            "provenance": _build_provenance(status, snap),
            "fields": [],
            "components": [],
            "links": [],
            "unchangedLinks": 0,
            "sessionContext": session_context,
        }

    if found_dump and not found_runtime:
        status = "removed_at_runtime"
        dump_links = _extract_links(dump_data_raw, "Data")
        link_diffs, _ = _diff_links(dump_links, {}, filters)
        return {
            "guid": guid,
            "status": status,
            "warnings": warnings,
            "dump": dump_meta,
            "runtime": runtime_summary,
            "provenance": _build_provenance(status, snap),
            "fields": [],
            "components": _diff_components(dump_data_raw, {}, []),
            "links": link_diffs,
            "unchangedLinks": 0,
            "sessionContext": session_context,
        }

    stripped_runtime = set()
    run_norm = _normalize_node(run_data_raw, "Data", is_root=True, stripped=stripped_runtime)
    run_links = _extract_links(run_data_raw, "Data")

    if not found_dump and found_runtime:
        status = "runtime_only"
        link_diffs, _ = _diff_links({}, run_links, filters)
        comp_diffs = _diff_components({}, run_norm, snap.get("components") or [])
        all_fields = []
        _diff_values({}, run_norm, "Data", all_fields)
        filtered_fields = [c for c in all_fields if _matches_filter(c["path"], filters)]
        return {
            "guid": guid,
            "status": status,
            "warnings": warnings,
            "dump": dump_meta,
            "runtime": runtime_summary,
            "provenance": _build_provenance(status, snap),
            "fields": filtered_fields,
            "components": comp_diffs,
            "links": link_diffs,
            "unchangedLinks": 0,
            "normalizedEditorFields": sorted(stripped_runtime),
            "sessionContext": session_context,
        }

    stripped_dump = set()
    dump_norm = _normalize_node(dump_data_raw, "Data", is_root=True, stripped=stripped_dump)
    dump_links = _extract_links(dump_data_raw, "Data")

    raw_field_diffs = []
    _diff_values(dump_norm, run_norm, "Data", raw_field_diffs)
    field_diffs = [c for c in raw_field_diffs if _matches_filter(c["path"], filters)]
    comp_diffs = _diff_components(dump_norm, run_norm, snap.get("components") or [])
    link_diffs, unchanged_links = _diff_links(dump_links, run_links, filters)

    comp_changed = any(c["status"] != "unchanged" for c in comp_diffs)
    if filters and not any(_matches_filter("Data.Components", [f]) or f.startswith("Data.Components") for f in filters):
        comp_report = []
        has_changes = bool(field_diffs or link_diffs)
    else:
        comp_report = comp_diffs
        has_changes = bool(field_diffs or comp_changed or link_diffs)

    status = "modified" if has_changes else "unchanged"
    return {
        "guid": guid,
        "status": status,
        "warnings": warnings,
        "dump": dump_meta,
        "runtime": runtime_summary,
        "provenance": _build_provenance(status, snap),
        "fields": field_diffs,
        "components": comp_report,
        "links": link_diffs,
        "unchangedLinks": unchanged_links,
        "normalizedEditorFields": sorted(stripped_dump | stripped_runtime),
        "sessionContext": session_context,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", help="Path to JSON file containing Bridge blueprint_state reply")
    parser.add_argument("--verify-index", action="store_true", help="Verify local SQLite dump index freshness")
    parser.add_argument("--expected-game-version", help="Expected WotR game version (e.g. 2.7.0x)")
    parser.add_argument("--fields", help="Comma-separated field prefixes to compare (e.g. Data.m_Cost,Data.Components)")
    parser.add_argument("--dump-file", help="Direct path to a .jbp file instead of SQLite index lookup")
    parser.add_argument("--index", help="Override path to WOTR.sqlite index")
    parser.add_argument("--blueprints-root", help="Override path to WotR blueprints directory")
    args = parser.parse_args(argv)

    raw = json.loads(Path(args.snapshot).read_text(encoding="utf-8-sig"))
    field_list = [f.strip() for f in args.fields.split(",")] if args.fields else None
    opts = dict(
        index_path=args.index,
        blueprints_root=args.blueprints_root,
        dump_file=args.dump_file,
        verify_index=args.verify_index,
        expected_game_version=args.expected_game_version,
        fields=field_list,
    )
    if isinstance(raw, list):
        reports = [compare_snapshot(item, **opts) for item in raw]
        print(json.dumps({"items": reports}, ensure_ascii=not sys.stdout.isatty(), indent=2))
        if any(r.get("status") == "conflict" for r in reports):
            return 2
        return 0

    report = compare_snapshot(raw, **opts)
    print(json.dumps(report, ensure_ascii=not sys.stdout.isatty(), indent=2))
    return 2 if report.get("status") == "conflict" else 0


if __name__ == "__main__":
    sys.exit(main())

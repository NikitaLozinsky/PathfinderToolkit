"""Offline Harmony & Owlcat blueprint patch overlap map (card 13.2.2).

Combines installed UMM/OMM profile state, API & blueprint SQLite indexes,
decompiled source version checks, and static patch metadata without loading
or executing game or mod assemblies. Queries an already-running Bridge session
only on explicit `--live-bridge` when unresolved uncertainties exist.
"""
import argparse
from contextlib import closing
import hashlib
import heapq
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import xml.etree.ElementTree as ET

import api
import blueprints as bp

GUID_RE = re.compile(r"^[0-9a-fA-F]{32}$")
LEAF_REF_KEYS = (frozenset({"guid", "fileid"}), frozenset({"AssetId"}))
HARMONY_SPECIAL_PARAMS = frozenset({
    "__instance", "__result", "__resultRef", "__state", "__args",
    "__originalMethod", "__runOriginal", "__exception", "__sender",
})


def strip_json_comments_and_commas(text):
    """Strip // and /* */ comments outside string literals, plus trailing commas."""
    out = []
    i, n = 0, len(text)
    in_str = False
    esc = False
    while i < n:
        ch = text[i]
        if in_str:
            out.append(ch)
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            i += 1
            continue
        if ch == '"':
            in_str = True
            out.append(ch)
            i += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "/":
            i += 2
            while i < n and text[i] not in "\r\n":
                i += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                i += 1
            i += 2
            continue
        out.append(ch)
        i += 1
    cleaned = "".join(out)
    return re.sub(r",(\s*[}\]])", r"\1", cleaned)


def parse_lenient_json(path):
    raw = Path(path).read_text(encoding="utf-8-sig")
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return json.loads(strip_json_comments_and_commas(raw))


def default_umm_dir(game):
    root = os.environ.get(game + "_PATH")
    return Path(root) / "Mods" if root else None


def default_umm_params(game):
    root = os.environ.get(game + "_PATH")
    if not root:
        return None
    return Path(root) / api.FOLDERS[game] / "Managed/UnityModManager/Params.xml"


def default_omm_settings(game):
    if game != "WOTR":
        return None
    home = Path.home()
    return home / "AppData/LocalLow/Owlcat Games/Pathfinder Wrath Of The Righteous/OwlcatModificationManagerSettings.json"


def default_omm_dir(game):
    if game != "WOTR":
        return None
    home = Path.home()
    return home / "AppData/LocalLow/Owlcat Games/Pathfinder Wrath Of The Righteous/Modifications"


def read_umm_states(params_path):
    """Return (has_params_file, {mod_id: 'enabled'|'disabled'})."""
    if not params_path or not Path(params_path).is_file():
        return False, {}
    states = {}
    tree = ET.parse(params_path)
    for elem in tree.getroot().iter("Mod"):
        mod_id = elem.attrib.get("Id")
        enabled = elem.attrib.get("Enabled")
        if mod_id:
            if enabled and enabled.lower() == "true":
                states[mod_id] = "enabled"
            elif enabled and enabled.lower() == "false":
                states[mod_id] = "disabled"
    return True, states


def read_omm_states(settings_path):
    """Return (has_settings_file, enabled_set, extra_source_dirs)."""
    if not settings_path or not Path(settings_path).is_file():
        return False, set(), []
    data = parse_lenient_json(settings_path)
    enabled = set(data.get("EnabledModifications") or [])
    sources = [Path(p) for p in (data.get("SourceDirectories") or []) if isinstance(p, str) and p.strip()]
    return True, enabled, sources


def check_environment(game, api_db_path, bp_db_path, managed_dir, decompiled_dir, verify_bp=False):
    env = {
        "game": game,
        "apiIndex": {"path": str(api_db_path) if api_db_path else None, "status": "missing", "gameAssemblySha256": None, "assemblyVersion": None},
        "decompiled": {"path": str(decompiled_dir) if decompiled_dir else None, "status": "unverified", "version": None},
        "blueprints": {"path": str(bp_db_path) if bp_db_path else None, "status": "missing", "revision": None},
    }

    asm_csharp_full = None
    if api_db_path and Path(api_db_path).is_file():
        with closing(sqlite3.connect(Path(api_db_path).as_uri() + "?mode=ro", uri=True)) as db:
            ok_schema = (
                db.execute("pragma user_version").fetchone() == (1,)
                and db.execute("select game from snapshot").fetchall() == [(game,)]
            )
            if ok_schema:
                rows = db.execute("select assembly, file, sha256 from assemblies").fetchall()
                stale = False
                missing_managed = False
                for asm_full, fname, digest in rows:
                    if fname == "Assembly-CSharp.dll":
                        asm_csharp_full = asm_full
                        env["apiIndex"]["gameAssemblySha256"] = digest
                        m = re.search(r"Version=([\d.]+)", asm_full)
                        if m:
                            env["apiIndex"]["assemblyVersion"] = m.group(1)
                    if managed_dir and Path(managed_dir).is_dir():
                        fpath = Path(managed_dir) / fname
                        if not fpath.is_file():
                            missing_managed = True
                        else:
                            actual = hashlib.sha256(fpath.read_bytes()).hexdigest().upper()
                            if actual != digest.upper():
                                stale = True
                if not managed_dir or not Path(managed_dir).is_dir():
                    env["apiIndex"]["status"] = "unchecked_managed"
                elif stale or missing_managed:
                    env["apiIndex"]["status"] = "stale"
                else:
                    env["apiIndex"]["status"] = "current"
            else:
                env["apiIndex"]["status"] = "invalid_schema"

    if decompiled_dir and Path(decompiled_dir).is_dir():
        info_cs = Path(decompiled_dir) / "Properties/AssemblyInfo.cs"
        if info_cs.is_file():
            text = info_cs.read_text(encoding="utf-8-sig", errors="replace")
            ver_match = re.search(r'AssemblyVersion\("([\d.]+)"\)', text)
            if ver_match:
                dec_ver = ver_match.group(1)
                env["decompiled"]["version"] = dec_ver
                if asm_csharp_full:
                    if f", Version={dec_ver}," in asm_csharp_full:
                        env["decompiled"]["status"] = "current"
                    else:
                        env["decompiled"]["status"] = "version_mismatch"
                else:
                    env["decompiled"]["status"] = "unchecked_api"

    if bp_db_path and Path(bp_db_path).is_file():
        try:
            if bp_db_path == bp.CACHE / (game + ".sqlite"):
                st = bp.status(game, verify=verify_bp)
                env["blueprints"]["status"] = st.get("state", "unchecked")
                env["blueprints"]["revision"] = st.get("revision")
            else:
                with closing(sqlite3.connect(Path(bp_db_path).as_uri() + "?mode=ro", uri=True)) as db:
                    row = db.execute("select value from metadata where key='revision'").fetchone()
                    env["blueprints"]["status"] = "unchecked"
                    env["blueprints"]["revision"] = row[0] if row else None
        except Exception:
            env["blueprints"]["status"] = "invalid"

    return env


def discover_profile_mods(game, umm_dirs, umm_params, omm_dirs, omm_settings, filter_mods=None):
    has_umm_params, umm_states = read_umm_states(umm_params)
    has_omm_settings, omm_enabled, extra_omm_roots = read_omm_states(omm_settings)

    mods = []
    seen_umm = set()
    load_idx = 0

    for udir in umm_dirs:
        if not udir or not Path(udir).is_dir():
            continue
        for folder in sorted(Path(udir).iterdir(), key=lambda p: p.name.lower()):
            if not folder.is_dir():
                continue
            info_path = folder / "Info.json"
            if not info_path.is_file():
                continue
            try:
                info = parse_lenient_json(info_path)
            except Exception as exc:
                mods.append({
                    "modId": folder.name,
                    "manager": "umm",
                    "version": None,
                    "state": "unknown",
                    "stateReason": f"invalid_info_json:{exc}",
                    "path": str(folder),
                    "dlls": [],
                    "loadOrder": load_idx,
                    "issues": ["INVALID_INFO_JSON"],
                })
                load_idx += 1
                continue

            mod_id = str(info.get("Id") or folder.name)
            if filter_mods and mod_id not in filter_mods:
                continue
            if mod_id in seen_umm:
                continue
            seen_umm.add(mod_id)

            if not has_umm_params:
                state, reason = "unknown", "umm_params_missing"
            elif mod_id in umm_states:
                state, reason = umm_states[mod_id], "umm_params"
            else:
                state, reason = "unknown", "not_in_umm_params"

            asm_name = info.get("AssemblyName") or (info.get("EntryMethod", "").split(".")[0] + ".dll" if info.get("EntryMethod") else f"{mod_id}.dll")
            dll_list = []
            mod_issues = []
            if asm_name:
                candidate = folder / Path(asm_name).name
                if candidate.is_file():
                    dll_list.append(str(candidate))
                else:
                    mod_issues.append(f"DLL_MISSING:{asm_name}")

            mods.append({
                "modId": mod_id,
                "manager": "umm",
                "version": info.get("Version"),
                "state": state,
                "stateReason": reason,
                "path": str(folder),
                "dlls": dll_list,
                "requirements": list(info.get("Requirements") or []),
                "loadAfter": list(info.get("LoadAfter") or []),
                "loadOrder": load_idx,
                "issues": mod_issues,
            })
            load_idx += 1

    all_omm_roots = []
    for d in list(omm_dirs) + extra_omm_roots:
        if d and Path(d).is_dir() and Path(d).resolve() not in [r.resolve() for r in all_omm_roots]:
            all_omm_roots.append(Path(d))

    seen_omm = set()
    for oroot in all_omm_roots:
        candidates = [oroot] if (oroot / "OwlcatModificationManifest.json").is_file() else sorted(oroot.iterdir(), key=lambda p: p.name.lower())
        for folder in candidates:
            if not folder.is_dir():
                continue
            manifest_path = folder / "OwlcatModificationManifest.json"
            if not manifest_path.is_file():
                continue
            try:
                manifest = parse_lenient_json(manifest_path)
            except Exception as exc:
                mods.append({
                    "modId": folder.name,
                    "manager": "omm",
                    "version": None,
                    "state": "unknown",
                    "stateReason": f"invalid_omm_manifest:{exc}",
                    "path": str(folder),
                    "dlls": [],
                    "loadOrder": load_idx,
                    "issues": ["INVALID_OMM_MANIFEST"],
                })
                load_idx += 1
                continue

            mod_id = str(manifest.get("UniqueName") or folder.name)
            if filter_mods and mod_id not in filter_mods:
                continue
            if mod_id in seen_omm:
                continue
            seen_omm.add(mod_id)

            if not has_omm_settings:
                state, reason = "unknown", "omm_settings_missing"
            elif mod_id in omm_enabled:
                state, reason = "enabled", "omm_settings"
            else:
                state, reason = "disabled", "omm_settings"

            asm_dir = folder / "Assemblies"
            dll_list = [str(p) for p in sorted(asm_dir.glob("*.dll"))] if asm_dir.is_dir() else []
            mods.append({
                "modId": mod_id,
                "manager": "omm",
                "version": manifest.get("Version"),
                "state": state,
                "stateReason": reason,
                "path": str(folder),
                "dlls": dll_list,
                "dependencies": list(manifest.get("Dependencies") or []),
                "loadOrder": load_idx,
                "issues": [],
            })
            load_idx += 1

    return mods


def extract_dll_maps(dll_paths, reader_dll=None):
    if not dll_paths:
        return {}
    reader = Path(reader_dll) if reader_dll else api.READER
    out = {}
    chunk_size = 40
    for i in range(0, len(dll_paths), chunk_size):
        chunk = dll_paths[i:i + chunk_size]
        raw = subprocess.check_output(["dotnet", str(reader), "--harmony-map-batch", *chunk])
        for entry in json.loads(raw):
            out[entry["path"]] = entry
    return out


def _normalize_clr_type(type_name):
    if not type_name:
        return ""
    base = type_name.rstrip("&*")
    return base


def _parameter_matches(param_meta, req_type, req_variation):
    p_type_raw = param_meta.get("type") or ""
    p_mode = param_meta.get("mode") or "value"
    p_base = _normalize_clr_type(p_type_raw)
    req_is_byref = req_type.endswith("&") or req_variation in ("ref", "out")
    req_is_ptr = req_type.endswith("*") or req_variation == "pointer"
    req_base = _normalize_clr_type(req_type)

    if req_is_ptr:
        return p_type_raw.endswith("*") and p_base == req_base
    if req_is_byref:
        if p_mode not in ("ref", "out", "in") and not p_type_raw.endswith("&"):
            return False
    else:
        if p_mode != "value" or p_type_raw.endswith("&"):
            return False
    return p_base == req_base


def _source_type_with_override(game, assembly, declaring, decompiled_dir):
    if decompiled_dir:
        with_env = os.environ.get(game + "_DECOMPILED")
        try:
            os.environ[game + "_DECOMPILED"] = str(decompiled_dir)
            return api.source_type(game, assembly, declaring)
        finally:
            if with_env is None:
                os.environ.pop(game + "_DECOMPILED", None)
            else:
                os.environ[game + "_DECOMPILED"] = with_env
    return api.source_type(game, assembly, declaring)


def _find_field_in_hierarchy(db, assemblies_by_short, start_asm_full, start_type, field_name):
    cur_asm, cur_owner = start_asm_full, start_type
    seen = set()
    complete_chain = True
    while (cur_asm, cur_owner) not in seen:
        seen.add((cur_asm, cur_owner))
        hit = db.execute(
            "select 1 from members where assembly=? and owner=? and kind='fields' and name=? limit 1",
            (cur_asm, cur_owner, field_name),
        ).fetchone()
        if hit:
            return True, True
        row = db.execute("select data from types where assembly=? and owner=?", (cur_asm, cur_owner)).fetchone()
        if not row or not row[0]:
            complete_chain = False
            break
        tdata = json.loads(row[0])
        p_type = tdata.get("parentType")
        p_asm = tdata.get("parentAssembly")
        if not p_type or not p_asm or p_type == "System.Object":
            break
        if "<" in p_type:
            p_type = p_type.split("<", 1)[0]
        p_asm_full = assemblies_by_short.get(p_asm.split(",", 1)[0])
        if not p_asm_full:
            complete_chain = False
            break
        cur_asm, cur_owner = p_asm_full, p_type
    return False, complete_chain


def _check_injections(db, assemblies_by_short, start_asm_full, start_type, method_meta, injections):
    params = method_meta.get("parameters") or []
    param_names = {p.get("name"): p for p in params if p.get("name")}
    missing = []
    for inj in injections or []:
        kind = inj.get("kind")
        p_name = inj.get("paramName")
        t_name = inj.get("targetName")
        if kind == "special":
            if t_name not in HARMONY_SPECIAL_PARAMS:
                missing.append({"kind": "unknown_special", "param": p_name, "target": t_name})
        elif kind == "arg_name":
            if t_name not in param_names:
                missing.append({
                    "kind": "missing_parameter",
                    "param": p_name,
                    "target": t_name,
                    "availableParameters": [p.get("name") for p in params],
                })
        elif kind == "arg_index":
            idx = inj.get("index", -1)
            if idx < 0 or idx >= len(params):
                missing.append({
                    "kind": "missing_parameter_index",
                    "param": p_name,
                    "index": idx,
                    "arity": len(params),
                })
        elif kind == "field":
            found, complete = _find_field_in_hierarchy(db, assemblies_by_short, start_asm_full, start_type, t_name)
            if not found and complete:
                missing.append({
                    "kind": "missing_field",
                    "param": p_name,
                    "target": t_name,
                })
    return missing


def resolve_harmony_for_mods(game, mods, dll_maps, api_db_path, decompiled_dir=None):
    resolved_patches = []
    unresolved_patches = []
    dynamic_patches = []
    lost_arguments = []

    has_db = bool(api_db_path and Path(api_db_path).is_file())
    db_conn = sqlite3.connect(Path(api_db_path).as_uri() + "?mode=ro", uri=True) if has_db else None
    try:
        assemblies_by_short = {}
        if db_conn:
            for asm_full, _, _ in db_conn.execute("select assembly, file, sha256 from assemblies"):
                assemblies_by_short[asm_full.split(",", 1)[0]] = asm_full

        source_cache = {}

        for mod in mods:
            mod_id = mod["modId"]
            mod_state = mod["state"]
            load_order = mod["loadOrder"]
            mod_harmony_ids = {mod_id}
            mod_patch_count = 0
            mod_dyn_count = 0

            for dll_path in mod.get("dlls", []):
                entry = dll_maps.get(dll_path)
                if not entry or not entry.get("ok"):
                    if entry and entry.get("error"):
                        mod["issues"].append(f"DLL_READ_ERROR:{entry['error']}")
                    continue
                data = entry["data"]
                mod["mvid"] = data.get("mvid")
                mod["dllSha256"] = data.get("sha256")
                mod["assemblyVersion"] = data.get("assemblyVersion")
                for hid in data.get("harmonyIds") or []:
                    mod_harmony_ids.add(hid)

                for mp in data.get("manualPatches") or []:
                    mod_dyn_count += 1
                    dynamic_patches.append({
                        "modId": mod_id,
                        "modState": mod_state,
                        "kind": "manual_patch_call",
                        "reason": "Harmony.Patch_imperative",
                        "callerType": mp.get("callerType"),
                        "callerMethod": mp.get("callerMethod"),
                        "token": mp.get("token"),
                        "targetStatus": "unknown",
                    })

                for dp in data.get("dynamicPatches") or []:
                    mod_dyn_count += 1
                    dynamic_patches.append({
                        "modId": mod_id,
                        "modState": mod_state,
                        "kind": "dynamic_harmony_attribute",
                        "reason": dp.get("reason"),
                        "patchClass": dp.get("patchClass"),
                        "patchMethod": dp.get("patchMethod"),
                        "patchKinds": dp.get("patchKinds") or [],
                        "targetTypeHint": dp.get("targetTypeHint"),
                        "memberNameHint": dp.get("memberNameHint"),
                        "priority": dp.get("priority", 400),
                        "before": dp.get("before") or [],
                        "after": dp.get("after") or [],
                        "category": dp.get("category"),
                        "hasPrepare": bool(dp.get("hasPrepare")),
                        "targetStatus": "unknown",
                    })

                for p in data.get("patches") or []:
                    mod_patch_count += 1
                    t_asm = p.get("targetAssembly")
                    t_type = p.get("targetType")
                    m_name = p.get("memberName")
                    m_kind = p.get("memberKind") or "method"

                    base_record = {
                        "modId": mod_id,
                        "modVersion": mod.get("version"),
                        "modState": mod_state,
                        "loadOrder": load_order,
                        "harmonyIds": sorted(mod_harmony_ids),
                        "patchClass": p.get("patchClass"),
                        "patchMethod": p.get("patchMethod"),
                        "token": p.get("token"),
                        "patchKinds": p.get("patchKinds") or [],
                        "priority": p.get("priority", 400),
                        "before": p.get("before") or [],
                        "after": p.get("after") or [],
                        "category": p.get("category"),
                        "hasPrepare": bool(p.get("hasPrepare")),
                        "returnsBool": bool(p.get("returnsBool")),
                        "canSkipOriginal": bool(p.get("canSkipOriginal")),
                        "modifiesResult": bool(p.get("modifiesResult")),
                        "rewritesIl": bool(p.get("rewritesIl")),
                        "requestedAssembly": t_asm,
                        "requestedType": t_type,
                        "requestedMember": m_name,
                        "memberKind": m_kind,
                        "hasArgumentTypes": bool(p.get("hasArgumentTypes")),
                        "argumentTypes": p.get("argumentTypes") or [],
                        "argumentVariations": p.get("argumentVariations") or [],
                    }

                    if not db_conn:
                        unresolved_patches.append({**base_record, "resolution": "api_index_missing"})
                        continue

                    type_row = None
                    if t_asm and t_asm in assemblies_by_short:
                        type_row = db_conn.execute(
                            "select assembly, owner, data from types where assembly=? and owner=?",
                            (assemblies_by_short[t_asm], t_type),
                        ).fetchone()
                    elif not t_asm:
                        type_row = db_conn.execute(
                            "select assembly, owner, data from types where owner=? limit 1",
                            (t_type,),
                        ).fetchone()
                    else:
                        # External/non-Managed assembly (e.g. mscorlib or another mod's DLL)
                        unresolved_patches.append({**base_record, "resolution": "unindexed_assembly"})
                        continue

                    if not type_row:
                        unresolved_patches.append({**base_record, "resolution": "missing_type"})
                        continue

                    start_asm_full, start_owner, _ = type_row
                    lookup_names = [m_name]
                    if m_kind == "getter":
                        lookup_names = ["get_" + m_name]
                    elif m_kind == "setter":
                        lookup_names = ["set_" + m_name]
                    elif m_kind == "ctor":
                        lookup_names = [".ctor"]
                    elif m_kind == "cctor":
                        lookup_names = [".cctor"]

                    cur_asm, cur_owner, cur_data = type_row
                    seen_chain = set()
                    method_rows = []
                    decl_asm, decl_owner = None, None
                    while (cur_asm, cur_owner) not in seen_chain:
                        seen_chain.add((cur_asm, cur_owner))
                        placeholders = ",".join("?" for _ in lookup_names)
                        rows = db_conn.execute(
                            f"select signature, data from members where assembly=? and owner=? and kind='methods' and name in ({placeholders})",
                            (cur_asm, cur_owner, *lookup_names),
                        ).fetchall()
                        if rows:
                            method_rows = [(sig, json.loads(mdata)) for sig, mdata in rows]
                            decl_asm, decl_owner = cur_asm, cur_owner
                            break
                        if m_kind in ("ctor", "cctor"):
                            break
                        tdata = json.loads(cur_data) if cur_data else {}
                        p_type = tdata.get("parentType")
                        p_asm = tdata.get("parentAssembly")
                        if not p_type or not p_asm:
                            break
                        p_type = p_type.split("<", 1)[0]
                        p_asm_full = assemblies_by_short.get(p_asm.split(",", 1)[0])
                        if not p_asm_full:
                            break
                        parent_row = db_conn.execute(
                            "select assembly, owner, data from types where assembly=? and owner=?",
                            (p_asm_full, p_type),
                        ).fetchone()
                        if not parent_row:
                            break
                        cur_asm, cur_owner, cur_data = parent_row

                    if not method_rows:
                        unresolved_patches.append({**base_record, "resolution": "missing_method"})
                        continue

                    if p.get("hasArgumentTypes"):
                        req_types = p.get("argumentTypes") or []
                        req_vars = p.get("argumentVariations") or []
                        matched_candidates = []
                        for sig, mmeta in method_rows:
                            mparams = mmeta.get("parameters") or []
                            if len(mparams) != len(req_types):
                                continue
                            ok_all = True
                            for idx_p, rtype in enumerate(req_types):
                                rvar = req_vars[idx_p] if idx_p < len(req_vars) else "value"
                                if not _parameter_matches(mparams[idx_p], rtype, rvar):
                                    ok_all = False
                                    break
                            if ok_all:
                                matched_candidates.append((sig, mmeta))
                        if not matched_candidates:
                            unresolved_patches.append({
                                **base_record,
                                "resolution": "missing_overload",
                                "availableOverloads": [sig for sig, _ in method_rows],
                            })
                            continue
                        if len(matched_candidates) > 1:
                            unresolved_patches.append({
                                **base_record,
                                "resolution": "ambiguous_overload",
                                "candidateOverloads": [sig for sig, _ in matched_candidates],
                            })
                            continue
                        chosen_sig, chosen_meta = matched_candidates[0]
                    else:
                        if len(method_rows) > 1:
                            unresolved_patches.append({
                                **base_record,
                                "resolution": "ambiguous_overload_unspecified_args",
                                "candidateOverloads": [sig for sig, _ in method_rows],
                            })
                            continue
                        chosen_sig, chosen_meta = method_rows[0]

                    decl_short = decl_asm.split(",", 1)[0]
                    cache_key = (decl_asm, decl_owner)
                    if cache_key not in source_cache:
                        source_cache[cache_key] = _source_type_with_override(game, decl_asm, decl_owner, decompiled_dir)
                    src_info = source_cache[cache_key]

                    missing_args = _check_injections(
                        db_conn, assemblies_by_short, start_asm_full, start_owner, chosen_meta, p.get("injections")
                    )
                    state_machine_note = m_kind if m_kind in ("enumerator", "async") else None
                    target_key = f"{decl_short}::{decl_owner}::{chosen_sig}"
                    if state_machine_note:
                        target_key += f"::{state_machine_note}"

                    rec = {
                        **base_record,
                        "resolution": "resolved",
                        "targetKey": target_key,
                        "declaringAssembly": decl_short,
                        "declaringType": decl_owner,
                        "inheritedTarget": decl_owner != start_owner,
                        "methodName": chosen_meta.get("name"),
                        "signature": chosen_sig,
                        "stateMachine": state_machine_note,
                        "source": src_info,
                        "missingArguments": missing_args,
                    }
                    if missing_args:
                        lost_arguments.append({
                            "modId": mod_id,
                            "modState": mod_state,
                            "patchClass": p.get("patchClass"),
                            "patchMethod": p.get("patchMethod"),
                            "targetKey": target_key,
                            "missingArguments": missing_args,
                        })
                    resolved_patches.append(rec)

            mod["harmonyIds"] = sorted(mod_harmony_ids)
            mod["staticPatchCount"] = mod_patch_count
            mod["dynamicPatchCount"] = mod_dyn_count
    finally:
        if db_conn:
            db_conn.close()

    return resolved_patches, unresolved_patches, dynamic_patches, lost_arguments


def _order_patch_subset(items):
    """Order patches using Harmony's before/after graph and descending priority."""
    n = len(items)
    if n <= 1:
        return [dict(x) for x in items], False

    edges = {i: set() for i in range(n)}
    indeg = {i: 0 for i in range(n)}
    id_sets = [set(items[i].get("harmonyIds") or [items[i]["modId"]]) for i in range(n)]

    for i in range(n):
        before_i = set(items[i].get("before") or [])
        after_i = set(items[i].get("after") or [])
        for j in range(n):
            if i == j:
                continue
            # i runs before j if j's harmonyId is in i.before OR i's harmonyId is in j.after
            if (id_sets[j] & before_i) or (id_sets[i] & set(items[j].get("after") or [])):
                if j not in edges[i]:
                    edges[i].add(j)
                    indeg[j] += 1
            if (id_sets[j] & after_i) or (id_sets[i] & set(items[j].get("before") or [])):
                if i not in edges[j]:
                    edges[j].add(i)
                    indeg[i] += 1

    def sort_key(idx):
        it = items[idx]
        return (-int(it.get("priority", 400)), int(it.get("loadOrder", 0)), it.get("patchClass") or "", it.get("patchMethod") or "")

    heap = [(sort_key(i), i) for i in range(n) if indeg[i] == 0]
    heapq.heapify(heap)
    ordered_indices = []
    while heap:
        _, u = heapq.heappop(heap)
        ordered_indices.append(u)
        for v in edges[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                heapq.heappush(heap, (sort_key(v), v))

    has_cycle = len(ordered_indices) < n
    if has_cycle:
        remaining = sorted([i for i in range(n) if i not in set(ordered_indices)], key=sort_key)
        ordered_indices.extend(remaining)

    return [items[i] for i in ordered_indices], has_cycle


def _has_explicit_order(p_a, p_b):
    ids_a = set(p_a.get("harmonyIds") or [p_a["modId"]])
    ids_b = set(p_b.get("harmonyIds") or [p_b["modId"]])
    return bool(
        (ids_b & set(p_a.get("before") or []))
        or (ids_a & set(p_b.get("after") or []))
        or (ids_a & set(p_b.get("before") or []))
        or (ids_b & set(p_a.get("after") or []))
        or int(p_a.get("priority", 400)) != int(p_b.get("priority", 400))
    )


def build_harmony_targets_and_overlaps(resolved_patches):
    by_target = {}
    for p in resolved_patches:
        by_target.setdefault(p["targetKey"], []).append(p)

    targets = []
    overlaps = []
    for target_key in sorted(by_target.keys()):
        group = by_target[target_key]
        ordered_all, cycle_all = _order_patch_subset(group)
        phases = {}
        phase_cycle = False
        for phase, kind_name in (("transpilers", "transpiler"), ("prefixes", "prefix"), ("postfixes", "postfix"), ("finalizers", "finalizer")):
            sub = [p for p in group if kind_name in (p.get("patchKinds") or [])]
            ord_sub, cyc_sub = _order_patch_subset(sub)
            phase_cycle = phase_cycle or cyc_sub
            phases[phase] = [
                {
                    "modId": x["modId"],
                    "modState": x["modState"],
                    "patchClass": x["patchClass"],
                    "patchMethod": x["patchMethod"],
                    "priority": x["priority"],
                    "before": x["before"],
                    "after": x["after"],
                    "canSkipOriginal": x["canSkipOriginal"],
                    "modifiesResult": x["modifiesResult"],
                    "rewritesIl": x["rewritesIl"],
                }
                for x in ord_sub
            ]

        has_cycle = cycle_all or phase_cycle
        distinct_mods = sorted({x["modId"] for x in group})
        non_disabled = [x for x in group if x["modState"] != "disabled"]
        non_disabled_mods = sorted({x["modId"] for x in non_disabled})
        enabled_mods = sorted({x["modId"] for x in group if x["modState"] == "enabled"})
        unknown_mods = sorted({x["modId"] for x in group if x["modState"] == "unknown"})
        disabled_mods = sorted({x["modId"] for x in group if x["modState"] == "disabled"})

        first = group[0]
        entry_summary = {
            "targetKey": target_key,
            "declaringAssembly": first["declaringAssembly"],
            "declaringType": first["declaringType"],
            "methodName": first["methodName"],
            "signature": first["signature"],
            "stateMachine": first["stateMachine"],
            "source": first["source"],
            "patchCount": len(group),
            "mods": distinct_mods,
            "enabledMods": enabled_mods,
            "unknownMods": unknown_mods,
            "disabledMods": disabled_mods,
            "hasOrderingCycle": has_cycle,
            "executionOrder": phases,
            "patches": [
                {
                    "modId": x["modId"],
                    "modState": x["modState"],
                    "patchClass": x["patchClass"],
                    "patchMethod": x["patchMethod"],
                    "patchKinds": x["patchKinds"],
                    "priority": x["priority"],
                    "before": x["before"],
                    "after": x["after"],
                    "category": x["category"],
                    "hasPrepare": x["hasPrepare"],
                    "canSkipOriginal": x["canSkipOriginal"],
                    "modifiesResult": x["modifiesResult"],
                    "rewritesIl": x["rewritesIl"],
                    "inheritedTarget": x["inheritedTarget"],
                    "missingArguments": x["missingArguments"],
                }
                for x in ordered_all
            ],
        }
        targets.append(entry_summary)

        if len(group) < 2:
            continue

        reasons = []
        if len(non_disabled_mods) < 2 and len(distinct_mods) >= 2:
            classification = "inactive_overlap"
            reasons.append("only_one_non_disabled_mod")
        elif len(distinct_mods) == 1 and not has_cycle:
            classification = "same_mod_multi_patch"
            reasons.append("multiple_patches_from_single_mod")
        else:
            active_Cycle = False
            if len(non_disabled) >= 2:
                _, active_Cycle = _order_patch_subset(non_disabled)
            if active_Cycle or has_cycle:
                classification = "conflict"
                reasons.append("harmony_ordering_cycle")
            else:
                transpiler_mods = {x["modId"] for x in non_disabled if x["rewritesIl"]}
                skip_prefixes = [x for x in non_disabled if x["canSkipOriginal"]]
                result_mutators = [x for x in non_disabled if x["modifiesResult"]]

                if len(transpiler_mods) >= 2:
                    reasons.append("multiple_transpilers")
                if skip_prefixes and len(non_disabled_mods) >= 2:
                    unordered_skip = any(
                        sp["modId"] != other["modId"] and not _has_explicit_order(sp, other)
                        for sp in skip_prefixes
                        for other in non_disabled
                        if ("prefix" in other["patchKinds"] or "postfix" in other["patchKinds"] or "transpiler" in other["patchKinds"])
                    )
                    if unordered_skip:
                        reasons.append("unordered_prefix_can_skip_original")
                    else:
                        reasons.append("ordered_prefix_can_skip_original")
                if len({x["modId"] for x in result_mutators}) >= 2:
                    unordered_res = any(
                        result_mutators[i]["modId"] != result_mutators[j]["modId"]
                        and not _has_explicit_order(result_mutators[i], result_mutators[j])
                        for i in range(len(result_mutators))
                        for j in range(i + 1, len(result_mutators))
                    )
                    if unordered_res:
                        reasons.append("unordered_competing_result_mutation")

                if any(r in ("multiple_transpilers", "unordered_prefix_can_skip_original", "unordered_competing_result_mutation") for r in reasons):
                    classification = "high_interference"
                else:
                    classification = "potential_overlap"
                    if not reasons:
                        reasons.append("coexisting_patches")

        overlaps.append({
            **entry_summary,
            "classification": classification,
            "isProvenConflict": classification == "conflict",
            "stateCertainty": "unknown_participants" if unknown_mods else "confirmed_profile",
            "reasons": reasons,
        })

    return targets, overlaps


def _is_leaf_ref_dict(obj):
    if not isinstance(obj, dict) or not obj:
        return True
    keys = frozenset(obj.keys())
    return any(keys == ref_k for ref_k in LEAF_REF_KEYS)


def _collect_patch_field_ops(node, prefix, array_merge, ops):
    if isinstance(node, dict) and not _is_leaf_ref_dict(node):
        for k, v in sorted(node.items()):
            if k.startswith("_#"):
                continue
            sub = f"{prefix}.{k}"
            _collect_patch_field_ops(v, sub, array_merge, ops)
    elif isinstance(node, list):
        ops[prefix] = {"path": prefix, "kind": "array", "arrayMerge": array_merge}
    else:
        ops[prefix] = {"path": prefix, "kind": "scalar", "arrayMerge": "Replace"}


def _paths_intersect(p1, p2):
    if p1 == "Data.*" or p2 == "Data.*" or p1 == p2:
        return True
    return p1.startswith(p2 + ".") or p2.startswith(p1 + ".")


def analyze_owlcat_patches(game, mods, bp_db_path=None):
    vanilla_guids = set()
    vanilla_meta = {}
    has_bp_db = bool(bp_db_path and Path(bp_db_path).is_file())
    db_conn = sqlite3.connect(Path(bp_db_path).as_uri() + "?mode=ro", uri=True) if has_bp_db else None
    try:
        def is_vanilla_guid(g):
            if not db_conn:
                return None
            if g in vanilla_meta:
                return vanilla_meta[g] is not None
            row = db_conn.execute("select name, kind, path from objects where guid=? limit 1", (g,)).fetchone()
            vanilla_meta[g] = {"name": row[0], "kind": row[1], "path": row[2]} if row else None
            if row:
                vanilla_guids.add(g)
            return row is not None

        touch_by_guid = {}
        parse_errors = []

        for mod in mods:
            mod_id = mod["modId"]
            mod_state = mod["state"]
            folder = Path(mod["path"])
            patched_filenames = set()

            settings_path = folder / "OwlcatModificationSettings.json"
            if settings_path.is_file():
                try:
                    settings = parse_lenient_json(settings_path)
                except Exception as exc:
                    parse_errors.append({"modId": mod_id, "file": str(settings_path), "error": str(exc)})
                    settings = {}

                for item in settings.get("BlueprintPatches") or []:
                    if not isinstance(item, dict):
                        continue
                    raw_guid = str(item.get("Guid") or "").strip().lower()
                    filename = item.get("Filename")
                    if not GUID_RE.fullmatch(raw_guid) or not filename:
                        parse_errors.append({"modId": mod_id, "file": str(settings_path), "error": f"invalid_patch_entry:{item}"})
                        continue
                    patched_filenames.add(Path(filename).as_posix())
                    patch_file = folder / "Blueprints" / filename
                    if not patch_file.is_file():
                        parse_errors.append({"modId": mod_id, "file": str(patch_file), "error": "patch_file_missing"})
                        continue
                    try:
                        patch_obj = parse_lenient_json(patch_file)
                    except Exception as exc:
                        parse_errors.append({"modId": mod_id, "file": str(patch_file), "error": str(exc)})
                        continue

                    entries = patch_obj.get("_#Entries") if isinstance(patch_obj, dict) and isinstance(patch_obj.get("_#Entries"), list) else [patch_obj]
                    ops = {}
                    for entry in entries:
                        if not isinstance(entry, dict):
                            continue
                        arr_merge = entry.get("_#ArrayMergeSettings") or "Replace"
                        if arr_merge not in ("Concat", "Union", "Merge", "Replace"):
                            arr_merge = "Replace"
                        _collect_patch_field_ops(entry, "Data", arr_merge, ops)

                    is_vanilla_guid(raw_guid)
                    touch_by_guid.setdefault(raw_guid, []).append({
                        "modId": mod_id,
                        "modState": mod_state,
                        "loadOrder": mod["loadOrder"],
                        "mode": "omm_patch",
                        "file": str(patch_file.relative_to(folder).as_posix()),
                        "fields": list(ops.values()),
                    })

            bp_dir = folder / "Blueprints"
            if bp_dir.is_dir():
                ext = ".jbp" if game == "WOTR" else ".json"
                for jbp_file, skip in bp.files(bp_dir, ext):
                    if skip:
                        continue
                    rel_bp = jbp_file.relative_to(bp_dir).as_posix()
                    if rel_bp in patched_filenames:
                        continue
                    try:
                        decoded = bp.decode(game, jbp_file, parse_lenient_json(jbp_file))
                    except Exception as exc:
                        parse_errors.append({"modId": mod_id, "file": str(jbp_file), "error": str(exc)})
                        continue
                    if not decoded:
                        continue
                    g = decoded[0].lower()
                    if not GUID_RE.fullmatch(g):
                        continue
                    in_vanilla = is_vanilla_guid(g)
                    touch_by_guid.setdefault(g, []).append({
                        "modId": mod_id,
                        "modState": mod_state,
                        "loadOrder": mod["loadOrder"],
                        "mode": "full_override" if in_vanilla else "create_or_override",
                        "file": str(jbp_file.relative_to(folder).as_posix()),
                        "fields": [{"path": "Data.*", "kind": "full_blueprint", "arrayMerge": "Replace"}],
                    })

        guid_entries = []
        overlaps = []
        for guid in sorted(touch_by_guid.keys()):
            touches = sorted(touch_by_guid[guid], key=lambda t: t["loadOrder"])
            distinct_mods = sorted({t["modId"] for t in touches})
            vmeta = vanilla_meta.get(guid)
            summary = {
                "guid": guid,
                "vanillaBlueprint": vmeta,
                "mods": distinct_mods,
                "touches": touches,
            }
            guid_entries.append(summary)

            if len(distinct_mods) < 2 and not (len(touches) == 1 and touches[0]["mode"] == "full_override"):
                if len(touches) < 2:
                    continue

            if len(distinct_mods) < 2:
                continue

            # Compare fields across all pairs of distinct mods
            overlapping_pairs = []
            for i in range(len(touches)):
                for j in range(i + 1, len(touches)):
                    t1, t2 = touches[i], touches[j]
                    if t1["modId"] == t2["modId"]:
                        continue
                    for f1 in t1["fields"]:
                        for f2 in t2["fields"]:
                            if _paths_intersect(f1["path"], f2["path"]):
                                overlapping_pairs.append({
                                    "modA": t1["modId"],
                                    "stateA": t1["modState"],
                                    "fieldA": f1["path"],
                                    "kindA": f1["kind"],
                                    "mergeA": f1["arrayMerge"],
                                    "modB": t2["modId"],
                                    "stateB": t2["modState"],
                                    "fieldB": f2["path"],
                                    "kindB": f2["kind"],
                                    "mergeB": f2["arrayMerge"],
                                })

            non_disabled_mods = sorted({t["modId"] for t in touches if t["modState"] != "disabled"})
            unknown_mods = sorted({t["modId"] for t in touches if t["modState"] == "unknown"})

            if not overlapping_pairs:
                classification = "shared_guid_distinct_fields"
                is_conflict = False
                reason = "disjoint_json_paths"
            elif len(non_disabled_mods) < 2:
                classification = "inactive_overlap"
                is_conflict = False
                reason = "only_one_non_disabled_mod"
            else:
                active_pairs = [
                    op for op in overlapping_pairs
                    if op["stateA"] != "disabled" and op["stateB"] != "disabled"
                ]
                has_overwrite = any(
                    op["kindA"] != "array"
                    or op["kindB"] != "array"
                    or op["mergeA"] not in ("Concat", "Union")
                    or op["mergeB"] not in ("Concat", "Union")
                    for op in active_pairs
                )
                if has_overwrite:
                    classification = "field_conflict"
                    is_conflict = True
                    reason = "field_or_array_replace_overwrite"
                else:
                    classification = "potential_overlap"
                    is_conflict = False
                    reason = "compatible_array_append"

            overlaps.append({
                "guid": guid,
                "vanillaBlueprint": vmeta,
                "mods": distinct_mods,
                "nonDisabledMods": non_disabled_mods,
                "stateCertainty": "unknown_participants" if unknown_mods else "confirmed_profile",
                "classification": classification,
                "isProvenConflict": is_conflict,
                "reason": reason,
                "overlappingFields": overlapping_pairs,
                "touches": touches,
            })

        return guid_entries, overlaps, parse_errors
    finally:
        if db_conn:
            db_conn.close()


def evaluate_live_bridge(repo_root, mods, dynamic_patches, owlcat_overlaps, query_bridge=False):
    unknown_mods = [m["modId"] for m in mods if m["state"] == "unknown" and m["manager"] == "umm"]
    active_dynamic = [d for d in dynamic_patches if d.get("modState") != "disabled"]
    uncertain_guids = [
        o["guid"] for o in owlcat_overlaps
        if o["classification"] in ("field_conflict", "potential_overlap") and o["stateCertainty"] != "confirmed_profile"
    ]

    needed = bool(unknown_mods or active_dynamic or uncertain_guids)
    suggestions = (
        [{"command": "mod_state", "arg": mid} for mid in sorted(set(unknown_mods))[:16]]
        + [{"command": "blueprint_state", "arg": g} for g in sorted(set(uncertain_guids))[:16]]
    )

    if not needed:
        return {"needed": False, "queried": False, "reason": "not_needed", "suggestedCommands": [], "observations": []}
    if not query_bridge:
        return {"needed": True, "queried": False, "reason": "offline_mode", "suggestedCommands": suggestions, "observations": []}

    run_json = Path(repo_root) / "artifacts/bridge/run.json"
    client_dll = Path(repo_root) / "src/Client/bin/Release/net8.0-windows/Client.dll"
    if not run_json.is_file() or not client_dll.is_file():
        return {"needed": True, "queried": False, "reason": "no_active_session", "suggestedCommands": suggestions, "observations": []}

    try:
        run = json.loads(run_json.read_text(encoding="utf-8-sig"))
        pid = str(run["process"])
        key = str(run["key"])
        bhash = str(run["hashes"]["PathfinderBridge.dll"])
    except Exception:
        return {"needed": True, "queried": False, "reason": "invalid_run_journal", "suggestedCommands": suggestions, "observations": []}

    observations = []
    for item in suggestions[:8]:
        try:
            raw = subprocess.check_output(
                ["dotnet", str(client_dll), item["command"], pid, key, bhash, "4000", item["arg"]],
                timeout=6,
            )
            observations.append({"request": item, "reply": json.loads(raw)})
        except Exception as exc:
            observations.append({"request": item, "error": str(exc)})
            break

    return {
        "needed": True,
        "queried": True,
        "reason": "queried_existing_session",
        "suggestedCommands": suggestions,
        "observations": observations,
    }


def build_patch_map(
    game,
    umm_dirs=None,
    umm_params=None,
    omm_dirs=None,
    omm_settings=None,
    api_db=None,
    bp_db=None,
    managed_dir=None,
    decompiled_dir=None,
    reader_dll=None,
    filter_mods=None,
    only_overlaps=False,
    verify_bp=False,
    live_bridge=False,
):
    u_dirs = umm_dirs if umm_dirs is not None else ([default_umm_dir(game)] if default_umm_dir(game) else [])
    u_params = umm_params if umm_params is not None else default_umm_params(game)
    o_dirs = omm_dirs if omm_dirs is not None else ([default_omm_dir(game)] if default_omm_dir(game) else [])
    o_settings = omm_settings if omm_settings is not None else default_omm_settings(game)
    a_db = Path(api_db) if api_db else api.database(game)
    b_db = Path(bp_db) if bp_db else (bp.CACHE / f"{game}.sqlite")

    if managed_dir is not None:
        m_dir = Path(managed_dir)
    else:
        try:
            m_dir = api.managed(game)
        except KeyError:
            m_dir = None

    if decompiled_dir is not None:
        d_dir = Path(decompiled_dir)
    else:
        raw_dec = os.environ.get(game + "_DECOMPILED")
        d_dir = Path(raw_dec) if raw_dec else None

    env = check_environment(game, a_db, b_db, m_dir, d_dir, verify_bp=verify_bp)
    mods = discover_profile_mods(
        game, u_dirs, u_params, o_dirs, o_settings,
        filter_mods=set(filter_mods) if filter_mods else None,
    )
    all_dlls = [dll for m in mods for dll in m.get("dlls", [])]
    dll_maps = extract_dll_maps(all_dlls, reader_dll=reader_dll)

    resolved_h, unresolved_h, dynamic_h, lost_args = resolve_harmony_for_mods(
        game, mods, dll_maps, a_db, decompiled_dir=d_dir
    )
    harmony_targets, harmony_overlaps = build_harmony_targets_and_overlaps(resolved_h)
    owlcat_guids, owlcat_overlaps, owlcat_errors = analyze_owlcat_patches(game, mods, bp_db_path=b_db)
    live_info = evaluate_live_bridge(api.ROOT, mods, dynamic_h, owlcat_overlaps, query_bridge=live_bridge)

    summary = {
        "totalMods": len(mods),
        "modsByState": {
            "enabled": sum(1 for m in mods if m["state"] == "enabled"),
            "disabled": sum(1 for m in mods if m["state"] == "disabled"),
            "unknown": sum(1 for m in mods if m["state"] == "unknown"),
        },
        "harmony": {
            "resolvedPatches": len(resolved_h),
            "distinctOverloadsPatched": len(harmony_targets),
            "unresolvedPatches": len(unresolved_h),
            "dynamicPatches": len(dynamic_h),
            "lostArgumentPatches": len(lost_args),
            "overlapsTotal": len(harmony_overlaps),
            "provenConflicts": sum(1 for o in harmony_overlaps if o["classification"] == "conflict"),
            "highInterference": sum(1 for o in harmony_overlaps if o["classification"] == "high_interference"),
            "potentialOverlaps": sum(1 for o in harmony_overlaps if o["classification"] == "potential_overlap"),
            "inactiveOverlaps": sum(1 for o in harmony_overlaps if o["classification"] == "inactive_overlap"),
        },
        "owlcat": {
            "patchedGuids": len(owlcat_guids),
            "sharedGuidsTotal": len(owlcat_overlaps),
            "fieldConflicts": sum(1 for o in owlcat_overlaps if o["classification"] == "field_conflict"),
            "potentialOverlaps": sum(1 for o in owlcat_overlaps if o["classification"] == "potential_overlap"),
            "distinctFieldCoexistence": sum(1 for o in owlcat_overlaps if o["classification"] == "shared_guid_distinct_fields"),
            "inactiveOverlaps": sum(1 for o in owlcat_overlaps if o["classification"] == "inactive_overlap"),
            "parseErrors": len(owlcat_errors),
        },
    }

    report = {
        "schema": 1,
        "game": game,
        "environment": env,
        "summary": summary,
        "mods": mods,
        "harmony": {
            "overlaps": harmony_overlaps,
            "targets": [] if only_overlaps else harmony_targets,
            "dynamicPatches": dynamic_h,
            "unresolvedPatches": unresolved_h,
            "lostArguments": lost_args,
        },
        "owlcat": {
            "overlaps": owlcat_overlaps,
            "targets": [] if only_overlaps else owlcat_guids,
            "parseErrors": owlcat_errors,
        },
        "liveBridge": live_info,
    }
    return report


def main():
    parser = argparse.ArgumentParser(description="Build Harmony & Owlcat patch overlap map.")
    parser.add_argument("game", choices=sorted(api.FOLDERS.keys()))
    parser.add_argument("--umm-dir", action="append", type=Path, help="UMM Mods directory (repeatable)")
    parser.add_argument("--umm-params", type=Path, help="Path to UnityModManager Params.xml")
    parser.add_argument("--omm-dir", action="append", type=Path, help="OMM Modifications directory (repeatable)")
    parser.add_argument("--omm-settings", type=Path, help="Path to OwlcatModificationManagerSettings.json")
    parser.add_argument("--api-db", type=Path, help="Override path to <GAME>-api.sqlite")
    parser.add_argument("--bp-db", type=Path, help="Override path to <GAME>.sqlite blueprint index")
    parser.add_argument("--managed-dir", type=Path, help="Override Managed DLL directory")
    parser.add_argument("--decompiled", type=Path, help="Override decompiled C# root directory")
    parser.add_argument("--mod", action="append", dest="mods", help="Restrict analysis to specific ModId (repeatable)")
    parser.add_argument("--only-overlaps", action="store_true", help="Omit single-mod non-overlapping targets from output")
    parser.add_argument("--verify-bp", action="store_true", help="Re-verify blueprint dump hashes")
    parser.add_argument("--live-bridge", action="store_true", help="Query an existing running Bridge session if uncertainties exist")
    parser.add_argument("--output", type=Path, help="Write JSON report to file instead of stdout")
    args = parser.parse_args()

    report = build_patch_map(
        args.game,
        umm_dirs=args.umm_dir,
        umm_params=args.umm_params,
        omm_dirs=args.omm_dir,
        omm_settings=args.omm_settings,
        api_db=args.api_db,
        bp_db=args.bp_db,
        managed_dir=args.managed_dir,
        decompiled_dir=args.decompiled,
        filter_mods=args.mods,
        only_overlaps=args.only_overlaps,
        verify_bp=args.verify_bp,
        live_bridge=args.live_bridge,
    )
    text = json.dumps(report, indent=2, ensure_ascii=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
    else:
        sys.stdout.buffer.write((text + "\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Read-only .zks save evaluator (3-valued logic) and etude conflict checker for Story Atlas (25.2.3)."""
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import sqlite3
import zipfile

GUID_RE = re.compile(r"[0-9a-fA-F]{32}")
SAVE_ID_RE = re.compile(r"\A[0-9a-fA-F]{64}\Z")
MAX_ARCHIVE_BYTES = 256 * 1024 * 1024
MAX_MEMBER_BYTES = 128 * 1024 * 1024


def _linked(path: Path) -> bool:
    return path.is_symlink() or path.is_junction()


def _norm_guid(val) -> str:
    if not isinstance(val, str):
        return ""
    s = val.strip().lower()
    if s.startswith("!bp_"):
        s = s[4:]
    elif s.startswith("blueprint:"):
        parts = s.split(":")
        s = parts[1] if len(parts) >= 2 else ""
    return s if GUID_RE.fullmatch(s) else ""


def resolve_save_path(game: str, save_id: str, repo_root: Path) -> Path:
    if not isinstance(save_id, str) or not SAVE_ID_RE.fullmatch(save_id):
        raise ValueError("path_violation: saveId must be a 64-char hex SHA-256")
    artifacts = repo_root / "artifacts"
    saves_dir = artifacts / ("saves" if game == "WOTR" else "kingmaker/saves")
    for part in (artifacts, saves_dir.parent, saves_dir):
        if part.exists() and _linked(part):
            raise ValueError("path_violation: symlink or junction in saves directory")
    if not saves_dir.is_dir():
        raise ValueError(f"not found: save {save_id}")

    upper = saves_dir / f"{save_id.upper()}.zks"
    lower = saves_dir / f"{save_id.lower()}.zks"
    candidate = upper if upper.is_file() else (lower if lower.is_file() else None)
    if candidate is None:
        raise ValueError(f"not found: save {save_id}")
    if _linked(candidate):
        raise ValueError("path_violation: save file is a symlink or junction")
    resolved_dir = saves_dir.resolve()
    resolved_file = candidate.resolve()
    if not resolved_file.is_relative_to(resolved_dir):
        raise ValueError("path_violation: save path escapes artifacts/saves")
    return resolved_file


def load_save_state(game: str, save_id: str, repo_root: Path, *, companion=False) -> dict:
    """Read header.json and player.json from a verified .zks archive without modifying disk."""
    path = resolve_save_path(game, save_id, repo_root)
    size = path.stat().st_size
    if size <= 0 or size > MAX_ARCHIVE_BYTES:
        raise ValueError("invalid_save: archive size out of bounds")

    raw_bytes = path.read_bytes()
    actual_sha = hashlib.sha256(raw_bytes).hexdigest().lower()
    if actual_sha != save_id.lower():
        raise ValueError("invalid_save: SHA-256 does not match saveId")

    try:
        with zipfile.ZipFile(BytesIO(raw_bytes), "r") as zf:
            names = zf.namelist()
            if "header.json" not in names or "player.json" not in names:
                raise ValueError("invalid_save: missing header.json or player.json")
            def read(member):
                if names.count(member) != 1:
                    raise ValueError(f"invalid_save: missing or duplicate {member}")
                info = zf.getinfo(member)
                if info.file_size <= 0 or info.file_size > MAX_MEMBER_BYTES:
                    raise ValueError(f"invalid_save: {member} size out of bounds")
                return json.loads(zf.read(member).decode("utf-8-sig"))
            header, player = read("header.json"), read("player.json")
            if not isinstance(header, dict) or not isinstance(player, dict):
                raise ValueError("invalid_save: expected header and player objects")
            if companion:
                party = read("party.json")
                mods = read("header.json.ModList.json") if "header.json.ModList.json" in names else None
    except (zipfile.BadZipFile, UnicodeDecodeError, json.JSONDecodeError, KeyError) as exc:
        raise ValueError(f"invalid_save: {exc}") from exc

    is_km = isinstance((player.get("m_QuestBook") or {}).get("PersistentQuests"), list)
    detected_game = "KM" if is_km else "WOTR"
    if detected_game != game:
        raise ValueError(f"invalid_save: save belongs to {detected_game}, expected {game}")

    compat = header.get("CompatibilityVersion")
    if game == "WOTR" and (compat != 2 or not isinstance(player.get("EtudesSystem"), dict)):
        raise ValueError("invalid_save: unsupported WotR save version or missing EtudesSystem")
    if game == "KM" and compat != 1:
        raise ValueError("invalid_save: unsupported KM save version")

    # Unlockable flags
    flags: dict[str, int] = {}
    uf = (player.get("m_UnlockableFlags") or {}).get("m_UnlockedFlags") or []
    if isinstance(uf, list):
        for kv in uf:
            if isinstance(kv, dict):
                k = _norm_guid(kv.get("Key"))
                v = kv.get("Value")
                if k and isinstance(v, int):
                    flags[k] = v

    # Quests & objectives
    quests: dict[str, str] = {}
    objectives: dict[str, str] = {}
    qb = player.get("m_QuestBook") or {}
    q_items = qb.get("PersistentQuests") if is_km else ((qb.get("Facts") or {}).get("m_Facts") or [])
    if isinstance(q_items, list):
        for item in q_items:
            if not isinstance(item, dict):
                continue
            bp = _norm_guid(item.get("Blueprint"))
            st = item.get("m_State")
            itype = str(item.get("$type") or "")
            if bp and isinstance(st, str) and st:
                if "QuestObjective" in itype:
                    objectives[bp] = st
                elif is_km or "QuestSystem.Quest" in itype or not itype:
                    quests[bp] = st
            for obj in item.get("PersistentObjectives") or []:
                if isinstance(obj, dict):
                    obp = _norm_guid(obj.get("Blueprint"))
                    ost = obj.get("m_State")
                    if obp and isinstance(ost, str) and ost:
                        objectives[obp] = ost

    # Dialog history
    dlg = player.get("m_Dialog") or {}
    def read_set(key: str):
        arr = dlg.get(key)
        if arr is None:
            return None
        if not isinstance(arr, list):
            return set()
        return {g for x in arr if (g := _norm_guid(x))}

    answers = read_set("SelectedAnswers") or set()
    cues = read_set("ShownCues") or set()
    dialogs = read_set("ShownDialogs") or set()
    answer_lists = read_set("ShownAnswerLists")
    passed_checks = read_set("PassedChecks")
    failed_checks = read_set("FailedChecks")

    # Visited areas
    visited_areas = {g for x in (player.get("VisitedAreas") or []) if (g := _norm_guid(x))}

    # Etudes (WotR only, exact SaveRanker.cs / save.js semantics)
    etudes: dict[str, str] = {}
    if not is_km:
        es = player.get("EtudesSystem") or {}
        facts_map = {}
        for fact in ((es.get("Facts") or {}).get("m_Facts") or []):
            if isinstance(fact, dict):
                bp = _norm_guid(fact.get("Blueprint"))
                if bp:
                    facts_map[bp] = fact
        for kv in (es.get("m_EtudesData") or []):
            if not isinstance(kv, dict):
                continue
            k = _norm_guid(kv.get("Key"))
            val = kv.get("Value")
            if not k or not isinstance(val, str):
                continue
            if val in ("Completed", "PreCompleted"):
                etudes[k] = val
            else:
                f = facts_map.get(k)
                if f and f.get("CompletionInProgress"):
                    etudes[k] = "CompletionInProgress"
                elif f and f.get("IsActive"):
                    etudes[k] = "Playing"
                else:
                    etudes[k] = val

    result = {
        "game": game,
        "saveId": actual_sha.upper(),
        "name": header.get("Name") or "",
        "area": _norm_guid(header.get("Area")),
        "campaign": _norm_guid(header.get("Campaign") or header.get("CampaignDLC")),
        "chapter": player.get("Chapter") if isinstance(player.get("Chapter"), int) else None,
        "compatibilityVersion": compat,
        "etudes": etudes,
        "flags": flags,
        "quests": quests,
        "objectives": objectives,
        "answers": answers,
        "cues": cues,
        "dialogs": dialogs,
        "answer_lists": answer_lists,
        "passed_checks": passed_checks,
        "failed_checks": failed_checks,
        "visited_areas": visited_areas,
    }
    if companion:
        if not isinstance(party, dict) or not isinstance(party.get("m_EntityData"), list):
            raise ValueError("invalid_save: missing party data")
        result.update(entities=party["m_EntityData"], travelling=player.get("PartyCharacters"),
                      mods=mods, banters=(player.get("m_Camping") or {}).get("PlayedBanters"),
                      raw_flags=uf, history=dlg)
    return result


def _flip(verdict: str) -> str:
    if verdict == "true":
        return "false"
    if verdict == "false":
        return "true"
    return "unknown"


def eval_atom(atom: dict, save: dict, db: sqlite3.Connection | None, names: dict[str, str]) -> tuple[str, str | None]:
    ctype = atom.get("type") or "Unknown"
    neg = bool(atom.get("not", False))
    target = atom.get("target")
    params = atom.get("params") or {}
    label = names.get(target, target[:8]) if target else ""

    raw_verdict = "unknown"
    reason = None

    if ctype == "EtudeStatus" and save["game"] == "WOTR" and target:
        actual = save["etudes"].get(target, "NotStarted")
        wanted = set(params.get("states") or [])
        if actual == "NotStarted":
            matched = "NotStarted" in wanted
        elif actual in ("Completed", "PreCompleted"):
            matched = "Completed" in wanted
        else:
            matched = (
                ("Started" in wanted)
                or (actual == "Playing" and "Playing" in wanted)
                or (actual == "CompletionInProgress" and "CompletionInProgress" in wanted)
            )
        raw_verdict = "true" if matched else "false"
        reason = f"EtudeStatus({label}): actual={actual}, expected={'|'.join(sorted(wanted))}"
    elif ctype == "AnotherEtudeOfGroupIsPlaying" and save["game"] == "WOTR" and target and db is not None:
        etude_guids = [
            r[0]
            for r in db.execute(
                """SELECT DISTINCT n.guid FROM struct_edges se
                   JOIN nodes n ON n.object_id = se.src_id AND n.deleted = 0
                   WHERE se.rel='conflict_group' AND se.dst_guid=?""",
                (target,),
            ).fetchall()
        ]
        playing = [g for g in etude_guids if save["etudes"].get(g) == "Playing"]
        raw_verdict = "true" if playing else "false"
        reason = f"AnotherEtudeOfGroupIsPlaying({label}): playing={len(playing)}"
    elif ctype == "FlagUnlocked" and target:
        if target not in save["flags"]:
            raw_verdict = "false"
            reason = f"FlagUnlocked({label}): Locked"
        else:
            val = save["flags"][target]
            vals = params.get("values")
            exc = bool(params.get("exceptValues"))
            if vals:
                matched = (val in vals) != exc
            else:
                matched = True
            raw_verdict = "true" if matched else "false"
            reason = f"FlagUnlocked({label}): value={val}"
    elif ctype in ("FlagInRange", "FlagValue") and target:
        if target not in save["flags"]:
            raw_verdict = "false"
            reason = f"{ctype}({label}): Locked"
        else:
            val = save["flags"][target]
            lo = params.get("min", 0)
            hi = params.get("max", 0)
            matched = (val >= lo) and (val <= hi)
            raw_verdict = "true" if matched else "false"
            reason = f"{ctype}({label}): value={val} vs {lo}..{hi}"
    elif ctype in ("QuestStatus", "ObjectiveStatus") and target:
        bucket = save["quests"] if ctype == "QuestStatus" else save["objectives"]
        actual = bucket.get(target, "None")
        expected = params.get("state")
        if expected is not None:
            raw_verdict = "true" if actual == expected else "false"
            reason = f"{ctype}({label}): actual={actual}, expected={expected}"
        else:
            raw_verdict = "unknown"
            reason = f"{ctype}({label}): missing expected State"
    elif ctype in ("AnswerSelected", "CueSeen", "DialogSeen", "AnswerListShown") and target:
        if params.get("currentDialog"):
            return "unknown", f"{ctype}({label}): CurrentDialog=true requires live dialog"
        bucket_key = {
            "AnswerSelected": "answers",
            "CueSeen": "cues",
            "DialogSeen": "dialogs",
            "AnswerListShown": "answer_lists",
        }[ctype]
        b = save.get(bucket_key)
        if b is None:
            return "unknown", f"{ctype}({label}): history list absent in save"
        matched = target in b
        raw_verdict = "true" if matched else "false"
        reason = f"{ctype}({label}): seen={matched}"
    elif ctype in ("CheckPassed", "CheckFailed") and target:
        b = save.get("passed_checks" if ctype == "CheckPassed" else "failed_checks")
        if b is None:
            return "unknown", f"{ctype}({label}): check history absent in save"
        matched = target in b
        raw_verdict = "true" if matched else "false"
        reason = f"{ctype}({label}): {matched}"
    elif ctype == "CurrentAreaIs" and target:
        matched = bool(save["area"] and save["area"] == target)
        raw_verdict = "true" if matched else "false"
        reason = f"CurrentAreaIs({label}): actual={save['area'][:8] if save['area'] else 'none'}"
    elif ctype == "AreaVisited" and target:
        matched = target in save["visited_areas"]
        raw_verdict = "true" if matched else "false"
        reason = f"AreaVisited({label}): visited={matched}"
    elif ctype == "CurrentChapter" and "chapter" in params and save["chapter"] is not None:
        matched = save["chapter"] == params["chapter"]
        raw_verdict = "true" if matched else "false"
        reason = f"CurrentChapter: actual={save['chapter']}, expected={params['chapter']}"
    elif ctype == "IsCampaign" and target and save["campaign"]:
        matched = save["campaign"] == target
        raw_verdict = "true" if matched else "false"
        reason = f"IsCampaign({label}): actual={save['campaign'][:8]}"
    else:
        return "unknown", f"{ctype}({label}): not evaluable from .zks alone" if label else f"{ctype}: not evaluable from .zks alone"

    final_verdict = _flip(raw_verdict) if neg else raw_verdict
    if neg and reason:
        reason = "NOT " + reason
    return final_verdict, reason


def eval_ast(ast: dict, save: dict, db: sqlite3.Connection | None, names: dict[str, str]) -> tuple[str, list[str], list[str]]:
    """Three-valued evaluator returning (verdict, false_reasons, unknown_reasons)."""
    kind = ast.get("node")
    if kind == "atom":
        v, r = eval_atom(ast, save, db, names)
        if v == "false":
            return "false", [r] if r else [], []
        if v == "unknown":
            return "unknown", [], [r] if r else []
        return "true", [], []
    if kind == "not":
        v, fr, ur = eval_ast(ast["child"], save, db, names)
        fv = _flip(v)
        if fv == "false":
            return "false", [f"NOT({'; '.join(fr) if fr else 'inner true'})"], []
        if fv == "unknown":
            return "unknown", [], ur
        return "true", [], []
    if kind == "group":
        op = ast.get("op", "And")
        children = ast.get("children") or []
        if not children:
            return "true", [], []
        verdicts = []
        false_reasons = []
        unknown_reasons = []
        for ch in children:
            v, fr, ur = eval_ast(ch, save, db, names)
            verdicts.append(v)
            false_reasons.extend(fr)
            unknown_reasons.extend(ur)
        if op == "Or":
            if "true" in verdicts:
                return "true", [], []
            if "unknown" in verdicts:
                return "unknown", [], unknown_reasons
            return "false", false_reasons, []
        # And
        if "false" in verdicts:
            return "false", false_reasons, []
        if "unknown" in verdicts:
            return "unknown", [], unknown_reasons
        return "true", [], []
    return "unknown", [], ["unrecognized AST node"]


def evaluate_dialog_node(
    node_kind: str,
    node_guid: str,
    attrs: dict,
    cond_rows: list,
    save: dict,
    db: sqlite3.Connection,
    names: dict[str, str],
) -> dict:
    """Compute seen/available/blocked/unselectable/unknown state for a dialog node."""
    seen = False
    if node_kind == "BlueprintAnswer":
        seen = node_guid in save["answers"]
    elif node_kind in ("BlueprintCue", "BlueprintBookPage"):
        seen = node_guid in save["cues"]
    elif node_kind == "BlueprintDialog":
        seen = node_guid in save["dialogs"]
    elif node_kind == "BlueprintAnswersList" and save["answer_lists"] is not None:
        seen = node_guid in save["answer_lists"]

    blocked_reasons = []
    unselectable_reasons = []
    unknown_reasons = []

    if attrs.get("showOnceCurrentDialog"):
        unknown_reasons.append("ShowOnceCurrentDialog requires live dialog")
    if attrs.get("mythicReq"):
        unknown_reasons.append(f"MythicRequirement({attrs['mythicReq']}): not evaluable from .zks alone")
    if attrs.get("alignmentReq"):
        unknown_reasons.append(f"AlignmentRequirement({attrs['alignmentReq']}): not evaluable from .zks alone")

    for slot, ast_json in cond_rows:
        if slot.endswith(".Conditional") or slot.startswith("Component["):
            continue
        ast = json.loads(ast_json)
        v, fr, ur = eval_ast(ast, save, db, names)
        if slot == "SelectConditions":
            if v == "false":
                unselectable_reasons.extend(fr)
            elif v == "unknown":
                unknown_reasons.extend(ur)
        else:
            if v == "false":
                blocked_reasons.extend(fr)
            elif v == "unknown":
                unknown_reasons.extend(ur)

    if blocked_reasons:
        status = "blocked"
    elif attrs.get("showOnce") and not attrs.get("showOnceCurrentDialog") and seen:
        status = "seen"
    elif unselectable_reasons:
        status = "unselectable"
    elif unknown_reasons:
        status = "unknown"
    else:
        status = "available"

    res = {"status": status, "seen": seen}
    if status == "seen":
        res["showOnceExhausted"] = True
    if blocked_reasons:
        res["blockedBy"] = blocked_reasons[:8]
    if unselectable_reasons:
        res["unselectableBy"] = unselectable_reasons[:8]
    if unknown_reasons:
        res["unknownReasons"] = unknown_reasons[:8]
    return res


def check_etude_conflicts(
    db: sqlite3.Connection,
    meta: dict,
    terms: list[str],
    *,
    save_id: str | None = None,
    repo_root: Path,
) -> dict:
    if not terms or len(terms) > 32:
        raise ValueError("invalid_arguments: provide 1 to 32 etude GUIDs or names")

    save = load_save_state(meta["game"], save_id, repo_root) if save_id else None

    resolved = []
    groups_by_etude: dict[str, set[str]] = {}
    group_names: dict[str, str] = {}

    for term in terms:
        q = term.strip()
        if not q:
            raise ValueError("invalid_arguments: empty etude identifier")
        if GUID_RE.fullmatch(q):
            row = db.execute(
                "SELECT object_id, guid, name, kind, act_tag, file FROM nodes WHERE guid=? AND deleted=0 LIMIT 1",
                (q.lower(),),
            ).fetchone()
        else:
            row = db.execute(
                "SELECT object_id, guid, name, kind, act_tag, file FROM nodes WHERE name=? COLLATE NOCASE AND kind='BlueprintEtude' AND deleted=0 LIMIT 1",
                (q,),
            ).fetchone()
        if not row:
            raise ValueError(f"not found: {q}")
        eg = row["guid"]
        g_rows = db.execute(
            """SELECT se.dst_guid, COALESCE(g.name, substr(se.dst_guid, 1, 8)) AS gname
               FROM struct_edges se
               LEFT JOIN nodes g ON g.guid = se.dst_guid AND g.deleted = 0
               WHERE se.src_id = ? AND se.rel = 'conflict_group'""",
            (row["object_id"],),
        ).fetchall()
        gset = set()
        for gr in g_rows:
            gset.add(gr["dst_guid"])
            group_names[gr["dst_guid"]] = gr["gname"]
        groups_by_etude[eg] = gset
        item = {
            "guid": eg,
            "name": row["name"],
            "kind": row["kind"],
            "act": row["act_tag"],
            "conflictGroups": [{"guid": g, "name": group_names[g]} for g in sorted(gset)],
        }
        if save is not None:
            item["saveStatus"] = save["etudes"].get(eg, "NotStarted")
        resolved.append(item)

    # 1. Pairwise conflicts among requested etudes
    pairwise = []
    for i in range(len(resolved)):
        for j in range(i + 1, len(resolved)):
            a, b = resolved[i], resolved[j]
            shared = sorted(groups_by_etude[a["guid"]] & groups_by_etude[b["guid"]])
            if shared:
                pairwise.append({
                    "etudeA": {"guid": a["guid"], "name": a["name"]},
                    "etudeB": {"guid": b["guid"], "name": b["name"]},
                    "sharedGroups": [{"guid": g, "name": group_names[g]} for g in shared],
                })

    # 2. Active conflicts against the save's currently Playing/Started etudes
    active_conflicts = []
    if save is not None:
        active_guids = {
            g for g, st in save["etudes"].items()
            if st in ("Playing", "Started", "PreStarted", "CompletionInProgress")
        }
        requested_set = {e["guid"] for e in resolved}
        for e in resolved:
            gset = groups_by_etude[e["guid"]]
            if not gset:
                continue
            ph = ",".join("?" * len(gset))
            peers = db.execute(
                f"""SELECT DISTINCT n.guid, n.name, n.act_tag, se.dst_guid AS group_guid
                    FROM struct_edges se
                    JOIN nodes n ON n.object_id = se.src_id AND n.deleted = 0
                    WHERE se.rel='conflict_group' AND se.dst_guid IN ({ph}) AND n.guid != ?""",
                (*sorted(gset), e["guid"]),
            ).fetchall()
            for p in peers:
                if p["guid"] in active_guids:
                    active_conflicts.append({
                        "requested": {"guid": e["guid"], "name": e["name"]},
                        "activeInSave": {
                            "guid": p["guid"],
                            "name": p["name"],
                            "act": p["act_tag"],
                            "saveStatus": save["etudes"][p["guid"]],
                            "alsoRequested": p["guid"] in requested_set,
                        },
                        "group": {"guid": p["group_guid"], "name": group_names.get(p["group_guid"], p["group_guid"][:8])},
                    })

    return {
        "game": meta["game"],
        "revision": meta["revision"],
        "partial": meta["partial"],
        "sourceNote": "static_dump_only",
        "action": "check_conflicts",
        "save": (
            {"saveId": save["saveId"], "name": save["name"], "chapter": save["chapter"], "area": save["area"]}
            if save is not None else None
        ),
        "hasConflicts": bool(pairwise or active_conflicts),
        "etudes": resolved,
        "pairwiseConflicts": pairwise,
        "activeSaveConflicts": active_conflicts,
    }

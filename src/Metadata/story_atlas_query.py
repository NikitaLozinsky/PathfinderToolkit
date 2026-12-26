"""Token-efficient read-only queries, cursor pagination, and Markdown/Mermaid export for Story Atlas (25.2.1)."""
from collections import deque
from contextlib import closing
import hashlib
import json
from pathlib import Path
import re
import sqlite3

import story_atlas_save as sas

GUID_RE = re.compile(r"[0-9a-fA-F]{32}")
ALIAS_PREFIX = {
    "BlueprintDialog": "D",
    "BlueprintCue": "C",
    "BlueprintAnswer": "A",
    "BlueprintAnswersList": "AL",
    "BlueprintCheck": "CHK",
    "BlueprintCueSequence": "CS",
    "BlueprintSequenceExit": "SE",
    "BlueprintBookPage": "BP",
    "BlueprintQuest": "Q",
    "BlueprintQuestObjective": "QO",
    "BlueprintEtude": "E",
    "BlueprintUnlockableFlag": "F",
}


def make_cursor_token(scope: list) -> str:
    return hashlib.sha256(json.dumps(scope, ensure_ascii=False).encode()).hexdigest()[:24]


def parse_cursor(token: str, cursor: str | None) -> int:
    if cursor is None:
        return 0
    if not re.fullmatch(re.escape(token) + r":[1-9][0-9]{0,8}", cursor):
        raise ValueError("stale or invalid cursor")
    return int(cursor.split(":")[1])


def check_revision(meta: dict, revision: str | None):
    if revision is not None and revision != meta["revision"]:
        raise ValueError("stale revision")


def clip_text(text: str | None, limit: int = 140) -> str | None:
    if not text:
        return None
    clean = re.sub(r"\s+", " ", text).strip()
    if len(clean) <= limit:
        return clean
    return clean[: limit - 1].rstrip() + "…"


def pick_texts(rows: list, detail: str, lang: str) -> dict | None:
    if detail == "skeleton" or not rows:
        return None
    max_len = 140 if detail == "standard" else 4000
    out = {}
    for field, ru, en, emb in rows:
        entry = {}
        if lang in ("ru", "both") and ru:
            entry["ru"] = clip_text(ru, max_len)
        en_val = en or emb
        if lang in ("en", "both") and en_val:
            entry["en"] = clip_text(en_val, max_len)
        if entry:
            out[field] = entry
    return out or None


def resolve_guid_or_name(db: sqlite3.Connection, term: str, kind_filter: str | None = None) -> tuple[str, dict | None]:
    q = term.strip()
    if not q:
        raise ValueError("empty target")
    if GUID_RE.fullmatch(q):
        g = q.lower()
        row = db.execute(
            "SELECT object_id, guid, name, kind, file, act_tag, dialog_guid, deleted, attrs_json FROM nodes WHERE guid=? ORDER BY deleted LIMIT 1",
            (g,),
        ).fetchone()
        return g, (dict(row) if row else None)
    sql = "SELECT object_id, guid, name, kind, file, act_tag, dialog_guid, deleted, attrs_json FROM nodes WHERE name=? COLLATE NOCASE"
    params = [q]
    if kind_filter:
        sql += " AND kind=?"
        params.append(kind_filter)
    sql += " ORDER BY deleted, object_id LIMIT 2"
    rows = db.execute(sql, params).fetchall()
    if not rows:
        raise ValueError(f"not found: {q}")
    return rows[0]["guid"], dict(rows[0])


def query_catalog(
    db: sqlite3.Connection,
    meta: dict,
    *,
    act: str | None = None,
    kind: str = "dialog",
    reactivity: str | None = None,
    query: str | None = None,
    limit: int = 30,
    cursor: str | None = None,
    revision: str | None = None,
) -> dict:
    check_revision(meta, revision)
    if not 1 <= limit <= 200:
        raise ValueError("invalid limit")
    kind_map = {
        "dialog": ("BlueprintDialog",),
        "book": ("BlueprintDialog",),
        "quest": ("BlueprintQuest",),
        "etude": ("BlueprintEtude",),
        "flag": ("BlueprintUnlockableFlag", "BlueprintRomanceCounter"),
        "all": ("BlueprintDialog", "BlueprintQuest", "BlueprintEtude", "BlueprintUnlockableFlag", "BlueprintRomanceCounter"),
    }
    if kind not in kind_map:
        raise ValueError("invalid catalog kind")

    scope = [meta["game"], meta["revision"], "catalog", act, kind, reactivity, query]
    token = make_cursor_token(scope)
    offset = parse_cursor(token, cursor)

    clauses = ["n.deleted = 0", f"n.kind IN ({','.join('?' * len(kind_map[kind]))})"]
    params = list(kind_map[kind])
    if kind == "book":
        clauses.append("json_extract(n.attrs_json, '$.dialogType') IN ('Book', 'Interchapter')")
    if act:
        clauses.append("n.act_tag = ?")
        params.append(act.lower())
    if query and query.strip():
        clauses.append("n.name LIKE ? COLLATE NOCASE")
        params.append(f"%{query.strip()}%")
    if reactivity:
        clauses.append(
            """EXISTS (
                SELECT 1 FROM reactivity_index r
                WHERE r.category = ? AND (r.dialog_guid = n.guid OR r.owner_id = n.object_id)
            )"""
        )
        params.append(reactivity.lower())

    where = "WHERE " + " AND ".join(clauses)
    total = db.execute(f"SELECT COUNT(*) FROM nodes n {where}", params).fetchone()[0]
    by_act = dict(
        db.execute(
            f"SELECT COALESCE(n.act_tag, 'other'), COUNT(*) FROM nodes n {where} GROUP BY COALESCE(n.act_tag, 'other') ORDER BY COUNT(*) DESC",
            params,
        ).fetchall()
    )
    rows = db.execute(
        f"""SELECT n.object_id, n.guid, n.name, n.kind, n.act_tag, n.file, n.attrs_json,
                   (SELECT COUNT(*) FROM nodes x WHERE x.dialog_guid = n.guid AND x.deleted = 0) AS dialog_nodes,
                   (SELECT COUNT(*) FROM dialog_entries e WHERE e.dialog_guid = n.guid) AS entries_count,
                   (SELECT COALESCE(t.ru, t.en, t.embedded) FROM texts t WHERE t.object_id = n.object_id AND t.field IN ('Title','Name') LIMIT 1) AS title
            FROM nodes n {where}
            ORDER BY n.act_tag, n.name, n.object_id
            LIMIT ? OFFSET ?""",
        (*params, limit, offset),
    ).fetchall()

    items = []
    for r in rows:
        attrs = json.loads(r["attrs_json"]) if r["attrs_json"] else {}
        item = {
            "guid": r["guid"],
            "name": r["name"],
            "kind": r["kind"],
            "act": r["act_tag"],
        }
        if r["title"]:
            item["title"] = clip_text(r["title"], 120)
        if r["kind"] == "BlueprintDialog":
            item["dialogType"] = attrs.get("dialogType", "Common")
            item["nodes"] = r["dialog_nodes"]
            item["entries"] = r["entries_count"]
        elif r["kind"] == "BlueprintQuest":
            if attrs.get("questGroup"):
                item["group"] = attrs["questGroup"]
            if "lastChapter" in attrs:
                item["lastChapter"] = attrs["lastChapter"]
        items.append(item)

    remaining = max(0, total - (offset + len(items)))
    return {
        "game": meta["game"],
        "revision": meta["revision"],
        "partial": meta["partial"],
        "sourceNote": "static_dump_only",
        "action": "catalog",
        "total": total,
        "by_act": by_act,
        "items": items,
        "remaining": remaining,
        "truncated": remaining > 0,
        "next_cursor": f"{token}:{offset + len(items)}" if remaining > 0 else None,
    }


def query_dialog(
    db: sqlite3.Connection,
    meta: dict,
    term: str,
    *,
    root_node: str | None = None,
    depth: int = 8,
    detail: str = "standard",
    lang: str = "both",
    limit: int = 60,
    cursor: str | None = None,
    revision: str | None = None,
    save_id: str | None = None,
    repo_root: Path | None = None,
) -> dict:
    check_revision(meta, revision)
    if detail not in ("skeleton", "standard", "full"):
        raise ValueError("invalid detail")
    if lang not in ("ru", "en", "both"):
        raise ValueError("invalid lang")
    if not 1 <= depth <= 25 or not 1 <= limit <= 500:
        raise ValueError("invalid depth or limit")

    save_state = sas.load_save_state(meta["game"], save_id, repo_root) if save_id and repo_root else None

    dlg_guid, dlg_node = resolve_guid_or_name(db, term, "BlueprintDialog")
    if not dlg_node:
        raise ValueError(f"not found: {term}")

    start_oid = dlg_node["object_id"]
    if root_node:
        _, rn = resolve_guid_or_name(db, root_node)
        if not rn:
            raise ValueError(f"not found: {root_node}")
        start_oid = rn["object_id"]

    scope = [meta["game"], meta["revision"], "dialog", dlg_guid, start_oid, depth, detail, lang, save_id.lower() if save_id else None]
    token = make_cursor_token(scope)
    offset = parse_cursor(token, cursor)

    # Deterministic BFS over flow_edges up to depth
    ordered_oids = []
    seen_depth = {start_oid: 0}
    queue = deque([(start_oid, 0)])
    edges_by_src: dict[int, list[dict]] = {}
    depth_truncated = False

    while queue:
        cur_oid, cur_d = queue.popleft()
        ordered_oids.append(cur_oid)
        frows = db.execute(
            """SELECT edge_id, dst_guid, dst_id, edge_kind, order_idx, strategy, status
               FROM flow_edges WHERE src_id = ?
               ORDER BY edge_kind, order_idx, edge_id""",
            (cur_oid,),
        ).fetchall()
        edges_by_src[cur_oid] = [dict(r) for r in frows]
        for fr in frows:
            dst_id = fr["dst_id"]
            if dst_id is None:
                continue
            if dst_id not in seen_depth:
                if cur_d < depth:
                    seen_depth[dst_id] = cur_d + 1
                    queue.append((dst_id, cur_d + 1))
                else:
                    depth_truncated = True

    total_reached = len(ordered_oids)
    # Assign deterministic short aliases across all reached nodes so edges stay valid across pages
    counters: dict[str, int] = {}
    oid_to_node = {}
    placeholders = ",".join("?" * len(ordered_oids))
    for r in db.execute(
        f"SELECT object_id, guid, name, kind, file, act_tag, deleted, attrs_json FROM nodes WHERE object_id IN ({placeholders})",
        ordered_oids,
    ).fetchall():
        oid_to_node[r["object_id"]] = dict(r)

    oid_to_alias: dict[int, str] = {}
    guid_to_alias: dict[str, str] = {}
    for oid in ordered_oids:
        nd = oid_to_node[oid]
        pref = ALIAS_PREFIX.get(nd["kind"], "N")
        counters[pref] = counters.get(pref, 0) + 1
        alias = f"{pref}{counters[pref]}"
        oid_to_alias[oid] = alias
        guid_to_alias.setdefault(nd["guid"], alias)

    page_oids = ordered_oids[offset : offset + limit]
    page_oid_set = set(page_oids)

    # Load conditions, actions, texts, speakers for page_oids in batches
    cond_by_oid: dict[int, list[dict]] = {}
    cond_raw_by_oid: dict[int, list[tuple[str, str]]] = {}
    act_by_oid: dict[int, list[dict]] = {}
    text_by_oid: dict[int, list[tuple]] = {}
    speaker_by_oid: dict[int, str] = {}
    target_names: dict[str, str] = {}

    if page_oids:
        p_ph = ",".join("?" * len(page_oids))
        for r in db.execute(
            f"SELECT owner_id, slot, operation, formula, has_unknown, ast_json FROM condition_trees WHERE owner_id IN ({p_ph}) ORDER BY tree_id",
            page_oids,
        ).fetchall():
            c_item = {"slot": r["slot"], "formula": r["formula"]}
            if r["has_unknown"]:
                c_item["unknown"] = True
            if detail == "full":
                c_item["op"] = r["operation"]
                c_item["ast"] = json.loads(r["ast_json"])
            cond_by_oid.setdefault(r["owner_id"], []).append(c_item)
            if save_state is not None:
                cond_raw_by_oid.setdefault(r["owner_id"], []).append((r["slot"], r["ast_json"]))

        if save_state is not None:
            for g, nm in db.execute(
                f"""SELECT DISTINCT n.guid, n.name FROM condition_atoms ca
                    JOIN nodes n ON n.guid = ca.target_guid AND n.deleted = 0
                    WHERE ca.owner_id IN ({p_ph}) AND ca.target_guid IS NOT NULL""",
                page_oids,
            ).fetchall():
                target_names[g] = nm

        for r in db.execute(
            f"SELECT owner_id, slot, summary, ast_json FROM action_trees WHERE owner_id IN ({p_ph}) ORDER BY tree_id",
            page_oids,
        ).fetchall():
            a_item = {"slot": r["slot"], "summary": r["summary"]}
            if detail == "full":
                a_item["ast"] = json.loads(r["ast_json"])
            act_by_oid.setdefault(r["owner_id"], []).append(a_item)

        if detail != "skeleton":
            for r in db.execute(
                f"SELECT object_id, field, ru, en, embedded FROM texts WHERE object_id IN ({p_ph}) ORDER BY field",
                page_oids,
            ).fetchall():
                text_by_oid.setdefault(r["object_id"], []).append((r["field"], r["ru"], r["en"], r["embedded"]))
            for r in db.execute(
                f"""SELECT se.src_id, COALESCE(u.name, substr(se.dst_guid, 1, 8)) AS sname
                    FROM struct_edges se
                    LEFT JOIN nodes u ON u.guid = se.dst_guid AND u.deleted = 0
                    WHERE se.src_id IN ({p_ph}) AND se.rel = 'speaker'""",
                page_oids,
            ).fetchall():
                speaker_by_oid[r["src_id"]] = r["sname"]

    # Build compact nodes list & aliases table (only for nodes referenced on this page)
    nodes_out = []
    edges_out = []
    aliases_out = {}

    for oid in page_oids:
        nd = oid_to_node[oid]
        alias = oid_to_alias[oid]
        aliases_out[alias] = nd["guid"]
        attrs = json.loads(nd["attrs_json"]) if nd["attrs_json"] else {}
        entry = {
            "id": alias,
            "guid": nd["guid"],
            "name": nd["name"],
            "kind": nd["kind"].removeprefix("Blueprint"),
            "depth": seen_depth[oid],
        }
        if nd["deleted"]:
            entry["deleted"] = True
        if oid in speaker_by_oid:
            entry["speaker"] = speaker_by_oid[oid]
        # Key compact flags always visible even in skeleton
        for k in ("dialogType", "showOnce", "showOnceCurrentDialog", "requireValidCue", "alignmentReq", "mythicReq", "alignmentShift", "statType", "dc", "hidden", "showCheck"):
            if k in attrs and attrs[k] not in (None, False):
                entry[k] = attrs[k]
        if detail == "full":
            entry["file"] = nd["file"]
            entry["attrs"] = attrs
        if oid in cond_by_oid:
            entry["conditions"] = cond_by_oid[oid]
        if oid in act_by_oid:
            entry["actions"] = act_by_oid[oid]
        tx = pick_texts(text_by_oid.get(oid, []), detail, lang)
        if tx:
            entry["text"] = tx
        if save_state is not None:
            entry["saveState"] = sas.evaluate_dialog_node(
                nd["kind"], nd["guid"], attrs, cond_raw_by_oid.get(oid, []), save_state, db, target_names
            )
        nodes_out.append(entry)

        for fr in edges_by_src.get(oid, []):
            dst_id = fr["dst_id"]
            to_ref = oid_to_alias.get(dst_id) if dst_id in oid_to_alias else fr["dst_guid"]
            if dst_id in oid_to_alias:
                aliases_out[oid_to_alias[dst_id]] = fr["dst_guid"]
            e_obj = {
                "from": alias,
                "to": to_ref,
                "kind": fr["edge_kind"],
                "order": fr["order_idx"],
            }
            if fr["strategy"]:
                e_obj["strategy"] = fr["strategy"]
            if fr["status"] != "resolved":
                e_obj["status"] = fr["status"]
            if dst_id is not None and dst_id not in page_oid_set:
                e_obj["outsidePage"] = True
            edges_out.append(e_obj)

    # Dialog entry points (only on first page to save tokens on follow-up pages)
    entries_out = []
    if offset == 0:
        for r in db.execute(
            """SELECT e.entry_kind, e.conditional, e.field_path, n.guid, n.name, n.kind, n.act_tag
               FROM dialog_entries e
               JOIN nodes n ON n.object_id = e.source_id
               WHERE e.dialog_guid = ?
               ORDER BY e.entry_kind, n.name, e.entry_id
               LIMIT 30""",
            (dlg_guid,),
        ).fetchall():
            entries_out.append({
                "kind": r["entry_kind"],
                "sourceGuid": r["guid"],
                "sourceName": r["name"],
                "sourceKind": r["kind"],
                "conditional": bool(r["conditional"]),
                "act": r["act_tag"],
            })

    remaining = max(0, total_reached - (offset + len(page_oids)))
    res = {
        "game": meta["game"],
        "revision": meta["revision"],
        "partial": meta["partial"],
        "sourceNote": "static_dump_only",
        "action": "dialog",
        "detail": detail,
        "dialog": {
            "guid": dlg_guid,
            "name": dlg_node["name"],
            "act": dlg_node["act_tag"],
            "file": dlg_node["file"],
            "dialogType": (json.loads(dlg_node["attrs_json"]) if dlg_node.get("attrs_json") else {}).get("dialogType", "Common"),
        },
        "entries": entries_out,
        "totalNodes": total_reached,
        "aliases": aliases_out,
        "nodes": nodes_out,
        "edges": edges_out,
        "remaining": remaining,
        "depthTruncated": depth_truncated,
        "truncated": remaining > 0 or depth_truncated,
        "next_cursor": f"{token}:{offset + len(page_oids)}" if remaining > 0 else None,
    }
    if save_state is not None:
        res["save"] = {
            "saveId": save_state["saveId"],
            "name": save_state["name"],
            "chapter": save_state["chapter"],
            "area": save_state["area"],
        }
    return res


def query_quest(
    db: sqlite3.Connection,
    meta: dict,
    term: str,
    *,
    detail: str = "standard",
    lang: str = "both",
    limit: int = 50,
    cursor: str | None = None,
    revision: str | None = None,
    save_id: str | None = None,
    repo_root: Path | None = None,
) -> dict:
    check_revision(meta, revision)
    if detail not in ("skeleton", "standard", "full"):
        raise ValueError("invalid detail")
    if lang not in ("ru", "en", "both"):
        raise ValueError("invalid lang")
    if not 1 <= limit <= 300:
        raise ValueError("invalid limit")

    save_state = sas.load_save_state(meta["game"], save_id, repo_root) if save_id and repo_root else None

    q_guid, q_node = resolve_guid_or_name(db, term, "BlueprintQuest")
    if not q_node:
        raise ValueError(f"not found: {term}")

    scope = [meta["game"], meta["revision"], "quest", q_guid, detail, lang, save_id.lower() if save_id else None]
    token = make_cursor_token(scope)
    offset = parse_cursor(token, cursor)

    # Objectives + addendums
    obj_rows = db.execute(
        """SELECT DISTINCT o.object_id, o.guid, o.name, o.kind, o.file, o.act_tag, se.order_idx, se.rel
           FROM struct_edges se
           JOIN nodes o ON o.guid = se.dst_guid AND o.deleted = 0
           WHERE se.src_id = ? AND se.rel = 'objective'
           UNION
           SELECT DISTINCT o.object_id, o.guid, o.name, o.kind, o.file, o.act_tag, 999 AS order_idx, 'quest_ref' AS rel
           FROM struct_edges se
           JOIN nodes o ON o.object_id = se.src_id AND o.deleted = 0
           WHERE se.dst_guid = ? AND se.rel = 'quest'
           ORDER BY order_idx, name""",
        (q_node["object_id"], q_guid),
    ).fetchall()
    seen_obj = set()
    objectives = []
    all_target_guids = [q_guid]
    for r in obj_rows:
        if r["guid"] in seen_obj:
            continue
        seen_obj.add(r["guid"])
        all_target_guids.append(r["guid"])
        obj_item = {"guid": r["guid"], "name": r["name"], "order": r["order_idx"]}
        if detail != "skeleton":
            trows = db.execute("SELECT field, ru, en, embedded FROM texts WHERE object_id=?", (r["object_id"],)).fetchall()
            tx = pick_texts([(t["field"], t["ru"], t["en"], t["embedded"]) for t in trows], detail, lang)
            if tx:
                obj_item["text"] = tx
        # Addendums of this objective
        adds = db.execute(
            """SELECT o.guid, o.name FROM struct_edges se
               JOIN nodes o ON o.guid = se.dst_guid AND o.deleted = 0
               WHERE se.src_id = ? AND se.rel = 'addendum' ORDER BY se.order_idx""",
            (r["object_id"],),
        ).fetchall()
        if adds:
            obj_item["addendums"] = [{"guid": a["guid"], "name": a["name"]} for a in adds]
            for a in adds:
                all_target_guids.append(a["guid"])
        objectives.append(obj_item)

    # Collect all state_impact touches across quest + its objectives + addendums
    t_ph = ",".join("?" * len(all_target_guids))
    touch_rows = db.execute(
        f"""SELECT state_guid, actor_guid, actor_name, actor_kind, dialog_guid, act_tag,
                   role, op_type, slot, conditional, negated, is_epilogue
            FROM state_impact
            WHERE state_guid IN ({t_ph}) AND role IN ('writer','reader')
            ORDER BY is_epilogue DESC, role, actor_name, impact_id""",
        all_target_guids,
    ).fetchall()

    # Related dialogs summary
    dlg_guids = sorted({r["dialog_guid"] for r in touch_rows if r["dialog_guid"]})
    related_dialogs = []
    if dlg_guids:
        d_ph = ",".join("?" * len(dlg_guids))
        for dr in db.execute(
            f"SELECT guid, name, act_tag, attrs_json FROM nodes WHERE guid IN ({d_ph}) AND kind='BlueprintDialog' ORDER BY act_tag, name",
            dlg_guids,
        ).fetchall():
            d_attrs = json.loads(dr["attrs_json"]) if dr["attrs_json"] else {}
            related_dialogs.append({
                "guid": dr["guid"],
                "name": dr["name"],
                "act": dr["act_tag"],
                "dialogType": d_attrs.get("dialogType", "Common"),
            })

    # Related etudes/flags touched by the same actors or dialog_guids
    related_states = []
    if dlg_guids:
        d_ph = ",".join("?" * len(dlg_guids))
        for sr in db.execute(
            f"""SELECT DISTINCT si.state_guid, COALESCE(n.name, substr(si.state_guid,1,8)) AS sname, si.state_kind
                FROM state_impact si
                LEFT JOIN nodes n ON n.guid = si.state_guid AND n.deleted = 0
                WHERE si.dialog_guid IN ({d_ph})
                  AND si.state_kind IN ('BlueprintEtude', 'BlueprintUnlockableFlag', 'BlueprintRomanceCounter')
                ORDER BY si.state_kind, sname LIMIT 40""",
            dlg_guids,
        ).fetchall():
            related_states.append({"guid": sr["state_guid"], "name": sr["sname"], "kind": sr["state_kind"]})

    # Paginate touch_rows
    total_touches = len(touch_rows)
    page_touches = [dict(r) for r in touch_rows[offset : offset + limit]]
    epilogues = [dict(r) for r in touch_rows if r["is_epilogue"]]
    remaining = max(0, total_touches - (offset + len(page_touches)))

    q_attrs = json.loads(q_node["attrs_json"]) if q_node.get("attrs_json") else {}
    q_info = {
        "guid": q_guid,
        "name": q_node["name"],
        "act": q_node["act_tag"],
        "file": q_node["file"],
        "group": q_attrs.get("questGroup"),
        "type": q_attrs.get("questType"),
        "lastChapter": q_attrs.get("lastChapter"),
    }
    if detail != "skeleton":
        qtrows = db.execute("SELECT field, ru, en, embedded FROM texts WHERE object_id=?", (q_node["object_id"],)).fetchall()
        qtx = pick_texts([(t["field"], t["ru"], t["en"], t["embedded"]) for t in qtrows], detail, lang)
        if qtx:
            q_info["text"] = qtx

    if save_state is not None:
        q_info["saveStatus"] = save_state["quests"].get(q_guid, "NotStarted")
        for obj in objectives:
            obj["saveStatus"] = save_state["objectives"].get(obj["guid"], "NotStarted")
            for add in obj.get("addendums") or []:
                add["saveStatus"] = save_state["objectives"].get(add["guid"], "NotStarted")
        for d_item in related_dialogs:
            d_item["seen"] = d_item["guid"] in save_state["dialogs"]
        for s_item in related_states:
            if s_item["kind"] == "BlueprintEtude":
                s_item["saveStatus"] = save_state["etudes"].get(s_item["guid"], "NotStarted")
            else:
                val = save_state["flags"].get(s_item["guid"])
                s_item["saveStatus"] = "Locked" if val is None else val

    res = {
        "game": meta["game"],
        "revision": meta["revision"],
        "partial": meta["partial"],
        "sourceNote": "static_dump_only",
        "action": "quest",
        "detail": detail,
        "quest": q_info,
        "objectives": objectives,
        "dialogs": related_dialogs,
        "states": related_states,
        "epilogues": epilogues[:20],
        "touchesTotal": total_touches,
        "touches": page_touches,
        "remaining": remaining,
        "truncated": remaining > 0,
        "next_cursor": f"{token}:{offset + len(page_touches)}" if remaining > 0 else None,
    }
    if save_state is not None:
        res["save"] = {
            "saveId": save_state["saveId"],
            "name": save_state["name"],
            "chapter": save_state["chapter"],
            "area": save_state["area"],
        }
    return res


def query_search(
    db: sqlite3.Connection,
    meta: dict,
    term: str,
    *,
    kind: str | None = None,
    act: str | None = None,
    lang: str = "both",
    limit: int = 20,
    cursor: str | None = None,
    revision: str | None = None,
) -> dict:
    check_revision(meta, revision)
    q = term.strip()
    if not q or len(q) > 256:
        raise ValueError("invalid query")
    if not 1 <= limit <= 100:
        raise ValueError("invalid limit")

    scope = [meta["game"], meta["revision"], "search", q, kind, act, lang]
    token = make_cursor_token(scope)
    offset = parse_cursor(token, cursor)

    filters = ["n.deleted = 0"]
    fparams = []
    if kind:
        kval = kind if kind.startswith("Blueprint") else f"Blueprint{kind}"
        filters.append("(n.kind = ? COLLATE NOCASE OR n.kind = ? COLLATE NOCASE)")
        fparams.extend([kind, kval])
    if act:
        filters.append("n.act_tag = ?")
        fparams.append(act.lower())
    fwhere = " AND ".join(filters)

    if GUID_RE.fullmatch(q):
        g = q.lower()
        total = db.execute(f"SELECT COUNT(*) FROM nodes n WHERE n.guid = ? AND {fwhere}", (g, *fparams)).fetchone()[0]
        rows = db.execute(
            f"SELECT n.object_id, n.guid, n.name, n.kind, n.act_tag, n.dialog_guid, n.file FROM nodes n WHERE n.guid = ? AND {fwhere} ORDER BY n.object_id LIMIT ? OFFSET ?",
            (g, *fparams, limit, offset),
        ).fetchall()
    else:
        # Combine FTS5 match (escaped phrase) + name substring fallback
        fts_phrase = '"' + q.replace('"', '""') + '"'
        try:
            total = db.execute(
                f"""SELECT COUNT(*) FROM nodes n
                    WHERE ({fwhere}) AND (
                        n.name LIKE ? COLLATE NOCASE
                        OR n.object_id IN (SELECT object_id FROM texts_fts WHERE texts_fts MATCH ?)
                    )""",
                (*fparams, f"%{q}%", fts_phrase),
            ).fetchone()[0]
            rows = db.execute(
                f"""SELECT n.object_id, n.guid, n.name, n.kind, n.act_tag, n.dialog_guid, n.file
                    FROM nodes n
                    WHERE ({fwhere}) AND (
                        n.name LIKE ? COLLATE NOCASE
                        OR n.object_id IN (SELECT object_id FROM texts_fts WHERE texts_fts MATCH ?)
                    )
                    ORDER BY CASE WHEN n.name = ? COLLATE NOCASE THEN 0 WHEN n.name LIKE ? COLLATE NOCASE THEN 1 ELSE 2 END,
                             n.object_id
                    LIMIT ? OFFSET ?""",
                (*fparams, f"%{q}%", fts_phrase, q, f"{q}%", limit, offset),
            ).fetchall()
        except sqlite3.OperationalError:
            total = db.execute(
                f"SELECT COUNT(*) FROM nodes n WHERE ({fwhere}) AND n.name LIKE ? COLLATE NOCASE",
                (*fparams, f"%{q}%"),
            ).fetchone()[0]
            rows = db.execute(
                f"SELECT n.object_id, n.guid, n.name, n.kind, n.act_tag, n.dialog_guid, n.file FROM nodes n WHERE ({fwhere}) AND n.name LIKE ? COLLATE NOCASE ORDER BY n.object_id LIMIT ? OFFSET ?",
                (*fparams, f"%{q}%", limit, offset),
            ).fetchall()

    items = []
    for r in rows:
        trows = db.execute("SELECT field, ru, en, embedded FROM texts WHERE object_id=?", (r["object_id"],)).fetchall()
        tx = pick_texts([(t["field"], t["ru"], t["en"], t["embedded"]) for t in trows], "standard", lang)
        item = {
            "guid": r["guid"],
            "name": r["name"],
            "kind": r["kind"],
            "act": r["act_tag"],
            "dialogGuid": r["dialog_guid"],
            "file": r["file"],
        }
        if tx:
            item["text"] = tx
        items.append(item)

    remaining = max(0, total - (offset + len(items)))
    return {
        "game": meta["game"],
        "revision": meta["revision"],
        "partial": meta["partial"],
        "sourceNote": "static_dump_only",
        "action": "search",
        "query": q,
        "total": total,
        "items": items,
        "remaining": remaining,
        "truncated": remaining > 0,
        "next_cursor": f"{token}:{offset + len(items)}" if remaining > 0 else None,
    }


def query_impact_paged(
    db: sqlite3.Connection,
    meta: dict,
    term: str,
    *,
    include_children: bool = True,
    limit: int = 50,
    cursor: str | None = None,
    revision: str | None = None,
) -> dict:
    check_revision(meta, revision)
    if not 1 <= limit <= 500:
        raise ValueError("invalid limit")
    state_guid, state_node = resolve_guid_or_name(db, term)

    scope = [meta["game"], meta["revision"], "impact", state_guid, include_children]
    token = make_cursor_token(scope)
    offset = parse_cursor(token, cursor)

    def fetch_rows(guid: str, role: str):
        out = []
        for r in db.execute(
            """SELECT actor_guid, actor_name, actor_kind, dialog_guid, act_tag, role, op_type,
                      slot, conditional, negated, detail_json, is_epilogue
               FROM state_impact WHERE state_guid=? AND role=?
               ORDER BY is_epilogue DESC, conditional ASC, actor_name, impact_id""",
            (guid, role),
        ).fetchall():
            item = dict(r, detail=json.loads(r["detail_json"]))
            item.pop("detail_json", None)
            out.append(item)
        return out

    writers_all = fetch_rows(state_guid, "writer")
    readers_all = fetch_rows(state_guid, "reader")
    lifecycle_all = fetch_rows(state_guid, "lifecycle")

    conflicting = []
    if state_node and state_node["kind"] == "BlueprintEtude":
        peer_rows = db.execute(
            """SELECT DISTINCT n2.guid AS etude_guid, n2.name AS etude_name, n2.act_tag, n2.file,
                               s1.dst_guid AS group_guid, COALESCE(g.name, substr(s1.dst_guid, 1, 8)) AS group_name
               FROM struct_edges s1
               JOIN struct_edges s2 ON s2.dst_guid = s1.dst_guid AND s2.rel = 'conflict_group' AND s2.src_id != s1.src_id
               JOIN nodes n2 ON n2.object_id = s2.src_id AND n2.deleted = 0
               LEFT JOIN nodes g ON g.guid = s1.dst_guid AND g.deleted = 0
               WHERE s1.src_id = ? AND s1.rel = 'conflict_group'
               ORDER BY group_name, etude_name""",
            (state_node["object_id"],),
        ).fetchall()
        conflicting = [dict(r) for r in peer_rows]

    objective_impacts = []
    if include_children and state_node and state_node["kind"] == "BlueprintQuest":
        obj_rows = db.execute(
            """SELECT DISTINCT o.object_id, o.guid, o.name
               FROM struct_edges se
               JOIN nodes o ON o.guid = se.dst_guid AND o.deleted = 0
               WHERE se.src_id = ? AND se.rel = 'objective'
               UNION
               SELECT DISTINCT o.object_id, o.guid, o.name
               FROM struct_edges se
               JOIN nodes o ON o.object_id = se.src_id AND o.deleted = 0
               WHERE se.dst_guid = ? AND se.rel = 'quest'""",
            (state_node["object_id"], state_guid),
        ).fetchall()
        for obj in obj_rows:
            for r in db.execute(
                """SELECT actor_guid, actor_name, actor_kind, dialog_guid, act_tag, role, op_type,
                          slot, conditional, negated, detail_json, is_epilogue
                   FROM state_impact WHERE state_guid=? AND role IN ('writer','reader')
                   ORDER BY is_epilogue DESC, role, actor_name, impact_id""",
                (obj["guid"],),
            ).fetchall():
                item = dict(r, via_guid=obj["guid"], via_name=obj["name"], detail=json.loads(r["detail_json"]))
                item.pop("detail_json", None)
                objective_impacts.append(item)

    epilogues_all = [x for x in (writers_all + readers_all + objective_impacts) if x.get("is_epilogue")]

    # Slice all buckets uniformly by [offset : offset + limit]
    max_len = max(
        len(writers_all), len(readers_all), len(lifecycle_all),
        len(conflicting), len(epilogues_all), len(objective_impacts),
    )
    remaining = max(0, max_len - (offset + limit))
    state_clean = None
    if state_node:
        state_clean = {k: state_node[k] for k in ("guid", "name", "kind", "file", "act_tag", "dialog_guid", "deleted") if k in state_node}
    return {
        "game": meta["game"],
        "revision": meta["revision"],
        "partial": meta["partial"],
        "sourceNote": "static_dump_only",
        "action": "impact",
        "state": state_clean or {"guid": state_guid, "name": state_guid[:8], "kind": "Unknown"},
        "counts": {
            "writers": len(writers_all),
            "conditional_writers": sum(1 for w in writers_all if w["conditional"]),
            "readers": len(readers_all),
            "lifecycle": len(lifecycle_all),
            "conflicting_etudes": len(conflicting),
            "epilogues": len(epilogues_all),
            "objective_impacts": len(objective_impacts),
        },
        "writers": writers_all[offset : offset + limit],
        "readers": readers_all[offset : offset + limit],
        "lifecycle": lifecycle_all[offset : offset + limit],
        "conflicting_etudes": conflicting[offset : offset + limit],
        "epilogues": epilogues_all[offset : offset + limit],
        "objective_impacts": objective_impacts[offset : offset + limit],
        "remaining": remaining,
        "truncated": remaining > 0,
        "next_cursor": f"{token}:{offset + limit}" if remaining > 0 else None,
    }


def query_reactivity_paged(
    db: sqlite3.Connection,
    meta: dict,
    *,
    category: str | None = None,
    subtype: str | None = None,
    act: str | None = None,
    dialog: str | None = None,
    limit: int = 50,
    cursor: str | None = None,
    revision: str | None = None,
) -> dict:
    check_revision(meta, revision)
    if not 1 <= limit <= 500:
        raise ValueError("invalid limit")
    dguid = None
    if dialog:
        dguid, _ = resolve_guid_or_name(db, dialog, "BlueprintDialog")

    scope = [meta["game"], meta["revision"], "reactivity", category, subtype, act, dguid]
    token = make_cursor_token(scope)
    offset = parse_cursor(token, cursor)

    clauses = []
    params = []
    if category:
        clauses.append("category = ?")
        params.append(category.lower())
    if subtype:
        clauses.append("(subtype LIKE ? COLLATE NOCASE OR COALESCE(target_name, '') LIKE ? COLLATE NOCASE)")
        pat = f"%{subtype.strip()}%"
        params.extend([pat, pat])
    if act:
        clauses.append("act_tag = ?")
        params.append(act.lower())
    if dguid:
        clauses.append("dialog_guid = ?")
        params.append(dguid)
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    total = db.execute(f"SELECT COUNT(*) FROM reactivity_index {where}", params).fetchone()[0]
    by_cat = dict(
        db.execute(
            f"SELECT category, COUNT(*) FROM reactivity_index {where} GROUP BY category ORDER BY COUNT(*) DESC",
            params,
        ).fetchall()
    )
    rows = db.execute(
        f"""SELECT owner_guid, owner_name, owner_kind, dialog_guid, act_tag,
                   category, subtype, target_guid, target_name, dc, detail_json
            FROM reactivity_index {where}
            ORDER BY category, subtype, owner_name, react_id
            LIMIT ? OFFSET ?""",
        (*params, limit, offset),
    ).fetchall()
    items = []
    for r in rows:
        item = dict(r, detail=json.loads(r["detail_json"]))
        item.pop("detail_json", None)
        items.append(item)
    remaining = max(0, total - (offset + len(items)))
    return {
        "game": meta["game"],
        "revision": meta["revision"],
        "partial": meta["partial"],
        "sourceNote": "static_dump_only",
        "action": "reactivity",
        "total": total,
        "by_category": by_cat,
        "items": items,
        "remaining": remaining,
        "truncated": remaining > 0,
        "next_cursor": f"{token}:{offset + len(items)}" if remaining > 0 else None,
    }


def query_hooks_paged(
    db: sqlite3.Connection,
    meta: dict,
    *,
    dialog: str | None = None,
    node: str | None = None,
    hook_kind: str | None = None,
    risk: str | None = None,
    act: str | None = None,
    limit: int = 50,
    cursor: str | None = None,
    revision: str | None = None,
) -> dict:
    check_revision(meta, revision)
    if not 1 <= limit <= 500:
        raise ValueError("invalid limit")
    dguid = None
    if dialog:
        dguid, _ = resolve_guid_or_name(db, dialog, "BlueprintDialog")

    scope = [meta["game"], meta["revision"], "hooks", dguid, node, hook_kind, risk, act]
    token = make_cursor_token(scope)
    offset = parse_cursor(token, cursor)

    clauses = []
    params = []
    if dguid:
        clauses.append("dialog_guid = ?")
        params.append(dguid)
    if node:
        if GUID_RE.fullmatch(node.strip()):
            clauses.append("node_guid = ?")
            params.append(node.strip().lower())
        else:
            clauses.append("node_name = ? COLLATE NOCASE")
            params.append(node.strip())
    if hook_kind:
        clauses.append("hook_kind = ?")
        params.append(hook_kind.lower())
    if risk:
        clauses.append("risk_level = ?")
        params.append(risk.lower())
    if act:
        clauses.append("act_tag = ?")
        params.append(act.lower())
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    total = db.execute(f"SELECT COUNT(*) FROM injection_hooks {where}", params).fetchone()[0]
    by_kind = dict(
        db.execute(
            f"SELECT hook_kind, COUNT(*) FROM injection_hooks {where} GROUP BY hook_kind ORDER BY COUNT(*) DESC",
            params,
        ).fetchall()
    )
    rows = db.execute(
        f"""SELECT node_guid, node_name, node_kind, dialog_guid, act_tag, hook_kind,
                   existing_count, show_once, strategy, incoming_refs, dependent_checks,
                   risk_level, notes
            FROM injection_hooks {where}
            ORDER BY CASE risk_level WHEN 'low' THEN 0 WHEN 'medium' THEN 1 ELSE 2 END,
                     existing_count DESC, node_name, hook_id
            LIMIT ? OFFSET ?""",
        (*params, limit, offset),
    ).fetchall()
    items = [dict(r) for r in rows]
    remaining = max(0, total - (offset + len(items)))
    return {
        "game": meta["game"],
        "revision": meta["revision"],
        "partial": meta["partial"],
        "sourceNote": "static_dump_only",
        "action": "hooks",
        "total": total,
        "by_kind": by_kind,
        "items": items,
        "remaining": remaining,
        "truncated": remaining > 0,
        "next_cursor": f"{token}:{offset + len(items)}" if remaining > 0 else None,
    }


def _mermaid_label(text: str) -> str:
    return text.replace('"', "'").replace("\n", " ").replace("[", "(").replace("]", ")")


def export_markdown(
    db: sqlite3.Connection,
    meta: dict,
    term: str,
    *,
    depth: int = 8,
    detail: str = "standard",
    lang: str = "ru",
    limit: int = 80,
) -> dict:
    guid, node = resolve_guid_or_name(db, term)
    if not node:
        raise ValueError(f"not found: {term}")
    lines = []
    if node["kind"] == "BlueprintQuest":
        q = query_quest(db, meta, guid, detail=detail, lang=lang, limit=limit)
        qi = q["quest"]
        lines.append(f"# Quest: {qi['name']} (`{qi['guid']}`)")
        lines.append("")
        lines.append(f"- **Game:** {q['game']} · **Act:** `{qi['act']}` · **Group:** `{qi.get('group') or '-'}` · **Revision:** `{q['revision'][:12]}`")
        lines.append("")
        lines.append("## Objectives")
        for idx, obj in enumerate(q["objectives"], 1):
            lines.append(f"{idx}. **{obj['name']}** (`{obj['guid']}`)")
        lines.append("")
        lines.append("## Macro Graph")
        lines.append("```mermaid")
        lines.append("flowchart LR")
        lines.append(f'    Q["{_mermaid_label(qi["name"])}"]')
        for idx, obj in enumerate(q["objectives"], 1):
            lines.append(f'    O{idx}["{_mermaid_label(obj["name"])}"]')
            lines.append(f"    Q --> O{idx}")
        for idx, dlg in enumerate(q["dialogs"][:25], 1):
            lines.append(f'    D{idx}["{_mermaid_label(dlg["name"])}"]')
            lines.append(f"    Q -.-> D{idx}")
        lines.append("```")
        if q["epilogues"]:
            lines.append("")
            lines.append(f"## Epilogues ({len(q['epilogues'])})")
            for ep in q["epilogues"][:15]:
                lines.append(f"- `{ep['actor_name']}` (`{ep['actor_guid']}`) · `{ep['op_type']}`")
        return {
            "game": q["game"],
            "revision": q["revision"],
            "partial": q["partial"],
            "action": "export-md",
            "targetKind": "BlueprintQuest",
            "guid": qi["guid"],
            "truncated": q["truncated"],
            "markdown": "\n".join(lines),
        }

    # Default: BlueprintDialog (or resolve parent dialog if a cue/answer was given)
    target_dialog = guid if node["kind"] == "BlueprintDialog" else node.get("dialog_guid")
    if not target_dialog:
        raise ValueError(f"target is neither BlueprintQuest nor part of a BlueprintDialog: {term}")
    root_arg = None if node["kind"] == "BlueprintDialog" else guid
    d = query_dialog(db, meta, target_dialog, root_node=root_arg, depth=depth, detail=detail, lang=lang, limit=limit)
    di = d["dialog"]
    lines.append(f"# Dialog: {di['name']} (`{di['guid']}`)")
    lines.append("")
    lines.append(f"- **Game:** {d['game']} · **Act:** `{di['act']}` · **Type:** `{di['dialogType']}` · **Nodes:** {len(d['nodes'])}/{d['totalNodes']} · **Revision:** `{d['revision'][:12]}`")
    if d["entries"]:
        ent = ", ".join(f"`{e['kind']}` ← {e['sourceName']}" for e in d["entries"][:8])
        lines.append(f"- **Entries:** {ent}")
    lines.append("")
    lines.append("```mermaid")
    lines.append("flowchart TD")
    for nd in d["nodes"]:
        lbl = f"{nd['id']} {nd['name']} ({nd['kind']})"
        if nd.get("dc") is not None and nd["kind"] == "Check":
            lbl += f" [{nd.get('statType')} DC {nd['dc']}]"
        if nd.get("mythicReq"):
            lbl += f" [Mythic:{nd['mythicReq']}]"
        if nd.get("alignmentReq"):
            lbl += f" [Align:{nd['alignmentReq']}]"
        if nd.get("text") and detail != "skeleton":
            first_field = next(iter(nd["text"].values()))
            snippet = first_field.get(lang) or first_field.get("ru") or first_field.get("en") or ""
            if snippet:
                lbl += ": " + clip_text(snippet, 55)
        lines.append(f'    {nd["id"]}["{_mermaid_label(lbl)}"]')
    for e in d["edges"]:
        to_id = e["to"]
        if GUID_RE.fullmatch(to_id):
            to_id = "EXT_" + to_id[:8]
            lines.append(f'    {to_id}["{e["to"][:8]}…"]')
        elbl = f"{e['kind']}#{e['order']}" + (f" ({e['strategy']})" if e.get("strategy") and e["strategy"] != "First" else "")
        lines.append(f'    {e["from"]} -->|"{_mermaid_label(elbl)}"| {to_id}')
    lines.append("```")
    # Compact notes on conditions & actions
    notes = []
    for nd in d["nodes"]:
        parts = []
        for c in nd.get("conditions") or []:
            parts.append(f"`{c['slot']}`: `{c['formula']}`")
        for a in nd.get("actions") or []:
            parts.append(f"`{a['slot']}`: `{a['summary']}`")
        if parts:
            notes.append(f"- **{nd['id']}** (`{nd['name']}`, `{nd['guid']}`): " + "; ".join(parts))
    if notes:
        lines.append("")
        lines.append("## Conditions & Actions")
        lines.extend(notes)
    if d["truncated"]:
        lines.append("")
        lines.append(f"> Truncated: remaining={d['remaining']}, depthTruncated={d['depthTruncated']}")
    return {
        "game": d["game"],
        "revision": d["revision"],
        "partial": d["partial"],
        "action": "export-md",
        "targetKind": "BlueprintDialog",
        "guid": di["guid"],
        "truncated": d["truncated"],
        "markdown": "\n".join(lines),
    }

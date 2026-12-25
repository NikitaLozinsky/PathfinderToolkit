"""Read-only local web server for Pathfinder Story Atlas (25.3.1).

Start with:
    py -3.13 -B src/Metadata/story_viewer.py
Or double-click `Pathfinder Story Atlas.pyw` in Windows Explorer.
"""
import argparse
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import sqlite3
import sys
import time
import webbrowser

import story_atlas as sa
import story_atlas_query as saq

UI_DIR = Path(__file__).resolve().with_name("story_atlas_ui")
STATIC_ASSETS = {
    "app.css": "text/css",
    "app.js": "application/javascript",
}

WOTR_ACT_ORDER = [
    ("c0", "Пролог", "Prologue"),
    ("c1", "Акт 1 · Кенабрес", "Act 1 · Kenabres"),
    ("c2", "Акт 2 · Поход на Дрезен", "Act 2 · March on Drezen"),
    ("c3", "Акт 3 · Дрезен", "Act 3 · Drezen"),
    ("c4", "Акт 4 · Алушинирра", "Act 4 · Alushinyrra"),
    ("c5", "Акт 5 · Возвращение", "Act 5 · Return"),
    ("c6", "Акт 6 · Рубеж", "Act 6 · Threshold"),
    ("companions", "Спутники", "Companions"),
    ("crusade", "Крестовый поход", "Crusade"),
    ("interchapters", "Межглавья", "Interchapters"),
    ("epilogues", "Эпилоги", "Epilogues"),
    ("dlc1", "DLC 1 · Неизбежные последствия", "DLC 1 · Inevitable Excess"),
    ("dlc2", "DLC 2 · Шаги по пеплу", "DLC 2 · Through the Ashes"),
    ("dlc3", "DLC 3 · Сокровище Полуночных островов", "DLC 3 · Treasure of the Midnight Isles"),
    ("dlc4", "DLC 4 · Последний саркориец", "DLC 4 · The Last Sarkorians"),
    ("dlc5", "DLC 5 · Властелин ничего", "DLC 5 · The Lord of Nothing"),
    ("dlc6", "DLC 6 · Танец масок", "DLC 6 · A Dance of Masks"),
    ("other", "Прочее и общие сцены", "Other & Shared"),
]

KM_ACT_LABELS = {
    "c0": ("Пролог", "Prologue"),
    "c1": ("Глава 1 · Украденные земли", "Chapter 1 · Stolen Land"),
    "c2": ("Глава 2 · Проклятие троллей", "Chapter 2 · Troll Trouble"),
    "c3": ("Глава 3 · Сезон цветения", "Chapter 3 · Season of Bloom"),
    "c4": ("Глава 4 · Исчезновение Варнхолда", "Chapter 4 · Varnhold Vanishing"),
    "c5": ("Глава 5 · Дважды рождённый", "Chapter 5 · Twice-Born Warlord"),
    "c6": ("Глава 6 · Война речных королей", "Chapter 6 · War of the River Kings"),
    "companions": ("Спутники", "Companions"),
    "kingdom": ("Королевство", "Kingdom"),
    "interchapters": ("Межглавья", "Interchapters"),
    "epilogues": ("Эпилоги", "Epilogues"),
    "dlc1": ("DLC 1 · Дикие земли", "DLC 1 · The Wildcards"),
    "dlc2": ("DLC 2 · Доля Варнхолда", "DLC 2 · Varnhold's Lot"),
    "dlc3": ("DLC 3 · Под украденными землями", "DLC 3 · Beneath the Stolen Lands"),
    "other": ("Основная кампания и прочее", "Main Campaign & Other"),
}

QUEST_GROUP_LABELS = {
    "Prologue": ("Пролог", "Prologue"),
    "Chapter01": ("Глава 1", "Chapter 1"),
    "Chapter02": ("Глава 2", "Chapter 2"),
    "Chapter021": ("Глава 2 · Тролли", "Chapter 2 · Troll Trouble"),
    "Chapter022": ("Глава 2 · Сезон цветения", "Chapter 2 · Season of Bloom"),
    "Chapter03": ("Глава 3", "Chapter 3"),
    "Chapter04": ("Глава 4", "Chapter 4"),
    "Chapter05": ("Глава 5", "Chapter 5"),
    "Chapter06": ("Глава 6", "Chapter 6"),
    "Chapter07": ("Глава 7 · Финал", "Chapter 7 · Finale"),
    "CompanionQuests": ("Квесты спутников", "Companion Quests"),
    "MythicQuests": ("Мифические квесты", "Mythic Quests"),
    "KingdomQuests": ("Квесты королевства / похода", "Kingdom / Crusade Quests"),
    "Errands": ("Поручения", "Errands"),
    "DLC2": ("DLC 2 · Доля Варнхолда", "DLC 2 · Varnhold's Lot"),
    "DLC3": ("DLC 3 · Подземелья", "DLC 3 · Beneath the Stolen Lands"),
    "DLC_ADanceOfMasks": ("DLC 6 · Танец масок", "DLC 6 · A Dance of Masks"),
    "DLC_StoryEnds": ("DLC · Сюжетные финалы", "DLC · Story Ends"),
    "Other": ("Прочие квесты", "Other Quests"),
}


def _open_ro(game: str):
    try:
        db, meta = sa.open_readonly(game)
    except ValueError as exc:
        if "index missing" in str(exc) or "incompatible" in str(exc):
            raise FileNotFoundError(str(exc)) from exc
        raise
    db.execute("PRAGMA query_only = ON")
    return db, meta


def _pick_title(rows: list, preferred_fields: tuple[str, ...] = ("Title", "DisplayName", "Name", "Text")) -> dict:
    by_field = {}
    for field, ru, en, emb in rows:
        if field not in by_field:
            by_field[field] = (ru or "", en or emb or "")
    for field in preferred_fields:
        if field in by_field:
            ru, en = by_field[field]
            if ru or en:
                return {"ru": ru, "en": en}
    for ru, en in by_field.values():
        if ru or en:
            return {"ru": ru, "en": en}
    return {"ru": "", "en": ""}


def _subgroup_from_file(game: str, rel_file: str, act_tag: str) -> str:
    parts = [p for p in rel_file.replace("\\", "/").split("/") if p]
    if game == "WOTR":
        # blueprints/World/Dialogs/c1/KenabresBurning/Dialog/Dialog.jbp -> KenabresBurning
        for marker in ("Dialogs", "Quests", "Etudes"):
            if marker in parts:
                idx = parts.index(marker)
                tail = parts[idx + 1 : -1]
                # Skip act folder if it matches act_tag
                if tail and tail[0].lower() in (act_tag.lower(), "companiondialogues", "common", "mythic"):
                    tail = tail[1:]
                if tail and tail[0].lower() == "companiondialogues":
                    tail = tail[1:]
                if tail:
                    return tail[0]
        return parts[-2] if len(parts) >= 2 else ""
    # KM: filenames are flat per class directory; group by prefix before '_'
    stem = parts[-1].split(".")[0] if parts else ""
    if "_" in stem:
        prefix = stem.split("_", 1)[0]
        if len(prefix) >= 3:
            return prefix
    return ""


def _game_status(game: str) -> dict:
    st = sa.status(game)
    state = st.get("state", "missing")
    build_cmd = f"py -3.13 -B src/Metadata/story_atlas.py {game} build"
    info = {
        "game": game,
        "state": state,
        "available": state in ("unchecked", "current", "stale"),
        "revision": st.get("revision"),
        "built_at": st.get("built_at"),
        "counts": st.get("counts") or {},
        "buildCommand": build_cmd,
    }
    if info["available"]:
        db, _meta = _open_ro(game)
        with closing(db):
            row = db.execute(
                """SELECT
                       SUM(CASE WHEN kind='BlueprintQuest' THEN 1 ELSE 0 END) AS quests,
                       SUM(CASE WHEN kind='BlueprintDialog' AND json_extract(attrs_json,'$.dialogType')='Book' THEN 1 ELSE 0 END) AS books,
                       SUM(CASE WHEN kind='BlueprintDialog' AND COALESCE(json_extract(attrs_json,'$.dialogType'),'Common')!='Book' THEN 1 ELSE 0 END) AS dialogs,
                       SUM(CASE WHEN kind='BlueprintEtude' THEN 1 ELSE 0 END) AS etudes,
                       SUM(CASE WHEN kind='BlueprintUnlockableFlag' THEN 1 ELSE 0 END) AS flags
                   FROM nodes WHERE deleted=0"""
            ).fetchone()
            info["summary"] = {k: int(row[k] or 0) for k in ("quests", "books", "dialogs", "etudes", "flags")}
            # Featured scenes for instant onboarding on the welcome screen
            if game == "WOTR":
                sample_quests = ("ArueshalaeQ3_WhatYouDreamOf_Quest", "C1_MainQuest", "Woljif_Q1_Thieflings", "CamelliaQ1_Quest")
                sample_dialogs = ("MeetCamelia", "Dialogue_Arueshalae_Main", "DLC1Travel_BookEvent")
            else:
                sample_quests = ("SeedsOfLife", "Quest_FirstSteps", "Chapter01_StagLord", "Linzi_Q1")
                sample_dialogs = ("OlegSvetlana_AfterBattleDialog", "BookEvent_Boasting")
            featured = {"quests": [], "dialogs": []}
            for qname in sample_quests:
                r = db.execute("SELECT object_id, guid, name, act_tag FROM nodes WHERE name=? AND kind='BlueprintQuest' AND deleted=0 LIMIT 1", (qname,)).fetchone()
                if r:
                    trows = db.execute("SELECT field, ru, en, embedded FROM texts WHERE object_id=?", (r["object_id"],)).fetchall()
                    featured["quests"].append({"guid": r["guid"], "name": r["name"], "act": r["act_tag"], "title": _pick_title(trows)})
            if len(featured["quests"]) < 4:
                existing = {x["guid"] for x in featured["quests"]}
                for r in db.execute(
                    """SELECT n.object_id, n.guid, n.name, n.act_tag, COUNT(si.impact_id) AS touches
                       FROM nodes n
                       LEFT JOIN state_impact si ON si.state_guid = n.guid
                       WHERE n.kind='BlueprintQuest' AND n.deleted=0
                       GROUP BY n.object_id
                       ORDER BY touches DESC, n.name LIMIT 6"""
                ).fetchall():
                    if r["guid"] not in existing and len(featured["quests"]) < 4:
                        trows = db.execute("SELECT field, ru, en, embedded FROM texts WHERE object_id=?", (r["object_id"],)).fetchall()
                        featured["quests"].append({"guid": r["guid"], "name": r["name"], "act": r["act_tag"], "title": _pick_title(trows)})
                        existing.add(r["guid"])
            for dname in sample_dialogs:
                r = db.execute("SELECT guid, name, act_tag, attrs_json FROM nodes WHERE name=? AND kind='BlueprintDialog' AND deleted=0 LIMIT 1", (dname,)).fetchone()
                if r:
                    attrs = json.loads(r["attrs_json"]) if r["attrs_json"] else {}
                    featured["dialogs"].append({"guid": r["guid"], "name": r["name"], "act": r["act_tag"], "dialogType": attrs.get("dialogType", "Common")})
            info["featured"] = featured
    return info


def query_tree(game: str) -> dict:
    db, meta = _open_ro(game)
    with closing(db):
        rows = db.execute(
            """SELECT COALESCE(act_tag, 'other') AS act,
                      SUM(CASE WHEN kind='BlueprintQuest' THEN 1 ELSE 0 END) AS quests,
                      SUM(CASE WHEN kind='BlueprintDialog' AND json_extract(attrs_json,'$.dialogType')='Book' THEN 1 ELSE 0 END) AS books,
                      SUM(CASE WHEN kind='BlueprintDialog' AND COALESCE(json_extract(attrs_json,'$.dialogType'),'Common')!='Book' THEN 1 ELSE 0 END) AS dialogs,
                      SUM(CASE WHEN kind='BlueprintEtude' THEN 1 ELSE 0 END) AS etudes
               FROM nodes WHERE deleted=0
               GROUP BY act"""
        ).fetchall()
        by_act = {r["act"]: dict(r) for r in rows}

        acts = []
        if game == "WOTR":
            seen = set()
            for code, ru, en in WOTR_ACT_ORDER:
                if code in by_act:
                    rec = by_act[code]
                    seen.add(code)
                    acts.append({
                        "id": code,
                        "mode": "act",
                        "label": {"ru": ru, "en": en},
                        "counts": {k: int(rec[k] or 0) for k in ("quests", "books", "dialogs", "etudes")},
                    })
            for code, rec in sorted(by_act.items()):
                if code not in seen:
                    acts.append({
                        "id": code,
                        "mode": "act",
                        "label": {"ru": code, "en": code},
                        "counts": {k: int(rec[k] or 0) for k in ("quests", "books", "dialogs", "etudes")},
                    })
        else:
            # Kingmaker: group quests by questGroup (so players see Chapter01..06, CompanionQuests, KingdomQuests, Errands),
            # plus act buckets for dialogs & book events.
            qgroups = db.execute(
                """SELECT COALESCE(json_extract(attrs_json,'$.questGroup'), 'Other') AS qg, COUNT(*) AS cnt
                   FROM nodes WHERE kind='BlueprintQuest' AND deleted=0
                   GROUP BY qg ORDER BY qg"""
            ).fetchall()
            km_order = ["Prologue", "Chapter01", "Chapter021", "Chapter022", "Chapter03", "Chapter04", "Chapter05", "Chapter06", "Chapter07",
                        "CompanionQuests", "KingdomQuests", "Errands", "DLC2", "DLC3", "Other"]
            qg_map = {r["qg"]: int(r["cnt"]) for r in qgroups}
            ordered_qgs = [g for g in km_order if g in qg_map] + sorted(g for g in qg_map if g not in km_order)
            for qg in ordered_qgs:
                ru, en = QUEST_GROUP_LABELS.get(qg, (qg, qg))
                acts.append({
                    "id": f"qgroup:{qg}",
                    "mode": "questGroup",
                    "label": {"ru": f"Квесты · {ru}", "en": f"Quests · {en}"},
                    "counts": {"quests": qg_map[qg], "books": 0, "dialogs": 0, "etudes": 0},
                })
            for code in ("c0", "c1", "c2", "c3", "c4", "c5", "c6", "companions", "kingdom", "interchapters", "epilogues", "dlc1", "dlc2", "dlc3", "other"):
                if code in by_act:
                    rec = by_act[code]
                    # Skip empty acts if quests are already shown by questGroup
                    if int(rec["books"] or 0) + int(rec["dialogs"] or 0) + int(rec["quests"] or 0) == 0:
                        continue
                    ru, en = KM_ACT_LABELS.get(code, (code, code))
                    acts.append({
                        "id": code,
                        "mode": "act",
                        "label": {"ru": ru, "en": en},
                        "counts": {k: int(rec[k] or 0) for k in ("quests", "books", "dialogs", "etudes")},
                    })

        return {"game": game, "revision": meta["revision"], "acts": acts}


def query_act_items(game: str, act: str, category: str, limit: int = 400) -> dict:
    if category not in ("quest", "book", "dialog", "etude"):
        raise ValueError("invalid category")
    limit = max(1, min(int(limit), 1000))
    db, meta = _open_ro(game)
    with closing(db):
        where = ["n.deleted = 0"]
        params: list = []

        if act.startswith("qgroup:"):
            qg = act[7:]
            where.append("n.kind = 'BlueprintQuest'")
            if qg == "Other":
                where.append("json_extract(n.attrs_json, '$.questGroup') IS NULL")
            else:
                where.append("json_extract(n.attrs_json, '$.questGroup') = ?")
                params.append(qg)
        else:
            where.append("COALESCE(n.act_tag, 'other') = ?")
            params.append(act)
            if category == "quest":
                where.append("n.kind = 'BlueprintQuest'")
            elif category == "book":
                where.append("n.kind = 'BlueprintDialog' AND json_extract(n.attrs_json, '$.dialogType') = 'Book'")
            elif category == "dialog":
                where.append("n.kind = 'BlueprintDialog' AND COALESCE(json_extract(n.attrs_json, '$.dialogType'), 'Common') != 'Book'")
            elif category == "etude":
                where.append("n.kind = 'BlueprintEtude'")

        sql = f"""SELECT n.object_id, n.guid, n.name, n.kind, n.file, n.act_tag, n.attrs_json
                  FROM nodes n
                  WHERE {' AND '.join(where)}
                  ORDER BY n.name COLLATE NOCASE
                  LIMIT ?"""
        rows = db.execute(sql, (*params, limit)).fetchall()
        total = db.execute(f"SELECT COUNT(*) FROM nodes n WHERE {' AND '.join(where)}", params).fetchone()[0]

        oids = [r["object_id"] for r in rows]
        texts_by_oid: dict[int, list] = {}
        if oids:
            ph = ",".join("?" * len(oids))
            for t in db.execute(f"SELECT object_id, field, ru, en, embedded FROM texts WHERE object_id IN ({ph})", oids).fetchall():
                texts_by_oid.setdefault(t["object_id"], []).append((t["field"], t["ru"], t["en"], t["embedded"]))

        items = []
        for r in rows:
            attrs = json.loads(r["attrs_json"]) if r["attrs_json"] else {}
            title = _pick_title(texts_by_oid.get(r["object_id"], []))
            item = {
                "guid": r["guid"],
                "name": r["name"],
                "kind": r["kind"],
                "act": r["act_tag"] or "other",
                "subgroup": _subgroup_from_file(game, r["file"], r["act_tag"] or "other"),
                "title": title,
            }
            if category == "quest":
                item["questGroup"] = attrs.get("questGroup")
                item["questType"] = attrs.get("questType")
            elif category in ("book", "dialog"):
                item["dialogType"] = attrs.get("dialogType", "Common")
            items.append(item)

        return {
            "game": game,
            "revision": meta["revision"],
            "act": act,
            "category": category,
            "total": int(total),
            "truncated": len(items) < int(total),
            "items": items,
        }


def query_quest_map(game: str, term: str) -> dict:
    """Build enriched macro-map data for a quest: description, ordered objectives/addendums,
    participating dialogs/actors, touched etudes/flags, dependent quests, epilogues and graph edges."""
    db, meta = _open_ro(game)
    with closing(db):
        base = saq.query_quest(db, meta, term, detail="full", lang="both", limit=250)
        q_guid = base["quest"]["guid"]

        # Enrich addendums with RU/EN texts
        add_guids = []
        for obj in base["objectives"]:
            for add in obj.get("addendums") or []:
                add_guids.append(add["guid"])
        if add_guids:
            ph = ",".join("?" * len(add_guids))
            add_texts: dict[str, dict] = {}
            for r in db.execute(
                f"""SELECT n.guid, t.field, t.ru, t.en, t.embedded
                    FROM nodes n LEFT JOIN texts t ON t.object_id = n.object_id
                    WHERE n.guid IN ({ph}) AND n.deleted = 0""",
                add_guids,
            ).fetchall():
                if r["field"]:
                    add_texts.setdefault(r["guid"], []).append((r["field"], r["ru"], r["en"], r["embedded"]))
            for obj in base["objectives"]:
                for add in obj.get("addendums") or []:
                    rows_t = add_texts.get(add["guid"], [])
                    if rows_t:
                        add["text"] = saq.pick_texts(rows_t, "full", "both")

        # Summarize actors (dialogs & non-dialog blueprints) touching quest/objectives
        obj_by_guid = {q_guid: {"guid": q_guid, "name": base["quest"]["name"], "kind": "quest"}}
        for obj in base["objectives"]:
            obj_by_guid[obj["guid"]] = {"guid": obj["guid"], "name": obj["name"], "kind": "objective"}
            for add in obj.get("addendums") or []:
                obj_by_guid[add["guid"]] = {"guid": add["guid"], "name": add["name"], "kind": "addendum"}

        dlg_by_guid = {d["guid"]: dict(d, roles=set(), ops=set(), targets=set()) for d in base["dialogs"]}
        other_sources: dict[str, dict] = {}
        edges = []
        seen_edges = set()

        def add_edge(from_col: str, from_id: str, to_col: str, to_id: str, rel: str, label: str):
            key = (from_col, from_id, to_col, to_id, rel)
            if key not in seen_edges:
                seen_edges.add(key)
                edges.append({"fromCol": from_col, "fromId": from_id, "toCol": to_col, "toId": to_id, "rel": rel, "label": label})

        obj_touches: dict[str, list] = {}
        for t in base["touches"]:
            sg = t["state_guid"]
            dg = t.get("dialog_guid")
            is_ep = bool(t.get("is_epilogue"))
            role = t["role"]
            op = t["op_type"]
            obj_touches.setdefault(sg, []).append({
                "actorGuid": t["actor_guid"],
                "actorName": t["actor_name"],
                "actorKind": t["actor_kind"],
                "dialogGuid": dg,
                "dialogName": dlg_by_guid[dg]["name"] if dg in dlg_by_guid else None,
                "role": role,
                "op": op,
                "conditional": bool(t.get("conditional")),
                "negated": bool(t.get("negated")),
                "isEpilogue": is_ep,
            })
            if is_ep:
                ep_id = dg or t["actor_guid"]
                add_edge("quest", sg, "downstream", ep_id, "epilogue", op)
                continue
            if dg and dg in dlg_by_guid:
                dlg_by_guid[dg]["roles"].add(role)
                dlg_by_guid[dg]["ops"].add(op)
                dlg_by_guid[dg]["targets"].add(sg)
                if role == "writer":
                    add_edge("sources", dg, "quest", sg, "write", op)
                else:
                    add_edge("sources", dg, "quest", sg, "read", op)
            else:
                ag = t["actor_guid"]
                if ag not in other_sources:
                    other_sources[ag] = {
                        "guid": ag,
                        "name": t["actor_name"],
                        "kind": t["actor_kind"],
                        "act": t.get("act_tag"),
                        "roles": set(),
                        "ops": set(),
                    }
                other_sources[ag]["roles"].add(role)
                other_sources[ag]["ops"].add(op)
                add_edge("sources", ag, "quest", sg, "write" if role == "writer" else "read", op)

        # Link participating dialogs -> touched etudes/flags (column 2/3)
        dlg_list = list(dlg_by_guid.keys())
        state_guids = [s["guid"] for s in base["states"][:24]]
        state_set = set(state_guids)
        if dlg_list and state_guids:
            d_ph = ",".join("?" * len(dlg_list))
            s_ph = ",".join("?" * len(state_guids))
            for r in db.execute(
                f"""SELECT DISTINCT dialog_guid, state_guid, role, op_type
                    FROM state_impact
                    WHERE dialog_guid IN ({d_ph}) AND state_guid IN ({s_ph})
                    LIMIT 120""",
                (*dlg_list, *state_guids),
            ).fetchall():
                add_edge("quest", q_guid, "states", r["state_guid"], r["role"], r["op_type"])

        # Find downstream dependent quests (other quests whose dialogs read this quest/objectives or share its states)
        downstream_quests = []
        dq_seen = {q_guid}
        if dlg_list:
            d_ph = ",".join("?" * len(dlg_list))
            for r in db.execute(
                f"""SELECT DISTINCT q.guid, q.name, q.act_tag, q.object_id
                    FROM state_impact si
                    JOIN nodes q ON q.guid = si.state_guid AND q.kind = 'BlueprintQuest' AND q.deleted = 0
                    WHERE si.dialog_guid IN ({d_ph}) AND q.guid != ?
                    ORDER BY q.name LIMIT 12""",
                (*dlg_list, q_guid),
            ).fetchall():
                if r["guid"] not in dq_seen:
                    dq_seen.add(r["guid"])
                    trows = db.execute("SELECT field, ru, en, embedded FROM texts WHERE object_id=?", (r["object_id"],)).fetchall()
                    downstream_quests.append({
                        "guid": r["guid"],
                        "name": r["name"],
                        "act": r["act_tag"],
                        "kind": "quest",
                        "title": _pick_title(trows),
                    })
                    add_edge("quest", q_guid, "downstream", r["guid"], "quest_link", "shared dialog")

        if state_guids and len(downstream_quests) < 12:
            s_ph = ",".join("?" * len(state_guids[:12]))
            for r in db.execute(
                f"""SELECT DISTINCT q.guid, q.name, q.act_tag, q.object_id, s1.state_guid AS via_state
                    FROM state_impact s1
                    JOIN state_impact s2 ON s2.dialog_guid = s1.dialog_guid AND s2.state_kind = 'BlueprintQuest'
                    JOIN nodes q ON q.guid = s2.state_guid AND q.kind = 'BlueprintQuest' AND q.deleted = 0
                    WHERE s1.state_guid IN ({s_ph}) AND s1.role = 'reader' AND q.guid != ?
                    ORDER BY q.name LIMIT 12""",
                (*state_guids[:12], q_guid),
            ).fetchall():
                if r["guid"] not in dq_seen and len(downstream_quests) < 12:
                    dq_seen.add(r["guid"])
                    trows = db.execute("SELECT field, ru, en, embedded FROM texts WHERE object_id=?", (r["object_id"],)).fetchall()
                    downstream_quests.append({
                        "guid": r["guid"],
                        "name": r["name"],
                        "act": r["act_tag"],
                        "kind": "quest",
                        "title": _pick_title(trows),
                    })
                    if r["via_state"] in state_set:
                        add_edge("states", r["via_state"], "downstream", r["guid"], "state_to_quest", "reads state")

        # Group epilogues by dialog/actor
        ep_nodes = {}
        for ep in base["epilogues"]:
            key = ep.get("dialog_guid") or ep["actor_guid"]
            if key not in ep_nodes:
                ep_nodes[key] = {
                    "guid": key,
                    "name": ep["actor_name"],
                    "dialogGuid": ep.get("dialog_guid"),
                    "kind": "epilogue",
                    "op": ep["op_type"],
                }

        # Serialize sources cleanly
        sources_dialogs = []
        for d in dlg_by_guid.values():
            sources_dialogs.append({
                "guid": d["guid"],
                "name": d["name"],
                "act": d["act"],
                "dialogType": d["dialogType"],
                "kind": "dialog",
                "roles": sorted(d["roles"]),
                "ops": sorted(d["ops"]),
            })
        sources_other = []
        for s in sorted(other_sources.values(), key=lambda x: x["name"].lower())[:16]:
            sources_other.append({
                "guid": s["guid"],
                "name": s["name"],
                "kind": s["kind"],
                "act": s["act"],
                "roles": sorted(s["roles"]),
                "ops": sorted(s["ops"]),
            })

        # Attach touches summary to each objective
        for obj in base["objectives"]:
            obj["touches"] = obj_touches.get(obj["guid"], [])[:25]
            for add in obj.get("addendums") or []:
                add["touches"] = obj_touches.get(add["guid"], [])[:10]
        base["quest"]["touches"] = obj_touches.get(q_guid, [])[:25]

        base["macroMap"] = {
            "sources": sources_dialogs + sources_other,
            "states": base["states"][:24],
            "downstream": list(ep_nodes.values()) + downstream_quests,
            "edges": edges[:200],
        }
        return base


def dispatch(args: dict) -> dict:
    action = args.get("action")
    if action == "status":
        return {"games": {"WOTR": _game_status("WOTR"), "KM": _game_status("KM")}}

    game = args.get("game")
    if game not in ("WOTR", "KM"):
        raise ValueError("invalid game")

    if action == "tree":
        return query_tree(game)
    if action == "act_items":
        return query_act_items(game, str(args.get("act") or "other"), str(args.get("category") or "quest"), int(args.get("limit") or 400))
    if action == "search":
        q = str(args.get("query") or "").strip()
        if not q:
            raise ValueError("empty query")
        return sa.query_search(
            game, q,
            kind=args.get("kind") or None,
            act=args.get("act") or None,
            lang=args.get("lang") or "both",
            limit=max(1, min(int(args.get("limit") or 30), 100)),
            cursor=args.get("cursor") or None,
            revision=args.get("revision") or None,
        )
    if action == "quest_map":
        return query_quest_map(game, str(args.get("guid") or "").strip())
    if action == "dialog":
        return sa.query_dialog(
            game,
            str(args.get("guid") or "").strip(),
            root_node=args.get("rootNode") or None,
            depth=max(1, min(int(args.get("depth") or 10), 25)),
            detail=args.get("detail") or "standard",
            lang=args.get("lang") or "both",
            limit=max(1, min(int(args.get("limit") or 80), 300)),
            cursor=args.get("cursor") or None,
            revision=args.get("revision") or None,
        )
    if action == "impact":
        return sa.query_impact(
            game,
            str(args.get("guid") or "").strip(),
            limit=max(1, min(int(args.get("limit") or 40), 200)),
            cursor=args.get("cursor") or None,
            revision=args.get("revision") or None,
        )
    if action == "reactivity":
        return sa.query_reactivity(
            game,
            category=args.get("category") or None,
            subtype=args.get("subtype") or None,
            act=args.get("act") or None,
            limit=max(1, min(int(args.get("limit") or 40), 200)),
            cursor=args.get("cursor") or None,
            revision=args.get("revision") or None,
        )
    if action == "hooks":
        return sa.query_hooks(
            game,
            dialog=args.get("dialog") or None,
            act=args.get("act") or None,
            risk=args.get("risk") or None,
            limit=max(1, min(int(args.get("limit") or 40), 200)),
            cursor=args.get("cursor") or None,
            revision=args.get("revision") or None,
        )
    raise ValueError(f"unknown action: {action}")


class StoryAtlasHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # Do not leak private session URL to logs.

    def _send_bytes(self, body: bytes, mime: str, status_code: int = 200):
        self.send_response(status_code)
        self.send_header("Content-Type", f"{mime}; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; connect-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; frame-ancestors 'none'",
        )
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _valid_host(self) -> bool:
        return self.headers.get("Host") == self.server.host

    def do_GET(self):
        if not self._valid_host():
            return self.send_error(404)
        base = self.server.route
        if self.path == base:
            self.send_response(302)
            self.send_header("Location", base + "/")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            return
        if self.path == base + "/":
            self.server.deadline = time.monotonic() + 90
            return self._send_bytes((UI_DIR / "index.html").read_bytes(), "text/html")
        prefix = base + "/assets/"
        if self.path.startswith(prefix):
            name = self.path[len(prefix):]
            if name in STATIC_ASSETS:
                return self._send_bytes((UI_DIR / name).read_bytes(), STATIC_ASSETS[name])
        return self.send_error(404)

    def do_POST(self):
        if not self._valid_host() or self.path != self.server.route + "/api":
            return self.send_error(404)
        if self.headers.get("Origin") != "http://" + self.server.host:
            return self.send_error(403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 16384:
                return self.send_error(400)
            args = json.loads(self.rfile.read(size).decode("utf-8"))
            act = args.get("action")
            if act == "quit":
                self._send_bytes(b"{}", "application/json")
                self.server.deadline = 0
                return
            if act in ("ping", "leave"):
                self.server.deadline = time.monotonic() + (90 if act == "ping" else 4)
                result = {"ok": True}
            else:
                self.server.deadline = time.monotonic() + 90
                result = {"ok": True, "data": dispatch(args)}
        except FileNotFoundError as exc:
            result = {"ok": False, "error": "index_unavailable", "message": str(exc)}
        except (sqlite3.Error, ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
            msg = str(exc)
            code = "stale" if msg == "stale revision" else ("not_found" if msg.startswith("not found:") else "error")
            result = {"ok": False, "error": code, "message": msg}
        try:
            self._send_bytes(json.dumps(result, ensure_ascii=False).encode("utf-8"), "application/json")
        except (ConnectionError, TimeoutError):
            pass


def create_server(port: int = 0) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", port), StoryAtlasHandler)
    server.host = f"127.0.0.1:{server.server_port}"
    server.route = "/" + secrets.token_urlsafe(24)
    server.timeout = 0.5
    server.deadline = time.monotonic() + 90
    return server


def main(argv=None):
    parser = argparse.ArgumentParser(description="Pathfinder Story Atlas local web viewer")
    parser.add_argument("--port", type=int, default=0, help="Localhost port (0 = random ephemeral port)")
    parser.add_argument("--no-open", action="store_true", help="Do not auto-open the system browser")
    opts = parser.parse_args(argv)

    with create_server(opts.port) as server:
        url = f"http://{server.host}{server.route}/"
        if sys.stdout is not None:
            print(url, flush=True)
        if not opts.no_open:
            if not webbrowser.open(url) and sys.stdout is None:
                raise OSError("Проверьте, назначен ли браузер по умолчанию.")
        while time.monotonic() < server.deadline:
            server.handle_request()


if __name__ == "__main__":
    main()

"""Read-only local web server for Pathfinder Story Atlas (25.3.1).

Start with:
    py -3.13 -B src/Metadata/story_viewer.py
Or double-click `Pathfinder Story Atlas.pyw` in Windows Explorer.
"""
import argparse
from collections import deque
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
import ui_language

UI_DIR = Path(__file__).resolve().with_name("story_atlas_ui")
STATIC_ASSETS = {
    "app.css": "text/css",
    "language.js": "application/javascript",
    "save.js": "application/javascript",
    "save_overlay.js": "application/javascript",
    "graph.js": "application/javascript",
    "inspector.js": "application/javascript",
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
    if Path(__file__).suffix == ".pyc":
        build_cmd = f".\\pfkit.exe story_atlas {game} build"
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


def query_dialog_graph(game: str, term: str, root_node: str | None = None, max_nodes: int = 1000) -> dict:
    """Return full interactive dialog graph (up to max_nodes) for the visual canvas (25.3.2)."""
    max_nodes = max(10, min(int(max_nodes), 1500))
    db, meta = _open_ro(game)
    with closing(db):
        dlg_guid, dlg_node = saq.resolve_guid_or_name(db, term, "BlueprintDialog")
        if not dlg_node:
            raise ValueError(f"not found: {term}")

        start_oid = dlg_node["object_id"]
        focus_info = None
        if root_node:
            _, rn = saq.resolve_guid_or_name(db, root_node)
            if not rn:
                raise ValueError(f"not found: {root_node}")
            start_oid = rn["object_id"]
            focus_info = {"guid": rn["guid"], "name": rn["name"], "kind": rn["kind"].removeprefix("Blueprint")}

        # Deterministic BFS collecting all reachable nodes up to max_nodes
        ordered_oids = []
        seen_depth = {start_oid: 0}
        queue = deque([(start_oid, 0)])
        edges_by_src: dict[int, list[dict]] = {}
        truncated = False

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
                if dst_id is None or dst_id in seen_depth:
                    continue
                if len(seen_depth) >= max_nodes:
                    truncated = True
                    continue
                seen_depth[dst_id] = cur_d + 1
                queue.append((dst_id, cur_d + 1))

        # Batch fetch node details, texts, speakers, conditions, actions
        oid_to_node = {}
        ph = ",".join("?" * len(ordered_oids))
        for r in db.execute(
            f"SELECT object_id, guid, name, kind, file, act_tag, deleted, attrs_json FROM nodes WHERE object_id IN ({ph})",
            ordered_oids,
        ).fetchall():
            oid_to_node[r["object_id"]] = dict(r)

        counters: dict[str, int] = {}
        oid_to_alias: dict[int, str] = {}
        for oid in ordered_oids:
            nd = oid_to_node[oid]
            pref = saq.ALIAS_PREFIX.get(nd["kind"], "N")
            counters[pref] = counters.get(pref, 0) + 1
            oid_to_alias[oid] = f"{pref}{counters[pref]}"

        cond_by_oid: dict[int, list[dict]] = {}
        for r in db.execute(
            f"SELECT owner_id, slot, operation, formula, has_unknown, ast_json FROM condition_trees WHERE owner_id IN ({ph}) ORDER BY tree_id",
            ordered_oids,
        ).fetchall():
            item = {"slot": r["slot"], "op": r["operation"], "formula": r["formula"], "ast": json.loads(r["ast_json"])}
            if r["has_unknown"]:
                item["unknown"] = True
            cond_by_oid.setdefault(r["owner_id"], []).append(item)

        act_by_oid: dict[int, list[dict]] = {}
        for r in db.execute(
            f"SELECT owner_id, slot, summary, ast_json FROM action_trees WHERE owner_id IN ({ph}) ORDER BY tree_id",
            ordered_oids,
        ).fetchall():
            act_by_oid.setdefault(r["owner_id"], []).append({
                "slot": r["slot"],
                "summary": r["summary"],
                "ast": json.loads(r["ast_json"]),
            })

        # Resolve target GUID names/kinds for clickable condition & action trees
        ref_guids = set()
        for r in db.execute(f"SELECT DISTINCT target_guid FROM condition_atoms WHERE owner_id IN ({ph}) AND target_guid IS NOT NULL", ordered_oids).fetchall():
            ref_guids.add(r[0])
        for r in db.execute(f"SELECT DISTINCT target_guid FROM action_atoms WHERE owner_id IN ({ph}) AND target_guid IS NOT NULL", ordered_oids).fetchall():
            ref_guids.add(r[0])
        ref_names: dict[str, dict] = {}
        if ref_guids:
            r_list = sorted(ref_guids)
            r_ph = ",".join("?" * len(r_list))
            for r in db.execute(
                f"SELECT guid, name, kind, dialog_guid FROM nodes WHERE guid IN ({r_ph}) AND deleted=0",
                r_list,
            ).fetchall():
                ref_names[r["guid"]] = {"name": r["name"], "kind": r["kind"], "dialogGuid": r["dialog_guid"]}

        # Dialog-scoped reactivity & injection hooks for canvas overlays (25.3.3)
        reactivity_rows = [
            {
                "ownerGuid": r["owner_guid"],
                "ownerName": r["owner_name"],
                "category": r["category"],
                "subtype": r["subtype"],
                "targetGuid": r["target_guid"],
                "targetName": r["target_name"],
                "dc": r["dc"],
            }
            for r in db.execute(
                """SELECT owner_guid, owner_name, category, subtype, target_guid, target_name, dc
                   FROM reactivity_index WHERE dialog_guid = ?
                   ORDER BY category, owner_name""",
                (dlg_guid,),
            ).fetchall()
        ]
        hook_rows = [
            {
                "nodeGuid": r["node_guid"],
                "nodeName": r["node_name"],
                "nodeKind": r["node_kind"],
                "hookKind": r["hook_kind"],
                "existingCount": r["existing_count"],
                "showOnce": bool(r["show_once"]),
                "strategy": r["strategy"],
                "incomingRefs": r["incoming_refs"],
                "dependentChecks": r["dependent_checks"],
                "risk": r["risk_level"],
                "notes": r["notes"],
            }
            for r in db.execute(
                """SELECT node_guid, node_name, node_kind, hook_kind, existing_count, show_once,
                          strategy, incoming_refs, dependent_checks, risk_level, notes
                   FROM injection_hooks WHERE dialog_guid = ?
                   ORDER BY risk_level, node_name""",
                (dlg_guid,),
            ).fetchall()
        ]

        text_by_oid: dict[int, list[tuple]] = {}
        for r in db.execute(
            f"SELECT object_id, field, ru, en, embedded FROM texts WHERE object_id IN ({ph}) ORDER BY field",
            ordered_oids,
        ).fetchall():
            text_by_oid.setdefault(r["object_id"], []).append((r["field"], r["ru"], r["en"], r["embedded"]))

        speaker_by_oid: dict[int, str] = {}
        for r in db.execute(
            f"""SELECT se.src_id, COALESCE(u.name, substr(se.dst_guid, 1, 8)) AS sname
                FROM struct_edges se
                LEFT JOIN nodes u ON u.guid = se.dst_guid AND u.deleted = 0
                WHERE se.src_id IN ({ph}) AND se.rel = 'speaker'""",
            ordered_oids,
        ).fetchall():
            speaker_by_oid[r["src_id"]] = r["sname"]

        nodes_out = []
        edges_out = []
        for oid in ordered_oids:
            nd = oid_to_node[oid]
            alias = oid_to_alias[oid]
            attrs = json.loads(nd["attrs_json"]) if nd["attrs_json"] else {}
            entry = {
                "id": alias,
                "guid": nd["guid"],
                "name": nd["name"],
                "kind": nd["kind"].removeprefix("Blueprint"),
                "depth": seen_depth[oid],
                "file": nd["file"],
            }
            if nd["deleted"]:
                entry["deleted"] = True
            if oid in speaker_by_oid:
                entry["speaker"] = speaker_by_oid[oid]
            for k in ("dialogType", "showOnce", "showOnceCurrentDialog", "requireValidCue",
                      "alignmentReq", "mythicReq", "alignmentShift", "statType", "dc", "hidden", "showCheck"):
                if k in attrs and attrs[k] not in (None, False):
                    entry[k] = attrs[k]
            if oid in cond_by_oid:
                entry["conditions"] = cond_by_oid[oid]
            if oid in act_by_oid:
                entry["actions"] = act_by_oid[oid]
            tx = saq.pick_texts(text_by_oid.get(oid, []), "full", "both")
            if tx:
                entry["text"] = tx
            nodes_out.append(entry)

            for fr in edges_by_src.get(oid, []):
                dst_id = fr["dst_id"]
                if dst_id not in oid_to_alias:
                    continue
                e_obj = {
                    "from": alias,
                    "to": oid_to_alias[dst_id],
                    "kind": fr["edge_kind"],
                    "order": fr["order_idx"],
                }
                if fr["strategy"]:
                    e_obj["strategy"] = fr["strategy"]
                if fr["status"] != "resolved":
                    e_obj["status"] = fr["status"]
                edges_out.append(e_obj)

        entries_out = [
            {
                "kind": r["entry_kind"],
                "sourceGuid": r["guid"],
                "sourceName": r["name"],
                "sourceKind": r["kind"],
                "conditional": bool(r["conditional"]),
                "act": r["act_tag"],
            }
            for r in db.execute(
                """SELECT e.entry_kind, e.conditional, n.guid, n.name, n.kind, n.act_tag
                   FROM dialog_entries e
                   JOIN nodes n ON n.object_id = e.source_id
                   WHERE e.dialog_guid = ?
                   ORDER BY e.entry_kind, n.name, e.entry_id LIMIT 30""",
                (dlg_guid,),
            ).fetchall()
        ]

        # Related quests for quick navigation back to quest macro-maps
        related_quests = []
        for qr in db.execute(
            """SELECT DISTINCT q.guid, q.name, q.act_tag, q.object_id
               FROM state_impact si
               JOIN nodes q ON q.guid = si.state_guid AND q.kind = 'BlueprintQuest' AND q.deleted = 0
               WHERE si.dialog_guid = ?
               ORDER BY q.name LIMIT 12""",
            (dlg_guid,),
        ).fetchall():
            qtrows = db.execute("SELECT field, ru, en, embedded FROM texts WHERE object_id=?", (qr["object_id"],)).fetchall()
            related_quests.append({
                "guid": qr["guid"],
                "name": qr["name"],
                "act": qr["act_tag"],
                "title": _pick_title(qtrows),
            })

        dlg_attrs = json.loads(dlg_node["attrs_json"]) if dlg_node.get("attrs_json") else {}
        return {
            "game": meta["game"],
            "revision": meta["revision"],
            "partial": meta["partial"],
            "action": "dialog_graph",
            "rootId": oid_to_alias[start_oid],
            "focusNode": focus_info,
            "dialog": {
                "guid": dlg_guid,
                "name": dlg_node["name"],
                "act": dlg_node["act_tag"],
                "file": dlg_node["file"],
                "dialogType": dlg_attrs.get("dialogType", "Common"),
            },
            "entries": entries_out,
            "relatedQuests": related_quests,
            "refNames": ref_names,
            "reactivity": reactivity_rows,
            "hooks": hook_rows,
            "totalNodes": len(nodes_out),
            "truncated": truncated,
            "nodes": nodes_out,
            "edges": edges_out,
        }


def query_raw_node(game: str, guid: str) -> dict:
    """Read raw .jbp/.json file for a node strictly inside the game's dump directory."""
    db, _meta = _open_ro(game)
    with closing(db):
        _, node = saq.resolve_guid_or_name(db, guid)
        if not node:
            raise ValueError(f"not found: {guid}")
        rel_file = node["file"]
        node_guid = node["guid"]

    try:
        dump_root, _ = sa.sources(game)
    except (KeyError, ValueError, OSError):
        return {"available": False, "reason": "dump_unavailable", "guid": node_guid, "file": rel_file, "raw": None}

    if not dump_root or not dump_root.is_dir():
        return {"available": False, "reason": "dump_unavailable", "guid": node_guid, "file": rel_file, "raw": None}

    try:
        resolved_root = dump_root.resolve()
        full_path = (dump_root / rel_file).resolve(strict=True)
        expected_ext = ".jbp" if game == "WOTR" else ".json"
        if not full_path.is_relative_to(resolved_root) or full_path.suffix.lower() != expected_ext:
            raise ValueError("invalid source path")
        raw = json.loads(full_path.read_bytes().decode("utf-8"))
        return {"available": True, "guid": node_guid, "file": rel_file, "raw": raw}
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        return {"available": False, "reason": str(exc), "guid": node_guid, "file": rel_file, "raw": None}


def query_reactivity_overview(game: str, act: str | None = None, category: str | None = None, subtype: str | None = None, limit: int = 50, cursor: str | None = None) -> dict:
    """Return RPG reactivity distribution by act and category plus paginated matching items."""
    db, meta = _open_ro(game)
    with closing(db):
        by_act = [
            {"act": r[0] or "other", "count": int(r[1])}
            for r in db.execute(
                "SELECT COALESCE(act_tag, 'other') AS a, COUNT(*) FROM reactivity_index GROUP BY a ORDER BY COUNT(*) DESC"
            ).fetchall()
        ]
        cat_clauses = []
        cat_params = []
        if act:
            cat_clauses.append("COALESCE(act_tag, 'other') = ?")
            cat_params.append(act)
        cat_where = ("WHERE " + " AND ".join(cat_clauses)) if cat_clauses else ""
        by_category_all = [
            {"category": r[0], "count": int(r[1])}
            for r in db.execute(
                f"SELECT category, COUNT(*) FROM reactivity_index {cat_where} GROUP BY category ORDER BY COUNT(*) DESC",
                cat_params,
            ).fetchall()
        ]
        paged = saq.query_reactivity_paged(
            db, meta,
            category=category or None,
            subtype=subtype or None,
            act=act or None,
            limit=max(1, min(int(limit), 200)),
            cursor=cursor or None,
        )
        paged["byAct"] = by_act
        paged["byCategoryScope"] = by_category_all
        return paged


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
    if action == "raw_node":
        return query_raw_node(game, str(args.get("guid") or "").strip())
    if action == "reactivity_overview":
        return query_reactivity_overview(
            game,
            act=args.get("act") or None,
            category=args.get("category") or None,
            subtype=args.get("subtype") or None,
            limit=int(args.get("limit") or 50),
            cursor=args.get("cursor") or None,
        )
    if action == "dialog_graph":
        return query_dialog_graph(
            game,
            str(args.get("guid") or "").strip(),
            root_node=args.get("rootNode") or None,
            max_nodes=int(args.get("maxNodes") or 1000),
        )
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
            html = (UI_DIR / "index.html").read_bytes()
            if ui_language.get_locale() == "en":
                html = html.replace(b'<html lang="ru"', b'<html lang="en"', 1)
            return self._send_bytes(html, "text/html")
        prefix = base + "/assets/"
        if self.path.startswith(prefix):
            name = self.path[len(prefix):]
            if name in STATIC_ASSETS:
                asset_path = Path(__file__).with_name("save.js") if name == "save.js" else (UI_DIR / name)
                return self._send_bytes(asset_path.read_bytes(), STATIC_ASSETS[name])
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
            if act == "ui_language":
                if set(args) != {"action", "locale"} or args["locale"] not in ("ru", "en"):
                    raise ValueError("Expected ui_language and locale ru or en")
                result = {"ok": True, "data": ui_language.set_locale(args["locale"])}
            elif act in ("ping", "leave"):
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
                raise OSError("Check your default browser settings." if ui_language.get_locale() == "en"
                              else "Проверьте, назначен ли браузер по умолчанию.")
        while time.monotonic() < server.deadline:
            server.handle_request()


if __name__ == "__main__":
    main()

"""Only authored WotR IDs can be mutated. World facts can be queried by their installed GUID."""
from contextlib import closing, nullcontext
from collections import defaultdict
import json
import os
from pathlib import Path
import re
import sqlite3

import companion_scaffold as scaffold

KEY = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
STATES = ("None", "Started", "Completed", "Failed")
ROLES = ("Absent", "InParty", "Remote", "ExCompanion", "Present", "Alive", "Dead")
EPILOGUE = dict(sequence="fec3b6f28610c8a48a239f148ed3ed60", before="9a7a9aadb3ba30d4686387d0ef7bcc82",
                background="8534fc624cc202148add7b96510d7842")
ANIMATIONS = set(("None Neutral Angry Bow Hail Laugh PointBehind PointForward PointLeft PointRight "
                  "ShowTheDirection Wave Whisper Despair Asking Applause Shrug CalmShort01 CalmShort02 "
                  "CalmShort03 CalmShort04 CalmShort05 HeadNo HeadYes HeadScratch HandsOnHips DialogCalmLong01 "
                  "DialogCalmLong05 Salute01 CalmMedium01 CalmMedium02 CalmMedium03 CalmMedium04 CalmMedium05 "
                  "CalmMedium06 IntenseMedium01 IntenseMedium02 IntenseMedium03 IntenseMedium04").split())


def vector(point, path):
    if not isinstance(point, list) or len(point) != 3 or any(
            type(v) not in (int, float) or not -100000 <= v <= 100000 for v in point):
        raise ValueError(f"{path}: expected x, y, z")


def fields(value, allowed, path):
    if not isinstance(value, dict):
        raise ValueError(f"{path}: expected object")
    extra = value.keys() - set(allowed)
    if extra:
        raise ValueError(f"{path}.{sorted(extra)[0]}: unknown field")
    return value


def integer(value, path, low=-2147483648, high=2147483647):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{path}: expected integer {low}..{high}")


def text(value, path):
    if not isinstance(value, dict) or not all(isinstance(value.get(lang), str) and value[lang].strip()
                                              for lang in ("ru", "en")):
        raise ValueError(f"{path}: expected ru and en texts")


def mapping(value, path):
    if not isinstance(value, dict):
        raise ValueError(f"{path}: expected object")
    return value.items()


def sequence(value, path):
    if not isinstance(value, list):
        raise ValueError(f"{path}: expected array")
    return value


def declarations(story):
    names = {}
    def register(key, kind):
        if not isinstance(key, str) or not KEY.fullmatch(key) or scaffold.GUID_RE.fullmatch(key) or key in names:
            raise ValueError(f"story: duplicate or invalid key {key!r}")
        names[key] = kind
    for key in sequence(story.get("flags", []), "story.flags"):
        register(key, "flag")
    if "ambush" in story:
        register("RoadEncounter", "encounter")
        register("RoadWitness", "unit")
        register("RoadBattle", "flag")
    if "room" in story:
        if not isinstance(story["room"], dict):
            raise ValueError("room: expected object")
        register("RoomArea", "area")
        register("RoomEntry", "entry")
        for key, _ in mapping(story["room"].get("npcs", {}), "room.npcs"):
            register(key, "unit")
    for key, _ in mapping(story.get("items", {}), "story.items"):
        register(key, "item")
    for key, kind in mapping(story.get("custom", {}), "story.custom"):
        if not isinstance(kind, str) or not re.fullmatch("Blueprint[A-Za-z0-9_]+", kind):
            raise ValueError(f"story.custom.{key}: expected Blueprint type name")
        register(key, "custom." + kind)
    for key, spec in mapping(story.get("objects", {}), "story.objects"):
        register(key, "map_object")
        if isinstance(spec, dict) and spec.get("kind") == "chest":
            register("Stocked_" + key, "flag")
    for key, _ in mapping(story.get("banters", {}), "story.banters"):
        register(key, "banter")
    if story.get("endings"):
        register("EndingPage", "book_page")
    for key, _ in mapping(story.get("endings", {}), "story.endings"):
        register(key, "ending")
    for name, event in mapping(story.get("events", {}), "story.events"):
        if not KEY.fullmatch(name) or not isinstance(event, dict):
            raise ValueError(f"story.events.{name}: invalid event")
        if event.get("once", bool(event.get("actions") or event.get("trigger"))):
            register("Played_" + name, "flag")
    for name, quest in mapping(story.get("quests", {}), "story.quests"):
        register(name, "quest")
        if not isinstance(quest, dict) or not quest.get("objectives"):
            raise ValueError(f"story.quests.{name}: expected objectives")
        for key, _ in mapping(quest["objectives"], f"story.quests.{name}.objectives"):
            register(key, "objective")
    return names


# Ignore conditions and actions which merely reference a node in another conversation.
DIALOG_EDGE = """(l.field LIKE 'Data.FirstCue.Cues[%'
    OR l.field LIKE 'Data.Answers[%' OR l.field LIKE 'Data.NextCue.Cues[%'
    OR l.field LIKE 'Data.Continue.Cues[%' OR l.field LIKE 'Data.Cues[%'
    OR l.field IN ('Data.m_Exit','Data.m_Success','Data.m_Fail'))"""


def anchors(db, dialog):
    """Follow dialogue edges only. A condition referring to another answer is not a transition."""
    # Keep the reachable nodes first. SQLite otherwise scans all game answers to satisfy ORDER BY.
    query = f"""
        WITH RECURSIVE graph(id) AS (
          SELECT id FROM objects WHERE kind='BlueprintDialog' AND guid=?
          UNION
          SELECT n.id FROM graph g JOIN links l ON l.source=g.id JOIN objects n ON n.guid=l.target
          WHERE {DIALOG_EDGE}
        )
        SELECT DISTINCT a.guid, b.guid, b.path, c.guid,
            (SELECT substr(coalesce(ru,en,embedded),1,100) FROM strings WHERE object_id=b.id AND field='Text' LIMIT 1),
            (SELECT substr(coalesce(ru,en,embedded),1,150) FROM strings WHERE object_id=c.id AND field='Text' LIMIT 1)
        FROM graph g CROSS JOIN objects a ON a.id=g.id
        CROSS JOIN links x ON x.source=g.id AND x.field LIKE 'Data.Answers[%'
        CROSS JOIN objects b ON b.guid=x.target AND b.kind='BlueprintAnswer'
        CROSS JOIN links y ON y.source=b.id AND y.field='Data.NextCue.Cues[0]'
        CROSS JOIN objects c ON c.guid=y.target AND c.kind='BlueprintCue'
        WHERE a.kind='BlueprintAnswersList'
        ORDER BY b.path
    """
    root = Path(os.environ["WOTR_BLUEPRINTS"]) / "blueprints"
    for group, answer, path, resume, caption, continuation in db.execute(query, (dialog,)):
        source = json.loads((root / path).read_text(encoding="utf-8-sig"))["Data"]
        selection = source["NextCue"]
        if selection["Strategy"] == "First" and selection["Cues"] == ["!bp_" + resume]:
            yield dict(dialog=dialog, group=group, anchor=answer, resume=resume, caption=caption, continuation=continuation, path=path,
                       actions=len(source["OnSelect"]["Actions"]))


def find_anchors(index, term):
    term = term.strip().casefold()
    if not term:
        raise ValueError("anchors: enter a dialog name, text, or GUID")
    with closing(sqlite3.connect(index.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        guid = scaffold.GUID_RE.fullmatch(term)
        if guid and db.execute("SELECT 1 FROM objects WHERE kind='BlueprintDialog' AND guid=?", (term,)).fetchone():
            return list(anchors(db, term))
        result = []
        if not guid:
            rows = db.execute("SELECT name,guid,path FROM objects WHERE kind='BlueprintDialog' AND "
                              "instr(lower(path),?) ORDER BY path LIMIT 50", (term,))
            result = [dict(name=name, guid=g, path=path) for name, g, path in rows]
        db.create_function("fold", 1, str.casefold)
        match = "o.guid=?1" if guid else "instr(fold(coalesce(s.ru,'') || char(10) || coalesce(s.en,'') || char(10) || coalesce(s.embedded,'')),?1)"
        hits = db.execute(f"""
            WITH RECURSIVE hits(node,caption) AS (
              SELECT o.guid,substr(coalesce(s.ru,s.en,s.embedded),1,150) FROM strings s
              JOIN objects o ON o.id=s.object_id
              WHERE s.field='Text' AND o.kind IN ('BlueprintAnswer','BlueprintCue') AND {match} LIMIT 50
            ), parents(node,guid) AS (
              SELECT node,node FROM hits
              UNION
              SELECT p.node,o.guid FROM parents p JOIN links l ON l.target=p.guid JOIN objects o ON o.id=l.source
              WHERE {DIALOG_EDGE}
            )
            SELECT o.name,o.guid,o.path,p.node,h.caption FROM parents p JOIN hits h ON h.node=p.node
            JOIN objects o ON o.guid=p.guid WHERE o.kind='BlueprintDialog'
            ORDER BY o.path,p.node LIMIT 50""", (term,))
        return result + [dict(name=name, guid=g, path=path, node=node, caption=caption)
                         for name, g, path, node, caption in hits]


def dialog_children(transitions):
    children = defaultdict(set)
    for edge in transitions:
        children[edge["fromKey"]].add(edge["toKey"])
    return children


def branch_nodes(children, roots):
    stack = list(roots)
    branch = set()
    while stack:
        node = stack.pop()
        if node not in branch:
            branch.add(node)
            stack.extend(children[node])
    return branch


def insertion_exits(inserts, nodes, children):
    claimed = set()
    result = {}
    for name, spec in inserts.items():
        start = [spec[k] for k in ("comment", "choice") if k in spec]
        branch = branch_nodes(children, start)
        incoming = {n for parent, dest in children.items() if parent not in branch for n in dest & branch}
        if incoming or claimed & branch:
            raise ValueError(f"insertions.{name}: shared dialogue nodes {sorted(incoming | (claimed & branch))}")
        exits = {n for n in branch if not children[n]}
        reachable = set(exits)
        while True:
            previous = len(reachable)
            reachable.update(n for n in branch if children[n] & reachable)
            if len(reachable) == previous:
                break
        if reachable != branch or not exits or any(nodes[n] not in ("cue", "answer") for n in exits):
            raise ValueError(f"insertions.{name}: no return to original dialogue")
        result[name] = sorted(exits)
        claimed.update(branch)
    return result


def validate(story, nodes, posts, index, children):
    fields(story, ("schema", "roster", "events", "flags", "quests", "banters", "insertions", "speakers",
                   "stages", "animations", "endings", "epilogue", "items", "objects", "custom", "room", "ambush"), "story")
    declared = declarations(story)
    stages = story.get("stages", {})
    for flag, group in mapping(stages, "story.stages"):
        path = "story.stages." + flag
        if flag not in story.get("flags", []):
            raise ValueError(f"{path}: expected an authored flag")
        values = set()
        for name, stage in mapping(group, path):
            loc = f"{path}.{name}"
            fields(stage, ("value", "title", "final"), loc)
            integer(stage.get("value"), loc + ".value", 0)
            text(stage.get("title"), loc + ".title")
            if type(stage.get("final", False)) is not bool or not KEY.fullmatch(name) or stage["value"] in values:
                raise ValueError(f"{loc}: invalid or ambiguous stage")
            values.add(stage["value"])
        if 0 not in values:
            raise ValueError(f"{path}: missing initial stage 0")

    def check_stage(flag, arg, path):
        if not isinstance(arg, str) or arg not in stages[flag]:
            raise ValueError(f"{path}: expected a stage name from {flag}, got {arg}")
    for key in declared:
        if key in nodes or key in (*scaffold.REQUIRED_KEYS, "Biography", "CustomPortrait", "TalkAbility"):
            raise ValueError(f"story.{key}: conflicts with another blueprint")
    known = {**declared, **nodes, "Companion": "unit", "MeetingNpc": "unit"}
    for name, quest in story.get("quests", {}).items():
        path = f"story.quests.{name}"
        fields(quest, ("title", "description", "completion", "objectives"), path)
        for k in ("title", "description", "completion"):
            text(quest.get(k), f"{path}.{k}")
        final = False
        for key, goal in quest["objectives"].items():
            ref = f"{path}.objectives.{key}"
            fields(goal, ("title", "description", "final"), ref)
            text(goal.get("title"), ref + ".title")
            if "description" in goal:
                text(goal["description"], ref + ".description")
            if type(goal.get("final", False)) is not bool:
                raise ValueError(f"{ref}.final: expected boolean")
            final |= goal.get("final", False)
        if not final:
            raise ValueError(f"{path}.objectives: no final objective")

    with closing(sqlite3.connect(index.resolve().as_uri() + "?mode=ro", uri=True)) if index else nullcontext() as db:
        def ref(value, kind, path, *, own=False):
            if isinstance(value, str) and known.get(value) == kind:
                return
            if not own and isinstance(value, str) and scaffold.GUID_RE.fullmatch(value):
                if not db:
                    return
                row = db.execute("SELECT kind FROM objects WHERE guid=?", (value,)).fetchone()
                expected = {"unit": "BlueprintUnit", "etude": "BlueprintEtude", "quest": "BlueprintQuest",
                            "objective": "BlueprintQuestObjective", "item": "BlueprintItem",
                            "map": "BlueprintGlobalMap", "edge": "BlueprintGlobalMapEdge", "mythic": "BlueprintCharacterClass", "area": "BlueprintArea", "flag": "BlueprintUnlockableFlag",
                            "entry": "BlueprintAreaEnterPoint", "areaEffect": "BlueprintAbilityAreaEffect",
                            "book": "BlueprintBookPage", "sequence": "BlueprintCueSequence",
                            "answer": "BlueprintAnswer", "cue": "BlueprintCue", "dialog": "BlueprintDialog"}.get(kind)
                if row and (row[0] == expected or kind == "item" and row[0].startswith("BlueprintItem")):
                    return
            raise ValueError(f"{path}: unknown {kind} {value}")

        def limit(value, path):
            if isinstance(value, dict):
                fields(value, ("min", "max"), path)
                for bound, v in value.items():
                    integer(v, path + "." + bound)
                if not value or value.get("min", -2147483648) > value.get("max", 2147483647):
                    raise ValueError(f"{path}: conflicting range {value}")
            else:
                integer(value, path)

        def when(rule, path):
            fields(rule, ("roster", "flags", "unlocked", "chapter", "quests", "objectives", "etudes", "selected",
                          "shown", "area", "alignment", "mythic", "items", "banters", "not", "any"), path)
            for field, arg in rule.items():
                loc = f"{path}.{field}"
                if field == "not":
                    when(arg, loc)
                elif field == "any":
                    if not sequence(arg, loc):
                        raise ValueError(f"{loc}: empty group")
                    for i, child in enumerate(arg):
                        when(child, f"{loc}[{i}]")
                elif field == "chapter":
                    limit(arg, loc)
                elif field == "alignment":
                    if arg not in scaffold.ALIGNMENTS:
                        raise ValueError(f"{loc}: unknown alignment")
                elif field in ("area", "mythic"):
                    ref(arg, field, loc)
                elif field in ("selected", "shown", "items", "unlocked", "banters"):
                    for key in sequence(arg, loc):
                        ref(key, dict(selected="answer", shown="cue", items="item", unlocked="flag", banters="banter")[field], loc)
                else:
                    for key, val in mapping(arg, loc):
                        ref(key, "unit" if field == "roster" else field[:-1], loc)
                        if field == "flags" and key in stages:
                            check_stage(key, val, loc)
                        elif field == "flags":
                            limit(val, f"{loc}.{key}")
                        elif val not in (ROLES if field == "roster" else STATES[:3] if field == "etudes" else STATES):
                            raise ValueError(f"{loc}.{key}: unknown state {val}")

        for i, post in enumerate(posts):
            when(post.get("when", {}), f"posts[{i}].when")
        for key, item in story.get("items", {}).items():
            path = "story.items." + key
            fields(item, ("title", "description", "icon"), path)
            text(item.get("title"), path + ".title")
            text(item.get("description"), path + ".description")
            if isinstance(item.get("icon"), str) and item["icon"] in declared:
                raise ValueError(f"{path}.icon: use a game item")
            ref(item.get("icon"), "item", path + ".icon")
        if "room" in story:
            room = story["room"]
            when(room.get("access", {}), "room.access")
            for i, effect in enumerate(sequence(room.get("effects", []), "room.effects")):
                path = f"room.effects[{i}]"
                fields(effect, ("template", "when", "position", "yaw"), path)
                ref(effect.get("template"), "areaEffect", path + ".template")
                when(effect.get("when", {}), path + ".when")
                integer(effect.get("yaw", 0), path + ".yaw", -360, 360)
                if db:
                    source = db.execute("SELECT path FROM objects WHERE guid=?", (effect["template"],)).fetchone()[0]
                    raw = json.loads((Path(os.environ["WOTR_BLUEPRINTS"]) / "blueprints" / source).read_bytes())["Data"]
                    if not (raw.get("Fx") or {}).get("AssetId"):
                        raise ValueError(f"{path}.template: area effect has no visual")
            for key, kind in (("sourceArea", "area"), ("returnPoint", "entry")):
                if not scaffold.GUID_RE.fullmatch(str(room.get(key, ""))):
                    raise ValueError(f"room.{key}: expected a game GUID")
                ref(room[key], kind, "room." + key)
            for name, npc in room.get("npcs", {}).items():
                path = "room.npcs." + name
                fields(npc, ("template", "title", "dialog", "position", "yaw"), path)
                if not scaffold.GUID_RE.fullmatch(str(npc.get("template", ""))):
                    raise ValueError(f"{path}.template: expected a game unit GUID")
                ref(npc["template"], "unit", path + ".template")
                ref(npc.get("dialog"), "dialog", path + ".dialog", own=True)
                text(npc.get("title"), path + ".title")
                integer(npc.get("yaw", 0), path + ".yaw", -360, 360)
        for key, obj in story.get("objects", {}).items():
            path = "story.objects." + key
            kind = obj.get("kind") if isinstance(obj, dict) else None
            extra = {"lever": ("state",), "door": ("state", "width", "requires"), "chest": ("loot",),
                     "note": ("dialog",), "exit": ("dialog",)}.get(kind, ())
            fields(obj, ("kind", "area", "position", "yaw", "title", "when", *extra), path)
            text(obj.get("title"), path + ".title")
            ref(obj.get("area"), "area", path + ".area")
            vector(obj.get("position"), path + ".position")
            integer(obj.get("yaw", 0), path + ".yaw", -360, 360)
            when(obj.get("when", {}), path + ".when")
            if kind in ("door", "lever"):
                ref(obj.get("state"), "flag", path + ".state", own=True)
                if kind == "door":
                    if "requires" in obj:
                        ref(obj["requires"], "flag", path + ".requires", own=True)
                    integer(obj.get("width", 2), path + ".width", 1, 10)
                    if obj.get("yaw", 0) % 90 or obj["area"] != "RoomArea" or obj.get("when"):
                        raise ValueError(f"{path}: fixed door inside RoomArea, yaw must be a multiple of 90")
                continue
            if kind in ("note", "exit"):
                ref(obj.get("dialog"), "dialog", path + ".dialog", own=True)
                if obj["dialog"] in ("Dialog", "CampDialog"):
                    raise ValueError(f"{path}.dialog: use a separate object dialog")
                continue
            if obj.get("kind") != "chest" or not obj.get("loot") or "dialog" in obj:
                raise ValueError(f"{path}: expected chest with loot or note with dialog")
            for name, count in mapping(obj["loot"], path + ".loot"):
                ref(name, "item", path + ".loot." + name)
                integer(count, path + ".loot." + name, 1, 999)
        fields(story.get("epilogue", {}), EPILOGUE, "story.epilogue")
        if story.get("endings") or "epilogue" in story:
            page = {**EPILOGUE, **story.get("epilogue", {})}
            for field, guid in page.items():
                ref(guid, "sequence" if field == "sequence" else "book", "story.epilogue." + field)
            if db and db.execute("SELECT count(*) FROM links l JOIN objects o ON l.source=o.id "
                                 "WHERE o.guid=? AND l.target=? AND l.field LIKE 'Data.Cues[%]'",
                                 (page["sequence"], page["before"])).fetchone()[0] != 1:
                raise ValueError("story.epilogue.before: expected one original page in this sequence")
        for key, ending in story.get("endings", {}).items():
            path = "story.endings." + key
            fields(ending, ("when", "text", "priority"), path)
            integer(ending.get("priority", 0), path + ".priority")
            text(ending.get("text"), path + ".text")
            when(ending.get("when"), path + ".when")
        for node, speaker in mapping(story.get("speakers", {}), "story.speakers"):
            ref(node, "cue", "story.speakers", own=True)
            ref(speaker, "unit", "story.speakers." + node)
        for node, animation in mapping(story.get("animations", {}), "story.animations"):
            ref(node, "cue", "story.animations", own=True)
            if animation not in ANIMATIONS:
                raise ValueError(f"story.animations.{node}: unknown DialogAnimation {animation}")
        used = set()
        for key, spec in mapping(story.get("insertions", {}), "story.insertions"):
            path = "story.insertions." + key
            links = dict(dialog="dialog", group="answers_list", anchor="answer", resume="cue")
            fields(spec, (*links, "comment", "choice", "when"), path)
            if not KEY.fullmatch(key) or not ("comment" in spec or "choice" in spec):
                raise ValueError(f"{path}: expected name and comment or choice")
            for field in links:
                if not isinstance(spec.get(field), str) or not scaffold.GUID_RE.fullmatch(spec[field]):
                    raise ValueError(f"{path}.{field}: expected game GUID")
            if spec["anchor"] in used:
                raise ValueError(f"{path}.anchor: duplicate intervention")
            used.add(spec["anchor"])
            if db and not any(all(row[k] == spec[k] for k in links) for row in anchors(db, spec["dialog"])):
                raise ValueError(f"{path}: expected {spec['anchor']} -> {spec['resume']} in game group {spec['group']}")
            for field, kind in (("comment", "cue"), ("choice", "answer")):
                if field in spec:
                    ref(spec[field], kind, path + "." + field, own=True)
            when(spec.get("when", {}), path + ".when")
        for key, banter in story.get("banters", {}).items():
            path = "story.banters." + key
            fields(banter, ("speaker", "text", "respondent", "reply", "weight", "unique", "interval", "when"), path)
            for field in ("speaker", "respondent"):
                ref(banter.get(field), "unit", path + "." + field)
            if banter["speaker"] == banter["respondent"] or "Companion" not in (banter["speaker"], banter["respondent"]):
                raise ValueError(f"{path}: expected the companion and a different party member")
            for field in ("text", "reply"):
                text(banter.get(field), path + "." + field)
            integer(banter.get("weight", 1), path + ".weight", 1, 100000)
            integer(banter.get("interval", 0), path + ".interval", 0, 10000)
            if type(banter.get("unique", True)) is not bool:
                raise ValueError(f"{path}.unique: expected boolean")
            when(banter.get("when", {}), path + ".when")
        def trigger(spec, path):
            if not isinstance(spec, dict):
                raise ValueError(f"{path}: expected trigger")
            kind = spec.get("kind")
            options = {"enter": (), "condition": (), "travel": ("distance",),
                       "zone": ("map", "xz", "radius"), "dialogEnd": ("dialog",),
                       "acquire": ("item",), "near": ("area", "position", "radius")}
            if kind not in options:
                raise ValueError(f"{path}.kind: unknown trigger {kind}")
            fields(spec, ("kind", *options[kind]), path)
            for key in ("area", "dialog", "item", "map"):
                if key in options[kind]:
                    ref(spec.get(key), key, path + "." + key)
            if kind == "near":
                vector(spec.get("position"), path + ".position")
            if kind == "zone":
                xz = spec.get("xz")
                if not isinstance(xz, list) or len(xz) != 2 or any(
                        type(v) not in (int, float) or not -100000 <= v <= 100000 for v in xz):
                    raise ValueError(f"{path}.xz: expected finite [x, z]")
                if "radius" not in spec:
                    raise ValueError(f"{path}.radius: expected positive distance")
            if kind in ("travel", "near", "zone"):
                key = "distance" if kind == "travel" else "radius"
                value = spec.get(key, 2 if kind == "near" else 0.01)
                if type(value) not in (int, float) or not 0 < value <= 10000:
                    raise ValueError(f"{path}.{key}: expected positive distance")

        bound = set()
        for name, event in story.get("events", {}).items():
            path = "story.events." + name
            fields(event, ("node", "when", "actions", "once", "trigger", "lines", "scene", "travel", "roadDialog", "marker"), path)
            if "travel" in event:
                if ("room" not in story or event["travel"] not in ("enter", "return")
                        or nodes.get(event.get("node")) != "answer" or event.get("once") is not False
                        or event.get("actions") or (event["travel"] == "return" and event.get("when"))):
                    raise ValueError(f"{path}.travel: expected repeatable enter/return answer, unconditional for return")
            if "trigger" in event:
                if "node" in event or not (event.get("actions") or event.get("lines") or event.get("scene") or "roadDialog" in event):
                    raise ValueError(f"{path}.trigger: expected autonomous event with lines or actions")
                trigger(event["trigger"], path + ".trigger")
            if "scene" in event:
                loc = path + ".scene"
                scene = fields(event["scene"], ("dialog", "speaker", "moves"), loc)
                if "trigger" not in event or event["trigger"]["kind"] in ("travel", "zone"):
                    raise ValueError(f"{loc}: expected a local trigger")
                ref(scene.get("dialog"), "dialog", loc + ".dialog", own=True)
                ref(scene.get("speaker", "Companion"), "unit", loc + ".speaker")
                if scene["dialog"] == event["trigger"].get("dialog") and event.get("once") is False:
                    raise ValueError(f"{loc}: cannot restart the same conversation forever")
                steps = sequence(scene.get("moves", []), loc + ".moves")
                if steps and "area" not in event["trigger"] and "area" not in event.get("when", {}):
                    raise ValueError(f"{loc}: movement requires a specific area")
                for i, step in enumerate(steps):
                    place = f"{loc}.moves[{i}]"
                    fields(step, ("actor", "position", "yaw"), place)
                    if step.get("actor") != "Hero":
                        ref(step.get("actor"), "unit", place + ".actor")
                    vector(step.get("position"), place + ".position")
                    if "yaw" in step:
                        integer(step["yaw"], place + ".yaw", -360, 360)
            if "lines" in event:
                if "trigger" not in event:
                    raise ValueError(f"{path}.lines: expected trigger")
                for i, line in enumerate(sequence(event["lines"], path + ".lines")):
                    loc = f"{path}.lines[{i}]"
                    fields(line, ("speaker", "text", "duration"), loc)
                    if line.get("speaker") != "Hero":
                        ref(line.get("speaker"), "unit", loc + ".speaker")
                    text(line.get("text"), loc + ".text")
                    integer(line.get("duration", 4), loc + ".duration", 1, 60)
            if "node" in event:
                key = event["node"]
                if nodes.get(key) not in ("dialog", "answer", "cue") or key in bound:
                    raise ValueError(f"{path}.node: unknown or already bound {key}")
                bound.add(key)
            if type(event.get("once", False)) is not bool:
                raise ValueError(f"{path}.once: expected boolean")
            when(event.get("when", {}), path + ".when")
            if "marker" in event:
                loc = path + ".marker"
                mark = fields(event["marker"], ("edge", "objective", "title", "icon", "when"), loc)
                if event.get("trigger", {}).get("kind") != "zone":
                    raise ValueError(f"{loc}: expected a zone")
                ref(mark.get("edge"), "edge", loc + ".edge")
                if db:
                    maps = db.execute("""SELECT m.target FROM objects e JOIN links l ON l.source=e.id
                        JOIN objects p ON p.guid=l.target JOIN links m ON m.source=p.id
                        WHERE e.guid=? AND l.field IN ('Data.m_Point1','Data.m_Point2')
                        AND m.field='Data.m_GlobalMap'""", (mark["edge"],)).fetchall()
                    if len(maps) != 2 or any(guid != event["trigger"]["map"] for guid, in maps):
                        raise ValueError(f"{loc}.edge: both endpoints must be on the zone map")
                ref(mark.get("objective"), "objective", loc + ".objective", own=True)
                text(mark.get("title"), loc + ".title")
                when(mark.get("when", {}), loc + ".when")
                if "icon" in mark and (not isinstance(mark["icon"], str) or not mark["icon"].lower().endswith(".png")):
                    raise ValueError(f"{loc}.icon: expected relative PNG path")
            if "roadDialog" in event:
                loc = path + ".roadDialog"
                if (event.get("trigger", {}).get("kind") != "zone" or event.get("once") is not False
                        or any(k in event for k in ("node", "actions", "lines", "scene", "travel"))):
                    raise ValueError(f"{loc}: use zone, once=false and put consequences on answers")
                if event.get("when", {}).get("roster", {}).get("Companion") not in ("Absent", "InParty"):
                    raise ValueError(f"{loc}: specify when.roster.Companion as Absent or InParty")
                ref(event["roadDialog"], "dialog", loc, own=True)
            for i, action in enumerate(sequence(event.get("actions", []), path + ".actions")):
                loc = f"{path}.actions[{i}]"
                fields(action, ("give", "complete", "fail", "set", "add", "money"), loc)
                if len(action) != 1:
                    raise ValueError(f"{loc}: expected one action")
                key, arg = next(iter(action.items()))
                if key in ("give", "complete", "fail"):
                    ref(arg, "objective", loc, own=True)
                elif key == "money":
                    integer(arg, loc, 1, 10000000)
                else:
                    for flag, val in mapping(arg, loc):
                        ref(flag, "flag", loc, own=True)
                        if flag in stages:
                            if key != "set":
                                raise ValueError(f"{loc}.{flag}: use set for a named stage")
                            check_stage(flag, val, loc)
                        else:
                            integer(val, f"{loc}.{flag}")
        if "ambush" in story:
            spec = fields(story["ambush"], ("zone", "intervene", "entry", "enemy", "witness", "cover",
                                            "rush", "saved", "lost", "title", "description", "openingDamage"), "ambush")
            integer(spec.get("openingDamage"), "ambush.openingDamage", 1, 1000)
            for k in ("title", "description"):
                text(spec.get(k), "ambush." + k)
            witness = fields(spec.get("witness"), ("title", "template", "dialog"), "ambush.witness")
            text(witness.get("title"), "ambush.witness.title")
            ref(witness.get("dialog"), "dialog", "ambush.witness.dialog", own=True)
            for k, value, kind in (("entry", spec.get("entry"), "entry"), ("enemy", spec.get("enemy"), "unit"),
                                   ("witness.template", witness.get("template"), "unit")):
                if not isinstance(value, str) or not scaffold.GUID_RE.fullmatch(value):
                    raise ValueError(f"ambush.{k}: expected WotR GUID")
                ref(value, kind, "ambush." + k)
            if db:
                row = db.execute("SELECT path FROM objects WHERE guid=?", (spec["entry"],)).fetchone()
                if not row or "/Random_Encounters/RE_" not in row[0]:
                    raise ValueError("ambush.entry: expected a stock random encounter battlefield")
            events = story["events"]
            zone = events.get(spec.get("zone")) if isinstance(spec.get("zone"), str) else None
            if (not zone or not zone.get("roadDialog") or zone["when"]["roster"]["Companion"] != "InParty"
                    or "Started" not in zone["when"].get("objectives", {}).values()):
                raise ValueError("ambush.zone: expected a roadDialog with an active companion and objective")
            for k in ("intervene", "cover", "rush"):
                ref(spec.get(k), "answer", "ambush." + k, own=True)
                root = zone["roadDialog"] if k == "intervene" else witness["dialog"]
                if spec[k] not in branch_nodes(children, [root]) or children[spec[k]]:
                    raise ValueError(f"ambush.{k}: expected a final answer in {root}")
                if spec[k] in bound or spec[k] in story.get("roster", {}):
                    raise ValueError(f"ambush.{k}: use an unbound answer")
                bound.add(spec[k])
            for k in ("saved", "lost"):
                result = events.get(spec.get(k)) if isinstance(spec.get(k), str) else None
                if not result or not result.get("actions") or set(result) - {"actions", "once"} or not result.get("once", True):
                    raise ValueError(f"ambush.{k}: expected one-shot outcome with actions only")
            if spec["saved"] == spec["lost"]:
                raise ValueError("ambush: outcomes must differ")
    return [key for key, kind in declared.items() if kind == "flag"]

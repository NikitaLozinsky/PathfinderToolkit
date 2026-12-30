"""Content shared by Companion Studio, the project CLI and a generated UMM assembly."""
import json
import os
from pathlib import Path
import sqlite3
from contextlib import closing

import companion_scaffold as scaffold
import companion_story


def looks(project, index, query=""):
    """Actual unit appearances and character creation voices, not inferred combinations."""
    identity = project["content"]["identity"]
    root = (Path(os.environ["WOTR_BLUEPRINTS"]) / "blueprints").resolve()
    with closing(sqlite3.connect(index.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        voices = [dict(gender=field.split("_")[-1].split("Voices")[0], voiceGuid=guid,
                       name=name, ru=ru, en=en) for field, name, guid, ru, en in db.execute("""
            SELECT DISTINCT l.field, v.name, v.guid, s.ru, s.en FROM links l
            JOIN objects r ON r.id=l.source AND r.kind='BlueprintRoot'
            JOIN objects v ON v.guid=l.target AND v.kind='BlueprintUnitAsksList'
            LEFT JOIN strings s ON s.object_id=v.id AND s.field='DisplayName'
            WHERE l.field GLOB 'Data.CharGen.m_*Voices[[]*' ORDER BY l.field""")]
        if not voices:
            raise ValueError("No character creation voices in the WotR index. Check the build and data paths.")
        query = query.strip()
        units, seen = [], set()
        rows = db.execute("""
            SELECT u.name, u.guid, u.path FROM objects u
            JOIN links l ON l.source=u.id AND l.field='Data.m_Race'
            WHERE u.kind='BlueprintUnit' AND
            CASE WHEN ?='' THEN l.target=? ELSE instr(lower(u.name),lower(?))>0 OR u.guid=lower(?) END
            ORDER BY u.name=? COLLATE NOCASE DESC, u.name LIKE '%_Companion' DESC, length(u.name), u.name""",
            (query, identity["raceGuid"], query, query, query))
        for name, guid, filename in rows:
            source = (root / filename).resolve()
            if not source.is_relative_to(root):
                raise ValueError("Unit source outside WotR blueprints")
            unit = json.loads(source.read_bytes())["Data"]
            gender = unit.get("Gender")
            if gender not in ("Male", "Female") or not query and gender != identity["gender"]:
                continue
            prefab = (unit.get("Prefab") or {}).get("AssetId")
            if not prefab or prefab in seen:
                continue
            seen.add(prefab)
            try:
                check_prefab(prefab)
            except ValueError:
                continue
            ident = dict(gender=gender, prefabAssetId=prefab)
            for field, value in (("raceGuid", unit.get("m_Race")), ("portraitGuid", unit.get("m_Portrait")),
                                 ("voiceGuid", (unit.get("Visual") or {}).get("m_Barks"))):
                if value and scaffold.GUID_RE.fullmatch(value.removeprefix("!bp_")):
                    ident[field] = value.removeprefix("!bp_")
            units.append(dict(name=name, unitGuid=guid, identity=ident))
            if len(units) > 12:
                break
    return dict(units=units[:12], truncated=len(units) > 12, playerVoices=voices,
                dialogAnimations=sorted(companion_story.ANIMATIONS))


def preview(path, project, index):
    """Keep rule data explicit. The level-up controller makes the final decision in game."""
    root = path.parent
    spec = json.loads((root / project["manifest"]["spec"]).read_text(encoding="utf-8-sig"))
    refs = {}
    blueprints = Path(os.environ["WOTR_BLUEPRINTS"]) / "blueprints"
    with closing(sqlite3.connect(index.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        def visit(label, value):
            if isinstance(value, list):
                for i, element in enumerate(value):
                    visit(f"{label}[{i}]", element)
            elif isinstance(value, dict):
                for key, field in value.items():
                    visit(f"{label}.{key}" if label else key, field)
            elif isinstance(value, str) and scaffold.GUID_RE.fullmatch(value):
                row = db.execute("SELECT name,kind,path FROM objects WHERE guid=?", (value,)).fetchone()
                if not row:
                    return
                name, kind, file = row
                item = refs[label] = dict(name=name, kind=kind, source=file, guid=value)
                if label.startswith("classBuild."):
                    raw = json.loads((blueprints / file).read_text(encoding="utf-8-sig"))["Data"]
                    item["requirements"] = [
                        {"type": c["$type"].split(", ")[-1], **{k: v for k, v in c.items() if k not in (
                            "$type", "m_Flags", "name", "PrototypeLink", "m_Overrides", "HideInUI")}}
                        for c in raw.get("Components", []) if "Prerequisite" in c.get("$type", "")]
        visit("", spec)
    return dict(owner=project["owner"], name=spec["identity"]["name"], levels=spec["classBuild"]["levels"],
                stats=spec["stats"], skills=spec["classBuild"].get("skills", []),
                model=spec["identity"]["prefabAssetId"], portraits=project["manifest"].get("portraits", {}),
                runtime=["WotR", "Unity Mod Manager"], references=refs,
                assets=project.get("content", {}).get("assets", {}),
                room=project.get("content", {}).get("story", {}).get("room"),
                objects=project.get("content", {}).get("story", {}).get("objects", {}),
                items=project.get("content", {}).get("story", {}).get("items", {}),
                epilogue=project.get("content", {}).get("story", {}).get("epilogue"),
                endings=sorted((dict(key=k, **e) for k, e in project.get("content", {}).get("story", {})
                               .get("endings", {}).items()), key=lambda row: -row.get("priority", 0)),
                events=project.get("content", {}).get("story", {}).get("events", {}),
                stages=project.get("content", {}).get("story", {}).get("stages", {}),
                quests=project.get("content", {}).get("story", {}).get("quests", {}))


def explain(project, log):
    data = project["content"]
    definitions = dict(data["story"].get("events", {}))
    definitions.update(data["story"].get("banters", {}))
    if "endings" in data["story"]:
        definitions["ending"] = definitions["ending.install"] = data["story"]["epilogue"]
        definitions.update({"ending." + key: row for key, row in data["story"]["endings"].items()})
    definitions.update({"insert." + key: row for key, row in data["story"].get("insertions", {}).items()})
    for key, obj in data["story"].get("objects", {}).items():
        definitions["object." + key] = definitions["place." + key] = obj
    definitions.update({f"post.{i}": post for i, post in enumerate(data["posts"])})
    for binding in data.get("assets", {}).get("wear", []):
        model = binding["model"]
        source = definitions.setdefault("wear." + model, dict(model=data["assets"]["models"][model], wear=[]))
        source["wear"].append(binding)
    rows = {key: dict(status="unobserved", source=src, history=[]) for key, src in definitions.items()}
    with log.open(encoding="utf-8-sig", errors="replace") as lines:
        for count, line in enumerate(lines, 1):
            _, marker, payload = line.partition("PFStory ")
            if not marker:
                continue
            try:
                event = json.loads(payload)
            except ValueError as exc:
                raise ValueError(f"{log.name} line {count}: malformed PFStory record") from exc
            if event.get("owner") == project["owner"]:
                row = rows.setdefault(event["key"], dict(source=None, history=[]))
                row.update(status=event["status"], detail=event.get("detail"))
                row["history"].append(dict(line=count, status=event["status"], detail=event.get("detail")))
    return rows


def initial(spec):
    graph = json.loads(scaffold.render_authored_dialog(spec))
    graph["nodes"].extend([
        dict(key="CampDialog", kind="dialog", firstCues=dict(strategy="First", cues=["CampCue"])),
        dict(key="CampCue", kind="cue", locKey="CampCue", text=spec["meeting"]["campCue"], answers=[]),
    ])
    story = {"schema": 1, "roster": {}}
    for key, ru, en, action in (
        ("StandDown", "Жди меня здесь.", "Wait here.", "reserve"),
        ("Rejoin", "Вернись в отряд.", "Join the party.", "return"),
        ("Farewell", "Прощай. Наши пути расходятся навсегда.", "Farewell. We part for good.", "leave"),
        ("Later", "Поговорим позже.", "We will talk later.", None),
    ):
        graph["nodes"][5]["answers"].append(key)
        graph["nodes"].append(dict(key=key, kind="answer", locKey=key, text=dict(ru=ru, en=en),
                                   nextCues=[], expectedEffect=action or "close"))
        if action:
            story["roster"][key] = action
    return graph, story


def read_story(root, manifest):
    if "story" not in manifest:
        return {"schema": 1}
    story = json.loads((root / manifest["story"]).read_text(encoding="utf-8-sig"))
    if not isinstance(story, dict) or story.get("schema") != 1:
        raise ValueError("story.schema: expected 1")
    if "room" in story:
        raise ValueError("story.room: put the relative path in the project manifest")
    if "room" in manifest:
        story["room"] = json.loads((root / manifest["room"]).read_text(encoding="utf-8-sig"))
    return story


def keys(root, manifest):
    return ["Biography", "CustomPortrait", "TalkAbility", *companion_story.declarations(read_story(root, manifest))]


def check_prefab(prefab):
    if not isinstance(prefab, str) or not scaffold.GUID_RE.fullmatch(prefab):
        raise ValueError("identity.prefabAssetId: expected asset ID")
    bundles = Path(os.environ["WOTR_PATH"]) / "Bundles"
    if not (bundles / (prefab + ".unit")).is_file():
        locations = json.loads((bundles / "locationlist.json").read_text(encoding="utf-8-sig"))
        files = dict(zip(locations["m_Guids"], locations["m_Bundles"]))
        if not files.get(prefab, "").endswith(".unit") or not (bundles / files[prefab]).is_file():
            raise ValueError(f"identity.prefabAssetId: missing WotR unit bundle {prefab}")


def validate(root, manifest, spec, ids, dialog, index):
    story = read_story(root, manifest)
    if not all(key in ids for key in keys(root, manifest)):
        raise ValueError("registry: missing keys, run companion_project.py <manifest> --sync")
    if dialog["rootDialog"]["key"] != "Dialog":
        raise ValueError("dialog: expected recruitment root Dialog")
    nodes = {node["key"]: node["kind"] for node in dialog["nodes"]}
    if "CampDialog" in nodes and nodes["CampDialog"] != "dialog":
        raise ValueError("CampDialog: expected dialog")
    for key, action in companion_story.mapping(story.get("roster", {}), "story.roster"):
        if nodes.get(key) != "answer" or action not in ("reserve", "return", "leave"):
            raise ValueError(f"story.roster.{key}: expected answer and reserve, return or leave")
    for node in dialog["nodes"]:
        for action in node.get("onSelect", []):
            if action["type"] == "recruit_companion" and action["companion"] != "Companion":
                raise ValueError(f"dialog.{node['key']}: recruit must target Companion")
    ident = spec["identity"]
    meeting = spec["meeting"]
    posts = [dict(areaGuid=meeting["areaGuid"], position=meeting["position"], yaw=meeting.get("yaw", 0), when=meeting.get("when", {}),
                  role=meeting.get("role", "both")), *spec.get("posts", [])]
    for i, post in enumerate(posts):
        if not isinstance(post, dict) or post.get("role") not in ("meeting", "camp", "both"):
            raise ValueError(f"posts[{i}].role: expected meeting, camp or both")
        if not scaffold.GUID_RE.fullmatch(str(post.get("areaGuid", ""))):
            raise ValueError(f"posts[{i}].areaGuid: expected GUID")
        pos = post.get("position")
        if not isinstance(pos, list) or len(pos) != 3 or not all(
                type(n) in (int, float) and abs(n) < 1e7 for n in [*pos, post.get("yaw", 0)]):
            raise ValueError(f"posts[{i}].position/yaw: expected [x,y,z] and optional angle")
    if len(set(ids.values())) != len(ids):
        raise ValueError("registry: duplicate GUID")
    if index:
        check_prefab(ident["prefabAssetId"])
        with closing(sqlite3.connect(index.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            for key, guid in ids.items():
                if db.execute("SELECT 1 FROM objects WHERE guid=?", (guid,)).fetchone():
                    raise ValueError(f"registry.{key}: vanilla GUID collision {guid}")
            for i, post in enumerate(posts):
                if not db.execute("SELECT 1 FROM objects WHERE kind='BlueprintArea' AND guid=?", (post["areaGuid"],)).fetchone():
                    raise ValueError(f"posts[{i}].areaGuid: unknown WotR area")
    children = companion_story.dialog_children(dialog["transitions"])
    flag_keys = companion_story.validate(story, nodes, posts, index, children)
    if "ambush" in story:
        # Starting the encounter can be deferred or refused by the map. The answer must remain safe to retry.
        choices = {story["ambush"][key] for key in ("intervene", "cover", "rush")}
        for node in dialog["nodes"]:
            if node["key"] in choices and (node.get("showOnce") or node.get("onSelect")):
                raise ValueError(f"ambush: {node['key']} must be repeatable with an empty onSelect")
    if "endings" in story:
        story["epilogue"] = {**companion_story.EPILOGUE, **story.get("epilogue", {})}
    ends = companion_story.insertion_exits(story.get("insertions", {}), nodes, children)
    return dict(identity=ident, portraits="portraits" in manifest, posts=posts, story=story, ids=ids,
                flagKeys=flag_keys, insertionExits=ends)

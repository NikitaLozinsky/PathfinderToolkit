"""Read-only progress of an authored WotR project. Runtime-only conditions stay unknown."""
import json
from pathlib import Path

from companion_scaffold import REPO_ROOT
from story_atlas_save import _norm_guid, load_save_state


def roster(entities, guid):
    rows = [u for u in entities if isinstance(u, dict) and not u.get("DestroyMark") and
            (u.get("Descriptor") or {}).get("OriginalBlueprint") == guid]
    if len(rows) > 1:
        raise ValueError(f"party.json: conflicting OriginalBlueprint {guid}")
    if not rows:
        return {"role": "Absent", "instance": None}
    unit = rows[0]
    roles = [p.get("State") for p in (unit.get("Parts") or {}).get("m_Parts", [])
             if "UnitPartCompanion," in p.get("$type", "")]
    if len(roles) != 1:
        raise ValueError(f"party.json: expected one companion state for {guid}")
    return {"role": roles[0], "instance": unit.get("UniqueId")}


def match(rules, read):
    """Return true, false or unknown with a source for blocked/indeterminate branches."""
    unknown = None
    for field, value in rules.items():
        if field == "any":
            choices = [match(child, read) for child in value]
            if not any(ok for ok, _ in choices):
                reason = " / ".join(why for _, why in choices)
                if all(ok is False for ok, _ in choices):
                    return False, reason
                unknown = reason
            continue
        if field == "not":
            ok, why = match(value, read)
            if ok:
                return False, "not " + json.dumps(value, ensure_ascii=False)
            if ok is None:
                unknown = why
            continue
        pairs = ((k, True) for k in value) if isinstance(value, list) else (
            [(None, value)] if field in ("area", "chapter", "mythic", "alignment") else value.items())
        for key, expected in pairs:
            actual = read(field, key, expected)
            path = field + ("." + key if key else "")
            if actual is None:
                unknown = f"{path} not recorded or requires live game"
            elif not (expected.get("min", actual) <= actual <= expected.get("max", actual)
                      if isinstance(expected, dict) else actual == expected):
                return False, f"{path} = {actual}, expected {expected}"
    return (None, unknown) if unknown else (True, None)


def match_event(story, event, read):
    result = match(event.get("when", {}), read)
    if "travel" not in event or result[0] is False:
        return result
    room = story["room"]
    entering = event["travel"] == "enter"
    rules = [{"area": room["sourceArea"] if entering else "RoomArea"}]
    if entering:
        rules.append(room.get("access", {}))
    for rule in rules:
        ok, why = match(rule, read)
        if ok is False:
            return False, why
        if ok is None:
            result = None, why
    return result


def flag_value(story, flags, key):
    # WotR GetFlagValue returns zero even for a locked flag. Keep this separate from IsUnlocked.
    number = flags.get(key) or 0
    stages = story.get("stages", {}).get(key)
    if not stages:
        return number
    for name, stage in stages.items():
        if stage["value"] == number:
            return name
    raise ValueError(f"story.stages.{key} conflicts with flag value {number}")


def snapshot(project, save_id, repo=REPO_ROOT):
    saved = load_save_state("WOTR", save_id, Path(repo), companion=True)
    owner, ids = project["owner"], project["guids"]
    story = project["content"]["story"]
    mods = saved["mods"]
    if mods is not None and not isinstance(mods, list):
        raise ValueError("header.json.ModList.json: invalid mod list")
    entries = [m for m in mods or [] if m.get("modType") == "UmmMod" and m.get("Id") == owner]
    if len(entries) > 1:
        raise ValueError(f"header.json.ModList.json: duplicate {owner}")
    actor = roster(saved["entities"], ids["Companion"])
    result = dict(saveId=saved["saveId"], area=saved["area"], chapter=saved["chapter"],
                  installedVersion=entries[0].get("Version") if entries else None, actor=actor)
    if not entries and mods is not None:
        if actor["instance"]:
            raise ValueError(f"party.json contains {owner} but header.json.ModList.json does not")
        return dict(result, status="different_project")
    result["status"] = "recorded" if result["installedVersion"] else "unknown_version"
    for field in ("flags", "quests", "objectives"):
        rows = saved[field]
        result[field] = {key: rows[guid] for key, guid in ids.items() if guid in rows}
    raw = saved["raw_flags"]
    if not isinstance(raw, list):
        raise ValueError("player.json: expected an array of unlockable flags")
    seen = set()
    for row in raw:
        guid = _norm_guid(row.get("Key")) if isinstance(row, dict) else ""
        if not guid:
            continue
        if guid in ids.values():
            if guid in seen:
                raise ValueError(f"player.json: duplicate unlockable flag {guid}")
            if type(row.get("Value")) is not int or not -(2**31) <= row["Value"] < 2**31:
                raise ValueError(f"player.json: invalid flag value {guid}")
        seen.add(guid)
    for name in story.get("flags", []):
        flags = result["flags"]
        flags.setdefault(name, None)
        stages = story.get("stages", {}).get(name)
        if stages and flags[name] is not None:
            result.setdefault("stages", {})[name] = flag_value(story, flags, name)
    result["historyRecorded"] = [name for name, field in (("selected", "SelectedAnswers"), ("shown", "ShownCues"))
                                 if isinstance(saved["history"].get(field), list)]
    for field in ("answers", "cues"):
        result[field] = [key for key, guid in ids.items() if guid in saved[field]]
    banters = {_norm_guid(row["Key"]) for row in saved["banters"] or []}
    result["banters"] = [key for key, guid in ids.items() if guid in banters]

    def read(field, key, expected):
        guid = ids.get(key, key)
        if field == "area" and expected in ids and saved["area"] == ids[expected]:
            return expected
        if field in ("chapter", "area"):
            return saved[field]
        if field == "roster":
            role = roster(saved["entities"], guid)["role"]
            if expected in ("Alive", "Dead", "Present") and role not in ("Absent", "ExCompanion"):
                return None
            return role
        if field == "flags":
            return flag_value(story, result["flags"], key) if key in ids else saved["flags"].get(guid, 0)
        if field == "unlocked":
            return guid in seen
        if field in ("quests", "objectives"):
            return saved[field].get(guid, "None")
        if field == "etudes":
            state = saved["etudes"].get(guid, "None")
            return "Started" if state == "Playing" else state
        if field in ("selected", "shown"):
            history = "SelectedAnswers" if field == "selected" else "ShownCues"
            if isinstance(saved["history"].get(history), list):
                return guid in saved["answers" if field == "selected" else "cues"]
        if field == "banters" and saved["banters"] is not None:
            return guid in banters
        return None

    result["conditions"] = {}
    nodes = {node["key"]: node for node in project["dialog"]["nodes"]}
    for key, event in story.get("events", {}).items():
        passed, why = match_event(story, event, read)
        if ids.get("Played_" + key) in seen:
            passed, why = False, "Played_" + key
        node = nodes.get(event.get("node"))
        result["conditions"][key] = dict(matches=passed, reason=why, node=event.get("node"),
            source=f"{node['sourceFile']}:{node['sourceLine']}" if node else project["manifest"]["story"],
            trigger=event.get("trigger"))
    return result


def dossier(project, save_ids, repo=REPO_ROOT):
    if len(save_ids) not in (1, 2):
        raise ValueError("--dossier expects one or two save IDs")
    if "content" not in project or "story" not in project["manifest"]:
        raise ValueError("--dossier requires an author project with a story")
    snapshots = [snapshot(project, slot, repo) for slot in save_ids]
    report = dict(owner=project["owner"], source=project["manifest"]["story"],
                  rulesVersion=project["version"], snapshots=snapshots)
    if len(snapshots) == 2:
        a, b = snapshots
        report["changed"] = sorted(k for k in a.keys() | b.keys() if k != "saveId" and a.get(k) != b.get(k))
    return report

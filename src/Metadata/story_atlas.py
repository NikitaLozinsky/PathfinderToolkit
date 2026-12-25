"""Build and verify enriched local Story Atlas SQLite snapshots for WotR and Kingmaker."""
import argparse
from collections import deque
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
import msvcrt
import os
from pathlib import Path
import re
import sqlite3
import sys
from tempfile import TemporaryDirectory
import time

from api import ROOT
import story_atlas_query as saq
import story_atlas_save as sas

FORMAT = 2
CACHE = ROOT / "artifacts/story-atlas"
BLUEPRINTS_CACHE = ROOT / "artifacts/blueprints"
GUID_RE = re.compile(r"[0-9a-fA-F]{32}")
KM_REF_RE = re.compile(r"Blueprint:([0-9a-fA-F]{32}):.*", re.DOTALL)
WOTR_TYPE_PEEK = re.compile(rb'"\$type"\s*:\s*"[^",]+,\s*([A-Za-z0-9_+.]+)"')
MYTHIC_ETUDE_RE = re.compile(
    r"^(?:PlayerIs|Mythic)(?:Aeon|Angel|Azata|Demon|Devil|Dragon|GoldDragon|Legend|Lich|Locust|Swarm|Trickster)\b",
    re.IGNORECASE,
)

STATE_WRITER_ACTIONS = {
    "StartEtude",
    "CompleteEtude",
    "UnstartEtude",
    "UnlockFlag",
    "LockFlag",
    "IncrementFlagValue",
    "GiveObjective",
    "SetObjectiveStatus",
    "CompleteQuest",
    "RomanceIncrease",
    "RomanceSetMinimum",
    "RomanceSetMaximum",
    "RomanceLock",
    "UnlockCompanionStory",
    "KingdomActionStartEvent",
    "KingdomActionResolveEvent",
    "KingdomActionRemoveEvent",
}

DIALOG_KINDS = {
    "BlueprintDialog",
    "BlueprintCue",
    "BlueprintAnswer",
    "BlueprintAnswersList",
    "BlueprintCheck",
    "BlueprintCueSequence",
    "BlueprintSequenceExit",
    "BlueprintBookPage",
    "BlueprintBarkBanter",
    "PartyBantersCollection",
}
QUEST_KINDS = {
    "BlueprintQuest",
    "BlueprintQuestObjective",
    "BlueprintQuestGroups",
}
ETUDE_KINDS = {
    "BlueprintEtude",
    "BlueprintEtudeConflictingGroup",
}
FLAG_KINDS = {
    "BlueprintUnlockableFlag",
    "BlueprintRomanceCounter",
    "BlueprintCompanionStory",
}
CONTEXT_KINDS = {
    "BlueprintUnit",
    "Cutscene",
    "CommandStartDialog",
    "CommandAction",
    "Gate",
    "ActionsHolder",
    "ConditionsHolder",
    "BlueprintScriptZone",
    "BlueprintArea",
    "BlueprintAreaPart",
    "BlueprintAreaPreset",
    "BlueprintAreaTransition",
    "BlueprintRandomEncounter",
    "BlueprintCampingEncounter",
    "BlueprintKingdomEvent",
    "BlueprintKingdomProject",
    "BlueprintComponentList",
    "BlueprintLogicConnector",
    "BlueprintLocation",
    "BlueprintGlobalMapPoint",
    "BlueprintCrusadeEvent",
    "BlueprintPlayerUpgrader",
    "BlueprintMapObject",
    "BlueprintDialogReference",
}
ALL_TRACKED_KINDS = DIALOG_KINDS | QUEST_KINDS | ETUDE_KINDS | FLAG_KINDS | CONTEXT_KINDS

WOTR_ALWAYS_PARSE_PREFIXES = (
    "World/Dialogs/",
    "World/Quests/",
    "World/Etudes/",
    "World/Cutscenes/",
    "World/Encounters/",
    "World/Areas/",
    "World/Crusade/",
    "World/GlobalMaps/",
    "Units/Companions/",
    "Units/NPC/",
    "GlobalMaps/",
)

# Condition classification according to docs/STORY_ATLAS.md section 4.1
ZKS_CONDITIONS = {
    "EtudeStatus",
    "AnotherEtudeOfGroupIsPlaying",
    "FlagUnlocked",
    "FlagInRange",
    "FlagValue",
    "QuestStatus",
    "ObjectiveStatus",
    "DialogSeen",
    "CurrentAreaIs",
    "AreaVisited",
    "CurrentChapter",
    "IsCampaign",
    "CheckPassed",
    "CheckFailed",
}
CURRENT_DIALOG_CONDITIONS = {
    "AnswerSelected",
    "CueSeen",
    "AnswerListShown",
}
REACTIVITY_BY_CONDITION = {
    "AlignmentRequirement": ("runtime_only", "alignment"),
    "PlayerAlignmentIs": ("runtime_only", "alignment"),
    "MythicRequirement": ("runtime_only", "mythic"),
    "CheckPassed": ("zks", "skill"),
    "CheckFailed": ("zks", "skill"),
    "PcRace": ("runtime_only", "race"),
    "PcMale": ("runtime_only", "gender"),
    "UnitClass": ("runtime_only", "class"),
    "PlayerSignificantClassIs": ("runtime_only", "class"),
    "PlayerTopClassIs": ("runtime_only", "class"),
    "HasFact": ("runtime_only", "fact_deity_bg"),
    "HasBuff": ("runtime_only", "fact_deity_bg"),
    "CompanionInParty": ("runtime_only", "companion"),
    "CompanionIsDead": ("runtime_only", "companion"),
    "ItemsEnough": ("runtime_only", "item"),
    "ItemBlueprint": ("runtime_only", "item"),
    "KingdomStatCheck": ("runtime_only", "kingdom"),
    "KingdomLeaderIs": ("runtime_only", "kingdom"),
    "KingdomEventIsActive": ("runtime_only", "kingdom"),
    "KingdomBuffIsActive": ("runtime_only", "kingdom"),
    "KingdomRegionIsConquered": ("runtime_only", "kingdom"),
    "KingdomProjectIsAvailable": ("runtime_only", "kingdom"),
    "KingdomStatIsMaximum": ("runtime_only", "kingdom"),
    "KingdomArtisanState": ("runtime_only", "kingdom"),
}

TEXT_FIELDS = ("Text", "Title", "Description", "CompletionText", "Name", "DisplayName", "m_DisplayName", "LocalizedName")

SCHEMA_SQL = """
PRAGMA user_version = 2;

CREATE TABLE meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE issues (
    id       INTEGER PRIMARY KEY,
    severity TEXT NOT NULL,
    code     TEXT NOT NULL,
    path     TEXT,
    guid     TEXT,
    detail   TEXT NOT NULL
);

CREATE TABLE nodes (
    object_id   INTEGER PRIMARY KEY,
    guid        TEXT NOT NULL,
    name        TEXT NOT NULL COLLATE NOCASE,
    kind        TEXT NOT NULL,
    topic       TEXT NOT NULL,
    file        TEXT NOT NULL UNIQUE,
    deleted     INTEGER NOT NULL DEFAULT 0,
    parent_guid TEXT,
    dialog_guid TEXT,
    act_tag     TEXT,
    attrs_json  TEXT NOT NULL DEFAULT '{}'
);

CREATE TABLE texts (
    object_id INTEGER NOT NULL REFERENCES nodes(object_id),
    field     TEXT NOT NULL,
    loc_key   TEXT NOT NULL,
    ru        TEXT,
    en        TEXT,
    embedded  TEXT,
    PRIMARY KEY (object_id, field, loc_key)
);

CREATE VIRTUAL TABLE texts_fts USING fts5(
    object_id UNINDEXED,
    guid UNINDEXED,
    kind UNINDEXED,
    name,
    ru,
    en,
    tokenize = 'unicode61 remove_diacritics 2'
);

CREATE TABLE flow_edges (
    edge_id     INTEGER PRIMARY KEY,
    src_id      INTEGER NOT NULL REFERENCES nodes(object_id),
    dst_guid    TEXT NOT NULL,
    dst_id      INTEGER REFERENCES nodes(object_id),
    edge_kind   TEXT NOT NULL,
    order_idx   INTEGER NOT NULL,
    strategy    TEXT,
    field_path  TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'resolved'
);

CREATE TABLE struct_edges (
    edge_id     INTEGER PRIMARY KEY,
    src_id      INTEGER NOT NULL REFERENCES nodes(object_id),
    dst_guid    TEXT NOT NULL,
    dst_id      INTEGER REFERENCES nodes(object_id),
    rel         TEXT NOT NULL,
    order_idx   INTEGER NOT NULL DEFAULT 0,
    field_path  TEXT NOT NULL
);

CREATE TABLE condition_trees (
    tree_id     INTEGER PRIMARY KEY,
    owner_id    INTEGER NOT NULL REFERENCES nodes(object_id),
    slot        TEXT NOT NULL,
    operation   TEXT NOT NULL,
    ast_json    TEXT NOT NULL,
    formula     TEXT NOT NULL,
    has_unknown INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE condition_atoms (
    atom_id      INTEGER PRIMARY KEY,
    tree_id      INTEGER NOT NULL REFERENCES condition_trees(tree_id),
    owner_id     INTEGER NOT NULL REFERENCES nodes(object_id),
    slot         TEXT NOT NULL,
    cond_type    TEXT NOT NULL,
    negated      INTEGER NOT NULL DEFAULT 0,
    target_guid  TEXT,
    params_json  TEXT NOT NULL DEFAULT '{}',
    eval_support TEXT NOT NULL,
    reactivity   TEXT
);

CREATE TABLE action_trees (
    tree_id     INTEGER PRIMARY KEY,
    owner_id    INTEGER NOT NULL REFERENCES nodes(object_id),
    slot        TEXT NOT NULL,
    ast_json    TEXT NOT NULL,
    summary     TEXT NOT NULL
);

CREATE TABLE action_atoms (
    atom_id     INTEGER PRIMARY KEY,
    tree_id     INTEGER NOT NULL REFERENCES action_trees(tree_id),
    owner_id    INTEGER NOT NULL REFERENCES nodes(object_id),
    slot        TEXT NOT NULL,
    action_type TEXT NOT NULL,
    branch_kind TEXT NOT NULL DEFAULT 'always',
    target_guid TEXT,
    params_json TEXT NOT NULL DEFAULT '{}',
    field_path  TEXT NOT NULL
);

CREATE TABLE dialog_entries (
    entry_id    INTEGER PRIMARY KEY,
    dialog_guid TEXT NOT NULL,
    source_id   INTEGER NOT NULL REFERENCES nodes(object_id),
    entry_kind  TEXT NOT NULL,
    conditional INTEGER NOT NULL DEFAULT 0,
    field_path  TEXT NOT NULL
);

CREATE TABLE state_impact (
    impact_id    INTEGER PRIMARY KEY,
    state_guid   TEXT NOT NULL,
    state_kind   TEXT NOT NULL,
    actor_id     INTEGER NOT NULL REFERENCES nodes(object_id),
    actor_guid   TEXT NOT NULL,
    actor_name   TEXT NOT NULL,
    actor_kind   TEXT NOT NULL,
    dialog_guid  TEXT,
    act_tag      TEXT,
    role         TEXT NOT NULL,
    op_type      TEXT NOT NULL,
    slot         TEXT,
    conditional  INTEGER NOT NULL DEFAULT 0,
    negated      INTEGER NOT NULL DEFAULT 0,
    detail_json  TEXT NOT NULL DEFAULT '{}',
    is_epilogue  INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE reactivity_index (
    react_id     INTEGER PRIMARY KEY,
    owner_id     INTEGER NOT NULL REFERENCES nodes(object_id),
    owner_guid   TEXT NOT NULL,
    owner_name   TEXT NOT NULL,
    owner_kind   TEXT NOT NULL,
    dialog_guid  TEXT,
    act_tag      TEXT,
    category     TEXT NOT NULL,
    subtype      TEXT NOT NULL,
    target_guid  TEXT,
    target_name  TEXT,
    dc           INTEGER,
    detail_json  TEXT NOT NULL DEFAULT '{}'
);

CREATE TABLE injection_hooks (
    hook_id          INTEGER PRIMARY KEY,
    node_id          INTEGER NOT NULL REFERENCES nodes(object_id),
    node_guid        TEXT NOT NULL,
    node_name        TEXT NOT NULL,
    node_kind        TEXT NOT NULL,
    dialog_guid      TEXT,
    act_tag          TEXT,
    hook_kind        TEXT NOT NULL,
    existing_count   INTEGER NOT NULL DEFAULT 0,
    show_once        INTEGER NOT NULL DEFAULT 0,
    strategy         TEXT,
    incoming_refs    INTEGER NOT NULL DEFAULT 0,
    dependent_checks INTEGER NOT NULL DEFAULT 0,
    risk_level       TEXT NOT NULL,
    notes            TEXT NOT NULL DEFAULT ''
);
"""

INDEXES_SQL = """
CREATE INDEX idx_nodes_guid ON nodes(guid);
CREATE INDEX idx_nodes_kind ON nodes(kind, deleted);
CREATE INDEX idx_nodes_dialog ON nodes(dialog_guid);
CREATE INDEX idx_nodes_act ON nodes(act_tag, kind);
CREATE INDEX idx_nodes_parent ON nodes(parent_guid);
CREATE INDEX idx_texts_object ON texts(object_id);
CREATE INDEX idx_texts_key ON texts(loc_key);
CREATE INDEX idx_flow_src ON flow_edges(src_id, edge_kind, order_idx);
CREATE INDEX idx_flow_dst ON flow_edges(dst_guid, edge_kind);
CREATE INDEX idx_struct_src ON struct_edges(src_id, rel, order_idx);
CREATE INDEX idx_struct_dst ON struct_edges(dst_guid, rel);
CREATE INDEX idx_cond_trees_owner ON condition_trees(owner_id, slot);
CREATE INDEX idx_cond_atoms_owner ON condition_atoms(owner_id, slot);
CREATE INDEX idx_cond_atoms_target ON condition_atoms(target_guid, cond_type);
CREATE INDEX idx_cond_atoms_react ON condition_atoms(reactivity, cond_type);
CREATE INDEX idx_act_trees_owner ON action_trees(owner_id, slot);
CREATE INDEX idx_act_atoms_owner ON action_atoms(owner_id, slot);
CREATE INDEX idx_act_atoms_target ON action_atoms(target_guid, action_type);
CREATE INDEX idx_entries_dialog ON dialog_entries(dialog_guid, entry_kind);
CREATE INDEX idx_entries_source ON dialog_entries(source_id);
CREATE INDEX idx_impact_state ON state_impact(state_guid, role);
CREATE INDEX idx_impact_actor ON state_impact(actor_id, role);
CREATE INDEX idx_impact_epilogue ON state_impact(state_guid, is_epilogue);
CREATE INDEX idx_react_cat ON reactivity_index(category, subtype);
CREATE INDEX idx_react_dialog ON reactivity_index(dialog_guid, category);
CREATE INDEX idx_react_act ON reactivity_index(act_tag, category);
CREATE INDEX idx_react_target ON reactivity_index(target_guid);
CREATE INDEX idx_hooks_kind ON injection_hooks(hook_kind, risk_level);
CREATE INDEX idx_hooks_dialog ON injection_hooks(dialog_guid, hook_kind);
CREATE INDEX idx_hooks_node ON injection_hooks(node_guid);
"""


def linked(path: Path) -> bool:
    return path.is_symlink() or path.is_junction()


def sources(game: str):
    if game not in ("WOTR", "KM"):
        raise ValueError("invalid game")
    env_key = game + "_BLUEPRINTS"
    if env_key not in os.environ:
        raise KeyError(f"missing {env_key}")
    base = Path(os.environ[env_key]).absolute()
    root = base / "blueprints" if game == "WOTR" else base
    if linked(base) or linked(root) or not root.is_dir():
        raise ValueError("missing or linked blueprint root")
    loc = base / "graphify-out/localization.sqlite"
    if linked(loc.parent) or linked(loc) or not loc.is_file():
        loc = None
    return root, loc


def iter_files(game: str, directory: Path, extension: str, root: Path):
    with os.scandir(directory) as entries:
        ordered = sorted(entries, key=lambda e: e.name)
    for item in ordered:
        if item.name == "graphify-out":
            continue
        if item.is_symlink() or item.is_junction():
            yield Path(item.path), True
            continue
        if item.is_dir(follow_symlinks=False):
            # In Kingmaker top-level directories are full type names like Kingmaker.UnitLogic...BlueprintBuff.
            # Skip known non-story type directories to keep build and verify fast while always scanning unknown dirs.
            if game == "KM" and directory == root and "." in item.name:
                short_dir_kind = item.name.rsplit(".", 1)[-1]
                if short_dir_kind not in ALL_TRACKED_KINDS:
                    continue
            yield from iter_files(game, Path(item.path), extension, root)
        elif item.name.lower().endswith(extension) and item.is_file(follow_symlinks=False):
            yield Path(item.path), False


def short_type(raw_type) -> str:
    if not isinstance(raw_type, str) or not raw_type:
        return "Unknown"
    if "," in raw_type:
        left, right = [p.strip() for p in raw_type.split(",", 1)]
        if "." in left:
            return left.rsplit(".", 1)[-1]
        return right.rsplit(".", 1)[-1]
    return raw_type.rsplit(".", 1)[-1]


def extract_guid(game: str, value) -> str | None:
    if not isinstance(value, str) or not value:
        return None
    if game == "WOTR":
        if value.startswith("!bp_") and GUID_RE.fullmatch(value[4:]):
            return value[4:].lower()
        if GUID_RE.fullmatch(value):
            return value.lower()
        return None
    match = KM_REF_RE.fullmatch(value)
    if match:
        return match[1].lower()
    if GUID_RE.fullmatch(value):
        return value.lower()
    return None


def topic_for(kind: str) -> str:
    if kind in DIALOG_KINDS:
        return "dialog"
    if kind in QUEST_KINDS:
        return "quest"
    if kind in ETUDE_KINDS:
        return "etude"
    if kind in FLAG_KINDS:
        return "flag"
    return "context"


def act_tag_for(game: str, rel: str, name: str, data: dict) -> str:
    low = rel.lower()
    nlow = name.lower()
    if "epilogue" in low or "epilogue" in nlow:
        return "epilogues"
    if "interchapter" in low or "interchapter" in nlow:
        return "interchapters"
    for n in range(1, 7):
        if f"/dlc{n}" in low or f"dlc{n}_" in low or f"dlc{n}" in nlow:
            return f"dlc{n}"
    if "/companions/" in low or "companion" in low:
        return "companions"
    if "/crusade/" in low or "/kingdom/" in low:
        return "crusade" if game == "WOTR" else "kingdom"
    for ch in range(0, 7):
        if f"/c{ch}/" in low or f"/c{ch}_" in low or f"chapter0{ch}" in low or f"chapter{ch}" in low:
            return f"c{ch}"
    if "prologue" in low or "prologue" in nlow:
        return "c0"
    last_ch = data.get("m_LastChapter") if game == "WOTR" else data.get("LastChapter")
    if isinstance(last_ch, int) and 0 <= last_ch <= 6:
        return f"c{last_ch}"
    return "other"


def extract_texts(game: str, data: dict):
    found = []
    for field in TEXT_FIELDS:
        if field not in data:
            continue
        value = data[field]
        if isinstance(value, dict):
            shared = value.get("Shared")
            key = value.get("m_Key") or (shared.get("stringkey") if isinstance(shared, dict) else None)
            if isinstance(key, str) and key:
                found.append((field, key, None))
        elif isinstance(value, str) and value.startswith("LocalizedString:"):
            key, _, emb = value[16:].partition(":")
            if emb.startswith("[unknown key:"):
                emb = ""
            if key or emb:
                found.append((field, key or "", emb or None))
    return found


def should_parse_wotr(rel: str, raw: bytes) -> bool:
    if rel.startswith(WOTR_ALWAYS_PARSE_PREFIXES):
        return True
    match = WOTR_TYPE_PEEK.search(raw[:1024])
    if not match:
        return True
    kind = match.group(1).decode("ascii", errors="ignore").rsplit(".", 1)[-1]
    return kind in ALL_TRACKED_KINDS


def decode_doc(game: str, path: Path, rel: str, doc):
    if not isinstance(doc, dict):
        return None, ("warning", "unsupported", None, "root is not a JSON object")
    if game == "WOTR":
        data = doc.get("Data")
        guid = doc.get("AssetId")
        name = path.stem
        meta_obj = doc.get("Meta")
        deleted = 1 if (doc.get("ShadowDeleted") or (isinstance(meta_obj, dict) and meta_obj.get("ShadowDeleted"))) else 0
        if not isinstance(guid, str) or not GUID_RE.fullmatch(guid):
            return None, ("warning", "missing_guid", None, "missing or invalid AssetId")
        if not isinstance(data, dict):
            return None, ("warning", "unsupported", guid.lower(), "missing Data object")
        kind = short_type(data.get("$type"))
        if kind == "Unknown":
            return None, ("warning", "unknown_type", guid.lower(), "missing Data.$type")
        return (guid.lower(), name, kind, data, deleted), None

    # Kingmaker
    data = doc
    name, _, suffix_guid = path.stem.rpartition(".")
    internal = data.get("m_AssetGuid")
    guid = None
    if isinstance(suffix_guid, str) and GUID_RE.fullmatch(suffix_guid):
        guid = suffix_guid.lower()
    if isinstance(internal, str) and GUID_RE.fullmatch(internal):
        if guid and guid != internal.lower():
            return None, ("error", "guid_mismatch", guid, f"filename {guid} != m_AssetGuid {internal.lower()}")
        guid = internal.lower()
    if not guid:
        return None, ("warning", "missing_guid", None, "missing valid GUID in filename and m_AssetGuid")
    kind = short_type(data.get("$type"))
    if kind == "Unknown":
        return None, ("warning", "unknown_type", guid, "missing $type")
    if not name:
        name = str(data.get("name") or path.stem)
    return (guid, name, kind, data, 0), None


def normalize_alignment_shift(data: dict):
    sh = data.get("AlignmentShift")
    if not isinstance(sh, dict):
        return None
    val = sh.get("Value")
    if not isinstance(val, (int, float)) or val == 0:
        return None
    return {"direction": sh.get("Direction") or "TrueNeutral", "value": val}


def extract_attrs(game: str, kind: str, data: dict) -> dict:
    attrs = {}
    if kind == "BlueprintDialog":
        attrs["dialogType"] = data.get("Type") or "Common"
        attrs["turnPlayer"] = bool(data.get("TurnPlayer", True))
        attrs["turnFirstSpeaker"] = bool(data.get("TurnFirstSpeaker", True))
    elif kind in ("BlueprintCue", "BlueprintBookPage"):
        if data.get("ShowOnce"):
            attrs["showOnce"] = True
        if data.get("ShowOnceCurrentDialog"):
            attrs["showOnceCurrentDialog"] = True
        sp = data.get("Speaker")
        if isinstance(sp, dict):
            no_sp = bool(sp.get("NoSpeaker", False))
            attrs["noSpeaker"] = no_sp
            if not no_sp:
                sp_guid = extract_guid(game, sp.get("m_Blueprint") or sp.get("Blueprint"))
                if sp_guid:
                    attrs["speakerGuid"] = sp_guid
        lst = extract_guid(game, data.get("m_Listener") or data.get("Listener"))
        if lst:
            attrs["listenerGuid"] = lst
        shift = normalize_alignment_shift(data)
        if shift:
            attrs["alignmentShift"] = shift
    elif kind == "BlueprintAnswer":
        if data.get("ShowOnce"):
            attrs["showOnce"] = True
        if data.get("ShowOnceCurrentDialog"):
            attrs["showOnceCurrentDialog"] = True
        if data.get("RequireValidCue"):
            attrs["requireValidCue"] = True
        attrs["addToHistory"] = bool(data.get("AddToHistory", True))
        ar = data.get("AlignmentRequirement")
        if ar and ar not in ("None", "Any"):
            attrs["alignmentReq"] = ar
        mr = data.get("MythicRequirement")
        if mr and mr not in ("None", "Any"):
            attrs["mythicReq"] = mr
        shift = normalize_alignment_shift(data)
        if shift:
            attrs["alignmentShift"] = shift
        sc = data.get("ShowCheck")
        if isinstance(sc, dict) and sc.get("Type") not in (None, "Unknown"):
            attrs["showCheck"] = {"type": sc.get("Type"), "dc": sc.get("DC", 0)}
    elif kind == "BlueprintAnswersList":
        if data.get("ShowOnce"):
            attrs["showOnce"] = True
    elif kind == "BlueprintCheck":
        attrs["statType"] = data.get("Type") or "Unknown"
        attrs["dc"] = data.get("DC", 0)
        attrs["hidden"] = bool(data.get("Hidden", False))
        mods = data.get("DCModifiers")
        if isinstance(mods, list) and mods:
            attrs["dcModifiersCount"] = len(mods)
    elif kind == "BlueprintQuest":
        grp = data.get("m_Group") or data.get("Group")
        if grp:
            attrs["questGroup"] = grp
        qt = data.get("m_Type") or data.get("Type")
        if qt:
            attrs["questType"] = qt
        lc = data.get("m_LastChapter") if "m_LastChapter" in data else data.get("LastChapter")
        if isinstance(lc, int):
            attrs["lastChapter"] = lc
    elif kind == "BlueprintEtude":
        lap = extract_guid(game, data.get("m_LinkedAreaPart"))
        if lap:
            attrs["linkedAreaPart"] = lap
        if "m_Priority" in data:
            attrs["priority"] = data.get("m_Priority")
        if data.get("m_Synchronized"):
            attrs["synchronized"] = True
    return attrs


def condition_target_and_params(game: str, ctype: str, cond: dict):
    target = None
    params = {}
    # Find primary blueprint target field
    preferred_keys = (
        "m_Etude", "Etude",
        "m_ConditionFlag", "ConditionFlag", "m_Flag", "Flag", "flag",
        "m_Quest", "Quest",
        "m_QuestObjective", "QuestObjective", "m_Objective", "Objective",
        "m_Answer", "Answer",
        "m_Cue", "Cue",
        "m_Dialog", "Dialog",
        "m_AnswersList", "AnswersList",
        "m_Check", "Check",
        "m_Area", "Area",
        "m_Group", "Group",
        "m_Class", "Class",
        "m_Fact", "Fact",
        "m_Buff", "Buff",
        "m_companion", "companion", "Companion",
        "m_ItemToCheck", "ItemToCheck", "Item",
        "m_Campaign", "Campaign",
    )
    for k in preferred_keys:
        if k in cond:
            g = extract_guid(game, cond[k])
            if g:
                target = g
                break
    if target is None:
        # Fallback: first blueprint ref in top-level scalar fields
        for k, v in cond.items():
            if k in ("$type", "name", "$id"):
                continue
            g = extract_guid(game, v)
            if g:
                target = g
                break

    if ctype == "EtudeStatus":
        states = [s for s in ("NotStarted", "Started", "Playing", "CompletionInProgress", "Completed") if cond.get(s)]
        params["states"] = states
    elif ctype == "FlagUnlocked":
        if cond.get("SpecifiedValues"):
            params["values"] = cond["SpecifiedValues"]
        if cond.get("ExceptSpecifiedValues"):
            params["exceptValues"] = True
    elif ctype in ("FlagInRange", "FlagValue"):
        if "MinValue" in cond:
            params["min"] = cond["MinValue"]
        if "MaxValue" in cond:
            params["max"] = cond["MaxValue"]
    elif ctype in ("QuestStatus", "ObjectiveStatus"):
        if "State" in cond:
            params["state"] = cond["State"]
    elif ctype in CURRENT_DIALOG_CONDITIONS:
        params["currentDialog"] = bool(cond.get("CurrentDialog", False))
    elif ctype == "PcRace":
        if "Race" in cond:
            params["race"] = cond["Race"]
    elif ctype == "PlayerAlignmentIs":
        if "Alignment" in cond:
            params["alignment"] = cond["Alignment"]
    elif ctype in ("UnitClass", "PlayerSignificantClassIs", "PlayerTopClassIs"):
        if "MinLevel" in cond:
            params["minLevel"] = cond["MinLevel"]
    elif ctype in ("ItemsEnough", "ItemBlueprint"):
        if "Quantity" in cond:
            params["quantity"] = cond["Quantity"]
    elif ctype == "CurrentChapter":
        if "Chapter" in cond:
            params["chapter"] = cond["Chapter"]
    elif ctype == "CompanionInParty":
        for fk in ("MatchWhenActive", "MatchWhenDetached", "MatchWhenRemote", "MatchWhenEx"):
            if fk in cond:
                params[fk] = bool(cond[fk])
    return target, params


def classify_condition(ctype: str, params: dict):
    if ctype in CURRENT_DIALOG_CONDITIONS:
        ev = "unknown" if params.get("currentDialog") else "zks"
        return ev, None
    if ctype in REACTIVITY_BY_CONDITION:
        return REACTIVITY_BY_CONDITION[ctype]
    if ctype in ZKS_CONDITIONS:
        return "zks", None
    return "unknown", None


def parse_condition_checker(game: str, checker, atoms_out: list, inherited_neg: bool = False):
    if not isinstance(checker, dict):
        return None
    raw_list = checker.get("Conditions")
    if not isinstance(raw_list, list) or not raw_list:
        return None
    op = checker.get("Operation") or "And"
    if op not in ("And", "Or"):
        op = "And"
    children = []
    has_unknown = False
    for cond in raw_list:
        if not isinstance(cond, dict):
            continue
        ctype = short_type(cond.get("$type"))
        neg = bool(cond.get("Not", False))
        if ctype == "OrAndLogic":
            sub = parse_condition_checker(game, cond.get("ConditionsChecker"), atoms_out, inherited_neg ^ neg)
            if sub is not None:
                if neg:
                    sub = {"node": "not", "child": sub, "has_unknown": sub["has_unknown"]}
                if sub["has_unknown"]:
                    has_unknown = True
                children.append(sub)
            continue
        target, params = condition_target_and_params(game, ctype, cond)
        eval_support, reactivity = classify_condition(ctype, params)
        if eval_support != "zks":
            has_unknown = True
        leaf = {
            "node": "atom",
            "type": ctype,
            "not": neg,
            "effective_not": inherited_neg ^ neg,
            "target": target,
            "params": params,
            "eval": eval_support,
            "reactivity": reactivity,
            "has_unknown": eval_support != "zks",
        }
        atoms_out.append(leaf)
        children.append(leaf)
    if not children:
        return None
    return {"node": "group", "op": op, "children": children, "has_unknown": has_unknown}


def format_condition_formula(ast: dict, names: dict) -> str:
    kind = ast["node"]
    if kind == "not":
        return f"NOT({format_condition_formula(ast['child'], names)})"
    if kind == "group":
        parts = [format_condition_formula(c, names) for c in ast["children"]]
        if len(parts) == 1:
            return parts[0]
        return f"{ast['op'].upper()}({', '.join(parts)})"
    # atom
    ctype = ast["type"]
    target = ast.get("target")
    params = ast.get("params") or {}
    label = names.get(target, target[:8]) if target else ""
    extra = []
    if ctype == "EtudeStatus" and params.get("states"):
        extra.append("|".join(params["states"]))
    elif ctype in ("QuestStatus", "ObjectiveStatus") and params.get("state"):
        extra.append(str(params["state"]))
    elif ctype == "FlagUnlocked" and params.get("values"):
        pref = "!=" if params.get("exceptValues") else "="
        extra.append(pref + str(params["values"]))
    elif ctype in ("FlagInRange", "FlagValue"):
        extra.append(f"{params.get('min', '')}..{params.get('max', '')}")
    elif ctype in CURRENT_DIALOG_CONDITIONS and params.get("currentDialog"):
        extra.append("curDlg")
    elif "race" in params:
        label = str(params["race"])
    elif "alignment" in params:
        label = str(params["alignment"])
    elif "mythic" in params:
        label = str(params["mythic"])
    elif "chapter" in params:
        label = str(params["chapter"])
    arg = label
    if extra:
        arg = f"{label}={' '.join(extra)}" if label else " ".join(extra)
    core = f"{ctype}({arg})" if arg else f"{ctype}()"
    return f"NOT {core}" if ast.get("not") else core


def extract_action_target_and_params(game: str, atype: str, act: dict):
    target = None
    params = {}
    preferred = (
        "Etude", "m_Etude",
        "m_flag", "m_Flag", "Flag", "flag",
        "m_Objective", "Objective", "m_QuestObjective", "QuestObjective",
        "m_Quest", "Quest",
        "m_Dialogue", "Dialogue", "m_Dialog", "Dialog",
        "Cutscene", "m_Cutscene",
        "Holder", "m_Holder",
        "m_ItemToGive", "ItemToGive", "Item", "m_Item",
        "m_Location", "Location", "m_Area", "Area",
        "m_Romance", "Romance",
        "m_CompanionStory", "CompanionStory",
        "Event", "m_Event",
    )
    if atype == "Recruit":
        rec = act.get("Recruited")
        if isinstance(rec, list) and rec and isinstance(rec[0], dict):
            target = extract_guid(game, rec[0].get("m_CompanionBlueprint") or rec[0].get("CompanionBlueprint"))
            params["addToParty"] = bool(act.get("AddToParty", True))
    if target is None:
        for k in preferred:
            if k in act:
                g = extract_guid(game, act[k])
                if g:
                    target = g
                    break
    if atype == "SetObjectiveStatus" and "Status" in act:
        params["status"] = act["Status"]
    elif atype in ("UnlockFlag", "IncrementFlagValue"):
        val = act.get("flagValue", act.get("Value"))
        if isinstance(val, dict) and "Value" in val:
            val = val["Value"]
        if isinstance(val, (int, float)):
            params["value"] = val
        if "UnlockIfNot" in act:
            params["unlockIfNot"] = bool(act["UnlockIfNot"])
    elif atype == "GainExp":
        if "Encounter" in act:
            params["encounter"] = act["Encounter"]
        if "CR" in act:
            params["cr"] = act["CR"]
    elif atype in ("StartEtude", "CompleteEtude"):
        if act.get("Evaluate"):
            params["dynamicEvaluator"] = True
    elif atype == "StartDialog":
        if act.get("DialogEvaluator"):
            params["dynamicEvaluator"] = True
    return target, params


def parse_action_list(game: str, act_list, base_path: str, branch_kind: str, atoms_out: list, cond_atoms_out: list, entry_hits: list):
    if not isinstance(act_list, dict):
        return []
    raw_acts = act_list.get("Actions")
    if not isinstance(raw_acts, list) or not raw_acts:
        return []
    nodes = []
    for idx, act in enumerate(raw_acts):
        if not isinstance(act, dict):
            continue
        apath = f"{base_path}.Actions[{idx}]"
        atype = short_type(act.get("$type"))
        if atype == "Conditional":
            cond_ast = parse_condition_checker(game, act.get("ConditionsChecker"), cond_atoms_out)
            if_true = parse_action_list(game, act.get("IfTrue"), f"{apath}.IfTrue", "if_true", atoms_out, cond_atoms_out, entry_hits)
            if_false = parse_action_list(game, act.get("IfFalse"), f"{apath}.IfFalse", "if_false", atoms_out, cond_atoms_out, entry_hits)
            nodes.append({"node": "conditional", "cond": cond_ast, "if_true": if_true, "if_false": if_false})
            continue
        if atype == "RandomAction":
            subs = []
            for ridx, ritem in enumerate(act.get("Actions") or []):
                if isinstance(ritem, dict):
                    sub_acts = parse_action_list(game, ritem.get("Action") or ritem, f"{apath}.Actions[{ridx}]", "random", atoms_out, cond_atoms_out, entry_hits)
                    subs.extend(sub_acts)
            nodes.append({"node": "random", "actions": subs})
            continue

        target, params = extract_action_target_and_params(game, atype, act)
        atom = {
            "node": "action",
            "type": atype,
            "branch": branch_kind,
            "target": target,
            "params": params,
            "path": apath,
        }
        atoms_out.append(atom)
        nodes.append(atom)

        if atype == "StartDialog" and target:
            entry_hits.append((target, "start_dialog_action", 1 if branch_kind != "always" else 0, apath))

        # Nested action lists inside wrapper actions (e.g. ActionsAfterPartySelection, ActionsOnSpawn)
        for sub_key in ("ActionsAfterPartySelection", "ActionsOnSpawn", "ActionsOnSuccess", "ActionsOnFail", "OnSuccess", "OnFail", "Actions"):
            sub_val = act.get(sub_key)
            if isinstance(sub_val, dict) and isinstance(sub_val.get("Actions"), list):
                parse_action_list(game, sub_val, f"{apath}.{sub_key}", branch_kind, atoms_out, cond_atoms_out, entry_hits)
    return nodes


def summarize_actions(atoms: list, names: dict) -> str:
    if not atoms:
        return ""
    parts = []
    for a in atoms[:8]:
        t = a["type"]
        tgt = a.get("target")
        lbl = names.get(tgt, tgt[:8]) if tgt else ""
        pref = f"[{a['branch']}] " if a["branch"] != "always" else ""
        parts.append(f"{pref}{t}({lbl})" if lbl else f"{pref}{t}")
    if len(atoms) > 8:
        parts.append(f"+{len(atoms) - 8} more")
    return "; ".join(parts)


def extract_node_details(game: str, kind: str, data: dict):
    """Extract flow_edges, struct_edges, condition_trees, action_trees, and dialog_entries for one node."""
    prefix = "$.Data" if game == "WOTR" else "$"
    flow = []       # (dst_guid, edge_kind, order_idx, strategy, field_path)
    struct = []     # (dst_guid, rel, order_idx, field_path)
    conds = []      # (slot, ast, atoms)
    actions = []    # (slot, ast_nodes, atoms)
    entries = []    # (dialog_guid, entry_kind, conditional, field_path)

    def add_cue_selection(field_name: str, edge_kind: str):
        sel = data.get(field_name)
        if not isinstance(sel, dict):
            return
        strategy = sel.get("Strategy") or "First"
        cues = sel.get("Cues") or []
        if not isinstance(cues, list):
            return
        for idx, raw_ref in enumerate(cues):
            g = extract_guid(game, raw_ref)
            if g:
                flow.append((g, edge_kind, idx, strategy, f"{prefix}.{field_name}.Cues[{idx}]"))

    def add_ref_list(field_names, target_list, rel_or_kind: str, is_flow: bool):
        for fname in field_names:
            arr = data.get(fname)
            if isinstance(arr, list):
                for idx, raw_ref in enumerate(arr):
                    g = extract_guid(game, raw_ref)
                    if g:
                        fpath = f"{prefix}.{fname}[{idx}]"
                        if is_flow:
                            target_list.append((g, rel_or_kind, idx, None, fpath))
                        else:
                            target_list.append((g, rel_or_kind, idx, fpath))
                break

    def add_single_ref(field_names, target_list, rel_or_kind: str, is_flow: bool, order_idx: int = 0):
        for fname in field_names:
            if fname in data:
                g = extract_guid(game, data.get(fname))
                if g:
                    fpath = f"{prefix}.{fname}"
                    if is_flow:
                        target_list.append((g, rel_or_kind, order_idx, None, fpath))
                    else:
                        target_list.append((g, rel_or_kind, order_idx, fpath))
                break

    # 1. Flow & structural links by kind
    if kind == "BlueprintDialog":
        add_cue_selection("FirstCue", "first")
    elif kind == "BlueprintCue":
        add_ref_list(("Answers",), flow, "answer", True)
        add_cue_selection("Continue", "continue")
        sp = data.get("Speaker")
        if isinstance(sp, dict) and not sp.get("NoSpeaker"):
            sg = extract_guid(game, sp.get("m_Blueprint") or sp.get("Blueprint"))
            if sg:
                struct.append((sg, "speaker", 0, f"{prefix}.Speaker.{'m_Blueprint' if 'm_Blueprint' in sp else 'Blueprint'}"))
        add_single_ref(("m_Listener", "Listener"), struct, "listener", False)
    elif kind == "BlueprintAnswer":
        add_cue_selection("NextCue", "next")
    elif kind == "BlueprintAnswersList":
        add_ref_list(("Answers",), flow, "answer", True)
    elif kind == "BlueprintCheck":
        add_single_ref(("m_Success", "Success"), flow, "success", True, 0)
        add_single_ref(("m_Fail", "Fail"), flow, "fail", True, 1)
    elif kind == "BlueprintCueSequence":
        add_ref_list(("Cues",), flow, "cue", True)
        add_single_ref(("m_Exit", "Exit"), flow, "exit", True, 0)
    elif kind == "BlueprintSequenceExit":
        add_ref_list(("Answers",), flow, "answer", True)
        add_cue_selection("Continue", "continue")
    elif kind == "BlueprintBookPage":
        add_ref_list(("Cues",), flow, "cue", True)
        add_ref_list(("Answers",), flow, "answer", True)
    elif kind == "BlueprintQuest":
        add_ref_list(("m_Objectives", "Objectives"), struct, "objective", False)
    elif kind == "BlueprintQuestObjective":
        add_single_ref(("m_Quest", "Quest"), struct, "quest", False)
        add_ref_list(("m_Addendums", "Addendums"), struct, "addendum", False)
        add_ref_list(("m_NextObjectives", "NextObjectives"), struct, "next_objective", False)
    elif kind == "BlueprintEtude":
        add_single_ref(("m_Parent",), struct, "etude_parent", False)
        add_ref_list(("m_StartsWith",), struct, "starts_with", False)
        add_ref_list(("m_StartsOnComplete",), struct, "starts_on_complete", False)
        add_ref_list(("m_ConflictingGroups",), struct, "conflict_group", False)
        add_single_ref(("m_LinkedAreaPart",), struct, "linked_area_part", False)

    # 2. Condition slots
    for slot in ("Conditions", "ShowConditions", "SelectConditions", "ActivationCondition", "CompletionCondition", "EntryCondition"):
        if slot in data and isinstance(data[slot], dict):
            atoms = []
            ast = parse_condition_checker(game, data[slot], atoms)
            if ast is not None:
                conds.append((slot, ast, atoms))

    # Scalar answer requirements as explicit Requirement condition tree (for reactivity & uniform queries)
    if kind == "BlueprintAnswer":
        req_children = []
        req_atoms = []
        ar = data.get("AlignmentRequirement")
        if ar and ar not in ("None", "Any"):
            atom = {"node": "atom", "type": "AlignmentRequirement", "not": False, "target": None,
                    "params": {"alignment": ar}, "eval": "runtime_only", "reactivity": "alignment", "has_unknown": True}
            req_children.append(atom)
            req_atoms.append(atom)
        mr = data.get("MythicRequirement")
        if mr and mr not in ("None", "Any"):
            atom = {"node": "atom", "type": "MythicRequirement", "not": False, "target": None,
                    "params": {"mythic": mr}, "eval": "runtime_only", "reactivity": "mythic", "has_unknown": True}
            req_children.append(atom)
            req_atoms.append(atom)
        if req_children:
            conds.append(("Requirement", {"node": "group", "op": "And", "children": req_children, "has_unknown": True}, req_atoms))

    # BlueprintCheck DCModifiers conditions
    if kind == "BlueprintCheck" and isinstance(data.get("DCModifiers"), list):
        for idx, mod in enumerate(data["DCModifiers"]):
            if isinstance(mod, dict) and isinstance(mod.get("Conditions"), dict):
                atoms = []
                ast = parse_condition_checker(game, mod["Conditions"], atoms)
                if ast is not None:
                    conds.append((f"DCModifier[{idx}]", ast, atoms))

    # 3. Action slots
    def process_action_slot(slot_name: str, act_list_obj, slot_path: str, initial_branch: str = "always"):
        a_atoms = []
        c_atoms = []
        e_hits = []
        ast_nodes = parse_action_list(game, act_list_obj, slot_path, initial_branch, a_atoms, c_atoms, e_hits)
        if ast_nodes:
            actions.append((slot_name, ast_nodes, a_atoms))
        if c_atoms:
            conds.append((f"{slot_name}.Conditional", {"node": "group", "op": "And", "children": c_atoms, "has_unknown": any(x["has_unknown"] for x in c_atoms)}, c_atoms))
        for dlg_guid, ekind, is_cond, fpath in e_hits:
            mapped_kind = ekind
            if kind == "BlueprintAreaTransition":
                mapped_kind = "area_transition"
            elif kind == "BlueprintScriptZone":
                mapped_kind = "script_zone"
            elif kind == "BlueprintCampingEncounter":
                mapped_kind = "camping_encounter"
            entries.append((dlg_guid, mapped_kind, is_cond, fpath))

    for slot in ("OnShow", "OnStop", "OnSelect", "StartActions", "FinishActions", "ReplaceActions", "OnComplete", "OnFail", "EnterActions", "ExitActions", "Action", "Actions"):
        val = data.get(slot)
        if isinstance(val, dict) and isinstance(val.get("Actions"), list):
            process_action_slot(slot, val, f"{prefix}.{slot}")

    # BlueprintAreaTransition.m_Actions (list of ActionList wrappers in WotR/KM)
    if isinstance(data.get("m_Actions"), list):
        for idx, item in enumerate(data["m_Actions"]):
            if isinstance(item, dict) and isinstance(item.get("Actions"), dict):
                process_action_slot(f"m_Actions[{idx}]", item["Actions"], f"{prefix}.m_Actions[{idx}].Actions")

    # 4. Components (DialogOnClick, EtudePlayTrigger, Etude dialog fields, etc.)
    comps = data.get("Components")
    if isinstance(comps, list):
        for idx, comp in enumerate(comps):
            if not isinstance(comp, dict):
                continue
            ctype = short_type(comp.get("$type"))
            cpath = f"{prefix}.Components[{idx}]"
            if ctype == "DialogOnClick":
                dg = extract_guid(game, comp.get("m_Dialog") or comp.get("Dialog"))
                if dg:
                    entries.append((dg, "dialog_on_click", 0, f"{cpath}.{'m_Dialog' if 'm_Dialog' in comp else 'Dialog'}"))
            elif kind == "BlueprintEtude":
                for df in ("m_Dialog", "Dialog"):
                    dg = extract_guid(game, comp.get(df))
                    if dg:
                        entries.append((dg, "etude_dialog", 0, f"{cpath}.{df}"))
            if isinstance(comp.get("Conditions"), dict):
                atoms = []
                ast = parse_condition_checker(game, comp["Conditions"], atoms)
                if ast is not None:
                    conds.append((f"Component[{idx}].Conditions", ast, atoms))
            has_comp_cond = bool(isinstance(comp.get("Conditions"), dict) and comp["Conditions"].get("Conditions"))
            for akey in ("Actions", "OnStart", "OnComplete", "NoDialogActions"):
                if isinstance(comp.get(akey), dict) and isinstance(comp[akey].get("Actions"), list):
                    process_action_slot(f"Component[{idx}].{akey}", comp[akey], f"{cpath}.{akey}", "if_true" if has_comp_cond else "always")

    # 5. Direct dialog entry points on non-action objects
    if kind == "CommandStartDialog":
        dg = extract_guid(game, data.get("m_Dialog") or data.get("Dialog"))
        if dg:
            has_ec = bool(isinstance(data.get("EntryCondition"), dict) and data["EntryCondition"].get("Conditions"))
            entries.append((dg, "command_start_dialog", 1 if has_ec else 0, f"{prefix}.{'m_Dialog' if 'm_Dialog' in data else 'Dialog'}"))
    elif kind in ("Gate", "Cutscene"):
        tracks = data.get("m_Tracks")
        if isinstance(tracks, list):
            for ti, tr in enumerate(tracks):
                if not isinstance(tr, dict):
                    continue
                cmds = tr.get("m_Commands")
                if not isinstance(cmds, list):
                    continue
                for ci, cmd in enumerate(cmds):
                    if isinstance(cmd, dict) and short_type(cmd.get("$type")) == "CommandStartDialog":
                        dg = extract_guid(game, cmd.get("m_Dialog") or cmd.get("Dialog"))
                        if dg:
                            entries.append((dg, "command_start_dialog", 0, f"{prefix}.m_Tracks[{ti}].m_Commands[{ci}].{'m_Dialog' if 'm_Dialog' in cmd else 'Dialog'}"))
    elif kind == "BlueprintRandomEncounter":
        dg = extract_guid(game, data.get("m_BookEvent") or data.get("BookEvent"))
        if dg:
            entries.append((dg, "book_event", 0, f"{prefix}.{'m_BookEvent' if 'm_BookEvent' in data else 'BookEvent'}"))
    elif kind == "BlueprintKingdomEvent":
        # EventAISolution or Resolution dialogs in KM
        def walk_kingdom_dialogs(obj, path_str):
            if isinstance(obj, dict):
                for k, v in obj.items():
                    if k in ("Dialog", "m_Dialog", "Dialogue", "m_Dialogue"):
                        dg = extract_guid(game, v)
                        if dg:
                            entries.append((dg, "kingdom_event", 0, f"{path_str}.{k}"))
                    else:
                        walk_kingdom_dialogs(v, f"{path_str}.{k}")
            elif isinstance(obj, list):
                for i, v in enumerate(obj):
                    walk_kingdom_dialogs(v, f"{path_str}[{i}]")
        walk_kingdom_dialogs(data, prefix)

    return flow, struct, conds, actions, entries


def scan_and_import(game: str, db=None, cancel=None):
    root, loc = sources(game)
    digest = hashlib.sha256(f"story_atlas:{game}:{FORMAT}".encode())
    if loc:
        with loc.open("rb") as stream:
            digest.update(hashlib.file_digest(stream, "sha256").digest())
    counts = dict(found=0, parsed=0, skipped_non_story=0, unsupported=0, damaged=0, skipped_links=0, deleted=0)
    ext = ".jbp" if game == "WOTR" else ".json"

    for path, is_link in iter_files(game, root, ext, root):
        if cancel and cancel():
            raise KeyboardInterrupt
        rel = path.relative_to(root).as_posix()
        digest.update(rel.encode() + b"\0")
        if is_link:
            digest.update(b"link")
            counts["skipped_links"] += 1
            if db is not None:
                db.execute("INSERT INTO issues(severity,code,path,guid,detail) VALUES(?,?,?,?,?)",
                           ("warning", "skipped_link", rel, None, "symlink or junction skipped"))
            continue
        counts["found"] += 1
        if counts["found"] % 10000 == 0:
            print(f"story_atlas {game} {'import' if db else 'verify'} {counts['found']}", file=sys.stderr, flush=True)
        raw = path.read_bytes()
        digest.update(hashlib.sha256(raw).digest())
        if db is None:
            continue

        if game == "WOTR" and not should_parse_wotr(rel, raw):
            counts["skipped_non_story"] += 1
            continue

        try:
            doc = json.loads(raw)
        except (ValueError, RecursionError) as exc:
            counts["damaged"] += 1
            db.execute("INSERT INTO issues(severity,code,path,guid,detail) VALUES(?,?,?,?,?)",
                       ("error", "damaged_json", rel, None, str(exc)[:200]))
            continue

        decoded, err = decode_doc(game, path, rel, doc)
        if err is not None:
            counts["unsupported"] += 1
            sev, code, err_guid, detail = err
            db.execute("INSERT INTO issues(severity,code,path,guid,detail) VALUES(?,?,?,?,?)",
                       (sev, code, rel, err_guid, detail))
            continue

        guid, name, kind, data, deleted = decoded
        if kind not in ALL_TRACKED_KINDS:
            counts["skipped_non_story"] += 1
            continue

        if deleted:
            counts["deleted"] += 1
        parent_guid = extract_guid(game, data.get("ParentAsset"))
        topic = topic_for(kind)
        act_tag = act_tag_for(game, rel, name, data)
        attrs = extract_attrs(game, kind, data)

        oid = db.execute(
            "INSERT INTO nodes(guid,name,kind,topic,file,deleted,parent_guid,dialog_guid,act_tag,attrs_json) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (guid, name, kind, topic, rel, deleted, parent_guid, guid if kind == "BlueprintDialog" else None, act_tag, json.dumps(attrs, ensure_ascii=False)),
        ).lastrowid

        for field, loc_key, emb in extract_texts(game, data):
            db.execute(
                "INSERT OR IGNORE INTO texts(object_id,field,loc_key,ru,en,embedded) VALUES(?,?,?,?,?,?)",
                (oid, field, loc_key, None, None, emb),
            )

        flow, struct, conds, actions, entries = extract_node_details(game, kind, data)
        if flow:
            db.executemany(
                "INSERT INTO flow_edges(src_id,dst_guid,edge_kind,order_idx,strategy,field_path) VALUES(?,?,?,?,?,?)",
                [(oid, *f) for f in flow],
            )
        if struct:
            db.executemany(
                "INSERT INTO struct_edges(src_id,dst_guid,rel,order_idx,field_path) VALUES(?,?,?,?,?)",
                [(oid, *s) for s in struct],
            )
        for slot, ast, atoms in conds:
            tid = db.execute(
                "INSERT INTO condition_trees(owner_id,slot,operation,ast_json,formula,has_unknown) VALUES(?,?,?,?,?,?)",
                (oid, slot, ast.get("op", "And"), json.dumps(ast, ensure_ascii=False), "", 1 if ast.get("has_unknown") else 0),
            ).lastrowid
            db.executemany(
                "INSERT INTO condition_atoms(tree_id,owner_id,slot,cond_type,negated,target_guid,params_json,eval_support,reactivity) VALUES(?,?,?,?,?,?,?,?,?)",
                [
                    (tid, oid, slot, a["type"], 1 if a.get("effective_not", a["not"]) else 0, a["target"],
                     json.dumps(a["params"], ensure_ascii=False), a["eval"], a["reactivity"])
                    for a in atoms
                ],
            )
        for slot, ast_nodes, atoms in actions:
            tid = db.execute(
                "INSERT INTO action_trees(owner_id,slot,ast_json,summary) VALUES(?,?,?,?)",
                (oid, slot, json.dumps(ast_nodes, ensure_ascii=False), ""),
            ).lastrowid
            db.executemany(
                "INSERT INTO action_atoms(tree_id,owner_id,slot,action_type,branch_kind,target_guid,params_json,field_path) VALUES(?,?,?,?,?,?,?,?)",
                [
                    (tid, oid, slot, a["type"], a["branch"], a["target"],
                     json.dumps(a["params"], ensure_ascii=False), a["path"])
                    for a in atoms
                ],
            )
        if entries:
            db.executemany(
                "INSERT INTO dialog_entries(dialog_guid,source_id,entry_kind,conditional,field_path) VALUES(?,?,?,?,?)",
                [(dg, oid, ek, is_c, fp) for dg, ek, is_c, fp in entries],
            )
        counts["parsed"] += 1

    if not counts["found"]:
        raise ValueError("empty dump")
    return digest.hexdigest(), counts, loc


def postprocess(db: sqlite3.Connection, loc: Path | None):
    # 1. Attach localization and fill RU/EN
    if loc:
        db.commit()
        db.execute("ATTACH DATABASE ? AS loc", (loc.as_uri() + "?mode=ro",))
        db.execute("""
            UPDATE texts
            SET ru = COALESCE((SELECT ru FROM loc.translations t WHERE t.key = texts.loc_key), ru),
                en = COALESCE((SELECT en FROM loc.translations t WHERE t.key = texts.loc_key), en)
            WHERE loc_key <> ''
        """)
        db.commit()
        db.execute("DETACH DATABASE loc")

    # 2. Build GUID -> list of object_ids and names
    guid_ids: dict[str, list[int]] = {}
    guid_names: dict[str, str] = {}
    id_info: dict[int, tuple[str, str, str, int, str | None]] = {}
    for oid, guid, name, kind, deleted, parent_guid in db.execute(
        "SELECT object_id, guid, name, kind, deleted, parent_guid FROM nodes"
    ):
        guid_ids.setdefault(guid, []).append(oid)
        if guid not in guid_names or not deleted:
            guid_names[guid] = name
        id_info[oid] = (guid, name, kind, deleted, parent_guid)

    # Record ambiguous GUIDs in issues
    ambiguous_count = 0
    for guid, oids in guid_ids.items():
        if guid and len(oids) > 1:
            ambiguous_count += 1
            db.execute(
                "INSERT INTO issues(severity,code,path,guid,detail) VALUES(?,?,?,?,?)",
                ("warning", "ambiguous_guid", None, guid, f"{len(oids)} definitions share GUID {guid}"),
            )

    # 3. Resolve flow_edges.dst_id & status, and struct_edges.dst_id
    flow_updates = []
    outgoing_flow: dict[int, list[int]] = {}
    for eid, src_id, dst_guid in db.execute("SELECT edge_id, src_id, dst_guid FROM flow_edges"):
        matches = guid_ids.get(dst_guid, [])
        if len(matches) == 1:
            flow_updates.append((matches[0], "resolved", eid))
            outgoing_flow.setdefault(src_id, []).append(matches[0])
        elif len(matches) > 1:
            flow_updates.append((matches[0], "ambiguous", eid))
            outgoing_flow.setdefault(src_id, []).extend(matches)
        else:
            flow_updates.append((None, "missing", eid))
    db.executemany("UPDATE flow_edges SET dst_id=?, status=? WHERE edge_id=?", flow_updates)

    struct_updates = []
    for eid, dst_guid in db.execute("SELECT edge_id, dst_guid FROM struct_edges"):
        matches = guid_ids.get(dst_guid, [])
        if matches:
            struct_updates.append((matches[0], eid))
    db.executemany("UPDATE struct_edges SET dst_id=? WHERE edge_id=?", struct_updates)

    # 4. Compute dialog_guid for all dialog-topic nodes via BFS from BlueprintDialog + ParentAsset fallback
    dialog_map: dict[int, str] = {}
    queue = deque()
    for oid, (guid, _name, kind, _deleted, _parent) in id_info.items():
        if kind == "BlueprintDialog":
            dialog_map[oid] = guid
            queue.append((oid, guid))
    while queue:
        cur, dguid = queue.popleft()
        for nxt in outgoing_flow.get(cur, ()):
            if nxt not in dialog_map:
                dialog_map[nxt] = dguid
                queue.append((nxt, dguid))

    # Fallback via ParentAsset chain (with cycle guard)
    for oid, (guid, _name, kind, _deleted, parent_guid) in id_info.items():
        if oid in dialog_map or kind not in DIALOG_KINDS:
            continue
        seen = {guid}
        cur_p = parent_guid
        found_d = None
        while cur_p and cur_p not in seen:
            seen.add(cur_p)
            pids = guid_ids.get(cur_p)
            if not pids:
                break
            p_oid = pids[0]
            if p_oid in dialog_map:
                found_d = dialog_map[p_oid]
                break
            p_guid, _pn, p_kind, _pd, p_parent = id_info[p_oid]
            if p_kind == "BlueprintDialog":
                found_d = p_guid
                break
            cur_p = p_parent
        if found_d:
            dialog_map[oid] = found_d

    db.executemany("UPDATE nodes SET dialog_guid=? WHERE object_id=?", [(dg, oid) for oid, dg in dialog_map.items()])

    # 5. Render readable formulas in condition_trees and summaries in action_trees
    cond_updates = []
    for tid, ast_json in db.execute("SELECT tree_id, ast_json FROM condition_trees"):
        ast = json.loads(ast_json)
        cond_updates.append((format_condition_formula(ast, guid_names), tid))
    db.executemany("UPDATE condition_trees SET formula=? WHERE tree_id=?", cond_updates)

    act_by_tree: dict[int, list[dict]] = {}
    for tid, atype, branch, target in db.execute("SELECT tree_id, action_type, branch_kind, target_guid FROM action_atoms ORDER BY atom_id"):
        act_by_tree.setdefault(tid, []).append({"type": atype, "branch": branch, "target": target})
    db.executemany(
        "UPDATE action_trees SET summary=? WHERE tree_id=?",
        [(summarize_actions(atoms, guid_names), tid) for tid, atoms in act_by_tree.items()],
    )

    # 6. Populate FTS5 table
    db.execute("""
        INSERT INTO texts_fts(object_id, guid, kind, name, ru, en)
        SELECT n.object_id, n.guid, n.kind, n.name,
               GROUP_CONCAT(COALESCE(t.ru, ''), ' '),
               GROUP_CONCAT(COALESCE(t.en, t.embedded, ''), ' ')
        FROM nodes n
        LEFT JOIN texts t ON t.object_id = n.object_id
        GROUP BY n.object_id
    """)

    # 7. Populate analytical views (25.1.3: state_impact, reactivity_index, injection_hooks)
    build_analytical_views(db, guid_names)

    # 8. Create secondary indexes
    db.executescript(INDEXES_SQL)
    return ambiguous_count


def is_epilogue_node(act_tag: str | None, file_path: str, dialog_guid: str | None, epilogue_dialogs: set[str]) -> int:
    if act_tag == "epilogues":
        return 1
    if dialog_guid and dialog_guid in epilogue_dialogs:
        return 1
    if "epilogue" in file_path.lower():
        return 1
    return 0


def build_analytical_views(db: sqlite3.Connection, guid_names: dict[str, str]):
    node_meta: dict[int, tuple[str, str, str, str | None, str | None, str, int, dict]] = {}
    guid_kind: dict[str, str] = {}
    epilogue_dialogs: set[str] = set()
    for oid, guid, name, kind, file_path, deleted, dialog_guid, act_tag, attrs_json in db.execute(
        "SELECT object_id, guid, name, kind, file, deleted, dialog_guid, act_tag, attrs_json FROM nodes"
    ):
        attrs = json.loads(attrs_json) if attrs_json else {}
        node_meta[oid] = (guid, name, kind, dialog_guid, act_tag, file_path, deleted, attrs)
        if guid and (guid not in guid_kind or not deleted):
            guid_kind[guid] = kind
        if kind == "BlueprintDialog" and (act_tag == "epilogues" or "epilogue" in file_path.lower() or "epilogue" in name.lower()):
            epilogue_dialogs.add(guid)

    # --- 1. state_impact ---
    impact_rows = []
    # 1a. Writers from action_atoms (preserving conditional=1 for IfTrue/IfFalse/Random)
    for owner_id, slot, atype, branch_kind, target_guid, params_json in db.execute(
        "SELECT owner_id, slot, action_type, branch_kind, target_guid, params_json FROM action_atoms WHERE target_guid IS NOT NULL"
    ):
        if atype not in STATE_WRITER_ACTIONS:
            continue
        meta = node_meta.get(owner_id)
        if not meta or meta[6]:
            continue
        aguid, aname, akind, adlg, aact, afile, _, _ = meta
        skind = guid_kind.get(target_guid, "Unknown")
        cond_flag = 1 if branch_kind != "always" else 0
        detail = json.loads(params_json) if params_json else {}
        detail["branch"] = branch_kind
        impact_rows.append((
            target_guid, skind, owner_id, aguid, aname, akind, adlg, aact,
            "writer", atype, slot, cond_flag, 0, json.dumps(detail, ensure_ascii=False),
            is_epilogue_node(aact, afile, adlg, epilogue_dialogs),
        ))

    # 1b. Readers from condition_atoms
    for owner_id, slot, ctype, negated, target_guid, params_json in db.execute(
        "SELECT owner_id, slot, cond_type, negated, target_guid, params_json FROM condition_atoms WHERE target_guid IS NOT NULL"
    ):
        meta = node_meta.get(owner_id)
        if not meta or meta[6]:
            continue
        aguid, aname, akind, adlg, aact, afile, _, _ = meta
        skind = guid_kind.get(target_guid, "Unknown")
        impact_rows.append((
            target_guid, skind, owner_id, aguid, aname, akind, adlg, aact,
            "reader", ctype, slot, 0, int(negated), params_json or "{}",
            is_epilogue_node(aact, afile, adlg, epilogue_dialogs),
        ))

    # 1c. Conflict groups and etude/quest lifecycle from struct_edges
    group_counts: dict[str, int] = {}
    for dst_guid, cnt in db.execute("SELECT dst_guid, COUNT(*) FROM struct_edges WHERE rel='conflict_group' GROUP BY dst_guid"):
        group_counts[dst_guid] = cnt

    etude_conflict_count: dict[int, int] = {}
    for src_id, dst_guid, rel in db.execute(
        "SELECT src_id, dst_guid, rel FROM struct_edges WHERE rel IN ('conflict_group','starts_with','starts_on_complete','etude_parent','objective')"
    ):
        meta = node_meta.get(src_id)
        if not meta or meta[6]:
            continue
        aguid, aname, akind, adlg, aact, afile, _, _ = meta
        if rel == "conflict_group":
            etude_conflict_count[src_id] = etude_conflict_count.get(src_id, 0) + 1
            peers = max(0, group_counts.get(dst_guid, 1) - 1)
            detail = {"groupGuid": dst_guid, "groupName": guid_names.get(dst_guid, dst_guid[:8]), "peerCount": peers}
            impact_rows.append((
                aguid, akind, src_id, aguid, aname, akind, adlg, aact,
                "conflict_group", "conflict_group", "m_ConflictingGroups", 0, 0,
                json.dumps(detail, ensure_ascii=False),
                is_epilogue_node(aact, afile, adlg, epilogue_dialogs),
            ))
        else:
            skind = guid_kind.get(dst_guid, "Unknown")
            impact_rows.append((
                dst_guid, skind, src_id, aguid, aname, akind, adlg, aact,
                "lifecycle", rel, rel, 0, 0, "{}",
                is_epilogue_node(aact, afile, adlg, epilogue_dialogs),
            ))

    db.executemany(
        """INSERT INTO state_impact(
               state_guid, state_kind, actor_id, actor_guid, actor_name, actor_kind,
               dialog_guid, act_tag, role, op_type, slot, conditional, negated, detail_json, is_epilogue
           ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        impact_rows,
    )

    # --- 2. reactivity_index ---
    react_rows = []
    # 2a. Condition-based reactivity + mythic PlayerIs* / Mythic* etude checks
    for owner_id, slot, ctype, negated, target_guid, params_json, reactivity in db.execute(
        "SELECT owner_id, slot, cond_type, negated, target_guid, params_json, reactivity FROM condition_atoms"
    ):
        meta = node_meta.get(owner_id)
        if not meta or meta[6]:
            continue
        oguid, oname, okind, odlg, oact, _, _, _ = meta
        cat = reactivity
        tname = guid_names.get(target_guid) if target_guid else None
        params = json.loads(params_json) if params_json else {}
        if cat is None and ctype == "EtudeStatus" and tname and MYTHIC_ETUDE_RE.match(tname):
            cat = "mythic"
        if not cat:
            continue
        if ctype == "MythicRequirement":
            subtype = str(params.get("mythic") or ctype)
        elif ctype == "AlignmentRequirement":
            subtype = str(params.get("alignment") or ctype)
        elif ctype == "PlayerAlignmentIs":
            subtype = str(params.get("alignment") or ctype)
        elif ctype == "PcRace":
            subtype = f"PcRace:{params.get('race', 'Unknown')}"
        elif ctype == "EtudeStatus" and tname:
            subtype = tname
        elif tname:
            subtype = f"{ctype}:{tname}"
        else:
            subtype = ctype
        detail = dict(params, slot=slot, condType=ctype, negated=bool(negated))
        react_rows.append((
            owner_id, oguid, oname, okind, odlg, oact,
            cat, subtype, target_guid, tname, None, json.dumps(detail, ensure_ascii=False),
        ))

    # 2b. Node-level reactivity: BlueprintCheck, Answer.ShowCheck, AlignmentShift
    for oid, (oguid, oname, okind, odlg, oact, _, deleted, attrs) in node_meta.items():
        if deleted:
            continue
        if okind == "BlueprintCheck":
            st = attrs.get("statType") or "Unknown"
            dc = attrs.get("dc")
            react_rows.append((
                oid, oguid, oname, okind, odlg, oact,
                "skill", st, None, None, dc if isinstance(dc, int) else None,
                json.dumps({"hidden": bool(attrs.get("hidden")), "dcModifiersCount": attrs.get("dcModifiersCount", 0)}, ensure_ascii=False),
            ))
        elif okind in ("BlueprintAnswer", "BlueprintCue"):
            sc = attrs.get("showCheck")
            if isinstance(sc, dict) and sc.get("type"):
                dc = sc.get("dc")
                react_rows.append((
                    oid, oguid, oname, okind, odlg, oact,
                    "skill", str(sc["type"]), None, None, dc if isinstance(dc, int) else None,
                    json.dumps({"source": "ShowCheck"}, ensure_ascii=False),
                ))
            sh = attrs.get("alignmentShift")
            if isinstance(sh, dict) and sh.get("value"):
                react_rows.append((
                    oid, oguid, oname, okind, odlg, oact,
                    "alignment", f"AlignmentShift:{sh.get('direction', 'TrueNeutral')}", None, None, None,
                    json.dumps(sh, ensure_ascii=False),
                ))

    # 2c. Companion CueSequence interjections (speakers inside BlueprintCueSequence)
    seq_speakers = db.execute("""
        SELECT DISTINCT fe.src_id, se.dst_guid
        FROM flow_edges fe
        JOIN nodes s ON s.object_id = fe.src_id AND s.kind = 'BlueprintCueSequence' AND s.deleted = 0
        JOIN struct_edges se ON se.src_id = fe.dst_id AND se.rel = 'speaker'
        WHERE fe.edge_kind = 'cue' AND fe.dst_id IS NOT NULL
    """).fetchall()
    for seq_id, speaker_guid in seq_speakers:
        meta = node_meta.get(seq_id)
        if not meta:
            continue
        oguid, oname, okind, odlg, oact, _, _, _ = meta
        tname = guid_names.get(speaker_guid, speaker_guid[:8])
        react_rows.append((
            seq_id, oguid, oname, okind, odlg, oact,
            "companion", f"CueSequence:{tname}", speaker_guid, tname, None,
            json.dumps({"source": "CueSequence"}, ensure_ascii=False),
        ))

    db.executemany(
        """INSERT INTO reactivity_index(
               owner_id, owner_guid, owner_name, owner_kind, dialog_guid, act_tag,
               category, subtype, target_guid, target_name, dc, detail_json
           ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
        react_rows,
    )

    # --- 3. injection_hooks ---
    incoming_flow_cnt: dict[str, int] = dict(
        db.execute("SELECT dst_guid, COUNT(*) FROM flow_edges GROUP BY dst_guid").fetchall()
    )
    entry_cnt: dict[str, int] = dict(
        db.execute("SELECT dialog_guid, COUNT(*) FROM dialog_entries GROUP BY dialog_guid").fetchall()
    )
    dep_check_cnt: dict[str, int] = dict(
        db.execute("SELECT target_guid, COUNT(*) FROM condition_atoms WHERE target_guid IS NOT NULL GROUP BY target_guid").fetchall()
    )
    out_flow_stats: dict[tuple[int, str], tuple[int, str | None]] = {}
    for src_id, ekind, cnt, strat in db.execute(
        "SELECT src_id, edge_kind, COUNT(*), MIN(strategy) FROM flow_edges GROUP BY src_id, edge_kind"
    ):
        out_flow_stats[(src_id, ekind)] = (cnt, strat)
    etude_starts_cnt: dict[int, int] = dict(
        db.execute("SELECT src_id, COUNT(*) FROM struct_edges WHERE rel='starts_with' GROUP BY src_id").fetchall()
    )
    act_tree_cnt: dict[int, int] = dict(
        db.execute("SELECT owner_id, COUNT(*) FROM action_trees GROUP BY owner_id").fetchall()
    )

    hook_rows = []
    for oid, (nguid, nname, nkind, ndlg, nact, nfile, deleted, attrs) in node_meta.items():
        if deleted:
            continue
        inc = incoming_flow_cnt.get(nguid, 0) + (entry_cnt.get(nguid, 0) if nkind == "BlueprintDialog" else 0)
        dep = dep_check_cnt.get(nguid, 0)
        show_once = 1 if attrs.get("showOnce") else 0
        if nkind == "BlueprintAnswersList":
            cnt, _ = out_flow_stats.get((oid, "answer"), (0, None))
            risk = "high" if dep > 0 else ("medium" if (inc > 3 or show_once) else "low")
            notes = f"{cnt} answers; {inc} incoming; {dep} checks"
            hook_rows.append((oid, nguid, nname, nkind, ndlg, nact, "answers_list", cnt, show_once, None, inc, dep, risk, notes))
        elif nkind == "BlueprintCueSequence":
            cnt, _ = out_flow_stats.get((oid, "cue"), (0, None))
            risk = "high" if dep > 0 else ("medium" if inc > 2 else "low")
            notes = f"{cnt} sequence cues; {inc} incoming"
            hook_rows.append((oid, nguid, nname, nkind, ndlg, nact, "cue_sequence", cnt, show_once, None, inc, dep, risk, notes))
        elif nkind == "BlueprintDialog":
            cnt, strat = out_flow_stats.get((oid, "first"), (0, "First"))
            if cnt > 0:
                risk = "high" if (strat == "Random" or dep > 0) else ("medium" if (cnt >= 3 or inc > 2) else "low")
                notes = f"FirstCue ({strat}, {cnt} cues); {inc} entries; {dep} checks"
                hook_rows.append((oid, nguid, nname, nkind, ndlg, nact, "cue_selection", cnt, 0, strat, inc, dep, risk, notes))
        elif nkind in ("BlueprintCue", "BlueprintSequenceExit"):
            cnt, strat = out_flow_stats.get((oid, "continue"), (0, None))
            if cnt > 0:
                risk = "high" if (strat == "Random" or dep > 0) else ("medium" if (cnt >= 3 or inc > 2) else "low")
                notes = f"Continue ({strat}, {cnt} cues); {inc} incoming; {dep} checks"
                hook_rows.append((oid, nguid, nname, nkind, ndlg, nact, "cue_selection", cnt, show_once, strat, inc, dep, risk, notes))
        elif nkind == "BlueprintAnswer":
            cnt, strat = out_flow_stats.get((oid, "next"), (0, None))
            if cnt > 1:
                risk = "high" if (strat == "Random" or dep > 0) else ("medium" if cnt >= 3 else "low")
                notes = f"NextCue ({strat}, {cnt} cues); {dep} checks"
                hook_rows.append((oid, nguid, nname, nkind, ndlg, nact, "cue_selection", cnt, show_once, strat, inc, dep, risk, notes))
        elif nkind == "BlueprintEtude":
            has_area = bool(attrs.get("linkedAreaPart"))
            scnt = etude_starts_cnt.get(oid, 0)
            acnt = act_tree_cnt.get(oid, 0)
            if has_area or scnt or acnt:
                cg = etude_conflict_count.get(oid, 0)
                ep = is_epilogue_node(nact, nfile, ndlg, epilogue_dialogs)
                risk = "high" if (cg > 0 or ep) else ("medium" if dep > 2 else "low")
                notes = f"area={bool(has_area)}, starts={scnt}, actions={acnt}, conflicts={cg}, checks={dep}"
                hook_rows.append((oid, nguid, nname, nkind, ndlg, nact, "etude_trigger", scnt + acnt, 0, None, inc, dep, risk, notes))

    db.executemany(
        """INSERT INTO injection_hooks(
               node_id, node_guid, node_name, node_kind, dialog_guid, act_tag,
               hook_kind, existing_count, show_once, strategy, incoming_refs,
               dependent_checks, risk_level, notes
           ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        hook_rows,
    )


def blueprints_revision(game: str) -> str | None:
    bp_db = BLUEPRINTS_CACHE / f"{game}.sqlite"
    if not bp_db.is_file():
        return None
    try:
        with closing(sqlite3.connect(bp_db.as_uri() + "?mode=ro", uri=True)) as db:
            row = db.execute("SELECT value FROM metadata").fetchone()
            if row:
                return json.loads(row[0]).get("revision")
    except (sqlite3.Error, ValueError, OSError):
        return None
    return None


def read_meta(db: sqlite3.Connection) -> dict:
    raw = dict(db.execute("SELECT key, value FROM meta").fetchall())
    return {
        "game": raw.get("game"),
        "format": int(raw["format"]) if "format" in raw else None,
        "revision": raw.get("revision"),
        "built_utc": raw.get("built_utc"),
        "blueprints_revision": raw.get("blueprints_revision") or None,
        "localization": raw.get("localization_present") == "1",
        "partial": raw.get("partial") == "1",
        "ambiguous_guids": int(raw.get("ambiguous_guids", "0")),
        "counts": json.loads(raw["counts_json"]) if "counts_json" in raw else {},
    }


def status(game: str, verify: bool = False) -> dict:
    if game not in ("WOTR", "KM"):
        raise ValueError("invalid game")
    file = CACHE / f"{game}.sqlite"
    if not file.exists():
        return {"game": game, "state": "missing"}
    with closing(sqlite3.connect(file.as_uri() + "?mode=ro", uri=True)) as db:
        uv = db.execute("PRAGMA user_version").fetchone()[0]
        if uv != FORMAT:
            return {"game": game, "format": uv, "state": "incompatible"}
        meta = read_meta(db)
    if meta["game"] != game or meta["format"] != FORMAT:
        meta["state"] = "incompatible"
    elif verify:
        meta["state"] = "current" if scan_and_import(game)[0] == meta["revision"] else "stale"
    else:
        meta["state"] = "unchecked"
    return meta


def build(game: str, cancel=None) -> dict:
    if game not in ("WOTR", "KM"):
        raise ValueError("invalid game")
    CACHE.mkdir(parents=True, exist_ok=True)
    with (CACHE / f"{game}.lock").open("a+b") as lock, TemporaryDirectory(dir=CACHE) as work:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        temp = Path(work) / "new.sqlite"
        with closing(sqlite3.connect(temp.as_uri(), uri=True)) as db:
            db.execute("PRAGMA journal_mode = OFF")
            db.execute("PRAGMA synchronous = OFF")
            db.executescript(SCHEMA_SQL)
            revision, counts, loc = scan_and_import(game, db, cancel)
            if not counts["parsed"]:
                raise ValueError("no supported story objects")
            ambiguous = postprocess(db, loc)
            counts["flow_edges"] = db.execute("SELECT COUNT(*) FROM flow_edges").fetchone()[0]
            counts["struct_edges"] = db.execute("SELECT COUNT(*) FROM struct_edges").fetchone()[0]
            counts["condition_trees"] = db.execute("SELECT COUNT(*) FROM condition_trees").fetchone()[0]
            counts["condition_atoms"] = db.execute("SELECT COUNT(*) FROM condition_atoms").fetchone()[0]
            counts["action_trees"] = db.execute("SELECT COUNT(*) FROM action_trees").fetchone()[0]
            counts["action_atoms"] = db.execute("SELECT COUNT(*) FROM action_atoms").fetchone()[0]
            counts["dialog_entries"] = db.execute("SELECT COUNT(*) FROM dialog_entries").fetchone()[0]
            counts["state_impact"] = db.execute("SELECT COUNT(*) FROM state_impact").fetchone()[0]
            counts["reactivity_index"] = db.execute("SELECT COUNT(*) FROM reactivity_index").fetchone()[0]
            counts["injection_hooks"] = db.execute("SELECT COUNT(*) FROM injection_hooks").fetchone()[0]
            counts["issues"] = db.execute("SELECT COUNT(*) FROM issues").fetchone()[0]

            partial = bool(counts["damaged"] or counts["unsupported"] or counts["skipped_links"])
            bp_rev = blueprints_revision(game)
            built_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            meta_rows = [
                ("game", game),
                ("format", str(FORMAT)),
                ("revision", revision),
                ("built_utc", built_utc),
                ("blueprints_revision", bp_rev or ""),
                ("localization_present", "1" if loc else "0"),
                ("partial", "1" if partial else "0"),
                ("ambiguous_guids", str(ambiguous)),
                ("counts_json", json.dumps(counts, ensure_ascii=False)),
            ]
            db.executemany("INSERT INTO meta(key,value) VALUES(?,?)", meta_rows)
            db.commit()
            if db.execute("PRAGMA main.integrity_check").fetchone()[0] != "ok":
                raise ValueError("invalid snapshot")
        if scan_and_import(game, cancel=cancel)[0] != revision:
            raise ValueError("dump changed during import")
        if cancel and cancel():
            raise KeyboardInterrupt
        os.replace(temp, CACHE / f"{game}.sqlite")
        return {
            "game": game,
            "format": FORMAT,
            "revision": revision,
            "built_utc": built_utc,
            "blueprints_revision": bp_rev,
            "localization": bool(loc),
            "partial": partial,
            "ambiguous_guids": ambiguous,
            "counts": counts,
            "state": "current",
        }


def open_readonly(game: str):
    if game not in ("WOTR", "KM"):
        raise ValueError("invalid game")
    file = CACHE / f"{game}.sqlite"
    if not file.is_file():
        raise ValueError("index missing")
    db = sqlite3.connect(file.as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    uv = db.execute("PRAGMA user_version").fetchone()[0]
    if uv != FORMAT:
        db.close()
        raise ValueError("incompatible index, rebuild required")
    meta = read_meta(db)
    if meta["game"] != game or meta["format"] != FORMAT:
        db.close()
        raise ValueError("incompatible index, rebuild required")
    return db, meta


def query_catalog(game: str, **kwargs) -> dict:
    db, meta = open_readonly(game)
    with closing(db):
        return saq.query_catalog(db, meta, **kwargs)


def query_dialog(game: str, term: str, **kwargs) -> dict:
    db, meta = open_readonly(game)
    with closing(db):
        kwargs.setdefault("repo_root", ROOT)
        return saq.query_dialog(db, meta, term, **kwargs)


def query_quest(game: str, term: str, **kwargs) -> dict:
    db, meta = open_readonly(game)
    with closing(db):
        kwargs.setdefault("repo_root", ROOT)
        return saq.query_quest(db, meta, term, **kwargs)


def check_conflicts(game: str, terms: list[str], *, save_id: str | None = None, repo_root: Path | None = None) -> dict:
    db, meta = open_readonly(game)
    with closing(db):
        return sas.check_etude_conflicts(db, meta, terms, save_id=save_id, repo_root=repo_root or ROOT)


def query_search(game: str, term: str, **kwargs) -> dict:
    db, meta = open_readonly(game)
    with closing(db):
        return saq.query_search(db, meta, term, **kwargs)


def query_impact(game: str, term: str, **kwargs) -> dict:
    db, meta = open_readonly(game)
    with closing(db):
        return saq.query_impact_paged(db, meta, term, **kwargs)


def query_reactivity(game: str, **kwargs) -> dict:
    db, meta = open_readonly(game)
    with closing(db):
        return saq.query_reactivity_paged(db, meta, **kwargs)


def query_hooks(game: str, **kwargs) -> dict:
    db, meta = open_readonly(game)
    with closing(db):
        return saq.query_hooks_paged(db, meta, **kwargs)


def export_markdown(game: str, term: str, **kwargs) -> dict:
    db, meta = open_readonly(game)
    with closing(db):
        return saq.export_markdown(db, meta, term, **kwargs)


def _exit_code(msg: str) -> int:
    if msg.startswith("path_violation:"):
        return 6
    if msg.startswith("invalid_save:"):
        return 7
    if msg in ("index missing", "incompatible index, rebuild required"):
        return 3
    if msg == "stale revision":
        return 4
    if msg == "stale or invalid cursor":
        return 5
    if msg.startswith("not found:"):
        return 2
    return 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", choices=["KM", "WOTR"])
    actions = parser.add_subparsers(dest="action", required=True)
    for name in ("build", "status", "verify"):
        actions.add_parser(name)

    def add_paging(sub, default_limit=50):
        sub.add_argument("--limit", type=int, default=default_limit)
        sub.add_argument("--cursor")
        sub.add_argument("--revision")

    p_cat = actions.add_parser("catalog")
    p_cat.add_argument("--act")
    p_cat.add_argument("--kind", default="dialog", choices=["dialog", "book", "quest", "etude", "flag", "all"])
    p_cat.add_argument("--reactivity")
    p_cat.add_argument("--query")
    add_paging(p_cat, 30)

    p_dlg = actions.add_parser("dialog")
    p_dlg.add_argument("term")
    p_dlg.add_argument("--root-node")
    p_dlg.add_argument("--depth", type=int, default=8)
    p_dlg.add_argument("--detail", default="standard", choices=["skeleton", "standard", "full"])
    p_dlg.add_argument("--lang", default="both", choices=["ru", "en", "both"])
    p_dlg.add_argument("--save-id")
    add_paging(p_dlg, 60)

    p_qst = actions.add_parser("quest")
    p_qst.add_argument("term")
    p_qst.add_argument("--detail", default="standard", choices=["skeleton", "standard", "full"])
    p_qst.add_argument("--lang", default="both", choices=["ru", "en", "both"])
    p_qst.add_argument("--save-id")
    add_paging(p_qst, 50)

    p_cc = actions.add_parser("check-conflicts")
    p_cc.add_argument("terms", nargs="+")
    p_cc.add_argument("--save-id")

    p_src = actions.add_parser("search")
    p_src.add_argument("term")
    p_src.add_argument("--kind")
    p_src.add_argument("--act")
    p_src.add_argument("--lang", default="both", choices=["ru", "en", "both"])
    add_paging(p_src, 20)

    p_imp = actions.add_parser("impact")
    p_imp.add_argument("term")
    p_imp.add_argument("--no-children", action="store_true")
    add_paging(p_imp, 50)

    p_react = actions.add_parser("reactivity")
    p_react.add_argument("--category")
    p_react.add_argument("--subtype")
    p_react.add_argument("--act")
    p_react.add_argument("--dialog")
    add_paging(p_react, 50)

    p_hooks = actions.add_parser("hooks")
    p_hooks.add_argument("--dialog")
    p_hooks.add_argument("--node")
    p_hooks.add_argument("--kind", dest="hook_kind")
    p_hooks.add_argument("--risk", choices=["low", "medium", "high"])
    p_hooks.add_argument("--act")
    add_paging(p_hooks, 50)

    p_md = actions.add_parser("export-md")
    p_md.add_argument("term")
    p_md.add_argument("--depth", type=int, default=8)
    p_md.add_argument("--detail", default="standard", choices=["skeleton", "standard", "full"])
    p_md.add_argument("--lang", default="ru", choices=["ru", "en", "both"])
    p_md.add_argument("--limit", type=int, default=80)
    p_md.add_argument("--raw", action="store_true", help="Print raw Markdown instead of JSON wrapper")

    args = parser.parse_args()
    start = time.monotonic()
    try:
        if args.action == "build":
            result = build(args.game)
        elif args.action in ("status", "verify"):
            result = status(args.game, verify=(args.action == "verify"))
        elif args.action == "catalog":
            result = query_catalog(
                args.game, act=args.act, kind=args.kind, reactivity=args.reactivity,
                query=args.query, limit=args.limit, cursor=args.cursor, revision=args.revision,
            )
        elif args.action == "dialog":
            result = query_dialog(
                args.game, args.term, root_node=args.root_node, depth=args.depth,
                detail=args.detail, lang=args.lang, limit=args.limit, cursor=args.cursor,
                revision=args.revision, save_id=args.save_id,
            )
        elif args.action == "quest":
            result = query_quest(
                args.game, args.term, detail=args.detail, lang=args.lang,
                limit=args.limit, cursor=args.cursor, revision=args.revision, save_id=args.save_id,
            )
        elif args.action == "check-conflicts":
            result = check_conflicts(args.game, args.terms, save_id=args.save_id)
        elif args.action == "search":
            result = query_search(
                args.game, args.term, kind=args.kind, act=args.act, lang=args.lang,
                limit=args.limit, cursor=args.cursor, revision=args.revision,
            )
        elif args.action == "impact":
            result = query_impact(
                args.game, args.term, include_children=not args.no_children,
                limit=args.limit, cursor=args.cursor, revision=args.revision,
            )
        elif args.action == "reactivity":
            result = query_reactivity(
                args.game, category=args.category, subtype=args.subtype, act=args.act,
                dialog=args.dialog, limit=args.limit, cursor=args.cursor, revision=args.revision,
            )
        elif args.action == "hooks":
            result = query_hooks(
                args.game, dialog=args.dialog, node=args.node, hook_kind=args.hook_kind,
                risk=args.risk, act=args.act, limit=args.limit, cursor=args.cursor, revision=args.revision,
            )
        elif args.action == "export-md":
            result = export_markdown(
                args.game, args.term, depth=args.depth, detail=args.detail,
                lang=args.lang, limit=args.limit,
            )
            if args.raw:
                print(result["markdown"])
                return
    except (KeyboardInterrupt, OSError, ValueError, sqlite3.Error, KeyError) as error:
        msg = str(error) or "Cancelled"
        print(msg, file=sys.stderr)
        if args.action == "build":
            try:
                print(json.dumps(status(args.game)))
            except (OSError, ValueError, sqlite3.Error, KeyError) as failure:
                print(str(failure), file=sys.stderr)
        sys.exit(_exit_code(msg))
    print(json.dumps(dict(result, seconds=round(time.monotonic() - start, 4)),
                     ensure_ascii=not sys.stdout.isatty()))


if __name__ == "__main__":
    main()

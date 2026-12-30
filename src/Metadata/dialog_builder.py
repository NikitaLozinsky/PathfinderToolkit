"""Versioned WotR dialogue authoring validator, C# blueprint generator and trace manifest exporter.

Validates a schema v1 dialogue JSON specification against a mod's blueprint-ids.json registry,
tracks exact source file and line numbers for every node, transition, condition, action and
localized string, stops generation on any broken reference or data conflict without overwriting
previous outputs, and emits deterministic C# registration code + a JSON trace manifest.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import sys
from typing import Any

SUPPORTED_SCHEMA = 1
SUPPORTED_GAME = "WOTR"

NODE_KINDS = ("dialog", "cue", "answer", "answers_list", "check", "flag")
CUE_TARGET_KINDS = frozenset({"cue", "check"})
ANSWER_TARGET_KINDS = frozenset({"answer", "answers_list"})
STRATEGIES = frozenset({"First", "Random"})
OPERATIONS = frozenset({"And", "Or"})

ALLOWED_CHECK_STATS = frozenset({
    "CheckBluff",
    "CheckDiplomacy",
    "CheckIntimidate",
    "SkillAthletics",
    "SkillKnowledgeArcana",
    "SkillKnowledgeWorld",
    "SkillLoreNature",
    "SkillLoreReligion",
    "SkillMobility",
    "SkillPerception",
    "SkillStealth",
    "SkillThievery",
    "SkillUseMagicDevice",
})

KEY_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
GUID_PATTERN = re.compile(r"^[0-9a-f]{32}$")
LOC_KEY_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_.-]*$")


@dataclass(frozen=True)
class SourceNode:
    value: Any
    line: int
    children: Any = None  # dict[str, SourceNode] for dict, list[SourceNode] for list


class JsonLineParser:
    """Strict RFC 8259 JSON parser recording 1-based line numbers for every value."""

    def __init__(self, text: str) -> None:
        self.text = text
        self.length = len(text)
        self.pos = 0
        self.line = 1
        self._decoder = json.JSONDecoder()

    def _skip_ws(self) -> None:
        text = self.text
        pos = self.pos
        length = self.length
        while pos < length and text[pos] in " \t\r\n":
            if text[pos] == "\n":
                self.line += 1
            pos += 1
        self.pos = pos

    def parse(self) -> SourceNode:
        if self.text.startswith("\ufeff"):
            self.pos = 1
        self._skip_ws()
        node = self._parse_value()
        self._skip_ws()
        if self.pos != self.length:
            raise ValueError(f"Unexpected trailing token at line {self.line}")
        return node

    def _parse_value(self) -> SourceNode:
        self._skip_ws()
        if self.pos >= self.length:
            raise ValueError(f"Unexpected end of JSON at line {self.line}")
        ch = self.text[self.pos]
        if ch == "{":
            return self._parse_object()
        if ch == "[":
            return self._parse_array()
        start_line = self.line
        try:
            val, end = self._decoder.raw_decode(self.text, self.pos)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON at line {exc.lineno}: {exc.msg}") from exc
        self.line += self.text.count("\n", self.pos, end)
        self.pos = end
        return SourceNode(val, start_line)

    def _parse_object(self) -> SourceNode:
        start_line = self.line
        self.pos += 1  # '{'
        self._skip_ws()
        result: dict[str, Any] = {}
        children: dict[str, SourceNode] = {}
        if self.pos < self.length and self.text[self.pos] == "}":
            self.pos += 1
            return SourceNode(result, start_line, children)
        while True:
            self._skip_ws()
            if self.pos >= self.length or self.text[self.pos] != '"':
                raise ValueError(f"Expected string key at line {self.line}")
            key_line = self.line
            key, end = self._decoder.raw_decode(self.text, self.pos)
            self.line += self.text.count("\n", self.pos, end)
            self.pos = end
            if key in children:
                raise ValueError(f"Duplicate JSON key '{key}' at line {key_line}")
            self._skip_ws()
            if self.pos >= self.length or self.text[self.pos] != ":":
                raise ValueError(f"Expected ':' after '{key}' at line {self.line}")
            self.pos += 1
            val_node = self._parse_value()
            result[key] = val_node.value
            children[key] = val_node
            self._skip_ws()
            if self.pos >= self.length:
                raise ValueError(f"Unterminated object starting at line {start_line}")
            ch = self.text[self.pos]
            if ch == "}":
                self.pos += 1
                return SourceNode(result, start_line, children)
            if ch != ",":
                raise ValueError(f"Expected ',' or '}}' at line {self.line}")
            self.pos += 1

    def _parse_array(self) -> SourceNode:
        start_line = self.line
        self.pos += 1  # '['
        self._skip_ws()
        result: list[Any] = []
        children: list[SourceNode] = []
        if self.pos < self.length and self.text[self.pos] == "]":
            self.pos += 1
            return SourceNode(result, start_line, children)
        while True:
            item = self._parse_value()
            result.append(item.value)
            children.append(item)
            self._skip_ws()
            if self.pos >= self.length:
                raise ValueError(f"Unterminated array starting at line {start_line}")
            ch = self.text[self.pos]
            if ch == "]":
                self.pos += 1
                return SourceNode(result, start_line, children)
            if ch != ",":
                raise ValueError(f"Expected ',' or ']' at line {self.line}")
            self.pos += 1


def parse_json_with_lines(path: Path) -> tuple[SourceNode, str]:
    raw = path.read_text(encoding="utf-8")
    digest = hashlib.sha256(path.read_bytes()).hexdigest().upper()
    return JsonLineParser(raw).parse(), digest


def rel_posix(path: Path, base: Path | None = None) -> str:
    if base is not None:
        try:
            return path.resolve().relative_to(base.resolve()).as_posix()
        except ValueError:
            pass
    return path.name


def cs_str(value: str) -> str:
    escaped = (
        value.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\r", "\\r")
        .replace("\n", "\\n")
        .replace("\t", "\\t")
    )
    return f'"{escaped}"'


def cs_ident(key: str) -> str:
    return f"bp_{key}"


class ValidationErrorCollector:
    def __init__(self, source_label: str) -> None:
        self.source_label = source_label
        self.errors: list[dict[str, Any]] = []

    def add(
        self,
        code: str,
        line: int,
        message: str,
        node: str | None = None,
        field: str | None = None,
        target: str | None = None,
        file: str | None = None,
    ) -> None:
        self.errors.append({
            "code": code,
            "file": file or self.source_label,
            "line": line,
            "node": node,
            "field": field,
            "target": target,
            "message": message,
        })


def load_registry(
    registry_path: Path, expected_owner: str | None, collector: ValidationErrorCollector
) -> tuple[dict[str, dict[str, Any]], str, str]:
    reg_label = registry_path.name
    try:
        root, digest = parse_json_with_lines(registry_path)
    except (OSError, ValueError) as exc:
        collector.add("INVALID_REGISTRY", 1, str(exc), file=reg_label)
        return {}, "", ""

    if not isinstance(root.value, dict):
        collector.add("INVALID_REGISTRY", root.line, "Registry root must be a JSON object", file=reg_label)
        return {}, digest, ""

    val = root.value
    owner = val.get("owner")
    if val.get("schema") != 1 or not isinstance(owner, str) or not owner.strip() or not isinstance(val.get("objects"), list):
        collector.add("INVALID_REGISTRY", root.line, "Invalid blueprint-ids.json header", file=reg_label)
        return {}, digest, ""

    if expected_owner and owner != expected_owner:
        collector.add(
            "OWNER_MISMATCH",
            root.children["owner"].line,
            f"Registry owner '{owner}' does not match dialog owner '{expected_owner}'",
            field="owner",
            file=reg_label,
        )

    entries: dict[str, dict[str, Any]] = {}
    seen_guids: dict[str, str] = {}
    for item_node in root.children["objects"].children:
        if not isinstance(item_node.value, dict):
            collector.add("INVALID_REGISTRY", item_node.line, "Registry object must be an object", file=reg_label)
            continue
        item = item_node.value
        key = item.get("key")
        guid = item.get("guid")
        names = item.get("names")
        retired = item.get("retired")
        if (
            not isinstance(key, str)
            or not KEY_PATTERN.match(key)
            or not isinstance(guid, str)
            or not GUID_PATTERN.match(guid)
            or guid == "0" * 32
            or not isinstance(retired, bool)
            or not isinstance(names, list)
            or not names
            or not all(isinstance(n, str) and n for n in names)
        ):
            collector.add("INVALID_REGISTRY", item_node.line, f"Malformed registry entry '{key}'", node=str(key), file=reg_label)
            continue
        if key in entries:
            collector.add("CONFLICT_REGISTRY_KEY", item_node.line, f"Duplicate registry key '{key}'", node=key, file=reg_label)
            continue
        if guid in seen_guids:
            collector.add(
                "CONFLICT_REGISTRY_GUID",
                item_node.line,
                f"Duplicate registry GUID '{guid}' shared by '{seen_guids[guid]}' and '{key}'",
                node=key,
                file=reg_label,
            )
            continue
        seen_guids[guid] = key
        entries[key] = {
            "key": key,
            "guid": guid,
            "name": names[-1],
            "names": list(names),
            "retired": retired,
            "line": item_node.line,
        }
    return entries, digest, owner


def check_vanilla_conflicts(
    index_path: Path, used_entries: list[dict[str, Any]], collector: ValidationErrorCollector
) -> dict[str, Any]:
    if not index_path.is_file():
        return {"checked": False, "reason": f"index_missing:{index_path}"}
    conn = sqlite3.connect(index_path.as_uri() + "?mode=ro", uri=True)
    try:
        meta_row = conn.execute("select value from metadata limit 1").fetchone()
        meta = json.loads(meta_row[0]) if meta_row else {}
        if meta.get("game") and meta.get("game") != SUPPORTED_GAME:
            collector.add(
                "INDEX_GAME_MISMATCH",
                1,
                f"Blueprint index game '{meta.get('game')}' does not match '{SUPPORTED_GAME}'",
                file=index_path.name,
            )
            return {"checked": False, "reason": "game_mismatch"}
        revision = meta.get("revision")
        for entry in used_entries:
            row = conn.execute("select name, path from objects where guid=? limit 1", (entry["guid"],)).fetchone()
            if row:
                collector.add(
                    "CONFLICT_VANILLA_GUID",
                    entry["sourceLine"],
                    f"GUID '{entry['guid']}' for '{entry['key']}' collides with game blueprint '{row[0]}' ({row[1]})",
                    node=entry["key"],
                    field="key",
                    target=entry["guid"],
                )
        return {"checked": True, "index": str(index_path), "revision": revision}
    finally:
        conn.close()


def validate_and_compile(
    spec_path: Path,
    registry_path: Path,
    base_dir: Path | None = None,
    verify_index: Path | None = None,
) -> tuple[dict[str, Any] | None, str | None, list[dict[str, Any]]]:
    source_label = rel_posix(spec_path, base_dir)
    collector = ValidationErrorCollector(source_label)

    try:
        root, source_sha = parse_json_with_lines(spec_path)
    except (OSError, ValueError) as exc:
        collector.add("INVALID_JSON", 1, str(exc))
        return None, None, collector.errors

    if not isinstance(root.value, dict):
        collector.add("INVALID_SCHEMA", root.line, "Dialog specification root must be a JSON object")
        return None, None, collector.errors

    rc = root.children
    schema = root.value.get("schema")
    if schema != SUPPORTED_SCHEMA:
        line = rc["schema"].line if "schema" in rc else root.line
        collector.add("UNSUPPORTED_SCHEMA", line, f"Expected schema {SUPPORTED_SCHEMA}, got {schema!r}", field="schema")

    game = root.value.get("game")
    if game != SUPPORTED_GAME:
        line = rc["game"].line if "game" in rc else root.line
        collector.add("UNSUPPORTED_GAME", line, f"Expected game '{SUPPORTED_GAME}', got {game!r}", field="game")

    owner = root.value.get("owner")
    if not isinstance(owner, str) or not owner.strip():
        line = rc["owner"].line if "owner" in rc else root.line
        collector.add("INVALID_HEADER", line, "Missing non-empty 'owner'", field="owner")
        owner = ""

    version = root.value.get("version")
    if not isinstance(version, str) or not version.strip():
        line = rc["version"].line if "version" in rc else root.line
        collector.add("INVALID_HEADER", line, "Missing non-empty 'version'", field="version")
        version = ""

    prefix = root.value.get("prefix")
    if not isinstance(prefix, str) or not prefix.strip() or not prefix.endswith("."):
        line = rc["prefix"].line if "prefix" in rc else root.line
        collector.add("INVALID_HEADER", line, "Header 'prefix' must be a non-empty string ending with '.'", field="prefix")
        prefix = ""

    root_dialog_key = root.value.get("dialog")
    if not isinstance(root_dialog_key, str) or not root_dialog_key.strip():
        line = rc["dialog"].line if "dialog" in rc else root.line
        collector.add("INVALID_HEADER", line, "Missing root 'dialog' key", field="dialog")
        root_dialog_key = ""

    nodes_sn = rc.get("nodes")
    if nodes_sn is None or not isinstance(nodes_sn.value, list) or not nodes_sn.children:
        line = nodes_sn.line if nodes_sn else root.line
        collector.add("INVALID_SCHEMA", line, "'nodes' must be a non-empty array", field="nodes")
        return None, None, collector.errors

    registry, registry_sha, _ = load_registry(registry_path, owner or None, collector)

    # Pass 1: register all declared nodes, check uniqueness, registry membership, localization.
    nodes_by_key: dict[str, dict[str, Any]] = {}
    node_source_map: dict[str, SourceNode] = {}
    seen_loc_keys: dict[str, tuple[str, int]] = {}
    ordered_keys: list[str] = []

    for idx, nsn in enumerate(nodes_sn.children):
        if not isinstance(nsn.value, dict):
            collector.add("INVALID_NODE", nsn.line, f"Node at index {idx} must be an object", field=f"nodes[{idx}]")
            continue
        nv = nsn.value
        nc = nsn.children
        key = nv.get("key")
        kind = nv.get("kind")
        if not isinstance(key, str) or not KEY_PATTERN.match(key):
            collector.add("INVALID_NODE_KEY", nsn.line, f"Invalid node key {key!r}", field=f"nodes[{idx}].key")
            continue
        if key in nodes_by_key:
            collector.add("CONFLICT_DUPLICATE_NODE", nc["key"].line, f"Duplicate node definition for '{key}'", node=key, field="key")
            continue
        if not isinstance(kind, str) or kind not in NODE_KINDS:
            line = nc["kind"].line if "kind" in nc else nsn.line
            collector.add("INVALID_NODE_KIND", line, f"Unsupported node kind {kind!r} for '{key}'", node=key, field="kind")
            continue

        reg_entry = registry.get(key)
        if reg_entry is None:
            collector.add(
                "UNKNOWN_REGISTRY_KEY",
                nc["key"].line,
                f"Node '{key}' is not declared in {registry_path.name}",
                node=key,
                field="key",
                target=key,
            )
            continue
        if reg_entry["retired"]:
            collector.add(
                "RETIRED_REGISTRY_KEY",
                nc["key"].line,
                f"Node '{key}' is retired in {registry_path.name} and cannot be emitted",
                node=key,
                field="key",
                target=key,
            )
            continue

        node_record: dict[str, Any] = {
            "key": key,
            "guid": reg_entry["guid"],
            "name": reg_entry["name"],
            "kind": kind,
            "sourceFile": source_label,
            "sourceLine": nsn.line,
            "raw": nv,
        }

        if kind in ("cue", "answer"):
            loc_key = nv.get("locKey", key)
            loc_key_line = nc["locKey"].line if "locKey" in nc else nsn.line
            if not isinstance(loc_key, str) or not LOC_KEY_PATTERN.match(loc_key):
                collector.add("INVALID_LOC_KEY", loc_key_line, f"Invalid locKey {loc_key!r}", node=key, field="locKey")
            else:
                full_loc_key = prefix + loc_key
                if full_loc_key in seen_loc_keys:
                    prev_node, prev_line = seen_loc_keys[full_loc_key]
                    collector.add(
                        "CONFLICT_LOC_KEY",
                        loc_key_line,
                        f"Localization key '{full_loc_key}' collides with node '{prev_node}' (line {prev_line})",
                        node=key,
                        field="locKey",
                        target=full_loc_key,
                    )
                else:
                    seen_loc_keys[full_loc_key] = (key, loc_key_line)
                node_record["locKey"] = full_loc_key
                node_record["locLine"] = loc_key_line

            text_sn = nc.get("text")
            if text_sn is None or not isinstance(text_sn.value, dict):
                collector.add("MISSING_LOCALIZATION", nsn.line, f"Node '{key}' requires 'text' with 'ru' and 'en'", node=key, field="text")
            else:
                text_out: dict[str, str] = {}
                for lang in ("ru", "en"):
                    lsn = text_sn.children.get(lang)
                    if lsn is None or not isinstance(lsn.value, str) or not lsn.value.strip():
                        line = lsn.line if lsn else text_sn.line
                        collector.add("MISSING_LOCALIZATION", line, f"Node '{key}' missing non-empty '{lang}' text", node=key, field=f"text.{lang}")
                    else:
                        text_out[lang] = lsn.value
                node_record["text"] = text_out
                node_record["textLine"] = text_sn.line

        if "expectedEffect" in nv:
            eff_sn = nc["expectedEffect"]
            if not isinstance(eff_sn.value, str) or not eff_sn.value.strip():
                collector.add("INVALID_EFFECT_DOC", eff_sn.line, "expectedEffect must be a non-empty string", node=key, field="expectedEffect")
            else:
                node_record["expectedEffect"] = eff_sn.value
                node_record["expectedEffectLine"] = eff_sn.line

        nodes_by_key[key] = node_record
        node_source_map[key] = nsn
        ordered_keys.append(key)

    if verify_index is not None:
        index_meta = check_vanilla_conflicts(verify_index, [nodes_by_key[k] for k in ordered_keys], collector)
    else:
        index_meta = {"checked": False}

    # Check root dialog pointer
    if root_dialog_key:
        root_line = rc["dialog"].line
        if root_dialog_key not in nodes_by_key:
            collector.add("BROKEN_REF", root_line, f"Root dialog '{root_dialog_key}' is not defined in nodes", field="dialog", target=root_dialog_key)
        elif nodes_by_key[root_dialog_key]["kind"] != "dialog":
            collector.add(
                "INVALID_TARGET_KIND",
                root_line,
                f"Root dialog '{root_dialog_key}' has kind '{nodes_by_key[root_dialog_key]['kind']}', expected 'dialog'",
                field="dialog",
                target=root_dialog_key,
            )

    transitions: list[dict[str, Any]] = []
    effects_log: list[dict[str, Any]] = []
    localizations: list[dict[str, Any]] = []

    def require_bool(nc: dict[str, SourceNode], node_key: str, field: str, default: bool = False) -> bool:
        if field not in nc:
            return default
        sn = nc[field]
        if not isinstance(sn.value, bool):
            collector.add("INVALID_FIELD_TYPE", sn.line, f"Field '{field}' must be boolean", node=node_key, field=field)
            return default
        return sn.value

    def validate_ref(
        from_key: str,
        ref_sn: SourceNode,
        field: str,
        allowed_kinds: frozenset[str],
        trans_kind: str,
        order: int,
    ) -> str | None:
        target = ref_sn.value
        if not isinstance(target, str) or not target:
            collector.add("BROKEN_REF", ref_sn.line, f"Empty or non-string reference in '{field}'", node=from_key, field=field)
            return None
        if target not in nodes_by_key:
            collector.add(
                "BROKEN_REF",
                ref_sn.line,
                f"Broken reference '{target}' in {from_key}.{field}",
                node=from_key,
                field=field,
                target=target,
            )
            return None
        target_node = nodes_by_key[target]
        if target_node["kind"] not in allowed_kinds:
            expected = "/".join(sorted(allowed_kinds))
            collector.add(
                "INVALID_TARGET_KIND",
                ref_sn.line,
                f"Reference '{target}' in {from_key}.{field} has kind '{target_node['kind']}', expected {expected}",
                node=from_key,
                field=field,
                target=target,
            )
            return None
        transitions.append({
            "fromKey": from_key,
            "fromGuid": nodes_by_key[from_key]["guid"],
            "toKey": target,
            "toGuid": target_node["guid"],
            "kind": trans_kind,
            "order": order,
            "sourceFile": source_label,
            "sourceLine": ref_sn.line,
        })
        return target

    def validate_cue_selection(
        node_key: str, nc: dict[str, SourceNode], field: str, trans_kind: str
    ) -> dict[str, Any]:
        if field not in nc:
            return {"strategy": "First", "cues": []}
        sn = nc[field]
        strategy = "First"
        cues_list_sn: list[SourceNode]
        if isinstance(sn.value, list):
            cues_list_sn = sn.children
        elif isinstance(sn.value, dict):
            strat_sn = sn.children.get("strategy")
            if strat_sn is not None:
                if strat_sn.value not in STRATEGIES:
                    collector.add("INVALID_STRATEGY", strat_sn.line, f"Unsupported strategy {strat_sn.value!r}", node=node_key, field=f"{field}.strategy")
                else:
                    strategy = strat_sn.value
            cues_sn = sn.children.get("cues")
            if cues_sn is None or not isinstance(cues_sn.value, list):
                collector.add("INVALID_FIELD_TYPE", sn.line, f"'{field}.cues' must be an array", node=node_key, field=f"{field}.cues")
                return {"strategy": strategy, "cues": []}
            cues_list_sn = cues_sn.children
        else:
            collector.add("INVALID_FIELD_TYPE", sn.line, f"'{field}' must be an array or {{strategy, cues}}", node=node_key, field=field)
            return {"strategy": "First", "cues": []}

        resolved: list[tuple[str, int]] = []
        seen_targets: set[str] = set()
        for idx, item_sn in enumerate(cues_list_sn):
            target = validate_ref(node_key, item_sn, f"{field}[{idx}]", CUE_TARGET_KINDS, trans_kind, idx)
            if target is not None:
                if target in seen_targets:
                    collector.add(
                        "CONFLICT_DUPLICATE_TRANSITION",
                        item_sn.line,
                        f"Duplicate transition to '{target}' in {node_key}.{field}",
                        node=node_key,
                        field=f"{field}[{idx}]",
                        target=target,
                    )
                seen_targets.add(target)
                resolved.append((target, item_sn.line))
        return {"strategy": strategy, "cues": resolved}

    def validate_answer_list(node_key: str, nc: dict[str, SourceNode], field: str, trans_kind: str) -> list[tuple[str, int]]:
        if field not in nc:
            return []
        sn = nc[field]
        if not isinstance(sn.value, list):
            collector.add("INVALID_FIELD_TYPE", sn.line, f"'{field}' must be an array", node=node_key, field=field)
            return []
        resolved: list[tuple[str, int]] = []
        seen_targets: set[str] = set()
        for idx, item_sn in enumerate(sn.children):
            target = validate_ref(node_key, item_sn, f"{field}[{idx}]", ANSWER_TARGET_KINDS, trans_kind, idx)
            if target is not None:
                if target == node_key:
                    collector.add("CONFLICT_SELF_REF", item_sn.line, f"Node '{node_key}' cannot reference itself in '{field}'", node=node_key, field=f"{field}[{idx}]", target=target)
                elif target in seen_targets:
                    collector.add(
                        "CONFLICT_DUPLICATE_TRANSITION",
                        item_sn.line,
                        f"Duplicate answer entry '{target}' in {node_key}.{field}",
                        node=node_key,
                        field=f"{field}[{idx}]",
                        target=target,
                    )
                seen_targets.add(target)
                resolved.append((target, item_sn.line))
        return resolved

    def validate_conditions(node_key: str, nc: dict[str, SourceNode], field: str) -> dict[str, Any]:
        if field not in nc:
            return {"operation": "And", "items": []}
        sn = nc[field]
        operation = "And"
        items_sn: list[SourceNode]
        if isinstance(sn.value, list):
            items_sn = sn.children
        elif isinstance(sn.value, dict):
            op_sn = sn.children.get("operation")
            if op_sn is not None:
                if op_sn.value not in OPERATIONS:
                    collector.add("INVALID_OPERATION", op_sn.line, f"Unsupported condition operation {op_sn.value!r}", node=node_key, field=f"{field}.operation")
                else:
                    operation = op_sn.value
            list_sn = sn.children.get("items")
            if list_sn is None or not isinstance(list_sn.value, list):
                collector.add("INVALID_FIELD_TYPE", sn.line, f"'{field}.items' must be an array", node=node_key, field=f"{field}.items")
                return {"operation": operation, "items": []}
            items_sn = list_sn.children
        else:
            collector.add("INVALID_FIELD_TYPE", sn.line, f"'{field}' must be an array or {{operation, items}}", node=node_key, field=field)
            return {"operation": "And", "items": []}

        parsed: list[dict[str, Any]] = []
        for idx, csn in enumerate(items_sn):
            cfield = f"{field}[{idx}]"
            if not isinstance(csn.value, dict):
                collector.add("INVALID_CONDITION", csn.line, "Condition entry must be an object", node=node_key, field=cfield)
                continue
            cc = csn.children
            ctype = csn.value.get("type")
            neg = require_bool(cc, node_key, "not", False)
            if ctype == "answer_selected":
                tsn = cc.get("target")
                if tsn is None or not isinstance(tsn.value, str) or tsn.value not in nodes_by_key:
                    collector.add(
                        "BROKEN_REF",
                        tsn.line if tsn else csn.line,
                        f"Broken answer reference in {node_key}.{cfield}",
                        node=node_key,
                        field=f"{cfield}.target",
                        target=str(tsn.value) if tsn else None,
                    )
                    continue
                if nodes_by_key[tsn.value]["kind"] != "answer":
                    collector.add(
                        "INVALID_TARGET_KIND",
                        tsn.line,
                        f"answer_selected target '{tsn.value}' must have kind 'answer'",
                        node=node_key,
                        field=f"{cfield}.target",
                        target=tsn.value,
                    )
                    continue
                current_dialog = require_bool(cc, node_key, "currentDialog", False)
                parsed.append({
                    "type": "answer_selected",
                    "target": tsn.value,
                    "targetGuid": nodes_by_key[tsn.value]["guid"],
                    "currentDialog": current_dialog,
                    "not": neg,
                    "sourceLine": csn.line,
                })
            elif ctype == "flag_unlocked":
                tsn = cc.get("target")
                if tsn is None or not isinstance(tsn.value, str) or tsn.value not in nodes_by_key:
                    collector.add(
                        "BROKEN_REF",
                        tsn.line if tsn else csn.line,
                        f"Broken flag reference in {node_key}.{cfield}",
                        node=node_key,
                        field=f"{cfield}.target",
                        target=str(tsn.value) if tsn else None,
                    )
                    continue
                if nodes_by_key[tsn.value]["kind"] != "flag":
                    collector.add(
                        "INVALID_TARGET_KIND",
                        tsn.line,
                        f"flag_unlocked target '{tsn.value}' must have kind 'flag'",
                        node=node_key,
                        field=f"{cfield}.target",
                        target=tsn.value,
                    )
                    continue
                values: list[int] = []
                if "values" in cc:
                    vsn = cc["values"]
                    if not isinstance(vsn.value, list) or not all(isinstance(v, int) and not isinstance(v, bool) for v in vsn.value):
                        collector.add("INVALID_FIELD_TYPE", vsn.line, "flag_unlocked.values must be an array of integers", node=node_key, field=f"{cfield}.values")
                        continue
                    values = list(vsn.value)
                except_values = require_bool(cc, node_key, "exceptValues", False)
                parsed.append({
                    "type": "flag_unlocked",
                    "target": tsn.value,
                    "targetGuid": nodes_by_key[tsn.value]["guid"],
                    "values": values,
                    "exceptValues": except_values,
                    "not": neg,
                    "sourceLine": csn.line,
                })
            else:
                collector.add(
                    "UNSUPPORTED_CONDITION",
                    cc["type"].line if "type" in cc else csn.line,
                    f"Unsupported condition type {ctype!r}",
                    node=node_key,
                    field=f"{cfield}.type",
                )
        return {"operation": operation, "items": parsed}

    def validate_actions(node_key: str, nc: dict[str, SourceNode], field: str) -> list[dict[str, Any]]:
        if field not in nc:
            return []
        sn = nc[field]
        if not isinstance(sn.value, list):
            collector.add("INVALID_FIELD_TYPE", sn.line, f"'{field}' must be an array", node=node_key, field=field)
            return []
        parsed: list[dict[str, Any]] = []
        for idx, asn in enumerate(sn.children):
            afield = f"{field}[{idx}]"
            if not isinstance(asn.value, dict):
                collector.add("INVALID_ACTION", asn.line, "Action entry must be an object", node=node_key, field=afield)
                continue
            ac = asn.children
            atype = asn.value.get("type")
            if atype == "recruit_companion":
                csn = ac.get("companion")
                if csn is None or not isinstance(csn.value, str) or csn.value not in registry:
                    collector.add(
                        "BROKEN_REF",
                        csn.line if csn else asn.line,
                        f"recruit_companion references unknown registry key {(csn.value if csn else None)!r}",
                        node=node_key,
                        field=f"{afield}.companion",
                        target=str(csn.value) if csn else None,
                    )
                    continue
                if registry[csn.value]["retired"]:
                    collector.add(
                        "RETIRED_REGISTRY_KEY",
                        csn.line,
                        f"recruit_companion references retired key '{csn.value}'",
                        node=node_key,
                        field=f"{afield}.companion",
                        target=csn.value,
                    )
                    continue
                match_xp = require_bool(ac, node_key, "matchPlayerXpExactly", True)
                parsed.append({
                    "type": "recruit_companion",
                    "companion": csn.value,
                    "companionGuid": registry[csn.value]["guid"],
                    "matchPlayerXpExactly": match_xp,
                    "sourceLine": asn.line,
                })
            elif atype == "unlock_flag":
                tsn = ac.get("target")
                if tsn is None or not isinstance(tsn.value, str) or tsn.value not in nodes_by_key:
                    collector.add(
                        "BROKEN_REF",
                        tsn.line if tsn else asn.line,
                        f"unlock_flag references unknown flag {(tsn.value if tsn else None)!r}",
                        node=node_key,
                        field=f"{afield}.target",
                        target=str(tsn.value) if tsn else None,
                    )
                    continue
                if nodes_by_key[tsn.value]["kind"] != "flag":
                    collector.add(
                        "INVALID_TARGET_KIND",
                        tsn.line,
                        f"unlock_flag target '{tsn.value}' must have kind 'flag'",
                        node=node_key,
                        field=f"{afield}.target",
                        target=tsn.value,
                    )
                    continue
                val_sn = ac.get("value")
                flag_val = 0
                if val_sn is not None:
                    if not isinstance(val_sn.value, int) or isinstance(val_sn.value, bool):
                        collector.add("INVALID_FIELD_TYPE", val_sn.line, "unlock_flag.value must be an integer", node=node_key, field=f"{afield}.value")
                        continue
                    flag_val = val_sn.value
                parsed.append({
                    "type": "unlock_flag",
                    "target": tsn.value,
                    "targetGuid": nodes_by_key[tsn.value]["guid"],
                    "value": flag_val,
                    "sourceLine": asn.line,
                })
            elif atype == "increment_flag":
                tsn = ac.get("target")
                if tsn is None or not isinstance(tsn.value, str) or tsn.value not in nodes_by_key:
                    collector.add(
                        "BROKEN_REF",
                        tsn.line if tsn else asn.line,
                        f"increment_flag references unknown flag {(tsn.value if tsn else None)!r}",
                        node=node_key,
                        field=f"{afield}.target",
                        target=str(tsn.value) if tsn else None,
                    )
                    continue
                if nodes_by_key[tsn.value]["kind"] != "flag":
                    collector.add(
                        "INVALID_TARGET_KIND",
                        tsn.line,
                        f"increment_flag target '{tsn.value}' must have kind 'flag'",
                        node=node_key,
                        field=f"{afield}.target",
                        target=tsn.value,
                    )
                    continue
                val_sn = ac.get("value")
                if val_sn is None or not isinstance(val_sn.value, int) or isinstance(val_sn.value, bool):
                    collector.add("INVALID_FIELD_TYPE", val_sn.line if val_sn else asn.line, "increment_flag.value must be an integer", node=node_key, field=f"{afield}.value")
                    continue
                unlock_if_not = require_bool(ac, node_key, "unlockIfNot", True)
                parsed.append({
                    "type": "increment_flag",
                    "target": tsn.value,
                    "targetGuid": nodes_by_key[tsn.value]["guid"],
                    "value": val_sn.value,
                    "unlockIfNot": unlock_if_not,
                    "sourceLine": asn.line,
                })
            else:
                collector.add(
                    "UNSUPPORTED_ACTION",
                    ac["type"].line if "type" in ac else asn.line,
                    f"Unsupported action type {atype!r}",
                    node=node_key,
                    field=f"{afield}.type",
                )
        return parsed

    # Pass 2: validate per-kind links, conditions, checks, and actions.
    compiled_nodes: list[dict[str, Any]] = []
    for key in ordered_keys:
        rec = nodes_by_key[key]
        nsn = node_source_map[key]
        nc = nsn.children
        kind = rec["kind"]
        compiled: dict[str, Any] = {
            "key": key,
            "guid": rec["guid"],
            "name": rec["name"],
            "kind": kind,
            "sourceFile": source_label,
            "sourceLine": rec["sourceLine"],
        }

        if kind == "dialog":
            compiled["firstCues"] = validate_cue_selection(key, nc, "firstCues", "first_cue")
            if not compiled["firstCues"]["cues"]:
                collector.add("EMPTY_FIRST_CUES", nsn.line, f"Dialog '{key}' must specify at least one cue in 'firstCues'", node=key, field="firstCues")
            compiled["conditions"] = validate_conditions(key, nc, "conditions")
            compiled["startActions"] = validate_actions(key, nc, "startActions")
            compiled["finishActions"] = validate_actions(key, nc, "finishActions")
            compiled["turnPlayer"] = require_bool(nc, key, "turnPlayer", True)
            compiled["turnFirstSpeaker"] = require_bool(nc, key, "turnFirstSpeaker", True)

        elif kind == "cue":
            compiled["locKey"] = rec.get("locKey", "")
            compiled["text"] = rec.get("text", {})
            compiled["showOnce"] = require_bool(nc, key, "showOnce", False)
            compiled["showOnceCurrentDialog"] = require_bool(nc, key, "showOnceCurrentDialog", False)
            compiled["conditions"] = validate_conditions(key, nc, "conditions")
            compiled["onShow"] = validate_actions(key, nc, "onShow")
            compiled["onStop"] = validate_actions(key, nc, "onStop")
            compiled["answers"] = validate_answer_list(key, nc, "answers", "answer")
            compiled["continue"] = validate_cue_selection(key, nc, "continue", "continue")
            if compiled["answers"] and compiled["continue"]["cues"]:
                collector.add(
                    "CONFLICT_CUE_CONTINUATION",
                    nsn.line,
                    f"Cue '{key}' cannot define both 'answers' and 'continue' (WotR ignores answers when Continue selects a cue)",
                    node=key,
                    field="continue",
                )
            if "locKey" in rec and "text" in rec:
                localizations.append({
                    "key": rec["locKey"],
                    "node": key,
                    "sourceFile": source_label,
                    "sourceLine": rec["textLine"],
                    "ru": rec["text"].get("ru", ""),
                    "en": rec["text"].get("en", ""),
                })
            if compiled["onShow"] or compiled["onStop"] or "expectedEffect" in rec:
                effects_log.append({
                    "node": key,
                    "guid": rec["guid"],
                    "kind": kind,
                    "expectedEffect": rec.get("expectedEffect"),
                    "onShow": compiled["onShow"],
                    "onStop": compiled["onStop"],
                    "sourceFile": source_label,
                    "sourceLine": rec.get("expectedEffectLine", rec["sourceLine"]),
                })

        elif kind == "answer":
            compiled["locKey"] = rec.get("locKey", "")
            compiled["text"] = rec.get("text", {})
            compiled["showOnce"] = require_bool(nc, key, "showOnce", False)
            compiled["showOnceCurrentDialog"] = require_bool(nc, key, "showOnceCurrentDialog", False)
            compiled["requireValidCue"] = require_bool(nc, key, "requireValidCue", False)
            compiled["addToHistory"] = require_bool(nc, key, "addToHistory", True)
            compiled["showConditions"] = validate_conditions(key, nc, "showConditions")
            compiled["selectConditions"] = validate_conditions(key, nc, "selectConditions")
            compiled["onSelect"] = validate_actions(key, nc, "onSelect")
            compiled["nextCues"] = validate_cue_selection(key, nc, "nextCues", "next_cue")
            if "expectedEffect" not in rec:
                collector.add("MISSING_EXPECTED_EFFECT", nsn.line, f"Answer '{key}' must specify 'expectedEffect'", node=key, field="expectedEffect")
            else:
                compiled["expectedEffect"] = rec["expectedEffect"]
            if "locKey" in rec and "text" in rec:
                localizations.append({
                    "key": rec["locKey"],
                    "node": key,
                    "sourceFile": source_label,
                    "sourceLine": rec["textLine"],
                    "ru": rec["text"].get("ru", ""),
                    "en": rec["text"].get("en", ""),
                })
            effects_log.append({
                "node": key,
                "guid": rec["guid"],
                "kind": kind,
                "expectedEffect": rec.get("expectedEffect"),
                "onSelect": compiled["onSelect"],
                "sourceFile": source_label,
                "sourceLine": rec.get("expectedEffectLine", rec["sourceLine"]),
            })

        elif kind == "answers_list":
            compiled["showOnce"] = require_bool(nc, key, "showOnce", False)
            compiled["conditions"] = validate_conditions(key, nc, "conditions")
            compiled["answers"] = validate_answer_list(key, nc, "answers", "answers_list_item")
            if not compiled["answers"]:
                collector.add("EMPTY_ANSWERS_LIST", nsn.line, f"answers_list '{key}' must contain at least one answer", node=key, field="answers")

        elif kind == "check":
            stat_sn = nc.get("stat")
            if stat_sn is None or not isinstance(stat_sn.value, str) or stat_sn.value not in ALLOWED_CHECK_STATS:
                collector.add(
                    "INVALID_CHECK_STAT",
                    stat_sn.line if stat_sn else nsn.line,
                    f"Check '{key}' has unsupported stat {(stat_sn.value if stat_sn else None)!r}",
                    node=key,
                    field="stat",
                )
            dc_sn = nc.get("dc")
            if dc_sn is None or not isinstance(dc_sn.value, int) or isinstance(dc_sn.value, bool) or dc_sn.value < 0:
                collector.add(
                    "INVALID_CHECK_DC",
                    dc_sn.line if dc_sn else nsn.line,
                    f"Check '{key}' requires integer dc >= 0",
                    node=key,
                    field="dc",
                )
            compiled["stat"] = stat_sn.value if stat_sn else ""
            compiled["dc"] = dc_sn.value if dc_sn else 0
            compiled["hidden"] = require_bool(nc, key, "hidden", False)
            compiled["showOnce"] = require_bool(nc, key, "showOnce", False)
            compiled["showOnceCurrentDialog"] = require_bool(nc, key, "showOnceCurrentDialog", False)
            compiled["conditions"] = validate_conditions(key, nc, "conditions")
            succ_sn = nc.get("success")
            fail_sn = nc.get("fail")
            if succ_sn is None:
                collector.add("BROKEN_REF", nsn.line, f"Check '{key}' is missing 'success' cue", node=key, field="success")
                compiled["success"] = None
            else:
                compiled["success"] = validate_ref(key, succ_sn, "success", CUE_TARGET_KINDS, "check_success", 0)
            if fail_sn is None:
                collector.add("BROKEN_REF", nsn.line, f"Check '{key}' is missing 'fail' cue", node=key, field="fail")
                compiled["fail"] = None
            else:
                compiled["fail"] = validate_ref(key, fail_sn, "fail", CUE_TARGET_KINDS, "check_fail", 1)

        elif kind == "flag":
            pass

        compiled_nodes.append(compiled)

    if collector.errors:
        return None, None, collector.errors

    manifest = {
        "schema": SUPPORTED_SCHEMA,
        "game": SUPPORTED_GAME,
        "owner": owner,
        "version": version,
        "prefix": prefix,
        "sourceFile": source_label,
        "sourceSha256": source_sha,
        "registryFile": rel_posix(registry_path, base_dir),
        "registrySha256": registry_sha,
        "indexVerification": index_meta,
        "rootDialog": {
            "key": root_dialog_key,
            "guid": nodes_by_key[root_dialog_key]["guid"],
            "sourceLine": rc["dialog"].line,
        },
        "nodes": [
            {
                **{k: v for k, v in node.items() if k not in ("answers", "firstCues", "nextCues", "continue")},
                **({"cueStrategy": "Random"} if any(node.get(k, {}).get("strategy") == "Random"
                                                     for k in ("firstCues", "nextCues", "continue")) else {}),
            }
            for node in compiled_nodes
        ],
        "transitions": transitions,
        "localization": localizations,
        "effects": effects_log,
    }

    cs_source = emit_csharp(manifest, compiled_nodes, nodes_by_key)
    return manifest, cs_source, []


def _emit_conditions_expr(cond_block: dict[str, Any], node_key: str, prefix_tag: str) -> str:
    items = cond_block["items"]
    if not items:
        # Unity tolerates null but dialogue previews enumerate the array during view binding.
        return "new ConditionsChecker { Conditions = Array.Empty<Condition>() }"
    op = f"Operation.{cond_block['operation']}"
    parts: list[str] = []
    for idx, c in enumerate(items):
        cname = cs_str(f"${node_key}_{prefix_tag}_{idx}_L{c['sourceLine']}")
        if c["type"] == "answer_selected":
            parts.append(
                f"MakeAnswerSelected({cname}, {cs_str(c['targetGuid'])}, "
                f"{'true' if c['currentDialog'] else 'false'}, {'true' if c['not'] else 'false'})"
            )
        elif c["type"] == "flag_unlocked":
            vals = ", ".join(str(v) for v in c["values"])
            vals_expr = f"new List<int> {{ {vals} }}" if vals else "new List<int>()"
            parts.append(
                f"MakeFlagUnlocked({cname}, {cs_str(c['targetGuid'])}, {vals_expr}, "
                f"{'true' if c['exceptValues'] else 'false'}, {'true' if c['not'] else 'false'})"
            )
    return f"new ConditionsChecker {{ Operation = {op}, Conditions = new Condition[] {{ {', '.join(parts)} }} }}"


def _emit_actions_expr(actions: list[dict[str, Any]], node_key: str, prefix_tag: str) -> str:
    if not actions:
        return "new ActionList()"
    parts: list[str] = []
    for idx, a in enumerate(actions):
        aname = cs_str(f"${node_key}_{prefix_tag}_{idx}_L{a['sourceLine']}")
        if a["type"] == "recruit_companion":
            parts.append(
                f"makeRecruit({cs_str(a['companionGuid'])}, {'true' if a['matchPlayerXpExactly'] else 'false'})"
            )
        elif a["type"] == "unlock_flag":
            parts.append(f"MakeUnlockFlag({aname}, {cs_str(a['targetGuid'])}, {a['value']})")
        elif a["type"] == "increment_flag":
            parts.append(
                f"MakeIncrementFlag({aname}, {cs_str(a['targetGuid'])}, {a['value']}, "
                f"{'true' if a['unlockIfNot'] else 'false'})"
            )
    return f"new ActionList {{ Actions = new GameAction[] {{ {', '.join(parts)} }} }}"


def _emit_cue_selection_expr(sel: dict[str, Any], nodes_by_key: dict[str, dict[str, Any]]) -> str:
    if not sel["cues"]:
        return "new CueSelection()"
    refs = ", ".join(
        f"Ref<BlueprintCueBaseReference>({cs_str(nodes_by_key[target]['guid'])})"
        for target, _line in sel["cues"]
    )
    return (
        f"new CueSelection {{ Strategy = Strategy.{sel['strategy']}, "
        f"Cues = new List<BlueprintCueBaseReference> {{ {refs} }} }}"
    )


def emit_csharp(
    manifest: dict[str, Any],
    compiled_nodes: list[dict[str, Any]],
    nodes_by_key: dict[str, dict[str, Any]],
) -> str:
    src = manifest["sourceFile"]
    lines: list[str] = [
        f"// Auto-generated by dialog_builder.py from {src} (schema {manifest['schema']}, version {manifest['version']}).",
        f"// Source SHA-256: {manifest['sourceSha256']}",
        f"// Registry SHA-256: {manifest['registrySha256']}",
        "// Do not edit manually; modify the .dialog.json specification and rebuild.",
        "using System;",
        "using System.Collections.Generic;",
        "using HarmonyLib;",
        "using Kingmaker.Blueprints;",
        "using Kingmaker.Designers.EventConditionActionSystem.Actions;",
        "using Kingmaker.Designers.EventConditionActionSystem.Conditions;",
        "using Kingmaker.Designers.EventConditionActionSystem.Evaluators;",
        "using Kingmaker.DialogSystem;",
        "using Kingmaker.DialogSystem.Blueprints;",
        "using Kingmaker.ElementsSystem;",
        "using Kingmaker.EntitySystem.Stats;",
        "using Kingmaker.Localization;",
        "using Kingmaker.Localization.Shared;",
        "",
        "namespace PathfinderToolkit.Generated",
        "{",
        "    internal static class GeneratedDialogs",
        "    {",
        f"        public const string SourceFile = {cs_str(src)};",
        f"        public const string SourceSha256 = {cs_str(manifest['sourceSha256'])};",
        f"        public const string DialogVersion = {cs_str(manifest['version'])};",
        f"        public const string PrimaryDialogId = {cs_str(manifest['rootDialog']['guid'])};",
        "",
        "        public static readonly string[] AllBlueprintIds = new[]",
        "        {",
    ]
    for node in compiled_nodes:
        lines.append(f"            {cs_str(node['guid'])}, // {node['key']} ({node['kind']}) @ {src}:L{node['sourceLine']}")
    lines += [
        "        };",
        "",
        "        public static readonly IReadOnlyDictionary<string, string> NodeSources = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)",
        "        {",
    ]
    for node in compiled_nodes:
        lines.append(f"            [{cs_str(node['guid'])}] = {cs_str(src + ':L' + str(node['sourceLine']))},")
    lines += [
        "        };",
        "",
        "        public static void RegisterLocalizations(LocalizationPack pack)",
        "        {",
        "            if (pack == null || pack.Locale == Locale.Sound) return;",
        "            bool ru = pack.Locale == Locale.ruRU;",
    ]
    for loc in manifest["localization"]:
        lines.append(f"            // {loc['node']} @ {loc['sourceFile']}:L{loc['sourceLine']}")
        lines.append(f"            pack.PutString({cs_str(loc['key'])}, ru ? {cs_str(loc['ru'])} : {cs_str(loc['en'])});")
    lines += [
        "        }",
        "",
        "        static T Ref<T>(string id) where T : BlueprintReferenceBase, new()",
        "        {",
        "            var result = new T();",
        "            AccessTools.Field(typeof(BlueprintReferenceBase), \"deserializedGuid\").SetValue(result, BlueprintGuid.Parse(id));",
        "            return result;",
        "        }",
        "",
        "        static void Set(object owner, string field, object value) =>",
        "            AccessTools.Field(owner.GetType(), field).SetValue(owner, value);",
        "",
        "        static AnswerSelected MakeAnswerSelected(string name, string answerGuid, bool currentDialog, bool not)",
        "        {",
        "            var c = new AnswerSelected { name = name, CurrentDialog = currentDialog, Not = not };",
        "            Set(c, \"m_Answer\", Ref<BlueprintAnswerReference>(answerGuid));",
        "            return c;",
        "        }",
        "",
        "        static FlagUnlocked MakeFlagUnlocked(string name, string flagGuid, List<int> values, bool exceptValues, bool not)",
        "        {",
        "            var c = new FlagUnlocked { name = name, SpecifiedValues = values, ExceptSpecifiedValues = exceptValues, Not = not };",
        "            Set(c, \"m_ConditionFlag\", Ref<BlueprintUnlockableFlagReference>(flagGuid));",
        "            return c;",
        "        }",
        "",
        "        static UnlockFlag MakeUnlockFlag(string name, string flagGuid, int flagValue)",
        "        {",
        "            var a = new UnlockFlag { name = name, flagValue = flagValue };",
        "            Set(a, \"m_flag\", Ref<BlueprintUnlockableFlagReference>(flagGuid));",
        "            return a;",
        "        }",
        "",
        "        static IncrementFlagValue MakeIncrementFlag(string name, string flagGuid, int delta, bool unlockIfNot)",
        "        {",
        "            var a = new IncrementFlagValue { name = name, UnlockIfNot = unlockIfNot, Value = new IntConstant { Value = delta } };",
        "            Set(a, \"m_Flag\", Ref<BlueprintUnlockableFlagReference>(flagGuid));",
        "            return a;",
        "        }",
        "",
        "        public static BlueprintScriptableObject[] CreateAll(Func<string, bool, GameAction> makeRecruit, out BlueprintDialog primaryDialog)",
        "        {",
        "            if (makeRecruit == null) throw new ArgumentNullException(nameof(makeRecruit));",
        "            var created = new List<BlueprintScriptableObject>();",
        "            primaryDialog = null;",
    ]

    # Emit in deterministic dependency-friendly order: flags -> answers -> answers_list -> checks -> cues -> dialogs
    order_rank = {"flag": 0, "answer": 1, "answers_list": 2, "check": 3, "cue": 4, "dialog": 5}
    for node in sorted(compiled_nodes, key=lambda n: (order_rank[n["kind"]], n["sourceLine"])):
        key = node["key"]
        var = cs_ident(key)
        kind = node["kind"]
        lines.append(f"            // {kind} {key} @ {src}:L{node['sourceLine']}")
        if "expectedEffect" in node and node["expectedEffect"]:
            lines.append(f"            // Expected effect: {node['expectedEffect']}")

        if kind == "flag":
            lines.append(f"            var {var} = new BlueprintUnlockableFlag {{ name = {cs_str(node['name'])}, AssetGuid = BlueprintGuid.Parse({cs_str(node['guid'])}) }};")
            lines.append(f"            created.Add({var});")

        elif kind == "answer":
            show_cond = _emit_conditions_expr(node["showConditions"], key, "show")
            sel_cond = _emit_conditions_expr(node["selectConditions"], key, "sel")
            on_select = _emit_actions_expr(node["onSelect"], key, "onSelect")
            next_cues = _emit_cue_selection_expr(node["nextCues"], nodes_by_key)
            lines += [
                f"            var {var} = new BlueprintAnswer",
                "            {",
                f"                name = {cs_str(node['name'])},",
                f"                AssetGuid = BlueprintGuid.Parse({cs_str(node['guid'])}),",
                f"                Text = new LocalizedString {{ Key = {cs_str(node['locKey'])} }},",
                f"                ShowOnce = {'true' if node['showOnce'] else 'false'},",
                f"                ShowOnceCurrentDialog = {'true' if node['showOnceCurrentDialog'] else 'false'},",
                f"                RequireValidCue = {'true' if node['requireValidCue'] else 'false'},",
                f"                AddToHistory = {'true' if node['addToHistory'] else 'false'},",
                f"                NextCue = {next_cues},",
                "                ShowCheck = new ShowCheck(),",
                "                CharacterSelection = new CharacterSelection(),",
                f"                ShowConditions = {show_cond},",
                f"                SelectConditions = {sel_cond},",
                "                FakeChecks = Array.Empty<CheckData>(),",
                f"                OnSelect = {on_select}",
                "            };",
                f"            created.Add({var});",
            ]

        elif kind == "answers_list":
            cond = _emit_conditions_expr(node["conditions"], key, "cond")
            ans_refs = ", ".join(
                f"Ref<BlueprintAnswerBaseReference>({cs_str(nodes_by_key[t]['guid'])})"
                for t, _l in node["answers"]
            )
            lines += [
                f"            var {var} = new BlueprintAnswersList",
                "            {",
                f"                name = {cs_str(node['name'])},",
                f"                AssetGuid = BlueprintGuid.Parse({cs_str(node['guid'])}),",
                f"                ShowOnce = {'true' if node['showOnce'] else 'false'},",
                f"                Conditions = {cond},",
                f"                Answers = new List<BlueprintAnswerBaseReference> {{ {ans_refs} }}",
                "            };",
                f"            created.Add({var});",
            ]

        elif kind == "check":
            cond = _emit_conditions_expr(node["conditions"], key, "cond")
            succ_guid = nodes_by_key[node["success"]]["guid"]
            fail_guid = nodes_by_key[node["fail"]]["guid"]
            lines += [
                f"            var {var} = new BlueprintCheck",
                "            {",
                f"                name = {cs_str(node['name'])},",
                f"                AssetGuid = BlueprintGuid.Parse({cs_str(node['guid'])}),",
                f"                Type = StatType.{node['stat']},",
                f"                DC = {node['dc']},",
                f"                Hidden = {'true' if node['hidden'] else 'false'},",
                f"                ShowOnce = {'true' if node['showOnce'] else 'false'},",
                f"                ShowOnceCurrentDialog = {'true' if node['showOnceCurrentDialog'] else 'false'},",
                f"                Conditions = {cond}",
                "            };",
                f"            Set({var}, \"m_Success\", Ref<BlueprintCueBaseReference>({cs_str(succ_guid)}));",
                f"            Set({var}, \"m_Fail\", Ref<BlueprintCueBaseReference>({cs_str(fail_guid)}));",
                f"            created.Add({var});",
            ]

        elif kind == "cue":
            cond = _emit_conditions_expr(node["conditions"], key, "cond")
            on_show = _emit_actions_expr(node["onShow"], key, "onShow")
            on_stop = _emit_actions_expr(node["onStop"], key, "onStop")
            cont = _emit_cue_selection_expr(node["continue"], nodes_by_key)
            ans_refs = ", ".join(
                f"Ref<BlueprintAnswerBaseReference>({cs_str(nodes_by_key[t]['guid'])})"
                for t, _l in node["answers"]
            )
            ans_expr = f"new List<BlueprintAnswerBaseReference> {{ {ans_refs} }}" if ans_refs else "new List<BlueprintAnswerBaseReference>()"
            lines += [
                f"            var {var} = new BlueprintCue",
                "            {",
                f"                name = {cs_str(node['name'])},",
                f"                AssetGuid = BlueprintGuid.Parse({cs_str(node['guid'])}),",
                f"                Text = new LocalizedString {{ Key = {cs_str(node['locKey'])} }},",
                "                Speaker = new DialogSpeaker(),",
                f"                ShowOnce = {'true' if node['showOnce'] else 'false'},",
                f"                ShowOnceCurrentDialog = {'true' if node['showOnceCurrentDialog'] else 'false'},",
                f"                Conditions = {cond},",
                f"                OnShow = {on_show},",
                f"                OnStop = {on_stop},",
                f"                Answers = {ans_expr},",
                f"                Continue = {cont}",
                "            };",
                f"            created.Add({var});",
            ]

        elif kind == "dialog":
            first_cues = _emit_cue_selection_expr(node["firstCues"], nodes_by_key)
            cond = _emit_conditions_expr(node["conditions"], key, "cond")
            start_act = _emit_actions_expr(node["startActions"], key, "start")
            finish_act = _emit_actions_expr(node["finishActions"], key, "finish")
            lines += [
                f"            var {var} = new BlueprintDialog",
                "            {",
                f"                name = {cs_str(node['name'])},",
                f"                AssetGuid = BlueprintGuid.Parse({cs_str(node['guid'])}),",
                f"                FirstCue = {first_cues},",
                f"                Conditions = {cond},",
                f"                StartActions = {start_act},",
                f"                FinishActions = {finish_act},",
                "                ReplaceActions = new ActionList(),",
                f"                TurnPlayer = {'true' if node['turnPlayer'] else 'false'},",
                f"                TurnFirstSpeaker = {'true' if node['turnFirstSpeaker'] else 'false'}",
                "            };",
                f"            created.Add({var});",
            ]
            if key == manifest["rootDialog"]["key"]:
                lines.append(f"            primaryDialog = {var};")

    lines += [
        "            if (primaryDialog == null) throw new InvalidOperationException(\"Primary dialog was not created.\");",
        "            return created.ToArray();",
        "        }",
        "    }",
        "}",
        "",
    ]
    return "\n".join(lines)


def write_if_changed(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file() and path.read_text(encoding="utf-8") == content:
        return
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(content, encoding="utf-8", newline="\n")
    tmp.replace(path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate and build WotR dialog blueprints from versioned JSON.")
    sub = parser.add_subparsers(dest="command", required=True)

    for cmd in ("validate", "build"):
        p = sub.add_parser(cmd)
        p.add_argument("spec", type=Path, help="Path to *.dialog.json")
        p.add_argument("--registry", type=Path, required=True, help="Path to blueprint-ids.json")
        p.add_argument("--base-dir", type=Path, default=None, help="Base directory for relative source paths")
        p.add_argument("--manifest", type=Path, default=None, help="Output path for JSON trace manifest")
        p.add_argument("--verify-index", type=Path, default=None, help="Optional WOTR.sqlite index for vanilla GUID collision check")
        if cmd == "build":
            p.add_argument("--cs-out", type=Path, required=True, help="Output path for generated C# file")

    args = parser.parse_args(argv)
    base_dir = args.base_dir or args.registry.resolve().parent
    manifest, cs_source, errors = validate_and_compile(
        args.spec.resolve(),
        args.registry.resolve(),
        base_dir=base_dir,
        verify_index=args.verify_index.resolve() if args.verify_index else None,
    )
    if errors:
        payload = {"status": "error", "errorCount": len(errors), "errors": errors}
        print(json.dumps(payload, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1

    assert manifest is not None and cs_source is not None
    if args.command == "build":
        write_if_changed(args.cs_out, cs_source)
    if args.manifest is not None:
        write_if_changed(args.manifest, json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")

    summary = {
        "status": "ok",
        "command": args.command,
        "owner": manifest["owner"],
        "version": manifest["version"],
        "sourceFile": manifest["sourceFile"],
        "sourceSha256": manifest["sourceSha256"],
        "nodes": len(manifest["nodes"]),
        "transitions": len(manifest["transitions"]),
        "localizations": len(manifest["localization"]),
        "indexVerification": manifest["indexVerification"],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

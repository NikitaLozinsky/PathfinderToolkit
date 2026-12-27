"""Evidence, provenance, conflict and staleness model for Class Lab (card 23.1.2).

Attaches verifiable field/method references, game versions, mod profiles and
evidence kinds (data, code, observation, calculation, interpretation,
hypothesis) to every claim about a WotR or Kingmaker class/archetype.
"""
import argparse
from collections import defaultdict
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys

import api
import blueprints as bp
import class_registry as cr

SCHEMA_VERSION = 1

EVIDENCE_KINDS = (
    "data",
    "code",
    "observation",
    "calculation",
    "interpretation",
    "hypothesis",
)

# Relative evidentiary weight for triage only — lower-weight claims are NEVER discarded.
EVIDENCE_PRIORITY = {
    "observation": 1,
    "code": 2,
    "data": 3,
    "calculation": 4,
    "interpretation": 5,
    "hypothesis": 6,
}

DEFAULT_MOD_PROFILE = {
    "kind": "vanilla_static",
    "activeMods": [],
    "profileHash": None,
}


def make_claim(
    *,
    claim_id,
    game,
    subject_guid,
    subject_name,
    subject_kind,
    prop,
    value,
    evidence_kind,
    source_ref,
    version,
    mod_profile=None,
    note=None,
):
    if game not in api.FOLDERS:
        raise ValueError(f"Unsupported game: {game}")
    if evidence_kind not in EVIDENCE_KINDS:
        raise ValueError(f"Invalid evidenceKind: {evidence_kind}. Expected one of {EVIDENCE_KINDS}")
    if not isinstance(source_ref, dict) or not source_ref.get("kind"):
        raise ValueError("sourceRef must be a dict with at least a 'kind' field")
    if not isinstance(version, dict):
        raise ValueError("version must be a dict")

    profile = dict(DEFAULT_MOD_PROFILE)
    if mod_profile:
        profile.update(mod_profile)

    return {
        "claimId": claim_id,
        "game": game,
        "subject": {
            "key": f"{game}:{subject_guid.lower()}",
            "guid": subject_guid.lower(),
            "name": subject_name,
            "kind": subject_kind,
        },
        "property": prop,
        "value": value,
        "evidenceKind": evidence_kind,
        "sourceRef": source_ref,
        "version": {
            "blueprintRevision": version.get("blueprintRevision"),
            "gameAssemblySha256": version.get("gameAssemblySha256"),
            "apiAssemblyVersion": version.get("apiAssemblyVersion"),
        },
        "modProfile": profile,
        "note": note,
    }


def evaluate_staleness(claim, current_version, current_mod_profile=None):
    """Compare a claim's recorded version & mod profile against current versions.

    Never mutates or deletes the original claim; returns a freshness descriptor
    so callers can keep both historical and current evidence visible.
    """
    reasons = []
    c_ver = claim.get("version") or {}
    cur_ver = current_version or {}

    c_bp = c_ver.get("blueprintRevision")
    cur_bp = cur_ver.get("blueprintRevision")
    if c_bp and cur_bp and c_bp != cur_bp:
        reasons.append("blueprint_revision_changed")

    c_sha = c_ver.get("gameAssemblySha256")
    cur_sha = cur_ver.get("gameAssemblySha256")
    if c_sha and cur_sha and c_sha.upper() != cur_sha.upper():
        reasons.append("assembly_sha256_changed")

    c_asm = c_ver.get("apiAssemblyVersion")
    cur_asm = cur_ver.get("apiAssemblyVersion")
    if c_asm and cur_asm and c_asm != cur_asm:
        reasons.append("api_version_changed")

    if current_mod_profile is not None:
        c_prof = claim.get("modProfile") or DEFAULT_MOD_PROFILE
        if (
            c_prof.get("kind") != current_mod_profile.get("kind")
            or sorted(c_prof.get("activeMods") or []) != sorted(current_mod_profile.get("activeMods") or [])
            or c_prof.get("profileHash") != current_mod_profile.get("profileHash")
        ):
            reasons.append("mod_profile_changed")

    if reasons:
        return {"freshness": "stale", "staleReasons": reasons}
    if not (c_bp or c_sha or c_asm):
        return {"freshness": "unknown", "staleReasons": ["unversioned_claim"]}
    return {"freshness": "current", "staleReasons": []}


def _normalize_comparable_value(val):
    if isinstance(val, str):
        return val.strip().lower()
    if isinstance(val, (dict, list)):
        return json.dumps(val, sort_keys=True, ensure_ascii=False)
    return val


def evaluate_property_claims(claims, current_version=None, current_mod_profile=None):
    """Aggregate claims by (subject.key, property), detect conflicts and staleness.

    Guarantees:
    - All conflicting versions remain accessible via their links (sourceRef).
    - Absence of `observation` is reported as `observationStatus="not_observed"`
      with explicit rule `absenceOfObservationDoesNotDisprove=True`.
    - Stale claims are marked `freshness="stale"` without discarding them.
    """
    grouped = defaultdict(list)
    for claim in claims:
        key = (claim["subject"]["key"], claim["property"])
        enriched = dict(claim)
        if current_version is not None or current_mod_profile is not None:
            enriched["freshnessInfo"] = evaluate_staleness(claim, current_version, current_mod_profile)
        else:
            enriched["freshnessInfo"] = {"freshness": "unchecked", "staleReasons": []}
        grouped[key].append(enriched)

    properties = []
    for (subj_key, prop_name), items in sorted(grouped.items()):
        items_sorted = sorted(
            items,
            key=lambda c: (EVIDENCE_PRIORITY.get(c["evidenceKind"], 99), c["claimId"]),
        )
        kinds_present = sorted({c["evidenceKind"] for c in items_sorted}, key=lambda k: EVIDENCE_PRIORITY[k])
        has_observation = "observation" in kinds_present
        stale_count = sum(1 for c in items_sorted if c["freshnessInfo"]["freshness"] == "stale")

        # Group distinct normalized values to detect conflicts while preserving all links
        value_buckets = defaultdict(list)
        for c in items_sorted:
            value_buckets[_normalize_comparable_value(c["value"])].append(c)

        conflicts = []
        if len(value_buckets) > 1:
            # Build pairwise conflict records between distinct evidence kinds / values
            for i in range(len(items_sorted)):
                for j in range(i + 1, len(items_sorted)):
                    a, b = items_sorted[i], items_sorted[j]
                    if _normalize_comparable_value(a["value"]) != _normalize_comparable_value(b["value"]):
                        pair_label = f"{a['evidenceKind']}_vs_{b['evidenceKind']}"
                        conflicts.append({
                            "conflictKind": pair_label,
                            "left": {
                                "claimId": a["claimId"],
                                "evidenceKind": a["evidenceKind"],
                                "value": a["value"],
                                "freshness": a["freshnessInfo"]["freshness"],
                                "sourceRef": a["sourceRef"],
                                "version": a["version"],
                                "modProfile": a["modProfile"],
                            },
                            "right": {
                                "claimId": b["claimId"],
                                "evidenceKind": b["evidenceKind"],
                                "value": b["value"],
                                "freshness": b["freshnessInfo"]["freshness"],
                                "sourceRef": b["sourceRef"],
                                "version": b["version"],
                                "modProfile": b["modProfile"],
                            },
                        })

        if has_observation:
            obs_status = "observed"
            obs_note = None
        else:
            obs_status = "not_observed"
            obs_note = "Отсутствие наблюдения не доказывает отсутствие механики."

        properties.append({
            "subject": items_sorted[0]["subject"],
            "property": prop_name,
            "hasConflict": bool(conflicts),
            "conflictCount": len(conflicts),
            "conflicts": conflicts,
            "evidenceKinds": kinds_present,
            "observationStatus": obs_status,
            "absenceOfObservationDoesNotDisprove": True,
            "observationNote": obs_note,
            "staleClaimsCount": stale_count,
            "hasStaleClaims": stale_count > 0,
            "claims": items_sorted,
        })

    return {
        "schema": SCHEMA_VERSION,
        "summary": {
            "totalProperties": len(properties),
            "totalClaims": len(claims),
            "conflictingProperties": sum(1 for p in properties if p["hasConflict"]),
            "staleClaims": sum(p["staleClaimsCount"] for p in properties),
            "unobservedProperties": sum(1 for p in properties if p["observationStatus"] == "not_observed"),
        },
        "properties": properties,
    }


def _find_code_symbol(game, api_db_path, owner, member_name):
    if not api_db_path or not Path(api_db_path).is_file():
        return None
    try:
        with closing(sqlite3.connect(Path(api_db_path).as_uri() + "?mode=ro", uri=True)) as db:
            if db.execute("pragma user_version").fetchone() != (1,):
                return None
            if db.execute("select game from snapshot").fetchall() != [(game,)]:
                return None
            row = db.execute(
                "select assembly, owner, kind, name, signature from members where owner=? and name=? limit 1",
                (owner, member_name),
            ).fetchone()
            if not row:
                return None
            asm, dec_owner, kind, name, sig = row
            src = api.source_type(game, asm, dec_owner)
            return {
                "kind": "code_symbol",
                "assembly": asm,
                "declaringType": dec_owner,
                "memberKind": kind,
                "member": name,
                "signature": sig,
                "source": src.get("source"),
                "file": src.get("file"),
                "line": src.get("line"),
            }
    except sqlite3.DatabaseError:
        return None


def extract_class_claims(game, query, registry_path=None, bp_db_path=None, api_db_path=None):
    """Extract verifiable vanilla static claims (data, code, interpretation) for a class."""
    reg_file = Path(registry_path) if registry_path else cr.default_registry_path(game)
    if not reg_file.is_file():
        raise FileNotFoundError(f"Registry not found: {reg_file}. Run class_registry.py build {game} first.")
    reg = json.loads(reg_file.read_text(encoding="utf-8-sig"))
    matches = cr.find_entries(reg, query)
    if not matches:
        return {"game": game, "query": query, "count": 0, "entries": []}

    b_db = Path(bp_db_path) if bp_db_path else (bp.CACHE / f"{game}.sqlite")
    a_db = Path(api_db_path) if api_db_path else api.database(game)
    versions = reg.get("versions") or {}
    root_path = (reg.get("scope") or {}).get("blueprintRootPath")
    root_guid = (reg.get("scope") or {}).get("blueprintRootGuid")

    desc_by_guid = {}
    if b_db.is_file():
        with closing(sqlite3.connect(b_db.as_uri() + "?mode=ro", uri=True)) as db:
            for m in matches:
                row = db.execute(
                    """select s.field, s.key, s.ru, s.en, s.embedded
                       from strings s join objects o on o.id = s.object_id
                       where o.guid=? and s.field='LocalizedDescription' limit 1""",
                    (m["guid"],),
                ).fetchone()
                if row:
                    desc_by_guid[m["guid"]] = {
                        "field": row[0],
                        "key": row[1],
                        "ru": row[2],
                        "en": row[3] or row[4],
                    }

    # Check BlueprintCharacterClass code symbol in local API index
    code_hitdie = _find_code_symbol(game, a_db, "Kingmaker.Blueprints.Classes.BlueprintCharacterClass", "HitDie")
    code_prestige = _find_code_symbol(game, a_db, "Kingmaker.Blueprints.Classes.BlueprintCharacterClass", "PrestigeClass")

    results = []
    for m in matches:
        claims = []
        guid = m["guid"]
        name = m["name"]
        ekind = m["kind"]
        rel_path = m["path"]
        sig = m.get("signals") or {}
        prefix = "Data." if game == "WOTR" else ""

        # Category claim backed by BlueprintRoot + class fields
        claims.append(make_claim(
            claim_id=f"{game}:{guid}:category:data",
            game=game,
            subject_guid=guid,
            subject_name=name,
            subject_kind=ekind,
            prop="category",
            value=m["category"],
            evidence_kind="data",
            source_ref={
                "kind": "blueprint_field",
                "guid": guid,
                "path": rel_path,
                "fieldPath": f"{prefix}PrestigeClass / BlueprintRoot.Progression",
                "rootGuid": root_guid,
                "rootPath": root_path,
            },
            version=versions,
        ))

        if ekind == "class":
            if "hitDie" in sig:
                claims.append(make_claim(
                    claim_id=f"{game}:{guid}:hitDie:data",
                    game=game,
                    subject_guid=guid,
                    subject_name=name,
                    subject_kind=ekind,
                    prop="hitDie",
                    value=sig["hitDie"],
                    evidence_kind="data",
                    source_ref={
                        "kind": "blueprint_field",
                        "guid": guid,
                        "path": rel_path,
                        "fieldPath": f"{prefix}HitDie",
                    },
                    version=versions,
                ))
                if code_hitdie:
                    claims.append(make_claim(
                        claim_id=f"{game}:{guid}:hitDie:code",
                        game=game,
                        subject_guid=guid,
                        subject_name=name,
                        subject_kind=ekind,
                        prop="hitDie_schema",
                        value=code_hitdie["signature"],
                        evidence_kind="code",
                        source_ref=code_hitdie,
                        version=versions,
                    ))

            if "skillPoints" in sig:
                claims.append(make_claim(
                    claim_id=f"{game}:{guid}:skillPoints:data",
                    game=game,
                    subject_guid=guid,
                    subject_name=name,
                    subject_kind=ekind,
                    prop="skillPoints",
                    value=sig["skillPoints"],
                    evidence_kind="data",
                    source_ref={
                        "kind": "blueprint_field",
                        "guid": guid,
                        "path": rel_path,
                        "fieldPath": f"{prefix}SkillPoints",
                    },
                    version=versions,
                ))

            if "isPrestigeClass" in sig:
                claims.append(make_claim(
                    claim_id=f"{game}:{guid}:isPrestigeClass:data",
                    game=game,
                    subject_guid=guid,
                    subject_name=name,
                    subject_kind=ekind,
                    prop="isPrestigeClass",
                    value=sig["isPrestigeClass"],
                    evidence_kind="data",
                    source_ref={
                        "kind": "blueprint_field",
                        "guid": guid,
                        "path": rel_path,
                        "fieldPath": f"{prefix}PrestigeClass",
                    },
                    version=versions,
                ))
                if code_prestige:
                    claims.append(make_claim(
                        claim_id=f"{game}:{guid}:isPrestigeClass:code",
                        game=game,
                        subject_guid=guid,
                        subject_name=name,
                        subject_kind=ekind,
                        prop="isPrestigeClass_schema",
                        value=code_prestige["signature"],
                        evidence_kind="code",
                        source_ref=code_prestige,
                        version=versions,
                    ))

        desc = desc_by_guid.get(guid)
        if desc and (desc.get("ru") or desc.get("en")):
            claims.append(make_claim(
                claim_id=f"{game}:{guid}:description:interpretation",
                game=game,
                subject_guid=guid,
                subject_name=name,
                subject_kind=ekind,
                prop="localizedDescription",
                value={"ru": desc.get("ru"), "en": desc.get("en")},
                evidence_kind="interpretation",
                source_ref={
                    "kind": "localized_text",
                    "guid": guid,
                    "path": rel_path,
                    "fieldPath": f"{prefix}LocalizedDescription",
                    "localizationKey": desc.get("key"),
                },
                version=versions,
                note="Текст локализации является описанием (interpretation), а не доказательством рантайм-механики.",
            ))

        evaluated = evaluate_property_claims(claims, current_version=versions, current_mod_profile=DEFAULT_MOD_PROFILE)
        results.append({
            "subject": m["key"],
            "name": name,
            "guid": guid,
            "kind": ekind,
            "category": m["category"],
            "evaluation": evaluated,
        })

    return {
        "schema": SCHEMA_VERSION,
        "game": game,
        "query": query,
        "scope": {
            "source": "static_registry_blueprints_and_api",
            "modProfile": DEFAULT_MOD_PROFILE,
            "absenceOfObservationDoesNotDisprove": True,
            "evidenceKindsSupported": list(EVIDENCE_KINDS),
        },
        "count": len(results),
        "entries": results,
    }


def _emit(data, out_path=None):
    text = json.dumps(data, indent=2, ensure_ascii=False)
    if out_path:
        p = Path(out_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text + "\n", encoding="utf-8")
    else:
        sys.stdout.buffer.write((text + "\n").encode("utf-8"))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Class Lab evidence, conflict and staleness evaluator (card 23.1.2).")
    sub = parser.add_subparsers(dest="action", required=True)

    p_ext = sub.add_parser("extract", help="Extract verifiable static claims for a class/archetype from local indexes.")
    p_ext.add_argument("game", choices=sorted(api.FOLDERS.keys()))
    p_ext.add_argument("query", help="GUID, internal name, or RU/EN localized name")
    p_ext.add_argument("--registry", type=Path, help="Override path to <GAME>-registry.json")
    p_ext.add_argument("--bp-db", type=Path, help="Override path to <GAME>.sqlite")
    p_ext.add_argument("--api-db", type=Path, help="Override path to <GAME>-api.sqlite")
    p_ext.add_argument("--output", type=Path, help="Write JSON to file")

    p_eval = sub.add_parser("evaluate", help="Evaluate a JSON bundle of claims for conflicts and staleness.")
    p_eval.add_argument("claims_file", type=Path, help="Path to JSON file containing a list of claims or {'claims': [...]}")
    p_eval.add_argument("--current-bp-rev", help="Current blueprint revision to check staleness against")
    p_eval.add_argument("--current-asm-sha", help="Current Assembly-CSharp.dll SHA-256")
    p_eval.add_argument("--current-profile", choices=["vanilla_static", "modded"], help="Current mod profile kind")
    p_eval.add_argument("--output", type=Path, help="Write JSON to file")

    args = parser.parse_args(argv)
    if args.action == "extract":
        res = extract_class_claims(
            args.game,
            args.query,
            registry_path=args.registry,
            bp_db_path=args.bp_db,
            api_db_path=args.api_db,
        )
        _emit(res, args.output)
        return 0 if res["count"] > 0 else 2

    raw = json.loads(args.claims_file.read_text(encoding="utf-8-sig"))
    claims = raw["claims"] if isinstance(raw, dict) and "claims" in raw else raw
    cur_ver = None
    if args.current_bp_rev or args.current_asm_sha:
        cur_ver = {
            "blueprintRevision": args.current_bp_rev,
            "gameAssemblySha256": args.current_asm_sha,
        }
    cur_prof = {"kind": args.current_profile, "activeMods": [], "profileHash": None} if args.current_profile else None
    res = evaluate_property_claims(claims, current_version=cur_ver, current_mod_profile=cur_prof)
    _emit(res, args.output)
    return 0


if __name__ == "__main__":
    sys.exit(main())

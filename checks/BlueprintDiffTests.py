"""Offline tests for src/Metadata/blueprint_diff.py (card 14.1.3)."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/Metadata"))

import blueprint_diff as diff  # noqa: E402
import blueprints as bp  # noqa: E402


AGATE_GUID = "b1cae77a29e4503438dc200b6b8a007e"
SHARD_GUID = "b352a456952e4d50b1b2069d7b8debd0"
ALT_SHARD_GUID = "11111111111111111111111111111111"
TOKEN_GUID = "94c78aad3d124516bd300efd60b86fb2"
VANILLA_NEW_GUID = "c3aadf871f4642918b3343fc02d4b39c"


def make_agate_dump():
    return {
        "AssetId": AGATE_GUID,
        "Data": {
            "$type": "bdd0ca0d56a2ac5479e67a3f2bda917f, BlueprintItem",
            "PrototypeLink": None,
            "m_Overrides": [],
            "Components": [
                {
                    "$type": "bbf7e743804d40a47bde0b27174f33a9, SpellComponent",
                    "m_Flags": 0,
                    "name": "$SpellComponent$1",
                    "PrototypeLink": {"guid": "", "name": ""},
                    "m_Overrides": [],
                    "School": "Enchantment",
                }
            ],
            "Comment": "",
            "m_DisplayNameText": {
                "m_Key": "26e64cab-fef7-4ae6-a171-13146af2c58d",
                "m_OwnerString": AGATE_GUID,
                "m_OwnerPropertyPath": "m_DisplayNameText",
                "m_JsonPath": "Strings/Agate.json",
                "Shared": None,
            },
            "m_FlavorText": {
                "m_Key": "",
                "m_OwnerString": "",
                "m_OwnerPropertyPath": "",
                "m_JsonPath": "",
                "Shared": {
                    "assetguid": "be5cfd1c9447ac14f9fcdb576349d468",
                    "stringkey": "e166f383-099d-4335-b07f-859fcc909d2a",
                },
            },
            "m_Icon": {"guid": "b43e5c14a4088574489be2e84afe8cb5", "fileid": 21300000},
            "m_Cost": 15,
            "m_Weight": 0.1,
            "m_ShardItem": f"!bp_{SHARD_GUID}",
            "TrashLootTypes": ["Gems"],
        },
        "Meta": {"ShadowDeleted": False},
    }


def make_runtime_agate_data(cost=15, shard=SHARD_GUID, extra_comp=None, school="Enchantment"):
    comps = [
        {
            "$type": "bbf7e743804d40a47bde0b27174f33a9, SpellComponent",
            "m_Flags": "0",
            "name": "$SpellComponent$1",
            "School": school,
        }
    ]
    if extra_comp:
        comps.append(extra_comp)
    return {
        "$type": "bdd0ca0d56a2ac5479e67a3f2bda917f, BlueprintItem",
        "PrototypeLink": "",
        "Components": comps,
        "Comment": None,
        "m_DisplayNameText": {
            "m_Key": "26e64cab-fef7-4ae6-a171-13146af2c58d",
            "Shared": None,
        },
        "m_FlavorText": {
            "m_Key": "e166f383-099d-4335-b07f-859fcc909d2a",
            "Shared": None,
        },
        "m_Icon": {"guid": "b43e5c14a4088574489be2e84afe8cb5", "fileid": 21300000},
        "m_Cost": cost,
        "m_Weight": 0.10000000149011612,  # float32 round-trip
        "m_ShardItem": f"!bp_{shard}" if shard else None,
        "TrashLootTypes": ["Gems"],
    }


def make_wire(guid, data, *, found=True, in_pack=True, provenance="vanilla_pack",
              evidence=None, components=None, issues=None, game="2.7.0x", state="area_ready"):
    return {
        "version": 1,
        "adapter": "WotR",
        "game": game,
        "state": state,
        "isolated": True,
        "frame": 500,
        "area": "bad465e5404604346bdf71ef50b3299a",
        "build": "0.2.0.0",
        "hash": "AABBCC",
        "blueprint": {
            "guid": guid,
            "found": found,
            "name": "Agate" if guid == AGATE_GUID else "CustomObject",
            "type": "BlueprintItem",
            "typeFullName": "Kingmaker.Blueprints.Items.BlueprintItem",
            "assembly": "Assembly-CSharp",
            "inPack": in_pack,
            "wasLoaded": True,
            "provenance": provenance,
            "evidence": evidence or [],
            "components": components or [],
            "loadedUmmMods": ["0ToyBox0@1.5.0", "TabletopTweaks-Base@2.8.0"],
            "loadedOmmMods": [],
            "dataJson": json.dumps(data) if data is not None else None,
            "issues": issues or [],
        },
    }


def make_test_index(tmp_dir, rows, partial=False, name="WOTR.sqlite"):
    idx = tmp_dir / name
    if idx.exists():
        idx.unlink()
    with closing(sqlite3.connect(idx)) as db:
        db.executescript("""
            create table objects(id integer primary key, path text unique, guid text, name text, kind text);
            create table metadata(value text);
        """)
        for path, guid, name, kind in rows:
            db.execute("insert into objects(path,guid,name,kind) values(?,?,?,?)", (path, guid, name, kind))
        meta = {
            "game": "WOTR",
            "format": bp.FORMAT,
            "revision": "rev-test-1",
            "counts": {"found": len(rows), "parsed": len(rows), "unsupported": 0, "damaged": 0, "skipped_links": 0},
            "ambiguous_guids": 0,
            "localization": False,
            "partial": partial,
        }
        db.execute("insert into metadata values(?)", (json.dumps(meta),))
        db.commit()
    return idx


def main():
    with TemporaryDirectory() as td:
        tmp = Path(td)
        bp_root = tmp / "blueprints"
        agate_path = bp_root / "Items/Jewelry/Agate.jbp"
        agate_path.parent.mkdir(parents=True)
        agate_path.write_text(json.dumps(make_agate_dump()), encoding="utf-8")
        idx = make_test_index(tmp, [("Items/Jewelry/Agate.jbp", AGATE_GUID, "Agate", "BlueprintItem")])

        # 1. Unchanged control (editor-only fields & float32 rounding normalized cleanly)
        w1 = make_wire(AGATE_GUID, make_runtime_agate_data(),
                       evidence=[{"kind": "pack_offset", "detail": "offset=1234"}])
        r1 = diff.compare_snapshot(w1, index_path=idx, blueprints_root=bp_root, expected_game_version="2.7.0x")
        assert r1["status"] == "unchanged", r1
        assert r1["fields"] == [] and r1["links"] == [], r1
        assert r1["unchangedLinks"] == 1
        assert r1["provenance"]["attribution"] == "vanilla"

        # 2. Intentionally modified field & link WITHOUT provenance -> NEVER attribute to loaded UMM mods!
        w2 = make_wire(AGATE_GUID, make_runtime_agate_data(cost=777, shard=ALT_SHARD_GUID),
                       evidence=[{"kind": "pack_offset", "detail": "offset=1234"}])
        r2 = diff.compare_snapshot(w2, index_path=idx, blueprints_root=bp_root)
        assert r2["status"] == "modified", r2
        cost_diff = [f for f in r2["fields"] if f["path"] == "Data.m_Cost"]
        assert cost_diff == [{"path": "Data.m_Cost", "kind": "changed", "dump": 15, "runtime": 777}], cost_diff
        assert r2["links"] == [{
            "status": "changed",
            "field": "Data.m_ShardItem",
            "dumpTarget": SHARD_GUID,
            "runtimeTarget": ALT_SHARD_GUID,
        }], r2["links"]
        assert r2["provenance"]["attribution"] == "unknown", r2["provenance"]
        assert r2["provenance"]["attributedMods"] == [], r2["provenance"]
        assert "0ToyBox0@1.5.0" in r2["sessionContext"]["loadedUmmMods"]

        # 3. Field filter restricts comparison to selected paths
        r2f = diff.compare_snapshot(w2, index_path=idx, blueprints_root=bp_root, fields=["Data.m_Cost"])
        assert [f["path"] for f in r2f["fields"]] == ["Data.m_Cost"]
        assert r2f["links"] == []

        # 4. Intentionally modified field WITH OMM patch evidence
        w3 = make_wire(
            AGATE_GUID,
            make_runtime_agate_data(cost=999),
            provenance="omm_patched",
            evidence=[
                {"kind": "pack_offset", "detail": "offset=1234"},
                {"kind": "omm_patch", "modId": "TestOmmMod", "modVersion": "0.1.0", "detail": "Agate.patch.json"},
            ],
        )
        r3 = diff.compare_snapshot(w3, index_path=idx, blueprints_root=bp_root)
        assert r3["status"] == "modified"
        assert r3["provenance"]["attribution"] == "proven_omm_patch"
        assert r3["provenance"]["attributedMods"][0]["modId"] == "TestOmmMod"

        # 5. Added custom component from known mod + vanilla field change -> partial_component_only
        extra_comp = {
            "$type": "PathfinderToken.TokenVisualComponent, PathfinderToken",
            "m_Flags": 0,
            "name": "$TokenVisual",
            "Prefab": {"AssetId": "c4e8a1b2f3d44a5e8b9c0d1e2f3a4b01"},
        }
        w4 = make_wire(
            AGATE_GUID,
            make_runtime_agate_data(extra_comp=extra_comp),
            evidence=[
                {"kind": "pack_offset", "detail": "offset=1234"},
                {
                    "kind": "component_type_assembly",
                    "modId": "PathfinderToken",
                    "modVersion": "0.1.0",
                    "assembly": "PathfinderToken",
                    "typeName": "PathfinderToken.TokenVisualComponent",
                },
            ],
            components=[
                {"index": 0, "name": "$SpellComponent$1", "type": "SpellComponent", "disabled": False, "assembly": "Assembly-CSharp"},
                {"index": 1, "name": "$TokenVisual", "type": "TokenVisualComponent", "disabled": False,
                 "assembly": "PathfinderToken", "modId": "PathfinderToken", "modVersion": "0.1.0"},
            ],
        )
        r4 = diff.compare_snapshot(w4, index_path=idx, blueprints_root=bp_root)
        assert r4["status"] == "modified"
        added_comps = [c for c in r4["components"] if c["status"] == "added"]
        assert len(added_comps) == 1 and added_comps[0]["modId"] == "PathfinderToken", added_comps
        assert r4["provenance"]["attribution"] == "partial_component_only"

        # 6. New in-memory blueprint WITH assembly proof (PathfinderToken)
        token_data = {
            "$type": "bdd0ca0d56a2ac5479e67a3f2bda917f, BlueprintItem",
            "Components": [extra_comp],
            "m_Cost": 0,
            "m_ShardItem": None,
        }
        w5 = make_wire(
            TOKEN_GUID,
            token_data,
            in_pack=False,
            provenance="in_memory",
            evidence=[
                {"kind": "in_memory_cache_entry", "detail": "offset=0"},
                {
                    "kind": "component_type_assembly",
                    "modId": "PathfinderToken",
                    "modVersion": "0.1.0",
                    "assembly": "PathfinderToken",
                    "typeName": "PathfinderToken.TokenVisualComponent",
                },
            ],
            components=[{
                "index": 0, "name": "$TokenVisual", "type": "TokenVisualComponent", "disabled": False,
                "assembly": "PathfinderToken", "modId": "PathfinderToken", "modVersion": "0.1.0",
            }],
        )
        r5 = diff.compare_snapshot(w5, index_path=idx, blueprints_root=bp_root)
        assert r5["status"] == "runtime_only", r5
        assert r5["provenance"]["attribution"] == "proven"
        assert r5["provenance"]["attributedMods"][0]["modId"] == "PathfinderToken"

        # 7. New in-memory blueprint WITHOUT assembly proof -> attribution MUST be unknown
        w6 = make_wire(
            VANILLA_NEW_GUID,
            {"$type": "da11db195c86e0d4dae17a2c03a4ba9a, BlueprintDialog", "Components": []},
            in_pack=False,
            provenance="in_memory",
            evidence=[{"kind": "in_memory_cache_entry", "detail": "offset=0"}],
        )
        r6 = diff.compare_snapshot(w6, index_path=idx, blueprints_root=bp_root)
        assert r6["status"] == "runtime_only"
        assert r6["provenance"]["attribution"] == "unknown"
        assert r6["provenance"]["attributedMods"] == []

        # 8. Conflicts halt diff output: version mismatch, partial runtime, ambiguous dump GUID
        rc_ver = diff.compare_snapshot(w1, index_path=idx, blueprints_root=bp_root, expected_game_version="2.6.0")
        assert rc_ver["status"] == "conflict" and rc_ver["conflicts"][0]["code"] == "game_version_mismatch"
        assert rc_ver["fields"] == []

        w_partial = make_wire(AGATE_GUID, make_runtime_agate_data(), issues=["serialize_error:m_Icon:Exception"])
        rc_part = diff.compare_snapshot(w_partial, index_path=idx, blueprints_root=bp_root)
        assert rc_part["status"] == "conflict" and rc_part["conflicts"][0]["code"] == "runtime_partial"

        idx_ambig = make_test_index(tmp, [
            ("Items/Jewelry/Agate.jbp", AGATE_GUID, "Agate", "BlueprintItem"),
            ("Items/Jewelry/AgateCopy.jbp", AGATE_GUID, "AgateCopy", "BlueprintItem"),
        ], name="ambig.sqlite")
        rc_amb = diff.compare_snapshot(w1, index_path=idx_ambig, blueprints_root=bp_root)
        assert rc_amb["status"] == "conflict" and rc_amb["conflicts"][0]["code"] == "ambiguous_dump_guid"

        # 9. Partial index cannot prove dump absence
        idx_part = make_test_index(tmp, [("Items/Jewelry/Agate.jbp", AGATE_GUID, "Agate", "BlueprintItem")], partial=True, name="partial.sqlite")
        rc_abs = diff.compare_snapshot(w5, index_path=idx_part, blueprints_root=bp_root)
        assert rc_abs["status"] == "conflict" and rc_abs["conflicts"][0]["code"] == "uncertain_dump_absence"

    print("PASS blueprint_diff unchanged, modified, unattributed, OMM patch, components, links, in-memory and conflicts")


if __name__ == "__main__":
    main()

"""Offline acceptance tests for src/Metadata/update_impact.py (card 13.3.2)."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/Metadata"))

import blueprints as bp
import update_impact as ui

GUID_ITEM = "11111111111111111111111111111111"
GUID_QUEST = "22222222222222222222222222222222"
GUID_NPC = "33333333333333333333333333333333"


def make_api_db(path, game="WOTR", version="2.3.0.0", sha="AAAA", members=None, types=None, empty=False):
    with closing(sqlite3.connect(path)) as db:
        db.executescript("""
            pragma user_version=1;
            create table snapshot(game text);
            create table assemblies(assembly text primary key, file text, sha256 text);
            create table types(assembly text, owner text, name text, data text, primary key(assembly,owner));
            create table members(assembly text, owner text, kind text, name text, signature text, data text);
        """)
        db.execute("insert into snapshot values(?)", (game,))
        if empty:
            return
        asm = f"Assembly-CSharp, Version={version}, Culture=neutral, PublicKeyToken=null"
        db.execute("insert into assemblies values(?,?,?)", (asm, "Assembly-CSharp.dll", sha))
        for owner in (types or ["Kingmaker.RuleSystem.RuleCalculateDamage"]):
            short = owner.split(".")[-1]
            db.execute("insert into types values(?,?,?,?)", (asm, owner, short, json.dumps({"name": owner})))
        for owner, kind, name, sig in (members or [
            ("Kingmaker.RuleSystem.RuleCalculateDamage", "methods", "Calculate", "System.Int32 Calculate(System.Int32)"),
        ]):
            db.execute("insert into members values(?,?,?,?,?,?)",
                       (asm, owner, kind, name, sig, json.dumps({"name": name, "signature": sig})))
        db.commit()


def make_bp_db(path, game="WOTR", revision="rev1", objects=None, strings=None, empty=False):
    with closing(sqlite3.connect(path)) as db:
        db.executescript("""
            create table objects(id integer primary key, path text unique, guid text, name text, kind text);
            create table strings(object_id integer, field text, key text, embedded text, ru text, en text);
            create table issues(path text primary key, reason text);
            create table metadata(value text);
            create table links(source integer, field text, target text, confirmed integer);
        """)
        meta = {"game": game, "format": bp.FORMAT, "revision": revision, "counts": {"parsed": 0 if empty else len(objects or [])}}
        db.execute("insert into metadata values(?)", (json.dumps(meta),))
        if empty:
            return
        id_by_guid = {}
        for rel, guid, name, kind in (objects or []):
            oid = db.execute("insert into objects(path,guid,name,kind) values(?,?,?,?)",
                             (rel, guid, name, kind)).lastrowid
            id_by_guid[guid] = oid
        for guid, field, key, emb, ru, en in (strings or []):
            db.execute("insert into strings values(?,?,?,?,?,?)",
                       (id_by_guid[guid], field, key, emb, ru, en))
        db.commit()


def make_patch_map(game="WOTR", asm_version="2.3.0.0"):
    asm = f"Assembly-CSharp, Version={asm_version}, Culture=neutral, PublicKeyToken=null"
    return {
        "schema": 1,
        "game": game,
        "mods": [
            {"modId": "CombatOverhaul", "manager": "umm", "version": "1.0.0", "state": "enabled"},
            {"modId": "ItemTweaks", "manager": "omm", "version": "1.2.0", "state": "enabled"},
            {"modId": "DisabledMod", "manager": "umm", "version": "0.9.0", "state": "disabled"},
        ],
        "harmony": {
            "targets": [
                {
                    "targetKey": f"{asm}|Kingmaker.RuleSystem.RuleCalculateDamage|System.Int32 Calculate(System.Int32)",
                    "declaringAssembly": asm,
                    "declaringType": "Kingmaker.RuleSystem.RuleCalculateDamage",
                    "methodName": "Calculate",
                    "signature": "System.Int32 Calculate(System.Int32)",
                    "patches": [
                        {
                            "modId": "CombatOverhaul",
                            "modState": "enabled",
                            "patchClass": "CombatOverhaul.DamagePatch",
                            "patchMethod": "Prefix",
                            "patchKinds": ["prefix"],
                        },
                        {
                            "modId": "DisabledMod",
                            "modState": "disabled",
                            "patchClass": "DisabledMod.OldPatch",
                            "patchMethod": "Postfix",
                            "patchKinds": ["postfix"],
                        },
                    ],
                }
            ],
            "unresolvedPatches": [],
            "dynamicPatches": [],
            "lostArguments": [],
        },
        "owlcat": {
            "targets": [
                {
                    "guid": GUID_ITEM,
                    "mods": ["ItemTweaks"],
                    "touches": [
                        {
                            "modId": "ItemTweaks",
                            "modState": "enabled",
                            "mode": "json_patch",
                            "file": "Blueprints/Item.patch",
                            "fields": [{"path": "Data.m_Cost", "kind": "scalar", "arrayMerge": "Replace"}],
                        }
                    ],
                },
                {
                    "guid": GUID_QUEST,
                    "mods": ["ItemTweaks"],
                    "touches": [
                        {
                            "modId": "ItemTweaks",
                            "modState": "enabled",
                            "mode": "json_patch",
                            "file": "Blueprints/Quest.patch",
                            "fields": [{"path": "Data.m_Description", "kind": "scalar", "arrayMerge": "Replace"}],
                        }
                    ],
                },
            ],
            "overlaps": [],
            "parseErrors": [],
        },
    }


class UpdateImpactTests(unittest.TestCase):
    def test_overload_change_points_to_patch_and_blueprint_removal_points_to_mod(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            api_v1, api_v2 = root / "api1.sqlite", root / "api2.sqlite"
            bp_v1, bp_v2 = root / "bp1.sqlite", root / "bp2.sqlite"

            make_api_db(api_v1, version="2.3.0.0", sha="SHA1")
            make_api_db(
                api_v2,
                version="2.4.0.0",
                sha="SHA2",
                members=[
                    ("Kingmaker.RuleSystem.RuleCalculateDamage", "methods", "Calculate",
                     "System.Int32 Calculate(System.Int32, System.Boolean)"),
                ],
            )
            make_bp_db(
                bp_v1,
                revision="rev1",
                objects=[
                    ("Items/Sword.jbp", GUID_ITEM, "MagicSword", "BlueprintItemWeapon"),
                    ("Quests/Main.jbp", GUID_QUEST, "MainQuest", "BlueprintQuest"),
                ],
                strings=[
                    (GUID_QUEST, "m_Title", "k_title", "", "Старый заголовок", "Old Title"),
                ],
            )
            make_bp_db(
                bp_v2,
                revision="rev2",
                objects=[
                    # GUID_ITEM deleted in v2!
                    ("Quests/Main.jbp", GUID_QUEST, "MainQuest", "BlueprintQuest"),
                ],
                strings=[
                    (GUID_QUEST, "m_Title", "k_title", "", "Новый заголовок", "New Title"),
                ],
            )

            pm_data = make_patch_map()
            before = ui.capture_snapshot("WOTR", api_db=api_v1, bp_db=bp_v1, patch_map_data=pm_data)
            after = ui.capture_snapshot(
                "WOTR",
                api_db=api_v2,
                bp_db=bp_v2,
                patch_map_data=pm_data,
                extra_api_keys=list(before["trackedApi"].keys()),
                extra_bp_guids=list(before["trackedBlueprints"].keys()),
            )
            report = ui.compare_snapshots(before, after)

            self.assertEqual(report["status"], "impacted")
            self.assertFalse(report["profileMutated"])
            self.assertEqual(report["summary"]["apiStatus"], "broken")
            self.assertEqual(report["summary"]["blueprintStatus"], "broken")
            self.assertEqual(report["summary"]["apiBreakingChanges"], 1)
            self.assertEqual(report["summary"]["blueprintBreakingChanges"], 1)
            self.assertEqual(report["summary"]["localizationChanges"], 1)

            api_changes = [c for c in report["changes"] if c["kind"] == "api_signature_changed"]
            self.assertEqual(len(api_changes), 1)
            self.assertEqual(api_changes[0]["oldSignature"], "System.Int32 Calculate(System.Int32)")
            self.assertEqual(api_changes[0]["newSignatures"], ["System.Int32 Calculate(System.Int32, System.Boolean)"])
            consumer_pairs = {(c["modId"], c["patchClass"], c["patchMethod"]) for c in api_changes[0]["consumers"]}
            self.assertIn(("CombatOverhaul", "CombatOverhaul.DamagePatch", "Prefix"), consumer_pairs)

            bp_changes = [c for c in report["changes"] if c["kind"] == "blueprint_removed"]
            self.assertEqual(len(bp_changes), 1)
            self.assertEqual(bp_changes[0]["guid"], GUID_ITEM)
            self.assertEqual(bp_changes[0]["consumers"][0]["modId"], "ItemTweaks")

            # Recheck order: enabled API-breaking first, then enabled blueprint-breaking, then disabled mod
            order_ids = [r["modId"] for r in report["recheckOrder"]]
            self.assertEqual(order_ids, ["CombatOverhaul", "ItemTweaks", "DisabledMod"])
            self.assertEqual(report["recheckOrder"][0]["priority"], "critical_api")
            self.assertEqual(report["recheckOrder"][1]["priority"], "high_blueprint")

    def test_localization_edit_does_not_break_api(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            api_db = root / "api.sqlite"
            bp_v1, bp_v2 = root / "bp1.sqlite", root / "bp2.sqlite"
            make_api_db(api_db)
            make_bp_db(
                bp_v1,
                revision="rev1",
                objects=[
                    ("Items/Sword.jbp", GUID_ITEM, "MagicSword", "BlueprintItemWeapon"),
                    ("Quests/Main.jbp", GUID_QUEST, "MainQuest", "BlueprintQuest"),
                    ("Units/Npc.jbp", GUID_NPC, "Irabeth", "BlueprintUnit"),
                ],
                strings=[
                    (GUID_QUEST, "m_Title", "k_title", "", "До правки", "Before"),
                    (GUID_NPC, "m_Name", "k_npc", "", "Ирабет", "Irabeth"),
                ],
            )
            make_bp_db(
                bp_v2,
                revision="rev2",
                objects=[
                    ("Items/Sword.jbp", GUID_ITEM, "MagicSword", "BlueprintItemWeapon"),
                    ("Quests/Main.jbp", GUID_QUEST, "MainQuest", "BlueprintQuest"),
                    ("Units/Npc.jbp", GUID_NPC, "Irabeth", "BlueprintUnit"),
                ],
                strings=[
                    (GUID_QUEST, "m_Title", "k_title", "", "После правки", "After"),
                    (GUID_NPC, "m_Name", "k_npc", "", "Ирабет Тирабейд", "Irabeth Tirabade"),
                ],
            )

            pm_data = make_patch_map()
            before = ui.capture_snapshot("WOTR", api_db=api_db, bp_db=bp_v1, patch_map_data=pm_data)
            after = ui.capture_snapshot(
                "WOTR",
                api_db=api_db,
                bp_db=bp_v2,
                patch_map_data=pm_data,
                extra_api_keys=list(before["trackedApi"].keys()),
                extra_bp_guids=list(before["trackedBlueprints"].keys()),
            )
            report = ui.compare_snapshots(before, after)

            self.assertEqual(report["status"], "impacted")
            self.assertEqual(report["summary"]["apiStatus"], "ok")
            self.assertEqual(report["summary"]["blueprintStatus"], "ok")
            self.assertEqual(report["summary"]["apiBreakingChanges"], 0)
            self.assertEqual(report["summary"]["blueprintBreakingChanges"], 0)
            self.assertEqual(report["summary"]["localizationChanges"], 1)
            self.assertEqual(report["changes"][0]["kind"], "localization_changed")
            self.assertFalse(report["changes"][0]["breaksApi"])
            self.assertEqual(report["affectedMods"][0]["localizationOnly"], True)
            self.assertEqual(report["recheckOrder"][0]["priority"], "low_localization")

    def test_repeat_on_same_snapshot_gives_empty_diff(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            api_db, bp_db = root / "api.sqlite", root / "bp.sqlite"
            make_api_db(api_db)
            make_bp_db(
                bp_db,
                objects=[
                    ("Items/Sword.jbp", GUID_ITEM, "MagicSword", "BlueprintItemWeapon"),
                    ("Quests/Main.jbp", GUID_QUEST, "MainQuest", "BlueprintQuest"),
                ],
                strings=[(GUID_QUEST, "m_Title", "k_title", "", "Текст", "Text")],
            )
            pm_data = make_patch_map()
            snap = ui.capture_snapshot("WOTR", api_db=api_db, bp_db=bp_db, patch_map_data=pm_data)
            report = ui.compare_snapshots(snap, snap)

            self.assertEqual(report["status"], "clean")
            self.assertEqual(report["summary"]["totalChanges"], 0)
            self.assertEqual(report["changes"], [])
            self.assertEqual(report["affectedMods"], [])
            self.assertEqual(report["recheckOrder"], [])

    def test_assembly_version_bump_with_same_signature_is_clean(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            api_v1, api_v2 = root / "api1.sqlite", root / "api2.sqlite"
            bp_db = root / "bp.sqlite"
            make_api_db(api_v1, version="2.3.0.0", sha="SHA1")
            make_api_db(api_v2, version="2.4.0.0", sha="SHA2")
            make_bp_db(bp_db, objects=[("Items/Sword.jbp", GUID_ITEM, "MagicSword", "BlueprintItemWeapon")])
            pm_v1 = make_patch_map(asm_version="2.3.0.0")
            pm_v2 = make_patch_map(asm_version="2.4.0.0")
            before = ui.capture_snapshot("WOTR", api_db=api_v1, bp_db=bp_db, patch_map_data=pm_v1)
            after = ui.capture_snapshot(
                "WOTR",
                api_db=api_v2,
                bp_db=bp_db,
                patch_map_data=pm_v2,
                extra_api_keys=list(before["trackedApi"].keys()),
                extra_bp_guids=list(before["trackedBlueprints"].keys()),
            )
            report = ui.compare_snapshots(before, after)
            self.assertEqual(report["status"], "clean")
            self.assertEqual(report["summary"]["apiBreakingChanges"], 0)
            self.assertEqual(report["summary"]["changedAssemblies"], 1)

    def test_missing_or_empty_input_is_not_mass_deletion(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            api_v1, api_empty = root / "api1.sqlite", root / "api_empty.sqlite"
            bp_v1, bp_missing = root / "bp1.sqlite", root / "bp_missing.sqlite"
            make_api_db(api_v1)
            make_api_db(api_empty, empty=True)
            make_bp_db(bp_v1, objects=[("Items/Sword.jbp", GUID_ITEM, "MagicSword", "BlueprintItemWeapon")])
            pm_data = make_patch_map()

            before = ui.capture_snapshot("WOTR", api_db=api_v1, bp_db=bp_v1, patch_map_data=pm_data)
            after = ui.capture_snapshot(
                "WOTR",
                api_db=api_empty,
                bp_db=bp_missing,
                patch_map_data=pm_data,
                extra_api_keys=list(before["trackedApi"].keys()),
                extra_bp_guids=list(before["trackedBlueprints"].keys()),
            )
            report = ui.compare_snapshots(before, after)

            self.assertEqual(report["status"], "incomplete_input")
            self.assertEqual(report["summary"]["totalChanges"], 0)
            self.assertEqual(report["changes"], [])
            self.assertGreaterEqual(len(report["inputIssues"]), 2)
            self.assertEqual(report["summary"]["apiStatus"], "unverified")
            self.assertEqual(report["summary"]["blueprintStatus"], "unverified")

    def test_first_run_without_baseline_and_cli_exit_codes(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            baseline = root / "baseline.json"
            api_v1, api_v2 = root / "api1.sqlite", root / "api2.sqlite"
            bp_v1 = root / "bp1.sqlite"
            pm_file = root / "patch_map.json"
            make_api_db(api_v1)
            make_api_db(
                api_v2,
                members=[
                    ("Kingmaker.RuleSystem.RuleCalculateDamage", "methods", "Calculate",
                     "System.Int32 Calculate(System.String)"),
                ],
            )
            make_bp_db(bp_v1, objects=[("Items/Sword.jbp", GUID_ITEM, "MagicSword", "BlueprintItemWeapon")])
            pm_file.write_text(json.dumps(make_patch_map()), encoding="utf-8")

            # 1. First run without baseline -> no_baseline, exit 0
            r0 = subprocess.run(
                [sys.executable, "-B", str(ROOT / "src/Metadata/update_impact.py"),
                 "compare", "WOTR", "--before", str(baseline),
                 "--api-db", str(api_v1), "--bp-db", str(bp_v1), "--patch-map", str(pm_file)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(r0.returncode, 0, r0.stderr)
            d0 = json.loads(r0.stdout)
            self.assertEqual(d0["status"], "no_baseline")

            # 2. Capture baseline -> exit 0
            r1 = subprocess.run(
                [sys.executable, "-B", str(ROOT / "src/Metadata/update_impact.py"),
                 "snapshot", "WOTR", "--out", str(baseline),
                 "--api-db", str(api_v1), "--bp-db", str(bp_v1), "--patch-map", str(pm_file)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(r1.returncode, 0, r1.stderr)
            self.assertTrue(baseline.is_file())

            # 3. Compare with same -> clean, exit 0
            r2 = subprocess.run(
                [sys.executable, "-B", str(ROOT / "src/Metadata/update_impact.py"),
                 "compare", "WOTR", "--before", str(baseline),
                 "--api-db", str(api_v1), "--bp-db", str(bp_v1), "--patch-map", str(pm_file)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(r2.returncode, 0, r2.stderr)
            self.assertEqual(json.loads(r2.stdout)["status"], "clean")

            # 4. Compare with changed overload -> impacted, exit 1
            r3 = subprocess.run(
                [sys.executable, "-B", str(ROOT / "src/Metadata/update_impact.py"),
                 "compare", "WOTR", "--before", str(baseline),
                 "--api-db", str(api_v2), "--bp-db", str(bp_v1), "--patch-map", str(pm_file)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(r3.returncode, 1, r3.stderr)
            d3 = json.loads(r3.stdout)
            self.assertEqual(d3["status"], "impacted")
            self.assertEqual(d3["changes"][0]["kind"], "api_signature_changed")

    def test_cross_game_rejected(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            api_w, api_k = root / "w.sqlite", root / "k.sqlite"
            bp_w, bp_k = root / "bw.sqlite", root / "bk.sqlite"
            make_api_db(api_w, game="WOTR")
            make_api_db(api_k, game="KM")
            make_bp_db(bp_w, game="WOTR", objects=[("a.jbp", GUID_ITEM, "A", "T")])
            make_bp_db(bp_k, game="KM", objects=[("a.json", GUID_ITEM, "A", "T")])
            s_w = ui.capture_snapshot("WOTR", api_db=api_w, bp_db=bp_w, patch_map_data=make_patch_map("WOTR"))
            s_k = ui.capture_snapshot("KM", api_db=api_k, bp_db=bp_k, patch_map_data=make_patch_map("KM"))
            with self.assertRaises(ValueError):
                ui.compare_snapshots(s_w, s_k)


if __name__ == "__main__":
    unittest.main()

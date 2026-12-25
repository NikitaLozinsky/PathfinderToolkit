"""Unit and synthetic integration tests for Story Atlas .zks evaluator and conflict checker (25.2.3). Run with Python 3.13."""
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/Metadata"))
sys.path.insert(0, str(ROOT / "checks"))
import story_atlas as sa  # noqa: E402
import story_atlas_save as sas  # noqa: E402
from StoryAtlasIndexTests import materialize_fixture  # noqa: E402

FIXTURE_PATH = ROOT / "checks/fixtures/story_atlas.json"


def write_zks(saves_dir: Path, header: dict, player: dict) -> tuple[str, Path]:
    saves_dir.mkdir(parents=True, exist_ok=True)
    tmp = saves_dir / "_tmp.zks"
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("header.json", json.dumps(header))
        zf.writestr("player.json", json.dumps(player))
    raw = tmp.read_bytes()
    sha = hashlib.sha256(raw).hexdigest().upper()
    final = saves_dir / f"{sha}.zks"
    tmp.replace(final)
    return sha, final


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


class StoryAtlasSaveTests(unittest.TestCase):
    def test_three_valued_logic_and_atoms(self):
        e_play = "11111111111111111111111111111111"
        e_done = "22222222222222222222222222222222"
        e_none = "33333333333333333333333333333333"
        f_val = "44444444444444444444444444444444"
        q_guid = "55555555555555555555555555555555"
        o_guid = "66666666666666666666666666666666"
        a_guid = "77777777777777777777777777777777"
        area_g = "88888888888888888888888888888888"
        camp_g = "99999999999999999999999999999999"

        save = {
            "game": "WOTR",
            "saveId": "A" * 64,
            "name": "TestSave",
            "area": area_g,
            "campaign": camp_g,
            "chapter": 3,
            "etudes": {e_play: "Playing", e_done: "PreCompleted"},
            "flags": {f_val: 5},
            "quests": {q_guid: "Started"},
            "objectives": {o_guid: "Completed"},
            "answers": {a_guid},
            "cues": set(),
            "dialogs": set(),
            "answer_lists": set(),
            "passed_checks": None,
            "failed_checks": None,
            "visited_areas": {area_g},
        }
        names = {e_play: "EtudePlay", e_done: "EtudeDone", f_val: "FlagVal", a_guid: "Ans1"}

        def ev(ast):
            return sas.eval_ast(ast, save, None, names)

        a_true = {"node": "atom", "type": "EtudeStatus", "not": False, "target": e_play, "params": {"states": ["Playing"]}}
        a_started = {"node": "atom", "type": "EtudeStatus", "not": False, "target": e_play, "params": {"states": ["Started"]}}
        a_done = {"node": "atom", "type": "EtudeStatus", "not": False, "target": e_done, "params": {"states": ["Completed"]}}
        a_false = {"node": "atom", "type": "EtudeStatus", "not": False, "target": e_none, "params": {"states": ["Playing"]}}
        a_unk_code = {"node": "atom", "type": "UnitClass", "not": False, "target": e_play, "params": {}}
        a_unk_curr = {"node": "atom", "type": "AnswerSelected", "not": False, "target": a_guid, "params": {"currentDialog": True}}

        self.assertEqual(ev(a_true)[0], "true")
        self.assertEqual(ev(a_started)[0], "true")  # Playing counts as Started
        self.assertEqual(ev(a_done)[0], "true")     # PreCompleted counts as Completed
        self.assertEqual(ev(a_false)[0], "false")
        self.assertEqual(ev(a_unk_code)[0], "unknown")
        self.assertEqual(ev(a_unk_curr)[0], "unknown")

        # 3-valued truth table for AND / OR / NOT
        self.assertEqual(ev({"node": "group", "op": "And", "children": [a_false, a_unk_code]})[0], "false")
        self.assertEqual(ev({"node": "group", "op": "And", "children": [a_true, a_unk_code]})[0], "unknown")
        self.assertEqual(ev({"node": "group", "op": "And", "children": [a_true, a_done]})[0], "true")
        self.assertEqual(ev({"node": "group", "op": "Or", "children": [a_true, a_unk_code]})[0], "true")
        self.assertEqual(ev({"node": "group", "op": "Or", "children": [a_false, a_unk_code]})[0], "unknown")
        self.assertEqual(ev({"node": "group", "op": "Or", "children": [a_false, a_false]})[0], "false")
        self.assertEqual(ev({"node": "not", "child": a_unk_code})[0], "unknown")
        self.assertEqual(ev({"node": "not", "child": a_false})[0], "true")
        self.assertEqual(ev({"node": "not", "child": a_true})[0], "false")

        # Additional atom types
        self.assertEqual(ev({"node": "atom", "type": "FlagUnlocked", "not": False, "target": f_val, "params": {"values": [5, 6]}})[0], "true")
        self.assertEqual(ev({"node": "atom", "type": "FlagUnlocked", "not": False, "target": f_val, "params": {"values": [5], "exceptValues": True}})[0], "false")
        self.assertEqual(ev({"node": "atom", "type": "FlagInRange", "not": False, "target": f_val, "params": {"min": 1, "max": 5}})[0], "true")
        self.assertEqual(ev({"node": "atom", "type": "FlagInRange", "not": False, "target": f_val, "params": {"min": 6, "max": 10}})[0], "false")
        self.assertEqual(ev({"node": "atom", "type": "QuestStatus", "not": False, "target": q_guid, "params": {"state": "Started"}})[0], "true")
        self.assertEqual(ev({"node": "atom", "type": "ObjectiveStatus", "not": False, "target": o_guid, "params": {"state": "Completed"}})[0], "true")
        self.assertEqual(ev({"node": "atom", "type": "AnswerSelected", "not": False, "target": a_guid, "params": {"currentDialog": False}})[0], "true")
        self.assertEqual(ev({"node": "atom", "type": "CurrentAreaIs", "not": False, "target": area_g, "params": {}})[0], "true")
        self.assertEqual(ev({"node": "atom", "type": "AreaVisited", "not": False, "target": area_g, "params": {}})[0], "true")
        self.assertEqual(ev({"node": "atom", "type": "CurrentChapter", "not": False, "target": None, "params": {"chapter": 3}})[0], "true")
        self.assertEqual(ev({"node": "atom", "type": "IsCampaign", "not": False, "target": camp_g, "params": {}})[0], "true")
        # Absent CheckPassed history -> unknown
        self.assertEqual(ev({"node": "atom", "type": "CheckPassed", "not": False, "target": a_guid, "params": {}})[0], "unknown")

    def test_node_status_semantics(self):
        a_seen = "11111111111111111111111111111111"
        a_fresh = "22222222222222222222222222222222"
        save = {
            "game": "WOTR", "saveId": "B" * 64, "name": "S", "area": "", "campaign": "", "chapter": 1,
            "etudes": {}, "flags": {}, "quests": {}, "objectives": {},
            "answers": {a_seen}, "cues": set(), "dialogs": set(), "answer_lists": set(),
            "passed_checks": None, "failed_checks": None, "visited_areas": set(),
        }
        true_tree = [("ShowConditions", json.dumps({"node": "group", "op": "And", "children": []}))]
        false_tree = [("ShowConditions", json.dumps({"node": "atom", "type": "CurrentChapter", "not": False, "target": None, "params": {"chapter": 5}}))]
        unsel_tree = [("SelectConditions", json.dumps({"node": "atom", "type": "CurrentChapter", "not": False, "target": None, "params": {"chapter": 5}}))]

        # Repeatable answer already chosen -> available with seen=True
        st = sas.evaluate_dialog_node("BlueprintAnswer", a_seen, {"addToHistory": True}, true_tree, save, None, {})
        self.assertEqual(st["status"], "available")
        self.assertTrue(st["seen"])

        # ShowOnce answer already chosen -> seen with showOnceExhausted=True
        st = sas.evaluate_dialog_node("BlueprintAnswer", a_seen, {"showOnce": True}, true_tree, save, None, {})
        self.assertEqual(st["status"], "seen")
        self.assertTrue(st["showOnceExhausted"])

        # ShowOnce answer NOT yet chosen -> available with seen=False
        st = sas.evaluate_dialog_node("BlueprintAnswer", a_fresh, {"showOnce": True}, true_tree, save, None, {})
        self.assertEqual(st["status"], "available")
        self.assertFalse(st["seen"])

        # ShowOnceCurrentDialog -> unknown
        st = sas.evaluate_dialog_node("BlueprintAnswer", a_seen, {"showOnce": True, "showOnceCurrentDialog": True}, true_tree, save, None, {})
        self.assertEqual(st["status"], "unknown")
        self.assertTrue(any("ShowOnceCurrentDialog" in r for r in st["unknownReasons"]))

        # MythicRequirement attr -> unknown
        st = sas.evaluate_dialog_node("BlueprintAnswer", a_fresh, {"mythicReq": "Aeon"}, true_tree, save, None, {})
        self.assertEqual(st["status"], "unknown")
        self.assertTrue(any("MythicRequirement" in r for r in st["unknownReasons"]))

        # SelectConditions=false -> unselectable
        st = sas.evaluate_dialog_node("BlueprintAnswer", a_fresh, {}, unsel_tree, save, None, {})
        self.assertEqual(st["status"], "unselectable")
        self.assertTrue(st["unselectableBy"])

        # ShowConditions=false overrides seen -> blocked
        st = sas.evaluate_dialog_node("BlueprintAnswer", a_seen, {"showOnce": True}, false_tree, save, None, {})
        self.assertEqual(st["status"], "blocked")
        self.assertTrue(st["blockedBy"])

    def test_synthetic_wotr_and_km_saves_and_security(self):
        fixtures = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            wotr_dir = materialize_fixture(root, "WOTR", fixtures["games"]["WOTR"])
            km_dir = materialize_fixture(root, "KM", fixtures["games"]["KM"])
            cache = root / "artifacts/story-atlas"
            bp_cache = root / "bp_cache"
            with patch.dict(os.environ, WOTR_BLUEPRINTS=str(wotr_dir), KM_BLUEPRINTS=str(km_dir)), \
                    patch.object(sa, "CACHE", cache), \
                    patch.object(sa, "BLUEPRINTS_CACHE", bp_cache):
                sa.build("WOTR")
                sa.build("KM")

            dbs = {"WOTR": cache / "WOTR.sqlite", "KM": cache / "KM.sqlite"}

            # Fixture GUIDs
            dlg_wotr = "11111111111111111111111111111101"
            ans_aeon = "11111111111111111111111111111104"
            e_aeon = "11111111111111111111111111111111"
            e_closed = "11111111111111111111111111111112"
            flag_gate = "11111111111111111111111111111113"
            q_wotr = "11111111111111111111111111111114"
            dlg_km = "22222222222222222222222222222201"
            flag_tax = "22222222222222222222222222222205"

            # Fixture already defines a shared conflict group between TestAeonEtude and TestClosedGateEtude

            # Synthetic WOTR positive & negative saves
            wotr_header = {"Name": "SynthWotR", "CompatibilityVersion": 2, "Area": "00000000000000000000000000000001"}
            wotr_pos_player = {
                "Chapter": 2,
                "EtudesSystem": {
                    "m_EtudesData": [
                        {"Key": e_aeon, "Value": "Started"},
                        {"Key": e_closed, "Value": "Completed"},
                    ],
                    "Facts": {"m_Facts": [{"Blueprint": e_aeon, "IsActive": True, "CompletionInProgress": False}]},
                },
                "m_UnlockableFlags": {"m_UnlockedFlags": [{"Key": flag_gate, "Value": 3}]},
                "m_QuestBook": {
                    "Facts": {
                        "m_Facts": [
                            {"$type": "Kingmaker.AreaLogic.QuestSystem.Quest, Assembly-CSharp", "Blueprint": q_wotr, "m_State": "Started"},
                        ]
                    }
                },
                "m_Dialog": {"SelectedAnswers": [], "ShownCues": [], "ShownDialogs": [], "ShownAnswerLists": []},
                "VisitedAreas": [],
            }
            wotr_neg_player = json.loads(json.dumps(wotr_pos_player))
            wotr_neg_player["EtudesSystem"]["m_EtudesData"][0]["Value"] = "Completed"
            wotr_neg_player["EtudesSystem"]["Facts"]["m_Facts"] = []

            wotr_pos_sid, wotr_pos_path = write_zks(root / "artifacts/saves", wotr_header, wotr_pos_player)
            wotr_neg_sid, wotr_neg_path = write_zks(root / "artifacts/saves", wotr_header, wotr_neg_player)
            before_pos_sha = sha256_file(wotr_pos_path)
            before_neg_sha = sha256_file(wotr_neg_path)

            # Synthetic KM save
            km_header = {"Name": "SynthKM", "CompatibilityVersion": 1, "Area": "00000000000000000000000000000002"}
            km_player = {
                "Chapter": 1,
                "m_UnlockableFlags": {"m_UnlockedFlags": [{"Key": flag_tax, "Value": 1}]},
                "m_QuestBook": {"PersistentQuests": []},
                "m_Dialog": {"SelectedAnswers": [], "ShownCues": [], "ShownDialogs": [dlg_km], "ShownAnswerLists": []},
                "VisitedAreas": [],
            }
            km_sid, km_path = write_zks(root / "artifacts/kingmaker/saves", km_header, km_player)
            before_km_sha = sha256_file(km_path)

            # Query WOTR & KM via public story_atlas API with save_id
            with patch.object(sa, "CACHE", cache), patch.object(sa, "ROOT", root):
                dlg_pos = sa.query_dialog("WOTR", dlg_wotr, detail="standard", save_id=wotr_pos_sid)
                dlg_neg = sa.query_dialog("WOTR", dlg_wotr, detail="standard", save_id=wotr_neg_sid)
                self.assertEqual(dlg_pos["save"]["saveId"], wotr_pos_sid)
                pos_by_g = {n["guid"]: n for n in dlg_pos["nodes"]}
                neg_by_g = {n["guid"]: n for n in dlg_neg["nodes"]}
                self.assertIn(pos_by_g[ans_aeon]["saveState"]["status"], ("available", "unknown"))
                self.assertEqual(neg_by_g[ans_aeon]["saveState"]["status"], "blocked")
                self.assertTrue(any("TestAeonEtude" in r for r in neg_by_g[ans_aeon]["saveState"].get("blockedBy", [])))

                qres = sa.query_quest("WOTR", q_wotr, detail="standard", save_id=wotr_pos_sid)
                self.assertEqual(qres["quest"]["saveStatus"], "Started")

                cres = sa.check_conflicts("WOTR", [e_aeon, e_closed], save_id=wotr_pos_sid)
                self.assertTrue(cres["hasConflicts"])
                self.assertEqual(len(cres["pairwiseConflicts"]), 1)
                self.assertEqual(len(cres["activeSaveConflicts"]), 1)
                self.assertEqual(cres["activeSaveConflicts"][0]["activeInSave"]["guid"], e_aeon)

                kdlg = sa.query_dialog("KM", dlg_km, detail="standard", save_id=km_sid)
                self.assertEqual(kdlg["save"]["saveId"], km_sid)
                kroot = next(n for n in kdlg["nodes"] if n["guid"] == dlg_km)
                self.assertTrue(kroot["saveState"]["seen"])

            # Security checks: traversal, wrong format, SHA mismatch, wrong game
            with self.assertRaisesRegex(ValueError, "path_violation"):
                sas.resolve_save_path("WOTR", "../escape", root)
            with self.assertRaisesRegex(ValueError, "path_violation"):
                sas.resolve_save_path("WOTR", "not-hex", root)
            with self.assertRaisesRegex(ValueError, "not found"):
                sas.resolve_save_path("WOTR", "0" * 64, root)

            # Corrupted SHA-256 mismatch
            bad_id = "F" * 64
            (root / "artifacts/saves" / f"{bad_id}.zks").write_bytes(wotr_pos_path.read_bytes())
            with self.assertRaisesRegex(ValueError, "invalid_save: SHA-256"):
                sas.load_save_state("WOTR", bad_id, root)

            # Cross-game save (KM archive copied under WOTR saves)
            (root / "artifacts/saves" / f"{km_sid}.zks").write_bytes(km_path.read_bytes())
            with self.assertRaisesRegex(ValueError, "invalid_save: save belongs to KM"):
                sas.load_save_state("WOTR", km_sid, root)

            # Verify original .zks archives are untouched
            self.assertEqual(sha256_file(wotr_pos_path), before_pos_sha)
            self.assertEqual(sha256_file(wotr_neg_path), before_neg_sha)
            self.assertEqual(sha256_file(km_path), before_km_sha)


if __name__ == "__main__":
    unittest.main()

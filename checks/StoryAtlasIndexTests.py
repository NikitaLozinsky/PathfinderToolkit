"""Offline tests for Story Atlas builder (25.1.2). Run with Python 3.13."""
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/Metadata"))
import story_atlas as sa


def materialize_fixture(base: Path, game: str, fixture_game: dict) -> Path:
    root = base / game
    root.mkdir(parents=True, exist_ok=True)
    for item in fixture_game["files"]:
        rel = item["path"]
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if "rawText" in item:
            target.write_text(item["rawText"], encoding="utf-8")
        else:
            target.write_text(json.dumps(item["content"], ensure_ascii=False), encoding="utf-8")
    loc_map = fixture_game.get("localization") or {}
    if loc_map:
        loc_path = root / "graphify-out/localization.sqlite"
        loc_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(loc_path)) as db:
            db.execute("CREATE TABLE translations(key TEXT PRIMARY KEY, ru TEXT, en TEXT)")
            db.executemany(
                "INSERT INTO translations VALUES(?,?,?)",
                [(k, v.get("ru"), v.get("en")) for k, v in loc_map.items()],
            )
            db.commit()
    return root


class StoryAtlasIndexTests(unittest.TestCase):
    def setUp(self):
        self.fixture = json.loads((ROOT / "checks/fixtures/story_atlas.json").read_bytes())

    def test_wotr_and_km_fixtures(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            wotr_dir = materialize_fixture(base, "WOTR", self.fixture["games"]["WOTR"])
            km_dir = materialize_fixture(base, "KM", self.fixture["games"]["KM"])
            cache = base / "cache"
            bp_cache = base / "bp_cache"
            with patch.dict(os.environ, WOTR_BLUEPRINTS=str(wotr_dir), KM_BLUEPRINTS=str(km_dir)), \
                    patch.object(sa, "CACHE", cache), \
                    patch.object(sa, "BLUEPRINTS_CACHE", bp_cache):
                self.assertEqual(sa.status("WOTR")["state"], "missing")

                w = sa.build("WOTR")
                self.assertEqual(w["state"], "current")
                self.assertEqual(w["format"], 2)
                self.assertTrue(w["partial"])
                self.assertEqual(w["counts"]["damaged"], 1)
                self.assertEqual(w["counts"]["deleted"], 1)
                self.assertTrue(w["localization"])
                self.assertEqual(sa.status("WOTR")["state"], "unchecked")
                self.assertEqual(sa.status("WOTR", verify=True)["state"], "current")

                with closing(sqlite3.connect((cache / "WOTR.sqlite").as_uri() + "?mode=ro", uri=True)) as db:
                    self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 2)
                    # Check Answer_0001_Aeon AST formula, MythicRequirement, Conditional IfTrue/IfFalse
                    ans_id = db.execute("SELECT object_id FROM nodes WHERE guid='11111111111111111111111111111104'").fetchone()[0]
                    dlg_guid = db.execute("SELECT dialog_guid FROM nodes WHERE object_id=?", (ans_id,)).fetchone()[0]
                    self.assertEqual(dlg_guid, "11111111111111111111111111111101")
                    show_tree = db.execute(
                        "SELECT operation, formula, has_unknown FROM condition_trees WHERE owner_id=? AND slot='ShowConditions'",
                        (ans_id,),
                    ).fetchone()
                    self.assertEqual(show_tree[0], "And")
                    self.assertIn("OR(", show_tree[1])
                    self.assertIn("NOT QuestStatus(TestGateQuest=Completed)", show_tree[1])
                    self.assertEqual(show_tree[2], 0)

                    # Requirement slot captures MythicRequirement reactivity
                    req_atom = db.execute(
                        "SELECT cond_type, eval_support, reactivity FROM condition_atoms WHERE owner_id=? AND slot='Requirement'",
                        (ans_id,),
                    ).fetchone()
                    self.assertEqual(req_atom, ("MythicRequirement", "runtime_only", "mythic"))

                    # Conditional action preserves if_true and if_false branches
                    act_branches = db.execute(
                        "SELECT action_type, branch_kind, target_guid FROM action_atoms WHERE owner_id=? ORDER BY atom_id",
                        (ans_id,),
                    ).fetchall()
                    self.assertEqual(
                        act_branches,
                        [
                            ("StartEtude", "if_true", "11111111111111111111111111111112"),
                            ("IncrementFlagValue", "if_false", "11111111111111111111111111111113"),
                        ],
                    )

                    # Check_0001 DCModifier PcRace -> unknown & race reactivity
                    chk_id = db.execute("SELECT object_id FROM nodes WHERE guid='11111111111111111111111111111106'").fetchone()[0]
                    chk_atom = db.execute(
                        "SELECT cond_type, eval_support, reactivity FROM condition_atoms WHERE owner_id=? AND slot='DCModifier[0]'",
                        (chk_id,),
                    ).fetchone()
                    self.assertEqual(chk_atom, ("PcRace", "runtime_only", "race"))

                    # Etude conflicting groups and unknown UnitClass
                    etude_id = db.execute("SELECT object_id FROM nodes WHERE guid='11111111111111111111111111111111'").fetchone()[0]
                    cg = db.execute("SELECT dst_guid FROM struct_edges WHERE src_id=? AND rel='conflict_group'", (etude_id,)).fetchone()
                    self.assertEqual(cg[0], "11111111111111111111111111111119")
                    etude_has_unk = db.execute(
                        "SELECT has_unknown FROM condition_trees WHERE owner_id=? AND slot='ActivationCondition'",
                        (etude_id,),
                    ).fetchone()[0]
                    self.assertEqual(etude_has_unk, 1)

                    # Dialog entry point
                    entry = db.execute(
                        "SELECT dialog_guid, entry_kind FROM dialog_entries WHERE dialog_guid='11111111111111111111111111111101'"
                    ).fetchone()
                    self.assertEqual(entry, ("11111111111111111111111111111101", "command_start_dialog"))

                    # FTS5 RU and EN search
                    ru_hits = db.execute("SELECT guid FROM texts_fts WHERE texts_fts MATCH 'Стражник'").fetchall()
                    en_hits = db.execute("SELECT guid FROM texts_fts WHERE texts_fts MATCH 'fortress'").fetchall()
                    self.assertEqual([r[0] for r in ru_hits], ["11111111111111111111111111111102"])
                    self.assertEqual([r[0] for r in en_hits], ["11111111111111111111111111111114"])

                    # Damaged JSON recorded in issues
                    dmg = db.execute("SELECT code, path FROM issues WHERE code='damaged_json'").fetchall()
                    self.assertEqual(len(dmg), 1)
                    self.assertTrue(dmg[0][1].endswith("Damaged.jbp"))

                # Kingmaker build and assertions
                k = sa.build("KM")
                self.assertEqual(k["state"], "current")
                self.assertEqual(k["ambiguous_guids"], 1)
                self.assertNotEqual(k["revision"], w["revision"])
                with closing(sqlite3.connect((cache / "KM.sqlite").as_uri() + "?mode=ro", uri=True)) as db:
                    # Omitted Strategy defaults to First
                    strat = db.execute("SELECT strategy FROM flow_edges WHERE edge_kind='first'").fetchone()[0]
                    self.assertEqual(strat, "First")
                    # DialogOnClick entry point
                    kentry = db.execute(
                        "SELECT dialog_guid, entry_kind FROM dialog_entries WHERE dialog_guid='22222222222222222222222222222201'"
                    ).fetchone()
                    self.assertEqual(kentry, ("22222222222222222222222222222201", "dialog_on_click"))
                    # KM unprefixed Check Success/Fail both resolved
                    chk_edges = db.execute(
                        "SELECT edge_kind, dst_guid, status FROM flow_edges WHERE edge_kind IN ('success','fail') ORDER BY order_idx"
                    ).fetchall()
                    self.assertEqual(
                        chk_edges,
                        [
                            ("success", "22222222222222222222222222222202", "resolved"),
                            ("fail", "22222222222222222222222222222202", "resolved"),
                        ],
                    )
                    # KM Conditional preserves IfTrue (ItemGive) and IfFalse (UnlockFlag)
                    k_acts = db.execute("SELECT action_type, branch_kind FROM action_atoms ORDER BY atom_id").fetchall()
                    self.assertEqual(k_acts, [("ItemGive", "if_true"), ("UnlockFlag", "if_false")])
                    # Ambiguous GUID recorded in issues
                    amb = db.execute("SELECT guid FROM issues WHERE code='ambiguous_guid'").fetchall()
                    self.assertEqual([r[0] for r in amb], ["22222222222222222222222222222207"])

                # Analytical views (25.1.3): state_impact, reactivity_index, injection_hooks
                # 1. WotR impact on GateFlag: conditional writer (if_false) + readers
                flag_imp = sa.query_impact("WOTR", "GateFlag")
                self.assertEqual(flag_imp["counts"]["writers"], 1)
                self.assertEqual(flag_imp["counts"]["conditional_writers"], 1)
                self.assertEqual(flag_imp["writers"][0]["op_type"], "IncrementFlagValue")
                self.assertEqual(flag_imp["writers"][0]["conditional"], 1)
                self.assertEqual(flag_imp["writers"][0]["detail"]["branch"], "if_false")
                self.assertGreaterEqual(flag_imp["counts"]["readers"], 1)

                # 2. WotR impact on TestAeonEtude: conflicting etude peer TestClosedGateEtude
                etude_imp = sa.query_impact("WOTR", "TestAeonEtude")
                self.assertEqual(etude_imp["counts"]["conflicting_etudes"], 1)
                self.assertEqual(etude_imp["conflicting_etudes"][0]["etude_guid"], "11111111111111111111111111111112")
                self.assertEqual(etude_imp["counts"]["readers"], 1)

                # 3. WotR reactivity: mythic, skill (SkillPerception DC 18), race (PcRace:Elf), alignment shift, class (UnitClass)
                w_react_all = sa.query_reactivity("WOTR")
                self.assertIn("mythic", w_react_all["by_category"])
                self.assertIn("skill", w_react_all["by_category"])
                self.assertIn("race", w_react_all["by_category"])
                self.assertIn("alignment", w_react_all["by_category"])
                self.assertIn("class", w_react_all["by_category"])
                perc = sa.query_reactivity("WOTR", category="skill", subtype="SkillPerception")
                self.assertEqual(perc["total"], 1)
                self.assertEqual(perc["items"][0]["dc"], 18)
                # Pure text mentions (like "Стражник" in Cue_0001) must NOT create reactivity entries
                self.assertEqual(sa.query_reactivity("WOTR", subtype="Стражник")["total"], 0)

                # 4. WotR injection hooks: AnswersList_0001, CueSequence_0001, cue_selection, etude_trigger
                w_hooks = sa.query_hooks("WOTR", dialog="TestGate_Dialog")
                hook_kinds = {h["hook_kind"] for h in w_hooks["items"]}
                self.assertTrue({"answers_list", "cue_sequence", "cue_selection"}.issubset(hook_kinds))
                al_hook = next(h for h in w_hooks["items"] if h["node_guid"] == "11111111111111111111111111111103")
                self.assertEqual(al_hook["existing_count"], 2)
                self.assertEqual(al_hook["risk_level"], "low")
                # Etude with conflicting group is flagged high risk
                et_hooks = sa.query_hooks("WOTR", node="TestAeonEtude")
                self.assertEqual(et_hooks["total"], 1)
                self.assertEqual(et_hooks["items"][0]["risk_level"], "high")

                # 5. Kingmaker impact & reactivity & hooks
                k_flag_imp = sa.query_impact("KM", "TaxFlag")
                self.assertEqual(k_flag_imp["counts"]["writers"], 1)
                self.assertEqual(k_flag_imp["counts"]["conditional_writers"], 1)
                self.assertEqual(k_flag_imp["writers"][0]["op_type"], "UnlockFlag")
                k_align = sa.query_reactivity("KM", category="alignment")
                self.assertGreaterEqual(k_align["total"], 2)  # AlignmentRequirement + AlignmentShift
                k_skill = sa.query_reactivity("KM", category="skill", subtype="CheckDiplomacy")
                self.assertEqual(k_skill["total"], 1)
                self.assertEqual(k_skill["items"][0]["dc"], 25)
                k_hooks = sa.query_hooks("KM", dialog="TestPost_Dialog")
                self.assertGreaterEqual(k_hooks["total"], 1)

    def test_cancel_and_stale_and_junction_safety(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            km_dir = materialize_fixture(base, "KM", self.fixture["games"]["KM"])
            cache = base / "cache"
            external = base / "external"
            external.mkdir()
            (external / "ignored.json").write_text("{}", encoding="utf-8")
            junction = km_dir / "linked"
            subprocess.run(["cmd", "/c", "mklink", "/J", str(junction), str(external)], check=True, capture_output=True)
            try:
                with patch.dict(os.environ, KM_BLUEPRINTS=str(km_dir)), \
                        patch.object(sa, "CACHE", cache), \
                        patch.object(sa, "BLUEPRINTS_CACHE", base / "bp_cache"):
                    first = sa.build("KM")
                    self.assertTrue(first["partial"])
                    self.assertEqual(first["counts"]["skipped_links"], 1)
                    original_bytes = (cache / "KM.sqlite").read_bytes()

                    # Modify dump -> verify reports stale
                    extra = km_dir / "Kingmaker.Blueprints.BlueprintUnlockableFlag/ExtraFlag.33333333333333333333333333333301.json"
                    extra.write_text(json.dumps({
                        "$type": "Kingmaker.Blueprints.BlueprintUnlockableFlag, Assembly-CSharp",
                        "m_AssetGuid": "33333333333333333333333333333301",
                        "name": "ExtraFlag",
                    }), encoding="utf-8")
                    self.assertEqual(sa.status("KM", verify=True)["state"], "stale")

                    # Cancel mid-build preserves previous snapshot byte-for-byte
                    calls = 0

                    def stop():
                        nonlocal calls
                        calls += 1
                        return calls == 3

                    with self.assertRaises(KeyboardInterrupt):
                        sa.build("KM", cancel=stop)
                    self.assertEqual((cache / "KM.sqlite").read_bytes(), original_bytes)
                    self.assertFalse(any(p.is_dir() for p in cache.iterdir()))

                    # Incompatible format detected cleanly
                    with patch.object(sa, "FORMAT", sa.FORMAT + 1):
                        self.assertEqual(sa.status("KM")["state"], "incompatible")
            finally:
                junction.rmdir()

    def test_cycle_in_dialog_and_etude(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            root = base / "WOTR" / "blueprints" / "World" / "Dialogs" / "c1"
            root.mkdir(parents=True)
            a, b = "a" * 32, "b" * 32
            (root / "CueA.jbp").write_text(json.dumps({
                "AssetId": a,
                "Data": {
                    "$type": "8eee9d45ddcfa614d99610c1892993e3, BlueprintCue",
                    "ParentAsset": b,
                    "Continue": {"Strategy": "First", "Cues": ["!bp_" + b]},
                },
            }), encoding="utf-8")
            (root / "CueB.jbp").write_text(json.dumps({
                "AssetId": b,
                "Data": {
                    "$type": "8eee9d45ddcfa614d99610c1892993e3, BlueprintCue",
                    "ParentAsset": a,
                    "Continue": {"Strategy": "First", "Cues": ["!bp_" + a]},
                },
            }), encoding="utf-8")
            with patch.dict(os.environ, WOTR_BLUEPRINTS=str(base / "WOTR")), \
                    patch.object(sa, "CACHE", base / "cache"), \
                    patch.object(sa, "BLUEPRINTS_CACHE", base / "bp_cache"):
                res = sa.build("WOTR")
                self.assertEqual(res["counts"]["parsed"], 2)
                self.assertEqual(res["counts"]["flow_edges"], 2)


if __name__ == "__main__":
    unittest.main()

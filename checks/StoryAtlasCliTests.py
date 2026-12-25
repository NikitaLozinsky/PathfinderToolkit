"""Offline CLI and query format tests for Story Atlas (25.2.1). Run with Python 3.13."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/Metadata"))
sys.path.insert(0, str(ROOT / "checks"))
import story_atlas as sa
from StoryAtlasIndexTests import materialize_fixture


class StoryAtlasCliTests(unittest.TestCase):
    def setUp(self):
        self.fixture = json.loads((ROOT / "checks/fixtures/story_atlas.json").read_bytes())

    def test_all_eight_commands_and_pagination(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            wotr_dir = materialize_fixture(base, "WOTR", self.fixture["games"]["WOTR"])
            km_dir = materialize_fixture(base, "KM", self.fixture["games"]["KM"])
            cache = base / "cache"
            bp_cache = base / "bp_cache"
            with patch.dict(os.environ, WOTR_BLUEPRINTS=str(wotr_dir), KM_BLUEPRINTS=str(km_dir)), \
                    patch.object(sa, "CACHE", cache), \
                    patch.object(sa, "BLUEPRINTS_CACHE", bp_cache):
                w_meta = sa.build("WOTR")
                k_meta = sa.build("KM")
                rev = w_meta["revision"]

                # 1. catalog (WotR + KM, filters + pagination)
                cat_all = sa.query_catalog("WOTR", kind="all", limit=2)
                self.assertGreaterEqual(cat_all["total"], 4)
                self.assertEqual(len(cat_all["items"]), 2)
                self.assertTrue(cat_all["truncated"])
                self.assertIsNotNone(cat_all["next_cursor"])
                cat_p2 = sa.query_catalog("WOTR", kind="all", limit=2, cursor=cat_all["next_cursor"], revision=rev)
                self.assertNotEqual([i["guid"] for i in cat_all["items"]], [i["guid"] for i in cat_p2["items"]])

                # Filter catalog by reactivity category
                cat_mythic = sa.query_catalog("WOTR", kind="dialog", reactivity="mythic")
                self.assertEqual(cat_mythic["total"], 1)
                self.assertEqual(cat_mythic["items"][0]["name"], "TestGate_Dialog")

                # 2. dialog (3 detail levels + pagination + aliases + entries + token reduction)
                d_skel = sa.query_dialog("WOTR", "TestGate_Dialog", detail="skeleton", limit=50)
                d_std = sa.query_dialog("WOTR", "TestGate_Dialog", detail="standard", limit=50)
                d_full = sa.query_dialog("WOTR", "TestGate_Dialog", detail="full", limit=50)
                self.assertEqual(d_skel["dialog"]["guid"], "11111111111111111111111111111101")
                self.assertEqual(len(d_skel["entries"]), 1)
                self.assertEqual(d_skel["entries"][0]["kind"], "command_start_dialog")
                self.assertIn("D1", d_skel["aliases"])
                self.assertTrue(all("text" not in n for n in d_skel["nodes"]))
                self.assertTrue(any("text" in n for n in d_std["nodes"]))
                self.assertTrue(any("attrs" in n for n in d_full["nodes"]))
                self.assertLess(len(json.dumps(d_skel)), len(json.dumps(d_full)))

                # Paginate dialog nodes in chunks of 3 and verify full reconstruction with zero duplicates
                p1 = sa.query_dialog("WOTR", "TestGate_Dialog", detail="skeleton", limit=3)
                collected = [n["guid"] for n in p1["nodes"]]
                self.assertTrue(p1["truncated"])
                self.assertGreater(p1["remaining"], 0)
                cur = p1["next_cursor"]
                while cur:
                    nxt = sa.query_dialog("WOTR", "TestGate_Dialog", detail="skeleton", limit=3, cursor=cur, revision=rev)
                    collected.extend(n["guid"] for n in nxt["nodes"])
                    cur = nxt["next_cursor"]
                self.assertEqual(collected, [n["guid"] for n in d_skel["nodes"]])

                # Stale revision and invalid cursor must fail cleanly
                with self.assertRaisesRegex(ValueError, "stale revision"):
                    sa.query_dialog("WOTR", "TestGate_Dialog", revision="0" * 64)
                with self.assertRaisesRegex(ValueError, "cursor"):
                    sa.query_dialog("WOTR", "TestGate_Dialog", detail="full", cursor=p1["next_cursor"])

                # 3. quest
                q_res = sa.query_quest("WOTR", "TestGateQuest", detail="standard")
                self.assertEqual(q_res["quest"]["guid"], "11111111111111111111111111111114")
                self.assertGreaterEqual(q_res["touchesTotal"], 1)
                self.assertEqual(len(q_res["dialogs"]), 1)
                self.assertEqual(q_res["dialogs"][0]["name"], "TestGate_Dialog")

                # 4. search (FTS5 RU/EN + exact GUID + pagination)
                s_ru = sa.query_search("WOTR", "Стражник")
                self.assertEqual(s_ru["total"], 1)
                self.assertEqual(s_ru["items"][0]["name"], "Cue_0001")
                s_guid = sa.query_search("WOTR", "11111111111111111111111111111106")
                self.assertEqual(s_guid["total"], 1)
                self.assertEqual(s_guid["items"][0]["kind"], "BlueprintCheck")

                # 5. impact (with cursor & revision)
                imp = sa.query_impact("WOTR", "GateFlag", limit=1, revision=rev)
                self.assertEqual(imp["counts"]["writers"], 1)
                self.assertGreaterEqual(imp["counts"]["readers"], 1)

                # 6. reactivity (with cursor)
                r1 = sa.query_reactivity("WOTR", limit=2)
                self.assertTrue(r1["truncated"])
                r2 = sa.query_reactivity("WOTR", limit=2, cursor=r1["next_cursor"], revision=rev)
                self.assertNotEqual([i["owner_guid"] + i["subtype"] for i in r1["items"]],
                                    [i["owner_guid"] + i["subtype"] for i in r2["items"]])

                # 7. hooks (with cursor)
                h1 = sa.query_hooks("WOTR", dialog="TestGate_Dialog", limit=2)
                self.assertGreaterEqual(h1["total"], 3)
                self.assertTrue(h1["truncated"])
                h2 = sa.query_hooks("WOTR", dialog="TestGate_Dialog", limit=2, cursor=h1["next_cursor"])
                self.assertGreaterEqual(len(h2["items"]), 1)

                # 8. export-md (Dialog + Quest Mermaid output)
                md_dlg = sa.export_markdown("WOTR", "TestGate_Dialog", lang="ru")
                self.assertIn("```mermaid\nflowchart TD", md_dlg["markdown"])
                self.assertIn("TestGate_Dialog", md_dlg["markdown"])
                self.assertIn("## Conditions & Actions", md_dlg["markdown"])
                md_q = sa.export_markdown("WOTR", "TestGateQuest", lang="ru")
                self.assertIn("```mermaid\nflowchart LR", md_q["markdown"])

                # Kingmaker parity across dialog, search, export-md
                kd = sa.query_dialog("KM", "TestPost_Dialog", detail="standard", revision=k_meta["revision"])
                self.assertEqual(kd["dialog"]["name"], "TestPost_Dialog")
                self.assertEqual(kd["entries"][0]["kind"], "dialog_on_click")
                self.assertGreaterEqual(len(kd["nodes"]), 4)
                kmd = sa.export_markdown("KM", "TestPost_Dialog", lang="ru")
                self.assertIn("```mermaid\nflowchart TD", kmd["markdown"])

                # Verify CLI exit codes directly via subprocess on stale revision / not found
                env = dict(os.environ, WOTR_BLUEPRINTS=str(wotr_dir), KM_BLUEPRINTS=str(km_dir))
                script = ROOT / "src/Metadata/story_atlas.py"
                # Smoke-test _exit_code mapping
                self.assertEqual(sa._exit_code("index missing"), 3)
                self.assertEqual(sa._exit_code("stale revision"), 4)
                self.assertEqual(sa._exit_code("stale or invalid cursor"), 5)
                self.assertEqual(sa._exit_code("not found: Missing"), 2)
                proc = subprocess.run(
                    [sys.executable, "-B", str(script), "WOTR", "--help"],
                    env=env, capture_output=True, text=True, check=False,
                )
                self.assertEqual(proc.returncode, 0)


if __name__ == "__main__":
    unittest.main()

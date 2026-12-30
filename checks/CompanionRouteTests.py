"""Contrasts structural paths, author-state forecasts and WotR evidence."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/Metadata"))
import companion_project
import companion_routes as routes


class RouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = companion_project.read_project(ROOT/"recipes/lantern/LanternWarden.companion.json")

    def setUp(self):
        self.project = deepcopy(self.base)
        self.story = self.project["content"]["story"]
        self.events = self.story["events"]
        self.edges = self.project["dialog"]["transitions"]

    def link(self, start, end):
        self.edges.append(dict(fromKey=start, toKey=end, kind="next_cue", sourceLine=1))

    def test_structure_and_context(self):
        result = routes.graph(self.project)
        self.assertFalse(result["errors"])
        self.assertEqual(len(self.edges), len(result["transitions"]))
        self.assertTrue(all(x["sourceLine"] for x in result["transitions"]))
        self.assertTrue({"AskWings", "InspectMark"} <= {x["node"] for x in result["unknown"]})
        reward = next(r for r in result["rewards"] if r["node"] == "Guide")
        self.assertTrue(reward["reachable"])
        self.assertEqual(["CampDialog", "CampCue", "Decide", "Choices", "Guide"], reward["path"])

    def test_cycle_with_and_without_escape(self):
        self.link("Later", "CampCue")
        self.assertFalse(routes.graph(self.project)["errors"])
        self.link("ThankKeeper", "KeeperCue")
        issues = routes.graph(self.project)["errors"]
        self.assertEqual([("KeeperDialog", "no_exit")], [(x["node"], x["code"]) for x in issues])

    def test_disconnected_loop(self):
        self.link("FoldRoute", "PrismNote")
        self.edges[:] = [e for e in self.edges if e["toKey"] != "PrismNote" or e["fromKey"] == "FoldRoute"]
        self.assertTrue(any(e["code"] == "orphan" for e in routes.graph(self.project)["errors"]))

    def test_contradiction_blocks_reward(self):
        self.events["Decide"]["when"]["not"] = {"quests": {"KeeperQuest": "Started"}}
        result = routes.graph(self.project)
        self.assertEqual("conflict", result["status"])
        error = next(e for e in result["errors"] if e["node"] == "Decide")
        self.assertEqual("contradiction", error["code"])
        self.assertIn("KeeperQuest", error["reason"])
        self.assertIn("story.json#events.", error["rule"])
        self.assertTrue(all(r["blockedBy"] == "Decide" and not r["reachable"]
                            for r in result["rewards"] if r["action"].get("money") == 25))

    def test_objective_without_parent_and_unknown_negation(self):
        self.assertTrue(routes.contradiction({"quests": {"Q": "None"}, "objectives": {"O": "Started"}}, {"O": "Q"}))
        self.assertIsNone(routes.contradiction({"not": {"chapter": 6}}, {}))
        self.assertIsNone(routes.contradiction({"flags": {"n": {"min": 1}}, "not": {"flags": {"n": 2}}}, {}))


if __name__ == "__main__":
    unittest.main()

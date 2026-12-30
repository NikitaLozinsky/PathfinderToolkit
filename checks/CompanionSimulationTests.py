"""Forecast personal dialogue without modifying a save or launching the game."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/Metadata"))
from companion_project import read_project
from companion_simulation import simulate


class SimulationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = read_project(ROOT / "recipes/lantern/LanternWarden.companion.json")

    def follow(self, choices):
        result = simulate(self.base, "new", choices.split())
        self.assertEqual(result["status"], "forecast", result.get("firstStop"))
        return result["steps"]

    def test_cli_accepts_the_same_route_as_studio(self):
        cmd = [sys.executable, "-B", "-X", "utf8", ROOT / "src/Metadata/companion_project.py",
               ROOT / "recipes/lantern/LanternWarden.companion.json", "--simulate", "new", "--choices"]
        result = json.loads(subprocess.check_output(cmd + ["AskFire, AcceptWatch", "Personal Support"]))
        self.assertEqual(result["steps"], self.follow("AskFire AcceptWatch Personal Support"))
        empty = subprocess.run(cmd + [" , "], capture_output=True)
        self.assertEqual(empty.returncode, 2)
        self.assertIn(b"at least one answer", empty.stderr)

    def test_love_and_quest(self):
        steps = self.follow("AskFire AcceptWatch Personal Support AskMap Later LendGlass Decide Guide "
                            "Personal Confess Personal Part Personal Reconcile")
        self.assertEqual([s["facts"].get("Bond") for s in steps[-5::2]], ["Lovers", "Separated", "Reunited"])
        self.assertEqual(steps[-1]["baseReward"], 25)
        self.assertEqual(steps[-1]["facts"]["Trust"], 3)
        self.assertEqual(steps[-1]["facts"]["KeeperQuest"], "Completed")
        self.assertEqual(steps[-1]["facts"]["Refuge"], "Completed")
        self.assertTrue(steps[1]["end"])
        self.assertFalse(steps[0]["end"])
        self.assertEqual(steps[1]["cueGuid"], self.base["guids"]["Past"])
        self.assertEqual(steps[-1]["cue"], "Heart")

    def test_failure_and_friendship(self):
        end = self.follow("AskFire AcceptWatch Personal Support Personal Blame Personal Forgive "
                          "Personal Friendship AskMap Later LendGlass Decide Snuff")[-1]
        self.assertEqual(end["baseReward"], 0)
        self.assertEqual(end["facts"]["Ashes"], "Failed")
        self.assertEqual(end["facts"]["KeeperQuest"], "Failed")
        self.assertEqual(end["facts"]["Trust"], 0)
        self.assertEqual(end["facts"]["Bond"], "Friends")

    def test_visible_choices_before_each_answer(self):
        steps = self.follow("Personal Support Personal Friendship")
        self.assertTrue(steps[1]["options"]["Support"])
        self.assertFalse(steps[1]["options"]["Friendship"])
        self.assertTrue(steps[-1]["options"]["Friendship"])
        self.assertFalse(steps[-1]["options"]["Confess"])
        self.assertFalse(steps[-1]["options"]["Support"])
        self.assertIsNone(steps[0]["options"]["StandDown"])
        self.assertEqual(steps[-1]["facts"]["Trust"], 1)

    def test_no_roll_or_unknown_action_assumed(self):
        p = deepcopy(self.base)
        trial = simulate(p, "new", ["AskFire", "AcceptWatch", "ReadRunes"])
        self.assertEqual(trial["status"], "stopped")
        self.assertIn("roll", trial["firstStop"]["reason"])
        p["content"]["story"]["events"]["AcceptWatch"]["actions"].append({"unsupported": "something"})
        trial = simulate(p, "new", ["AskFire", "AcceptWatch"])
        self.assertEqual(trial["pending"], ["AcceptWatch"])
        self.assertIn("unsupported", trial["firstStop"]["reason"])
        self.assertNotIn("KeeperQuest", trial["steps"][0]["facts"])

    def test_limits_and_coverage(self):
        for options in (dict(max_depth=1), dict(max_states=2)):
            r = simulate(self.base, "new", **options)
            self.assertTrue(r["limits"])
            self.assertEqual(r["status"], "limited")
            self.assertFalse("Reconcile" in r["paths"])
        for options in (dict(max_depth=0), dict(max_states=50001)):
            with self.assertRaises(ValueError):
                simulate(self.base, "new", **options)
        r = simulate(self.base, "new")
        self.assertEqual(r["status"], "scanned")
        self.assertIn(("Heart", "Confess"), r["covered"])
        self.assertIn(("InspectMark", "RuneFound"), r["skipped"])
        self.assertEqual(len(r["covered"]) + len(r["skipped"]), len(self.base["dialog"]["transitions"]))
        self.assertEqual(r["paths"]["Support"]["path"], ["Personal", "Support"])

    def test_one_time_and_missing_entrance(self):
        trial = simulate(self.base, "new", ["Personal", "Support", "Personal", "Support"])
        self.assertEqual(trial["pending"], ["Support"])
        self.assertIn("already", trial["firstStop"]["reason"])
        trial = simulate(self.base, "new", ["Confess"])
        self.assertEqual(trial["firstStop"]["next"], "Confess")
        self.assertEqual(trial["steps"], [])
        self.assertEqual(trial["recruitment"], ["Join"])
        self.assertEqual(trial["meeting"]["guid"], self.base["guids"]["Dialog"])
        self.assertGreater(trial["firstStop"]["line"], 1)


if __name__ == "__main__":
    unittest.main()

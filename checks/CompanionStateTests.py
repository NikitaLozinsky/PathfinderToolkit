"""Save reports must follow the project GUIDs and reject modified or ambiguous copies."""
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/Metadata"))
import companion_project as projects
import companion_state as state
import CompanionUpgrade as upgrade


class ProgressTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.folder = self.root / "artifacts/saves"
        self.folder.mkdir(parents=True)
        self.mira, self.taren = [projects.read_project(next((ROOT/"recipes"/name).glob("*.companion.json")))
                                 for name in ("lantern", "courier")]

    def save(self, value=None, *, duplicate=False, versions=True, area=None):
        slot = self.folder / "tmp.zks"
        rows, flags, mods = [], [], []
        for i, project in enumerate((self.mira, self.taren)):
            ids = project["guids"]
            mods.append(dict(modType="UmmMod", Id=project["owner"], Version="0.1.0"))
            rows.append(dict(UniqueId=str(i), Descriptor=dict(OriginalBlueprint=ids["Companion"]),
                             Parts=dict(m_Parts=[{"$type": "UnitPartCompanion, Assembly-CSharp", "State": "InParty"}])))
            if value is not None:
                flags.append(dict(Key=ids["Trust"], Value=value+i))
                if duplicate:
                    flags.append(dict(Key=ids["Trust"], Value=0))
        player = dict(EtudesSystem={}, m_UnlockableFlags=dict(m_UnlockedFlags=flags), Chapter=1)
        with ZipFile(slot, "w") as archive:
            archive.writestr("header.json", json.dumps(dict(CompatibilityVersion=2, Area=area)))
            archive.writestr("player.json", json.dumps(player))
            archive.writestr("party.json", json.dumps(dict(m_EntityData=rows)))
            if versions:
                archive.writestr("header.json.ModList.json", json.dumps(mods))
        digest = hashlib.sha256(slot.read_bytes()).hexdigest().upper()
        slot.replace(self.folder / (digest+".zks"))
        return digest

    def test_upgrade_names_truncated_archive(self):
        archive = self.root / "damaged.zip"
        archive.write_bytes(b"PK\x03\x04")
        with patch.object(sys, "argv", ["check", "project.json", str(archive), "next.zip", "--pair", "a", "b"]):
            with self.assertRaisesRegex(ValueError, "damaged.zip"):
                upgrade.main()

    def test_missing_umm_list_requires_evidence_of_registration(self):
        archive = {"id": "Example", "version": "1.0.1"}
        log = self.root / "Player.log"
        active = "[Example] Version '1.0.1'. Loading.\n[Example] Active.\n"
        registered = "[Example] Registered Example_Companion (14 dialog blueprints)\n"
        for text in (active, active + registered * 2, (active + registered).replace("1.0.1", "1.0.0")):
            log.write_text(text)
            with self.assertRaisesRegex(ValueError, "registration"):
                upgrade.confirm_load(self.root, archive)
        log.write_text(active + registered)
        upgrade.confirm_load(self.root, archive)

    def test_approval_rejects_lost_flag_and_reports_missing_copy(self):
        saved = state.snapshot(self.mira, self.save(1), self.root)
        lost = state.snapshot(self.mira, self.save(), self.root)
        def observed(snapshot):
            return dict(input=saved["saveId"], observed=dict(flags=snapshot["flags"]))
        a, b = observed(saved), observed(lost)
        version = dict(id=self.mira["owner"], version=self.mira["version"],
                       layout=dict(prefix="Mira", guids=self.mira["guids"], stages={}, kinds={}))
        with patch.object(upgrade, "observe", side_effect=[a, a, a, b, FileNotFoundError("copy")]):
            report = upgrade.evaluate(self.mira, version, version, [("a","b"), ("c","d"), ("e","f")])
        self.assertEqual(report["status"], "blocked")
        self.assertEqual(report["blocked"][0]["changes"], ["flags.Trust"])
        self.assertEqual(report["gaps"][0]["names"], ["e", "f"])
        self.assertEqual(len(report["verified"]), 1)
        env_a = dict(a, observed=dict(a["observed"], dependencies={"PathfinderBridge.dll": "123"}))
        env_b = dict(a, observed=dict(a["observed"], dependencies={"PathfinderBridge.dll": "456"}))
        self.assertEqual(upgrade.compare(env_a, env_b), ["dependencies.PathfinderBridge.dll"])
        with self.assertRaisesRegex(ValueError, "same copy"):
            upgrade.compare(a, dict(b, input=lost["saveId"]))
        self.assertEqual(upgrade.compare(a, dict(a, observed=dict(a["observed"], options=[1]))), ["options"])

    def test_two_heroes_two_versions_and_no_stale_progress(self):
        older, newer = self.save(versions=False), self.save(1)
        r = state.dossier(self.mira, [older, newer], self.root)
        self.assertEqual(r["rulesVersion"], self.mira["version"])
        self.assertEqual(r["snapshots"][1]["installedVersion"], "0.1.0")
        self.assertIn(":", r["snapshots"][1]["conditions"]["Confess"]["source"])
        self.assertEqual(r["snapshots"][0]["status"], "unknown_version")
        self.assertIsNone(r["snapshots"][0]["flags"]["Trust"])
        self.assertIn("flags", r["changed"])
        self.assertEqual(r["snapshots"][1]["flags"]["Trust"], 1)
        self.assertEqual(state.snapshot(self.taren, newer, self.root)["flags"]["Trust"], 2)
        self.assertIsNone(state.snapshot(self.taren, older, self.root)["flags"]["Trust"])

    def test_room_symbol_and_travel_conditions(self):
        inside = self.save(area=self.mira["guids"]["RoomArea"])
        rows = state.snapshot(self.mira, inside, self.root)["conditions"]
        self.assertTrue(rows["WatchEntry"]["matches"])
        self.assertTrue(rows["BackToCave"]["matches"])
        self.assertFalse(rows["VisitRoom"]["matches"])
        cave = self.save(area=self.mira["content"]["story"]["room"]["sourceArea"])
        rows = state.snapshot(self.mira, cave, self.root)["conditions"]
        self.assertFalse(rows["WatchEntry"]["matches"])
        self.assertFalse(rows["BackToCave"]["matches"])
        self.assertFalse(rows["VisitRoom"]["matches"])
        self.assertTrue(rows["Support"]["matches"])

    def test_conflicts_and_corruption(self):
        with self.assertRaisesRegex(ValueError, "invalid flag value"):
            state.snapshot(self.mira, self.save(2**31), self.root)
        digest = self.save(1, duplicate=True)
        with self.assertRaisesRegex(ValueError, "duplicate unlockable flag"):
            state.snapshot(self.taren, digest, self.root)
        (self.folder / (digest+".zks")).write_bytes(b"wrong")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            state.snapshot(self.mira, digest, self.root)

    def test_unknown_is_never_inverted_to_pass(self):
        def read(field, key, expected):
            return 1 if field == "chapter" else None
        rule = {"not": {"flags": {"Trust": 1}}}
        self.assertIsNone(state.match(rule, read)[0])
        self.assertTrue(state.match({"any": [rule, {"chapter": 1}]}, read)[0])
        self.assertFalse(state.match({**rule, "chapter": 2}, read)[0])


if __name__ == "__main__":
    unittest.main()

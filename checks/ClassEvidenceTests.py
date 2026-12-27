"""Offline regression and acceptance tests for src/Metadata/class_evidence.py (card 23.1.2)."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/Metadata"))

import class_evidence as ce

FIGHTER_GUID = "48ac8db94d5de7645906c7d0ad3bcfbd"
V1 = {"blueprintRevision": "rev-v1", "gameAssemblySha256": "SHA-V1", "apiAssemblyVersion": "2.7.0.0"}
V2 = {"blueprintRevision": "rev-v2", "gameAssemblySha256": "SHA-V2", "apiAssemblyVersion": "2.8.0.0"}


class ClassEvidenceTests(unittest.TestCase):
    def test_all_six_evidence_kinds_and_invalid_rejected(self):
        self.assertEqual(
            ce.EVIDENCE_KINDS,
            ("data", "code", "observation", "calculation", "interpretation", "hypothesis"),
        )
        for idx, kind in enumerate(ce.EVIDENCE_KINDS):
            c = ce.make_claim(
                claim_id=f"c-{idx}",
                game="WOTR",
                subject_guid=FIGHTER_GUID,
                subject_name="FighterClass",
                subject_kind="class",
                prop=f"prop_{kind}",
                value="ok",
                evidence_kind=kind,
                source_ref={"kind": "test_ref", "ref": f"ref-{kind}"},
                version=V1,
            )
            self.assertEqual(c["evidenceKind"], kind)

        with self.assertRaises(ValueError):
            ce.make_claim(
                claim_id="bad",
                game="WOTR",
                subject_guid=FIGHTER_GUID,
                subject_name="FighterClass",
                subject_kind="class",
                prop="hitDie",
                value="D10",
                evidence_kind="rumor",
                source_ref={"kind": "test"},
                version=V1,
            )

    def test_conflict_between_description_and_observation_preserves_both_links(self):
        desc_claim = ce.make_claim(
            claim_id="fighter:bonus:interpretation",
            game="WOTR",
            subject_guid=FIGHTER_GUID,
            subject_name="FighterClass",
            subject_kind="class",
            prop="weaponTrainingStacking",
            value="stacks_with_gloves_only",
            evidence_kind="interpretation",
            source_ref={
                "kind": "localized_text",
                "guid": FIGHTER_GUID,
                "path": "Classes/Fighter/FighterClass.jbp",
                "fieldPath": "Data.LocalizedDescription",
                "localizationKey": "key_fighter_desc",
            },
            version=V1,
        )
        obs_claim = ce.make_claim(
            claim_id="fighter:bonus:observation",
            game="WOTR",
            subject_guid=FIGHTER_GUID,
            subject_name="FighterClass",
            subject_kind="class",
            prop="weaponTrainingStacking",
            value="stacks_with_gloves_and_dueling_bonus",
            evidence_kind="observation",
            source_ref={
                "kind": "live_observation",
                "runId": "run-test-001",
                "step": "inspect_unit_after_equip",
                "snapshotRef": "artifacts/runs/run-test-001/unit.json",
            },
            version=V1,
            mod_profile={"kind": "vanilla_static", "activeMods": [], "profileHash": "vanilla-0"},
        )

        res = ce.evaluate_property_claims([desc_claim, obs_claim], current_version=V1)
        self.assertEqual(res["summary"]["totalProperties"], 1)
        self.assertEqual(res["summary"]["conflictingProperties"], 1)

        prop = res["properties"][0]
        self.assertTrue(prop["hasConflict"])
        self.assertEqual(prop["conflictCount"], 1)
        self.assertEqual(prop["observationStatus"], "observed")

        conflict = prop["conflicts"][0]
        self.assertEqual(conflict["conflictKind"], "observation_vs_interpretation")
        # Both versions and their verifiable source links remain accessible
        self.assertEqual(conflict["left"]["evidenceKind"], "observation")
        self.assertEqual(conflict["left"]["sourceRef"]["snapshotRef"], "artifacts/runs/run-test-001/unit.json")
        self.assertEqual(conflict["right"]["evidenceKind"], "interpretation")
        self.assertEqual(conflict["right"]["sourceRef"]["fieldPath"], "Data.LocalizedDescription")
        self.assertEqual(len(prop["claims"]), 2)

    def test_version_and_mod_profile_changes_mark_claims_stale(self):
        claim = ce.make_claim(
            claim_id="fighter:hitdie:data",
            game="WOTR",
            subject_guid=FIGHTER_GUID,
            subject_name="FighterClass",
            subject_kind="class",
            prop="hitDie",
            value="D10",
            evidence_kind="data",
            source_ref={"kind": "blueprint_field", "guid": FIGHTER_GUID, "fieldPath": "Data.HitDie"},
            version=V1,
            mod_profile={"kind": "vanilla_static", "activeMods": [], "profileHash": None},
        )

        fresh = ce.evaluate_staleness(claim, V1, {"kind": "vanilla_static", "activeMods": [], "profileHash": None})
        self.assertEqual(fresh["freshness"], "current")
        self.assertEqual(fresh["staleReasons"], [])

        stale = ce.evaluate_staleness(claim, V2, {"kind": "modded", "activeMods": ["TabletopTweaks"], "profileHash": "abc"})
        self.assertEqual(stale["freshness"], "stale")
        self.assertIn("blueprint_revision_changed", stale["staleReasons"])
        self.assertIn("assembly_sha256_changed", stale["staleReasons"])
        self.assertIn("api_version_changed", stale["staleReasons"])
        self.assertIn("mod_profile_changed", stale["staleReasons"])

    def test_absence_of_observation_does_not_disprove_mechanic(self):
        data_claim = ce.make_claim(
            claim_id="fighter:hitdie:data",
            game="WOTR",
            subject_guid=FIGHTER_GUID,
            subject_name="FighterClass",
            subject_kind="class",
            prop="hitDie",
            value="D10",
            evidence_kind="data",
            source_ref={"kind": "blueprint_field", "guid": FIGHTER_GUID, "fieldPath": "Data.HitDie"},
            version=V1,
        )
        res = ce.evaluate_property_claims([data_claim], current_version=V1)
        prop = res["properties"][0]
        self.assertEqual(prop["observationStatus"], "not_observed")
        self.assertTrue(prop["absenceOfObservationDoesNotDisprove"])
        self.assertIn("не доказывает отсутствие", prop["observationNote"])
        self.assertFalse(prop["hasConflict"])

    def test_cli_evaluate_marks_stale_and_conflict(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "claims.json"
            claims = [
                ce.make_claim(
                    claim_id="c1",
                    game="KM",
                    subject_guid=FIGHTER_GUID,
                    subject_name="FighterClass",
                    subject_kind="class",
                    prop="skillPoints",
                    value=2,
                    evidence_kind="data",
                    source_ref={"kind": "blueprint_field", "guid": FIGHTER_GUID, "fieldPath": "SkillPoints"},
                    version=V1,
                ),
                ce.make_claim(
                    claim_id="c2",
                    game="KM",
                    subject_guid=FIGHTER_GUID,
                    subject_name="FighterClass",
                    subject_kind="class",
                    prop="skillPoints",
                    value=4,
                    evidence_kind="hypothesis",
                    source_ref={"kind": "author_note", "note": "check tabletop rule"},
                    version=V1,
                ),
            ]
            p.write_text(json.dumps({"claims": claims}), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, "-B", str(ROOT / "src/Metadata/class_evidence.py"),
                 "evaluate", str(p), "--current-bp-rev", "rev-v2", "--current-asm-sha", "SHA-V1"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            out = json.loads(proc.stdout)
            self.assertEqual(out["summary"]["conflictingProperties"], 1)
            self.assertEqual(out["summary"]["staleClaims"], 2)


if __name__ == "__main__":
    unittest.main()

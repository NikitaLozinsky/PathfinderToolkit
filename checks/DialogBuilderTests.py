"""Offline unit and negative tests for src/Metadata/dialog_builder.py (19.1.1)."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
BUILDER = ROOT / "src/Metadata/dialog_builder.py"
SPEC = ROOT / "src/TestCompanion/dialogs/recruitment.dialog.json"
REGISTRY = ROOT / "src/TestCompanion/blueprint-ids.json"
WOTR_INDEX = ROOT / "artifacts/blueprints/WOTR.sqlite"

sys.path.insert(0, str(ROOT / "src/Metadata"))
import dialog_builder as db  # noqa: E402


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", str(BUILDER), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


class DialogBuilderTests(unittest.TestCase):
    def test_real_recruitment_spec_validates_and_traces_lines(self) -> None:
        with TemporaryDirectory() as tmp:
            cs_out = Path(tmp) / "DialogBlueprints.g.cs"
            manifest_out = Path(tmp) / "recruitment.manifest.json"
            cli_args = [
                "build",
                str(SPEC),
                "--registry",
                str(REGISTRY),
                "--base-dir",
                str(ROOT / "src/TestCompanion"),
                "--cs-out",
                str(cs_out),
                "--manifest",
                str(manifest_out),
            ]
            if WOTR_INDEX.is_file():
                cli_args += ["--verify-index", str(WOTR_INDEX)]
            res = run_cli(*cli_args)
            self.assertEqual(res.returncode, 0, res.stderr)
            summary = json.loads(res.stdout)
            self.assertEqual(summary["status"], "ok")
            self.assertEqual(summary["nodes"], 14)
            self.assertEqual(summary["transitions"], 18)
            self.assertEqual(summary["localizations"], 10)
            emitted = cs_out.read_text(encoding="utf-8-sig")
            self.assertIn("Conditions = Array.Empty<Condition>()", emitted)
            self.assertNotIn("new ConditionsChecker()", emitted)
            if WOTR_INDEX.is_file():
                self.assertTrue(summary["indexVerification"]["checked"])

            manifest = json.loads(manifest_out.read_text(encoding="utf-8"))
            spec_lines = SPEC.read_text(encoding="utf-8").splitlines()

            # Every node and transition must point to a valid 1-based line in the source JSON
            for node in manifest["nodes"]:
                self.assertEqual(node["sourceFile"], "dialogs/recruitment.dialog.json")
                self.assertGreaterEqual(node["sourceLine"], 1)
                self.assertLessEqual(node["sourceLine"], len(spec_lines))

            for tr in manifest["transitions"]:
                self.assertEqual(tr["sourceFile"], "dialogs/recruitment.dialog.json")
                line_text = spec_lines[tr["sourceLine"] - 1]
                self.assertIn(tr["toKey"], line_text, f"Transition {tr} line mismatch: {line_text}")

            # Verify one-time answer, skill check, condition, action, and shared transition presence
            by_key = {n["key"]: n for n in manifest["nodes"]}
            self.assertTrue(by_key["AskDuty"]["showOnce"])
            self.assertTrue(by_key["InspectPass"]["showOnce"])
            self.assertEqual(by_key["PassPerceptionCheck"]["kind"], "check")
            self.assertEqual(by_key["PassPerceptionCheck"]["stat"], "SkillPerception")
            self.assertEqual(by_key["SharedRecruitmentAnswers"]["kind"], "answers_list")
            self.assertEqual(by_key["ReturnCueScouted"]["conditions"]["items"][0]["type"], "flag_unlocked")
            self.assertEqual(by_key["PassCheckSuccess"]["onShow"][0]["type"], "unlock_flag")

            # Verify shared transition convergence: DutyReply, PassCheckSuccess, PassCheckFail -> ReturnCueScouted/ReturnCue
            continue_targets = {
                (t["fromKey"], t["toKey"]) for t in manifest["transitions"] if t["kind"] == "continue"
            }
            for src_cue in ("DutyReply", "PassCheckSuccess", "PassCheckFail"):
                self.assertIn((src_cue, "ReturnCueScouted"), continue_targets)
                self.assertIn((src_cue, "ReturnCue"), continue_targets)

            # Deterministic rebuild (exact same C# output)
            cs_first = cs_out.read_text(encoding="utf-8")
            self.assertIn("dialogs/recruitment.dialog.json:L", cs_first)
            res2 = run_cli(*cli_args)
            self.assertEqual(res2.returncode, 0, res2.stderr)
            self.assertEqual(cs_out.read_text(encoding="utf-8"), cs_first)

    def _mutate_and_build(self, mutator, extra_args=None, sentinel_cs: str = "// KEEP_PREVIOUS\n"):
        with TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            reg_data = json.loads(REGISTRY.read_text(encoding="utf-8"))
            spec_data = json.loads(SPEC.read_text(encoding="utf-8"))
            mutator(spec_data, reg_data, tmp_path)
            spec_file = tmp_path / "test.dialog.json"
            reg_file = tmp_path / "blueprint-ids.json"
            cs_file = tmp_path / "DialogBlueprints.g.cs"
            cs_file.write_text(sentinel_cs, encoding="utf-8")
            spec_file.write_text(json.dumps(spec_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            reg_file.write_text(json.dumps(reg_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            args = ["build", str(spec_file), "--registry", str(reg_file), "--cs-out", str(cs_file)]
            if extra_args:
                args += extra_args
            res = run_cli(*args)
            preserved = cs_file.read_text(encoding="utf-8")
            spec_lines = spec_file.read_text(encoding="utf-8").splitlines()
            return res, preserved, spec_lines

    def test_broken_reference_stops_generation_and_preserves_output(self) -> None:
        def break_link(spec, _reg, _tmp):
            for node in spec["nodes"]:
                if node["key"] == "AskDuty":
                    node["nextCues"] = ["MissingCueTarget"]

        res, preserved, spec_lines = self._mutate_and_build(break_link)
        self.assertEqual(res.returncode, 1)
        self.assertEqual(preserved, "// KEEP_PREVIOUS\n")
        payload = json.loads(res.stderr)
        err = payload["errors"][0]
        self.assertEqual(err["code"], "BROKEN_REF")
        self.assertEqual(err["target"], "MissingCueTarget")
        self.assertEqual(err["node"], "AskDuty")
        line_text = spec_lines[err["line"] - 1]
        self.assertIn("MissingCueTarget", line_text)

    def test_wrong_target_kind_rejected(self) -> None:
        def bad_kind(spec, _reg, _tmp):
            for node in spec["nodes"]:
                if node["key"] == "Dialog":
                    node["firstCues"] = ["Join"]

        res, preserved, _ = self._mutate_and_build(bad_kind)
        self.assertEqual(res.returncode, 1)
        self.assertEqual(preserved, "// KEEP_PREVIOUS\n")
        codes = {e["code"] for e in json.loads(res.stderr)["errors"]}
        self.assertIn("INVALID_TARGET_KIND", codes)

    def test_retired_registry_key_rejected(self) -> None:
        def retire_node(_spec, reg, _tmp):
            for obj in reg["objects"]:
                if obj["key"] == "AskDuty":
                    obj["retired"] = True

        res, _, _ = self._mutate_and_build(retire_node)
        self.assertEqual(res.returncode, 1)
        codes = {e["code"] for e in json.loads(res.stderr)["errors"]}
        self.assertIn("RETIRED_REGISTRY_KEY", codes)

    def test_unsupported_action_and_persuasion_stat_rejected(self) -> None:
        def bad_action_and_stat(spec, _reg, _tmp):
            for node in spec["nodes"]:
                if node["key"] == "PassPerceptionCheck":
                    node["stat"] = "SkillPersuasion"
                if node["key"] == "Decline":
                    node["onSelect"] = [{"type": "arbitrary_csharp"}]

        res, _, _ = self._mutate_and_build(bad_action_and_stat)
        self.assertEqual(res.returncode, 1)
        codes = {e["code"] for e in json.loads(res.stderr)["errors"]}
        self.assertIn("INVALID_CHECK_STAT", codes)
        self.assertIn("UNSUPPORTED_ACTION", codes)

    def test_localization_conflict_and_vanilla_guid_collision_stop_generation(self) -> None:
        def conflict_loc(spec, _reg, _tmp):
            for node in spec["nodes"]:
                if node["key"] == "DutyReply":
                    node["locKey"] = "Greeting"

        res, _, _ = self._mutate_and_build(conflict_loc)
        self.assertEqual(res.returncode, 1)
        codes = {e["code"] for e in json.loads(res.stderr)["errors"]}
        self.assertIn("CONFLICT_LOC_KEY", codes)

        with TemporaryDirectory() as tmp:
            idx = Path(tmp) / "fake_wotr.sqlite"
            conn = sqlite3.connect(str(idx))
            conn.executescript("""
                create table metadata(value text);
                create table objects(id integer primary key, path text unique, guid text, name text, kind text);
            """)
            conn.execute("insert into metadata values(?)", (json.dumps({"game": "WOTR", "format": 2, "revision": "test"}),))
            conn.execute("insert into objects(path,guid,name,kind) values(?,?,?,?)",
                         ("World/Dialogs/Fake.jbp", "e71e6a1aa4b04f33ba4144d9278e7a92", "FakeVanilla", "BlueprintAnswer"))
            conn.commit()
            conn.close()
            res_idx = run_cli(
                "validate",
                str(SPEC),
                "--registry",
                str(REGISTRY),
                "--verify-index",
                str(idx),
            )
            self.assertEqual(res_idx.returncode, 1)
            codes = {e["code"] for e in json.loads(res_idx.stderr)["errors"]}
            self.assertIn("CONFLICT_VANILLA_GUID", codes)


if __name__ == "__main__":
    unittest.main(verbosity=2)

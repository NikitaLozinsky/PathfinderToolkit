"""Exercise the native editor against a copy of the WotR companion dialogue."""
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/Metadata"))
import dialog_editor as de


class DialogEditorTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("ui_language.get_locale", return_value="ru"))
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / de.SPEC.name
        shutil.copyfile(de.SPEC, self.path)
        root = de.tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        self.editor = de.Editor(root, de.Document(self.path))
        self.editor.select("AskDuty")

    def test_reopen_rebuild_and_invalid_target(self):
        e = self.editor
        before, _ = de.compile_spec(self.path, de.REGISTRY)
        self.assertIn("AskDuty", de.layout(e.doc.data)[1])
        e.texts["ru"].insert("end", " Давно?")
        e.texts["en"].insert("end", " How long?")
        e.lang.set("en")
        e.draw()
        self.assertTrue(any("How long?" in e.canvas.itemcget(i, "text")
                            for i in e.canvas.find_withtag("node_AskDuty") if e.canvas.type(i) == "text"))
        e.ports["nextCues"][0].set("ReturnCue")
        e.texts["expectedEffect"].delete("1.0", "end")
        e.texts["expectedEffect"].insert("1.0", "AskDuty → ReturnCue без DutyReply.")
        self.assertTrue(e.apply())
        self.assertIn("DutyReply", de.layout(e.doc.data)[2])
        e.undo()
        self.assertEqual(e.ports["nextCues"][0].get(), "DutyReply")
        self.assertEqual(e.doc.saved, e.doc.data)
        e.ports["nextCues"][0].set("ReturnCue")
        e.texts["en"].insert("end", " How long?")
        e.texts["ru"].insert("end", " Давно?")
        e.texts["expectedEffect"].delete("1.0", "end")
        e.texts["expectedEffect"].insert("1.0", "AskDuty → ReturnCue без DutyReply.")
        e.save()
        saved = self.path.read_bytes()
        self.assertNotEqual(saved, de.SPEC.read_bytes())
        with patch.object(de.filedialog, "askopenfilename", return_value=str(self.path)):
            e.open()
        e.select("AskDuty")
        self.assertEqual(e.ports["nextCues"][0].get(), "ReturnCue")
        after, cs = de.compile_spec(self.path, de.REGISTRY)
        self.assertIn("How long?", cs)
        self.assertIn("Давно?", cs)
        for table, keys in (("nodes", ("key", "guid")), ("transitions", ("fromGuid", "kind", "order"))):
            self.assertEqual([[item[k] for k in keys] for item in before[table]],
                             [[item[k] for k in keys] for item in after[table]])
        changed = [(a["fromKey"], b["toKey"]) for a, b in zip(before["transitions"], after["transitions"])
                   if a["toGuid"] != b["toGuid"]]
        self.assertEqual(changed, [("AskDuty", "ReturnCue")])
        e.ports["nextCues"][0].set("Missing")
        e.save()
        self.assertIn("BROKEN_REF", e.status["text"])
        self.assertIn("nextCues[0]", e.status["text"])
        self.assertEqual(self.path.read_bytes(), saved)
        self.assertEqual(de.compile_spec(self.path, de.REGISTRY)[1], cs)
        if "--build" in sys.argv:
            self.build_copy()

    def build_copy(self):
        root = self.path.parent
        project = root / "src/TestCompanion"
        (project / "dialogs").mkdir(parents=True)
        shutil.copyfile(self.path, project / "dialogs" / self.path.name)
        for source in de.PROJECT.glob("*.cs"):
            shutil.copyfile(source, project / source.name)
        for rel in ("Directory.Build.props", "src/Token/ValidateBlueprintIds.ps1",
                    "src/Metadata/dialog_builder.py", "src/TestCompanion/TestCompanion.csproj",
                    "src/TestCompanion/bond.json", "src/TestCompanion/Info.json",
                    "src/TestCompanion/blueprint-ids.json", "src/TestCompanion/blueprint-ids.released.json"):
            dest = root / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(de.PROJECT.parents[1] / rel, dest)
        subprocess.run(["dotnet", "build", "-c", "Release", "-v:q"], cwd=project, check=True)
        self.assertTrue((project / "bin/Release/net48/PathfinderTestCompanion.dll").is_file())
        generated = project / "obj/Release/net48/DialogBlueprints.g.cs"
        self.assertIn("How long?", generated.read_text(encoding="utf8"))

    def test_external_change(self):
        self.editor.texts["en"].insert("end", " Changed")
        external = self.path.read_bytes() + b"\n"
        self.path.write_bytes(external)
        self.editor.save()
        self.assertIn("извне", self.editor.status["text"])
        self.assertEqual(external, self.path.read_bytes())


if __name__ == "__main__":
    unittest.main(argv=[a for a in sys.argv if a != "--build"])

"""Exercise a second project against the installed WotR index and clean release builds."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/Metadata"))
import companion_build as builder
import companion_project as projects
import companion_studio as studio
import companion_package as package
import companion_stock as stock


class BuildTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = projects.create(self.root / "Спутник", "RidgeGuide")
        self.spec = self.path.parent / "character.json"
        self.base = json.loads(self.spec.read_text(encoding="utf-8"))
        self.out = self.root / "builds"

    def test_portrait_copy_and_damage(self):
        copy = projects.create(self.root / "Portrait", copy_from=ROOT / "recipes/lantern/LanternWarden.companion.json")
        data = json.loads(copy.read_bytes())
        self.assertTrue((copy.parent / data["portraitSource"]).is_file())
        assets = json.loads((copy.parent / data["assets"]).read_bytes())
        for model in assets["models"].values():
            self.assertTrue((copy.parent / model["source"]).is_file())
        story_path = copy.parent / "story.json"
        story = json.loads(story_path.read_bytes())
        (copy.parent / "pin.png").write_bytes((copy.parent / "art/models/Bronze.png").read_bytes())
        story["events"]["WhiteStone"]["marker"]["icon"] = "pin.png"
        story_path.write_text(json.dumps(story))
        good = builder.build(copy, self.out)["archive"]
        files = package.unpack(good)["files"]
        self.assertIn("Bundles/lanternwarden.models", files)
        self.assertIn("Bundles/lanternwardenroom.scenes", files)
        self.assertFalse(any(name.endswith((".obj", ".fbx", ".glb", ".py", ".mtl")) for name in files))
        self.assertIn("MapIcons/pin-WhiteStone.png", files)
        for suffix in ("lanternwarden.models", "lanternwardenroom.scenes", "pin-WhiteStone.png"):
            with ZipFile(good) as src, ZipFile(self.root / "missing.zip", "w") as z:
                for name in src.namelist():
                    if not name.endswith(suffix):
                        z.writestr(name, src.read(name))
            with self.assertRaisesRegex(ValueError, suffix):
                package.unpack(self.root / "missing.zip")
        for remove in (True, False):
            broken = self.root / "partial.zip"
            with ZipFile(good) as src, ZipFile(broken, "w") as z:
                for name in src.namelist():
                    if name.endswith("/Portraits/Medium.png"):
                        if not remove:
                            z.writestr(name, b"incorrect")
                    else:
                        z.writestr(name, src.read(name))
            with self.assertRaisesRegex(ValueError, "Portraits/Medium.png"):
                package.unpack(broken)
        target = copy.parent / data["portraits"]["Medium"]
        target.write_bytes(target.read_bytes()[:-12])
        with self.assertRaisesRegex(ValueError, "portraits.Medium"):
            projects.read_project(copy)

    def test_reject_inputs(self):
        for section, field, value in [
            ("equipment", "armorGuid", self.base["equipment"]["primaryHandGuid"]),
            ("identity", "portraitGuid", "1" * 32), ("identity", "prefabAssetId", "1" * 32),
            ("classBuild", "archetypeGuid", self.base["classBuild"]["classGuid"]),
            ("classBuild", "skills", ["Stealth", "Acrobatics"]),
            ("classBuild", "levels", 0), ("stats", "charisma", True),
            ("stats", "levelsStat", "Str"), ("meeting", "position", [True, 1, 2]),
        ]:
            with self.subTest(field=field):
                self.spec.write_text(json.dumps({**self.base, section: {**self.base[section], field: value}}))
                with self.assertRaisesRegex(ValueError, field):
                    projects.read_project(self.path, index=builder.INDEX)
        self.spec.write_text(json.dumps(self.base))
        manifest = json.loads(self.path.read_bytes())
        manifest["portraits"] = {k: k + ".png" for k in ["Small", "Medium", "Fulllength"]}
        self.path.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "portraits.Small"):
            projects.read_project(self.path)

    def test_window_build(self):
        self.enterContext(patch("ui_language.get_locale", return_value="ru"))
        root = studio.tk.Tk()
        root.withdraw()
        editor = studio.Studio(root)
        try:
            editor.load(self.path)
            root.update()
            editor.preview()
            self.assertIn("Проверено", editor.status.get())
            def wait():
                if editor.cancel:
                    root.after(50, wait)
                else:
                    root.quit()
            with patch.object(studio.filedialog, "askdirectory", return_value=str(self.out)), \
                    patch.object(studio.messagebox, "showerror"):
                editor.build()
                root.after(1, wait)
                root.mainloop()
                self.assertIn("Архив для UMM", editor.status.get())
                first = list(self.out.rglob("*.zip"))
                self.assertEqual(len(first), 1)
                self.spec.write_text(json.dumps({**self.base, "version": "0.2.0"}))
                editor.build()
                editor.cancel.set()
                root.after(1, wait)
                root.mainloop()
                self.assertIn("отменена", editor.status.get())
                self.assertEqual(first, list(self.out.rglob("*.zip")))
                editor.build()
                editor.close()
                root.mainloop()
                self.assertEqual(first, list(self.out.rglob("*.zip")))
        finally:
            if not editor.closing:
                root.destroy()

    def test_stock_and_bad_archive(self):
        path = builder.REPO / "recipes/lantern/stock/SeelahLantern.json"
        data, name = stock.validate(path)
        self.assertEqual("Seelah_Companion", name)
        data["changes"]["voiceGuid"] = data["targetGuid"]
        copy = self.root / "invalid.json"
        copy.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "voiceGuid"):
            stock.validate(copy)
        for name in ("CON", "nul", "CoM3"):
            with self.assertRaisesRegex(ValueError, "Windows device"):
                projects.create(self.root / "Invalid", name)
        archive = self.root / "bad.zip"
        with ZipFile(archive, "w") as z:
            for f in ("Bad/Info.json", "Bad/Bad.dll", "Bad/../outside.txt"):
                z.writestr(f, b"{}")
        with self.assertRaisesRegex(ValueError, "Unsupported package entry"):
            package.unpack(archive)

    def test_stable_rebuild(self):
        original = projects.read_project(self.path)
        first = builder.build(self.path, self.out)
        copy = projects.create(self.root / "Другое место", copy_from=self.path)
        second = builder.build(copy, self.out)
        self.assertEqual(first, second)
        with ZipFile(first["archive"]) as archive:
            self.assertEqual(sorted(archive.namelist()), ["RidgeGuide/Compatibility.json", "RidgeGuide/INSTALL.txt",
                                                         "RidgeGuide/Info.json", "RidgeGuide/RidgeGuide.dll"])
            dll = archive.read("RidgeGuide/RidgeGuide.dll")
            for token in ["-pfkit", "-pfprofile", "PathfinderBridge", "LanternWarden"]:
                self.assertNotIn(token.encode("utf-16-le"), dll)
                self.assertNotIn(token.encode(), dll)
        self.base["version"] = "0.1.1"
        self.base["identity"]["name"]["ru"] = "Проводник"
        self.spec.write_text(json.dumps(self.base))
        updated = builder.build(self.path, self.out)
        self.assertNotEqual(first["sha256"], updated["sha256"])
        self.assertEqual(original["guids"], projects.read_project(self.path)["guids"])
        game = self.root / "Sandbox"
        (game / "Mods").mkdir(parents=True)
        old, new = Path(first["archive"]), Path(updated["archive"])
        other = game / "Mods/Other/Info.json"
        other.parent.mkdir()
        other.write_text('{/* third party */ "id": "ridgeguide", "version": "1.0.0",}')
        with self.assertRaisesRegex(ValueError, "Conflicting UMM identity"):
            package.apply(game, "install", old)
        self.assertFalse((game / "Mods/RidgeGuide").exists())
        other.write_text('{"id": "Other", "version": "1.0.0"}')
        layout = package.unpack(old)["layout"]
        shared = other.with_name("Compatibility.json")
        for key, guid, expected in (("Other.", layout["guids"]["Companion"], "GUID collision with Other"),
                                    (layout["prefix"], "a" * 32, "Localization prefix collision with Other")):
            neighbor = dict(schema=1, id="Other", version="1.0.0", prefix=key, guids={"Companion": guid},
                            kinds={"Companion": "character"}, stages={})
            shared.write_text(json.dumps(neighbor))
            with self.assertRaisesRegex(ValueError, expected) as err:
                package.apply(game, "install", old)
            self.assertIn(guid if key == "Other." else key, str(err.exception))
            self.assertFalse((game / "Mods/RidgeGuide").exists())
        shared.unlink()
        target = Path(package.apply(game, "install", old)["path"])
        with self.assertRaises(FileExistsError):
            package.apply(game, "install", new)
        (target / "personal.txt").write_text("preserve")
        with self.assertRaisesRegex(ValueError, "differ"):
            package.apply(game, "update", new, old)
        self.assertEqual("preserve", (target / "personal.txt").read_text())
        (target / "personal.txt").unlink()
        broken = self.root / "lost-id.zip"
        with ZipFile(new) as src, ZipFile(broken, "w") as z:
            for file in src.namelist():
                data = src.read(file)
                if file.endswith("Compatibility.json"):
                    layout = json.loads(data)
                    for section in ("guids", "kinds"):
                        del layout[section]["CampCue"]
                    data = json.dumps(layout)
                z.writestr(file, data)
        with self.assertRaisesRegex(ValueError, "guids.CampCue"):
            package.apply(game, "update", broken, old)
        package.verify_installed(target, package.unpack(old))
        result = package.apply(game, "update", new, old)
        package.verify_installed(target, package.unpack(new))
        self.assertEqual((Path(result["backup"]) / "RidgeGuide.dll").read_bytes(), dll)
        backup = package.apply(game, "remove", new)["backup"]
        self.assertFalse(target.exists())
        self.assertEqual((Path(backup) / "RidgeGuide.dll").read_bytes(), (Path(updated["folder"]) / "RidgeGuide.dll").read_bytes())
        Path(result["backup"]).rename(target)
        package.verify_installed(target, package.unpack(old))
        hook = self.path.parent / "authored/CustomHooks.cs"
        hook.write_text("invalid C#")
        with self.assertRaisesRegex(ValueError, "error CS"):
            builder.build(self.path, self.out)
        self.assertTrue(Path(updated["archive"]).exists())
        self.assertEqual(len(list(self.out.iterdir())), 2)


if __name__ == "__main__":
    unittest.main()

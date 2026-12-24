"""Integration tests. Only mutate disposable copies of the referenced assets."""
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest

from BladeAssets import REFERENCE, check


class BladeTests(unittest.TestCase):
    def test_regressions(self):
        game = Path(os.environ["WOTR_PATH"])
        installed = game / "Mods/SingingBlade"
        managed = game / "Wrath_Data/Managed"
        before = check(installed, managed)
        self.assertTrue(before["ok"], before["errors"])
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in json.loads(REFERENCE.read_text(encoding="utf-8")):
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(installed / name, root / name)
            self.assertEqual(check(root, managed), before)
            self.assertIn("missing dependency: Assembly-CSharp.dll", check(root, root)["errors"])
            stem = "Assets/Models/SingingBladeWeaponA"
            texture = stem + "_Mask.png"
            (root / texture).unlink()
            self.assertTrue(any(texture in e for e in check(root, managed)["errors"]))
            shutil.copyfile(installed / texture, root / texture)
            obj = stem + ".obj"
            original = (root / obj).read_text(encoding="utf-8")
            for change in ("size", "grip"):
                lines = original.splitlines()
                for i, line in enumerate(lines):
                    if line.startswith("v "):
                        x, y, z = map(float, line.split()[1:])
                        if change == "size":
                            lines[i] = f"v {2*x} {2*y} {2*z}"
                        elif abs(y) < .05:
                            lines[i] = f"v {x+.01} {y} {z}"
                (root / obj).write_text("\n".join(lines), encoding="utf-8")
                report = check(root, managed)
                self.assertIn(f"{obj}: {change} changed", report["errors"])
                if change == "grip":
                    self.assertEqual(report["files"][obj]["size"], before["files"][obj]["size"])
            (root / obj).write_text(original + "\nf 1/0/1 2/2/2 3/3/3\n", encoding="utf-8")
            self.assertIn(f"{obj}: invalid vertex/UV/normal index", check(root, managed)["errors"])
        self.assertFalse(root.exists())
        self.assertEqual(check(installed, managed), before)


if __name__ == "__main__":
    unittest.main()

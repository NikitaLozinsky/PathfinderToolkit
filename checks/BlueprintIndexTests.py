"""Offline acceptance for the two blueprint formats. Run with Python 3.13."""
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
import blueprints as bp


class IndexTests(unittest.TestCase):
    def test_deleted_target_after_cancel(self):
        with TemporaryDirectory() as temp:
            root = Path(temp) / "blueprints"
            root.mkdir()
            a, b = "1" * 32, "2" * 32
            for guid, target in [(a, "!bp_" + b), (b, None)]:
                (root / (guid + ".jbp")).write_text(json.dumps({"AssetId": guid,
                    "Data": {"$type": "demo, BlueprintBuff", "Target": target}}))
            with patch.dict(os.environ, WOTR_BLUEPRINTS=temp), patch.object(bp, "CACHE", Path(temp) / "cache"):
                revision = bp.build("WOTR")["revision"]
                (root / (b + ".jbp")).unlink()
                calls = 0

                def cancel():
                    nonlocal calls
                    calls += 1
                    return calls == 3  # After both scans, before replacing the snapshot.

                with self.assertRaises(KeyboardInterrupt):
                    bp.build("WOTR", cancel)
                self.assertEqual(bp.status("WOTR")["revision"], revision)
                self.assertEqual(bp.query("WOTR", "refs", a)["items"][0]["state"], "resolved")
                self.assertEqual(bp.status("WOTR", True)["state"], "stale")
                self.assertNotEqual(bp.build("WOTR")["revision"], revision)
                self.assertEqual(bp.query("WOTR", "refs", a)["items"][0]["state"], "missing")

    def test_graph(self):
        with TemporaryDirectory() as directory:
            base = Path(directory)
            root = base / "blueprints"
            root.mkdir()
            a, b, c, d, missing = [str(n) * 32 for n in range(1, 6)]
            for key, targets in [(a, [b, c]), (b, [d]), (c, [d]), (d, [a, missing])]:
                data = {"$type": "demo, BlueprintBuff", "Links": ["!bp_" + t for t in targets],
                        "Bare": missing, "Text": "prefix !bp_" + a, "AssetId": a}
                (root / (key[0] + ".jbp")).write_text(json.dumps({"AssetId": key, "Data": data}))
            with patch.dict(os.environ, WOTR_BLUEPRINTS=directory), patch.object(bp, "CACHE", base / "cache"):
                bp.build("WOTR")
                filtered = bp.query("WOTR", "search", "Buff", kind="BlueprintBuff", limit=1)
                self.assertEqual(len(filtered["items"]), 1)
                self.assertEqual(bp.query("WOTR", "search", a, kind="BlueprintAbility")["items"], [])
                with self.assertRaisesRegex(ValueError, "cursor"):
                    bp.query("WOTR", "search", "Buff", cursor=filtered["next_cursor"])
                graph = bp.query("WOTR", "refs", a, depth=5)
                self.assertEqual(len(graph["items"]), 6)
                self.assertFalse(graph["truncated"])
                self.assertEqual([r["source"] for r in graph["items"] if r["target"] == d], [b, c])
                self.assertEqual(graph["items"][-1]["state"], "missing")
                self.assertEqual(graph["items"][1]["field"], "Data.Links[1]")
                self.assertEqual(bp.query("WOTR", "refs", a, candidates=True)["items"][0]["state"], "unconfirmed")
                self.assertEqual(bp.query("WOTR", "get", missing)["items"], [])
                self.assertTrue(bp.query("WOTR", "refs", a)["truncated"])
                page = bp.query("WOTR", "refs", a, depth=5, limit=2)
                rows = page["items"]
                while page["next_cursor"]:
                    page = bp.query("WOTR", "refs", a, depth=5, limit=2, cursor=page["next_cursor"])
                    rows.extend(page["items"])
                self.assertEqual(rows, graph["items"])
                page = bp.query("WOTR", "search", "buff", limit=2)
                cursor = page["next_cursor"]
                second = bp.query("WOTR", "search", "buff", cursor=cursor)
                self.assertEqual([r["guid"] for r in page["items"] + second["items"]], [a, b, c, d])
                (root / "1.jbp").unlink()
                bp.build("WOTR")
                with self.assertRaisesRegex(ValueError, "stale"):
                    bp.query("WOTR", "search", "buff", cursor=cursor)

    def test_snapshots(self):
        with TemporaryDirectory() as directory:
            base = Path(directory) / "test dumps"
            km, wotr = base / "KM", base / "WOTR"
            with patch.dict(os.environ, KM_BLUEPRINTS=str(km), WOTR_BLUEPRINTS=str(wotr)), \
                    patch.object(bp, "CACHE", base / "cache"):
                self.exercise(km, wotr)

    def exercise(self, km, wotr):
        fixtures = json.loads((ROOT / "checks/fixtures/blueprints.json").read_bytes())
        for item in fixtures:
            root = km if item["game"] == "KM" else wotr / "blueprints"
            path = root / item["path"]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(item["document"]))
        (wotr / "Sample.jbp").write_text("bad")
        broken = km / "broken.json"
        broken.write_text("{")
        external = km.parent / "external"
        external.mkdir()
        (external / "ignored.json").write_text("{}")
        junction = km / "linked"
        subprocess.run(["cmd", "/c", "mklink", "/J", str(junction), str(external)],
                       check=True, capture_output=True)
        try:
            first = bp.build("KM")
            self.assertEqual(first["counts"], dict(found=5, parsed=3, damaged=1,
                                                  unsupported=1, skipped_links=1))
            self.assertTrue(first["partial"])
            self.assertEqual(first["ambiguous_guids"], 1)
            self.assertEqual(len(bp.query("KM", "get", "2"*32)["items"]), 2)
            self.assertTrue(bp.query("KM", "search", "absent")["partial"])
            self.assertEqual(bp.query("KM", "refs", "1"*32)["items"][0]["state"], "ambiguous")
            self.assertEqual(len(bp.query("KM", "refs", "1"*32)["items"]), 1)
            self.assertEqual(bp.query("KM", "refs", "2"*32, direction="in")["items"][0]["field"], "Buff")
            self.assertEqual(len(bp.query("KM", "search", "subtitle")["items"]), 1)
            self.assertFalse(first["localization"])
            loc = wotr / "graphify-out/localization.sqlite"
            loc.parent.mkdir()
            with closing(sqlite3.connect(loc)) as db:
                db.execute("create table translations(key text primary key, ru text, en text)")
                db.execute("insert into translations values('demo','Пример','Example')")
                db.commit()
            other = bp.build("WOTR")
            self.assertEqual(other["counts"]["parsed"], 2)
            self.assertEqual(len(bp.query("WOTR", "search", "ПРИМЕР")["items"]), 1)
            self.assertFalse(other["partial"])
            self.assertNotEqual(first["revision"], other["revision"])
            with closing(sqlite3.connect(bp.CACHE / "KM.sqlite")) as db:
                self.assertEqual(db.execute("select name from objects where guid=?", ("1"*32,)).fetchone(),
                                 ("Sample.v2",))
                self.assertEqual(db.execute("select key,embedded from strings").fetchone(),
                                 ("demo", "Title: subtitle"))
                self.assertEqual(db.execute("select count(*) from objects where guid=?", ("2"*32,)).fetchone(), (2,))
            with closing(sqlite3.connect(bp.CACHE / "WOTR.sqlite")) as db:
                self.assertEqual(db.execute("select name from objects where guid=?", ("1"*32,)).fetchone(),
                                 ("Sample",))
                self.assertEqual(db.execute("select key,ru,en from strings").fetchone(),
                                 ("demo", "Пример", "Example"))
            original = (bp.CACHE / "KM.sqlite").read_bytes()
            next(km.glob("Duplicate.*")).unlink()
            self.assertEqual(bp.status("KM", True)["state"], "stale")
            calls = 0

            def stop():
                nonlocal calls
                calls += 1
                return calls == 2

            with self.assertRaises(KeyboardInterrupt):
                bp.build("KM", stop)
            self.assertEqual((bp.CACHE / "KM.sqlite").read_bytes(), original)
            self.assertEqual(bp.status("KM", True)["state"], "stale")
            self.assertFalse(any(p.is_dir() for p in bp.CACHE.iterdir()))
            calls = 0

            def change():
                nonlocal calls
                calls += 1
                if calls == 5:
                    broken.write_text("[]")
                return False

            with self.assertRaisesRegex(ValueError, "changed"):
                bp.build("KM", change)
            self.assertEqual((bp.CACHE / "KM.sqlite").read_bytes(), original)
            updated = bp.build("KM")
            self.assertEqual(updated["ambiguous_guids"], 0)
            self.assertEqual(updated["counts"]["parsed"], 2)
            self.assertEqual(bp.status("KM", True)["state"], "current")
            self.assertEqual(bp.status("WOTR", True)["revision"], other["revision"])
            loc.unlink()
            self.assertEqual(bp.status("WOTR", True)["state"], "stale")
            with patch.object(bp, "FORMAT", bp.FORMAT + 1):
                self.assertEqual(bp.status("KM")["state"], "incompatible")
        finally:
            junction.rmdir()


if __name__ == "__main__":
    unittest.main()

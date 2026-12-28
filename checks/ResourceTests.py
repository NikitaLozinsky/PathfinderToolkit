"""Local metadata regression tests. No game installation required."""
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/Metadata"))
import resources as res


class ResourceTests(unittest.TestCase):
    def test_resume_and_failed_rebuild(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            src, dest = root/"source.db", root/"KM.sqlite"
            guid = "a"*32
            db = sqlite3.connect(src)
            db.executescript("create table metadata(value); create table objects(id,guid,name,kind,path);")
            db.execute("insert into metadata values(?)", (json.dumps(dict(game="KM",revision="test")),))
            for i in (1,2):
                path = f"{i}.json"
                db.execute("insert into objects values(?,?,?,?,?)", (i,str(i)*32,f"Unit{i}","BlueprintUnit",path))
                (root/path).write_text(json.dumps(dict(Prefab=f"Resource:{guid}:Test",
                    m_WeaponModel={"$type":"UnityEngine.GameObject, UnityEngine","name":"Blade"})))
                name = "resource_"+("a" if i==1 else "b")*32
                (root/name).write_bytes(b"UnityFS\0")
                (root/(name+".manifest")).write_text(f"Assets:\n- Assets/{i}/Blade.prefab\nDependencies: []\n")
            db.commit()
            db.close()
            args = ("KM",src,root,root,dest)
            def interrupt(_):
                raise KeyboardInterrupt
            with self.assertRaises(KeyboardInterrupt):
                res.build(*args,batch=1,checkpoint=interrupt)
            self.assertFalse(dest.exists())
            self.assertEqual(res.build(*args)["resumedAfter"],1)
            self.assertEqual(len(res.query("KM",dest,"resource",guid)["results"]),2)
            hits = res.query("KM",dest,"object","Unit1")["results"]
            self.assertEqual(sum(x["resolution"]=="name_candidate" for x in hits),2)
            self.assertEqual(len(res.query("KM",dest,"resource","Blade",package=name)["results"]),2)
            previous = dest.read_bytes()
            (root/name).write_bytes(b"broken")
            result = res.build(*args)
            self.assertTrue(result["partial"])
            self.assertEqual(dest.read_bytes(),previous)
            partial = res.query("KM",root/result["catalog"],"resource",guid)
            self.assertEqual(partial["issues"][0]["path"],name)
            self.assertEqual(len(partial["results"]),2)
            (root/name).unlink()
            self.assertTrue(res.build(*args)["partial"])

    def test_distinct_reference_keys(self):
        guid = "a"*32
        refs = list(res.references({"a":{"guid":guid,"fileid":1},"b":{"guid":guid,"fileid":2},
                                   "Prefab":{"AssetId":guid},"ResourceAssetIds":[guid,guid]}))
        self.assertEqual(len(refs),5)
        self.assertEqual(len({r[1:] for r in refs}),3)


if __name__ == "__main__":
    unittest.main()

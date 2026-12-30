"""Isolated mod check acceptance, no installed game or editor needed."""
from argparse import Namespace
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/Metadata"))
import modcheck as mc


def write(path, obj):
    path.write_text(json.dumps(obj), encoding="utf8")


class ModTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, WOTR_BLUEPRINTS=str(root)))
        self.enterContext(patch.object(mc.bp, "CACHE", root / "cache"))
        self.enterContext(patch.object(mc.api, "managed", return_value=root))
        self.enterContext(patch.object(mc.api, "database", return_value=root / "api.sqlite"))
        self.project, self.package = root / "project", root / "package"
        for path in (self.project, self.package, root / "blueprints", root / "graphify-out"):
            path.mkdir()
        self.info = dict(Id="demo", Version="1.0", AssemblyName="demo.dll", Requirements=["base-mod-1.2"])
        for path in (self.project, self.package):
            write(path / "Info.json", self.info)
        (self.package / "demo.dll").touch()
        self.dep = root / "dep.json"
        write(self.dep, dict(Id="base-mod", Version="1.2.0"))
        self.args = Namespace(project=self.project, package=self.package, game="WOTR", dependency=[self.dep],
                              verify=True, modify=[], locale=[], runtime=[], previous=None)
        self.a, self.b, self.c = "1"*32, "2"*32, "3"*32
        self.doc = {"AssetId": self.b, "Data": {"$type": "demo, Buff", "Links": ["!bp_" + self.a],
                                               "Title": {"m_Key": "key"}}}
        self.asset = self.package / "item.jbp"
        write(root / "blueprints/base.jbp", dict(self.doc, AssetId=self.a))
        with closing(sqlite3.connect(root / "graphify-out/localization.sqlite")) as db:
            db.execute("create table translations(key,ru,en)")
            db.execute("insert into translations values('key','text','text')")
            db.commit()
        mc.bp.build("WOTR")
        (root / "Assembly-CSharp.dll").touch()
        with closing(sqlite3.connect(root / "api.sqlite")) as db:
            db.executescript("""pragma user_version=1;
                create table snapshot(game); insert into snapshot values('WOTR');
                create table assemblies(assembly,file,sha256);
                create table members(assembly,owner,name,data);""")
            db.execute("insert into assemblies values('Assembly-CSharp','Assembly-CSharp.dll',?)",
                       (hashlib.sha256(b'').hexdigest(),))
            db.execute("insert into members values('Assembly-CSharp','Buff','Add',?)",
                       (json.dumps(dict(signature="void Buff::Add(int)")),))
            db.commit()
        self.ref = dict(assembly="Assembly-CSharp", owner="Buff", name="Add",
                        signature="void Buff::Add(int)", token="0A000001")

    def verify(self, *expected):
        write(self.asset, self.doc)
        report = dict(issues=[])
        with patch.object(mc.subprocess, "check_output", return_value=json.dumps([self.ref])):
            mc.check(self.args, report)
        self.assertEqual([(i["code"], Path(i["path"]).name, i["field"], i["severity"])
                          for i in report["issues"]], list(expected))

    def test_clean(self):
        self.verify()

    def test_closed_property_requires_the_exact_parameter(self):
        self.ref.update(owner="Property`1<Sprite>", name="set_Value",
                        signature="void Property`1<Sprite>::set_Value(Sprite)")
        with closing(sqlite3.connect(mc.api.database("WOTR"))) as db:
            self.assertFalse(mc.member_matches(db, "Assembly-CSharp", self.ref))
            db.execute("create table types(assembly,owner,data)")
            db.execute("insert into types values('Assembly-CSharp','Property`1',?)",
                       (json.dumps(dict(generics=[dict(name="T")])),))
            db.execute("insert into members values('Assembly-CSharp','Property`1','set_Value',?)",
                       (json.dumps(dict(signature="void Property`1::set_Value(T)")),))
            self.assertTrue(mc.member_matches(db, "Assembly-CSharp", self.ref))
            self.ref["signature"] = "void Property`1<Sprite>::set_Value(Texture)"
            self.assertFalse(mc.member_matches(db, "Assembly-CSharp", self.ref))

    def test_creation_vs_change(self):
        self.doc["AssetId"] = self.a
        self.verify(("GUID_DUPLICATE", "item.jbp", "AssetId", "error"))
        self.args.modify = ["item.jbp"]
        self.verify()

    def test_target(self):
        self.doc["Data"]["Links"] = ["!bp_" + self.c]
        self.verify(("TARGET_MISSING", "item.jbp", "Data.Links[0]", "error"))
        self.args.runtime = [self.c]
        self.verify(("RUNTIME_TARGET", "item.jbp", "Data.Links[0]", "review"))

    def test_locale(self):
        self.doc["Data"]["Title"]["m_Key"] = "missing"
        self.verify(("LOCALE_MISSING", "item.jbp", "Data.Title.m_Key", "error"))

    def test_api(self):
        self.ref["signature"] = "void Buff::Add(float)"
        self.verify(("API_SIGNATURE", "demo.dll", self.ref["token"], "error"))

    def test_dependency(self):
        write(self.dep, dict(Id="base-mod", Version="1.1"))
        self.verify(("DEPENDENCY_VERSION", "Info.json", "Requirements[0]", "error"))

    def test_partial(self):
        with closing(sqlite3.connect(mc.bp.CACHE / "WOTR.sqlite")) as db:
            db.execute("delete from objects")
            db.commit()
        self.verify(("INDEX_INCOMPLETE", "WOTR.sqlite", "metadata.counts", "review"),
                    ("TARGET_UNKNOWN", "item.jbp", "Data.Links[0]", "review"))

    def test_missing_package_asset(self):
        folder = self.project / "Blueprints"
        folder.mkdir()
        write(folder / "lost.jbp", self.doc)
        self.verify(("PACKAGE_ASSET_MISSING", "lost.jbp", "path", "error"))

    def test_wrong_api_snapshot(self):
        (self.project.parent / "Assembly-CSharp.dll").write_bytes(b"changed")
        self.verify(("API_INDEX_INCOMPLETE", "api.sqlite", "assemblies", "review"))

    def test_kingmaker_objects(self):
        self.args.game = "KM"
        folder = self.package / "Blueprints"
        folder.mkdir()
        write(folder / f"Buff.{self.b}.json",
              {"$type": "Buff, Assembly", "Links": ["Blueprint:" + self.c + ":Buff"]})
        issues = []
        with closing(sqlite3.connect(mc.bp.CACHE / "WOTR.sqlite")) as db:
            mc.check_objects(self.args, db, self.info, False, True,
                             lambda code, path, field, *args: issues.append((code, field)))
        self.assertEqual(issues, [("TARGET_MISSING", "Links[0]")])

    def test_registry(self):
        registry = dict(schema=1, owner="demo", objects=[dict(key="item", guid=self.b, retired=False)])
        write(self.project / "blueprint-ids.json", registry)
        registry["objects"][0]["guid"] = self.c
        write(self.project / "blueprint-ids.released.json", registry)
        self.verify(("RELEASED_CHANGED", "blueprint-ids.json", "objects[0].guid", "error"))

    def test_harmony_and_access_tools_targets(self):
        with closing(sqlite3.connect(self.project.parent / "api.sqlite")) as db:
            db.executescript("""
                create table types(assembly,owner,name,data);
                drop table members;
                create table members(assembly,owner,kind,name,signature,data);
            """)
            db.execute("insert into types values('Assembly-CSharp','BaseView','BaseView',?)",
                       (json.dumps(dict(parentType="System.Object", parentAssembly="mscorlib")),))
            db.execute("insert into types values('Assembly-CSharp','DerivedView','DerivedView',?)",
                       (json.dumps(dict(parentType="BaseView", parentAssembly="Assembly-CSharp")),))
            db.execute("insert into members values('Assembly-CSharp','Buff','methods','Add','void Buff::Add(int)',?)",
                       (json.dumps(dict(signature="void Buff::Add(int)")),))
            db.execute("insert into members values('Assembly-CSharp','BaseView','methods','get_ViewModel','object BaseView::get_ViewModel()',?)",
                       (json.dumps(dict(signature="object BaseView::get_ViewModel()")),))
            db.execute("insert into members values('Assembly-CSharp','DerivedView','fields','m_Visible','bool DerivedView::m_Visible',?)",
                       (json.dumps(dict(signature="bool DerivedView::m_Visible")),))
            db.commit()

        harmony_items = [
            dict(kind="harmony_patch", api="HarmonyPatch", source="P1", targetAssembly="Assembly-CSharp",
                 targetType="DerivedView", memberName="ViewModel", memberKind="getter"),
            dict(kind="access_tools", api="AccessTools.Field", source="P2", targetAssembly="Assembly-CSharp",
                 targetType="DerivedView", memberName="m_Visible", memberKind="field"),
            dict(kind="harmony_patch", api="HarmonyPatch", source="P_BadPatch", targetAssembly="Assembly-CSharp",
                 targetType="DerivedView", memberName="MissingMethod", memberKind="method"),
            dict(kind="access_tools", api="AccessTools.Field", source="P_BadField", targetAssembly="Assembly-CSharp",
                 targetType="DerivedView", memberName="m_GhostField", memberKind="field"),
        ]

        def fake_reader(cmd, *a, **kw):
            if "--harmony-targets" in cmd:
                return json.dumps(harmony_items)
            return json.dumps([self.ref])

        write(self.asset, self.doc)
        report = dict(issues=[])
        with patch.object(mc.subprocess, "check_output", side_effect=fake_reader):
            mc.check(self.args, report)
        self.assertEqual(report["checkedHarmonyTargets"], 4)
        self.assertEqual(
            [(i["code"], i["field"], i["severity"]) for i in report["issues"]],
            [("HARMONY_TARGET_MISSING", "P_BadPatch", "error"),
             ("REFLECTION_TARGET_MISSING", "P_BadField", "error")]
        )


if __name__ == "__main__":
    unittest.main()

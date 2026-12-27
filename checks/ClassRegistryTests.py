"""Offline regression tests for src/Metadata/class_registry.py (card 23.1.1)."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/Metadata"))

import blueprints as bp
import class_registry as cr

G_ROOT = "00000000000000000000000000000001"
G_BASE_1 = "10000000000000000000000000000001"
G_BASE_2 = "10000000000000000000000000000002"
G_PRESTIGE = "20000000000000000000000000000001"
G_MYTHIC = "30000000000000000000000000000001"
G_MONSTER_MYTHIC = "30000000000000000000000000000002"
G_PET = "40000000000000000000000000000001"
G_NPC = "40000000000000000000000000000002"
G_SHADOW = "40000000000000000000000000000003"
G_ARCH_DUP_A = "50000000000000000000000000000001"
G_ARCH_DUP_B = "50000000000000000000000000000002"
G_ARCH_ORPHAN = "50000000000000000000000000000003"


def _write_bp(root, rel, doc):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc), encoding="utf-8")


def _make_bp_db(path, game, revision, objects, strings):
    with closing(sqlite3.connect(path)) as db:
        db.executescript("""
            create table objects(id integer primary key, path text unique, guid text, name text, kind text);
            create table strings(object_id integer, field text, key text, embedded text, ru text, en text);
            create table issues(path text primary key, reason text);
            create table metadata(value text);
            create table links(source integer, field text, target text, confirmed integer);
        """)
        db.execute("insert into metadata values(?)", (json.dumps({"game": game, "format": bp.FORMAT, "revision": revision}),))
        id_by_guid = {}
        for rel, guid, name, kind in objects:
            oid = db.execute("insert into objects(path,guid,name,kind) values(?,?,?,?)", (rel, guid, name, kind)).lastrowid
            id_by_guid[guid] = oid
        for guid, field, key, emb, ru, en in strings:
            db.execute("insert into strings values(?,?,?,?,?,?)", (id_by_guid[guid], field, key, emb, ru, en))
        db.commit()


class ClassRegistryTests(unittest.TestCase):
    def _build_wotr_fixture(self, tmp, include_root=True):
        root = Path(tmp) / "bp"
        db_path = Path(tmp) / "WOTR.sqlite"

        objects = []
        strings = []
        if include_root:
            _write_bp(root, "Root/BlueprintRoot.jbp", {
                "AssetId": G_ROOT,
                "Data": {
                    "$type": "BlueprintRoot",
                    "Progression": {
                        "m_CharacterClasses": [f"!bp_{G_BASE_1}", f"!bp_{G_BASE_2}", f"!bp_{G_PRESTIGE}"],
                        "m_CharacterMythics": [f"!bp_{G_MYTHIC}"],
                        "m_PetClasses": [f"!bp_{G_PET}"],
                    },
                },
            })
            objects.append(("Root/BlueprintRoot.jbp", G_ROOT, "BlueprintRoot", "BlueprintRoot"))

        defs = [
            ("Classes/Hunter.jbp", G_BASE_1, "HunterClass", "BlueprintCharacterClass",
             {"HitDie": "D8", "SkillPoints": 6, "m_Archetypes": [f"!bp_{G_ARCH_DUP_A}"]}, False, "Охотник", "Hunter"),
            ("Classes/Paladin.jbp", G_BASE_2, "PaladinClass", "BlueprintCharacterClass",
             {"HitDie": "D10", "SkillPoints": 2, "m_Archetypes": [f"!bp_{G_ARCH_DUP_B}"]}, False, "Паладин", "Paladin"),
            ("Classes/Duelist.jbp", G_PRESTIGE, "DuelistClass", "BlueprintCharacterClass",
             {"PrestigeClass": True, "HitDie": "D10", "SkillPoints": 4, "m_Archetypes": []}, False, "Дуэлянт", "Duelist"),
            ("Classes/Angel.jbp", G_MYTHIC, "AngelMythicClass", "BlueprintCharacterClass",
             {"IsMythic": True, "HitDie": "D12", "SkillPoints": 0, "m_Archetypes": []}, False, "Ангел", "Angel"),
            ("Classes/MonsterMythic.jbp", G_MONSTER_MYTHIC, "MonsterMythicClass", "BlueprintCharacterClass",
             {"IsMythic": True, "HitDie": "D12", "SkillPoints": 0, "m_Archetypes": []}, False, "Мифическое", "Mythic"),
            ("Classes/Animal.jbp", G_PET, "AnimalClass", "BlueprintCharacterClass",
             {"HideIfRestricted": True, "HitDie": "D8", "m_Archetypes": []}, False, "Животное", "Animal"),
            ("Classes/Aberration.jbp", G_NPC, "AberrationClass", "BlueprintCharacterClass",
             {"HitDie": "D8", "m_Archetypes": []}, False, "Аберрация", "Aberration"),
            ("Classes/OldClass.jbp", G_SHADOW, "OldShadowClass", "BlueprintCharacterClass",
             {"HitDie": "D6", "m_Archetypes": []}, True, "Старый", "Old"),
            ("Classes/Hunter/DivineHunter.jbp", G_ARCH_DUP_A, "DivineHunterArchetype", "BlueprintArchetype",
             {"AddFeatures": [{}], "RemoveFeatures": [{}]}, False, "Божественный охотник", "Divine Hunter"),
            ("Classes/Paladin/DivineHunter.jbp", G_ARCH_DUP_B, "DivineHunterArchetype", "BlueprintArchetype",
             {"AddFeatures": [{}], "RemoveFeatures": []}, False, "Божественный охотник", "Divine Hunter"),
            ("Classes/Orphan.jbp", G_ARCH_ORPHAN, "OrphanArchetype", "BlueprintArchetype",
             {"AddFeatures": [], "RemoveFeatures": []}, False, "Сирота", "Orphan"),
        ]

        for rel, guid, name, kind, data, shadow, ru, en in defs:
            _write_bp(root, rel, {"AssetId": guid, "Data": {"$type": kind, **data}, "Meta": {"ShadowDeleted": shadow}})
            objects.append((rel, guid, name, kind))
            strings.append((guid, "LocalizedName", f"k_{guid}", "", ru, en))

        _make_bp_db(db_path, "WOTR", "rev-wotr-test", objects, strings)
        return db_path, root

    def test_categories_duplicate_names_and_uncertain_archetype(self):
        with TemporaryDirectory() as tmp:
            db_path, bp_root = self._build_wotr_fixture(tmp, include_root=True)
            reg = cr.build_registry("WOTR", bp_db_path=db_path, bp_root_dir=bp_root, api_db_path=Path(tmp) / "missing.sqlite")

            self.assertEqual(reg["summary"]["totalClasses"], 8)
            self.assertEqual(reg["summary"]["classesByCategory"], {
                "base": 2, "prestige": 1, "mythic": 1, "service": 4, "uncertain": 0,
            })
            self.assertEqual(reg["summary"]["totalArchetypes"], 3)
            self.assertEqual(reg["summary"]["archetypesByCategory"], {
                "base": 2, "prestige": 0, "mythic": 0, "service": 0, "uncertain": 1,
            })

            by_guid = {c["guid"]: c for c in reg["classes"]}
            self.assertEqual(by_guid[G_BASE_1]["category"], "base")
            self.assertEqual(by_guid[G_PRESTIGE]["category"], "prestige")
            self.assertEqual(by_guid[G_MYTHIC]["category"], "mythic")
            self.assertEqual(by_guid[G_MONSTER_MYTHIC]["category"], "service")
            self.assertEqual(by_guid[G_MONSTER_MYTHIC]["subtype"], "monster_mythic")
            self.assertEqual(by_guid[G_PET]["subtype"], "pet")
            self.assertEqual(by_guid[G_NPC]["subtype"], "npc_or_monster")
            self.assertEqual(by_guid[G_SHADOW]["subtype"], "shadow_deleted")

            # Duplicate archetype names must NOT be merged
            dups = cr.find_entries(reg, "DivineHunterArchetype")
            self.assertEqual(len(dups), 2)
            self.assertEqual({d["guid"] for d in dups}, {G_ARCH_DUP_A, G_ARCH_DUP_B})
            self.assertEqual({tuple(d["parentClassNames"]) for d in dups}, {("HunterClass",), ("PaladinClass",)})
            self.assertEqual(reg["summary"]["duplicateArchetypeNames"], 1)
            self.assertEqual(reg["nameCollisions"]["archetypeNames"][0]["name"], "DivineHunterArchetype")

            # Orphan archetype must be marked uncertain with explicit reason
            arch_by_guid = {a["guid"]: a for a in reg["archetypes"]}
            self.assertEqual(arch_by_guid[G_ARCH_ORPHAN]["category"], "uncertain")
            self.assertEqual(arch_by_guid[G_ARCH_ORPHAN]["uncertaintyReason"], "unlinked_archetype")

            # Every candidate has either a known category or an uncertaintyReason
            for item in reg["classes"] + reg["archetypes"]:
                if item["category"] == "uncertain":
                    self.assertTrue(item["uncertaintyReason"])
                else:
                    self.assertIn(item["category"], ("base", "prestige", "mythic", "service"))

    def test_missing_blueprint_root_marks_classes_uncertain(self):
        with TemporaryDirectory() as tmp:
            db_path, bp_root = self._build_wotr_fixture(tmp, include_root=False)
            reg = cr.build_registry("WOTR", bp_db_path=db_path, bp_root_dir=bp_root, api_db_path=Path(tmp) / "missing.sqlite")

            self.assertFalse(reg["scope"]["blueprintRootFound"])
            # 7 non-shadow classes become uncertain, 1 shadow_deleted stays service
            self.assertEqual(reg["summary"]["classesByCategory"]["uncertain"], 7)
            self.assertEqual(reg["summary"]["classesByCategory"]["service"], 1)
            for c in reg["classes"]:
                if c["category"] == "uncertain":
                    self.assertEqual(c["uncertaintyReason"], "missing_blueprint_root")

    def test_kingmaker_format_and_cli_roundtrip(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "km_bp"
            db_path = Path(tmp) / "KM.sqlite"
            out_path = Path(tmp) / "KM-registry.json"

            _write_bp(root, "BlueprintRoot.json", {
                "m_AssetGuid": G_ROOT,
                "$type": "Kingmaker.Blueprints.Root.BlueprintRoot, Assembly-CSharp",
                "Progression": {
                    "CharacterClasses": [
                        f"Blueprint:{G_BASE_1}:FighterClass",
                        f"Blueprint:{G_PRESTIGE}:SwordlordClass",
                    ],
                    "AnimalCompanion": f"Blueprint:{G_PET}:AnimalClass",
                },
            })
            _write_bp(root, "Fighter.json", {
                "m_AssetGuid": G_BASE_1,
                "$type": "Kingmaker.Blueprints.Classes.BlueprintCharacterClass, Assembly-CSharp",
                "HitDie": "D10",
                "SkillPoints": 2,
                "Archetypes": [f"Blueprint:{G_ARCH_DUP_A}:AldoriDefenderArchetype"],
            })
            _write_bp(root, "Swordlord.json", {
                "m_AssetGuid": G_PRESTIGE,
                "$type": "Kingmaker.Blueprints.Classes.BlueprintCharacterClass, Assembly-CSharp",
                "PrestigeClass": True,
                "HitDie": "D10",
                "SkillPoints": 2,
                "Archetypes": [],
            })
            _write_bp(root, "Animal.json", {
                "m_AssetGuid": G_PET,
                "$type": "Kingmaker.Blueprints.Classes.BlueprintCharacterClass, Assembly-CSharp",
                "HideIfRestricted": True,
                "HitDie": "D8",
                "Archetypes": [],
            })
            _write_bp(root, "AldoriDefender.json", {
                "m_AssetGuid": G_ARCH_DUP_A,
                "$type": "Kingmaker.Blueprints.Classes.BlueprintArchetype, Assembly-CSharp",
                "AddFeatures": [{}],
                "RemoveFeatures": [],
            })

            _make_bp_db(
                db_path,
                "KM",
                "rev-km-test",
                [
                    ("BlueprintRoot.json", G_ROOT, "BlueprintRoot", "Kingmaker.Blueprints.Root.BlueprintRoot"),
                    ("Fighter.json", G_BASE_1, "FighterClass", "Kingmaker.Blueprints.Classes.BlueprintCharacterClass"),
                    ("Swordlord.json", G_PRESTIGE, "SwordlordClass", "Kingmaker.Blueprints.Classes.BlueprintCharacterClass"),
                    ("Animal.json", G_PET, "AnimalClass", "Kingmaker.Blueprints.Classes.BlueprintCharacterClass"),
                    ("AldoriDefender.json", G_ARCH_DUP_A, "AldoriDefenderArchetype", "Kingmaker.Blueprints.Classes.BlueprintArchetype"),
                ],
                [
                    (G_BASE_1, "LocalizedName", "k1", "Fighter", "Воин", "Fighter"),
                    (G_PRESTIGE, "LocalizedName", "k2", "Aldori Swordlord", "Владыка мечей Алдори", "Aldori Swordlord"),
                    (G_PET, "LocalizedName", "k3", "Animal", "Животное", "Animal"),
                    (G_ARCH_DUP_A, "LocalizedName", "k4", "Aldori Defender", "Защитник Алдори", "Aldori Defender"),
                ],
            )

            r_build = subprocess.run(
                [sys.executable, "-B", str(ROOT / "src/Metadata/class_registry.py"),
                 "build", "KM", "--bp-db", str(db_path), "--bp-root", str(root),
                 "--api-db", str(Path(tmp) / "no-api.sqlite"), "--output", str(out_path)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(r_build.returncode, 0, r_build.stderr)
            self.assertTrue(out_path.is_file())

            r_ins = subprocess.run(
                [sys.executable, "-B", str(ROOT / "src/Metadata/class_registry.py"),
                 "inspect", "KM", "SwordlordClass", "--registry", str(out_path)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(r_ins.returncode, 0, r_ins.stderr)
            ins = json.loads(r_ins.stdout)
            self.assertEqual(ins["count"], 1)
            self.assertEqual(ins["matches"][0]["category"], "prestige")
            self.assertEqual(ins["matches"][0]["localizedName"]["ru"], "Владыка мечей Алдори")


if __name__ == "__main__":
    unittest.main()

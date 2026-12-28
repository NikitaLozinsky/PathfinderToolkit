"""Offline regression tests for src/Metadata/progressions.py (card 12.1.2)."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/Metadata"))

import blueprints as bp
import progressions as pr

G_ROOT = "00000000000000000000000000000001"
G_FIGHTER = "10000000000000000000000000000001"
G_FIGHTER_PROG = "10000000000000000000000000000002"
G_ARCH = "10000000000000000000000000000003"
G_MYTHIC = "20000000000000000000000000000001"
G_MYTHIC_PROG = "20000000000000000000000000000002"
G_FEAT_ARMOR = "30000000000000000000000000000001"
G_FEAT_BRAVERY = "30000000000000000000000000000002"
G_FEAT_OVERHAND = "30000000000000000000000000000003"
G_FEAT_OPT = "30000000000000000000000000000004"
G_SEL_BONUS = "40000000000000000000000000000001"
G_RACE = "50000000000000000000000000000001"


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
        ids = {}
        for rel, guid, name, kind in objects:
            ids[guid] = db.execute("insert into objects(path,guid,name,kind) values(?,?,?,?)", (rel, guid, name, kind)).lastrowid
        for guid, field, key, emb, ru, en in strings:
            db.execute("insert into strings values(?,?,?,?,?,?)", (ids[guid], field, key, emb, ru, en))
        db.commit()


class ProgressionsTests(unittest.TestCase):
    def _build_fixture(self, tmp, game):
        root = Path(tmp) / game
        db_path = Path(tmp) / f"{game}.sqlite"
        ref = (lambda g, n: f"!bp_{g}") if game == "WOTR" else (lambda g, n: f"Blueprint:{g}:{n}")
        wrap = (lambda g, k, d: {"AssetId": g, "Data": {"$type": k, **d}}) if game == "WOTR" else (lambda g, k, d: {"m_AssetGuid": g, "$type": f"{k}, Assembly-CSharp", **d})
        fk = "m_Features" if game == "WOTR" else "Features"
        allk = "m_AllFeatures" if game == "WOTR" else "AllFeatures"
        pk = "m_Progression" if game == "WOTR" else "Progression"
        ak = "m_Archetypes" if game == "WOTR" else "Archetypes"

        objects = []
        strings = []

        if game == "WOTR":
            _write_bp(root, "Root.jbp", wrap(G_ROOT, "BlueprintRoot", {
                "Progression": {
                    "m_CharacterClasses": [ref(G_FIGHTER, "FighterClass")],
                    "m_CharacterMythics": [ref(G_MYTHIC, "AngelMythicClass")],
                },
            }))
            objects.append(("Root.jbp", G_ROOT, "BlueprintRoot", "BlueprintRoot"))
            _write_bp(root, "Angel.jbp", wrap(G_MYTHIC, "BlueprintCharacterClass", {
                "IsMythic": True, pk: ref(G_MYTHIC_PROG, "AngelProg"), ak: [],
            }))
            _write_bp(root, "AngelProg.jbp", wrap(G_MYTHIC_PROG, "BlueprintProgression", {"LevelEntries": []}))
            objects.append(("Angel.jbp", G_MYTHIC, "AngelMythicClass", "BlueprintCharacterClass"))
            objects.append(("AngelProg.jbp", G_MYTHIC_PROG, "AngelProg", "BlueprintProgression"))

        _write_bp(root, "Fighter.json", wrap(G_FIGHTER, "BlueprintCharacterClass", {
            pk: ref(G_FIGHTER_PROG, "FighterProgression"),
            ak: [ref(G_ARCH, "TwoHandedFighterArchetype")],
        }))
        _write_bp(root, "FighterProg.json", wrap(G_FIGHTER_PROG, "BlueprintProgression", {
            "LevelEntries": [
                {"Level": 1, fk: [ref(G_SEL_BONUS, "FighterFeatSelection")]},
                {"Level": 3, fk: [ref(G_FEAT_ARMOR, "ArmorTraining"), ref(G_FEAT_BRAVERY, "Bravery")]},
            ],
        }))
        _write_bp(root, "Arch.json", wrap(G_ARCH, "BlueprintArchetype", {
            "RemoveFeatures": [{"Level": 3, fk: [ref(G_FEAT_ARMOR, "ArmorTraining")]}],
            "AddFeatures": [{"Level": 3, fk: [ref(G_FEAT_OVERHAND, "OverhandChop")]}],
        }))
        _write_bp(root, "Sel.json", wrap(G_SEL_BONUS, "BlueprintFeatureSelection", {
            allk: [ref(G_FEAT_OPT, "PowerAttackFeature")],
        }))
        _write_bp(root, "Race.json", wrap(G_RACE, "BlueprintRace", {
            fk: [ref(G_SEL_BONUS, "FighterFeatSelection")],
        }))
        _write_bp(root, "Armor.json", wrap(G_FEAT_ARMOR, "BlueprintFeature", {}))
        _write_bp(root, "Bravery.json", wrap(G_FEAT_BRAVERY, "BlueprintFeature", {}))
        _write_bp(root, "Overhand.json", wrap(G_FEAT_OVERHAND, "BlueprintFeature", {}))
        _write_bp(root, "PowerAttack.json", wrap(G_FEAT_OPT, "BlueprintFeature", {
            "Components": [
                {"$type": "Kingmaker.Blueprints.Classes.Prerequisites.PrerequisiteStatValue, Assembly-CSharp",
                 "Group": "All", "Stat": "Strength", "Value": 13},
                {"$type": "Kingmaker.Blueprints.Classes.Prerequisites.PrerequisiteClassLevel, Assembly-CSharp",
                 "Group": "Any", "m_CharacterClass": ref(G_FIGHTER, "FighterClass"), "Level": 1},
            ],
        }))

        objects.extend([
            ("Fighter.json", G_FIGHTER, "FighterClass", "BlueprintCharacterClass"),
            ("FighterProg.json", G_FIGHTER_PROG, "FighterProgression", "BlueprintProgression"),
            ("Arch.json", G_ARCH, "TwoHandedFighterArchetype", "BlueprintArchetype"),
            ("Sel.json", G_SEL_BONUS, "FighterFeatSelection", "BlueprintFeatureSelection"),
            ("Race.json", G_RACE, "HumanRace", "BlueprintRace"),
            ("Armor.json", G_FEAT_ARMOR, "ArmorTraining", "BlueprintFeature"),
            ("Bravery.json", G_FEAT_BRAVERY, "Bravery", "BlueprintFeature"),
            ("Overhand.json", G_FEAT_OVERHAND, "OverhandChop", "BlueprintFeature"),
            ("PowerAttack.json", G_FEAT_OPT, "PowerAttackFeature", "BlueprintFeature"),
        ])
        strings.extend([
            (G_FEAT_ARMOR, "m_DisplayName", "k1", "Armor Training", "Владение броней", "Armor Training"),
            (G_FEAT_OVERHAND, "m_DisplayName", "k2", "Overhand Chop", "Удар сверху", "Overhand Chop"),
            (G_FEAT_OPT, "m_DisplayName", "k3", "Power Attack", "Сокрушительный удар", "Power Attack"),
        ])

        _make_bp_db(db_path, game, f"rev-{game}", objects, strings)
        return pr.build_progression_index(game, bp_db_path=db_path, bp_root_dir=root)

    def test_class_context_partial_and_changed_snapshot(self):
        with TemporaryDirectory() as tmp, patch.object(pr, "DEFAULT_DIR", Path(tmp)):
            index = self._build_fixture(tmp, "WOTR")
            rev = index["versions"]["blueprintRevision"]
            path = pr.default_progression_path("WOTR")
            context = lambda: pr.class_context("WOTR", rev, G_FIGHTER + "/" + G_ARCH)
            self.assertEqual(context()[1]["warning"], "profile_unavailable")
            path.write_text(json.dumps(index))
            rows, info = context()
            self.assertTrue(rows)
            del index["progressions"][G_FIGHTER_PROG]
            path.write_text(json.dumps(index))
            partial, details = context()
            self.assertTrue(partial)
            self.assertEqual(details["warning"], "partial_profile")
            self.assertNotEqual(details["profileVersion"], info["profileVersion"])
            self.assertEqual(pr.class_context("WOTR", "old", "*")[1]["warning"], "profile_outdated")

    def test_archetype_diff_on_single_level_and_reverse_lookup_optional_vs_guaranteed(self):
        with TemporaryDirectory() as tmp:
            idx = self._build_fixture(tmp, "WOTR")

            # Mythic paths supported in WotR
            self.assertTrue(idx["mythicPaths"]["supported"])
            self.assertEqual(len(idx["mythicPaths"]["entries"]), 1)

            # Diff FighterClass vs TwoHandedFighterArchetype at level 3
            diff = pr.diff_class_and_archetype(idx, "FighterClass", "TwoHandedFighterArchetype", level=3)
            self.assertEqual(diff["summary"]["levelsChanged"], 1)
            lvl3 = diff["levels"][0]
            self.assertEqual([x["name"] for x in lvl3["retained"]], ["Bravery"])
            self.assertEqual([x["name"] for x in lvl3["removed"]], ["ArmorTraining"])
            self.assertEqual([x["name"] for x in lvl3["added"]], ["OverhandChop"])
            self.assertTrue(lvl3["removed"][0]["matchedInBaseProgression"])
            self.assertIn("RemoveFeatures[0]", lvl3["removed"][0]["fieldPath"])
            self.assertIn("AddFeatures[0]", lvl3["added"][0]["fieldPath"])

            # Optional selection must NEVER be reported as guaranteed
            who_opt = pr.who_grants_feature(idx, "PowerAttackFeature")
            r_opt = who_opt["results"][0]
            self.assertEqual(r_opt["summary"]["directGrants"], 0)
            self.assertEqual(r_opt["summary"]["optionalSelections"], 1)
            self.assertEqual(r_opt["optionalGrants"][0]["grantMode"], "optional_selection")
            self.assertFalse(r_opt["optionalGrants"][0]["guaranteed"])
            # Prerequisites split into allOf (required) and anyOf (alternatives)
            self.assertEqual(len(r_opt["feature"]["prerequisites"]["allOf"]), 1)
            self.assertEqual(len(r_opt["feature"]["prerequisites"]["anyOf"]), 1)

            # Direct guaranteed grant + archetype removal
            who_arm = pr.who_grants_feature(idx, "ArmorTraining")
            r_arm = who_arm["results"][0]
            self.assertEqual(r_arm["summary"]["directGrants"], 1)
            self.assertTrue(r_arm["directGrants"][0]["guaranteed"])
            self.assertEqual(r_arm["summary"]["removedByArchetypes"], 1)
            self.assertEqual(r_arm["removedByArchetypes"][0]["archetypeName"], "TwoHandedFighterArchetype")

    def test_kingmaker_explicitly_marks_mythic_paths_unsupported(self):
        with TemporaryDirectory() as tmp:
            idx = self._build_fixture(tmp, "KM")
            self.assertFalse(idx["mythicPaths"]["supported"])
            self.assertEqual(idx["mythicPaths"]["reason"], "mythic_paths_not_supported_in_KM")
            self.assertEqual(idx["mythicPaths"]["entries"], [])

            diff = pr.diff_class_and_archetype(idx, "FighterClass", "TwoHandedFighterArchetype", level=3)
            self.assertEqual([x["name"] for x in diff["levels"][0]["removed"]], ["ArmorTraining"])
            self.assertEqual([x["name"] for x in diff["levels"][0]["added"]], ["OverhandChop"])


if __name__ == "__main__":
    unittest.main()

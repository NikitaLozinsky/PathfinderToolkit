"""Regression checks using the two local game indexes."""
import json
import sqlite3
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/Metadata"))
from class_lab import Reports, bp, default_progression_path, dossier, reverse, classify, coverage
from progressions import build_progression_index


class ClassLabTests(unittest.TestCase):
    def inputs(self, game):
        db = sqlite3.connect((bp.CACHE / f"{game}.sqlite").as_uri() + "?mode=ro", uri=True)
        self.addCleanup(db.close)
        return Reports(game, db), json.loads(default_progression_path(game).read_text(encoding="utf8"))

    def test_mechanics_without_code_index(self):
        with patch("discovery.lookup", side_effect=OSError), patch("api.search", side_effect=sqlite3.Error):
            result = bp.query("WOTR", "mechanics", "find:counterattack")
            self.assertTrue(result["items"][0]["evidence"])
            code = bp.query("WOTR", "mechanics", "code:DuelistParry")
            self.assertFalse(code["items"])
            self.assertTrue(code["unknown"])

    def test_coverage(self):
        for game in ("KM", "WOTR"):
            report, saved = self.inputs(game)
            baseline = coverage(report, saved)
            rebuilt = build_progression_index(game)
            self.assertEqual(baseline, coverage(report, rebuilt))
            rows = baseline["classes"]
            self.assertEqual({x["guid"] for x in rows}, set(rebuilt["classes"]))
            self.assertFalse([x for x in rows if x["status"] == "gap" or x["changed"]])
            samples = {"FighterClass": "FighterFeatSelection", "WizardClass": "SpecialistSchoolSelection",
                       "Barbarian" if game == "KM" else "BarbarianClass": "RageFeature",
                       "MagusClass": "ArcanePoolFeature", "KineticistClass": "BurnFeature",
                       "DruidClass": "DruidSpontaneousSummon"}
            for character, feature in samples.items():
                result = dossier(report, rebuilt, character)
                grant = next(x for x in result["levels"][1]["grants"] if x["name"] == feature)
                _, raw = report.read(result["progression"]["guid"])
                level = raw["LevelEntries"][0]
                self.assertEqual(level["Level"], 1)
                self.assertTrue(any(grant["guid"] in ref for ref in level[report.ref + "Features"] if ref))
            progression = rebuilt["progressions"][result["progression"]["guid"]]
            entry = progression["entries"][0]
            entry["level"] += 1
            del rebuilt["classes"][rows[0]["guid"]]
            after = coverage(report, rebuilt)["classes"]
            self.assertEqual(after[0]["status"], "gap")
            self.assertIn(entry["fieldPath"], next(x for x in after if x["name"] == "DruidClass")["changed"])

    def test_dossier(self):
        for game in ("WOTR", "KM"):
            with self.subTest(game=game):
                report, index = self.inputs(game)
                magus = dossier(report, index, "MagusClass")
                self.assertEqual(magus["levels"][2]["stats"]["BaseAttackBonus"]["delta"], 1)
                self.assertEqual(magus["levels"][1]["casting"]["casterLevel"], 1)
                self.assertTrue(any(n.get("proficiencies") for n in magus["nodes"].values()))
                pool = magus["levels"][1]["grants"][0]
                self.assertEqual(pool["name"], "ArcanePoolFeature")
                ability = magus["nodes"][magus["nodes"][pool["guid"]]["facts"][0]["guid"]]
                self.assertTrue(any(e["type"] == "ContextActionWeaponEnchantPool" for e in ability["effects"]))
                fighter = dossier(report, index, "FighterClass")
                choice = next(x for x in fighter["levels"][1]["grants"] if x["name"] == "FighterFeatSelection")
                self.assertFalse(choice["guaranteed"])
                options = fighter["nodes"][choice["guid"]]["options"]
                self.assertGreater(len(options), 1)
                self.assertTrue(all(not x["guaranteed"] for x in options))

    def test_cycle_and_duplicate(self):
        for game in ("WOTR", "KM"):
            report, index = self.inputs(game)
            read = report.read

            def altered(guid):
                info, data = read(guid)
                if info["name"] == "ArcanePoolFeature":
                    values = data["Components"][0][report.ref + "Facts"]
                    values.extend([values[0], "!bp_" + guid if game == "WOTR" else f"Blueprint:{guid}:cycle"])
                return info, data

            with patch.object(report, "read", altered):
                result = dossier(report, index, "MagusClass")
            self.assertTrue(any(x.get("reason") == "cycle" for x in result["unresolved"]))
            pool = next(n for n in result["nodes"].values() if n["name"] == "ArcanePoolFeature")
            self.assertEqual(len(pool["facts"][0]["fields"]), 2)
            self.assertEqual(len(pool["facts"]), 2)
            self.assertTrue(any(n["name"] == "MagusArcanaSelection" for n in result["nodes"].values()))


    def test_reverse(self):
        for game in ("WOTR", "KM"):
            with self.subTest(game=game):
                report, index = self.inputs(game)
                counters = reverse(report, index, "контратаки")
                hits = {x["source"]["name"]: x for x in counters["matches"]}
                duel = hits["DuelistRiposte"]
                self.assertIn("RuleAttackRoll", duel["engine"]["subscription"])
                self.assertIn("IsEngage(target)", duel["engine"]["guards"])
                self.assertFalse(duel["engine"]["observed"])
                self.assertEqual((duel["owner"]["character"], duel["owner"]["level"]), ("DuelistClass", 5))
                sword = hits["SwordlordCounterattack"]
                self.assertEqual(sword["owner"]["archetype"], "SwordlordArchetype")
                self.assertEqual(sword["owner"]["character"], "FighterClass")
                self.assertIn("IfTrue.Actions[0]", sword["field"])
                self.assertTrue(all(counters["code"].values()))
                costs = reverse(report, index, "расход ресурса")
                item = next(x for x in costs["matches"] if x["source"]["name"] == "ArcaneWeaponSwitchAbility")
                self.assertEqual(item["owner"]["character"], "MagusClass")
                self.assertEqual(item["chain"][0]["name"], "ArcanePoolFeature")
                self.assertEqual(item["cost"]["base"], 1)
                self.assertIn("resource.Amount -=", item["engine"]["mutation"])
                self.assertEqual("IAbilityResourceLogic" in item["engine"]["dispatch"], game == "WOTR")
                self.assertFalse(item["engine"]["observed"])
                self.assertTrue(all(costs["code"][symbol] for symbol in item["code"]))
                self.assertTrue(costs["code"]["AbilityResourceLogic"])
                self.assertFalse(costs["unresolved"] or counters["unresolved"])

                _, raw = report.read(duel["source"]["guid"])
                raw["name"] = "DuelistRiposte"
                raw["Components"][0]["m_Feature"] = "Unrelated"
                self.assertFalse(list(classify(report, raw, "counterattack")))
                _, raw = report.read(item["source"]["guid"])
                self.assertEqual(raw["ActionType"], "Swift")
                rank = raw["Components"][2]
                self.assertEqual(rank["m_BaseValueType"], "ClassLevel")
                self.assertIn("45a4607686d96a1498891b3286121780", rank["m_Class"][0])
                self.assertFalse(rank.get("m_ExceptClasses", False))
                _, spells = report.read("4d72e1e7bd6bc4f4caaea7aa43a14639")
                for guid in ("0c852a2405dd9f14a8bbcfaf245ff823", "9af2ab69df6538f4793b2f9c3cc85603"):
                    self.assertIn(guid, json.dumps(spells))
                    _, spell = report.read(guid)
                    self.assertEqual(spell["ActionType"], "Standard")

                # Synthetic Free variant still spends the same resource.
                raw["ActionType"] = "Free"
                self.assertEqual(next(classify(report, raw, "resource-spend"))["cost"], item["cost"])
                key = report.ref + "RequiredResource"
                resource = raw["Components"][1].pop(key)
                self.assertFalse(list(classify(report, raw, "resource-spend")))
                raw["Components"][1][key] = resource
                raw["Components"][1][report.ref + "IsSpendResource"] = False
                self.assertFalse(list(classify(report, raw, "resource-spend")))

if __name__ == "__main__":
    unittest.main()

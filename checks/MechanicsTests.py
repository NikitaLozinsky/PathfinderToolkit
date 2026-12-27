"""Acceptance against both local game dumps. Run after indexing and progressions build."""
import sqlite3
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/Metadata"))
from mechanics import Reports, bp


class MechanicsTests(unittest.TestCase):
    def test_equipment(self):
        for game in ("KM", "WOTR"):
            reports = self.reports(game)
            for item, enchantment, effect in [("AWayOutItem", "Enhancement5", "DeathWard"),
                                             ("BreastPlateofConstitution", "Constitution4", "AspectOfTheWolfBuff")]:
                report = reports.trace(item, "equipment")
                nodes = {n["name"]: n for n in report["nodes"].values()}
                self.assertIn(effect, nodes)
                self.assertIn(report["root"], [x["guid"] for x in nodes[enchantment]["items"]])
                self.assertIn(reports.prefix + reports.ref + "Ability", nodes[item]["activation"])
                if game == "WOTR":
                    self.assertIn(report["root"], [x["guid"] for x in nodes[item]["iconReferences"]])
                else:
                    self.assertIsNone(nodes[item]["iconGuid"])
            bonus = nodes["Constitution4"]["wear"][reports.prefix + "Components[0]"]
            self.assertEqual((bonus["Stat"], bonus["Value"]), ("Constitution", 4))
        plain = reports.trace("ArmyKnightWeapon", "equipment")
        self.assertFalse(plain["nodes"][plain["root"]]["enchantments"])
        bite = reports.trace("BloodlineSerpentineSerpentsFangBite1d4Poison1", "equipment")
        self.assertTrue(any("attackTriggers" in n for n in bite["nodes"].values()))

    def test_ai_action_and_grant(self):
        reports = self.reports("KM")
        for unit, level in [("BrevoySoldierMage", 5), ("BrevoySoldierSupportMage", 7)]:
            report = reports.trace(unit, "ai")
            nodes = {n["name"]: n for n in report["nodes"].values()}
            brain = nodes["BrevoyMageSupportBrain"]
            action = nodes["AcidArrowAiAction"]
            self.assertIn(brain["guid"], [x["guid"] for x in nodes[unit]["links"]])
            self.assertIn(action["guid"], [x["guid"] for x in brain["links"]])
            self.assertEqual(action["parameters"]["BaseScore"], 1.5)
            self.assertIsNone(action["computedPriority"])
            self.assertIn("AttackTargetsPriority", nodes)
            self.assertTrue(report["code"]["BlueprintAiCastSpell"])
            spell = next(x["guid"] for x in action["links"] if x["field"] == "Ability")
            feature = nodes[f"BrevoyMageSupportLevel{level}"]
            self.assertTrue(any(x["guid"] == spell and "MemorizeSpells" in x["field"]
                                for x in feature["links"]))

    def test_template_cycle(self):
        from unittest.mock import patch

        reports = self.reports("WOTR")
        template = reports.db.execute("select guid from objects where kind='BlueprintUnitTemplate' limit 1").fetchone()[0]
        read = reports.read

        def cycle(guid):
            info, _ = read(guid)
            return info, {"m_AdditionalTemplates": ["!bp_" + template], "m_Brain": "!bp_" + "f" * 32}

        with patch.object(reports, "read", side_effect=cycle) as reader:
            report = reports.trace("Octavia_Companion_AshGiant", "ai")
        self.assertEqual(reader.call_count, 2)
        self.assertEqual(report["nodes"][template]["links"][1]["status"], "missing")

    def test_strategy_cli(self):
        import json
        import subprocess

        def search(game, query, source="strategy"):
            return json.loads(subprocess.check_output([
                sys.executable, "-B", str(Path(sys.path[0]) / "discovery.py"),
                game, query, "--source", source]))

        capital = search("KM", "2e22aa22543ef3844a10aefa2e4e0912")
        self.assertEqual(capital["cost"]["value"], 200)
        action = capital["fields"]["Components"][0]["Results"][0]["Actions"]["Actions"][0]
        self.assertEqual(action["ToLevel"], "City")
        aeon = search("WOTR", "63364fac363349a99dd7fe96ca86dc7c")
        self.assertEqual(aeon["cost"]["value"]["m_Favors"], 80)
        preset = "cbb2c330c74144409e09a287105d6ed9"
        self.assertEqual(search("WOTR", preset)["fields"]["Data.Squads"][0]["Count"], 10)
        for report, target in [(capital, "caacbcf9f6d6561459f526e584ded703"), (aeon, preset)]:
            fields = {x["field"] for x in report["links"] if x["target"] == target}
            self.assertTrue(any("Actions" in f for f in fields))
            reverse = search(report["game"], target, "strategy-in")
            self.assertEqual(fields, {x["field"] for x in reverse["referencedBy"]
                                      if x["guid"] == report["guid"]})
        self.assertEqual(search("KM", "AbadarPriest")["cost"]["status"], "unknown")
        with self.assertRaises(ValueError):
            self.reports("KM").strategy(preset)

    def reports(self, game):
        db = sqlite3.connect((bp.CACHE / f"{game}.sqlite").as_uri() + "?mode=ro", uri=True)
        self.addCleanup(db.close)
        return Reports(game, db)

    def test_books(self):
        for game in ("WOTR", "KM"):
            with self.subTest(game=game):
                report = self.reports(game).spellbook
                for name, mode, attr, level in (("Wizard", "prepared", "Intelligence", 3),
                                                ("Sorcerer", "spontaneous", "Charisma", 4)):
                    book = report(name + "Class")
                    self.assertEqual((book["casting"], book["attribute"]), (mode, attr))
                    before, after = book["levels"][level-2:level]
                    self.assertEqual(len(before["SpellsPerDay"]["byCircle"]), 2)
                    self.assertEqual(after["SpellsPerDay"]["byCircle"][2], 1 if level == 3 else 3)
                    if level == 4:
                        self.assertEqual(after["SpellsKnown"]["byCircle"][2], 1)
                self.assertEqual(report("FighterClass")["status"], "no_own_spellbook")
                self.assertEqual(report("MagusClass", "EldritchScionArchetype")["book"]["name"],
                                 "EldritchScionSpellbook")
                paladin = report("PaladinClass", level=4)
                self.assertFalse(paladin["bonusSlotsIncluded"])
                self.assertEqual(paladin["levels"][0]["casterLevel"], 1)
                self.assertEqual(paladin["levels"][0]["SpellsPerDay"]["byCircle"][1], 0)


    def test_effects(self):
        for game in ("WOTR", "KM"):
            with self.subTest(game=game):
                report = self.reports(game)
                fire = report.effects("Fireball")
                node = fire["nodes"][fire["ability"]]
                self.assertTrue(any(t["ru"] and t["en"] for t in node["translations"]))
                self.assertTrue(fire["code"]["ContextActionDealDamage"][0]["file"].endswith(".cs"))
                self.assertTrue(any(s["name"] == "WizardSpellList" and "SpellsByLevel[3]" in s["field"]
                                    for s in fire["referencedBy"]))
                actions = {a["type"]: a for a in node["mechanics"]}
                self.assertEqual(actions["AbilityEffectRunAction"]["save"], "Reflex")
                damage = actions["ContextActionDealDamage"]
                self.assertEqual(damage["field"], report.prefix + "Components[3].Actions.Actions[0]")
                self.assertEqual((damage["energy"], damage["die"], damage["count"], damage["halfIfSaved"]),
                                 ("Fire", "D6", "Rank", True))
                rank = actions["ContextRankConfig"]
                self.assertEqual((rank["scale"], rank["cap"]), ("CasterLevel", 10))
                self.assertIsNone(fire["actualDamage"])
                hold = report.effects("HoldPerson")
                root = hold["nodes"][hold["ability"]]
                buff = next(a for a in root["mechanics"] if a["type"] == "ContextActionApplyBuff")
                self.assertEqual(buff["conditional"], ("Failed",))
                self.assertEqual(hold["nodes"][buff["buff"]]["name"], "HoldPersonBuff")
                self.assertIn(report.prefix + "Components[3].Actions.Actions[0].Succeed.Actions", root["fields"])
                channel = report.effects("ChannelEnergy")
                cost = channel["nodes"][channel["ability"]]["mechanics"][0]
                self.assertEqual((cost["type"], cost["amount"], cost["spend"]), ("AbilityResourceLogic", 1, True))

    def test_broken_variant_and_cycle(self):
        from unittest.mock import patch
        for game in ("WOTR", "KM"):
            report = self.reports(game)
            read = report.read
            missing = "f" * 32

            def altered(guid):
                info, data = read(guid)
                if info["name"] == "ResistEnergy":
                    variants = data["Components"][5][report.ref + "Variants"]
                    for i, target in enumerate((missing, guid)):
                        variants[i] = "!bp_" + target if game == "WOTR" else f"Blueprint:{target}:test"
                return info, data

            with patch.object(report, "read", altered):
                result = report.effects("ResistEnergy")
            links = result["nodes"][result["ability"]]["links"]
            self.assertTrue(any(x.get("status") == "missing" and x["guid"] == missing for x in links))
            self.assertTrue(any(x.get("status") == "already_seen" for x in links))
            self.assertIn("ResistFireBuff", [x["name"] for x in result["nodes"].values()])

if __name__ == "__main__":
    unittest.main()

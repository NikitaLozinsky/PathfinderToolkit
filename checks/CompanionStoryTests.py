"""Check story data boundaries, references, source editing and diagnostic isolation."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/Metadata"))
import companion_build
import companion_content
import companion_project
import companion_story
import companion_studio


class StoryTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.manifest = companion_project.create(Path(scratch.name) / "test", copy_from=
            ROOT / "recipes/lantern/LanternWarden.companion.json")
        self.story = self.manifest.parent / "story.json"
        self.source = json.loads(self.story.read_bytes())

    def test_unit_models_and_available_player_voices(self):
        project = companion_project.read_project(self.manifest)
        view = companion_content.looks(project, companion_build.INDEX)
        identity = project["content"]["identity"]
        self.assertTrue(view["units"])
        for item in view["units"]:
            for field in ("raceGuid", "gender"):
                self.assertEqual(item["identity"][field], identity[field])
        self.assertIn(identity["voiceGuid"], [v["voiceGuid"] for v in view["playerVoices"]
                                              if v["gender"] == identity["gender"]])
        self.assertIn("PointForward", view["dialogAnimations"])
        source = view["units"][0]
        self.assertEqual(companion_content.looks(project, companion_build.INDEX, source["unitGuid"])["units"], [source])
        self.assertFalse(companion_content.looks(project, companion_build.INDEX, "%_nothing_0123")["units"])

    def test_edits_and_history(self):
        first = companion_project.read_project(self.manifest)
        self.source["flags"].append("TempCount")
        editor = companion_studio.Source(self.manifest, "story.json")
        editor.save(json.dumps(self.source))
        current = companion_project.read_project(self.manifest, index=companion_build.INDEX)
        self.assertEqual(set(current["guids"]) - set(first["guids"]), {"TempCount"})
        for k, v in first["guids"].items():
            self.assertEqual(current["guids"][k], v)
        log = self.manifest.parent / "Player.log"
        lines = ["PFStory " + json.dumps(dict(owner=owner, key="Support", status=status))
                 for owner, status in ((current["owner"], "available"), (current["owner"], "applied"), ("Another", "failed"))]
        lines.append("PFStory " + json.dumps(dict(owner=current["owner"], key="wear.Mantle", status="applied")))
        log.write_text("\n".join(lines))
        result = companion_content.explain(current, log)
        self.assertEqual("applied", result["Support"]["status"])
        self.assertEqual("unobserved", result["Confess"]["status"])
        self.assertEqual(len(result["Support"]["history"]), 2)
        mantle = result["wear.Mantle"]
        self.assertEqual(mantle["status"], "applied")
        self.assertEqual(mantle["source"]["wear"][0]["socket"], "skin")
        self.assertTrue(mantle["source"]["model"]["source"].endswith("Mantle.fbx"))
        self.assertEqual(result["wear.WatchBow"]["status"], "unobserved")

    def test_errors_are_local(self):
        event = self.source["events"]["Support"]
        for key, value, why in (
            ("when", {"quests": {"Missing": "Started"}}, "Missing"),
            ("when", {"flags": {"Trust": {"min": 2, "max": 0}}}, "conflicting range"),
            ("when", {"roster": {"Companion": "active"}}, "unknown state"),
            ("when", {"objectives": {"54be53f0b35bf3c4592a97ae335fe765": "Started"}}, "unknown objective"),
            ("when", {"items": ["BadItem"]}, "BadItem"),
            ("actions", [{"money": True}], "integer"),
            ("actions", [{"add": {"f" * 32: 1}}], "unknown flag"),
            ("node", "CampDialogNotFound", "unknown or already bound"),
        ):
            with self.subTest(field=key, value=value):
                old = event.get(key)
                event[key] = value
                self.story.write_text(json.dumps(self.source))
                with self.assertRaisesRegex(ValueError, why):
                    companion_project.read_project(self.manifest, index=companion_build.INDEX)
                event[key] = old

    def test_endings_share_the_condition_language_and_distinct_ids(self):
        project = companion_project.read_project(self.manifest, index=companion_build.INDEX)
        keys = ["EndingPage", *self.source["endings"]]
        self.assertEqual(len({project["guids"][key] for key in keys}), len(keys))
        ending = self.source["endings"]["EndingHearth"]
        ending["when"]["flags"] = {"Bond": "Undefined"}
        self.story.write_text(json.dumps(self.source))
        with self.assertRaisesRegex(ValueError, "EndingHearth.*stage"):
            companion_project.read_project(self.manifest, index=companion_build.INDEX)
        del ending["text"]["ru"]
        self.story.write_text(json.dumps(self.source))
        with self.assertRaisesRegex(ValueError, "EndingHearth.text"):
            companion_project.read_project(self.manifest, index=companion_build.INDEX)

    def test_epilogue_target_and_priority(self):
        project = companion_project.read_project(self.manifest, index=companion_build.INDEX)
        view = companion_content.preview(self.manifest, project, companion_build.INDEX)
        self.assertEqual(view["endings"][0]["key"], "EndingHearth")
        self.assertEqual(view["epilogue"], companion_story.EPILOGUE)
        self.source["epilogue"] = {"sequence": self.source["insertions"]["GolemLens"]["dialog"]}
        self.story.write_text(json.dumps(self.source))
        with self.assertRaisesRegex(ValueError, "unknown sequence"):
            companion_project.read_project(self.manifest, index=companion_build.INDEX)
        del self.source["epilogue"]
        self.source["endings"]["EndingWatch"]["priority"] = True
        self.story.write_text(json.dumps(self.source))
        with self.assertRaisesRegex(ValueError, "priority.*integer"):
            companion_project.read_project(self.manifest, index=companion_build.INDEX)

    def test_external_branch_and_reactions(self):
        branch = self.source["insertions"]["GolemLens"]
        rows = companion_story.find_anchors(companion_build.INDEX, branch["dialog"])
        self.assertTrue(any(row["anchor"] == branch["anchor"] and row["resume"] == branch["resume"] and row["continuation"]
                            for row in rows))
        for term in ("ПОЛЕЗНЫМИ свойствами", "Can you do anything USEFUL", branch["anchor"].upper(), branch["resume"]):
            matches = companion_story.find_anchors(companion_build.INDEX, term)
            self.assertTrue(any(hit["guid"] == branch["dialog"] and hit.get("node") in
                                (branch["anchor"], branch["resume"]) for hit in matches), term)
        content = companion_project.read_project(self.manifest, index=companion_build.INDEX)["content"]
        self.assertEqual(content["insertionExits"]["GolemLens"], ["GolemAside", "GolemHint"])
        for obj, key, value, why in (
            (branch, "resume", branch["dialog"], "expected "),
            (branch, "comment", "CampCue", "shared dialogue nodes"),
            (self.source["events"]["BeaconRoad"]["trigger"], "distance", -1, "positive distance"),
            (self.source["events"]["BeaconRoad"]["lines"][0], "speaker", "Missing", "unknown unit"),
            (self.source["banters"]["BeaconRest"], "respondent", "Companion", "different party member"),
            (self.source["banters"]["BeaconRest"], "weight", 0, "integer"),
        ):
            with self.subTest(field=key), patch.dict(obj, {key: value}):
                self.story.write_text(json.dumps(self.source))
                with self.assertRaisesRegex(ValueError, why):
                    companion_project.read_project(self.manifest, index=companion_build.INDEX)

    def test_world_zones(self):
        event = self.source["events"]["BeaconRoad"]
        zone = {"kind": "zone", "map": "38ef391d8b3ee9742ad713ada0b62bed", "xz": [0, -2.5], "radius": 0.6}
        event["trigger"] = zone

        def read():
            self.story.write_text(json.dumps(self.source))
            companion_project.read_project(self.manifest, index=companion_build.INDEX)

        read()
        for key, value, why in (
            ("map", "1fa85e9a735d3f146802b93499124723", "unknown map"),
            ("xz", [True, 3], "xz"),
            ("xz", [1], "xz"),
            ("xz", [0, float("nan")], "xz"),
            ("radius", -1, "radius"),
            ("radius", float("inf"), "radius"),
            ("distance", 20, "distance"),
        ):
            with self.subTest(field=key), patch.dict(zone, {key: value}), self.assertRaisesRegex(ValueError, why):
                read()
        with patch.dict(zone):
            del zone["radius"]
            with self.assertRaisesRegex(ValueError, "radius"):
                read()

    def test_road_dialog(self):
        event = {"trigger": dict(self.source["events"]["WhiteStone"]["trigger"]), "once": False,
                 "when": {"roster": {"Companion": "Absent"}}, "roadDialog": "Dialog"}
        self.source["events"]["MeetHere"] = event

        def read():
            self.story.write_text(json.dumps(self.source))
            return companion_project.read_project(self.manifest, index=companion_build.INDEX)

        self.assertNotIn("Played_MeetHere", read()["content"]["flagKeys"])
        for change in ({"roadDialog": "CampCue"}, {"when": {}}, {"when": {"roster": {"Companion": "Remote"}}},
                       {"trigger": {"kind": "travel"}}, {"actions": [{"money": 1}]}):
            with self.subTest(change=change), patch.dict(event, change), self.assertRaisesRegex(ValueError, "roadDialog"):
                read()

    def test_map_pins(self):
        event = self.source["events"]["WhiteStone"]
        marker = event["marker"]

        def read():
            self.story.write_text(json.dumps(self.source))
            return companion_project.read_project(self.manifest, index=companion_build.INDEX)

        read()
        for key, value, reason in (
            ("title", {"ru": "Камень"}, "ru and en"), ("objective", "CampCue", "objective"),
            ("edge", event["trigger"]["map"], "edge"), ("icon", "../outside.png", "icon"),
            ("icon", "missing.png", "icon"), ("icon", "story.json", "PNG"),
            ("edge", "ebb15147f33d1d946b58633e7648960f", "zone map"),
            ("when", {"bad": 1}, "bad"),
        ):
            with self.subTest(field=key), patch.dict(marker, {key: value}), self.assertRaisesRegex(ValueError, reason):
                read()
        with patch.dict(event, {"trigger": {"kind": "travel"}}), self.assertRaisesRegex(ValueError, "zone"):
            read()
        marker["icon"] = "my-pin.png"
        icon = self.manifest.parent / marker["icon"]
        icon.write_bytes(b"wrong")
        with self.assertRaisesRegex(ValueError, "128x128"):
            read()
        icon.write_bytes((self.manifest.parent / "art/models/Bronze.png").read_bytes())
        read()
        dest = self.manifest.parent.parent / "copy"
        copy = companion_project.create(dest, copy_from=self.manifest)
        self.assertEqual((copy.parent / icon.name).read_bytes(), icon.read_bytes())

    def test_ambush(self):
        manifest = companion_project.create(self.manifest.parent.parent / "courier", copy_from=
            ROOT / "recipes/courier/RainCourier.companion.json")
        path = manifest.parent / "story.json"
        story = json.loads(path.read_bytes())

        def read():
            path.write_text(json.dumps(story))
            return companion_project.read_project(manifest, index=companion_build.INDEX)

        self.assertIn("RoadBattle", read()["content"]["flagKeys"])
        for field, value in (("zone", "RainAtForkEncounter"), ("entry", "unknown"), ("enemy", "Companion"),
                             ("intervene", "Join"), ("cover", "Investigate"), ("rush", "TakeCover"),
                             ("openingDamage", True), ("saved", "RidePast"), ("lost", "RunnerSafe")):
            with self.subTest(field=field), patch.dict(story["ambush"], {field: value}), self.assertRaisesRegex(ValueError, "ambush"):
                read()
        with patch.dict(story["ambush"]["witness"], {"dialog": "Dialog"}), self.assertRaisesRegex(ValueError, "final answer"):
            read()
        with patch.dict(story["events"]["ForestSmoke"]["when"], {"objectives": {}}), self.assertRaisesRegex(ValueError, "active companion"):
            read()

        dialog_path = manifest.parent / json.loads(manifest.read_bytes())["dialog"]
        dialog = json.loads(dialog_path.read_bytes())
        nodes = {node["key"]: node for node in dialog["nodes"]}
        for key, change in (("Investigate", {"showOnce": True}), ("ChargeAhead", {"onSelect": nodes["Join"]["onSelect"]})):
            with self.subTest(key=key), patch.dict(nodes[key], change), self.assertRaisesRegex(ValueError, "ambush"):
                dialog_path.write_text(json.dumps(dialog))
                read()

    def test_models(self):
        f = self.manifest.parent / json.loads(self.manifest.read_bytes())["assets"]
        models = json.loads(f.read_bytes())
        mantle = models["models"]["Mantle"]
        for obj, field, bad, reason in [
            (mantle, "source", "missing.glb", "Mantle.source"),
            (mantle, "scale", float("nan"), "positive scale"),
            (mantle, "collider", "mesh", "static model"),
            (mantle["materials"]["Bronze"], "texture", "missing", "unknown texture"),
            (models["wear"][0], "socket", "weapon", "incompatible"),
            (models["wear"][0], "item", models["wear"][1]["item"], "armor GUID"),
            (models["textures"], "Bronze", "../outside.png", "relative path"),
        ]:
            with self.subTest(field=field), patch.dict(obj, {field: bad}):
                f.write_text(json.dumps(models))
                with self.assertRaisesRegex(ValueError, reason):
                    companion_project.read_project(self.manifest)

    def test_room_layout_and_exit_guards(self):
        f = self.manifest.parent / "rooms/watch.json"
        room = json.loads(f.read_bytes())
        original = companion_project.read_project(self.manifest, index=companion_build.INDEX)
        rows = original["content"]["story"]["room"]["grid"]
        self.assertEqual(len(rows), room["size"][1] * 2)
        self.assertEqual({len(row) for row in rows}, {room["size"][0] * 2})
        self.assertEqual(set("".join(rows)), set(".#+"))
        for obj, field, bad, reason in [
            (room, "entry", [0, 0, 0], "blocked"),
            (room, "setting", "Castle", "AreaSetting"),
            (room, "size", [6, 6], "outside room"),
            (room, "floor", "pink", "RRGGBB"),
            (room, "sourceArea", "6369196c9fe31304b8c17bea915d94c9", "returnPoint"),
            (room["npcs"]["OldKeeper"], "template", "RoomArea", "unit GUID"),
            (room["decor"][0], "model", "Mantle", "static model"),
            (room["blocks"][0], "size", [0, 1, 2], "dimensions"),
            (room["lights"][0], "intensity", float("nan"), "intensity"),
            (room["effects"][0], "position", [0, 20, 0], "outside room"),
            (room["effects"][0], "template", "Invalid", "areaEffect"),
            (room["effects"][0], "when", {"flags": {"LostState": 1}}, "unknown flag"),
        ]:
            with self.subTest(field=field), patch.dict(obj, {field: bad}):
                f.write_text(json.dumps(room))
                with self.assertRaisesRegex(ValueError, reason):
                    companion_project.read_project(self.manifest, index=companion_build.INDEX)
        f.write_text(json.dumps(room))
        for obj, field, bad, reason in [
            (self.source["objects"]["BackArch"], "when", {"flags": {"Trust": 1}}, "unconditional exit"),
            (self.source["objects"]["Latch"], "position", [4, 0, 0], "Latch: unreachable"),
            (self.source["objects"]["Grille"], "yaw", 45, "multiple of 90"),
            (self.source["events"]["BackToCave"], "when", {"flags": {"Trust": 1}}, "unconditional"),
            (self.source["custom"], "PrismBuff", "NotAType", "Blueprint type"),
        ]:
            with self.subTest(field=field), patch.dict(obj, {field: bad}):
                self.story.write_text(json.dumps(self.source))
                with self.assertRaisesRegex(ValueError, reason):
                    companion_project.read_project(self.manifest)
        self.story.write_text(json.dumps(self.source))
        room["npcs"]["OldKeeper"]["position"] = [4, 0, 2]
        companion_studio.Source(self.manifest, "rooms/watch.json").save(json.dumps(room))
        self.assertEqual(original["guids"], companion_project.read_project(self.manifest)["guids"])

    def test_chest_refs_and_keys(self):
        for table, key, field, bad, reason in [
            ("objects", "KeeperCache", "loot", {"Trust": 1}, "unknown item"),
            ("objects", "KeeperCache", "loot", {"OldPrism": 0}, "expected integer"),
            ("objects", "KeeperCache", "position", [0, 1, float("nan")], "x, y, z"),
            ("items", "OldPrism", "icon", "OldPrism", "use a game item"),
            ("items", "OldPrism", "icon", [], "unknown item"),
            ("objects", "WatchLectern", "dialog", "PrismNote", "unknown dialog"),
            ("objects", "WatchLectern", "dialog", "Dialog", "separate object dialog"),
            ("objects", "WatchLectern", "loot", {"OldPrism": 1}, "WatchLectern.loot: unknown field"),
        ]:
            with self.subTest(field=field), patch.dict(self.source[table][key], {field: bad}):
                self.story.write_text(json.dumps(self.source))
                with self.assertRaisesRegex(ValueError, reason):
                    companion_project.read_project(self.manifest)

    def test_relationship_identity_and_upgrade(self):
        saved = companion_project.freeze(self.manifest, companion_build.INDEX)
        frozen = saved.read_bytes()
        group = self.source["stages"]["Bond"]
        group["Friends"]["title"]["en"] = "Trusted allies"
        self.story.write_text(json.dumps(self.source))
        companion_project.read_project(self.manifest)
        for value, issue in ((2, "ambiguous stage"), (77, "preserve saved value 1")):
            with patch.dict(group["Friends"], value=value):
                self.story.write_text(json.dumps(self.source))
                with self.assertRaisesRegex(ValueError, issue):
                    companion_project.freeze(self.manifest, companion_build.INDEX)
                self.assertEqual(saved.read_bytes(), frozen)
        self.source["events"]["Reconcile"]["actions"][0]["set"]["Bond"] = "Typo"
        self.story.write_text(json.dumps(self.source))
        with self.assertRaisesRegex(ValueError, "stage name"):
            companion_project.read_project(self.manifest)


if __name__ == "__main__":
    unittest.main()

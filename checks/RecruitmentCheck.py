"""Compare two archived -RecruitmentSnapshot runs for the WotR cave encounter."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1] / "artifacts"
NPC = "73775d22a1050a241aaa1ce8d560ba3f"
COMPANION = "397b090721c41044ea3220445300e1b8"
SPAWNER = "825b7802-3bcc-4ca7-87c7-544e0ce0a671"
LEAVE = "691061ff298ee00459d486d5784d3d7f"
STOP = "561ba3fede3103a4f8230807ae3cbf0c"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def one(rows, reason):
    matches = list(rows)
    require(len(matches) == 1, f"{reason}: expected one, got {len(matches)}")
    return matches[0]


def snapshot(key, joined):
    require(re.fullmatch("[0-9a-f]{32}", key), "Invalid session")
    folder = ROOT / "bridge" / key

    def report(name):
        return json.loads((folder / (name + ".json")).read_bytes())

    run, party, area = report("run"), report("party-state"), report("area-state")
    require(run["key"] == key and run["adapter"] == "WotR" and party["isolated"]
            and party["pid"] == run["process"] and party["hash"] == run["hashes"]["PathfinderBridge.dll"]
            and party["state"] == "area_ready" and party["partyIssues"] == [], "Partial or unrelated run")
    require(not (folder / "changed.csv").exists() and report("cloud-before") == report("cloud-after"),
            "Check profile restoration")
    digest = run["saveId"]
    require(re.fullmatch("[0-9A-F]{64}", digest), "Invalid save ID")
    path = ROOT / "saves" / (digest + ".zks")
    with path.open("rb") as stream:
        require(hashlib.file_digest(stream, "sha256").hexdigest().upper() == digest, "Changed copy")
    with zipfile.ZipFile(path) as archive:
        header = json.loads(archive.read("header.json"))
        require(header["Type"] == "Manual" and header["CompatibilityVersion"] == 2
                and header["Area"] == party["area"] == area["area"] == "bad465e5404604346bdf71ef50b3299a"
                and header["GameId"] == area["gameId"] == party["gameId"], "Wrong area or campaign")
        player = json.loads(archive.read("player.json"))
        units = json.loads(archive.read("party.json"))["m_EntityData"]
        scene = json.loads(archive.read(header["Area"] + ".json"))["m_MainState"]["m_EntityData"]
    members = player["PartyCharacters"]
    require(members == party["party"] and sorted(members) == sorted(party["portraits"])
            and player["m_MainCharacter"] == party["heroId"], "Party or HUD mismatch")
    dialog = player["m_Dialog"]
    require((LEAVE in dialog["SelectedAnswers"]) == joined and (STOP in dialog["ShownCues"]) == joined,
            "Missing or already completed conversation")
    spawner = one((x for x in scene if x.get("UniqueId") == SPAWNER), "Spawner")
    old = spawner["m_SpawnedUnit"]
    require(area["snapshot"] and area["items"] and all(x["originalGuid"] for x in area["items"]),
            "Incomplete area identities")
    live = [x for x in area["items"] if x["originalGuid"] == NPC]
    stored = [x for x in units if x.get("Descriptor", {}).get("Blueprint") == COMPANION]
    roster = [x for x in party["roster"] if x["guid"] == COMPANION]
    if not joined:
        placeholder = one((x for x in scene if x.get("m_Id") == old), "Scene placeholder")
        npc = one(live, "Meeting NPC")
        require(placeholder["m_Blueprint"] == NPC and npc["instance"] == old and npc["active"]
                and not npc["playerFaction"] and npc["guid"] == COMPANION and old not in members
                and not stored and not roster, "Unexpected pre-recruit state")
    else:
        entity = one(stored, "Saved companion")
        row = one(roster, "Live companion")
        uid = entity["UniqueId"]
        part = one((x for x in entity["Parts"]["m_Parts"] if ".UnitPartCompanion," in x.get("$type", "")),
                   "Companion state")
        require(part["State"] == "InParty" and row["role"] == "party" and row["instance"] == uid
                and row["originalGuid"] == entity["Descriptor"]["OriginalBlueprint"] == COMPANION
                and uid in members and uid != old and not live, "Unexpected post-recruit state")
    print("after" if joined else "before", party["game"], "party", len(members), "area units", len(area["items"]))
    return party, old


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before")
    parser.add_argument("after")
    args = parser.parse_args()
    try:
        before, npc_id = snapshot(args.before, False)
        after, old_id = snapshot(args.after, True)
        require(npc_id == old_id and all(before[k] == after[k] for k in ("gameId", "heroId", "game", "hash")),
                "Mismatched campaign, hero, spawner or build")
    except (OSError, KeyError, TypeError, ValueError, zipfile.BadZipFile) as error:
        parser.exit(1, f"Recruitment check failed: {error}\n")
    print("PASS MeetCamelia: scene NPC replaced by a saved party member")

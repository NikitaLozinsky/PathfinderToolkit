"""Offline tests for recipes/checkpoints/wotr.json and src/Metadata/checkpoints.py (card 20.1.1)."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/Metadata"))

import checkpoints  # noqa: E402

MAIN_CAMPAIGN = "fd2e11ebb8a14d6599450fc27f03486a"
DLC_CAMPAIGN = "d79943b9b59b446ea5bfc14fa4005b26"
PROLOGUE_AREA = "bad465e5404604346bdf71ef50b3299a"
ALUSH_AREA = "8217b05e37078414981d994151f0ffb1"
JOIN_ANSWER = "d71b314045de4a889dc12d057910f6a9"
ROMANCE_ETUDE = "d6a90c0f6536331498cafa1f3195d886"
ANS_237 = "110f4150cd4aeba469b20663a386d581"


def make_save(
    path: Path,
    name: str,
    *,
    campaign=MAIN_CAMPAIGN,
    area=PROLOGUE_AREA,
    chapter=0,
    save_type="Manual",
    compat=2,
    etudes=None,
    active_etudes=None,
    selected_answers=None,
):
    etude_data = [{"Key": k, "Value": v} for k, v in (etudes or {}).items()]
    etude_facts = [
        {"Blueprint": g, "IsActive": True, "CompletionInProgress": False, "IsCompleted": False}
        for g in (active_etudes or [])
    ]
    header = {
        "Name": name,
        "Type": save_type,
        "GameId": "ckpt-test",
        "Area": area,
        "Campaign": campaign,
        "GameSaveTime": "10.00:00:00",
        "CompatibilityVersion": compat,
    }
    player = {
        "Chapter": chapter,
        "CurrentArea": area,
        "VisitedAreas": [area],
        "EtudesSystem": {"m_EtudesData": etude_data, "Facts": {"m_Facts": etude_facts}},
        "m_UnlockableFlags": {"m_UnlockedFlags": []},
        "m_QuestBook": {"Facts": {"m_Facts": []}},
        "m_Dialog": {"SelectedAnswers": list(selected_answers or []), "ShownDialogs": [], "ShownCues": []},
    }
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("header.json", json.dumps(header))
        z.writestr("player.json", json.dumps(player))
        z.writestr("party.json", "{}")


def main():
    catalog = checkpoints.load_catalog()
    listed = checkpoints.list_checkpoints(catalog)
    ids = [c["id"] for c in listed["checkpoints"]]
    assert ids == [
        "before-sentry-recruitment",
        "before-arueshalae-romance-threshold",
        "before-threshold-finale",
    ], ids
    for c in listed["checkpoints"]:
        assert c["expectationSource"], c
        assert c["driveMode"] in ("lab", "route", "story"), c

    by_id = {c["id"]: c for c in catalog["checkpoints"]}

    with TemporaryDirectory() as td:
        saves = Path(td)
        # Suitable prologue save
        make_save(saves / "01_prologue.zks", "Prologue Valid", area=PROLOGUE_AREA, chapter=0)
        # Already recruited (past irreversible point)
        make_save(saves / "02_recruited.zks", "Sentry Recruited", area=PROLOGUE_AREA, chapter=0, selected_answers=[JOIN_ANSWER])
        # Wrong campaign
        make_save(saves / "03_dlc.zks", "DLC Save", campaign=DLC_CAMPAIGN, area=PROLOGUE_AREA, chapter=0)
        # Incompatible version
        make_save(saves / "04_km.zks", "Old Compat", area=PROLOGUE_AREA, chapter=0, compat=1)
        # Romance threshold save (Ch 4, ArueshalaeRomance Playing, Answer_0237 not selected)
        make_save(
            saves / "05_romance.zks",
            "Arueshalae Ch4",
            area=ALUSH_AREA,
            chapter=4,
            etudes={ROMANCE_ETUDE: "Started"},
            active_etudes=[ROMANCE_ETUDE],
        )

        r_rec = checkpoints.rank_checkpoint(by_id["before-sentry-recruitment"], saves)
        assert r_rec["status"] == "ok", r_rec
        assert r_rec["bestCandidate"]["file"] == "01_prologue.zks", r_rec
        assert r_rec["bestCandidate"]["mismatchCount"] == 0, r_rec
        assert r_rec["bestCandidate"]["satisfiedCount"] == 2, r_rec
        assert r_rec["bestCandidate"]["unknownCount"] == 1, r_rec
        assert r_rec["bestCandidate"]["exactMatch"] is False, r_rec  # partial because ModRuntimeState is unknown
        assert r_rec["excludedSummary"].get("past_irreversible_point", 0) >= 2, r_rec["excludedSummary"]
        assert r_rec["excludedSummary"].get("campaign_mismatch") == 1, r_rec["excludedSummary"]
        assert r_rec["excludedSummary"].get("incompatible_version") == 1, r_rec["excludedSummary"]

        r_rom = checkpoints.rank_checkpoint(by_id["before-arueshalae-romance-threshold"], saves)
        assert r_rom["status"] == "ok", r_rom
        assert r_rom["bestCandidate"]["file"] == "05_romance.zks", r_rom
        assert r_rom["bestCandidate"]["mismatchCount"] == 0, r_rom
        assert r_rom["bestCandidate"]["satisfiedCount"] == 3, r_rom
        assert r_rom["bestCandidate"]["unknownCount"] == 1, r_rom
        assert r_rom["bestCandidate"]["exactMatch"] is False, r_rom  # partial because CompanionInParty is unknown

        # Finale has no matching save -> must explain missing condition
        r_fin = checkpoints.rank_checkpoint(by_id["before-threshold-finale"], saves)
        assert r_fin["status"] == "ok", r_fin  # has partial candidates (mismatchCount > 0), never exactMatch
        assert r_fin["bestCandidate"]["exactMatch"] is False, r_fin
        assert any("несовпадения" in g for g in r_fin["gaps"]), r_fin["gaps"]

        # Empty / incompatible-only directory -> no_base_found with missing condition explanation
        empty_dir = saves / "only_dlc"
        empty_dir.mkdir()
        make_save(empty_dir / "dlc.zks", "DLC", campaign=DLC_CAMPAIGN, area=PROLOGUE_AREA, chapter=0)
        r_none = checkpoints.rank_checkpoint(by_id["before-threshold-finale"], empty_dir)
        assert r_none["status"] == "no_base_found", r_none
        assert any("Threshold" in g for g in r_none["gaps"]), r_none["gaps"]

    print("PASS checkpoints catalog, selection, exclusion, and missing-condition explanations")


if __name__ == "__main__":
    main()

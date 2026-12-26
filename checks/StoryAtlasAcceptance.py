"""End-to-end Story Atlas acceptance check: raw dumps vs CLI vs MCP pfkit_story vs Web viewer (25.4.1).

Run with Python 3.13:
    py -3.13 -B checks/StoryAtlasAcceptance.py
Set PFKIT_MCP_DLL if the default Release DLL is locked by an active MCP host.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/Metadata"))
import story_atlas as sa  # noqa: E402
import story_viewer as sv  # noqa: E402

DEFAULT_MCP = ROOT / "src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll"
MCP = Path(os.environ.get("PFKIT_MCP_DLL") or DEFAULT_MCP)
POS_SAVE = "29AD2F392CD77793697AAEE8A69BBB693DB59F79EBEB885A61260A4D53F42C3B"
NEG_SAVE = "482EE5F09A48D53259EF7BCC1BFEEFB8E3D6FD6A72FEC5EB6E53B134BE4AE0A4"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def cli_story(game: str, *args: str) -> dict:
    out = subprocess.check_output(
        [sys.executable, "-B", str(ROOT / "src/Metadata/story_atlas.py"), game, *args],
        text=True,
        encoding="utf-8",
    )
    return json.loads(out)


def strip_ephemeral(d: dict) -> dict:
    copy = dict(d)
    copy.pop("seconds", None)
    return copy


def main():
    assert MCP.is_file(), f"Missing MCP DLL: {MCP}"
    report = {"games": {}, "negativeChecks": [], "pairedSaves": {}}

    with subprocess.Popen(
        ["dotnet", str(MCP), "--repo", str(ROOT)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as proc:
        req_id = [0]

        def rpc(method, params):
            req_id[0] += 1
            proc.stdin.write(json.dumps({"jsonrpc": "2.0", "id": req_id[0], "method": method, "params": params}).encode() + b"\n")
            proc.stdin.flush()
            resp = json.loads(proc.stdout.readline())
            assert resp["id"] == req_id[0] and "error" not in resp, resp
            return resp["result"]

        def mcp_story(expected_error=None, **args):
            res = rpc("tools/call", {"name": "pfkit_story", "arguments": args})["structuredContent"]
            if expected_error:
                assert not res["ok"] and res["error"]["code"] == expected_error, res
                report["negativeChecks"].append({"args": args, "error": expected_error})
                return res
            assert res["ok"], res
            return res["data"]

        try:
            rpc("initialize", {"protocolVersion": "2025-03-26", "clientInfo": {"name": "story-acceptance", "version": "1"}})
            proc.stdin.write(b'{"jsonrpc":"2.0","method":"notifications/initialized"}\n')
            proc.stdin.flush()

            # ---------- 1. WOTR cross-check: Raw .jbp <-> CLI <-> MCP <-> Web ----------
            w_rev = sa.status("WOTR")["revision"]
            w_root, _ = sa.sources("WOTR")

            # Scene 1: MeetCamelia
            cli_mc = strip_ephemeral(cli_story("WOTR", "dialog", "MeetCamelia", "--detail", "standard", "--limit", "50", "--revision", w_rev))
            mcp_mc = strip_ephemeral(mcp_story(game="WOTR", action="dialog", guid="MeetCamelia", detail="standard", limit=50, revision=w_rev))
            assert cli_mc == mcp_mc, "WOTR MeetCamelia CLI/MCP mismatch"
            web_mc = sv.dispatch({"action": "dialog_graph", "game": "WOTR", "guid": "MeetCamelia"})
            assert web_mc["totalNodes"] == 22 == len(cli_mc["nodes"])

            # Verify Cue_0023 Continue[0..1] against raw .jbp
            cue23_web = next(n for n in web_mc["nodes"] if n["name"] == "Cue_0023")
            cue23_raw = json.loads((w_root / cue23_web["file"]).read_bytes())["Data"]
            assert cue23_raw["Continue"]["Strategy"] == "First"
            raw_cues = [c.replace("!bp_", "").lower() for c in cue23_raw["Continue"]["Cues"]]
            web_by_id = {n["id"]: n for n in web_mc["nodes"]}
            web_cues = [web_by_id[e["to"]]["guid"] for e in sorted([e for e in web_mc["edges"] if e["from"] == cue23_web["id"]], key=lambda x: x["order"])]
            assert web_cues == raw_cues, (web_cues, raw_cues)

            # Verify hooks parity on MeetCamelia
            cli_hooks = strip_ephemeral(cli_story("WOTR", "hooks", "--dialog", "MeetCamelia", "--limit", "20", "--revision", w_rev))
            mcp_hooks = strip_ephemeral(mcp_story(game="WOTR", action="hooks", dialog="MeetCamelia", limit=20, revision=w_rev))
            assert cli_hooks == mcp_hooks
            assert any(h["node_name"] == "AnswersList_0009" for h in cli_hooks["items"])

            # Scene 2: Dialogue_Arueshalae_Main / Answer_0218
            web_aru = sv.dispatch({"action": "dialog_graph", "game": "WOTR", "guid": "Dialogue_Arueshalae_Main"})
            a218_web = next(n for n in web_aru["nodes"] if n["name"] == "Answer_0218")
            a218_raw = json.loads((w_root / a218_web["file"]).read_bytes())["Data"]
            assert a218_raw["ShowConditions"]["Operation"] == "And"
            formula = a218_web["conditions"][0]["formula"]
            assert "PlayerIsAeon" in formula and "NOT" in formula and "OR(" in formula, formula
            assert any(h["nodeName"] == "AnswersList_0003" for h in web_aru["hooks"])

            # Impact & Reactivity parity on WotR
            cli_imp = strip_ephemeral(cli_story("WOTR", "impact", "ArueshalaeQ3_WhatYouDreamOf_Quest", "--limit", "20", "--revision", w_rev))
            mcp_imp = strip_ephemeral(mcp_story(game="WOTR", action="impact", guid="ArueshalaeQ3_WhatYouDreamOf_Quest", limit=20, revision=w_rev))
            assert cli_imp == mcp_imp and cli_imp["counts"]["epilogues"] >= 1

            cli_react = strip_ephemeral(cli_story("WOTR", "reactivity", "--category", "mythic", "--subtype", "PlayerIsAeon", "--limit", "15", "--revision", w_rev))
            mcp_react = strip_ephemeral(mcp_story(game="WOTR", action="reactivity", category="mythic", subtype="PlayerIsAeon", limit=15, revision=w_rev))
            assert cli_react == mcp_react and cli_react["total"] >= 100

            # Scene 3: Book Event DLC1Travel_BookEvent
            web_book = sv.dispatch({"action": "dialog_graph", "game": "WOTR", "guid": "DLC1Travel_BookEvent"})
            assert web_book["dialog"]["dialogType"] == "Book"
            chk13 = next(n for n in web_book["nodes"] if n["name"] == "Check_0013")
            assert chk13["dc"] == 46 and chk13["statType"] == "SkillPerception"

            # Paired Stage 05 saves + SHA-256 immutability + check_conflicts
            pos_path = ROOT / "artifacts/saves" / f"{POS_SAVE}.zks"
            neg_path = ROOT / "artifacts/saves" / f"{NEG_SAVE}.zks"
            pos_sha0, neg_sha0 = sha256_file(pos_path), sha256_file(neg_path)
            mcp_pos = mcp_story(game="WOTR", action="dialog", guid="Dialogue_Arueshalae_Main", rootNode="03ebad9587cbea0438d901a0f8df44f1", depth=2, limit=50, saveId=POS_SAVE)
            mcp_neg = mcp_story(game="WOTR", action="dialog", guid="Dialogue_Arueshalae_Main", rootNode="03ebad9587cbea0438d901a0f8df44f1", depth=2, limit=50, saveId=NEG_SAVE)
            n_pos = next(n for n in mcp_pos["nodes"] if n["name"] == "Answer_0237")
            n_neg = next(n for n in mcp_neg["nodes"] if n["name"] == "Answer_0237")
            assert n_pos["saveState"]["status"] == "available"
            assert n_neg["saveState"]["status"] == "blocked"
            assert any("ArueshalaeRomance_Active" in r for r in n_neg["saveState"]["blockedBy"])

            lead = mcp_story(game="WOTR", action="dialog", guid="Leadership_2_Dialogue", detail="skeleton", depth=6, limit=50, saveId=POS_SAVE)
            assert any(n["saveState"]["status"] == "unknown" for n in lead["nodes"])

            cf = mcp_story(game="WOTR", action="check_conflicts", guids=["AneviaAndIrabeth_Position", "Coronation_AneviaPosition"], saveId=POS_SAVE)
            assert cf["hasConflicts"] and len(cf["pairwiseConflicts"]) == 1 and len(cf["activeSaveConflicts"]) >= 1
            assert sha256_file(pos_path) == pos_sha0 and sha256_file(neg_path) == neg_sha0

            report["games"]["WOTR"] = {
                "revision": w_rev,
                "meetCameliaNodes": web_mc["totalNodes"],
                "arueshalaeNodes": web_aru["totalNodes"],
                "bookEventNodes": web_book["totalNodes"],
                "aeonReactivityTotal": cli_react["total"],
            }
            report["pairedSaves"] = {
                "positiveStatus": n_pos["saveState"]["status"],
                "negativeStatus": n_neg["saveState"]["status"],
                "sha256Unchanged": True,
                "conflictsPairwise": len(cf["pairwiseConflicts"]),
                "conflictsActive": len(cf["activeSaveConflicts"]),
            }

            # ---------- 2. Kingmaker cross-check: Raw .json <-> CLI <-> MCP <-> Web ----------
            k_rev = sa.status("KM")["revision"]
            k_root, _ = sa.sources("KM")

            cli_kd = strip_ephemeral(cli_story("KM", "dialog", "OlegSvetlana_AfterBattleDialog", "--detail", "standard", "--limit", "50", "--revision", k_rev))
            mcp_kd = strip_ephemeral(mcp_story(game="KM", action="dialog", guid="OlegSvetlana_AfterBattleDialog", detail="standard", limit=50, revision=k_rev))
            assert cli_kd == mcp_kd
            web_kd = sv.dispatch({"action": "dialog_graph", "game": "KM", "guid": "OlegSvetlana_AfterBattleDialog"})
            assert web_kd["dialog"]["dialogType"] == "Common"
            raw_a16 = json.loads((k_root / "Kingmaker.DialogSystem.Blueprints.BlueprintAnswer/Answer_0016.06bd66947d7368a408f67e36492334b2.json").read_bytes())
            assert raw_a16["AlignmentShift"]["Direction"] == "LawfulEvil"
            web_a16 = next(n for n in web_kd["nodes"] if n["guid"] == "06bd66947d7368a408f67e36492334b2")
            assert web_a16["alignmentShift"]["direction"] == "LawfulEvil"

            # KM quest with branches: SeedsOfLife
            cli_kq = strip_ephemeral(cli_story("KM", "quest", "SeedsOfLife", "--detail", "standard", "--limit", "30", "--revision", k_rev))
            mcp_kq = strip_ephemeral(mcp_story(game="KM", action="quest", guid="SeedsOfLife", detail="standard", limit=30, revision=k_rev))
            assert cli_kq == mcp_kq and len(cli_kq["objectives"]) >= 4
            web_kq = sv.dispatch({"action": "quest_map", "game": "KM", "guid": "SeedsOfLife"})
            assert len(web_kq["objectives"]) == len(cli_kq["objectives"])

            # KM book event: BookEvent_Boasting
            web_kbook = sv.dispatch({"action": "dialog_graph", "game": "KM", "guid": "BookEvent_Boasting"})
            assert web_kbook["dialog"]["dialogType"] == "Book"
            assert any(n["kind"] == "Check" and n.get("dc") == 40 for n in web_kbook["nodes"])

            report["games"]["KM"] = {
                "revision": k_rev,
                "olegDialogNodes": web_kd["totalNodes"],
                "seedsOfLifeObjectives": len(cli_kq["objectives"]),
                "bookBoastingNodes": web_kbook["totalNodes"],
            }

            # ---------- 3. Negative contracts via MCP ----------
            mcp_story("stale_revision", game="WOTR", action="catalog", kind="book", revision="0" * 64)
            mcp_story("not_found", game="WOTR", action="dialog", guid="00000000000000000000000000000000")
            mcp_story("path_violation", game="WOTR", action="dialog", guid="MeetCamelia", saveId="../escape")
            mcp_story("result_too_large", game="WOTR", action="dialog", guid="Dialogue_Arueshalae_Main", detail="full", depth=15, limit=100)
            mcp_story("invalid_arguments", game="WOTR", action="check_conflicts", guids=[])

        finally:
            proc.stdin.close()
            assert proc.wait(timeout=15) == 0

    out_path = ROOT / "artifacts/story-atlas/acceptance-report.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"PASS StoryAtlasAcceptance (WotR + KM raw/CLI/MCP/Web parity, paired saves, negative guards) -> {out_path.name}")


if __name__ == "__main__":
    main()

"""End-to-end stdio MCP and CLI parity tests for pfkit_story (25.2.2 + 25.2.3). Run with Python 3.13."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MCP = ROOT / "src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll"
MCP = Path(os.environ.get("PFKIT_MCP_DLL") or DEFAULT_MCP)
SCRIPT = ROOT / "src/Metadata/story_atlas.py"
POS_SAVE = "29AD2F392CD77793697AAEE8A69BBB693DB59F79EBEB885A61260A4D53F42C3B"
NEG_SAVE = "482EE5F09A48D53259EF7BCC1BFEEFB8E3D6FD6A72FEC5EB6E53B134BE4AE0A4"
KM_SAVE = "05D0322500EA849B043C59A66E9A506B06E4EA5EB2F26021D4C5C4289B5DBD11"
protocol = []


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


@contextmanager
def session(repo: Path):
    with subprocess.Popen(
        ["dotnet", str(MCP), "--repo", str(repo)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as proc:
        def rpc(method, params):
            request = {"jsonrpc": "2.0", "id": len(protocol) + 1, "method": method, "params": params}
            proc.stdin.write(json.dumps(request).encode() + b"\n")
            proc.stdin.flush()
            response = json.loads(proc.stdout.readline())
            assert response["id"] == request["id"] and "error" not in response, response
            return response["result"]

        def call(expected=None, **args):
            result = rpc("tools/call", {"name": "pfkit_story", "arguments": args})["structuredContent"]
            assert str(repo).lower() not in json.dumps(result).replace("\\\\", "\\").lower()
            if expected:
                assert not result["ok"] and result["error"]["code"] == expected, result
                protocol.append({"args": args, "error": expected})
                return result
            assert result["ok"], result
            data = result["data"]
            protocol.append({"args": args, "revision": data["revision"], "action": data.get("action")})
            return data

        try:
            rpc("initialize", {"protocolVersion": "2025-03-26", "clientInfo": {"name": "story-test", "version": "1"}})
            proc.stdin.write(b'{"jsonrpc":"2.0","method":"notifications/initialized"}\n')
            proc.stdin.flush()
            tools = rpc("tools/list", {})["tools"]
            entry = next(t for t in tools if t["name"] == "pfkit_story")
            assert entry["annotations"]["readOnlyHint"] is True
            assert entry["annotations"]["idempotentHint"] is True
            yield call
        finally:
            proc.stdin.close()
            assert proc.wait(timeout=15) == 0


def cli_call(repo: Path, **args):
    out = subprocess.check_output(
        ["dotnet", str(MCP), "--repo", str(repo), "cli", "pfkit_story", json.dumps(args)],
        text=True,
        encoding="utf-8",
    )
    return json.loads(out)


def main():
    assert MCP.is_file(), f"Missing MCP DLL: {MCP}"
    with session(ROOT) as call:
        # 1. All 7 actions on WotR
        cat = call(game="WOTR", action="catalog", kind="book", limit=5)
        assert cat["total"] >= 10 and len(cat["items"]) == 5 and cat["next_cursor"]
        cat_p2 = call(game="WOTR", action="catalog", kind="book", limit=5, cursor=cat["next_cursor"], revision=cat["revision"])
        assert set(i["guid"] for i in cat["items"]).isdisjoint(i["guid"] for i in cat_p2["items"])

        # CLI parity on catalog
        cli_cat = cli_call(ROOT, game="WOTR", action="catalog", kind="book", limit=5)
        assert cli_cat["ok"]
        c_data = dict(cli_cat["data"])
        m_data = dict(cat)
        c_data.pop("seconds", None)
        m_data.pop("seconds", None)
        assert c_data == m_data, "CLI and MCP catalog mismatch"

        # 2. dialog (skeleton + pagination on large hub Dialogue_Arueshalae_Main)
        mc = call(game="WOTR", action="dialog", guid="MeetCamelia", detail="skeleton", limit=40)
        assert mc["dialog"]["guid"] == "e92a8b79aa9c02f4d9641eb9ef22495d"
        assert len(mc["nodes"]) == 22 and len(mc["entries"]) >= 1

        aru1 = call(game="WOTR", action="dialog", guid="Dialogue_Arueshalae_Main", detail="skeleton", depth=10, limit=40)
        assert aru1["truncated"] and aru1["next_cursor"] and aru1["remaining"] > 0
        aru2 = call(
            game="WOTR", action="dialog", guid="Dialogue_Arueshalae_Main",
            detail="skeleton", depth=10, limit=40, cursor=aru1["next_cursor"], revision=aru1["revision"],
        )
        assert set(n["guid"] for n in aru1["nodes"]).isdisjoint(n["guid"] for n in aru2["nodes"])

        # 3. quest
        wq = call(game="WOTR", action="quest", guid="ArueshalaeQ3_WhatYouDreamOf_Quest", detail="standard", lang="ru", limit=10)
        assert wq["quest"]["guid"] == "a836a86056d777b418cf421aebbc6030"
        assert len(wq["objectives"]) >= 5 and len(wq["epilogues"]) >= 1

        # 4. search
        ws = call(game="WOTR", action="search", query="Камелия", kind="Cue", limit=5)
        assert ws["total"] >= 10 and len(ws["items"]) == 5

        # 5. impact
        wi = call(game="WOTR", action="impact", guid="ArueshalaeQ3_WhatYouDreamOf_Quest", limit=10)
        assert wi["counts"]["readers"] >= 10 and wi["counts"]["epilogues"] >= 1

        # 6. reactivity
        wr = call(game="WOTR", action="reactivity", category="mythic", subtype="PlayerIsAeon", limit=10)
        assert wr["total"] >= 100

        # 7. hooks
        wh = call(game="WOTR", action="hooks", dialog="MeetCamelia", limit=20)
        assert wh["total"] >= 5 and any(i["node_name"] == "AnswersList_0009" for i in wh["items"])

        # Kingmaker coverage across actions
        kcat = call(game="KM", action="catalog", kind="quest", limit=5)
        assert kcat["total"] >= 100
        kdlg = call(game="KM", action="dialog", guid="OlegSvetlana_AfterBattleDialog", detail="skeleton", limit=30)
        assert kdlg["dialog"]["guid"] == "0b5dd89c4d0b7e143bcbb64986f036be"
        kq = call(game="KM", action="quest", guid="SeedsOfLife", detail="standard", lang="ru", limit=10)
        assert len(kq["objectives"]) >= 4
        kr = call(game="KM", action="reactivity", category="alignment", limit=5)
        assert kr["total"] >= 100

        # 8. Save evaluation on paired Stage 05 saves (25.2.3) + SHA-256 immutability
        pos_file = ROOT / "artifacts/saves" / f"{POS_SAVE}.zks"
        neg_file = ROOT / "artifacts/saves" / f"{NEG_SAVE}.zks"
        assert pos_file.is_file() and neg_file.is_file(), "Stage 05 paired saves missing in artifacts/saves"
        pos_sha_before = sha256_file(pos_file)
        neg_sha_before = sha256_file(neg_file)

        aru_pos = call(
            game="WOTR", action="dialog", guid="Dialogue_Arueshalae_Main",
            rootNode="03ebad9587cbea0438d901a0f8df44f1", depth=2, detail="standard", limit=50,
            saveId=POS_SAVE,
        )
        aru_neg = call(
            game="WOTR", action="dialog", guid="Dialogue_Arueshalae_Main",
            rootNode="03ebad9587cbea0438d901a0f8df44f1", depth=2, detail="standard", limit=50,
            saveId=NEG_SAVE,
        )
        pos_nodes = {n["guid"]: n for n in aru_pos["nodes"]}
        neg_nodes = {n["guid"]: n for n in aru_neg["nodes"]}
        ans_0237 = "110f4150cd4aeba469b20663a386d581"
        assert pos_nodes[ans_0237]["saveState"]["status"] == "available", pos_nodes[ans_0237]["saveState"]
        assert pos_nodes[ans_0237]["saveState"]["seen"] is True
        assert neg_nodes[ans_0237]["saveState"]["status"] == "blocked", neg_nodes[ans_0237]["saveState"]
        assert any("ArueshalaeRomance_Active" in r for r in neg_nodes[ans_0237]["saveState"].get("blockedBy", [])), neg_nodes[ans_0237]["saveState"]

        # Code/runtime-only condition preserves unknown (never false-positive true/false)
        lead = call(
            game="WOTR", action="dialog", guid="Leadership_2_Dialogue",
            detail="skeleton", depth=6, limit=50, saveId=POS_SAVE,
        )
        unk_nodes = [n for n in lead["nodes"] if n["saveState"]["status"] == "unknown"]
        assert unk_nodes and any("CompanionInParty" in r for r in unk_nodes[0]["saveState"].get("unknownReasons", [])), unk_nodes

        # Quest with saveId on WotR
        wq_save = call(game="WOTR", action="quest", guid="ArueshalaeQ3_WhatYouDreamOf_Quest", detail="standard", saveId=POS_SAVE)
        assert wq_save["save"]["saveId"] == POS_SAVE
        assert wq_save["quest"]["saveStatus"] == "NotStarted"

        # Quest with saveId on KM (if real save present)
        km_file = ROOT / "artifacts/kingmaker/saves" / f"{KM_SAVE}.zks"
        if km_file.is_file():
            km_sha_before = sha256_file(km_file)
            kq_save = call(game="KM", action="quest", guid="6c33517bb4678d146b4811a14b09b05e", detail="standard", saveId=KM_SAVE)
            assert kq_save["save"]["saveId"] == KM_SAVE
            assert kq_save["quest"]["saveStatus"] == "Started"
            assert sha256_file(km_file) == km_sha_before

        # 9. check_conflicts (pairwise + active-save) and CLI parity
        cf = call(
            game="WOTR", action="check_conflicts",
            guids=["AneviaAndIrabeth_Position", "Coronation_AneviaPosition"],
            saveId=POS_SAVE,
        )
        assert cf["hasConflicts"] is True
        assert len(cf["pairwiseConflicts"]) == 1
        assert len(cf["activeSaveConflicts"]) >= 1
        cli_cf = cli_call(
            ROOT, game="WOTR", action="check_conflicts",
            guids=["AneviaAndIrabeth_Position", "Coronation_AneviaPosition"],
            saveId=POS_SAVE,
        )
        assert cli_cf["ok"]
        cf_m, cf_c = dict(cf), dict(cli_cf["data"])
        cf_m.pop("seconds", None)
        cf_c.pop("seconds", None)
        assert cf_m == cf_c, "CLI and MCP check_conflicts mismatch"

        # Verify paired saves SHA-256 unchanged
        assert sha256_file(pos_file) == pos_sha_before
        assert sha256_file(neg_file) == neg_sha_before

        # Error contracts: stale_revision, invalid_cursor, not_found, path_violation, invalid_arguments, result_too_large
        call("stale_revision", game="WOTR", action="catalog", kind="book", revision="0" * 64)
        call("invalid_cursor", game="KM", action="catalog", kind="book", cursor=cat["next_cursor"])
        call("not_found", game="WOTR", action="dialog", guid="NoSuchDialog99999")
        call("not_found", game="WOTR", action="dialog", guid="MeetCamelia", saveId="0" * 64)
        call("path_violation", game="WOTR", action="dialog", guid="MeetCamelia", saveId="../escape")
        call("invalid_arguments", game="WOTR", action="check_conflicts", guids=[])
        call("invalid_arguments", game="WOTR", action="dialog", guid="MeetCamelia", extra=1)
        call("invalid_arguments", game="BAD", action="catalog")
        call("invalid_arguments", game="WOTR", action="hooks", risk="extreme")
        # Trigger 64 KB ceiling with full detail on huge hub dialog
        call("result_too_large", game="WOTR", action="dialog", guid="Dialogue_Arueshalae_Main", detail="full", depth=15, limit=100)

    # Empty cache -> index_unavailable without creating artifacts
    with TemporaryDirectory() as tmp:
        repo = Path(tmp)
        meta_dir = repo / "src/Metadata"
        meta_dir.mkdir(parents=True)
        for name in ("api.py", "story_atlas.py", "story_atlas_query.py", "story_atlas_save.py"):
            shutil.copy(SCRIPT.parent / name, meta_dir)
        with session(repo) as call:
            call("index_unavailable", game="WOTR", action="catalog")
        assert not (repo / "artifacts/story-atlas").exists()

    print(f"PASS pfkit_story MCP + CLI parity, 8 actions + saveId + conflicts (WotR & KM), pagination, errors, 64KB guard ({len(protocol)} calls)")


if __name__ == "__main__":
    main()

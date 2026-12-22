"""Compare browser, CLI and MCP against source files for both games."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/Metadata"))
import blueprints as bp
import viewer

MCP = ROOT / "src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll"
AID = "03a9630394d10164a9410882d31572f0"
BUFF = "319b4679f25779e4e9d04360381254e1"
ANSWER = "668da1b9a4aa62d40841b44ddc78c8fc"


def main():
    results = []
    with subprocess.Popen(["dotnet", MCP, "--repo", ROOT], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE) as proc:
        def rpc(method, params):
            proc.stdin.write(json.dumps(dict(jsonrpc="2.0", id=1, method=method, params=params)).encode() + b"\n")
            proc.stdin.flush()
            response = json.loads(proc.stdout.readline())
            assert "error" not in response, response
            return response["result"]

        try:
            rpc("initialize", dict(protocolVersion="2025-03-26", clientInfo=dict(name="acceptance", version="1")))
            proc.stdin.write(b'{"jsonrpc":"2.0","method":"notifications/initialized"}\n')
            for game in ("WOTR", "KM"):
                revision = bp.status(game)["revision"]

                last_cursor = [None]

                def compare(action, term, direction="out", cursor=None):
                    args = dict(game=game, action=action, revision=revision, limit=20)
                    args["query" if action == "search" else "guid"] = term
                    command = [sys.executable, "-B", ROOT / "src/Metadata/blueprints.py", game, action,
                               "--revision", revision]
                    if cursor:
                        args["cursor"] = cursor
                        command += ["--cursor", cursor]
                    if action == "refs":
                        args["direction"] = direction
                        command += ["--direction", direction]
                    cli = json.loads(subprocess.check_output(command + ["--", term]))
                    cli.pop("seconds")
                    response = rpc("tools/call", dict(name="pfkit_blueprints", arguments=args))["structuredContent"]
                    assert response["ok"], response
                    mcp = response["data"]
                    mcp.pop("seconds")
                    browser = viewer.request(dict(game=game, action=action, term=term,
                                                  direction=direction, revision=revision, cursor=cursor))
                    for item in browser["items"]:
                        for extra in ("fields", "preview", "name", "kind", "conflict") if action == "refs" else ("fields", "preview"):
                            item.pop(extra, None)
                    assert set(cli) == set(mcp) == set(browser), (set(cli), set(mcp), set(browser))
                    assert cli == mcp == browser, (game, action, term, [(k, str(cli.get(k))[:160], str(mcp.get(k))[:160], str(browser.get(k))[:160]) for k in cli if cli.get(k) != mcp.get(k) or cli.get(k) != browser.get(k)])
                    results.append(dict(game=game, action=action, term=term, direction=direction,
                                        revision=revision, count=len(cli["items"])))
                    last_cursor[0] = cli["next_cursor"]
                    return cli["items"]

                assert any(o["guid"] == BUFF for o in compare("search", "AidBuff"))
                ability = compare("get", AID)[0]
                buff = compare("get", BUFF)[0]
                assert ability["kind"].endswith("BlueprintAbility") and buff["kind"].endswith("BlueprintBuff")
                root, _ = bp.sources(game)
                source = root / ability["path"]
                raw = json.loads(source.read_bytes())
                data = raw["Data"] if game == "WOTR" else raw
                field = ("Data.Components[2].Actions.Actions[0].m_Buff" if game == "WOTR"
                         else "Components[2].Actions.Actions[0].Buff")
                action = data["Components"][2]["Actions"]["Actions"][0]
                assert action["m_Buff" if game == "WOTR" else "Buff"] == (
                    "!bp_" + BUFF if game == "WOTR" else "Blueprint:" + BUFF + ":AidBuff")
                target = json.loads((root / buff["path"]).read_bytes())
                assert (target["AssetId"] if game == "WOTR" else target["m_AssetGuid"]) == BUFF
                assert any(r["target"] == BUFF and r["field"] == field for r in compare("refs", AID))
                cursor = None
                while True:
                    page = compare("refs", BUFF, "in", cursor)
                    if any(r["source"] == AID and r["field"] == field for r in page):
                        break
                    cursor = last_cursor[0]
                    assert cursor, "reverse link missing"
                answers = compare("search", "Answer_0218")
                assert len(answers) > 1
                if game == "WOTR":
                    answer = compare("get", ANSWER)[0]
                    assert "Arueshalae" in answer["path"]
                    assert any(r["target"] == "3a040afde22f4b742a2f607354ab17e7" and
                               r["field"] == "Data.ShowConditions.Conditions[0].m_Etude"
                               for r in compare("refs", ANSWER))
        finally:
            proc.stdin.close()
            assert proc.wait(timeout=15) == 0
    (ROOT / "artifacts/blueprints/acceptance-parity.json").write_text(json.dumps(results, indent=2))
    print("PASS source, browser, CLI and MCP parity", len(results))


if __name__ == "__main__":
    main()

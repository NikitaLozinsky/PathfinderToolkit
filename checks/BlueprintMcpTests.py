"""Exercise fresh MCP stdio sessions against existing snapshots and an empty cache."""
from contextlib import contextmanager
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
MCP = ROOT / "src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll"
SCRIPT = ROOT / "src/Metadata/blueprints.py"
UNIT = "42f0d5ec3dc844feb44b04507a7c1bfc"
ANSWER = "632bdcec2fea4adf93a8d95365ca06ef"
FIELD = "Data.OnSelect.Actions[0].Recruited[0].m_CompanionBlueprint"
ABILITY = "90e59f4a4ada87243b7b3535a06d0638"
protocol = []


@contextmanager
def session(repo):
    with subprocess.Popen(["dotnet", MCP, "--repo", repo], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE) as proc:
        def rpc(method, params):
            request = dict(jsonrpc="2.0", id=len(protocol) + 1, method=method, params=params)
            proc.stdin.write(json.dumps(request).encode() + b"\n")
            proc.stdin.flush()
            response = json.loads(proc.stdout.readline())
            assert response["id"] == request["id"] and "error" not in response, response
            return response["result"]

        def call(expected=None, **args):
            result = rpc("tools/call", dict(name="pfkit_blueprints", arguments=args))["structuredContent"]
            assert str(repo).lower() not in json.dumps(result).replace("\\\\", "\\").lower()
            assert "runId" not in result
            if expected:
                assert not result["ok"] and result["error"]["code"] == expected, result
                protocol.append(dict(args=args, error=expected))
                return
            assert result["ok"], result
            data = result["data"]
            assert "runId" not in data
            protocol.append(dict(args=args, revision=data["revision"], count=len(data["items"])))
            return data

        try:
            rpc("initialize", dict(protocolVersion="2025-03-26", clientInfo=dict(name="test", version="1")))
            proc.stdin.write(b'{"jsonrpc":"2.0","method":"notifications/initialized"}\n')
            tools = rpc("tools/list", {})["tools"]
            entry = next(t for t in tools if t["name"] == "pfkit_blueprints")
            assert entry["annotations"]["readOnlyHint"]
            yield call
        finally:
            proc.stdin.close()
            assert proc.wait(timeout=15) == 0


def compare(call, game, action, term, **options):
    command = [sys.executable, SCRIPT, game, action, "--limit", "10"]
    for name, value in options.items():
        command.extend(["--" + name, value])
    expected = json.loads(subprocess.check_output(command + ["--", term]))
    options["query" if action == "search" else "guid"] = term
    actual = call(game=game, action=action, **options)
    assert actual.pop("seconds") >= 0 and expected.pop("seconds") >= 0
    assert actual == expected, (game, action)
    return actual


def state():
    files = [ROOT / "artifacts" / name for name in (
        "mcp/runs.json", "bridge/run.json", "blueprints/KM.sqlite", "blueprints/WOTR.sqlite")]
    processes = subprocess.check_output(["tasklist", "/FI", "IMAGENAME eq Wrath.exe", "/FO", "CSV"])
    return [(p.stat().st_mtime_ns, p.stat().st_size) if p.exists() else None for p in files], processes


before = state()
with session(ROOT) as call:
    def mechanics(query, game="WOTR"):
        return call(game=game, action="mechanics", query=query, limit=20)

    fighter, barbarian = mechanics("compare:20")["items"]
    assert fighter["mastery"] and not barbarian["mastery"]
    handlers = mechanics(fighter["implementation"])["items"]
    assert any("RuleAttackRoll" in h["evidence"][-1] and h["file"] for h in handlers)
    assert mechanics("find:counterattack")["items"][0]["evidence"]
    assert not mechanics("code:MissingClass000")["items"]
    assert mechanics("compare:20", "KM")["unknown"]
    for row, summary in zip(mechanics("formula:20")["items"], (fighter, barbarian), strict=True):
        for target in summary["targets"]:
            total = 0
            for attack in row["attacks"]:
                need = 21 + attack - target["ac"]
                hit = max(1, min(19, need)) / 20
                confirm = 1 if row["mastery"] else max(0, min(20, need + row["focus"])) / 20
                total += row["damage"] * (hit + min(0.1, hit) * confirm * (1 + row["mastery"]))
            assert round(total, 4) == target["expected"]

    for game in ("WOTR", "KM"):
        def classes(query, **args):
            return call(game=game, action="classes", query=query, **args)

        assert not classes("missing-class-001")["items"]
        fighter = classes("Воин")["items"]
        assert fighter and fighter == classes("Fighter")["items"]
        guid = fighter[0]["guid"]
        profile = classes(guid, limit=20)
        branch = guid + ":1"
        grants = classes(branch, limit=20)["items"]
        page = classes(branch, limit=1)
        assert page["remaining"] == len(grants) - 1 > 0
        call("invalid_cursor", game=game, action="classes", query=guid, cursor=page["next_cursor"])
        restored = page["items"][:]
        while page["next_cursor"]:
            page = classes(branch, cursor=page["next_cursor"], limit=2, revision=profile["revision"])
            restored.extend(page["items"])
        assert restored == grants and not page["remaining"]
        assert grants[0]["fieldPath"] and call(game=game, action="get", guid=grants[0]["source"])["items"]

    target = "9d0e8767d8ae4536b0667a9cb71644bc"
    request = dict(game="WOTR", action="project", project="TestCompanion", guid=target)
    links = call(**request)
    assert links == json.loads(subprocess.check_output([
        sys.executable, SCRIPT.with_name("project_links.py"), ROOT / "src/TestCompanion", target]))
    assert links["state"] == "runtime_candidate" and links["owner"] == "PathfinderTestCompanion"
    assert any(i["path"] == "Entry.cs" and i["field"] == "Id_MeetingNpc" for i in links["items"])
    assert any(i["role"] == "test" and i["path"] == "checks/CompanionChoice.ps1" for i in links["items"])
    for change in (dict(game="KM"), dict(project="../Token"), dict(direction="in")):
        call("invalid_arguments", **dict(request, **change))
    for game in ("KM", "WOTR"):
        found = compare(call, game, "search", "Благословение")
        assert found["items"]
        compare(call, game, "get", ABILITY, revision=found["revision"])
        compare(call, game, "refs", ABILITY)
        compare(call, game, "refs", "87b8c6270ea85c743afc734dfe99afee", direction="in")
        assert not compare(call, game, "get", "0"*32)["items"]
    duplicate = compare(call, "KM", "get", "aa923e78e9b6d384cac10e10c48ef3b0")
    assert len(duplicate["items"]) == 2 and duplicate["partial"]
    request = dict(game="WOTR", action="refs", guid=UNIT, direction="in", limit=20)
    page = call(**request)
    cursor = page["next_cursor"]
    assert cursor
    call("invalid_cursor", **dict(request, game="KM", cursor=cursor))
    call("stale_revision", **request, revision="0"*64)
    for change in [dict(game="other"), dict(limit=21), dict(depth=6), dict(guid="bad"),
                   dict(direction="both"), dict(path="test"), dict(revision="bad")]:
        call("invalid_arguments", **dict(request, **change))
    call("invalid_arguments", game="KM", action="search", query="x"*257)
    call("invalid_arguments", game="KM", action="get", guid=ABILITY, direction="out")
    for _ in range(100):
        assert len(page["items"]) <= 20
        if any(r["source"] == ANSWER and r["field"] == FIELD for r in page["items"]):
            break
        assert page["next_cursor"]
        page = call(**request, cursor=page["next_cursor"], revision=page["revision"])
    else:
        raise AssertionError("Recruit answer missing")
    assert any(r["target"] == UNIT and r["field"] == FIELD
               for r in compare(call, "WOTR", "refs", ANSWER)["items"])
assert state() == before
with TemporaryDirectory() as temp:
    repo = Path(temp)
    folder = repo / "src/Metadata"
    folder.mkdir(parents=True)
    for name in ("api.py", "blueprints.py"):
        shutil.copy(SCRIPT.parent / name, folder)
    with session(repo) as call:
        call("index_unavailable", game="KM", action="get", guid=ABILITY)
    assert not (repo / "artifacts/blueprints").exists()
    assert not (repo / "artifacts/mcp/runs.json").exists()
(ROOT / "artifacts/blueprints/mcp-protocol.json").write_text(json.dumps(protocol, indent=2))
print("PASS CLI parity, recruit links, limits, revisions, empty cache and unchanged run state", len(protocol))

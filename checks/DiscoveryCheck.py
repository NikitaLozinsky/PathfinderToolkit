"""Live local indexes and isolated stdio failure tests, without the game."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/Metadata"))
from discovery import lookup

CLIENT = ROOT / "src/Client/bin/Release/net8.0-windows/Client.dll"
MCP = ROOT / "src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll"
GUID = "2d81362af43aeac4387a3d4fced489c3"
QUERIES = ["Огненный шар", "RuleAttackRoll", GUID]


def cli(game, query, cwd):
    return json.loads(subprocess.check_output(["dotnet", CLIENT, "search", game, query], cwd=cwd))


def server(repo):
    return subprocess.Popen(["dotnet", MCP, "--repo", repo], stdin=subprocess.PIPE, stdout=subprocess.PIPE)


def call(proc, i, **args):
    send(proc, id=i, method="tools/call", params={"name":"pfkit_search", "arguments":args})


def send(proc, **body):
    proc.stdin.write(json.dumps(dict(jsonrpc="2.0", **body)).encode() + b"\n")
    proc.stdin.flush()


def receive(proc):
    msg = json.loads(proc.stdout.readline())
    return msg["id"], msg["result"]["structuredContent"]


def finish(proc):
    proc.stdin.close()
    assert proc.wait(timeout=15) == 0


for game in ("KM", "WOTR"):
    expected = [cli(game, q, ROOT) for q in QUERIES]
    assert all(not x["partial"] and "Users" not in json.dumps(x) for x in expected)
    assert any(r["id"][-1] == GUID and r["file"] for r in expected[0]["results"])
    assert any("::.ctor(" in r.get("signature", "") for r in expected[1]["results"])
    assert any(r.get("target") == GUID and r.get("field") for r in expected[2]["results"])
    assert not lookup(game, "NoSuchSymbol_xyz421")["results"]
    assert lookup(game, GUID, "blueprints", 1, 2)["results"][0]["match"] == "reference"
    partial = lookup(game, QUERIES[0], override={"story": ROOT / "absent.sqlite"})
    assert partial["partial"] and partial["sources"]["story"] == "missing" and partial["results"]
    print(game, "PASS CLI")
    if "--cli" in sys.argv:
        continue
    proc = server(ROOT)
    for i,q in enumerate(QUERIES):
        call(proc,i,game=game,query=q)
    replies = dict(receive(proc) for _ in QUERIES)
    for i, reference in enumerate(expected):
        assert replies[i]["ok"], replies[i].get("error")
        assert replies[i]["data"] == reference
    for bad in ({"source":"../"}, {"path":"C:/"}, {"limit":21}, {"game":"OTHER"}):
        call(proc,5,**{"game":game,"query":"abc",**bad})
        assert receive(proc)[1]["error"]["code"] == "invalid_arguments"
    call(proc,6,game=game,query=GUID)
    finish(proc)
    print(game, "PASS MCP")

if "--cli" not in sys.argv:
    with tempfile.TemporaryDirectory() as tmp:
        script = Path(tmp) / "src/Metadata/discovery.py"
        script.parent.mkdir(parents=True)
        script.write_text("import sys,time\nif sys.argv[-1]=='slow': time.sleep(30)\nprint('{}')")
        proc = server(tmp)
        call(proc,1,game="KM",query="slow")
        send(proc,method="notifications/cancelled",params={"requestId":1})
        call(proc,2,game="KM",query="fast")
        assert receive(proc)[0] == 2
        call(proc,3,game="KM",query="slow")
        assert receive(proc)[1]["error"]["code"] == "timeout"
        call(proc,4,game="KM",query="slow")
        finish(proc)
    proc = server(ROOT)
    call(proc,7,game="KM",query=GUID)
    assert receive(proc)[1]["ok"]
    finish(proc)
    print("PASS cancel timeout EOF reconnect")

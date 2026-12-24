"""No game, compiler or real project writes required."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/Metadata"))
from project_links import bp, trace

with TemporaryDirectory() as tmp:
    root = Path(tmp)
    flag, answer = "1"*32, "2"*32

    def write(path, obj):
        (root / path).write_text(json.dumps(obj), encoding="utf8")

    write("Info.json", dict(Id="Example", Version="1.0"))
    write("Answer.jbp", {"AssetId": answer, "Data": {"$type": "demo, BlueprintAnswer",
          "OnSelect": {"Actions": [{}, {"m_flag": "!bp_"+flag}]}, "Description": "text !bp_"+flag}})
    write("Flag.jbp", {"AssetId": flag, "Data": {"$type": "demo, BlueprintUnlockableFlag"}})
    (root / "FlowTests.cs").write_text('AssertFlag("'+flag+'");')
    with patch.object(bp, "query", return_value=dict(revision="a"*64, partial=False, items=[])):
        before = trace(root, flag)
        edge, test = before["items"]
        assert edge["field"] == "Data.OnSelect.Actions[1].m_flag" and edge["source"] == answer
        assert edge["impact"] == "breaks_on_delete" and test["role"] == "test"
        assert before["definitions"][0]["path"] == "Flag.jbp"
        (root / "Flag.jbp").unlink()
        after = trace(root, flag)
        assert after["state"] == "missing" and after["items"][0]["impact"] == "broken"
        assert before["sourceRevision"] != after["sourceRevision"]
        write("Broken.jbp", [])
        assert trace(root, flag)["state"] == "unknown"
        (root / "Broken.jbp").unlink()
        obj = dict(key="Flag", guid=flag, names=["DemoFlag"], retired=False)
        write("blueprint-ids.json", dict(schema=1, owner="Example", objects=[obj]))
        assert trace(root, flag)["state"] == "runtime_candidate"
        assert trace(root, flag, 1)["truncated"]
        write("blueprint-ids.json", dict(schema=1, owner="Example", objects=[obj, obj]))
        assert trace(root, flag)["state"] == "conflict"
    with patch.object(bp, "CACHE", root / "missing"):
        assert trace(root, answer)["partial"]
print("PASS answer to flag, removal, tests, dynamic, conflict and partial input")

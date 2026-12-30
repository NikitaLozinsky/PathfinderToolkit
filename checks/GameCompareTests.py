"""Local acceptance for the read-only KM/WotR comparison, using real indexes."""
from pathlib import Path
import sqlite3
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/Metadata"))
import game_compare as gc


def main():
    guid = "2d81362af43aeac4387a3d4fced489c3"
    forward = gc.compare("KM", "Fireball", "BlueprintAbility")
    reverse = gc.compare("WOTR", guid.upper())
    for report in (forward, reverse):
        assert report["compatibility"] == "unverified" and report["right"]["reason"] == "guid"
        assert all(report["match"].values())
        assert report["diff"]["fields"]["changed"] and report["diff"]["signatures"]["leftOnly"]
        for k in ("left", "right"):
            side = report[k]
            record = side["record"]
            assert side["status"] == "ok" and record["identity"] == [side["game"], guid]
            assert side["revision"] and record["installedBuild"] and record["api"]["status"] == "current"
            assert record["translations"]["m_DisplayName"]["ru"] == "Огненный шар"
            assert record["translations"]["m_DisplayName"]["en"] == "Fireball"
    assert reverse["right"]["record"] == forward["left"]["record"]
    assert reverse["diff"]["signatures"]["leftOnly"] == forward["diff"]["signatures"]["rightOnly"]
    wrong = gc.compare("KM", "PuzzleDoor")
    assert wrong["match"]["sameName"] and wrong["right"]["reason"] == "name_only"
    assert wrong["compatibility"] == "type_conflict" and not wrong["match"]["sameClass"]
    assert gc.compare("WOTR", "01_DevouredByDarkness")["left"]["status"] == "ambiguous"
    assert gc.compare("KM", guid, forced="0" * 32)["right"]["status"] == "not_found"
    with patch.object(gc.discovery, "snapshot", return_value=({}, "missing")):
        assert gc.compare("KM", guid)["left"]["status"] == "unavailable"
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE nodes(id,name,kind,file)")
        db.executemany("INSERT INTO nodes VALUES(?,?,?,?)",
                       [(str(i), "X", "A.X_2" if i == 5 else "Y.X32", "") for i in range(25)])
        reason, found = gc.match(db, dict(id=guid, name="X", kind="X_2"))
        assert reason == "name_type" and [r["id"] for r in found] == ["5"]
        assert len(gc.candidates(db, "X")) == gc.LIMIT + 1
    print("PASS Fireball both directions, PuzzleDoor conflict, ambiguity, missing target/index, exact type")


if __name__ == "__main__":
    main()

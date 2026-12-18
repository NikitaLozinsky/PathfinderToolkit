"""Exercise publication against a temporary KM snapshot and a real translation change."""
from contextlib import closing
import json
import os
from pathlib import Path
import shutil
import sqlite3
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/Metadata"))
import refresh as r
from discovery import lookup

game = "KM"
paths, rev = r.snapshot(game)
assert rev != "external"
with TemporaryDirectory() as tmp:
    root = Path(tmp)
    base = root / game
    stage = base / rev
    stage.mkdir(parents=True)
    loc = root / "Kingmaker_Data/StreamingAssets/Localization"
    shutil.copytree(r.api.managed(game).parent / "StreamingAssets/Localization", loc)
    with closing(sqlite3.connect(paths["story"].as_uri()+"?mode=ro", uri=True)) as db:
        key, text = db.execute("select key,ru from texts where length(ru) between 5 and 80 limit 1").fetchone()
    for file in loc.glob("ruRU*.json"):
        raw = json.loads(file.read_bytes())
        for item in raw["strings"]:
            if item["Key"] == key:
                item["Value"] = "Проверка замены перевода"
                file.write_text(json.dumps(raw),encoding="utf8")
                break
        else:
            continue
        break
    else:
        raise AssertionError("translation missing")
    for name in ("blueprints","story","localization"):
        shutil.copyfile(paths[name], stage / name)
    pointer = base / "current.json"
    before = {"blueprints":{"bp.sqlite":"stable"}, "story":{"ru":"old"}, "localization":{"ru":"old"}}
    after = {**before,"story":{"ru":"new"},"localization":{"ru":"new"}}
    pointer.write_text(json.dumps(dict(game=game,revision=rev,files={k:rev for k in before},inputs=before)))
    initial = pointer.read_bytes()
    with patch.dict(os.environ, {"KM_PATH":tmp}), patch.object(r.api,"database",return_value=root/"KM-api.sqlite"), patch.object(r,"fingerprints",return_value=after):
        assert set(r.refresh(game)) == {"story","localization"}
        with patch.object(r,"rebuild",side_effect=KeyboardInterrupt):
            try:
                r.refresh(game,True)
            except KeyboardInterrupt:
                pass
            else:
                raise AssertionError("expected cancellation")
        assert initial == pointer.read_bytes() and lookup(game,text,"localization")["results"]
        with patch.object(r,"rebuild"), patch.object(r,"fingerprints",side_effect=[after,before]):
            try:
                r.refresh(game,True)
            except RuntimeError as e:
                assert "Inputs changed" in str(e)
            else:
                raise AssertionError("unstable publication")
        with (base/"update.lock").open("a+b") as lock:
            r.msvcrt.locking(lock.fileno(),r.msvcrt.LK_NBLCK,1)
            try:
                r.refresh(game,True)
            except OSError:
                pass
            else:
                raise AssertionError("missing writer lock")
        assert pointer.read_bytes() == initial
        r.refresh(game, True)
        assert not r.refresh(game, True)
        assert (base/"previous.json").read_bytes() == initial
        new, revision = r.snapshot(game)
        assert revision != rev and new["blueprints"] == stage / "blueprints"
        assert lookup(game,"Проверка замены перевода","story")["results"]
        with closing(sqlite3.connect(new["story"].as_uri()+"?mode=ro", uri=True)) as db:
            assert db.execute("select ru from texts where key=?", (key,)).fetchone()[0] == "Проверка замены перевода"
        with patch.object(r, "inputs", return_value=before):
            r.refresh(game, rollback=True)
        assert initial == pointer.read_bytes() and lookup(game,text,"localization")["results"]
print("PASS translation, cancellation, input race, writer lock, retry and no-op")

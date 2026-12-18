"""Compare two hash-addressed copies. The CLI and offline guide share save.js."""
from contextlib import closing
from pathlib import Path
import argparse
import hashlib
import json
import re
import sqlite3
import subprocess

from discovery import api, snapshot


def copy_path(game, digest):
    if not re.fullmatch("[a-fA-F0-9]{64}", digest):
        raise ValueError("Укажите полный SHA256 копии из каталога")
    root = api.ROOT / ("artifacts/saves" if game == "WOTR" else "artifacts/kingmaker/saves")
    path = root / (digest.upper() + ".zks")
    if path.resolve() != path.absolute() or not path.is_file() or path.stat().st_size > 256 * 1048576:
        raise ValueError("Недоступная копия или ссылка")
    return path


def compare(game, first, second):
    paths = [copy_path(game, x) for x in (first, second)]
    proc = subprocess.run(["node", Path(__file__).with_name("compare.cjs"), game, *paths],
                          capture_output=True, encoding="utf8", timeout=90)
    if proc.returncode:
        raise ValueError(proc.stderr.strip())
    result = json.loads(proc.stdout)
    sources, result["revision"] = snapshot(game)
    result["game"] = game
    with closing(sqlite3.connect(sources["story"].as_uri()+"?mode=ro", uri=True)) as db:
        def describe(uid):
            row = db.execute("select name,kind,file from objects where id=? and not deleted", (uid,)).fetchone()
            if not row:
                return {"id":uid,"unknown":True}
            text = db.execute("""select coalesce(ru,en) from texts where src=?
                order by path like '%.Name' desc,path like '%.Text' desc,path limit 1""", (uid,)).fetchone()
            return dict(id=uid,name=row[0],kind=row[1],file=row[2],text=text[0] if text else None)

        for item in result["changes"]:
            item.update(describe(item["id"]))
            checks = db.execute("""select src,component,path from links where dst=? and rel='condition'
                                    order by src,path""", (item["id"],))
            item["checks"] = [dict(**describe(i),component=c,path=p) for i,c,p in checks]
    for path in paths:
        with path.open("rb") as stream:
            if hashlib.file_digest(stream,"sha256").hexdigest()!=path.stem.lower():
                raise ValueError("Копия изменилась во время сравнения")
    result["limits"] = "null означает отсутствие записи. Не проверены условия текущей сцены и модификации."
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("game",choices=["KM","WOTR"])
    parser.add_argument("before")
    parser.add_argument("after")
    args = parser.parse_args()
    try:
        print(json.dumps(compare(args.game,args.before,args.after),ensure_ascii=False))
    except (OSError,ValueError,sqlite3.Error,subprocess.TimeoutExpired) as exc:
        parser.error(str(exc))

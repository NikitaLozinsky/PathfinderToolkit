"""Validate each offline dossier against the current source databases and raw game files."""
from collections import defaultdict
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src/Metadata"))
import companion as c


def page(path):
    raw = path.read_text(encoding="utf8")
    return json.JSONDecoder().raw_decode(raw,raw.index("const data=")+len("const data="))[0]


def audit(game):
    paths, revision = c.snapshot(game)
    root = Path(os.environ[game+"_BLUEPRINTS"])
    routes = c.guides(game)
    with closing(sqlite3.connect(paths["story"].as_uri()+"?mode=ro",uri=True)) as db:
        source = {i:(k,f) for i,k,f in db.execute("select id,kind,file from objects where not deleted and file is not null")}
        by_unit, edges, parents = defaultdict(set), defaultdict(set), defaultdict(list)
        for i,x,rel,p,op,flow in db.execute("select * from links"):
            if i not in source:
                continue
            if rel=="speaker" and source[i][0]=="BlueprintCue":
                by_unit[x].add(i)
            if flow and x in source:
                parents[x].append(i)
            if rel in ("action","condition","objective"):
                edges[i].add((x,rel,p,op))
        strings = {(i,p,k):ru or en for i,p,k,ru,en in db.execute("select * from texts")}
    with closing(sqlite3.connect(paths["localization"].as_uri()+"?mode=ro",uri=True)) as db:
        loc = dict(db.execute("select key,coalesce(ru,en) from translations"))
    with closing(sqlite3.connect(paths["blueprints"].as_uri()+"?mode=ro",uri=True)) as db:
        units = dict(db.execute("select id,file from nodes where kind like '%BlueprintUnit'"))
    for token,*_ in c.roster(game):
        data=page(c.DIRECTORY/game/(token+".html"))
        assert data["revision"]==revision and data["game"]==game and data["token"]==token, token
        groups, records = data["sections"],data["records"]
        assert data["anchor"] in groups["units"] and data["guide"]==routes.get(token,[]), token
        for i in groups["units"]:
            assert units[i]==records[i]["file"]
        expected=set().union(*(by_unit[i] for i in groups["units"]))
        spoken=set(groups["speech"])
        assert spoken<=expected and spoken.isdisjoint(groups["mentions"])
        assert all(records[i].get("speaker") not in groups["units"] for i in expected-spoken)
        roots=c.walk(spoken,parents)
        dialogs={i for i in roots if source[i][0]=="BlueprintDialog"}
        assert dialogs<=set(groups["scenes"]+groups["dialogue"])
        ids={i for step in data["guide"] for i in step["ids"]}
        for i in set().union(*groups.values(),ids):
            r=records[i]
            assert not r.get("unverified"), (token,i)
            if i in groups["units"]:
                continue
            assert source[i][1]==r["file"],(token,i)
            assert edges[i]<={tuple(x) for x in r.get("links",[])}, (token,i)
            for p,v,k in r.get("texts",[]):
                assert v==strings.get((i,p,k)) or v==loc.get(k),(token,i,p)
        for i in spoken|ids|set(groups["quests"]+groups["goals"]+groups["locations"]+groups["camp"]+groups["endings"]):
            raw=json.loads((root/records[i]["file"]).read_bytes())
            assert (raw.get("AssetId") if game=="WOTR" else raw["m_AssetGuid"])==i,(token,i)
            a=raw.get("Data",raw)
            for key,value in records[i].get("logic",{}).items():
                assert a[key]==value
            if i in spoken:
                speaker=a["Speaker"]
                assert not speaker.get("NoSpeaker") and records[i]["speaker"] in str(speaker.get("m_Blueprint",speaker.get("Blueprint")))
            for field,unit in records[i].get("parts",{}).items():
                obj=a if field=="FirstPhrase" else a["Responses"][int(field[10:-1])]
                assert unit in str(obj.get("m_Unit",obj.get("Unit"))),(token,i,field)
        for i in groups["locations"]:
            assert any(x[3]=="UnlockLocation" for x in edges[i])
        for i in groups["goals"]:
            assert any(any(x[0]==i and x[1]=="objective" for x in edges[j]) for j in groups["quests"])
        if data["guide"]:
            assert any(records[i]["kind"]=="Answer" for i in ids)
        yield dict(game=game,token=token,revision=revision,dialogs=len(dialogs),steps=len(data["guide"]),
                   evidence=len(ids),**{k:len(v) for k,v in groups.items()})


if __name__=="__main__":
    rows=[]
    for g in c.ROSTER:
        for row in audit(g):
            print(row["token"],row["speech"],row["quests"],row["steps"],row["evidence"],flush=True)
            rows.append(row)
    c.save(c.DIRECTORY/"audit.json",json.dumps(rows,indent=2))
    print("PASS",len(rows),"dossiers",sum(x["steps"] for x in rows),"steps")

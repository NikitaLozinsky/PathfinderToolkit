"""12.2.1 acceptance using installed KM and WOTR snapshots. No game or save writes."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/Metadata"))
from companion import dossier, walk, render, catalog

for game,alias,anchor,quest,location in [
    ("KM","Амири","b3f29faef0a82b941af04f08ceb47fa2","Покажи, чего стоишь","Логово Потрошилы"),
    ("WOTR","Камелия","397b090721c41044ea3220445300e1b8","Благородный порыв","Особняк Гвермов")
]:
    data = dossier(game,alias)
    records, groups = data["records"], data["sections"]
    assert data["anchor"] == anchor and anchor in groups["units"]
    assert any(records[i].get("title")==quest for i in groups["quests"])
    assert all(records[i].get("speaker") in groups["units"] for i in groups["speech"])
    assert all(not records[i].get("unverified") and records[i]["file"] for i in groups["speech"])
    assert set(groups["mentions"]).isdisjoint(groups["speech"])
    assert any(records[i].get("speaker") and records[i]["speaker"] not in groups["units"] for i in groups["mentions"])
    assert any(records[i].get("texts") for i in groups["endings"])
    reverse = {i:r.get("before",[]) for i,r in records.items()}
    assert any(records[j]["kind"]=="Dialog" for i in groups["speech"] if records[i].get("texts") for j in walk([i],reverse))
    assert len([i for i in records if records[i]["name"]=="Cue_0001"]) > 1
    def actions(section,op):
        return [(i,x) for i in groups[section] for x,rel,_,c in records[i].get("links",[]) if rel=="action" and c==op]
    assert any(records.get(x,{}).get("title")==location for i,x in actions("locations","UnlockLocation"))
    if game=="KM":
        assert "recruitment" not in groups
        assert not groups["romance"]
        assert any(records.get(x,{}).get("name")=="AmiriPartFinished" for i,x in actions("references","UnlockFlag"))
    else:
        menu, invite, yes, leave, fork, ask, agree, stop, unit = groups["recruitment"]
        assert unit == anchor and records[menu]["after"][3:5] == [invite, leave]
        assert records[invite]["after"] == [yes] and records[yes]["after"] == [menu]
        assert records[leave]["after"] == [fork] and records[fork]["after"] == [ask, stop]
        assert records[ask]["after"] == [agree] and records[agree]["after"] == [stop]
        assert any(x == invite and op == "AnswerSelected" for x,_,_,op in records[ask]["links"])
        assert any(x == unit and path == "$.Data.OnStop.Actions[0].Recruited[0].m_CompanionBlueprint"
                   for x,_,path,_ in records[stop]["links"])
        assert all(records[x]["recruitment"] for x in groups["recruitment"])
        starts = [(records[i]["name"],records[x]["name"]) for i,x in actions("romance","StartEtude") if x in records]
        for answer in ("Answer_0070","Answer_0072"):
            assert (answer,"CamelliaRomance_PreStart") in starts
        assert ("Cue_0062","CamelliaRomance_Start") in starts
        for answer,neg in (("Answer_0052",True),("Answer_0060",False)):
            row = next(r for r in records.values() if r["file"].endswith("/CompanionDialogues/Camelia/"+answer+".jbp"))
            logic = row["logic"]["ShowConditions"]
            assert logic["Operation"]=="And"
            checks = logic["Conditions"]
            assert any(c["$type"].endswith("PcMale") and not c["Not"] for c in checks)
            flags = {data["labels"].get(c["m_Etude"][4:]):c["Not"] for c in checks if c.get("Playing")}
            assert flags["CamelliaRomance_CamelliaQ1_HadSex"] == neg
            assert not flags["CamelliaRomance_PreStart"] and not flags["Chapter03"]
    print(game,len(groups["speech"]),"PASS",render(data))
catalog()

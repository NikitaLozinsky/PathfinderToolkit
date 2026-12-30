"""Companion dossiers from the selected game's immutable story graph."""
import argparse
from functools import lru_cache
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
from tempfile import NamedTemporaryFile

from discovery import api, snapshot, schema, SCHEMAS

# The first token is the unit's internal name. Other spellings are used by quest designers.
ROSTER = {
    "KM": """Amiri Амири
Ekun Экандейо Экун Экан Ekundayo
Harrim Харрим
Jaethal Джейтал
Jubilost Джубилост
Kalikke Каликке
Kanerah Канера
Linzi Линдзи
NokNok Нок-Нок
Octavia Октавия
Regongar Регонгар
Tristian Тристиан
Valerie Валери
MaegarVarn Маэгар Варн Maegar Varn Мейгар МаэгарВарн
CephalLorentus Сепал Лорентус Цефал СепалЛорентус
Tartuccio Тартуччио Тартуччо
Tartuk Тартук
Nyrissa Нирисса
WillasGunderson Виллас Гундерсон ВилласГундерсон Gunderson""",
    "WOTR": """Camelia Камелия Camellia
Arueshalae Арушалай Арушалая
Daeran Дейран
Ember Уголёк Уголек
Finnean Финнеан
Galfrey Голфри
Greybor Грейбор Grimbor
Lann Ланн
Nenio Нэнио Ненио
Regill Регилл
Seelah Сиила
SosielVaenic Зосиэль Sosiel
Trever Тревер
Ulbrig Ульбриг
Wenduag Вендуаг
Woljif Вольжиф
Ciar Киар
Delamere Деламер
Kestoglyr Кестоглир
Staunton Стонтон
Rekarth Рекарт
Sendri Сендри
Penta Пента
AzataDragonUnit Айву Aivu
Nocticula Ноктикула
Vellexia Веллексия Velexia
FulsomeQueen ГнуснаяЦарица
Glowworm БезумныйСветлячок"""
}
SPECIAL = {"Nyrissa":"Nyrissa","WillasGunderson":"WillasGunderson","Nocticula":"Nocticula",
           "Vellexia":"Vellexia_Default","FulsomeQueen":"FulsomeQueen","Glowworm":"TTD_Fey"}
DISPLAY = {"WillasGunderson":"Виллас Гундерсон","FulsomeQueen":"Гнусная царица",
           "Glowworm":"Безумный светлячок","CephalLorentus":"Сепал Лорентус","MaegarVarn":"Маэгар Варн"}


def decisions(game, token):
    result = []
    for path in sorted(Path(__file__).parent.glob(f"decisions_{game}*.json")):
        for pair in json.loads(path.read_bytes()).get(token, []):
            if not all(pair.get(k) for k in ("bad", "good", "proof", "step", "reason", "repair")):
                raise ValueError(f"Неполное решение {token} в {path.name}")
            result.append(pair)
    return result


def guides(game):
    result = {}
    for path in sorted(Path(__file__).parent.glob(f"romance_{game}*.json")):
        for token, steps in json.loads(path.read_bytes()).items():
            if token in result or not steps or token not in {row[0] for row in roster(game)}:
                raise ValueError(f"Проверь имя и маршрут {token} в {path.name}")
            for step in steps:
                if not step["title"] or not step["text"] or not step["ids"]:
                    raise ValueError(f"Неполный шаг {token}")
                if any(k not in step["ids"] or v not in step["ids"] for k,v in step.get("alternatives",{}).items()):
                    raise ValueError(f"Неизвестный вариант ответа {token}")
            result[token] = steps
    return result

# KM stores all these quests in CompanionQuests without a companion field.
TWINS = "Errand_SweetTooth Q1_TT_DoingItWrong Q2_TT_OnPrinciple Q3_TT_Equilibrium"
KM_QUESTS = {
    "Ekun": "Q1_A_Feast_For_A_Friend Q2_Burying_The_past",
    "Jaethal": "Q1_Investigate_My_Death Q2_Follow_My_Shadow Q3_Reveal_My_Destiny",
    "Jubilost": "Q1_Price_of_Curiosity Q2_Door_to_Nowhere",
    "Kalikke": TWINS, "Kanerah": TWINS,
    "NokNok": "Q1_GoblinTrouble_quest Q2_LamashtuShrines_quest Q3_KingRevenge_quest",
    "Octavia": "Oct_Reg_Q2_Justice", "Regongar": "Oct_Reg_Q2_Justice",
    "Tristian": "KingdomOfTheCleansed Q2_SavingGrace_Quest",
    "Valerie": "ChosenOfShelyn_Quest Q2_BurningBridges JudgementOfTheGods_quest",
}
WOTR_QUESTS = {
    "Ulbrig": "Shifter_Q1_quest Shifter_Q2_quest Shifter_Q3_quest Errand_Shifter_AfterQ1 Errand_Shifter_AfterQ2",
    "Regill": "HellknightsUnderAttack_quest",
    "Daeran": "SaveTheCount_c1_errand",
}


def roster(game):
    return [row.split() for row in ROSTER[game].splitlines()]


def normalize(name):
    return re.sub(r"[\s_-]", "", name.casefold().replace("ё", "е"))


def walk(starts, graph):
    seen = set(starts)
    todo = deque(seen)
    while todo:
        for i in graph.get(todo.popleft(), ()):
            if i not in seen:
                seen.add(i)
                todo.append(i)
    return seen


def camelia_recruitment(root, records):
    # The annotations describe this particular script, including action order.
    folder = "blueprints/World/Dialogs/c0/CavesUnderKenabres/MeetCamelia/"
    notes = {
        "AnswersList_0009": "Найм запускает завершение разговора. Data.Answers[3] предлагает вступить в отряд, а [4] ведёт к действию Recruit. Это альтернативные ответы, а не два обязательных шага.",
        "Answer_0020": "Вопрос о присоединении. OnSelect.Actions пуст. DialogController записывает выбор в Player.Dialog.SelectedAnswers и переходит по NextCue.Cues[0] к Cue_0021.",
        "Cue_0021": "Камелия соглашается. Answers[0] возвращает к AnswersList_0009. Состав группы ещё не изменился.",
        "Answer_0022": "Завершение разговора. OnSelect.Actions пуст. DialogController.SelectNextCue читает NextCue.Cues[0] → Cue_0023.",
        "Cue_0023": "Continue.Strategy = First. CueSelection.Select выбирает первый доступный узел. Если вопрос о найме уже задан, переход сразу к Cue_0026. Иначе сначала Cue_0024.",
        "Cue_0024": "Conditions.Conditions[0] — AnswerSelected для Answer_0020 с Not=true и CurrentDialog=false. Проверяется история игрока. Если ответа в ней нет, звучит дополнительное приглашение. Continue.Cues[0] → Cue_0025.",
        "Cue_0025": "Согласие по второму пути. Continue.Cues[0] → Cue_0026. Обе ветки сходятся до найма.",
        "Cue_0026": "При смене CurrentCue DialogController запускает OnStop.Actions[0] — Recruit. Говорит Аневия. Цель задаёт Recruited[0].m_CompanionBlueprint. NPCUnit — UnitFromSpawner, AddToParty=true, MustBeInParty=false. DealDamage в OnRecruit относится к сцене.",
        "Camelia_Companion": "Первичный найм. Recruit.SwitchToCompanion → GameHelper.RecruitNPC → EntityCreationController.RecruitNPC → Player.AddCompanion. Состояние InParty и запись в PartyCharacters. Для проверки экземпляра в party_state сопоставьте gameId и instance. Общий предмет Body.m_PrimaryHand — ColdIronRapier. Prefab и объект сцены требуют отдельной проверки.",
    }
    digest = hashlib.sha256()
    result = {}
    for name, note in notes.items():
        base = "blueprints/Units/Companions/Camelia/" if name == "Camelia_Companion" else folder
        file = base + name + ".jbp"
        path = root / file
        if not path.resolve().is_relative_to(root):
            raise ValueError("outside dump")
        raw = json.loads(path.read_bytes())
        guid = raw["AssetId"]
        row = records.get(guid, {})
        if row.get("file") != file or row.get("unverified"):
            raise ValueError(file)
        digest.update(json.dumps(raw, sort_keys=True).encode())
        result[guid] = note
    if digest.hexdigest() != "7ede1f7abaed1525327581842c84a7b1cf7bccf986d8d4a3f0df2b335d459143":
        raise ValueError("MeetCamelia")
    return result


def dossier(game, query):
    paths, revision = snapshot(game)
    root = Path(os.environ[game + "_BLUEPRINTS"]).resolve()
    with closing(sqlite3.connect(":memory:", uri=True)) as db:
        for source, alias in (("story","s"), ("localization","l"), ("blueprints","b")):
            path = paths[source]
            with closing(sqlite3.connect(path.as_uri()+"?mode=ro", uri=True)) as check:
                if schema(check) != SCHEMAS[source][2 if game=="KM" else 3]:
                    raise ValueError("Unexpected schema: " + source)
            db.execute("attach ? as "+alias, (path.as_uri()+"?mode=ro",))
        units = {i:(n,f) for i,n,f in db.execute("select id,name,file from nodes where kind like '%BlueprintUnit' and file is not null")}
        for aliases in roster(game):
            token, title, *other = aliases
            canonical = SPECIAL.get(token, token if token == "AzataDragonUnit" else token + "_Companion")
            anchors = [i for i,(n,f) in units.items() if n.casefold() == canonical.casefold()]
            if normalize(query) in map(normalize, aliases+[canonical]+anchors):
                break
        else:
            raise ValueError("Неизвестный спутник. Используй --list для выбранной игры.")
        if len(anchors) != 1:
            raise ValueError("Неоднозначный или отсутствующий основной юнит " + canonical)
        anchor = anchors[0]
        steps = guides(game).get(token, [])
        evidence = {uid for step in steps for uid in step["ids"]}
        pairs = decisions(game, token)
        evidence.update(p[key] for p in pairs for key in ("bad", "good"))
        names = [a.lower() for a in aliases if a.isascii()]
        forms = {i for i,(n,f) in units.items() if any(n.lower().startswith(a+"_") or
                 n.lower().endswith("_"+a+"_companion") or n.lower().startswith(a+"level") for a in names)}
        forms.add(anchor)
        if token=="Nyrissa":
            forms.update(i for i,(n,_) in units.items() if "Nyrissa" in n and "Sister" not in n)
        if token=="Vellexia":
            forms.update(i for i,(n,_) in units.items() if n.startswith("Vellexia") and "Cambion" not in n)
        if game=="WOTR" and token in ("Galfrey","Arueshalae"):
            variants = ("QueenGalfrey","QueenGalfrey_DrezenCapital","LichGalfrey_Companion") if token=="Galfrey" else ("EvilArueshalae_Companion",)
            forms.update(i for i,(n,f) in units.items() if n in variants)
        objects = {i:(n,k,f) for i,n,k,f in db.execute("select id,name,kind,file from objects where not deleted and file is not null")}
        for i in forms:
            objects[i] = units[i][0],"BlueprintUnit",units[i][1]
        missing = evidence - objects.keys()
        if missing:
            raise ValueError(f"{token}: отсутствуют или удалены узлы маршрута {sorted(missing)}")
        def named(i):
            name,kind,file = objects[i]
            return any(a in name.lower().replace("remember", "") or "/"+a+"/" in file.lower() for a in names)
        def kind(i):
            return objects[i][1]
        selected = (KM_QUESTS if game=="KM" else WOTR_QUESTS).get(token,"").split()
        quests = {i for i in objects if kind(i)=="BlueprintQuest" and (named(i) or objects[i][0] in selected)}
        markers = {i for i in objects if kind(i) in ("BlueprintEtude","BlueprintUnlockableFlag","BlueprintCompanionStory","BlueprintRomanceCounter") and named(i)}
        romance = {i for i in markers if any(a+"romance" in normalize(objects[i][0]) or
                   "romance"+a in normalize(objects[i][0]) for a in names)}
        outgoing, incoming, links = defaultdict(list), defaultdict(list), defaultdict(list)
        speakers, banter, participation = {}, defaultdict(dict), set()
        goals, triggers, changes, openings = set(), set(), set(), set()
        for src,dst,rel,path,component,flow in db.execute("select * from links"):
            if src not in objects:
                continue
            if flow:
                if dst in objects:
                    outgoing[src].append(dst)
                    incoming[dst].append(src)
                continue
            if rel == "speaker" and kind(src)=="BlueprintCue":
                speakers[src] = dst
            if dst in forms:
                participation.add(src)
                if kind(src)=="BlueprintBarkBanter" and path.endswith((".Unit",".m_Unit")):
                    response = re.search(r"Responses\[(\d+)\]", path)
                    banter[src]["Responses["+response[1]+"]" if response else "FirstPhrase"] = dst
            if src in quests and rel=="objective" and dst in objects:
                goals.add(dst)
            if component == "UnlockLocation" and rel=="action":
                openings.add(src)
            if dst in romance and rel=="action":
                triggers.add(src)
            if dst in markers and rel in ("action","condition"):
                changes.add(src)
            if rel in ("action","condition","speaker","listener","objective") or dst in forms or dst in markers:
                links[src].append((dst,rel,path,component))
        spoken = {i for i,u in speakers.items() if u in forms}
        dialogs = {i for i in objects if kind(i)=="BlueprintDialog" and named(i)}
        for i, in db.execute("select e.dst from edges e join nodes n on n.id=e.dst where e.src=? and n.kind like '%BlueprintDialog'",(anchor,)):
            if i in objects:
                dialogs.add(i)
        personal = walk(dialogs, outgoing)
        involved = participation | personal | triggers | changes | goals | quests | markers
        ancestors = walk(involved, incoming)
        roots = {i for i in ancestors if kind(i)=="BlueprintDialog"}
        epilogues = walk({i for i in objects if kind(i)=="BlueprintDialog" and "epilogue" in objects[i][0].lower()}, outgoing)
        texts = defaultdict(list)
        mentions = set()
        stem = normalize(title)
        if stem.endswith(("ия","ая")):
            stem = stem[:-1]
        elif stem.endswith(("а","я")):
            stem = stem[:-1]
        for i,path,key,ru,en in db.execute("select src,path,key,ru,en from texts"):
            if i not in objects or not (ru or en):
                continue
            texts[i].append((path,ru or en,key))
            if stem in normalize(ru or "") or any(re.search(r"\b"+a+r"\b", en or "", re.I) for a in names):
                mentions.add(i)
        endings = (epilogues | {i for i in objects if "/epilogues/" in objects[i][2].lower()}) & (mentions | changes | participation)
        # A map unlock in a shared conversation is weaker evidence than a personal objective.
        related = {i for i in openings if i in involved or any(dst in goals|quests for dst,*_ in links[i])}
        shared = (walk(roots, outgoing) & openings) - related
        event_sources = {i for i in links if any(dst in goals or dst in quests for dst,rel,_,_ in links[i] if rel=="action")}
        sections = dict(quests=quests, goals=goals, events=event_sources, locations=related, nearby=shared,
                        romance=triggers, states=romance, dialogue=dialogs, speech=spoken,
                        camp=set(banter), scenes=roots-dialogs, endings=endings, flags=markers-romance,
                        references=changes-triggers, mentions=mentions-spoken-set(banter), units=forms)
        seeds = set().union(evidence, *sections.values())
        # Include the complete choice graph for personal conversations and the context of interventions.
        context = walk(seeds, incoming) | personal
        context.update(x for i in list(context) for x in outgoing.get(i, ()))
        targets = {dst for i in context for dst,_,_,_ in links[i]}
        labels = {i:n for i,n in db.execute("select id,name from nodes") if i in targets}
        extra = {i for i in targets if i in objects and kind(i) in ("BlueprintEtude","BlueprintUnlockableFlag")}
        context.update(extra)
        translations = dict(db.execute("select key,coalesce(ru,en) from translations"))
        location_ids = {dst for i in related|shared for dst,_,_,op in links[i] if op=="UnlockLocation"}
        for i,n,k,f in db.execute("select id,name,kind,file from nodes where (kind like '%BlueprintLocation' or kind='BlueprintGlobalMapPoint') and file is not null"):
            if i in location_ids:
                objects[i] = n,k.split(".")[-1],f
                context.add(i)

        for i,p,key,ru,en in db.execute("select src,path,s.key,t.ru,t.en from strings s join translations t on t.key=s.key where s.path in ('$.Name','$.Description')"):
            if i in location_ids and (ru or en):
                texts[i].append((p,ru or en,key))

    def read(i):
        n,k,file = objects[i]
        item = dict(name=n, kind=k.removeprefix("Blueprint"), file=file)
        if texts[i]:
            item["texts"] = texts[i]
        if i in speakers:
            item["speaker"] = speakers[i]
        if i in banter:
            item["parts"] = banter[i]
        for key, graph in (("before",incoming),("after",outgoing)):
            ids = [x for x in graph.get(i, ()) if x in context]
            if ids:
                item[key] = ids
        if links[i]:
            item["links"] = links[i]
        if i not in seeds and not links[i] and k in ("BlueprintAnswersList","BlueprintCueSequence"):
            return i,item
        try:
            source = root / file
            if not source.resolve().is_relative_to(root):
                raise ValueError("outside dump")
            raw = json.loads(source.read_bytes())
            if game=="WOTR":
                if raw["AssetId"] != i:
                    raise ValueError("GUID mismatch")
                raw = raw["Data"]
            elif not file.lower().endswith("."+i+".json"):
                raise ValueError("GUID mismatch")
            if (raw.get("Speaker") or {}).get("NoSpeaker"):
                item.pop("speaker",None)
            for field in ("Title","Name","LocalizedName","DisplayName","m_DisplayName","Text","Description"):
                value = raw.get(field)
                if isinstance(value,dict):
                    key = value.get("m_Key") or value.get("stringkey") or (value.get("Shared") or {}).get("stringkey")
                    if key in translations and translations[key]:
                        if field in ("Text","Description"):
                            if not any(t[2]==key for t in item.get("texts",())):
                                item.setdefault("texts",[]).append(("$.Data."+field, translations[key], key))
                        else:
                            item["title"] = translations[key]
            if k in ("BlueprintQuest","BlueprintQuestObjective","BlueprintLocation") and not item.get("title"):
                item["title"] = next((v for p,v,_ in texts[i] if p.endswith((".Title",".LocalizedName",".Name"))),n)
            details = {}
            for field,value in raw.items():
                if not value or value=="None":
                    continue
                if isinstance(value,dict) and (value.get("Conditions") or value.get("Actions") or value.get("ExtraConditions")):
                    details[field] = value
                if field in ("ShowOnce","ShowOnceCurrentDialog","RequireValidCue","Once","AlignmentRequirement","MythicRequirement","DC","CheckType") and value:
                    details[field] = value
                if field == "Components" and k in ("BlueprintEtude","BlueprintQuestObjective","BlueprintQuest","BlueprintGlobalMapPoint","BlueprintLocation"):
                    details[field] = value
            if details:
                item["logic"] = details
        except (OSError,ValueError,KeyError,AttributeError):
            item["unverified"] = True
        return i,item

    with ThreadPoolExecutor(max_workers=12) as pool:
        records = dict(pool.map(read, sorted(context)))
    sections["speech"] = {i for i in spoken if records[i].get("speaker") in forms and not records[i].get("unverified")}
    sections["mentions"] = mentions - sections["speech"] - set(banter)
    def order(i):
        n,_,f = objects[i]
        priority = 2
        if i == anchor:
            priority = 0
        elif i in triggers:
            relevant = [(dst,op) for dst,_,_,op in links[i] if dst in romance]
            if any(op=="StartEtude" and objects[dst][0].lower().endswith("prestart") for dst,op in relevant):
                priority = -1
            elif any(op=="StartEtude" and objects[dst][0].lower().endswith(("prestart","_start","_active","romance")) for dst,op in relevant):
                priority = 0
            elif any(op in ("StartEtude","RomanceIncrease") for dst,op in relevant):
                priority = 1
            elif any(op in ("CompleteEtude","RomanceLock") for dst,op in relevant):
                priority = 3
        return priority,f,i
    if any(records[i].get("unverified") for i in evidence):
        raise ValueError(f"{token}: не удалось проверить первоисточники маршрута")
    for pair in pairs:
        a, b = (records[pair[key]] for key in ("bad", "good"))
        if (a is b or any(x["kind"] != "Answer" or not x.get("texts") for x in (a, b))
                or not any(records[i]["kind"] in ("AnswersList", "Cue", "BookPage")
                           for i in set(a.get("before", [])).intersection(b.get("before", [])))):
            raise ValueError(f"{token}: нет общей развилки для {pair['bad']} и {pair['good']}")
    data = dict(version=1,game=game,revision=revision,title=DISPLAY.get(token,title),token=token,
                guide=steps,decisions=pairs,side=token in SPECIAL and token!="Nyrissa",anchor=anchor,labels=labels,
                sections={k:sorted(v,key=order) for k,v in sections.items()}, records=records)
    if game == "WOTR" and token == "Camelia":
        try:
            notes = camelia_recruitment(root, records)
        except (KeyError, ValueError, OSError) as error:
            data["recruitmentIssue"] = f"Найм не подтверждён. Сверьте дамп MeetCamelia ({type(error).__name__})."
        else:
            data["sections"]["recruitment"] = list(notes)
            for guid, note in notes.items():
                records[guid]["recruitment"] = note
    return data


DIRECTORY = api.ROOT / "artifacts/companions"


def save(path, html):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w",encoding="utf8",dir=path.parent,delete_on_close=False) as temp:
        temp.write(html)
        temp.close()
        Path(temp.name).replace(path)


@lru_cache
def romance_meta(game):
    story = snapshot(game)[0]["story"]
    with closing(sqlite3.connect(story.as_uri()+"?mode=ro",uri=True)) as db:
        rows = {n:(uid,file) for n,uid,file in db.execute(
            "select name,id,file from objects where not deleted and kind in ('BlueprintRomanceCounter','BlueprintEtude') and name like '%Romance%'")}
    out = {}
    for token in guides(game):
        if token in SPECIAL and token!="Nyrissa":
            continue
        base = {"Camelia":"Camellia", "SosielVaenic":"Sosiel", "MaegarVarn":"Varn"}.get(token,token)+"Romance"
        item = out[token] = {}
        if token in ("Camelia","SosielVaenic","Valerie"):
            item["gender"]="Male"
        if token in ("Lann","Tristian","MaegarVarn"):
            item["gender"]="Female"
        if game=="KM":
            item["campaign"]="Varnhold" if token=="MaegarVarn" else "None"
            if token=="MaegarVarn":
                item["dlcEnding"]="e423d5fc60c5eb34bafc3fd3406473d5"
            uid,file = rows[base+"Counter"]
            raw = json.loads((Path(os.environ["KM_BLUEPRINTS"])/file).read_bytes())
            if raw["m_AssetGuid"]!=uid:
                raise ValueError("Не совпадает счётчик "+token)
            item["counterId"]=uid
            for field,key in [("CounterFlag","counter"),("MinValueFlag","min"),("MaxValueFlag","max")]:
                item[key]=raw[field].split(":")[1]
        else:
            item["start"]=rows[base][0]
            item["active"]=rows[base+("_Start" if token=="Camelia" else "_Active")][0]
            if token=="Camelia":
                item["pre"]=rows[base+"_PreStart"][0]
            if token=="Arueshalae":
                # First risky response. Only a second one while Playing completes the root.
                item["warning"]=rows[base+"_Fail"][0]
            item["final"]=[uid for n,(uid,_) in rows.items() if n.startswith(base+"_Finished")]
            if token=="Camelia":
                item["final"]=[rows[base+"_"+end][0] for end in ("CamRomDefault","CamRomTrue")]
    return out


def template(name):
    root=Path(__file__).parent
    html=(root/name).read_text(encoding="utf8")
    html=html.replace("/*dossier_style*/",(root/"dossier.css").read_text(encoding="utf8"))
    for script in ("save","save_panel","progress"):
        marker="/*"+script+"*/"
        if marker in html:
            html=html.replace(marker,(root/(script+".js")).read_text(encoding="utf8"))
    return html


def english_texts(data):
    """Only ship indexed translations for this page and the same game revision."""
    paths, revision = snapshot(data["game"])
    if data["revision"] != revision:
        return {}
    keys = {key for row in data["records"].values() for _, _, key in row.get("texts", ()) if key}
    with closing(sqlite3.connect(paths["localization"].as_uri()+"?mode=ro", uri=True)) as db:
        return dict(db.execute("select key,en from translations where en <> '' "
                               "and key in (select value from json_each(?))", (json.dumps(sorted(keys)),)))


def step_titles(data):
    names = {step["title"] for step in data["guide"]}
    names.update(pair.get("step") for pair in data["decisions"])
    if not names:
        return {}
    titles = json.loads(Path(__file__).with_name("dossier_titles.json").read_bytes())
    return {name: text for name, text in titles.items() if name in names}


def render(data):
    game = data["game"]
    token = data["token"]
    data["portrait"] = (DIRECTORY/"portraits"/(token+".png")).is_file()
    output = DIRECTORY / game / (token+".html")
    html = template("companion.html")
    data["progress"]=romance_meta(game).get(token)
    payload = json.dumps(dict(data, english=english_texts(data), stepTitles=step_titles(data)),ensure_ascii=False,separators=(",",":")).replace("<", "\\u003c")
    save(output, html.replace("/*DATA*/",payload))
    return output


def sentry_dossier():
    root = Path(__file__).parent.parent / "TestCompanion"
    rules = json.loads((root / "bond.json").read_bytes())
    registry = json.loads((root / "blueprint-ids.json").read_bytes())
    rules["ids"] = {obj["key"]: obj["guid"] for obj in registry["objects"]
                    if obj["key"] in rules["Lines"] or obj["key"] in ("Companion", "SealQuest", "BookRest")}
    payload = json.dumps(rules, ensure_ascii=False).replace("<", "\\u003c")
    save(DIRECTORY / "WOTR/Sentry.html", template("sentry.html").replace("/*RULES*/", payload))


def catalog():
    sentry_dossier()
    blocks = []
    meta = {}
    for game, title in (("WOTR","Wrath of the Righteous"), ("KM","Kingmaker")):
        routes = guides(game)
        items = []
        for token, name, *aliases in sorted(roster(game),key=lambda r:(r[0] in SPECIAL and r[0]!="Nyrissa",r[1])):
            if not (DIRECTORY/game/(token+".html")).exists():
                continue
            if token in routes:
                meta[token]=romance_meta(game).get(token)
            side = token in SPECIAL and token != "Nyrissa"
            kind = "side" if side else "romance" if token in routes else "other"
            badge = "<em>Встреча</em>" if side else "<em>Роман</em>" if token in routes else ""
            picture = f'<img alt="" src="portraits/{token}.png">' if (DIRECTORY/"portraits"/(token+".png")).exists() else ""
            names = " ".join([name,token,*aliases])
            items.append(f'<a href="{game}/{token}.html" data-kind="{kind}" data-game="{game}" data-token="{token}" data-names="{names}">'
                         f'<span class="pic">{picture}</span><b>{DISPLAY.get(token,name)}</b>{badge}</a>')
        if game == "WOTR":
            items.append('<a href="WOTR/Sentry.html" data-kind="romance" data-game="WOTR" data-token="Sentry" '
                         'data-names="Дозорная Sentry PathfinderTestCompanion"><span class="pic"></span>'
                         '<b>Дозорная</b><em>Тестовый мод</em></a>')
        if items:
            blocks.append(f'<section><h2>{title} <small>{len(items)}</small></h2><div class="grid">{"".join(items)}</div></section>')
    html = template("catalog.html").replace("/*META*/",json.dumps(meta))
    save(DIRECTORY/"index.html",html.replace("<!--CARDS-->","".join(blocks)))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("game",choices=ROSTER)
    parser.add_argument("name",nargs="?")
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument("--list",action="store_true")
    mode.add_argument("--json",action="store_true")
    mode.add_argument("--all",action="store_true")
    a=parser.parse_args()
    if a.list:
        for row in roster(a.game):
            print(*row)
    elif a.name or a.all:
        try:
            for name in ([r[0] for r in roster(a.game)] if a.all else [a.name]):
                data=dossier(a.game,name)
                if a.json:
                    print(json.dumps(data,ensure_ascii=False))
                else:
                    print(render(data),flush=True)
                    catalog()
        except (ValueError,KeyError,OSError,sqlite3.Error) as error:
            parser.error(str(error))
    else:
        parser.error("Укажи имя спутника или --list")

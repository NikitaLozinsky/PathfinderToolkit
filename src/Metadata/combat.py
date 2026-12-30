"""Check observations from the WotR lab. No game imports or code in recipes."""
import argparse
import json
import math
from pathlib import Path


class Verdict(Exception):
    def __init__(self, status, field, expected, actual, event=None):
        super().__init__(field)
        self.result = dict(status=status, field=field, expected=expected, actual=actual)
        if event:
            self.result.update(seq=event["seq"], eventId=event.get("eventId"), root=event.get("root"))


def check(field, expected, actual, event=None):
    if actual != expected or isinstance(actual, bool) != isinstance(expected, bool):
        raise Verdict("mismatch", field, expected, actual, event)


def need(condition, field, observed=None, event=None):
    if not condition:
        raise Verdict("insufficient", field, "unambiguous evidence", observed, event)


def result(fn, *args):
    try:
        return dict(status="pass", **fn(*args))
    except Verdict as exc:
        return exc.result
    except (KeyError, TypeError, IndexError, ValueError) as exc:
        return dict(status="insufficient", field="evidence", actual=str(exc)[:160])


def grant(spec, before, after):
    """Compare two cold loads of the same character, including the source of the grant."""
    need(before["save"] != after["save"] and before["session"] != after["session"], "separateLoads")
    for key in ("gameId", "area"):
        check(key, before[key], after[key])
    for key in ("instance", "guid"):
        check("actor." + key, before["actor"]["identity"][key], after["actor"]["identity"][key])
    level = spec["level"]
    sources = []
    for label, snap, n in (("before", before, level-1), ("after", after, level)):
        need(snap["ok"] and not snap["inCombat"], label + ".snapshot")
        unit = snap["actor"]
        check(label + ".equipment", before["actor"]["equipment"], unit["equipment"])
        need(unit["equipment"] is not None, label + ".equipment")
        classes = [c for c in unit["classes"] if c["guid"] == spec["classGuid"]]
        check(label + ".classCount", 1, len(classes))
        check(label + ".classLevel", n, classes[0]["level"])
        check(label + ".archetypes", spec["archetypes"], sorted(classes[0]["archetypes"]))
        facts = [f for f in unit["facts"] if f["active"]]
        for guid in spec["prior"]:
            prior = [f for f in facts if f["guid"] == guid and not f["item"] and 0 < f["level"] < level]
            check(label + ".prior." + guid, 1, len(prior))
            if label == "before":
                sources.append(prior[0])
            else:
                check(label + ".priorSource." + guid, True, prior[0] in sources)
        if spec.get("excluded"):
            check(label + ".excluded", 0, sum(f["guid"] == spec["excluded"] for f in facts))
        found = [f for f in facts if f["guid"] == spec["grant"]]
        check(label + ".count", int(n == level), len(found))
        if found:
            feature = found[0]
            check("grant.item", None, feature["item"])
            check("grant.rank", 1, feature["rank"])
            need(feature["progression"] or feature["sourceClass"], "grant.source")
            check("grant.level", level, feature["level"])
            check("grant.progression", spec["progression"], feature["progression"])
            if feature["sourceClass"]:
                check("grant.class", spec["classGuid"], feature["sourceClass"])
    return dict(level=level, feature=feature, prior=len(sources))

def single(events, field):
    need(len(events) == 1, field, len(events))
    return events[0]


def capture(evidence):
    """Reject truncated, reordered, mixed-session and unclosed traces even if the last HP looks right."""
    before, after, pages = evidence["before"], evidence["after"], evidence["pages"]
    need(before["ok"] and pages, "before")
    for snap in (after, evidence.get("during")):
        if snap is None:
            continue
        for key in ("session", "pid", "generation", "gameId", "area", "save"):
            need(snap[key] == before[key], "snapshot." + key)
        for name in ("actor", "target", "neighbor"):
            if before.get(name):
                need(snap[name]["identity"]["instance"] == before[name]["identity"]["instance"], name)
        need(snap["frame"] >= before["frame"] and snap["time"] >= before["time"], "snapshot.time")
    events = []
    for page in pages:
        need(page["session"] == before["session"] and page["generation"] == before["generation"]
             and page["trace"] == evidence["trace"], "trace.identity")
        need(not (page["error"] or page["lost"] or page["gap"]), "trace.loss",
             page["error"] or page["lost"] or page["gap"])
        need(page["cursor"] == len(events), "trace.cursor", page["cursor"])
        for event in page["events"]:
            need(event["seq"] == len(events) + 1, "trace.sequence", event["seq"], event)
            need(event["frame"] >= (events[-1]["frame"] if events else before["frame"])
                 and event["time"] >= (events[-1]["time"] if events else before["time"]), "trace.time", None, event)
            events.append(event)
        need(page["next"] == len(events) <= page["last"], "trace.page")
    final = pages[-1]
    need(final["closed"] == "closed" and len(events) == final["last"], "trace.incomplete", final["closed"])
    return events


def linked(evidence):
    events = capture(evidence)
    before = evidence["before"]
    selected, actor = before["selected"], before["actor"]["identity"]["instance"]
    starts = [e for e in events if e["kind"] == "cast" and e["phase"] == "before"
              and e["actor"] == actor and e["data"]["ability"] == selected["guid"]]
    start = single(starts, "trace.cast")
    root, rule = start["root"], start["eventId"]
    need(root and rule and start["data"]["variant"] == selected["id"]
         and start["data"]["meta"] == selected["metamagic"] and not start["data"]["duplicate"],
         "trace.castIdentity", None, start)
    need(start["target"] == before["target"]["identity"]["instance"] or
         (start["target"] is None and selected["point"] and all(
             abs(x-before["target"]["identity"][k]) < 0.1
             for x, k in zip(start["data"]["point"], "xyz", strict=True))), "trace.target", None, start)
    chain = [e for e in events if e["root"] == root]
    for event in events:
        if event["kind"] in ("deal", "calculate", "buff", "buffCheck", "sr", "save"):
            if event["source"] == selected["guid"] and event["actor"] in (None, actor, before["target"]["identity"]["instance"]):
                need(event["root"] == root, "trace.ambiguousSource", event["root"], event)
            if event["root"] == root and event["source"]:
                need(event["source"] == selected["guid"], "trace.otherSource", event["source"], event)
    finish = single([e for e in chain if e["kind"] == "cast" and e["phase"] == "after"], "trace.castAfter")
    need(finish["eventId"] == rule and start["seq"] < finish["seq"], "trace.castPair")
    if finish["data"]["success"]:
        end = single([e for e in chain if e["kind"] == "delivery" and e["phase"] == "ended"], "trace.delivery")
        need(end["eventId"] == rule and finish["seq"] < end["seq"], "trace.deliveryOrder")
    return start, finish, chain, events


def trace(evidence):
    start, finish, chain, events = linked(evidence)
    roots = {e["root"] for e in events if e["root"] is not None and e["root"] != start["root"]}
    return dict(root=start["root"], cast=start["eventId"], linked=len(chain), total=len(events),
                otherRoots=sorted(roots), success=finish["data"]["success"])

def debit(spec, evidence, events):
    before, after = evidence["before"], evidence["after"]
    selected = before["selected"]
    actor = before["actor"]["identity"]["instance"]
    for key in ("id", "guid", "book", "metamagic", "item", "fromAbility"):
        check("ability." + key, selected.get(key), after["selected"].get(key))
    origin, current = selected["resource"], after["selected"]["resource"]
    for key in ("kind", "id", "level"):
        check("cost." + key, origin.get(key), current.get(key))
    for key in ("id", "kind", "level", "count"):
        check("cost.before." + key, spec["resource"].get(key), origin.get(key))
    cost = spec["resource"]["cost"]
    check("cost.quoted", cost, origin["cost"])
    changes = [e for e in events if e["kind"] == "resource" and e["actor"] == actor
               and e["data"]["id"] == origin["id"] and e["data"].get("level") == origin.get("level")]
    need(changes, "cost.noEvent")
    check("cost.debits", 1, len(changes), changes[-1])
    event = changes[0]
    check("cost.initial", origin["count"], event["data"]["old"], event)
    check("cost.amount", cost, event["data"]["old"] - event["data"]["count"], event)
    check("cost.remaining", origin["count"]-cost, current["count"], event)
    if origin["kind"] == "spontaneous":
        slots = list(selected["slots"])
        check("cost.slotInitial", origin["count"], slots[origin["level"]])
        slots[origin["level"]] -= cost
        check("cost.slots", slots, after["selected"]["slots"], event)
    for variant in before["variants"]:
        # Different metamagic variants sharing a spontaneous slot must show the same debit.
        peers = [v for v in after["variants"] if v["id"] == variant["id"] and v["guid"] == variant["guid"]]
        peer = single(peers, "cost.variant")["resource"]
        src = variant["resource"]
        same = all(src.get(k) == origin.get(k) for k in ("kind", "id", "level"))
        if src.get("count") is not None:
            check("cost.variant." + variant["id"], src["count"] - (cost if same else 0), peer["count"], event)
    return dict(spent=cost, remaining=current["count"], seq=event["seq"])

def fire_part(expected, part, half, i, event):
    """Core, one unit, normal d6, no critical/redirect. Fixed rules, never eval(recipe)."""
    prefix = "damage.part[" + str(i) + "]."
    def eq(field, value):
        check(prefix + field, value, part[field], event)
    eq("kind", "Fire")
    eq("dice", "D6")
    eq("rolls", expected["rolls"])
    eq("bonus", expected["bonus"])
    eq("extra", expected["extra"])
    need(part["preRolled"] is None and not part["half"] and part["decline"] == "None",
         prefix + "modifiers", None, event)
    roll = part["roll"]
    need(expected["rolls"] <= roll <= expected["rolls"] * 6, prefix + "roll", roll, event)
    base = roll + expected["bonus"]
    eq("plus", base)
    eq("percent", expected["percent"])
    eq("immune", expected["immune"])
    value = max(1, (base+expected["extra"]) * (0.5 if half else 1))
    full = 0 if expected["immune"] else max(1, math.floor(value*(100+expected["percent"])/100))
    eq("beforeReduction", full)
    if "source" in expected:
        eq("source", expected["source"])
    # Ascendant Element bypasses reduction even when the target recorded a resistance.
    bypass = expected.get("bypass", False)
    eq("bypass", bypass)
    if bypass:
        check(prefix + "effectiveResistance", 0, expected["resistance"], event)
    else:
        eq("resistance", expected["resistance"])
    eq("reduction", expected["resistance"])
    net = max(0, full-expected["resistance"])
    eq("value", net)
    return net


def hp(vitals):
    return {key:vitals[key] for key in ("hp", "temp")}


def hit(spec, event, initial, half):
    data = event["data"]
    need(not (data["redirect"] or data["fake"] or data["ignoreReduction"] or data["half"]
              or data["limit"] is not None), "damage.unsupported", None, event)
    check("damage.halfSave", half, data["halfSave"], event)
    check("damage.components", len(spec["parts"]), len(data["parts"]), event)
    net = sum(fire_part(p, data["parts"][i], half, i, event) for i, p in enumerate(spec["parts"]))
    check("damage.beforeDifficulty", net, data["beforeDifficulty"], event)
    check("damage.difficulty", spec["difficulty"], data["difficulty"], event)
    total = max(1, int(net*spec["difficulty"])) if net else 0
    check("damage.result", total, data["result"], event)
    absorbed = min(initial["temp"], total)
    lost = total - absorbed
    final = dict(hp=initial["hp"]-lost, temp=initial["temp"]-absorbed)
    check("damage.immediate", final, hp(data["vitals"]), event)
    return dict(total=total, absorbed=absorbed, lost=lost, final=final, seq=event["seq"],
                rolls=[p["roll"] for p in data["parts"]])

def attack(unit, descriptor, effect_id):
    # Scope: nonstacking positive bonuses to AdditionalAttackBonus.
    mods = unit["attackModifiers"]
    group = [m for m in mods if m["descriptor"] == descriptor]
    need(all(not m["stacks"] and m["value"] >= 0 for m in group), "stat.stacking")
    other = sorted(json.dumps(m, sort_keys=True) for m in mods if m["id"] != effect_id)
    return unit["vitals"]["attack"], other, group


def applied(spec, evidence, chain):
    initial, live = evidence["before"], evidence["during"]
    actor = initial["actor"]["identity"]["instance"]
    relevant = [e for e in chain if e["target"] == actor and e["data"].get("guid") == spec["buff"]]
    permit = single([e for e in relevant if e["phase"] == "after" and e["kind"] == "buffCheck"], "buff.permission")
    check("buff.allowed", True, permit["data"]["allowed"], permit)
    added = [e for e in relevant if e["kind"] == "buff" and e["phase"] == "added"]
    need(added, "buff.notObserved")
    check("buff.added", 1, len(added), added[-1])
    event = added[0]
    instance = event["data"]["id"]
    need(instance and event["seq"] > permit["seq"] and event["time"] <= live["time"], "buff.order")
    check("buff.actor", actor, event["actor"], event)
    check("buff.rank", spec["rank"], event["data"]["rank"], event)
    for duration in (permit["data"]["duration"], event["data"]["left"]):
        check("buff.seconds", spec["seconds"], round(duration, 3), event)
    before = initial["actor"]
    current = live["actor"]
    check("buff.preexisting", 0, sum(b["guid"] == spec["buff"] for b in before["effects"]))
    effects = [b for b in current["effects"] if b["guid"] == spec["buff"]]
    check("buff.instances", 1, len(effects), event)
    for key, v in dict(id=instance, caster=actor, ability=initial["selected"]["guid"], rank=spec["rank"], item=None).items():
        check("buff." + key, v, effects[0][key], event)
    need(0 < effects[0]["left"] <= spec["seconds"] + 0.01, "buff.timeLeft")
    need(abs(spec["seconds"] - effects[0]["left"] - live["time"] + event["time"]) < 0.15, "buff.clock")
    base, other, prior = attack(before, spec["descriptor"], instance)
    observed, active, group = attack(current, spec["descriptor"], instance)
    need(other == active and before["attackBase"] == current["attackBase"], "stat.concurrentEffects")
    new = single([m for m in group if m["id"] == instance], "stat.source")
    check("stat.buff", spec["buff"], new["source"], event)
    check("stat.item", None, new["item"], event)
    check("stat.policy", "highest", spec["stacking"])
    check("stat.bonus", spec["bonus"], new["value"], event)
    old = max((m["value"] for m in prior), default=0)
    bonus = max(old, spec["bonus"]) - old
    check("stat.delta", bonus, observed-base, event)
    check("stat.added", observed, event["data"]["vitals"]["attack"], event)
    return dict(instance=instance, base=base, active=observed, delta=bonus, seq=event["seq"])


def removed(spec, evidence, chain):
    guid = spec["buff"]
    added = single([e for e in chain if e["kind"] == "buff" and e["phase"] == "added"
                    and e["data"]["guid"] == guid], "buff.start")
    instance = added["data"]["id"]
    end = single([e for e in chain if e["kind"] == "buff" and e["phase"] == "removed"
                  and e["data"]["id"] == instance], "buff.end")
    check("buff.removedGuid", guid, end["data"]["guid"], end)
    check("buff.removedTarget", added["target"], end["target"], end)
    seconds = round(end["time"] - added["time"], 3)
    need(evidence["during"]["time"] <= end["time"] <= evidence["after"]["time"], "buff.removalClock")
    if not spec["seconds"] - 0.02 <= seconds <= spec["seconds"] + 0.3:
        raise Verdict("mismatch", "buff.elapsed", spec["seconds"], seconds, end)
    before, after = evidence["before"]["actor"], evidence["after"]["actor"]
    check("buff.remaining", 0, sum(b["guid"] == guid for b in after["effects"]), end)
    check("stat.lingering", 0, sum(m["id"] == instance for m in after["attackModifiers"]), end)
    base, other, _ = attack(before, spec["descriptor"], instance)
    final, remaining, _ = attack(after, spec["descriptor"], instance)
    need(remaining == other and before["attackBase"] == after["attackBase"], "stat.concurrentEffects")
    check("stat.return", base, final, end)
    return dict(instance=instance, seconds=seconds, final=final, seq=end["seq"])

def action(evidence, linked_events=None):
    receipt = evidence["pages"][-1]["action"]
    need(receipt and receipt["trace"] == evidence["trace"] and
         receipt["actionId"] == evidence["actionId"], "order.receipt")
    need(receipt["status"] == "finished" and receipt["finishedFrame"] >= receipt["acceptedFrame"],
         "order.unconfirmed", receipt["status"])
    if receipt["result"] == "Interrupt":
        raise Verdict("interrupted", "order.finished", "Success", "Interrupt")
    if receipt["result"] != "Success":
        raise Verdict("failed", "order.result", "Success", receipt["result"])
    need(receipt["acceptedFrame"] <= receipt["startedFrame"] <= receipt["finishedFrame"], "order.start")
    need(all(p["action"] == receipt for p in evidence["pages"]) and
         evidence.get("receipt", receipt) == receipt, "order.conflictingReceipt")
    start, finish, chain, events = linked_events or linked(evidence)
    need(receipt["acceptedFrame"] <= start["frame"] <= receipt["finishedFrame"], "order.unrelatedCast")
    end = single([e for e in events if e["kind"] == "command" and e["phase"] == "end"
                  and e["actor"] == start["actor"]], "order.command")
    need(end["data"]["started"] and end["data"]["acted"] and
         end["data"]["ability"] == start["data"]["ability"] and end["data"]["variant"] == start["data"]["variant"]
         and end["data"]["result"] == receipt["result"] and
         start["frame"] <= end["frame"] <= receipt["finishedFrame"], "order.commandMismatch", None, end)
    if not finish["data"]["success"]:
        raise Verdict("failed", "cast.success", True, False, finish)
    target = evidence["before"]["target"]["identity"]["instance"]
    outcomes = [e for e in chain if e["target"] == target and
                ((e["kind"] == "deal" and e["phase"] == "after") or (e["kind"] == "buff" and e["phase"] == "added"))]
    resisted = [e for e in chain if e["kind"] == "sr" and e["phase"] == "after"
                and e["target"] == target and e["data"]["resisted"]]
    if not outcomes:
        if resisted:
            return dict(outcome="immune" if resisted[0]["data"]["immune"] else "resisted", seq=resisted[0]["seq"])
        for event in chain:
            if event["target"] != target or event["phase"] != "after":
                continue
            r = event["data"]
            if event["kind"] == "save" and r["passed"] and r["evasion"]:
                return dict(outcome="evaded", seq=event["seq"])
            if event["kind"] == "attack" and not r["hit"] and not r["fake"]:
                return dict(outcome="miss", seq=event["seq"])
        need(False, "order.unobservedEffect")
    return dict(outcome="observed", seq=outcomes[0]["seq"], eventId=outcomes[0]["eventId"])

def resistance_and_save(spec, finish, chain, target):
    """Resolve resistance first. A natural one or twenty changes a save, not a spell resistance check."""
    sr = [e for e in chain if e["kind"] == "sr" and e["target"] == target and e["phase"] == "after"]
    if spec["spellResistance"] or sr:
        event = single(sr, "spellResistance.count")
        r = event["data"]
        resisted = r["immune"]
        if spec["spellResistance"] and not resisted and r["resistance"] > 0:
            need(1 <= r["roll"] <= 20, "spellResistance.roll")
            resisted = r["roll"] + r["penetration"] < r["resistance"]
        check("spellResistance.resisted", resisted, r["resisted"], event)
        if resisted:
            return ("immune" if r["immune"] else "resisted"), False
    saves = [e for e in chain if e["kind"] == "save" and e["target"] == target and e["phase"] == "after"]
    if spec["saveType"] == "None":
        check("save.count", 0, len(saves))
        return "hit", False
    event = single(saves, "save.count")
    r = event["data"]
    check("save.type", spec["saveType"], r["type"], event)
    check("save.dc", finish["data"]["dc"], r["dc"], event)
    roll = r["roll"]
    need(1 <= roll <= 20, "save.roll")
    passed = r["auto"] or roll == 20 or (roll != 1 and roll+r["stat"]+max(0, r["bonus"]) >= r["dc"])
    check("save.passed", passed, r["passed"], event)
    if passed and r["evasion"]:
        return "evaded", False
    return "hit", passed or r["improved"]


def fire(spec, evidence, linked_events):
    start, finish, chain, events = linked_events
    before, after = evidence["before"], evidence["after"]
    target = before["target"]["identity"]["instance"]
    other = before["neighbor"]["identity"]["instance"]
    check("spell.bookLevel", spec["casterLevel"], before["selected"]["casterLevel"])
    outcome, half = resistance_and_save(spec, finish, chain, target)
    check("neighbor.effects", 0, sum(e["target"] == other and e["kind"] in
          ("buff", "calculate", "deal", "save", "sr") for e in chain))
    check("neighbor.hp", hp(before["neighbor"]["vitals"]), hp(after["neighbor"]["vitals"]))
    unknown = [e for e in events if e["kind"] == "deal" and e["target"] == target and e["root"] != start["root"]]
    need(not unknown, "damage.otherRoot")
    check("damage.otherTarget", 0, sum(e["kind"] in ("deal", "calculate", "save", "sr") and
                                      e["target"] != target for e in chain))
    deals = [e for e in chain if e["kind"] == "deal"]
    initial = hp(before["target"]["vitals"])
    details = dict(total=0, final=initial, rolls=[])
    if outcome == "hit":
        need(deals, "damage.unobserved")
        check("damage.ruleEvents", 2, len(deals), deals[-1])
        pre, post = deals
        need(pre["phase"] == "before" and post["phase"] == "after" and
             pre["eventId"] == post["eventId"] and pre["actor"] == start["actor"], "damage.link")
        calc = single([e for e in chain if e["kind"] == "calculate" and e["phase"] == "after"
                       and e["parent"] == post["eventId"] and e["target"] == target], "damage.calculation")
        need(pre["seq"] < calc["seq"] < post["seq"], "damage.order")
        check("damage.calculatedParts", calc["data"]["parts"], post["data"]["parts"], calc)
        need(initial == hp(pre["data"]["vitals"]), "damage.preexistingChange", pre["data"]["vitals"], pre)
        details = hit(spec, post, initial, half)
        if all(p["immune"] for p in spec["parts"]):
            outcome = "immune"
        elif not details["total"]:
            outcome = "reduced"
        elif details["absorbed"] == details["total"]:
            outcome = "absorbed"
    else:
        check("damage.unexpected", 0, len(deals), deals[0] if deals else None)
    final = hp(after["target"]["vitals"])
    # Short-lived buffs can change temporary HP on entering combat. Require a separate witnessed transition.
    foreign = [e for e in events if e["kind"] == "buff" and e["target"] == target and
               e["root"] != start["root"] and e["phase"] == "added" and
               e["seq"] > details.get("seq", start["seq"]) and hp(e["data"]["vitals"]) == final and
               spec.get("tempBuff") and e["data"]["guid"] == spec["tempBuff"]]
    need(final["hp"] == details["final"]["hp"], "damage.externalHP", final)
    if final["temp"] != details["final"]["temp"]:
        need(len(foreign) == 1 and final["temp"] > details["final"]["temp"], "damage.externalTemporaryHP", final)
        details["externalTemp"] = dict(seq=foreign[-1]["seq"], source=foreign[-1]["data"]["guid"], final=final["temp"])
    if spec["requireDamage"]:
        check("damage.required", True, details["total"] > 0, finish)
    return dict(outcome=outcome, half=half, **details)

def verify(evidence):
    spec = evidence["expect"]
    before, after = evidence["before"], evidence["after"]
    checks = {}
    if spec["kind"] == "level":
        checks["grant"] = result(grant, spec, before, after)
    else:
        checks["trace"] = result(trace, evidence)
        if checks["trace"]["status"] == "pass":
            linked_events = linked(evidence)
            checks["action"] = result(action, evidence, linked_events)
            checks["debit"] = result(debit, spec, evidence, linked_events[3])
            if spec["kind"] == "buff":
                checks["apply"] = result(applied, spec, evidence, linked_events[2])
                checks["remove"] = result(removed, spec, evidence, linked_events[2])
            elif spec["kind"] == "fire":
                checks["fire"] = result(fire, spec, evidence, linked_events)
            else:
                raise ValueError("unsupported verification")
        elif (evidence.get("receipt") or {}).get("result") == "Interrupt":
            checks = {"action": result(action, evidence), **checks}
    first = next((dict(check=name, **item) for name, item in checks.items() if item["status"] != "pass"), None)
    return dict(status=first["status"] if first else "pass", first=first, checks=checks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    args = parser.parse_args()
    if args.evidence.stat().st_size > 8*1024*1024:
        parser.error("combat evidence too large")
    raw = json.loads(args.evidence.read_text(encoding="utf-8-sig"))
    try:
        report = verify(raw)
    except (KeyError, TypeError, IndexError, ValueError) as exc:
        report = dict(status="insufficient", first=dict(field="evidence", actual=str(exc)[:160]), checks={})
    print(json.dumps(report, ensure_ascii=True, allow_nan=False))
    return 0 if report["status"] == "pass" else 2


if __name__ == "__main__":
    raise SystemExit(main())

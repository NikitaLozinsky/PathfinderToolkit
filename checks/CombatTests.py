"""Small deterministic controls for the WotR evidence reader. No game files needed."""
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/Metadata"))
import combat


class LevelTests(unittest.TestCase):
    def setUp(self):
        self.spec = dict(level=3, classGuid="c", archetypes=["a"], prior=["choice"],
                         grant="feature", progression="p", excluded="armor")
        self.before = dict(ok=True, inCombat=False, gameId="game", area="area", session="a", save="one",
                           actor=dict(identity=dict(instance="actor", guid="unit"), equipment=[],
                                      classes=[dict(guid="c", level=2, archetypes=["a"])],
                                      facts=[dict(guid="choice", active=True, level=2, item=None)]))
        self.after = copy.deepcopy(self.before)
        self.after.update(session="b", save="two")
        self.after["actor"]["classes"][0]["level"] = 3
        self.facts = self.after["actor"]["facts"]
        self.facts.append(dict(guid="feature", active=True, level=3, item=None,
                               rank=1, sourceClass=None, progression="p"))

    def test_grant(self):
        def check():
            return combat.result(combat.grant, self.spec, self.before, self.after)
        self.assertEqual("pass", check()["status"])
        self.facts.append(self.facts[-1])
        self.assertEqual("after.count", check()["field"])
        self.facts.pop()
        self.facts[-1]["item"] = "ring"
        self.assertEqual("grant.item", check()["field"])
        self.facts[-1].update(item=None, progression=None)
        self.assertEqual("insufficient", check()["status"])
        self.facts.pop(0)
        self.assertEqual("after.prior.choice", check()["field"])


def fixture():
    actor = dict(identity=dict(instance="a"))
    target = dict(identity=dict(instance="t"))
    selected = dict(id="v", guid="spell", metamagic="None", point=False)
    snap = dict(ok=True, pid=1, session="test", area="area", gameId="game", generation=1, save="save",
                frame=1, time=1, actor=actor, target=target, selected=selected)
    events = []
    for kind, phase in [("cast", "before"), ("cast", "after"), ("delivery", "ended")]:
        events.append(dict(seq=len(events)+1, kind=kind, phase=phase, actor="a", target="t", frame=1, time=1,
                           source="spell", root=1, eventId=2, parent=None,
                           data=dict(ability="spell", variant="v", meta="None", duplicate=False, success=True)))
    page = dict(error=None, lost=0, gap=False, cursor=0, next=3, last=3, closed="closed",
                trace="id", session="test", generation=1, events=events)
    return dict(before=snap, after=copy.deepcopy(snap), trace="id", pages=[page])


def insert(f, index, *rows):
    page = f["pages"][0]
    page["events"][index:index] = rows
    for seq, event in enumerate(page["events"], 1):
        event["seq"] = seq
    page["next"] = page["last"] = len(page["events"])


class CaptureTests(unittest.TestCase):
    def test_foreign_gap_and_ambiguous(self):
        f = fixture()
        extra = dict(kind="deal", phase="after", actor="different", target="t", source="spell",
                     root=9, parent=None, eventId=10, time=1, frame=1, data={})
        insert(f, 1, extra)
        check = lambda: combat.result(combat.trace, f)
        self.assertEqual([9], check()["otherRoots"])
        extra.update(root=None, actor="a")
        self.assertEqual("trace.ambiguousSource", check()["field"])
        extra["seq"] += 1
        self.assertEqual("trace.sequence", check()["field"])
        f["pages"][0].update(lost=12, gap=True)
        self.assertEqual("trace.loss", check()["field"])

    def test_truncated_or_mixed(self):
        for key, value in (("last", 4), ("session", "other"), ("generation", 2), ("closed", "deadline")):
            f = fixture()
            f["pages"][0][key] = value
            self.assertEqual("insufficient", combat.result(combat.trace, f)["status"])
        f = fixture()
        f["pages"][0]["events"][-1]["root"] = None
        self.assertEqual("trace.delivery", combat.result(combat.trace, f)["field"])


class FireTests(unittest.TestCase):
    def setUp(self):
        expected = dict(rolls=2, bonus=0, extra=0, immune=False, percent=0, resistance=5)
        self.spec = dict(difficulty=1.0, parts=[expected])
        self.start = dict(hp=40, temp=3)
        self.part = dict(expected, kind="Fire", dice="D6", roll=12, plus=12, beforeReduction=12,
                         bypass=False, reduction=5, value=7, preRolled=None, half=False, decline="None")
        self.damage = dict(redirect=None, fake=False, ignoreReduction=False, half=False, halfSave=False,
                           limit=None, parts=[self.part], beforeDifficulty=7, difficulty=1, result=7,
                           vitals=dict(hp=36, temp=0))
        self.event = dict(seq=12, eventId=8, root=1, data=self.damage)

    def assess(self, half=False):
        return combat.result(combat.hit, self.spec, self.event, self.start, half)

    def test_resistance_and_absorption(self):
        r = self.assess()
        self.assertEqual((7, 3, 4, 36), (r["total"], r["absorbed"], r["lost"], r["final"]["hp"]))
        self.part.update(resistance=0, reduction=0, value=12)
        self.damage.update(beforeDifficulty=12, result=12, vitals=dict(hp=31, temp=0))
        r = self.assess()
        self.assertEqual(("damage.part[0].resistance", 5, 0, 8),
                         (r["field"], r["expected"], r["actual"], r["eventId"]))

    def test_immune_and_rounding(self):
        self.part.update(roll=11, plus=11, beforeReduction=5, value=0)
        self.damage.update(halfSave=True, beforeDifficulty=0, result=0, vitals=self.start)
        self.assertEqual("pass", self.assess(True)["status"])
        self.spec["parts"][0].update(immune=True, resistance=0)
        self.part.update(immune=True, resistance=0, reduction=0, beforeReduction=0)
        self.assertEqual("pass", self.assess(True)["status"])
        self.damage.update(redirect="ally")
        self.assertEqual("insufficient", self.assess(True)["status"])


class BuffTests(unittest.TestCase):
    def setUp(self):
        self.spec = dict(buff="accuracy", rank=1, descriptor="Insight", bonus=1, seconds=6, stacking="highest")
        old = dict(descriptor="Insight", value=2, stacks=False, id="old", source="previous", item=None)
        actor = dict(identity=dict(instance="a"), effects=[], attackBase=0, attackModifiers=[old],
                     vitals=dict(attack=2))
        self.evidence = dict(before=dict(actor=actor, selected=dict(guid="spell")),
                             during=dict(time=1, actor=copy.deepcopy(actor)),
                             after=dict(time=7, actor=copy.deepcopy(actor)))
        live = self.evidence["during"]["actor"]
        live["effects"].append(dict(id="b", guid="accuracy", rank=1, left=5, caster="a", ability="spell", item=None))
        live["attackModifiers"].append(dict(old, value=1, source="accuracy", id="b"))
        self.chain = [dict(kind="buffCheck", phase="after", data=dict(allowed=True, duration=6, guid="accuracy"),
                           actor="a", target="a", time=0, seq=1),
                      dict(kind="buff", phase="added", actor="a", target="a", seq=2, time=0,
                           data=dict(id="b", guid="accuracy", rank=1, left=6, vitals=dict(attack=2))),
                      dict(kind="buff", phase="removed", actor="a", target="a", seq=3, time=6,
                           data=dict(id="b", guid="accuracy"))]

    def test_highest_and_duplicate(self):
        run = lambda: combat.result(combat.applied, self.spec, self.evidence, self.chain)
        self.assertEqual(0, run()["delta"])
        self.chain.append(self.chain[1])
        self.assertEqual("buff.added", run()["field"])
        self.chain = self.chain[:1]
        self.assertEqual("insufficient", run()["status"])

    def test_lingering_bonus(self):
        run = lambda: combat.result(combat.removed, self.spec, self.evidence, self.chain)
        self.assertEqual("pass", run()["status"])
        self.evidence["after"]["actor"]["vitals"]["attack"] = 3
        self.assertEqual("stat.return", run()["field"])
        self.evidence["after"]["actor"]["attackModifiers"].pop()
        self.assertEqual("insufficient", run()["status"])


class OrderTests(unittest.TestCase):
    def setUp(self):
        f = self.evidence = fixture()
        f["actionId"] = "a1"
        self.receipt = f["pages"][0]["action"] = dict(actionId="a1", trace="id", status="finished",
                                                        acceptedFrame=1, startedFrame=1, finishedFrame=1,
                                                        result="Success")
        self.cmd = dict(kind="command", phase="end", actor="a", target="t", root=None, frame=1,
                        time=1, data=dict(ability="spell", variant="v", started=True, acted=True, result="Success"))
        insert(f, 3, self.cmd)

    def assess(self):
        return combat.result(combat.action, self.evidence)

    def test_interrupt_and_unknown(self):
        self.receipt.update(result="Interrupt")
        self.assertEqual("interrupted", self.assess()["status"])
        self.receipt.update(status="unknown")
        self.assertEqual("insufficient", self.assess()["status"])

    def test_command_is_not_an_effect(self):
        self.assertEqual("order.unobservedEffect", self.assess()["field"])
        event = dict(self.cmd, kind="attack", phase="after", root=1, data=dict(hit=False, fake=False))
        insert(self.evidence, 2, event)
        self.assertEqual("miss", self.assess()["outcome"])
        event.update(target="different")
        self.assertEqual("insufficient", self.assess()["status"])
        self.cmd["data"]["variant"] = "other"
        self.assertEqual("order.commandMismatch", self.assess()["field"])
        self.evidence["receipt"] = dict(self.receipt, startedFrame=9)
        self.assertEqual("order.conflictingReceipt", self.assess()["field"])

    def test_one_shared_slot(self):
        origin = dict(id="book", kind="spontaneous", level=3, count=4, cost=1)
        f = self.evidence
        variant = f["before"]["selected"]
        variant.update(resource=origin, slots=[0, 4, 4, 4])
        f["before"]["variants"] = [variant, dict(variant, id="metamagic")]
        f["after"] = copy.deepcopy(f["before"])
        f["after"]["selected"]["slots"][3] = 3
        f["after"]["selected"]["resource"]["count"] = 3
        event = dict(kind="resource", seq=5, actor="a", data=dict(id="book", level=3, old=4, count=3))
        events = [event]
        verify = lambda: combat.result(combat.debit, dict(resource=origin), f, events)
        self.assertEqual("pass", verify()["status"])
        f["after"]["selected"]["slots"][1] = 3
        self.assertEqual("cost.slots", verify()["field"])
        events.append(event)
        self.assertEqual("cost.debits", verify()["field"])
        events.clear()
        self.assertEqual("insufficient", verify()["status"])

    def test_evasion_and_spell_resistance(self):
        spec = dict(spellResistance=True, saveType="Reflex")
        finish = dict(data=dict(dc=21))
        sr = dict(seq=3, phase="after", target="t", kind="sr",
                  data=dict(resistance=32, immune=False, penetration=10, roll=20, resisted=True))
        save = dict(seq=4, phase="after", target="t", kind="save",
                    data=dict(type="Reflex", dc=21, passed=True, auto=False, roll=20, stat=-1, bonus=0,
                              evasion=True, improved=False))
        result = lambda: combat.resistance_and_save(spec, finish, [sr, save], "t")
        self.assertEqual(("resisted", False), result())
        sr["data"].update(resisted=False, resistance=30)
        self.assertEqual(("evaded", False), result())
        save["data"].update(roll=1, stat=40, passed=False, improved=True)
        self.assertEqual(("hit", True), result())


if __name__ == "__main__":
    unittest.main()

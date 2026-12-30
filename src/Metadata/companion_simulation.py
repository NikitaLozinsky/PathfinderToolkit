"""Bounded personal-dialogue forecasts. Only authored choices, never game input or scripted encounters."""
from collections import defaultdict, deque

from companion_routes import bindings
from companion_state import flag_value, match_event, snapshot


def initial(project, slot):
    if slot == "new":
        return dict(saveId=None, actor=dict(role="InParty"), flags={}, objectives={}, quests={},
                    answers=[], cues=[], historyRecorded=["selected", "shown"])
    saved = snapshot(project, slot)
    if saved["status"] == "different_project" or saved["actor"]["role"] not in ("InParty", "Remote"):
        raise ValueError("Select a verified save with this companion already recruited")
    saved.pop("conditions")
    return saved


def apply(story, state, actions):
    flags, quests, objectives = state["flags"], state["quests"], state["objectives"]
    changed = set()
    for action in actions:
        name, arg = next(iter(action.items()))
        if name in ("set", "add"):
            for key, value in arg.items():
                stages = story.get("stages", {}).get(key)
                old = flags.get(key, 0)
                if stages:
                    current = flag_value(story, flags, key)
                    value = stages[value]["value"]
                    if (stages[current].get("final") or key in changed) and value != old:
                        raise ValueError(f"{key} cannot change from {current}")
                target = old + value if name == "add" else value
                if not -(2**31) <= target < 2**31:
                    raise ValueError(f"{key} would overflow")
                flags[key] = target
                changed.add(key)
        elif name in ("give", "complete", "fail"):
            parent = next(q for q, spec in story["quests"].items() if arg in spec["objectives"])
            expected = "None" if name == "give" else "Started"
            if objectives.get(arg, "None") != expected or quests.get(parent) in ("Completed", "Failed"):
                raise ValueError(f"{name} needs {arg}={expected} and unfinished {parent}")
            status = dict(give="Started", complete="Completed", fail="Failed")[name]
            objectives[arg] = status
            final = story["quests"][parent]["objectives"][arg].get("final")
            quests[parent] = status if final else "Started"
        elif name == "money":
            state["money"] += arg
        else:
            raise ValueError("unhandled action " + name)


def simulate(project, slot, choices=(), max_states=10000, max_depth=24):
    if not 0 < max_states <= 50000 or not 0 < max_depth <= 100:
        raise ValueError("expected max-states 1..50000 and max-depth 1..100")
    if "content" not in project:
        raise ValueError("simulation requires a portable project")
    story = project["content"]["story"]
    dialog, ids = project["dialog"], project["guids"]
    nodes = {n["key"]: n for n in dialog["nodes"]}
    root = "CampDialog"
    if root not in nodes:
        raise ValueError("CampDialog missing")
    bound = bindings(story)
    flags = set(project["content"]["flagKeys"])
    children = defaultdict(list)
    for link in dialog["transitions"]:
        children[link["fromKey"]].append(link["toKey"])
    for key in choices:
        if key not in nodes or nodes[key]["kind"] != "answer":
            raise ValueError("unknown answer " + key)
    saved = initial(project, slot)
    original = dict(flags={k: v for k, v in saved["flags"].items() if v is not None},
                    quests=saved["quests"], objectives=saved["objectives"], money=0,
                    selected=set(saved["answers"]), shown=set(saved["cues"]), current=set())

    def read(field, key, expected):
        if field == "area":
            return expected if ids.get(expected, expected) == saved.get("area") else saved.get("area")
        if field == "chapter":
            return saved.get(field)
        if key not in ids:
            return None
        if field == "roster" and key == "Companion":
            return saved["actor"]["role"] if expected in ("InParty", "Remote", "ExCompanion", "Absent") else None
        if field == "flags":
            return flag_value(story, state["flags"], key)
        if field == "unlocked":
            return key in state["flags"]
        if field in ("objectives", "quests"):
            return state[field].get(key, "None")
        if field in ("selected", "shown"):
            if key in state[field] or field in saved["historyRecorded"]:
                return key in state[field]
        if field == "banters" and "banters" in saved:
            return key in saved["banters"]
        return None

    def progress():
        facts = {**state["flags"], **state["quests"], **state["objectives"]}
        for k in facts.keys() & story.get("stages", {}).keys():
            facts[k] = flag_value(story, state["flags"], k)
        return dict(facts=facts, baseReward=state["money"])

    # Forget only history which no dialogue rule consults. This merges idle conversations.
    relevant = {n["key"] for n in nodes.values() if n.get("showOnce") or n.get("showOnceCurrentDialog")}
    def collect(rule):
        relevant.update(rule.get("selected", []))
        relevant.update(rule.get("shown", []))
        for child in rule.get("any", []):
            collect(child)
        if "not" in rule:
            collect(rule["not"])
    for _, event in bound.values():
        collect(event.get("when", {}))
    for n in nodes.values():
        for field in ("conditions", "showConditions", "selectConditions"):
            relevant.update(c["target"] for c in n.get(field, {}).get("items", []))

    def advance(node, *, check_only=False):
        kind, key = node["kind"], node["key"]
        if kind == "check" or node.get("cueStrategy") == "Random":
            raise ValueError("requires game roll or random cue")
        if key in story.get("roster", {}):
            raise ValueError("requires game roster change")
        field = "selected" if kind == "answer" else "shown"
        if node.get("showOnce"):
            used = read(field, key, True)
            if used is None:
                raise ValueError("missing history for " + key)
            if used:
                return f"already {field}"
        if node.get("showOnceCurrentDialog") and key in state["current"]:
            return "already used in conversation"
        for name in ("conditions", "showConditions", "selectConditions"):
            group = node.get(name, {})
            results = []
            for c in group.get("items", []):
                target = c["target"]
                if c["type"] == "answer_selected":
                    ok = target in state["current"] if c["currentDialog"] else read("selected", target, True)
                    if ok is None:
                        raise ValueError("missing history for " + target)
                elif c["type"] == "flag_unlocked":
                    values = c["values"]
                    ok = target in state["flags"] and (not values or
                         (state["flags"][target] in values) != c["exceptValues"])
                else:
                    raise ValueError("unhandled condition " + c["type"])
                results.append(ok != c["not"])
            if results and not (any if group["operation"] == "Or" else all)(results):
                return name
        name, event = bound.get(key, ("", {}))
        marker = "Played_" + name
        if name and marker in state["flags"]:
            return "already played " + name
        ok, why = match_event(story, event, read)
        if ok is None:
            raise ValueError(why)
        if not ok:
            return why
        if event.get("travel"):
            raise ValueError("requires area transition")
        if set(event) - {"node", "actions", "when", "once"} or node.get("finishActions") or node.get("onStop"):
            raise ValueError("unhandled event or deferred action")
        if check_only:
            return None
        for a in node.get({"dialog":"startActions","cue":"onShow","answer":"onSelect"}.get(kind), []):
            if a["type"] not in ("unlock_flag", "increment_flag"):
                raise ValueError("unhandled action " + a["type"])
            if a["type"] == "unlock_flag" or a["unlockIfNot"] or a["target"] in state["flags"]:
                apply(story, state, [{"set" if a["type"] == "unlock_flag" else "add": {a["target"]: a["value"]}}])
        apply(story, state, event.get("actions", []))
        if name and marker in flags:
            state["flags"][marker] = 0
        if key in relevant:
            state[field].add(key)
            state["current"].add(key)
        return None

    queue = deque([(None, root, original, [], [], None)])
    paths, stopped, limits = {}, {}, {}
    visited, covered = set(), set()
    trace, status = [], "scanned"
    while queue:
        source, key, before, route, steps, cue = queue.popleft()
        node = nodes[key]
        if node["kind"] == "cue":
            cue = key
        answer = node["kind"] == "answer"
        if choices and answer and (len(route) == len(choices) or key != choices[len(route)]):
            continue
        if answer and len(route) == max_depth:
            limits.setdefault("maxDepth", dict(path=route, node=key))
            continue
        if len(visited) >= max_states:
            limits["maxStates"] = dict(path=route, node=key)
            break
        signature = (source, key, len(route) if choices else None, before["money"],
                     *(frozenset(before[k].items()) for k in ("flags", "objectives", "quests")),
                     *(frozenset(before[k]) for k in ("selected", "shown", "current")))
        if signature in visited:
            continue
        visited.add(signature)
        state = {k: v.copy() if k != "money" else v for k, v in before.items()}
        if choices and answer:
            # Compare all predictable alternatives before the selected answer changes the state.
            options = {}
            for option in children[cue]:
                if nodes[option]["kind"] != "answer":
                    continue
                try:
                    options[option] = advance(nodes[option], check_only=True) is None
                except ValueError:
                    options[option] = None
        try:
            reason = advance(node)
            code = "blocked"
        except ValueError as exc:
            reason, code = str(exc), "unknown"
        if reason:
            stopped.setdefault((key, code), dict(node=key, code=code, reason=reason,
                                               path=route, line=node["sourceLine"]))
            continue
        if source:
            covered.add((source, key))
        if answer:
            route = route + [key]
            if key not in paths:
                paths[key] = dict(path=route, **progress())
        links = children[key]
        if len(links) > 1 and any(nodes[k]["kind"] in ("cue", "check") for k in links):
            stopped.setdefault((key, "unknown"), dict(node=key, code="unknown", reason="ordered cue selection",
                               path=route, line=node["sourceLine"]))
            continue
        if choices and (answer or steps and not steps[-1]["end"]):
            if answer:
                step = dict(choice=key, guid=node["guid"], line=node["sourceLine"], options=options,
                            cue=cue, cueGuid=ids.get(cue), history=node.get("addToHistory", False))
            else:
                step = steps[-1]
                steps = steps[:-1]
            steps = steps + [dict(step, end=not links, **progress())]
            trace = steps
            if len(route) == len(choices) and all(nodes[k]["kind"] == "answer" for k in links):
                status = "forecast"
                break
        if links:
            for target in links:
                queue.append((key, target, state, route, steps, cue))
        else:
            state["current"].clear()
            queue.append((None, root, state, route, steps, None))
    if limits:
        status = "limited"
    elif choices and status != "forecast":
        status = "stopped"
    edges = [(e["fromKey"], e["toKey"]) for e in dialog["transitions"]]
    result = dict(owner=project["owner"], version=project["version"], mode="personal_dialogue",
                  source=dialog["sourceFile"], sha256=dialog["sourceSha256"], initial=saved,
                  status=status, states=len(visited), limits=limits, paths=paths, stops=list(stopped.values()),
                  covered=[edge for edge in edges if edge in covered],
                  skipped=[edge for edge in edges if edge not in covered])
    if choices:
        recruitment = [k for k, n in nodes.items() if any(a["type"] == "recruit_companion" and
                       a["companionGuid"] == ids["Companion"] for a in n.get("onSelect", []))]
        result.update(steps=trace, pending=choices[len(trace):], companionGuid=ids["Companion"],
                      meeting=dialog["rootDialog"], recruitment=recruitment)
        if status != "forecast":
            target = choices[len(trace)] if result["pending"] else None
            result["firstStop"] = dict(path=choices[:len(trace)], next=target,
                                       line=nodes[target]["sourceLine"] if target else trace[-1]["line"],
                                       reason=next(reversed(stopped.values()))["reason"] if stopped else
                                       "search limit" if limits else "no matching answer at current cue")
    return result

"""Check author dialogue edges without loading WotR. Never present a structural path as a playthrough."""
from collections import defaultdict, deque
import json

from companion_state import match


def bindings(story):
    return {event["node"]: (key, event) for key, event in story.get("events", {}).items() if "node" in event}


def contradiction(rule, parents):
    """Prove a contradiction only from exact facts asserted by the same conjunction."""
    exact = {}
    for field, data in rule.items():
        if field in ("not", "any"):
            continue
        pairs = ([(None, data)] if field in ("area", "alignment", "chapter", "mythic")
                 else [(key, True) for key in data] if isinstance(data, list) else data.items())
        for key, value in pairs:
            if not isinstance(value, dict):
                exact[field, key] = value
            elif "min" in value and value.get("max") == value["min"]:
                exact[field, key] = value["min"]
    for goal, state in rule.get("objectives", {}).items():
        parent = parents.get(goal)
        quest = exact.get(("quests", parent))
        if quest == "None" and state != "None":
            return f"objectives.{goal}={state} requires quests.{parent}"
    ok, reason = match(rule, lambda field, key, expected: exact.get((field, key)))
    if ok is False:
        return reason
    if "any" in rule and all(contradiction(child, parents) for child in rule["any"]):
        return "all alternatives contradict their own requirements"
    return None


def conflict(node, event, parents):
    reason = contradiction(event.get("when", {}), parents)
    if reason:
        return reason
    signs = {}
    for field in ("conditions", "showConditions", "selectConditions"):
        group = node.get(field, {})
        if group.get("operation") != "And":
            continue
        for term in group.get("items", []):
            signature = json.dumps({key: value for key, value in term.items() if key not in ("sourceLine", "not")}, sort_keys=True)
            if signs.setdefault(signature, term["not"]) != term["not"]:
                return f"{term['type']} {term['target']} required and forbidden"
    return None


def external(rule, ids):
    for field, data in rule.items():
        if field in ("not", "any"):
            if any(external(part, ids) for part in ([data] if field == "not" else data)):
                return True
        elif field not in ("flags", "selected", "shown", "unlocked", "quests", "objectives") or any(k not in ids for k in data):
            return True
    return False


def walk(edges, roots, excluded):
    previous = {}
    work = deque((key, None) for key in sorted(roots))
    while work:
        key, parent = work.popleft()
        if key in previous or key in excluded:
            continue
        previous[key] = parent
        work.extend((child, key) for child in edges.get(key, []))
    return previous


def path(previous, key):
    route = []
    while key is not None:
        route.append(key)
        key = previous[key]
    return route[::-1]


def graph(project):
    if "content" not in project:
        raise ValueError("routes: expected a portable author project")
    story, dialog = project["content"]["story"], project["dialog"]
    bound = bindings(story)
    parents = {g: q for q, quest in story.get("quests", {}).items() for g in quest["objectives"]}
    nodes = {n["key"]: n for n in dialog["nodes"] if n["kind"] != "flag"}
    roots = {k for k, n in nodes.items() if n["kind"] == "dialog"}
    for spec in story.get("insertions", {}).values():
        roots.update(spec[f] for f in ("comment", "choice") if f in spec)
    children, incoming = defaultdict(list), defaultdict(list)
    for link in dialog["transitions"]:
        a, b = link["fromKey"], link["toKey"]
        children[a].append(b)
        incoming[b].append(a)
    errors, unknown, rewards, blocked = [], [], [], {}
    def source(key):
        node = nodes[key]
        loc = dict(node=key, guid=node["guid"], file=node["sourceFile"], line=node["sourceLine"])
        if key in bound:
            loc["rule"] = project["manifest"]["story"] + "#events." + bound[key][0]
        return loc
    for key, node in nodes.items():
        event = bound.get(key, (None, {}))[1]
        why = conflict(node, event, parents)
        if why:
            blocked[key] = why
            errors.append(dict(code="contradiction", reason=why, **source(key)))
        if node["kind"] == "check":
            unknown.append(dict(reason="skill_check", **source(key)))
        elif external(event.get("when", {}), project["guids"]) or event.get("travel") or key in story.get("roster", {}):
            unknown.append(dict(reason="game_context", **source(key)))
    raw = walk(children, roots, set())
    reachable = walk(children, roots, blocked)
    ends = {k for k in nodes if not children[k] and nodes[k]["kind"] != "answers_list"}
    finishes = walk(incoming, ends, blocked)
    orphans = set(nodes) - raw.keys()
    while orphans:
        key = min(orphans, key=lambda name: (bool(incoming[name]), name))
        errors.append(dict(code="orphan", reason="no authored entrance", **source(key)))
        orphans.difference_update(walk(children, (key,), set()))
    # Report the first obstruction, not every descendant of a closed loop or disabled branch.
    for key, node in nodes.items():
        if key in blocked:
            continue
        if key in reachable and key not in finishes and (key in roots or reachable[key] in finishes):
            errors.append(dict(code="no_exit", path=path(reachable, key), reason="no terminal continuation", **source(key)))
        event = bound.get(key, (None, {}))[1]
        for action in event.get("actions", []):
            if "money" in action or "complete" in action and action["complete"] in parents:
                route = path(reachable, key) if key in reachable else path(raw, key) if key in raw else []
                first = next((k for k in route if k in blocked), None)
                rewards.append(dict(action=action, path=route, reachable=key in reachable,
                                    blockedBy=first if route else "orphan", **source(key)))
    return dict(owner=project["owner"], mode="structure", status="conflict" if errors else "checked",
                source=dialog["sourceFile"], sha256=dialog["sourceSha256"], roots=sorted(roots),
                nodes=len(nodes), reachable=len(reachable), errors=errors, unknown=unknown, rewards=rewards,
                transitions=[{k: e[k] for k in ("fromKey", "toKey", "kind", "sourceLine")} for e in dialog["transitions"]])

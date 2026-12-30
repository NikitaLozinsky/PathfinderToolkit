"""One self-contained WotR area. The same half-metre cells drive author checks and navigation."""
from collections import defaultdict, deque
from contextlib import closing
import re
import sqlite3

from companion_story import fields, integer, sequence, text, vector


def escape(story, objects, dialog):
    links = defaultdict(list)
    for edge in dialog["transitions"]:
        links[edge["fromKey"]].append(edge["toKey"])
    nodes = {node["key"]: node for node in dialog["nodes"]}
    travel = {e["node"]: e["travel"] for e in story.get("events", {}).values() if "travel" in e}
    if "enter" not in travel.values():
        raise ValueError("room: missing travel enter answer")
    for key in travel:
        if links[key] or nodes[key].get("showOnce") or nodes[key].get("onSelect") or key in story.get("roster", {}):
            raise ValueError(f"room: {key} must be a repeatable terminal travel answer")
    # Always provide a way out, even if every companion leaves or the quest fails.
    locked = {e["node"] for e in story["events"].values() if "node" in e and e.get("travel") != "return"}
    def available(key):
        node = nodes[key]
        return (key not in locked and not node.get("showOnce") and not node.get("showOnceCurrentDialog")
                and not any(node.get(k, {}).get("items") for k in ("showConditions", "selectConditions", "conditions")))
    for obj in objects.values():
        if obj["kind"] == "exit" and not obj.get("when") and available(obj["dialog"]):
            roots = links[obj["dialog"]]
            if len(roots) == 1 and available(roots[0]) and any(
                    travel.get(key) == "return" and available(key) for key in links[roots[0]]):
                return obj
    raise ValueError("room: require an unconditional exit object with a permanent return answer")


def layout(content, dialog, index):
    story = content["story"]
    room = fields(story["room"], ("title", "sourceArea", "returnPoint", "access", "size", "entry", "floor",
                                 "blocks", "lights", "decor", "npcs", "effects", "setting"), "room")
    text(room.get("title"), "room.title")
    if room.get("setting", "Underground") not in ("Underground", "Urban", "Forest", "Highlands", "Abyss", "Desert"):
        raise ValueError("room.setting: expected WotR AreaSetting")
    if index:
        with closing(sqlite3.connect(index.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            if not db.execute("SELECT 1 FROM links l JOIN objects o ON l.source=o.id WHERE o.guid=? AND "
                              "l.field='Data.m_Area' AND l.target=?", (room["returnPoint"], room["sourceArea"])).fetchone():
                raise ValueError("room.returnPoint: not an entry into sourceArea")
    if len(sequence(room.get("size"), "room.size")) != 2:
        raise ValueError("room.size: expected width and depth")
    w, d = room["size"]
    for side in (w, d):
        integer(side, "room.size", 6, 32)
    objects = {k: v for k, v in story.get("objects", {}).items() if v["area"] == "RoomArea"}
    exit_obj = escape(story, objects, dialog)
    obstacles, gates, targets = [], [], {}

    def position(p, name, floor=True):
        vector(p, name + ".position")
        x, y, z = p
        if abs(x) > w / 2 or abs(z) > d / 2 or (y != 0 if floor else not -1 <= y <= 8):
            raise ValueError(f"{name}.position: outside room or off floor")
        return p

    def color(value, name):
        if not isinstance(value, str) or not re.fullmatch("#[0-9A-Fa-f]{6}", value):
            raise ValueError(f"{name}: expected #RRGGBB")

    def footprint(p, a, b, name, gate=False):
        if not all(type(side) in (int, float) and 0 < side <= 32 for side in (a, b)):
            raise ValueError(f"{name}: non-positive or oversized footprint")
        if abs(p[0]) + a / 2 > w / 2 + .001 or abs(p[2]) + b / 2 > d / 2 + .001:
            raise ValueError(f"{name}: footprint outside room")
        (gates if gate else obstacles).append((p[0], p[2], a / 2 + .3, b / 2 + .3))

    color(room.get("floor"), "room.floor")
    entry = position(room.get("entry"), "room.entry")
    for i, effect in enumerate(room.get("effects", [])):
        position(effect.get("position"), f"room.effects[{i}]", False)
    for group in ("blocks", "lights", "decor"):
        for i, row in enumerate(sequence(room.get(group, []), "room." + group)):
            name = f"room.{group}[{i}]"
            keys = {"blocks": ("size", "color", "obstacle"), "lights": ("color", "range", "intensity"),
                    "decor": ("model", "yaw", "footprint")}[group]
            fields(row, ("position", *keys), name)
            p = position(row.get("position"), name, False)
            if group != "decor":
                color(row.get("color"), name + ".color")
            if group == "blocks":
                vector(row.get("size"), name + ".size")
                a, h, b = row["size"]
                if min(a, h, b) <= 0 or max(a, h, b) > 32 or type(row.get("obstacle", True)) is not bool:
                    raise ValueError(f"{name}: expected positive dimensions and optional boolean obstacle")
                if row.get("obstacle", True):
                    footprint(p, a, b, name)
            elif group == "lights":
                for key in ("range", "intensity"):
                    if type(row.get(key)) not in (float, int) or not 0 < row[key] <= 40:
                        raise ValueError(f"{name}.{key}: expected 0..40")
            else:
                model = content.get("assets", {}).get("models", {}).get(row.get("model"))
                if not model or model.get("skin"):
                    raise ValueError(f"{name}.model: expected static model")
                integer(row.get("yaw", 0), name + ".yaw", -360, 360)
                if "footprint" in row:
                    if len(sequence(row["footprint"], name + ".footprint")) != 2:
                        raise ValueError(f"{name}.footprint: expected world width and depth")
                    footprint(p, *row["footprint"], name)
    doors = [obj for obj in objects.values() if obj["kind"] == "door"]
    if len(doors) > 1:
        raise ValueError("room: one dynamic door supported")
    for key, obj in {**objects, **room.get("npcs", {})}.items():
        p = targets[key] = position(obj.get("position"), "room." + key)
        if obj.get("kind") == "door":
            sides = (obj.get("width", 2), .25)
            footprint(p, *(sides[::-1] if obj.get("yaw", 0) % 180 else sides), key, gate=True)
        elif obj.get("kind") in ("chest", "note", "lever", "exit"):
            footprint(p, .8, .8, key)

    def inside(x, z, rects):
        return any(abs(x - cx) < a and abs(z - cz) < b for cx, cz, a, b in rects)

    def cell(x, z):
        if abs(x) >= w / 2 - .3 or abs(z) >= d / 2 - .3 or inside(x, z, obstacles):
            return "#"
        return "+" if inside(x, z, gates) else "."

    rows = room["grid"] = ["".join(cell(i / 2 + .25, j / 2 + .25) for i in range(-w, w))
                           for j in range(-d, d)]
    start = (int(entry[0] * 2 + w), int(entry[2] * 2 + d))
    def reachable(closed):
        pending, seen = deque([start]), set()
        while pending:
            i, j = pending.popleft()
            if ((i, j) in seen or not 0 <= i < w * 2 or not 0 <= j < d * 2
                    or rows[j][i] in ("#+" if closed else "#")):
                continue
            seen.add((i, j))
            pending.extend(((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)))
        return seen

    front = reachable(True)
    if not front:
        raise ValueError("room.entry: blocked")
    back = reachable(False) if gates else front
    for key, (x, _, z) in targets.items():
        obj = objects.get(key)
        near = obj is exit_obj or obj and obj.get("kind") in ("lever", "door")
        cells = front if near else back
        radius = 1.45 if obj else .46
        if not any(((i - w) / 2 + .25 - x)**2 + ((j - d) / 2 + .25 - z)**2 <= radius**2 for i, j in cells):
            raise ValueError(f"room.{key}: unreachable from entry")

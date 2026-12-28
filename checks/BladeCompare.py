# /// script
# requires-python = ">=3.13"
# dependencies = ["pillow>=11,<14"]
# ///
"""Compare isolated SingingBlade captures without modifying either input."""
import argparse
from collections import Counter
from html import escape
import json
import math
import os
from pathlib import Path
from urllib.parse import quote

from PIL import Image, ImageChops, ImageOps
from BladePoseReport import inspect

FIELDS = ("studio", "elevation", "body", "gender", "left", "guid", "bone", "pose", "clip",
          "phase", "width", "height", "zoom", "screen", "scale", "ambient", "intensity")


def equal(a, b):
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(equal(x, y) for x, y in zip(a, b))
    if type(a) in (int, float) and type(b) in (int, float):
        return math.isclose(a, b, abs_tol=1e-5)
    return type(a) is type(b) and a == b


def difference(first, second, output, size):
    with Image.open(first) as a, Image.open(second) as other:
        if a.size != size or other.size != size or size != (1920, 1440):
            raise ValueError("dimensions")
        r, g, b = ImageChops.difference(a.convert("RGB"), other.convert("RGB")).split()
        base = ImageOps.colorize(a.convert("L"), "#0b1018", "#667181")
    delta = ImageChops.lighter(ImageChops.lighter(r, g), b)
    histogram = delta.histogram()
    # Frozen renders can differ by a few RGB levels even on the background.
    mask = delta.point(lambda v: 255 if v > 12 else 0)
    base.paste("#ffb638", mask=mask)
    base.save(output)
    return sum(histogram[1:]), sum(histogram[13:])


def compare(first, second, out):
    first, second, out = (p.resolve() for p in (first, second, out))
    if any(out.is_relative_to(p) or p.drive != out.drive for p in (first, second)):
        raise ValueError("Use a separate output directory on the same drive as the captures")
    a, b = inspect(first), inspect(second)
    out.mkdir(parents=True, exist_ok=False)
    rows = []

    def link(path):
        return quote(Path(os.path.relpath(path, out)).as_posix())

    for actor in ("hero", "second"):
        for shot in ("belt0", "idle0", "attack0", "attack1", "attack2"):
            key = actor + "-" + shot
            name = key + ".png"
            x, y = a["frames"].get(name), b["frames"].get(name)
            row = dict(id=key, status="excluded", reasons=[])
            rows.append(row)
            for label, data, folder, metadata in (("A", a, first, x), ("B", b, second, y)):
                for scope in ("body", "session", "inputs", key[:-1], key):
                    row["reasons"].extend(label + " " + issue for issue in data["issues"].get(scope, ()))
                if metadata is None:
                    row["reasons"].append(label + " missing")
                else:
                    row[label] = dict(image=link(folder / name), metadata=link(folder / (key + ".json")),
                                      clip=metadata["clip"], phase=metadata["phase"], frame=metadata["frame"])
            if x and y:
                row["reasons"].extend(k for k in FIELDS if k not in x or k not in y or not equal(x[k], y[k]))
            if row["reasons"]:
                continue
            diff = out / name
            try:
                changed, strong = difference(first / name, second / name, diff, (x["width"], x["height"]))
            except (ValueError, OSError) as error:
                row["reasons"].append(type(error).__name__)
                continue
            row.update(status="changed" if strong else ("noise" if changed else "same"), pixels=changed, strong=strong, diff=diff.name)
    counts = Counter(r["status"] for r in rows)
    result = dict(counts={s: counts[s] for s in ("same", "changed", "noise", "excluded")}, rows=rows,
                  hashes={"A": a["hashes"], "B": b["hashes"]})
    (out / "comparison.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    (out / "index.html").write_text(page(result), encoding="utf-8")
    return result


def page(result):
    counts = result["counts"]
    parts = ["""<!doctype html><html lang="ru"><meta charset="utf-8">
<title>SingingBlade · сравнение</title>
<style>
body{background:#10141d;color:#edf1fa;font:16px system-ui;margin:3vw auto;max-width:1400px;padding:0 3vw}
a{color:#9cd9ff}h2{font-size:18px;margin-top:2em}small,p{color:#bfcada}
section{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));overflow-wrap:anywhere;gap:12px;break-inside:avoid}
@media(max-width:650px){section{grid-template-columns:1fr}}
img{aspect-ratio:4/3;width:100%;display:block;border-radius:6px;margin:6px 0}strong{color:#ffd482}
</style><h1>SingingBlade · сравнение поз</h1>""",
             f'Совпали {counts["same"]} · Изменились {counts["changed"]} · В пределах допуска {counts["noise"]} · Исключены {counts["excluded"]}',
             '<p>А — эталон, Б — второй вариант. Справа оранжевым выделены пиксели, где разница превышает 12 уровней RGB хотя бы в одном канале. '
             'Откройте кадр для просмотра оригинала.</p>',
             '<a href="comparison.json">Данные и SHA256 всех входов</a>']
    for path in sorted(set(result["hashes"]["A"]) | set(result["hashes"]["B"])):
        x, y = (result["hashes"][side].get(path, "—") for side in ("A", "B"))
        if x != y:
            parts.append(f'<p>{escape(path)} · {escape(x[:12])} → {escape(y[:12])}</p>')
    for row in sorted(result["rows"], key=lambda r: r["status"] != "changed"):
        actor, shot = row["id"].split("-")
        who = "Герой" if actor == "hero" else "Спутник"
        pose = {"belt0": "на поясе", "idle0": "стойка"}.get(shot, "атака " + str(int(shot[-1]) + 1))
        parts.append(f'<h2>{who} · {pose}</h2><section>')
        for side, label in (("A", "А"), ("B", "Б")):
            data = row.get(side)
            if not data:
                parts.append("<div>Кадр отсутствует</div>")
                continue
            url = data["image"]
            parts.append(f'<div>{label} · фаза {data["phase"]:.5f}<a href="{url}"><img loading="lazy" src="{url}" alt="{pose}"></a>'
                         f'<a href="{data["metadata"]}">{escape(data["clip"])} · {data["frame"]}</a></div>')
        if row["reasons"]:
            parts.append('<div><strong>Исключено</strong><p>' + escape(", ".join(row["reasons"])) + '</p></div>')
        else:
            url = row["diff"]
            parts.append(f'<div>Выше порога · {row["strong"]:,} пикс.<a href="{url}"><img loading="lazy" src="{url}" alt="Разница"></a>'
                         f'<small>Все отличия, включая шум · {row["pixels"]:,} пикс.</small></div>')
        parts.append("</section>")
    return "\n".join(parts) + "</html>"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("first", "second", "out"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    summary = compare(args.first, args.second, args.out)["counts"]
    print(summary)
    raise SystemExit(int(summary["excluded"] > 0))

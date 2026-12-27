"""Export portable Class Lab profiles from local indexes."""
import argparse
from collections import defaultdict
from contextlib import closing
import json
from pathlib import Path
import re
import sqlite3
from tempfile import TemporaryDirectory

from class_lab import Reports, bp, default_progression_path, dossier
from progressions import _annotate_grant, _resolve_entity

CYCLES = {
    "FighterClass": "Перед атакой выбрать приём под защиту противника. После движения доступен одиночный удар, на месте — полная атака. Набор приёмов зависит от выбранных талантов.",
    "BarbarianClass": "Решить, когда включить ярость, следить за запасом раундов. После исчерпания перейти к обычным атакам.",
    "MagusClass": "Распределить резерв между усилениями оружия. Перед сочетанием удара и заклинания проверить доступность Spell Combat и движение.",
    "DuelistClass": "Подготовить парирование. При успехе проверить доступность ответного удара. Контратака зависит от условий боя.",
}
GAPS = (OSError, ValueError, KeyError, IndexError, sqlite3.Error)


def profile(game, index, cls):
    guid = cls["guid"]
    revision = index["versions"]["blueprintRevision"]
    if not re.fullmatch("[0-9a-f]{32}", guid) or not re.fullmatch("[0-9a-fA-F]{64}", revision):
        raise ValueError("Invalid class GUID or revision")
    gaps = []
    try:
        with closing(sqlite3.connect((bp.CACHE / f"{game}.sqlite").as_uri() + "?mode=ro", uri=True)) as db:
            report = Reports(game, db)
            if report.revision != revision:
                raise ValueError("Index revision mismatch")
            result = dossier(report, index, guid)
        levels = result["levels"]
        for issue in result["unresolved"]:
            ref = issue.get("guid")
            gaps.append("Неполная связь" + (f" · {ref}" if re.fullmatch("[0-9a-f]{32}", ref or "") else ""))
    except GAPS:
        gaps.append("Полное досье недоступно. Показаны выдачи из снимка прогрессий без таблиц характеристик.")
        levels = defaultdict(lambda: {"grants": [], "stats": {}})
        progression = index["progressions"].get(cls["progressionGuid"], {})
        for entry in progression.get("entries", []):
            levels[entry["level"]]["grants"].append(_annotate_grant(index, entry))

    name = cls["name"]
    cycle = CYCLES.get(name)
    if not cycle:
        gaps.append("Боевой цикл требует отдельного разбора.")
    title = game + " · " + (name if re.fullmatch(r"[\w-]+", name) else guid)
    lines = ["[Оглавление](README.md)", "", "# " + title, "", f"GUID `{guid}`  ",
             f"Ревизия блюпринтов `{revision}`", "", "## Боевой цикл · интерпретация", "",
             cycle or "Нет проверенного описания.", "", "## Базовая прогрессия", "",
             "Выбор означает доступный слот. Прочерк в выдачах означает отсутствие записи в снимке.",
             "", "| Уровень | Базовая атака | Стойкость | Реакция | Воля | Выдачи |",
             "|---:|---:|---:|---:|---:|---|"]
    for number, row in sorted(levels.items()):
        stats = [str(row["stats"].get(k, {}).get("total", "—"))
                 for k in ("BaseAttackBonus", "FortitudeSave", "ReflexSave", "WillSave")]
        grants = []
        for grant in row["grants"]:
            label = grant.get("name") or ""
            if not re.fullmatch(r"[\w-]+", label):
                label = grant["guid"]
                gaps.append(f"Уровень {number} · вместо названия использован GUID.")
            grants.append(("выбор " if grant["isSelection"] else "") + label)
        lines.append("| " + " | ".join([str(number), *stats, ", ".join(grants) or "—"]) + " |")
    if not levels:
        gaps.append("Нет записей уровней.")
    lines.extend(["", "## Пробелы", ""] + ["- " + s for s in dict.fromkeys(gaps or ["Не выявлены в пределах досье."])])
    return f"{game}-{guid}.md", title, "\n".join(lines) + "\n"


def export(requests, output):
    pages = {}
    notes = set()
    for game, query in sorted(set(requests)):
        if game not in ("KM", "WOTR") or not query.strip():
            raise ValueError("Expected KM:class or WOTR:class")
        try:
            index = json.loads(default_progression_path(game).read_text(encoding="utf8"))
            if index["game"] != game:
                raise ValueError("Index belongs to another game")
            matches = _resolve_entity(index["classes"], query)
        except GAPS:
            notes.add(game + " · индекс прогрессий недоступен.")
            continue
        if not matches:
            notes.add(game + " · совпадений по запросу нет.")
        for cls in matches:
            filename, title, body = profile(game, index, cls)
            pages[filename] = (title, body)
    toc = ["# Досье классов", ""]
    if not pages:
        toc.append("Нет доступных досье.")
    for filename, (title, _) in sorted(pages.items()):
        toc.append(f"- [{title}]({filename})")
    toc.extend(["", *sorted(notes)])
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError("Choose a new export directory")
    with TemporaryDirectory(dir=output.parent) as temp:
        folder = Path(temp) / "profiles"
        folder.mkdir()
        for filename, (_, body) in pages.items():
            (folder / filename).write_bytes(body.encode())
        (folder / "README.md").write_bytes(("\n".join(toc).rstrip() + "\n").encode())
        folder.rename(output)
    return len(pages)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("classes", nargs="+")
    args = parser.parse_args()
    try:
        count = export([tuple(s.split(":", 1)) for s in args.classes], args.output)
        print(f"{count} profiles: {args.output / 'README.md'}")
    except GAPS as exc:
        parser.error(str(exc))

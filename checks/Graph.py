"""Local Graphify build for Toolkit. A task points to its prerequisites."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

from graphify.analyze import god_nodes, suggest_questions, surprising_connections
from graphify.build import build_from_json
from graphify.cluster import cluster, score_all
from graphify.detect import detect, save_manifest
from graphify.diagnostics import diagnose_extraction
from graphify.export import to_html, to_json
from graphify.extract import extract
from graphify.report import generate

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "graphify-out"


def build():
    corpus = detect(ROOT)
    files = corpus["files"]
    paths = sorted(Path(f) for kind in ("code", "document") for f in files[kind])
    for p in paths:
        if not p.resolve().is_relative_to(ROOT) or {"artifacts", "bin", "obj", "graphify-out"} & set(p.relative_to(ROOT).parts):
            raise ValueError(f"Unexpected source {p}")
    ast = extract(list(map(Path, files["code"])), root=ROOT, cache_root=ROOT)
    nodes = {n["id"]: n for n in ast["nodes"]}
    edges = {}
    for edge in ast["edges"]:
        # Imports outside the corpus have no local definition.
        for key in ("source", "target"):
            ext = edge[key]
            nodes.setdefault(ext, dict(id=ext, label=ext, file_type="code", source_file="", external=True))
        pair = edge["source"], edge["target"]
        if pair[0] == pair[1]:
            continue
        if pair in edges:
            # Graphify exports a DiGraph. Preserve distinct relations for a shared pair.
            edges[pair]["relation"] = "+".join(sorted(set(edges[pair]["relation"].split("+") + [edge["relation"]])))
        else:
            edges[pair] = dict(edge)

    file_ids = {}
    contents = {}
    for p in paths:
        path = p.relative_to(ROOT).as_posix()
        content = p.read_text(encoding="utf-8-sig")
        contents[path] = content
        if p.suffix == ".md":
            title = re.search(r"^# (.+)", content, re.M)
            label = title[1] if title else path
            identity = "doc_" + re.sub(r"[^A-Za-z0-9]", "_", path)
            nodes[identity] = dict(id=identity, label=label, source_file=path, file_type="document")
            status = re.search(r"^\*\*Статус\*\* — (.+)", content, re.M)
            if status and path.startswith("tasks/"):
                nodes[identity]["status"] = status[1]
        else:
            identity = next((i for i, n in nodes.items() if n.get("source_file") == path and n["label"] == p.name), "file_" + path)
            nodes.setdefault(identity, dict(id=identity, label=p.name, source_file=path, file_type="code"))
        file_ids[path] = identity

    def link(src, dst, relation, inferred=False):
        if src not in file_ids or dst not in file_ids or src == dst:
            return
        a, b = file_ids[src], file_ids[dst]
        edges[a, b] = dict(source=a, target=b, relation=relation, source_file=src,
                           confidence="INFERRED" if inferred else "EXTRACTED", weight=0.7 if inferred else 1.0)

    cards = {p.relative_to(ROOT).as_posix() for p in (ROOT / "tasks").glob("[0-9]*.md")}
    if not cards or not cards.issubset(file_ids):
        raise RuntimeError(f"Missing task files: {cards - file_ids.keys()}")
    for path, content in contents.items():
        p = Path(path)
        if p.suffix == ".md":
            if path in cards:
                requires = re.search(r"^\*\*Зависимости\*\* — (.+)", content, re.M)[1]
                for name in re.findall(r"\]\(([^)]+)\)", requires):
                    if "tasks/" + name not in cards:
                        raise RuntimeError(f"Missing prerequisite {name} referenced by {path}")
                    link(path, "tasks/" + name, "depends_on")
                continue  # reverse links and repeated navigation would mask the dependency graph
            for name in re.findall(r"\]\(([^)]+)\)", content):
                if ":" not in name:
                    ref = (ROOT / p.parent / name).resolve()
                    if ref.is_relative_to(ROOT):
                        dst = ref.relative_to(ROOT).as_posix()
                        if path in ("tasks/README.md", "tasks/graph/DEPENDENCIES.md") and dst.startswith("tasks/"):
                            continue
                        link(path, dst, "contains" if path.startswith("stages/") and dst.startswith("tasks/") else "links")
        if p.suffix == ".csproj":
            for cs in paths:
                if cs.suffix == ".cs" and (cs.parent == ROOT / p.parent or f'Include="../{cs.name}"' in content):
                    link(path, cs.relative_to(ROOT).as_posix(), "compiles")
        if p.suffix in {".ps1", ".md", ".cs"}:
            for name in contents:
                if name.endswith((".cs", ".ps1", ".py", ".csproj", ".slnx")) and Path(name).name in content:
                    link(path, name, "mentions")
        if p.suffix == ".cs" and re.search(r"\bWire\b", content):
            link(path, "src/Wire.cs", "uses")
        if p.suffix == ".cs" and "SaveProfile." in content:
            link(path, "src/Bridge/SaveProfile.cs", "uses")
        if p.suffix == ".cs" and "TokenProbe." in content:
            link(path, "src/Bridge/TokenProbe.cs", "uses")
    # Semantic links chosen from the card descriptions, not detected call sites.
    for group, related in {
        "00": ["docs/TOOLS.md", "checks/Model.ps1", "checks/Unity.ps1"],
        "01": ["docs/BRIDGE.md", "checks/BridgeSmoke.ps1", "checks/BridgeReport.ps1",
               "src/Bridge/Entry.cs", "src/Client/Program.cs"],
        "02": ["docs/SAVES.md", "checks/Saves.ps1", "checks/SaveCycle.ps1", "checks/SaveReport.ps1", "checks/SaveTests.ps1",
               "src/Bridge/SaveProfile.cs"],
        "03": ["docs/TOKEN.md", "checks/TokenGate.ps1", "src/Bridge/TokenProbe.cs", "checks/Token.ps1", "checks/TokenTests.ps1", "src/Token/Entry.cs"],
        "06": ["checks/Model.ps1", "checks/Unity.ps1", "docs/TOOLS.md"],
        "07": ["docs/KINGMAKER.md", "checks/KingmakerCycle.ps1", "src/Kingmaker/Quest.cs"],
    }.items():
        stage = next((p for p in contents if p.startswith(f"stages/{group}-")), None)
        for dst in related:
            link(stage, dst, "related_to", True)
    for step, targets in {
        "02.1.1": ["checks/Saves.ps1", "src/Bridge/SaveProfile.cs"],
        "02.1.2": ["checks/Saves.ps1", "checks/SaveTests.ps1"],
        "02.1.3": ["checks/Saves.ps1", "checks/SaveTests.ps1"],
        "02.2.1": ["src/Bridge/SaveProfile.cs", "checks/SaveCycle.ps1"],
        "02.2.2": ["src/Bridge/SaveProfile.cs", "checks/SaveCycle.ps1", "checks/SaveReport.ps1"],
        "02.2.3": ["checks/SaveTests.ps1", "checks/Bridge.ps1"],
        "03.1.1": ["docs/TOKEN.md"],
        "03.2.1": ["src/Bridge/TokenProbe.cs", "checks/SaveCycle.ps1", "checks/TokenAssertions.ps1"],
        "03.2.2": ["checks/TokenAssertions.ps1", "checks/ScenarioTests.ps1", "checks/TokenReport.ps1"],
        "03.2.3": ["checks/RunToken.ps1", "checks/TokenReport.ps1", "docs/TOKEN.md"],
        "03.1.3": ["checks/Bridge.ps1", "checks/SaveCycle.ps1", "checks/TokenGate.ps1", "src/Bridge/TokenProbe.cs"],
        "03.1.2": ["checks/Token.ps1", "checks/TokenTests.ps1", "src/Token/Entry.cs"],
        "07.1.1": ["docs/KINGMAKER.md"],
        "07.1.2": ["src/Wire.cs", "src/Client/Program.cs", "src/Bridge/Entry.cs", "checks/Bridge.ps1"],
        "07.2.1": ["src/Bridge/SaveProfile.cs", "checks/KingmakerSaves.ps1", "checks/KingmakerCycle.ps1"],
        "07.2.2": ["src/Kingmaker/Quest.cs", "checks/KingmakerCycle.ps1", "checks/SaveCycle.ps1"],
    }.items():
        for target in targets:
            link(f"tasks/{step}.md", target, "related_to", True)
    link("src/Token/Info.json", "src/Token/Entry.cs", "entrypoint", True)
    link("src/Bridge/Info.json", "src/Bridge/Entry.cs", "entrypoint", True)
    link("checks/Bridge.ps1", "src/Client/Program.cs", "runs", True)
    link("checks/Bridge.ps1", "src/Bridge/Bridge.csproj", "deploys", True)
    link("checks/Progress.ps1", "tasks/README.md", "generates", True)
    if "token.sculta" in contents.get("checks/Model.ps1", ""):
        ref = "checks/token.sculta"
        file_ids[ref] = "sculta_asset"
        nodes["sculta_asset"] = dict(id="sculta_asset", source_file="checks/Model.ps1", file_type="code",
                                     label=ref + " (reference only)")
        link("checks/Model.ps1", ref, "uses")
    return corpus, dict(nodes=list(nodes.values()), edges=list(edges.values()))


def write_dependencies():
    """Per-stage diagrams use the same direct edges as the interactive graph."""
    data = json.loads((OUT / "graph.json").read_text(encoding="utf8"))
    cards = {n["id"]: n for n in data["nodes"] if n.get("status") and n["source_file"].startswith("tasks/")}
    links = [(e["source"], e["target"]) for e in data["links"] if e["relation"] == "depends_on"]
    lines = ["# Зависимости по этапам", "",
             "[Все статусы](../tasks/README.md) · [Поиск по проекту](graph.html)", "",
             "Стрелка ведёт от задачи к необходимому условию. Пунктирная рамка отмечает задачу другого этапа.", ""]
    for stage in sorted((ROOT / 'stages').glob('*.md')):
        title = re.search(r"^# (.+)", stage.read_text(encoding="utf8"), re.M)[1]
        group = {k for k, n in cards.items() if Path(n["source_file"]).stem.startswith(stage.name[:2]+".")}
        edges = [(a,b) for a,b in links if a in group]
        lines += [f"## [{title}](../stages/{stage.name})", "", "```mermaid", "flowchart TD"]
        for k in sorted(group | {b for _,b in edges}):
            label = cards[k]["label"].replace('"', "'")
            status = cards[k]["status"]
            lines.append(f'    {k}["{label}<br/>{status}"]')
            if k not in group:
                lines.append(f"    style {k} stroke-dasharray: 5 5")
        lines.extend(f"    {a} --> {b}" for a,b in sorted(edges))
        lines += ["```", ""]
    (OUT / "DEPENDENCIES.md").write_text("\n".join(lines), encoding="utf8")


def main():
    corpus, data = build()
    graph = build_from_json(data, root=ROOT, directed=True)
    health = diagnose_extraction(data, directed=True, root=ROOT)
    bad = {k: health[k] for k in ("missing_endpoint_edges", "dangling_endpoint_edges", "self_loop_edges", "directed_same_endpoint_collapsed_edges") if health[k]}
    if not graph or bad:
        raise RuntimeError(f"Graph validation error: {bad}")
    groups = cluster(graph)
    names = {}
    for cid, members in groups.items():
        paths = Counter(graph.nodes[n].get("source_file") for n in members)
        paths.pop("", None)
        title = paths.most_common(1)[0][0] if paths else "Внешние ссылки"
        stage = next((p for p in paths if p and p.startswith("stages/")), None)
        if stage:
            title = Path(stage).read_text(encoding="utf8").split("# ", 1)[1].splitlines()[0]
        names[cid] = title
    report = generate(graph, groups, score_all(graph, groups), names, god_nodes(graph),
                      surprising_connections(graph, groups), corpus, {"input":0,"output":0}, ".",
                      suggested_questions=suggest_questions(graph, groups, names))
    guide = """
## Навигация по проекту

Откройте [граф проекта](graph.html), найдите номер задачи через поиск и выберите узел для просмотра связей. В [диаграммах по этапам](DEPENDENCIES.md) стрелки ведут от карточки к необходимым условиям. В JSON это рёбра `depends_on`.

[Сводка](../tasks/README.md) · [Дорожная карта](../ROADMAP.md) · [Код Bridge](../src/Bridge/Entry.cs) · [Клиент](../src/Client/Program.cs)

Состояние карточек и зависимости читаются из Markdown. Структура кода получена из AST Graphify. Архитектурные соответствия между этапами и реализацией помечены INFERRED. Файл checks/token.sculta представлен только ссылкой из Model.ps1. Для обновления запустите `./checks/Graph.ps1` в корне проекта после проверки статусов.
"""
    report = report.replace("\n## Corpus Check", guide + "\n## Corpus Check", 1)
    if not to_json(graph, groups, str(OUT / "graph.json"), force="--force" in sys.argv, community_labels=names):
        raise RuntimeError("Graph shrank. Inspect inputs before using -Force.")
    save_manifest(corpus["files"], root=ROOT)
    (OUT / "GRAPH_REPORT.md").write_text(report, encoding="utf8")
    print(f"{len(graph)} nodes, {graph.number_of_edges()} edges, {len(groups)} groups, "
          f"{sum(e['relation']=='depends_on' for e in data['edges'])} direct dependencies")
    if not to_html(graph, groups, "graphify-out/graph.html", community_labels=names):
        raise RuntimeError("Graphify HTML export failed")
    write_dependencies()


if __name__ == "__main__":
    main()

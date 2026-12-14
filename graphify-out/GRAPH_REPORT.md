# Graph Report - PathfinderToolkit  (2026-12-14)

## Навигация по проекту

Откройте [локальную карту](graph.html) и выберите задачу по номеру. В режиме «Только зависимости задач» стрелки ведут от карточки к необходимым условиям. В JSON это рёбра `depends_on`. Обычный поиск кратчайшего пути учитывает также общие этапы и документы.

[Сводка](../tasks/README.md) · [Дорожная карта](../ROADMAP.md) · [Код Bridge](../src/Bridge/Entry.cs) · [Клиент](../src/Client/Program.cs)

Состояние карточек и зависимости читаются из Markdown. Структура кода получена из AST Graphify. Архитектурные соответствия между этапами и реализацией помечены INFERRED. Файл checks/token.sculta представлен только ссылкой из Model.ps1. Для обновления запустите `./checks/Graph.ps1` в корне проекта после проверки статусов.

## Corpus Check
- Corpus is ~20,123 words - fits in a single context window. You may not need a graph.

## Summary
- 249 nodes · 523 edges · 12 communities (9 shown, 3 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 51 edges (avg confidence: 0.57)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- checks/TokenCheck.cs
- 00. Среда разработки
- src/Wire.cs
- 02. Изоляция и загрузка
- 03. Автономный тест мода
- src/Bridge/SaveProfile.cs
- checks/Graph.py
- 04. Интерфейс агента
- src/Token/Entry.cs
- 05. Генератор сюжетных сохранений
- checks/BridgeSmoke.ps1

## God Nodes (most connected - your core abstractions)
1. `Дорожная карта` - 28 edges
2. `Статусы задач Pathfinder Toolkit` - 28 edges
3. `Wire` - 27 edges
4. `Журнал проверок` - 26 edges
5. `SaveProfile` - 18 edges
6. `02. Изоляция и загрузка` - 18 edges
7. `Pathfinder Toolkit` - 17 edges
8. `01. Связь с WotR` - 16 edges
9. `WotR · изолированная загрузка` - 14 edges
10. `03. Автономный тест мода` - 14 edges

## Surprising Connections (you probably didn't know these)
- `02. Изоляция и загрузка` --related_to--> `WotR · изолированная загрузка`  [INFERRED]
  stages/02-saves.md → docs/SAVES.md
- `Как вести задачи` --links--> `00.1.1 · Инвентаризация игр`  [EXTRACTED]
  docs/CARDS.md → tasks/00.1.1.md
- `WotR · изолированная загрузка` --links--> `02. Изоляция и загрузка`  [EXTRACTED]
  docs/SAVES.md → stages/02-saves.md
- `НОМЕР · Название` --links--> `Статусы задач Pathfinder Toolkit`  [EXTRACTED]
  docs/TEMPLATE.md → tasks/README.md
- `Pathfinder Toolkit` --links--> `03.1.3 · Подтверждение версии внутри игры`  [EXTRACTED]
  README.md → tasks/03.1.3.md

## Import Cycles
- None detected.

## Communities (12 total, 3 thin omitted)

### Community 0 - "checks/TokenCheck.cs"
Cohesion: 0.06
Nodes (6): TokenCheck, PathfinderToolkit, net8.0-windows, net48, Microsoft.NET.Sdk, Microsoft.NET.Sdk

### Community 1 - "00. Среда разработки"
Cohesion: 0.18
Nodes (30): Pathfinder Toolkit, Pathfinder Toolkit · Память проекта, Pathfinder Toolkit, Дорожная карта, WotR · протокол наблюдения v1, Как вести задачи, Проектные решения, Журнал проверок (+22 more)

### Community 2 - "src/Wire.cs"
Cohesion: 0.06
Nodes (23): Entry, Request, Wire, area, build, command, frame, game (+15 more)

### Community 3 - "02. Изоляция и загрузка"
Cohesion: 0.17
Nodes (21): Assert-Player(), Invoke-SaveSession(), Send-Command(), Wait-State(), Read-Cycle(), Assert-LocalFolder(), Get-CloudEvidence(), Get-OriginalHashes() (+13 more)

### Community 4 - "03. Автономный тест мода"
Cohesion: 0.13
Nodes (10): PathfinderToken, 03. Автономный тест мода, 03.1.1 · Что должен делать демонстрационный мод, 03.1.2 · Сборка без устаревшей DLL, 03.1.3 · Подтверждение версии внутри игры, 03.2.1 · Предмет и локализация после загрузки, 03.2.2 · Доказать, что тест замечает ошибку, 03.2.3 · Мод за один запрос (+2 more)

### Community 6 - "checks/Graph.py"
Cohesion: 0.11
Nodes (4): build(), main(), write_dependencies(), write_view()

### Community 7 - "04. Интерфейс агента"
Cohesion: 0.29
Nodes (11): 04. Интерфейс агента, 07. Поддержка Kingmaker, 00.1.1 · Инвентаризация игр, 04.1.1 · Контракт MCP поверх исполнителя, 04.1.2 · Повторные и конкурирующие запросы, 04.2.1 · Подключение локального MCP, 04.2.2 · Продолжение наблюдения после обрыва, 07.1.1 · Карта различий Kingmaker (+3 more)

### Community 9 - "05. Генератор сюжетных сохранений"
Cohesion: 0.52
Nodes (7): 05. Генератор сюжетных сохранений, 05.1.1 · Условия одной сцены компаньона, 05.1.2 · Ближайшее сохранение до развилки, 05.1.3 · Проверяемый рецепт прохождения, 05.2.1 · Выбор ответа с последствиями, 05.2.2 · Два сейва для одной реплики, 05.2.3 · Повторяемость сюжетного рецепта

### Community 10 - "checks/BridgeSmoke.ps1"
Cohesion: 1.00
Nodes (3): Invoke-BridgeSmoke(), Read-BridgeStatus(), Wait-BridgeMenu()

## Knowledge Gaps
- **29 isolated node(s):** `net48`, `Microsoft.NET.Sdk`, `InputPath`, `net8.0-windows`, `Microsoft.NET.Sdk` (+24 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 99 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **3 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `03.1.3 · Подтверждение версии внутри игры` connect `03. Автономный тест мода` to `02. Изоляция и загрузка`?**
  _High betweenness centrality (0.037) - this node is a cross-community bridge._
- **What connects `net48`, `Microsoft.NET.Sdk`, `InputPath` to the rest of the system?**
  _29 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `checks/TokenCheck.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.06201550387596899 - nodes in this community are weakly interconnected._
- **Why does `Статусы задач Pathfinder Toolkit` connect `00. Среда разработки` to `05. Генератор сюжетных сохранений`, `02. Изоляция и загрузка`, `03. Автономный тест мода`, `04. Интерфейс агента`?**
  _High betweenness centrality (0.027) - this node is a cross-community bridge._
- **Should `src/Wire.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.06386554621848739 - nodes in this community are weakly interconnected._
- **Should `03. Автономный тест мода` be split into smaller, more focused modules?**
  _Cohesion score 0.12681159420289856 - nodes in this community are weakly interconnected._
- **Should `src/Bridge/SaveProfile.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.11594202898550725 - nodes in this community are weakly interconnected._
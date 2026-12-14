# Graph Report - PathfinderToolkit  (2026-12-14)

## Навигация по проекту

Откройте [локальную карту](graph.html) и выберите задачу по номеру. В режиме «Только зависимости задач» стрелки ведут от карточки к необходимым условиям. В JSON это рёбра `depends_on`. Обычный поиск кратчайшего пути учитывает также общие этапы и документы.

[Сводка](../tasks/README.md) · [Дорожная карта](../ROADMAP.md) · [Код Bridge](../src/Bridge/Entry.cs) · [Клиент](../src/Client/Program.cs)

Состояние карточек и зависимости читаются из Markdown. Структура кода получена из AST Graphify. Архитектурные соответствия между этапами и реализацией помечены INFERRED. Файл checks/token.sculta представлен только ссылкой из Model.ps1. Для обновления запустите `./checks/Graph.ps1` в корне проекта после проверки статусов.

## Corpus Check
- Corpus is ~19,027 words - fits in a single context window. You may not need a graph.

## Summary
- 226 nodes · 479 edges · 11 communities (9 shown, 2 thin omitted)
- Extraction: 91% EXTRACTED · 9% INFERRED · 0% AMBIGUOUS · INFERRED: 44 edges (avg confidence: 0.58)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- checks/TokenCheck.cs
- src/Wire.cs
- 02. Изоляция и загрузка
- 00. Среда разработки
- checks/Graph.py
- src/Bridge/SaveProfile.cs
- 03. Автономный тест мода
- 04. Интерфейс агента
- 05. Генератор сюжетных сохранений
- checks/BridgeSmoke.ps1

## God Nodes (most connected - your core abstractions)
1. `Дорожная карта` - 28 edges
2. `Статусы задач Pathfinder Toolkit` - 28 edges
3. `Wire` - 27 edges
4. `Журнал проверок` - 24 edges
5. `SaveProfile` - 18 edges
6. `02. Изоляция и загрузка` - 18 edges
7. `Pathfinder Toolkit` - 17 edges
8. `01. Связь с WotR` - 16 edges
9. `WotR · изолированная загрузка` - 14 edges
10. `06. Собственные модели и иконки` - 14 edges

## Surprising Connections (you probably didn't know these)
- `02. Изоляция и загрузка` --related_to--> `WotR · изолированная загрузка`  [INFERRED]
  stages/02-saves.md → docs/SAVES.md
- `06. Собственные модели и иконки` --related_to--> `Рабочее окружение`  [INFERRED]
  stages/06-assets.md → docs/TOOLS.md
- `Pathfinder Toolkit · Память проекта` --links--> `06.1.1 · Выбор Unity для игровых ресурсов`  [EXTRACTED]
  CLAUDE.md → tasks/06.1.1.md
- `Как вести задачи` --links--> `00.1.1 · Инвентаризация игр`  [EXTRACTED]
  docs/CARDS.md → tasks/00.1.1.md
- `WotR · изолированная загрузка` --links--> `02. Изоляция и загрузка`  [EXTRACTED]
  docs/SAVES.md → stages/02-saves.md

## Import Cycles
- None detected.

## Communities (11 total, 2 thin omitted)

### Community 0 - "checks/TokenCheck.cs"
Cohesion: 0.06
Nodes (6): TokenCheck, PathfinderToolkit, net48, net8.0-windows, Microsoft.NET.Sdk, Microsoft.NET.Sdk

### Community 1 - "src/Wire.cs"
Cohesion: 0.06
Nodes (23): Entry, Request, Wire, area, build, command, frame, game (+15 more)

### Community 2 - "02. Изоляция и загрузка"
Cohesion: 0.17
Nodes (21): Assert-Player(), Invoke-SaveSession(), Send-Command(), Wait-State(), Read-Cycle(), Assert-LocalFolder(), Get-CloudEvidence(), Get-OriginalHashes() (+13 more)

### Community 3 - "00. Среда разработки"
Cohesion: 0.25
Nodes (23): Pathfinder Toolkit, Pathfinder Toolkit · Память проекта, Pathfinder Toolkit, Дорожная карта, WotR · протокол наблюдения v1, Как вести задачи, Проектные решения, Журнал проверок (+15 more)

### Community 4 - "checks/Graph.py"
Cohesion: 0.10
Nodes (5): build(), main(), write_dependencies(), write_view(), checks/token.sculta (reference only)

### Community 6 - "03. Автономный тест мода"
Cohesion: 0.28
Nodes (13): 03. Автономный тест мода, 06. Собственные модели и иконки, 03.1.1 · Что должен делать демонстрационный мод, 03.1.2 · Сборка без устаревшей DLL, 03.1.3 · Подтверждение версии внутри игры, 03.2.1 · Предмет и локализация после загрузки, 03.2.2 · Доказать, что тест замечает ошибку, 03.2.3 · Мод за один запрос (+5 more)

### Community 7 - "04. Интерфейс агента"
Cohesion: 0.29
Nodes (11): 04. Интерфейс агента, 07. Поддержка Kingmaker, 00.1.1 · Инвентаризация игр, 04.1.1 · Контракт MCP поверх исполнителя, 04.1.2 · Повторные и конкурирующие запросы, 04.2.1 · Подключение локального MCP, 04.2.2 · Продолжение наблюдения после обрыва, 07.1.1 · Карта различий Kingmaker (+3 more)

### Community 8 - "05. Генератор сюжетных сохранений"
Cohesion: 0.52
Nodes (7): 05. Генератор сюжетных сохранений, 05.1.1 · Условия одной сцены компаньона, 05.1.2 · Ближайшее сохранение до развилки, 05.1.3 · Проверяемый рецепт прохождения, 05.2.1 · Выбор ответа с последствиями, 05.2.2 · Два сейва для одной реплики, 05.2.3 · Повторяемость сюжетного рецепта

### Community 9 - "checks/BridgeSmoke.ps1"
Cohesion: 1.00
Nodes (3): Invoke-BridgeSmoke(), Read-BridgeStatus(), Wait-BridgeMenu()

## Knowledge Gaps
- **26 isolated node(s):** `net48`, `Microsoft.NET.Sdk`, `InputPath`, `net8.0-windows`, `Microsoft.NET.Sdk` (+21 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 89 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **2 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `03.1.3 · Подтверждение версии внутри игры` connect `03. Автономный тест мода` to `02. Изоляция и загрузка`?**
  _High betweenness centrality (0.037) - this node is a cross-community bridge._
- **What connects `net48`, `Microsoft.NET.Sdk`, `InputPath` to the rest of the system?**
  _26 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `checks/TokenCheck.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.05858585858585859 - nodes in this community are weakly interconnected._
- **Why does `Статусы задач Pathfinder Toolkit` connect `00. Среда разработки` to `05. Генератор сюжетных сохранений`, `02. Изоляция и загрузка`, `03. Автономный тест мода`, `04. Интерфейс агента`?**
  _High betweenness centrality (0.033) - this node is a cross-community bridge._
- **Should `src/Wire.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.06306306306306306 - nodes in this community are weakly interconnected._
- **Should `checks/Graph.py` be split into smaller, more focused modules?**
  _Cohesion score 0.1 - nodes in this community are weakly interconnected._
- **Should `src/Bridge/SaveProfile.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.11857707509881422 - nodes in this community are weakly interconnected._
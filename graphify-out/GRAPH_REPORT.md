# Graph Report - PathfinderToolkit  (2026-12-16)

## Навигация по проекту

Откройте [граф проекта](graph.html), найдите номер задачи через поиск и выберите узел для просмотра связей. В [диаграммах по этапам](DEPENDENCIES.md) стрелки ведут от карточки к необходимым условиям. В JSON это рёбра `depends_on`.

[Сводка](../tasks/README.md) · [Дорожная карта](../ROADMAP.md) · [Код Bridge](../src/Bridge/Entry.cs) · [Клиент](../src/Client/Program.cs)

Состояние карточек и зависимости читаются из Markdown. Структура кода получена из AST Graphify. Архитектурные соответствия между этапами и реализацией помечены INFERRED. Файл checks/token.sculta представлен только ссылкой из Model.ps1. Для обновления запустите `./checks/Graph.ps1` в корне проекта после проверки статусов.

## Corpus Check
- 137 files · ~70,259 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 3 file(s) not represented in the graph (top: (none) 2, .props 1)

## Summary
- 889 nodes · 2012 edges · 47 communities (36 shown, 11 thin omitted)
- Extraction: 91% EXTRACTED · 9% INFERRED · 0% AMBIGUOUS · INFERRED: 175 edges (avg confidence: 0.71)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- src/Mcp/ToolkitEngine.cs
- 07. Поддержка Kingmaker
- src/Wire.cs
- src/Bridge/AssetProbe.cs
- 02. Изоляция и загрузка
- checks/Graph.py
- src/Story/ConditionModels.cs
- checks/TokenReport.ps1
- src/Story/BlueprintIndex.cs
- src/Story/RecipeValidator.cs
- 04. Интерфейс агента
- src/Bridge/SaveProfile.cs
- src/Story/ConditionModels.cs
- src/Story/RecipeValidator.cs
- src/Story/SaveRanker.cs
- 00. Среда разработки
- src/Story/BranchTracer.cs
- src/Mcp/Models.cs
- src/Story/SaveComparer.cs
- checks/McpTests.ps1
- src/Mcp/Mcp.csproj
- 03. Автономный тест мода
- src/Story/Story.csproj
- src/Story/SaveRanker.cs
- src/Story/SaveRanker.cs
- src/Story/ConditionModels.cs
- src/Story/ConditionModels.cs
- src/Story/SaveRanker.cs
- src/Bridge/StoryProbe.cs
- checks/StoryTests.ps1
- src/Mcp/DetachedProcess.cs
- 05. Генератор сюжетных сохранений
- src/Story/SaveRanker.cs
- src/Bridge/TokenProbe.cs
- src/Story/SaveRanker.cs
- src/Mcp/ToolkitEngine.cs
- src/Story/SaveComparer.cs
- src/Story/ConditionModels.cs
- 01. Связь с WotR
- src/Bridge/Entry.cs
- src/Story/RecipeValidator.cs
- src/Story/SaveRanker.cs
- src/Kingmaker/Quest.cs
- checks/BridgeSmoke.ps1
- src/Story/SaveRanker.cs

## God Nodes (most connected - your core abstractions)
1. `Wire` - 78 edges
2. `Журнал проверок` - 72 edges
3. `Pathfinder Toolkit · Память проекта` - 39 edges
4. `ToolkitEngine` - 33 edges
5. `ConditionNode` - 33 edges
6. `SaveSnapshot` - 28 edges
7. `BranchMap` - 27 edges
8. `Дорожная карта` - 27 edges
9. `Статусы задач Pathfinder Toolkit` - 27 edges
10. `ToolkitErrorException` - 25 edges

## Surprising Connections (you probably didn't know these)
- `Assert-RejectedRecipe()` --calls--> `dotnet`  [INFERRED]
  checks/StoryTests.ps1 → .mcp.json
- `01. Связь с WotR` --related_to--> `WotR · протокол наблюдения v1`  [INFERRED]
  stages/01-bridge.md → docs/BRIDGE.md
- `02. Изоляция и загрузка` --related_to--> `WotR · изолированная загрузка`  [INFERRED]
  stages/02-saves.md → docs/SAVES.md
- `06. Собственные модели и иконки` --related_to--> `Рабочее окружение`  [INFERRED]
  stages/06-assets.md → docs/TOOLS.md
- `07. Поддержка Kingmaker` --related_to--> `Kingmaker · границы адаптера`  [INFERRED]
  stages/07-kingmaker.md → docs/KINGMAKER.md

## Import Cycles
- None detected.

## Communities (47 total, 11 thin omitted)

### Community 0 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.08
Nodes (12): McpServer, RunStore, RunStoreDocument, runs, schema, PathGuard, ToolkitErrorException, Code (+4 more)

### Community 1 - "07. Поддержка Kingmaker"
Cohesion: 0.06
Nodes (13): TokenCheck, PathfinderToken, PathfinderToolkit, 07. Поддержка Kingmaker, 07.1.2 · Отдельный адаптер Kingmaker, 07.2.1 · Независимые сохранения Kingmaker, 07.2.2 · Переключение между играми, net48 (+5 more)

### Community 2 - "src/Wire.cs"
Cohesion: 0.03
Nodes (58): Wire, adapter, answerLists, answers, area, arg, assetBounds, assetDetail (+50 more)

### Community 3 - "src/Bridge/AssetProbe.cs"
Cohesion: 0.07
Nodes (5): PfKitAssetBuild, PfKitEval, AssetProbe, Entry, TokenVisualComponent

### Community 4 - "02. Изоляция и загрузка"
Cohesion: 0.10
Nodes (33): Invoke-KmSession(), Send-Km(), Wait-Km(), Get-KmBaseline(), Import-KmSlot(), Move-KmSidecar(), New-KmProfile(), Read-KmSlot() (+25 more)

### Community 5 - "checks/Graph.py"
Cohesion: 0.08
Nodes (6): build(), main(), write_dependencies(), add_light(), dist_to_seg(), render_view()

### Community 6 - "src/Story/ConditionModels.cs"
Cohesion: 0.08
Nodes (26): BranchMap, alternativeGroups, ancestry, answerGuid, answerName, answerPath, availableExample, blockedExample (+18 more)

### Community 7 - "checks/TokenReport.ps1"
Cohesion: 0.18
Nodes (15): Assert-Player(), Invoke-SaveSession(), Send-Command(), Wait-State(), Assert-TokenCount(), Invoke-TokenAction(), Read-Token(), Test-TokenPhase() (+7 more)

### Community 8 - "src/Story/BlueprintIndex.cs"
Cohesion: 0.13
Nodes (14): BlueprintEntry, FullPath, Guid, Name, RelativePath, TypeName, BlueprintIndex, CacheDoc (+6 more)

### Community 9 - "src/Story/RecipeValidator.cs"
Cohesion: 0.15
Nodes (15): RecipeIssue, code, guid, message, stepId, RecipeValidationResult, baseCopyUnchanged, baseSaveSha256After (+7 more)

### Community 10 - "04. Интерфейс агента"
Cohesion: 0.21
Nodes (15): Ресурсы, модели и иконки WotR · Этап 06, Журнал проверок, 04. Интерфейс агента, 06. Собственные модели и иконки, 04.1.1 · Контракт MCP поверх исполнителя, 04.1.2 · Повторные и конкурирующие запросы, 04.2.1 · Подключение локального MCP, 04.2.2 · Продолжение наблюдения после обрыва (+7 more)

### Community 12 - "src/Story/ConditionModels.cs"
Cohesion: 0.10
Nodes (20): ConditionNode, children, currentDialog, etudeStates, exceptSpecifiedValues, flagValues, kind, maxValue (+12 more)

### Community 13 - "src/Story/RecipeValidator.cs"
Cohesion: 0.11
Nodes (19): ExpectedChange, guid, kind, state, value, RecipeBaseSave, file, saveId (+11 more)

### Community 14 - "src/Story/SaveRanker.cs"
Cohesion: 0.10
Nodes (20): SaveSnapshot, Area, Campaign, Chapter, CompatibilityVersion, EtudeFacts, EtudeSavedStates, FileName (+12 more)

### Community 15 - "00. Среда разработки"
Cohesion: 0.29
Nodes (14): Pathfinder Toolkit, Pathfinder Toolkit · Память проекта, Pathfinder Toolkit, Дорожная карта, Как вести задачи, НОМЕР · Название, Рабочее окружение, 00. Среда разработки (+6 more)

### Community 17 - "src/Mcp/Models.cs"
Cohesion: 0.12
Nodes (16): RunRecord, cancelRequestedUtc, createdUtc, directory, error, maxAttempts, negative, owner (+8 more)

### Community 18 - "src/Story/SaveComparer.cs"
Cohesion: 0.12
Nodes (17): SaveComparisonReport, diffs, equal, etudeCountA, etudeCountB, excludedVolatileFields, fileA, fileB (+9 more)

### Community 19 - "checks/McpTests.ps1"
Cohesion: 0.22
Nodes (8): Send-Rpc(), Test-McpEntry(), Invoke-McpTool(), Send-Mcp(), WotR · протокол наблюдения v1, Проектные решения, Локальный MCP-интерфейс PathfinderToolkit, WotR · изолированная загрузка

### Community 20 - "src/Mcp/Mcp.csproj"
Cohesion: 0.22
Nodes (3): PathfinderToolkit.Mcp, net8.0-windows, Microsoft.NET.Sdk

### Community 21 - "03. Автономный тест мода"
Cohesion: 0.22
Nodes (9): 03. Автономный тест мода, 03.1.1 · Что должен делать демонстрационный мод, 03.1.2 · Сборка без устаревшей DLL, 03.1.3 · Подтверждение версии внутри игры, 03.2.1 · Предмет и локализация после загрузки, 03.2.2 · Доказать, что тест замечает ошибку, 03.2.3 · Мод за один запрос, net48 (+1 more)

### Community 22 - "src/Story/Story.csproj"
Cohesion: 0.21
Nodes (3): PathfinderToolkit.Story, net8.0-windows, Microsoft.NET.Sdk

### Community 23 - "src/Story/SaveRanker.cs"
Cohesion: 0.14
Nodes (14): ExcludedSaveInfo, file, name, reason, reasonCode, sha256, RankReport, campaign (+6 more)

### Community 24 - "src/Story/SaveRanker.cs"
Cohesion: 0.14
Nodes (14): RankedSaveCandidate, area, campaign, chapter, diffs, exactMatch, file, gameSaveTime (+6 more)

### Community 25 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): EtudeInfo, activationConditions, conflictingGroups, cycleDetected, guid, linkedAreaPartGuid, linkedAreaPartName, linkedAreaPartPath (+5 more)

### Community 26 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): ParentStep, alignmentRequirement, cycleDetected, guid, mythicRequirement, name, nodeConditions, path (+5 more)

### Community 27 - "src/Story/SaveRanker.cs"
Cohesion: 0.15
Nodes (13): BranchTargetSpec, alternativeGroups, campaign, irreversiblePoints, requiredConditions, schemaVersion, targetAnswerGuid, unknownConditions (+5 more)

### Community 29 - "checks/StoryTests.ps1"
Cohesion: 0.27
Nodes (4): Compare-StoryCopies(), Assert-RejectedRecipe(), dotnet, pathfinder-toolkit

### Community 30 - "src/Mcp/DetachedProcess.cs"
Cohesion: 0.38
Nodes (3): DetachedProcess, PROCESS_INFORMATION, STARTUPINFO

### Community 31 - "05. Генератор сюжетных сохранений"
Cohesion: 0.56
Nodes (9): Генератор сюжетных сохранений · Полный контур (05.1–05.2), 05. Генератор сюжетных сохранений, 05.1.1 · Условия одной сцены компаньона, 05.1.2 · Ближайшее сохранение до развилки, 05.1.3 · Проверяемый рецепт прохождения, 05.2.1 · Выбор ответа с последствиями, 05.2.2 · Два сейва для одной реплики, 05.2.3 · Повторяемость сюжетного рецепта (+1 more)

### Community 35 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.22
Nodes (9): ToolError, code, details, message, ToolResult, data, error, ok (+1 more)

### Community 37 - "src/Story/ConditionModels.cs"
Cohesion: 0.25
Nodes (8): LocationTriggerInfo, linkedAreaPartGuid, linkedAreaPartName, sourceGuid, sourceName, sourcePath, sourceType, triggerKind

### Community 38 - "01. Связь с WotR"
Cohesion: 0.52
Nodes (7): 01. Связь с WotR, 01.1.1 · Когда меню действительно готово, 01.1.2 · Разделить клиент и игровой мод, 01.1.3 · Канал связи и главный поток, 01.2.1 · Запуск только своей сборки, 01.2.2 · Разрыв связи и отмена, 01.2.3 · Три чистых старта и откат

### Community 41 - "src/Story/RecipeValidator.cs"
Cohesion: 0.29
Nodes (7): RecipeStep, dependsOn, description, guid, id, kind, value

### Community 42 - "src/Story/SaveRanker.cs"
Cohesion: 0.29
Nodes (7): ConditionDiff, actual, expected, kind, not, targetGuid, targetName

### Community 44 - "checks/BridgeSmoke.ps1"
Cohesion: 1.00
Nodes (3): Invoke-BridgeSmoke(), Read-BridgeStatus(), Wait-BridgeMenu()

### Community 45 - "src/Story/SaveRanker.cs"
Cohesion: 0.50
Nodes (4): EvalOutcome, Mismatched, Satisfied, Unknown

## Knowledge Gaps
- **299 isolated node(s):** `net48`, `Microsoft.NET.Sdk`, `InputPath`, `Enabled`, `net8.0-windows` (+294 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 413 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **11 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Журнал проверок` connect `04. Интерфейс агента` to `07. Поддержка Kingmaker`, `02. Изоляция и загрузка`, `checks/Graph.py`, `01. Связь с WotR`, `checks/TokenReport.ps1`, `src/Story/RecipeValidator.cs`, `00. Среда разработки`, `checks/McpTests.ps1`, `src/Mcp/Mcp.csproj`, `03. Автономный тест мода`, `src/Story/Story.csproj`, `checks/StoryTests.ps1`, `05. Генератор сюжетных сохранений`?**
  _High betweenness centrality (0.020) - this node is a cross-community bridge._
- **What connects `net48`, `Microsoft.NET.Sdk`, `InputPath` to the rest of the system?**
  _299 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `src/Mcp/ToolkitEngine.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.08438818565400844 - nodes in this community are weakly interconnected._
- **Why does `Wire` connect `src/Wire.cs` to `src/Story/SaveComparer.cs`?**
  _High betweenness centrality (0.008) - this node is a cross-community bridge._
- **Should `07. Поддержка Kingmaker` be split into smaller, more focused modules?**
  _Cohesion score 0.05921325051759834 - nodes in this community are weakly interconnected._
- **Why does `03.2.3 · Мод за один запрос` connect `03. Автономный тест мода` to `checks/TokenReport.ps1`?**
  _High betweenness centrality (0.004) - this node is a cross-community bridge._
- **Should `src/Wire.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.03389830508474576 - nodes in this community are weakly interconnected._
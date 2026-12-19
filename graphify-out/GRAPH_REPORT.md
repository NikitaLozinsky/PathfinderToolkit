# Graph Report - PathfinderToolkit  (2026-12-19)

## Навигация по проекту

Откройте [граф проекта](graph.html), найдите номер задачи через поиск и выберите узел для просмотра связей. В [диаграммах по этапам](DEPENDENCIES.md) стрелки ведут от карточки к необходимым условиям. В JSON это рёбра `depends_on`.

[Сводка](../tasks/README.md) · [Дорожная карта](../ROADMAP.md) · [Код Bridge](../src/Bridge/Entry.cs) · [Клиент](../src/Client/Program.cs)

Состояние карточек и зависимости читаются из Markdown. Структура кода получена из AST Graphify. Архитектурные соответствия между этапами и реализацией помечены INFERRED. Файл checks/token.sculta представлен только ссылкой из Model.ps1. Для обновления запустите `./checks/Graph.ps1` в корне проекта после проверки статусов.

## Corpus Check
- 309 files · ~145,004 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 5 file(s) not represented in the graph (top: (none) 4, .props 1)

## Summary
- 1377 nodes · 3267 edges · 74 communities (51 shown, 23 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 218 edges (avg confidence: 0.74)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- src/Mcp/ToolkitEngine.cs
- 11. Доступ агентов к игровой базе
- src/Wire.cs
- src/Mcp/ToolkitEngine.cs
- 02. Изоляция и загрузка
- checks/TokenReport.ps1
- recipes/request.schema.json
- 03. Автономный тест мода
- src/Story/BlueprintIndex.cs
- src/Bridge/AssetProbe.cs
- checks/McpTests.ps1
- src/Bridge/SaveProfile.cs
- checks/CompanionAudit.py
- 05. Генератор сюжетных сохранений
- 04. Интерфейс агента
- 00. Среда разработки
- 08. Конструктор тестовых сценариев
- src/Metadata/refresh.py
- src/Story/RecipeValidator.cs
- checks/DiscoveryCheck.py
- recipes/recipe.schema.json
- src/Wire.cs
- src/Metadata/api.py
- .github/workflows/offline.yml
- src/Story/ConditionModels.cs
- src/Story/SaveRanker.cs
- src/Metadata/companion.py
- src/Story/BranchTracer.cs
- src/Story/RecipeValidator.cs
- src/Bridge/Bridge.csproj
- src/Story/ConditionModels.cs
- src/Story/ConditionModels.cs
- src/Story/SaveComparer.cs
- src/Token/Entry.cs
- checks/SaveStory.cjs
- checks/TokenCheck.cs
- src/Wire.cs
- checks/Graph.py
- src/Metadata/blueprints.py
- src/Bridge/Entry.cs
- src/Story/SaveRanker.cs
- checks/IndexSurvey.py
- src/Token/Entry.cs
- src/Story/ConditionModels.cs
- src/Story/ConditionModels.cs
- src/Story/SaveRanker.cs
- src/Kingmaker/Kingmaker.csproj
- checks/token_asset_gen.py
- checks/unity/PfKitAssetBuild.cs
- src/Metadata/progress.js
- src/Bridge/StoryProbe.cs
- checks/McpTestClient.ps1
- src/Mcp/DetachedProcess.cs
- 09. Интерактивный браузер блюпринтов
- src/Story/SaveRanker.cs
- src/Bridge/TokenProbe.cs
- src/Story/SaveRanker.cs
- src/Metadata/save_panel.js
- src/Story/ConditionModels.cs
- src/Story/SaveRanker.cs
- src/Story/SaveRanker.cs
- checks/BlueprintIndexTests.py
- src/Story/SaveRanker.cs
- checks/BridgeSmoke.ps1
- src/Story/SaveRanker.cs
- src/Client/Client.csproj

## God Nodes (most connected - your core abstractions)
1. `Журнал проверок` - 127 edges
2. `Wire` - 86 edges
3. `Дорожная карта` - 78 edges
4. `Статусы задач Pathfinder Toolkit` - 58 edges
5. `Pathfinder Toolkit · Память проекта` - 56 edges
6. `ToolkitEngine` - 36 edges
7. `ConditionNode` - 33 edges
8. `ToolkitErrorException` - 32 edges
9. `SaveSnapshot` - 28 edges
10. `BranchMap` - 27 edges

## Surprising Connections (you probably didn't know these)
- `Invoke-TestBuild()` --calls--> `dotnet`  [INFERRED]
  checks/BlueprintIdTests.ps1 → .mcp.json
- `Invoke-StageTool()` --calls--> `dotnet`  [INFERRED]
  checks/RecipeLive.ps1 → .mcp.json
- `Invoke-RecipePreview()` --calls--> `dotnet`  [INFERRED]
  checks/RecipeTests.ps1 → .mcp.json
- `Assert-RejectedRecipe()` --calls--> `dotnet`  [INFERRED]
  checks/StoryTests.ps1 → .mcp.json
- `01. Связь с WotR` --related_to--> `WotR · протокол наблюдения v1`  [INFERRED]
  stages/01-bridge.md → docs/BRIDGE.md

## Import Cycles
- None detected.

## Communities (74 total, 23 thin omitted)

### Community 0 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.05
Nodes (33): McpServer, RunRecord, cancelRequestedUtc, createdUtc, directory, error, maxAttempts, negative (+25 more)

### Community 1 - "11. Доступ агентов к игровой базе"
Cohesion: 0.05
Nodes (84): Где искать данные Kingmaker и WotR, 11. Доступ агентов к игровой базе, 12. Механики, персонажи и ресурсы, 13. Рецепты и диагностика модов, 14. Наблюдение за объектами WotR, 15. Управление персонажем и камерой, 16. Лаборатория 3D-моделей, 17. Объекты в существующих областях (+76 more)

### Community 2 - "src/Wire.cs"
Cohesion: 0.03
Nodes (62): Wire, adapter, answerLists, answers, area, arg, assetBounds, assetDetail (+54 more)

### Community 3 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.06
Nodes (27): PathfinderToolkit.Mcp, PathfinderToolkit.Story, net8.0, dnlib (3.1.0), net8.0-windows, Microsoft.NET.Sdk, ToolError, code (+19 more)

### Community 4 - "02. Изоляция и загрузка"
Cohesion: 0.13
Nodes (31): Invoke-KmSession(), Send-Km(), Wait-Km(), Get-KmBaseline(), Import-KmSlot(), Move-KmSidecar(), New-KmProfile(), Read-KmSlot() (+23 more)

### Community 5 - "checks/TokenReport.ps1"
Cohesion: 0.12
Nodes (22): Read-Units(), Test-AreaUnits(), Invoke-RecipeSteps(), Test-RecipeDeadline(), Test-Reply(), Assert-Player(), Invoke-SaveSession(), Send-Command() (+14 more)

### Community 6 - "recipes/request.schema.json"
Cohesion: 0.06
Nodes (31): additionalProperties, oneOf, const, properties, recipeId, revision, saveId, timeoutSeconds (+23 more)

### Community 7 - "03. Автономный тест мода"
Cohesion: 0.11
Nodes (10): Invoke-TestBuild(), Реестр идентификаторов модификации, Рецепты разработки модов, 03. Автономный тест мода, 03.1.1 · Что должен делать демонстрационный мод, 03.1.2 · Сборка без устаревшей DLL, 03.1.3 · Подтверждение версии внутри игры, 03.2.1 · Предмет и локализация после загрузки (+2 more)

### Community 8 - "src/Story/BlueprintIndex.cs"
Cohesion: 0.11
Nodes (14): BlueprintEntry, FullPath, Guid, Name, RelativePath, TypeName, BlueprintIndex, CacheDoc (+6 more)

### Community 10 - "checks/McpTests.ps1"
Cohesion: 0.10
Nodes (11): Invoke-McpTool(), Send-Mcp(), Invoke-RecipePreview(), Compare-StoryCopies(), Invoke-StorySession(), Run-BreakRomanceBody(), Send-StoryCmd(), Wait-StoryState() (+3 more)

### Community 11 - "src/Bridge/SaveProfile.cs"
Cohesion: 0.10
Nodes (3): SaveProfile, InputPath, SaveProfile

### Community 13 - "05. Генератор сюжетных сохранений"
Cohesion: 0.24
Nodes (19): Send-Rpc(), Test-McpEntry(), Pathfinder Toolkit · Память проекта, WotR · протокол наблюдения v1, Досье спутника, Проектные решения, Поиск из проекта мода, Локальный MCP-интерфейс PathfinderToolkit (+11 more)

### Community 14 - "04. Интерфейс агента"
Cohesion: 0.18
Nodes (15): Ресурсы, модели и иконки WotR · Этап 06, Журнал проверок, 04. Интерфейс агента, 06. Собственные модели и иконки, 04.1.1 · Контракт MCP поверх исполнителя, 04.1.2 · Повторные и конкурирующие запросы, 04.2.1 · Подключение локального MCP, 04.2.2 · Продолжение наблюдения после обрыва (+7 more)

### Community 15 - "00. Среда разработки"
Cohesion: 0.17
Nodes (18): Pathfinder Toolkit, Как вести задачи, НОМЕР · Название, Рабочее окружение, 00. Среда разработки, 01. Связь с WotR, 00.1.1 · Инвентаризация игр, 00.1.2 · Инструменты разработки (+10 more)

### Community 16 - "08. Конструктор тестовых сценариев"
Cohesion: 0.14
Nodes (15): Проверки состояния WotR, 08. Конструктор тестовых сценариев, 10. Автоматические проверки боевых механик, 08.1.1 · Версия рецепта и два примера, 08.1.2 · Каталог и предварительная проверка рецептов, 08.2.1 · Выполнение рецепта из CLI на изолированной копии, 08.2.2 · Запуск рецептов через существующий MCP, 08.3.1 · Две живые проверки без изменения моста (+7 more)

### Community 17 - "src/Metadata/refresh.py"
Cohesion: 0.22
Nodes (17): database(), managed(), inputs(), lookup(), matches(), rows(), snapshot(), digest() (+9 more)

### Community 18 - "src/Story/RecipeValidator.cs"
Cohesion: 0.15
Nodes (15): RecipeIssue, code, guid, message, stepId, RecipeValidationResult, baseCopyUnchanged, baseSaveSha256After (+7 more)

### Community 19 - "checks/DiscoveryCheck.py"
Cohesion: 0.18
Nodes (11): compare(), session(), call(), rpc(), state(), call(), cli(), receive() (+3 more)

### Community 20 - "recipes/recipe.schema.json"
Cohesion: 0.10
Nodes (20): const, additionalProperties, not, pattern, type, oneOf, const, properties (+12 more)

### Community 21 - "src/Wire.cs"
Cohesion: 0.10
Nodes (18): AreaProbe, AreaPage, frame, issue, items, next, skipped, snapshot (+10 more)

### Community 22 - "src/Metadata/api.py"
Cohesion: 0.19
Nodes (7): build(), read_dll(), search(), add(), source_type(), compare(), copy_path()

### Community 23 - ".github/workflows/offline.yml"
Cohesion: 0.10
Nodes (19): jobs, offline, name, runs-on, steps, timeout-minutes, on, pull_request (+11 more)

### Community 24 - "src/Story/ConditionModels.cs"
Cohesion: 0.10
Nodes (20): ConditionNode, children, currentDialog, etudeStates, exceptSpecifiedValues, flagValues, kind, maxValue (+12 more)

### Community 25 - "src/Story/SaveRanker.cs"
Cohesion: 0.10
Nodes (20): SaveSnapshot, Area, Campaign, Chapter, CompatibilityVersion, EtudeFacts, EtudeSavedStates, FileName (+12 more)

### Community 26 - "src/Metadata/companion.py"
Cohesion: 0.19
Nodes (11): catalog(), dossier(), guides(), normalize(), render(), romance_meta(), roster(), save() (+3 more)

### Community 28 - "src/Story/RecipeValidator.cs"
Cohesion: 0.11
Nodes (18): RecipeStep, dependsOn, description, guid, id, kind, value, StoryRecipe (+10 more)

### Community 29 - "src/Bridge/Bridge.csproj"
Cohesion: 0.22
Nodes (3): PathfinderToolkit, net48, Microsoft.NET.Sdk

### Community 30 - "src/Story/ConditionModels.cs"
Cohesion: 0.19
Nodes (10): ExampleState, answerAvailable, etudes, flags, label, objectives, quests, selectedAnswers (+2 more)

### Community 31 - "src/Story/ConditionModels.cs"
Cohesion: 0.12
Nodes (17): BranchMap, alternativeGroups, ancestry, answerGuid, answerName, answerPath, availableExample, blockedExample (+9 more)

### Community 32 - "src/Story/SaveComparer.cs"
Cohesion: 0.12
Nodes (17): SaveComparisonReport, diffs, equal, etudeCountA, etudeCountB, excludedVolatileFields, fileA, fileB (+9 more)

### Community 34 - "checks/SaveStory.cjs"
Cohesion: 0.17
Nodes (9): assert, file(), fs, main(), path, root, fs, path (+1 more)

### Community 36 - "src/Wire.cs"
Cohesion: 0.14
Nodes (12): PartyProbe, EquipmentSlot, guid, occupied, slot, PartyMember, equipment, guid (+4 more)

### Community 37 - "checks/Graph.py"
Cohesion: 0.15
Nodes (3): build(), main(), write_dependencies()

### Community 38 - "src/Metadata/blueprints.py"
Cohesion: 0.23
Nodes (12): build(), decode(), files(), linked(), neighbors(), objects(), query(), references() (+4 more)

### Community 40 - "src/Story/SaveRanker.cs"
Cohesion: 0.14
Nodes (14): RankedSaveCandidate, area, campaign, chapter, diffs, exactMatch, file, gameSaveTime (+6 more)

### Community 41 - "checks/IndexSurvey.py"
Cohesion: 0.23
Nodes (5): check_missing(), graph_shape(), sources(), sqlite_shape(), survey()

### Community 43 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): EtudeInfo, activationConditions, conflictingGroups, cycleDetected, guid, linkedAreaPartGuid, linkedAreaPartName, linkedAreaPartPath (+5 more)

### Community 44 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): ParentStep, alignmentRequirement, cycleDetected, guid, mythicRequirement, name, nodeConditions, path (+5 more)

### Community 45 - "src/Story/SaveRanker.cs"
Cohesion: 0.15
Nodes (13): BranchTargetSpec, alternativeGroups, campaign, irreversiblePoints, requiredConditions, schemaVersion, targetAnswerGuid, unknownConditions (+5 more)

### Community 47 - "checks/token_asset_gen.py"
Cohesion: 0.24
Nodes (3): add_light(), dist_to_seg(), render_view()

### Community 49 - "src/Metadata/progress.js"
Cohesion: 0.40
Nodes (10): groupsByKind, hasSave(), recorded(), recordProgress(), refreshProgress(), stepState(), summaryProgress(), valueText() (+2 more)

### Community 51 - "checks/McpTestClient.ps1"
Cohesion: 0.42
Nodes (5): Call-Tool(), Close-Mcp(), Open-ConfiguredMcp(), Send-Rpc(), Invoke-StageTool()

### Community 52 - "src/Mcp/DetachedProcess.cs"
Cohesion: 0.38
Nodes (3): DetachedProcess, PROCESS_INFORMATION, STARTUPINFO

### Community 53 - "09. Интерактивный браузер блюпринтов"
Cohesion: 0.53
Nodes (9): Дорожная карта, Форматы блюпринтов WotR и Kingmaker, 09. Интерактивный браузер блюпринтов, 09.1.1 · Карта форматов двух дампов, 09.1.2 · Индекс с указанием источника и полноты, 09.1.3 · Поиск и переходы по полям в обе стороны, 09.2.1 · Интерактивный просмотр без запуска игры, 09.2.2 · Чтение блюпринтов через MCP (+1 more)

### Community 58 - "src/Metadata/save_panel.js"
Cohesion: 0.25
Nodes (6): clearSave, commitSave(), drawSave(), message, panel, pick

### Community 59 - "src/Story/ConditionModels.cs"
Cohesion: 0.25
Nodes (8): LocationTriggerInfo, linkedAreaPartGuid, linkedAreaPartName, sourceGuid, sourceName, sourcePath, sourceType, triggerKind

### Community 60 - "src/Story/SaveRanker.cs"
Cohesion: 0.25
Nodes (8): RankReport, campaign, candidates, excluded, reason, scannedCount, status, targetAnswerGuid

### Community 61 - "src/Story/SaveRanker.cs"
Cohesion: 0.29
Nodes (7): ConditionDiff, actual, expected, kind, not, targetGuid, targetName

### Community 63 - "src/Story/SaveRanker.cs"
Cohesion: 0.33
Nodes (6): ExcludedSaveInfo, file, name, reason, reasonCode, sha256

### Community 64 - "checks/BridgeSmoke.ps1"
Cohesion: 1.00
Nodes (3): Invoke-BridgeSmoke(), Read-BridgeStatus(), Wait-BridgeMenu()

### Community 65 - "src/Story/SaveRanker.cs"
Cohesion: 0.50
Nodes (4): EvalOutcome, Mismatched, Satisfied, Unknown

## Knowledge Gaps
- **388 isolated node(s):** `name`, `branches`, `branches`, `contents`, `runs-on` (+383 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 582 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **23 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Журнал проверок` connect `04. Интерфейс агента` to `11. Доступ агентов к игровой базе`, `src/Mcp/ToolkitEngine.cs`, `02. Изоляция и загрузка`, `checks/TokenReport.ps1`, `03. Автономный тест мода`, `checks/McpTests.ps1`, `checks/CompanionAudit.py`, `05. Генератор сюжетных сохранений`, `00. Среда разработки`, `08. Конструктор тестовых сценариев`, `src/Metadata/refresh.py`, `checks/DiscoveryCheck.py`, `src/Metadata/api.py`, `src/Bridge/Bridge.csproj`, `checks/SaveStory.cjs`, `checks/TokenCheck.cs`, `checks/IndexSurvey.py`, `src/Token/Entry.cs`, `checks/token_asset_gen.py`, `checks/McpTestClient.ps1`, `09. Интерактивный браузер блюпринтов`, `src/Bridge/Info.json`?**
  _High betweenness centrality (0.053) - this node is a cross-community bridge._
- **What connects `name`, `branches`, `branches` to the rest of the system?**
  _388 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `src/Mcp/ToolkitEngine.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.054613935969868174 - nodes in this community are weakly interconnected._
- **Why does `07.1.2 · Отдельный адаптер Kingmaker` connect `02. Изоляция и загрузка` to `src/Metadata/api.py`, `src/Bridge/Bridge.csproj`, `04. Интерфейс агента`, `src/Bridge/Info.json`?**
  _High betweenness centrality (0.049) - this node is a cross-community bridge._
- **Should `11. Доступ агентов к игровой базе` be split into smaller, more focused modules?**
  _Cohesion score 0.050774526678141134 - nodes in this community are weakly interconnected._
- **Why does `Kingmaker · границы адаптера` connect `02. Изоляция и загрузка` to `04. Интерфейс агента`, `03. Автономный тест мода`?**
  _High betweenness centrality (0.041) - this node is a cross-community bridge._
- **Should `src/Wire.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.031746031746031744 - nodes in this community are weakly interconnected._
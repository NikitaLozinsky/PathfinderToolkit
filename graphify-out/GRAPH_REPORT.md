# Graph Report - PathfinderToolkit  (2026-12-18)

## Навигация по проекту

Откройте [граф проекта](graph.html), найдите номер задачи через поиск и выберите узел для просмотра связей. В [диаграммах по этапам](DEPENDENCIES.md) стрелки ведут от карточки к необходимым условиям. В JSON это рёбра `depends_on`.

[Сводка](../tasks/README.md) · [Дорожная карта](../ROADMAP.md) · [Код Bridge](../src/Bridge/Entry.cs) · [Клиент](../src/Client/Program.cs)

Состояние карточек и зависимости читаются из Markdown. Структура кода получена из AST Graphify. Архитектурные соответствия между этапами и реализацией помечены INFERRED. Файл checks/token.sculta представлен только ссылкой из Model.ps1. Для обновления запустите `./checks/Graph.ps1` в корне проекта после проверки статусов.

## Corpus Check
- 241 files · ~119,342 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 4 file(s) not represented in the graph (top: (none) 3, .props 1)

## Summary
- 1206 nodes · 2841 edges · 67 communities (48 shown, 19 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 208 edges (avg confidence: 0.73)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- src/Mcp/Models.cs
- 02. Изоляция и загрузка
- src/Bridge/Bridge.csproj
- src/Wire.cs
- 03. Автономный тест мода
- src/Bridge/SaveProfile.cs
- src/Story/BlueprintIndex.cs
- 11. Доступ агентов к игровой базе
- recipes/request.schema.json
- src/Story/SaveRanker.cs
- checks/McpTests.ps1
- src/Story/ConditionModels.cs
- src/Story/RecipeValidator.cs
- src/Metadata/refresh.py
- src/Bridge/AssetProbe.cs
- recipes/recipe.schema.json
- src/Story/ConditionModels.cs
- src/Story/RecipeValidator.cs
- src/Metadata/api.py
- src/Mcp/Mcp.csproj
- src/Story/BranchTracer.cs
- checks/Graph.py
- src/Metadata/companion.py
- src/Story/ConditionModels.cs
- src/Story/SaveComparer.cs
- checks/SaveStory.cjs
- src/Bridge/Entry.cs
- 00. Среда разработки
- 08. Конструктор тестовых сценариев
- src/Story/SaveRanker.cs
- src/Token/Entry.cs
- checks/DiscoveryCheck.py
- src/Story/SaveRanker.cs
- src/Story/SaveRanker.cs
- 06. Собственные модели и иконки
- checks/IndexSurvey.py
- checks/unity/PfKitAssetBuild.cs
- src/Story/ConditionModels.cs
- src/Story/ConditionModels.cs
- checks/RecipeTests.ps1
- 04. Интерфейс агента
- checks/token_asset_gen.py
- src/Metadata/progress.js
- src/Bridge/StoryProbe.cs
- checks/CompanionAudit.py
- src/Mcp/DetachedProcess.cs
- src/Story/Story.csproj
- 05. Генератор сюжетных сохранений
- src/Bridge/TokenProbe.cs
- src/Story/SaveRanker.cs
- src/Mcp/ToolkitEngine.cs
- src/Metadata/save_panel.js
- src/Metadata/Metadata.csproj
- 01. Связь с WotR
- 09. Интерактивный браузер блюпринтов
- src/Story/SaveRanker.cs
- checks/BridgeSmoke.ps1
- src/Story/SaveRanker.cs

## God Nodes (most connected - your core abstractions)
1. `Журнал проверок` - 108 edges
2. `Wire` - 78 edges
3. `Дорожная карта` - 53 edges
4. `Pathfinder Toolkit · Память проекта` - 49 edges
5. `Статусы задач Pathfinder Toolkit` - 40 edges
6. `ToolkitEngine` - 34 edges
7. `ConditionNode` - 33 edges
8. `ToolkitErrorException` - 30 edges
9. `SaveSnapshot` - 28 edges
10. `BranchMap` - 27 edges

## Surprising Connections (you probably didn't know these)
- `Invoke-RecipePreview()` --calls--> `dotnet`  [INFERRED]
  checks/RecipeTests.ps1 → .mcp.json
- `Assert-RejectedRecipe()` --calls--> `dotnet`  [INFERRED]
  checks/StoryTests.ps1 → .mcp.json
- `01. Связь с WotR` --related_to--> `WotR · протокол наблюдения v1`  [INFERRED]
  stages/01-bridge.md → docs/BRIDGE.md
- `02. Изоляция и загрузка` --related_to--> `WotR · изолированная загрузка`  [INFERRED]
  stages/02-saves.md → docs/SAVES.md
- `06. Собственные модели и иконки` --related_to--> `Рабочее окружение`  [INFERRED]
  stages/06-assets.md → docs/TOOLS.md

## Import Cycles
- None detected.

## Communities (67 total, 19 thin omitted)

### Community 0 - "src/Mcp/Models.cs"
Cohesion: 0.06
Nodes (32): RunRecord, cancelRequestedUtc, createdUtc, directory, error, maxAttempts, negative, owner (+24 more)

### Community 1 - "02. Изоляция и загрузка"
Cohesion: 0.07
Nodes (39): Invoke-KmSession(), Send-Km(), Wait-Km(), Get-KmBaseline(), Import-KmSlot(), Move-KmSidecar(), New-KmProfile(), Read-KmSlot() (+31 more)

### Community 2 - "src/Bridge/Bridge.csproj"
Cohesion: 0.06
Nodes (9): TokenCheck, PathfinderToken, PathfinderToolkit, net48, Microsoft.NET.Sdk, net8.0-windows, Microsoft.NET.Sdk, net48 (+1 more)

### Community 3 - "src/Wire.cs"
Cohesion: 0.03
Nodes (58): Wire, adapter, answerLists, answers, area, arg, assetBounds, assetDetail (+50 more)

### Community 4 - "03. Автономный тест мода"
Cohesion: 0.10
Nodes (27): Invoke-RecipeSteps(), Test-RecipeDeadline(), Test-Reply(), Assert-Player(), Invoke-SaveSession(), Send-Command(), Wait-State(), Assert-TokenCount() (+19 more)

### Community 5 - "src/Bridge/SaveProfile.cs"
Cohesion: 0.08
Nodes (4): SaveProfile, InputPath, SaveProfile, McpServer

### Community 6 - "src/Story/BlueprintIndex.cs"
Cohesion: 0.10
Nodes (14): BlueprintEntry, FullPath, Guid, Name, RelativePath, TypeName, BlueprintIndex, CacheDoc (+6 more)

### Community 7 - "11. Доступ агентов к игровой базе"
Cohesion: 0.13
Nodes (32): Где искать данные Kingmaker и WotR, 11. Доступ агентов к игровой базе, 12. Механики, персонажи и ресурсы, 13. Рецепты и диагностика модов, 11.1.1 · Карта локальных индексов обеих игр, 11.1.2 · Проверка чтения метаданных .NET, 11.1.3 · Индекс сигнатур игрового API, 11.2.1 · Единый поиск по локальным источникам (+24 more)

### Community 8 - "recipes/request.schema.json"
Cohesion: 0.06
Nodes (31): additionalProperties, oneOf, const, properties, recipeId, revision, saveId, timeoutSeconds (+23 more)

### Community 9 - "src/Story/SaveRanker.cs"
Cohesion: 0.09
Nodes (21): SaveRanker, SaveSnapshot, Area, Campaign, Chapter, CompatibilityVersion, EtudeFacts, EtudeSavedStates (+13 more)

### Community 10 - "checks/McpTests.ps1"
Cohesion: 0.17
Nodes (14): Send-Rpc(), Test-McpEntry(), Invoke-McpTool(), Send-Mcp(), Pathfinder Toolkit · Память проекта, Pathfinder Toolkit, WotR · протокол наблюдения v1, Досье спутника (+6 more)

### Community 11 - "src/Story/ConditionModels.cs"
Cohesion: 0.08
Nodes (26): BranchMap, alternativeGroups, ancestry, answerGuid, answerName, answerPath, availableExample, blockedExample (+18 more)

### Community 12 - "src/Story/RecipeValidator.cs"
Cohesion: 0.08
Nodes (26): ExpectedChange, guid, kind, state, value, RecipeBaseSave, file, saveId (+18 more)

### Community 13 - "src/Metadata/refresh.py"
Cohesion: 0.21
Nodes (18): database(), managed(), inputs(), lookup(), matches(), rows(), schema(), snapshot() (+10 more)

### Community 15 - "recipes/recipe.schema.json"
Cohesion: 0.10
Nodes (20): const, additionalProperties, not, pattern, type, oneOf, const, properties (+12 more)

### Community 16 - "src/Story/ConditionModels.cs"
Cohesion: 0.10
Nodes (20): ConditionNode, children, currentDialog, etudeStates, exceptSpecifiedValues, flagValues, kind, maxValue (+12 more)

### Community 17 - "src/Story/RecipeValidator.cs"
Cohesion: 0.15
Nodes (15): RecipeIssue, code, guid, message, stepId, RecipeValidationResult, baseCopyUnchanged, baseSaveSha256After (+7 more)

### Community 18 - "src/Metadata/api.py"
Cohesion: 0.20
Nodes (7): build(), read_dll(), search(), add(), source_type(), compare(), copy_path()

### Community 19 - "src/Mcp/Mcp.csproj"
Cohesion: 0.22
Nodes (3): PathfinderToolkit.Mcp, net8.0-windows, Microsoft.NET.Sdk

### Community 21 - "checks/Graph.py"
Cohesion: 0.15
Nodes (4): build(), main(), write_dependencies(), normalize()

### Community 22 - "src/Metadata/companion.py"
Cohesion: 0.21
Nodes (9): catalog(), dossier(), guides(), render(), romance_meta(), roster(), save(), template() (+1 more)

### Community 23 - "src/Story/ConditionModels.cs"
Cohesion: 0.19
Nodes (10): ExampleState, answerAvailable, etudes, flags, label, objectives, quests, selectedAnswers (+2 more)

### Community 24 - "src/Story/SaveComparer.cs"
Cohesion: 0.12
Nodes (17): SaveComparisonReport, diffs, equal, etudeCountA, etudeCountB, excludedVolatileFields, fileA, fileB (+9 more)

### Community 25 - "checks/SaveStory.cjs"
Cohesion: 0.17
Nodes (9): assert, file(), fs, main(), path, root, fs, path (+1 more)

### Community 27 - "00. Среда разработки"
Cohesion: 0.28
Nodes (10): Pathfinder Toolkit, Как вести задачи, НОМЕР · Название, Рабочее окружение, 00. Среда разработки, 00.1.1 · Инвентаризация игр, 00.1.2 · Инструменты разработки, 00.2.1 · Жетон из Sculta в Blender (+2 more)

### Community 28 - "08. Конструктор тестовых сценариев"
Cohesion: 0.33
Nodes (15): Дорожная карта, 08. Конструктор тестовых сценариев, 10. Автоматические проверки боевых механик, 08.1.1 · Версия рецепта и два примера, 08.1.2 · Каталог и предварительная проверка рецептов, 08.2.1 · Выполнение рецепта из CLI на изолированной копии, 08.2.2 · Запуск рецептов через существующий MCP, 08.3.1 · Две живые проверки без изменения моста (+7 more)

### Community 29 - "src/Story/SaveRanker.cs"
Cohesion: 0.14
Nodes (13): BranchTargetSpec, alternativeGroups, campaign, irreversiblePoints, requiredConditions, schemaVersion, targetAnswerGuid, unknownConditions (+5 more)

### Community 31 - "checks/DiscoveryCheck.py"
Cohesion: 0.24
Nodes (6): call(), cli(), receive(), send(), server(), survey()

### Community 32 - "src/Story/SaveRanker.cs"
Cohesion: 0.14
Nodes (14): ExcludedSaveInfo, file, name, reason, reasonCode, sha256, RankReport, campaign (+6 more)

### Community 33 - "src/Story/SaveRanker.cs"
Cohesion: 0.14
Nodes (14): RankedSaveCandidate, area, campaign, chapter, diffs, exactMatch, file, gameSaveTime (+6 more)

### Community 34 - "06. Собственные модели и иконки"
Cohesion: 0.27
Nodes (8): Ресурсы, модели и иконки WotR · Этап 06, 06. Собственные модели и иконки, 06.1.1 · Выбор Unity для игровых ресурсов, 06.1.2 · Жетон с материалом и иконкой, 06.1.3 · Связь префаба с предметом, 06.2.1 · Визуальная проверка в WotR, 06.2.2 · Ресурсы после перезапуска и удаления, checks/token.sculta (reference only)

### Community 35 - "checks/IndexSurvey.py"
Cohesion: 0.23
Nodes (5): check_missing(), graph_shape(), sources(), sqlite_shape(), survey()

### Community 37 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): EtudeInfo, activationConditions, conflictingGroups, cycleDetected, guid, linkedAreaPartGuid, linkedAreaPartName, linkedAreaPartPath (+5 more)

### Community 38 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): ParentStep, alignmentRequirement, cycleDetected, guid, mythicRequirement, name, nodeConditions, path (+5 more)

### Community 40 - "04. Интерфейс агента"
Cohesion: 0.36
Nodes (12): Журнал проверок, 04. Интерфейс агента, 07. Поддержка Kingmaker, 04.1.1 · Контракт MCP поверх исполнителя, 04.1.2 · Повторные и конкурирующие запросы, 04.2.1 · Подключение локального MCP, 04.2.2 · Продолжение наблюдения после обрыва, 04.3.1 · Проверка интерфейса агента при сбоях (+4 more)

### Community 41 - "checks/token_asset_gen.py"
Cohesion: 0.24
Nodes (3): add_light(), dist_to_seg(), render_view()

### Community 42 - "src/Metadata/progress.js"
Cohesion: 0.40
Nodes (10): groupsByKind, hasSave(), recorded(), recordProgress(), refreshProgress(), stepState(), summaryProgress(), valueText() (+2 more)

### Community 45 - "src/Mcp/DetachedProcess.cs"
Cohesion: 0.38
Nodes (3): DetachedProcess, PROCESS_INFORMATION, STARTUPINFO

### Community 47 - "src/Story/Story.csproj"
Cohesion: 0.31
Nodes (3): PathfinderToolkit.Story, net8.0-windows, Microsoft.NET.Sdk

### Community 48 - "05. Генератор сюжетных сохранений"
Cohesion: 0.56
Nodes (9): Генератор сюжетных сохранений · Полный контур (05.1–05.2), 05. Генератор сюжетных сохранений, 05.1.1 · Условия одной сцены компаньона, 05.1.2 · Ближайшее сохранение до развилки, 05.1.3 · Проверяемый рецепт прохождения, 05.2.1 · Выбор ответа с последствиями, 05.2.2 · Два сейва для одной реплики, 05.2.3 · Повторяемость сюжетного рецепта (+1 more)

### Community 51 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.22
Nodes (9): ToolError, code, details, message, ToolResult, data, error, ok (+1 more)

### Community 52 - "src/Metadata/save_panel.js"
Cohesion: 0.25
Nodes (6): clearSave, commitSave(), drawSave(), message, panel, pick

### Community 53 - "src/Metadata/Metadata.csproj"
Cohesion: 0.29
Nodes (3): net8.0, dnlib (3.1.0), Microsoft.NET.Sdk

### Community 54 - "01. Связь с WotR"
Cohesion: 0.52
Nodes (7): 01. Связь с WotR, 01.1.1 · Когда меню действительно готово, 01.1.2 · Разделить клиент и игровой мод, 01.1.3 · Канал связи и главный поток, 01.2.1 · Запуск только своей сборки, 01.2.2 · Разрыв связи и отмена, 01.2.3 · Три чистых старта и откат

### Community 55 - "09. Интерактивный браузер блюпринтов"
Cohesion: 0.57
Nodes (7): 09. Интерактивный браузер блюпринтов, 09.1.1 · Карта форматов двух дампов, 09.1.2 · Индекс с указанием источника и полноты, 09.1.3 · Поиск и переходы по полям в обе стороны, 09.2.1 · Интерактивный просмотр без запуска игры, 09.2.2 · Чтение блюпринтов через MCP, 09.3.1 · Сверка браузера и агента на двух играх

### Community 56 - "src/Story/SaveRanker.cs"
Cohesion: 0.29
Nodes (7): ConditionDiff, actual, expected, kind, not, targetGuid, targetName

### Community 58 - "checks/BridgeSmoke.ps1"
Cohesion: 1.00
Nodes (3): Invoke-BridgeSmoke(), Read-BridgeStatus(), Wait-BridgeMenu()

### Community 59 - "src/Story/SaveRanker.cs"
Cohesion: 0.50
Nodes (4): EvalOutcome, Mismatched, Satisfied, Unknown

## Knowledge Gaps
- **349 isolated node(s):** `fs`, `path`, `root`, `$schema`, `type` (+344 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 519 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **19 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Журнал проверок` connect `04. Интерфейс агента` to `02. Изоляция и загрузка`, `src/Bridge/Bridge.csproj`, `03. Автономный тест мода`, `11. Доступ агентов к игровой базе`, `checks/McpTests.ps1`, `src/Metadata/refresh.py`, `src/Metadata/api.py`, `src/Mcp/Mcp.csproj`, `checks/SaveStory.cjs`, `00. Среда разработки`, `08. Конструктор тестовых сценариев`, `checks/DiscoveryCheck.py`, `06. Собственные модели и иконки`, `checks/IndexSurvey.py`, `checks/RecipeTests.ps1`, `checks/token_asset_gen.py`, `checks/CompanionAudit.py`, `checks/ApiCheck.py`, `src/Story/Story.csproj`, `05. Генератор сюжетных сохранений`, `01. Связь с WotR`, `09. Интерактивный браузер блюпринтов`?**
  _High betweenness centrality (0.018) - this node is a cross-community bridge._
- **What connects `fs`, `path`, `root` to the rest of the system?**
  _349 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `src/Mcp/Models.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.06117216117216117 - nodes in this community are weakly interconnected._
- **Why does `Статусы задач Pathfinder Toolkit` connect `00. Среда разработки` to `02. Изоляция и загрузка`, `06. Собственные модели и иконки`, `03. Автономный тест мода`, `11. Доступ агентов к игровой базе`, `04. Интерфейс агента`, `checks/McpTests.ps1`, `05. Генератор сюжетных сохранений`, `01. Связь с WotR`, `09. Интерактивный браузер блюпринтов`, `08. Конструктор тестовых сценариев`?**
  _High betweenness centrality (0.010) - this node is a cross-community bridge._
- **Should `02. Изоляция и загрузка` be split into smaller, more focused modules?**
  _Cohesion score 0.07329192546583851 - nodes in this community are weakly interconnected._
- **Why does `08.2.2 · Запуск рецептов через существующий MCP` connect `08. Конструктор тестовых сценариев` to `04. Интерфейс агента`?**
  _High betweenness centrality (0.009) - this node is a cross-community bridge._
- **Should `src/Bridge/Bridge.csproj` be split into smaller, more focused modules?**
  _Cohesion score 0.058823529411764705 - nodes in this community are weakly interconnected._
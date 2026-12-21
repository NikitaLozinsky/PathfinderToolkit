# Graph Report - PathfinderToolkit  (2026-12-21)

## Навигация по проекту

Откройте [граф проекта](graph.html), найдите номер задачи через поиск и выберите узел для просмотра связей. В [диаграммах по этапам](DEPENDENCIES.md) стрелки ведут от карточки к необходимым условиям. В JSON это рёбра `depends_on`.

[Сводка](../tasks/README.md) · [Дорожная карта](../ROADMAP.md) · [Код Bridge](../src/Bridge/Entry.cs) · [Клиент](../src/Client/Program.cs)

Состояние карточек и зависимости читаются из Markdown. Структура кода получена из AST Graphify. Архитектурные соответствия между этапами и реализацией помечены INFERRED. Файл checks/token.sculta представлен только ссылкой из Model.ps1. Для обновления запустите `./checks/Graph.ps1` в корне проекта после проверки статусов.

## Corpus Check
- 323 files · ~155,923 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 5 file(s) not represented in the graph (top: (none) 4, .props 1)

## Summary
- 1505 nodes · 3589 edges · 80 communities (54 shown, 26 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 240 edges (avg confidence: 0.75)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- src/Mcp/ToolkitEngine.cs
- 02. Изоляция и загрузка
- src/Wire.cs
- src/Mcp/ToolkitEngine.cs
- checks/McpTests.ps1
- 04. Интерфейс агента
- src/Bridge/CameraControl.cs
- 09. Интерактивный браузер блюпринтов
- recipes/request.schema.json
- src/Bridge/AssetProbe.cs
- 00. Среда разработки
- src/TestCompanion/TestCompanion.csproj
- 07. Поддержка Kingmaker
- 13. Рецепты и диагностика модов
- checks/DiscoveryCheck.py
- src/Bridge/SaveProfile.cs
- src/Story/BlueprintIndex.cs
- 11. Доступ агентов к игровой базе
- checks/CompanionAudit.py
- src/Metadata/refresh.py
- src/Wire.cs
- src/Story/RecipeValidator.cs
- checks/IndexSurvey.py
- 03. Автономный тест мода
- recipes/recipe.schema.json
- .github/workflows/offline.yml
- src/Story/ConditionModels.cs
- src/Story/SaveRanker.cs
- src/Metadata/companion.py
- src/Client/Client.csproj
- src/Story/BranchTracer.cs
- src/Story/RecipeValidator.cs
- src/Story/ConditionModels.cs
- src/Bridge/Bridge.csproj
- src/Wire.cs
- src/Story/ConditionModels.cs
- src/Story/SaveComparer.cs
- checks/SaveStory.cjs
- src/Token/Entry.cs
- checks/Graph.py
- src/Metadata/blueprints.py
- src/Bridge/Entry.cs
- src/Story/SaveRanker.cs
- src/TestCompanion/Entry.cs
- checks/RecruitmentCheck.py
- src/Story/ConditionModels.cs
- src/Story/ConditionModels.cs
- src/Story/SaveRanker.cs
- checks/unity/PfKitAssetBuild.cs
- src/Kingmaker/Kingmaker.csproj
- checks/token_asset_gen.py
- src/Metadata/progress.js
- src/Bridge/StoryProbe.cs
- src/Mcp/DetachedProcess.cs
- src/Bridge/TokenProbe.cs
- 05. Генератор сюжетных сохранений
- 17. Объекты в существующих областях
- src/Story/SaveRanker.cs
- src/Story/SaveRanker.cs
- src/Metadata/save_panel.js
- src/Story/ConditionModels.cs
- src/Story/SaveRanker.cs
- src/Story/SaveRanker.cs
- checks/BlueprintIndexTests.py
- checks/ControlCheck.ps1
- src/Story/SaveRanker.cs
- checks/BridgeSmoke.ps1
- src/Story/SaveRanker.cs

## God Nodes (most connected - your core abstractions)
1. `Журнал проверок` - 132 edges
2. `Wire` - 89 edges
3. `Дорожная карта` - 83 edges
4. `Pathfinder Toolkit · Память проекта` - 60 edges
5. `Статусы задач Pathfinder Toolkit` - 58 edges
6. `ToolkitEngine` - 36 edges
7. `ToolkitErrorException` - 33 edges
8. `ConditionNode` - 33 edges
9. `Локальный MCP-интерфейс PathfinderToolkit` - 29 edges
10. `SaveSnapshot` - 28 edges

## Surprising Connections (you probably didn't know these)
- `Invoke-TestBuild()` --calls--> `dotnet`  [INFERRED]
  checks/BlueprintIdTests.ps1 → .mcp.json
- `Invoke-Drive()` --calls--> `dotnet`  [INFERRED]
  checks/ControlCheck.ps1 → .mcp.json
- `Invoke-RecipePreview()` --calls--> `dotnet`  [INFERRED]
  checks/RecipeTests.ps1 → .mcp.json
- `Assert-RejectedRecipe()` --calls--> `dotnet`  [INFERRED]
  checks/StoryTests.ps1 → .mcp.json
- `01. Связь с WotR` --related_to--> `WotR · протокол наблюдения v1`  [INFERRED]
  stages/01-bridge.md → docs/BRIDGE.md

## Import Cycles
- None detected.

## Communities (80 total, 26 thin omitted)

### Community 0 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.05
Nodes (34): GameControl, McpServer, RunRecord, cancelRequestedUtc, createdUtc, directory, error, maxAttempts (+26 more)

### Community 1 - "02. Изоляция и загрузка"
Cohesion: 0.07
Nodes (40): Invoke-TestBuild(), Invoke-KmSession(), Send-Km(), Wait-Km(), Get-KmBaseline(), Import-KmSlot(), Move-KmSidecar(), New-KmProfile() (+32 more)

### Community 2 - "src/Wire.cs"
Cohesion: 0.03
Nodes (63): Wire, adapter, answerLists, answers, area, arg, assetBounds, assetDetail (+55 more)

### Community 3 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.06
Nodes (27): PathfinderToolkit.Mcp, PathfinderToolkit.Story, net8.0, dnlib (3.1.0), net8.0-windows, Microsoft.NET.Sdk, ToolError, code (+19 more)

### Community 4 - "checks/McpTests.ps1"
Cohesion: 0.08
Nodes (26): Read-Units(), Test-AreaUnits(), Assert-CompanionLog(), Read-MeetingDialog(), Test-CompanionChoice(), Test-CompanionRoster(), Invoke-McpTool(), Send-Mcp() (+18 more)

### Community 5 - "04. Интерфейс агента"
Cohesion: 0.14
Nodes (21): Send-Rpc(), Test-McpEntry(), Pathfinder Toolkit · Память проекта, Ресурсы, модели и иконки WotR · Этап 06, WotR · протокол наблюдения v1, Досье спутника, Проектные решения, Поиск из проекта мода (+13 more)

### Community 6 - "src/Bridge/CameraControl.cs"
Cohesion: 0.12
Nodes (3): Control, View, ActionState

### Community 7 - "09. Интерактивный браузер блюпринтов"
Cohesion: 0.16
Nodes (33): Дорожная карта, Форматы блюпринтов WotR и Kingmaker, 09. Интерактивный браузер блюпринтов, 14. Наблюдение за объектами WotR, 15. Управление персонажем и камерой, 16. Лаборатория 3D-моделей, 18. Независимый спутник WotR, 09.1.1 · Карта форматов двух дампов (+25 more)

### Community 8 - "recipes/request.schema.json"
Cohesion: 0.06
Nodes (31): additionalProperties, oneOf, const, properties, recipeId, revision, saveId, timeoutSeconds (+23 more)

### Community 10 - "00. Среда разработки"
Cohesion: 0.15
Nodes (24): Pathfinder Toolkit, Как вести задачи, НОМЕР · Название, Рабочее окружение, 00. Среда разработки, 01. Связь с WotR, 06. Собственные модели и иконки, 00.1.1 · Инвентаризация игр (+16 more)

### Community 11 - "src/TestCompanion/TestCompanion.csproj"
Cohesion: 0.09
Nodes (4): PathfinderToken, PathfinderTestCompanion, net48, Microsoft.NET.Sdk

### Community 12 - "07. Поддержка Kingmaker"
Cohesion: 0.12
Nodes (20): Проверки состояния WotR, 07. Поддержка Kingmaker, 08. Конструктор тестовых сценариев, 10. Автоматические проверки боевых механик, 07.1.1 · Карта различий Kingmaker, 07.1.2 · Отдельный адаптер Kingmaker, 07.2.1 · Независимые сохранения Kingmaker, 07.2.2 · Переключение между играми (+12 more)

### Community 13 - "13. Рецепты и диагностика модов"
Cohesion: 0.14
Nodes (28): 13. Рецепты и диагностика модов, 19. Диалоги, квесты и отношения, 20. Контрольные точки и проверка маршрутов, 22. Совместимость сохранений между версиями мода, 11.1.3 · Индекс сигнатур игрового API, 13.1.1 · Каталог проверяемых рецептов моддинга, 13.1.2 · Рецепты для классов, UI, ресурсов и сохранений, 13.1.3 · Реестр идентификаторов проекта (+20 more)

### Community 14 - "checks/DiscoveryCheck.py"
Cohesion: 0.14
Nodes (13): compare(), session(), call(), rpc(), state(), call(), cli(), receive() (+5 more)

### Community 15 - "src/Bridge/SaveProfile.cs"
Cohesion: 0.10
Nodes (3): SaveProfile, InputPath, SaveProfile

### Community 16 - "src/Story/BlueprintIndex.cs"
Cohesion: 0.12
Nodes (14): BlueprintEntry, FullPath, Guid, Name, RelativePath, TypeName, BlueprintIndex, CacheDoc (+6 more)

### Community 17 - "11. Доступ агентов к игровой базе"
Cohesion: 0.17
Nodes (24): Где искать данные Kingmaker и WotR, 11. Доступ агентов к игровой базе, 12. Механики, персонажи и ресурсы, 11.1.1 · Карта локальных индексов обеих игр, 11.1.2 · Проверка чтения метаданных .NET, 11.2.1 · Единый поиск по локальным источникам, 11.2.2 · Поиск через действующий MCP Toolkit, 11.2.3 · Обнаружение базы из проектов модов (+16 more)

### Community 19 - "src/Metadata/refresh.py"
Cohesion: 0.21
Nodes (18): database(), managed(), inputs(), lookup(), matches(), rows(), schema(), snapshot() (+10 more)

### Community 20 - "src/Wire.cs"
Cohesion: 0.10
Nodes (19): AreaProbe, AreaPage, frame, issue, items, next, skipped, snapshot (+11 more)

### Community 21 - "src/Story/RecipeValidator.cs"
Cohesion: 0.15
Nodes (15): RecipeIssue, code, guid, message, stepId, RecipeValidationResult, baseCopyUnchanged, baseSaveSha256After (+7 more)

### Community 22 - "checks/IndexSurvey.py"
Cohesion: 0.18
Nodes (10): check_missing(), graph_shape(), sources(), sqlite_shape(), survey(), build(), read_dll(), search() (+2 more)

### Community 23 - "03. Автономный тест мода"
Cohesion: 0.14
Nodes (10): Реестр идентификаторов модификации, 03. Автономный тест мода, 03.1.1 · Что должен делать демонстрационный мод, 03.1.2 · Сборка без устаревшей DLL, 03.1.3 · Подтверждение версии внутри игры, 03.2.1 · Предмет и локализация после загрузки, 03.2.2 · Доказать, что тест замечает ошибку, 03.2.3 · Мод за один запрос (+2 more)

### Community 24 - "recipes/recipe.schema.json"
Cohesion: 0.10
Nodes (20): const, additionalProperties, not, pattern, type, oneOf, const, properties (+12 more)

### Community 25 - ".github/workflows/offline.yml"
Cohesion: 0.10
Nodes (19): jobs, offline, name, runs-on, steps, timeout-minutes, on, pull_request (+11 more)

### Community 26 - "src/Story/ConditionModels.cs"
Cohesion: 0.10
Nodes (20): ConditionNode, children, currentDialog, etudeStates, exceptSpecifiedValues, flagValues, kind, maxValue (+12 more)

### Community 27 - "src/Story/SaveRanker.cs"
Cohesion: 0.10
Nodes (20): SaveSnapshot, Area, Campaign, Chapter, CompatibilityVersion, EtudeFacts, EtudeSavedStates, FileName (+12 more)

### Community 28 - "src/Metadata/companion.py"
Cohesion: 0.19
Nodes (11): camelia_recruitment(), catalog(), dossier(), guides(), normalize(), render(), romance_meta(), roster() (+3 more)

### Community 30 - "src/Client/Client.csproj"
Cohesion: 0.14
Nodes (3): PathfinderToolkit, net8.0-windows, Microsoft.NET.Sdk

### Community 32 - "src/Story/RecipeValidator.cs"
Cohesion: 0.11
Nodes (18): RecipeStep, dependsOn, description, guid, id, kind, value, StoryRecipe (+10 more)

### Community 34 - "src/Story/ConditionModels.cs"
Cohesion: 0.19
Nodes (10): ExampleState, answerAvailable, etudes, flags, label, objectives, quests, selectedAnswers (+2 more)

### Community 36 - "src/Wire.cs"
Cohesion: 0.13
Nodes (13): PartyProbe, EquipmentSlot, guid, occupied, slot, PartyMember, equipment, guid (+5 more)

### Community 37 - "src/Story/ConditionModels.cs"
Cohesion: 0.12
Nodes (17): BranchMap, alternativeGroups, ancestry, answerGuid, answerName, answerPath, availableExample, blockedExample (+9 more)

### Community 38 - "src/Story/SaveComparer.cs"
Cohesion: 0.12
Nodes (17): SaveComparisonReport, diffs, equal, etudeCountA, etudeCountB, excludedVolatileFields, fileA, fileB (+9 more)

### Community 39 - "checks/SaveStory.cjs"
Cohesion: 0.17
Nodes (9): assert, file(), fs, main(), path, root, fs, path (+1 more)

### Community 41 - "checks/Graph.py"
Cohesion: 0.15
Nodes (3): build(), main(), write_dependencies()

### Community 42 - "src/Metadata/blueprints.py"
Cohesion: 0.23
Nodes (12): build(), decode(), files(), linked(), neighbors(), objects(), query(), references() (+4 more)

### Community 44 - "src/Story/SaveRanker.cs"
Cohesion: 0.14
Nodes (14): RankedSaveCandidate, area, campaign, chapter, diffs, exactMatch, file, gameSaveTime (+6 more)

### Community 46 - "checks/RecruitmentCheck.py"
Cohesion: 0.23
Nodes (3): one(), require(), snapshot()

### Community 47 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): EtudeInfo, activationConditions, conflictingGroups, cycleDetected, guid, linkedAreaPartGuid, linkedAreaPartName, linkedAreaPartPath (+5 more)

### Community 48 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): ParentStep, alignmentRequirement, cycleDetected, guid, mythicRequirement, name, nodeConditions, path (+5 more)

### Community 49 - "src/Story/SaveRanker.cs"
Cohesion: 0.15
Nodes (13): BranchTargetSpec, alternativeGroups, campaign, irreversiblePoints, requiredConditions, schemaVersion, targetAnswerGuid, unknownConditions (+5 more)

### Community 52 - "checks/token_asset_gen.py"
Cohesion: 0.24
Nodes (3): add_light(), dist_to_seg(), render_view()

### Community 53 - "src/Metadata/progress.js"
Cohesion: 0.40
Nodes (10): groupsByKind, hasSave(), recorded(), recordProgress(), refreshProgress(), stepState(), summaryProgress(), valueText() (+2 more)

### Community 55 - "src/Mcp/DetachedProcess.cs"
Cohesion: 0.38
Nodes (3): DetachedProcess, PROCESS_INFORMATION, STARTUPINFO

### Community 57 - "05. Генератор сюжетных сохранений"
Cohesion: 0.56
Nodes (9): Генератор сюжетных сохранений · Полный контур (05.1–05.2), 05. Генератор сюжетных сохранений, 05.1.1 · Условия одной сцены компаньона, 05.1.2 · Ближайшее сохранение до развилки, 05.1.3 · Проверяемый рецепт прохождения, 05.2.1 · Выбор ответа с последствиями, 05.2.2 · Два сейва для одной реплики, 05.2.3 · Повторяемость сюжетного рецепта (+1 more)

### Community 58 - "17. Объекты в существующих областях"
Cohesion: 0.39
Nodes (9): 17. Объекты в существующих областях, 21. Отдельные игровые области, 17.1.1 · Декорация в существующей области, 17.1.2 · Редактор размещения в игре, 17.2.1 · Интерактивный сундук с сохранением, 17.2.2 · Личная комната в существующей зоне, 21.1.1 · Возможность отдельной сцены WotR, 21.1.2 · Изолированная комната с обратным переходом (+1 more)

### Community 61 - "src/Metadata/save_panel.js"
Cohesion: 0.25
Nodes (6): clearSave, commitSave(), drawSave(), message, panel, pick

### Community 63 - "src/Story/ConditionModels.cs"
Cohesion: 0.25
Nodes (8): LocationTriggerInfo, linkedAreaPartGuid, linkedAreaPartName, sourceGuid, sourceName, sourcePath, sourceType, triggerKind

### Community 64 - "src/Story/SaveRanker.cs"
Cohesion: 0.25
Nodes (8): RankReport, campaign, candidates, excluded, reason, scannedCount, status, targetAnswerGuid

### Community 65 - "src/Story/SaveRanker.cs"
Cohesion: 0.29
Nodes (7): ConditionDiff, actual, expected, kind, not, targetGuid, targetName

### Community 67 - "checks/ControlCheck.ps1"
Cohesion: 0.53
Nodes (4): Get-HeroPosition(), Invoke-Action(), Invoke-Drive(), Read-Pose()

### Community 68 - "src/Story/SaveRanker.cs"
Cohesion: 0.33
Nodes (6): ExcludedSaveInfo, file, name, reason, reasonCode, sha256

### Community 69 - "checks/BridgeSmoke.ps1"
Cohesion: 1.00
Nodes (3): Invoke-BridgeSmoke(), Read-BridgeStatus(), Wait-BridgeMenu()

### Community 70 - "src/Story/SaveRanker.cs"
Cohesion: 0.50
Nodes (4): EvalOutcome, Mismatched, Satisfied, Unknown

## Knowledge Gaps
- **394 isolated node(s):** `name`, `branches`, `branches`, `contents`, `runs-on` (+389 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 630 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **26 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Журнал проверок` connect `04. Интерфейс агента` to `02. Изоляция и загрузка`, `src/Mcp/ToolkitEngine.cs`, `checks/McpTests.ps1`, `09. Интерактивный браузер блюпринтов`, `00. Среда разработки`, `src/TestCompanion/TestCompanion.csproj`, `07. Поддержка Kingmaker`, `13. Рецепты и диагностика модов`, `checks/DiscoveryCheck.py`, `11. Доступ агентов к игровой базе`, `checks/CompanionAudit.py`, `src/Metadata/refresh.py`, `checks/IndexSurvey.py`, `03. Автономный тест мода`, `src/Client/Client.csproj`, `checks/TokenCheck.cs`, `checks/SaveStory.cjs`, `src/Metadata/blueprints.py`, `checks/RecruitmentCheck.py`, `checks/token_asset_gen.py`, `05. Генератор сюжетных сохранений`, `checks/ControlCheck.ps1`?**
  _High betweenness centrality (0.048) - this node is a cross-community bridge._
- **What connects `name`, `branches`, `branches` to the rest of the system?**
  _394 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `src/Mcp/ToolkitEngine.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.050243719535058115 - nodes in this community are weakly interconnected._
- **Why does `Kingmaker · границы адаптера` connect `04. Интерфейс агента` to `02. Изоляция и загрузка`, `checks/McpTests.ps1`, `07. Поддержка Kingmaker`?**
  _High betweenness centrality (0.036) - this node is a cross-community bridge._
- **Should `02. Изоляция и загрузка` be split into smaller, more focused modules?**
  _Cohesion score 0.06946386946386947 - nodes in this community are weakly interconnected._
- **Why does `07.1.2 · Отдельный адаптер Kingmaker` connect `07. Поддержка Kingmaker` to `04. Интерфейс агента`, `src/Client/Client.csproj`?**
  _High betweenness centrality (0.033) - this node is a cross-community bridge._
- **Should `src/Wire.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.03125 - nodes in this community are weakly interconnected._
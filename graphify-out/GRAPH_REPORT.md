# Graph Report - PathfinderToolkit  (2026-12-22)

## Навигация по проекту

Откройте [граф проекта](graph.html), найдите номер задачи через поиск и выберите узел для просмотра связей. В [диаграммах по этапам](DEPENDENCIES.md) стрелки ведут от карточки к необходимым условиям. В JSON это рёбра `depends_on`.

[Сводка](../tasks/README.md) · [Дорожная карта](../ROADMAP.md) · [Код Bridge](../src/Bridge/Entry.cs) · [Клиент](../src/Client/Program.cs)

Состояние карточек и зависимости читаются из Markdown. Структура кода получена из AST Graphify. Архитектурные соответствия между этапами и реализацией помечены INFERRED. Файл checks/token.sculta представлен только ссылкой из Model.ps1. Для обновления запустите `./checks/Graph.ps1` в корне проекта после проверки статусов.

## Corpus Check
- 336 files · ~164,174 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 5 file(s) not represented in the graph (top: (none) 4, .props 1)

## Summary
- 1569 nodes · 3814 edges · 80 communities (53 shown, 27 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 254 edges (avg confidence: 0.75)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- src/Mcp/ToolkitEngine.cs
- 02. Изоляция и загрузка
- 03. Автономный тест мода
- src/Wire.cs
- src/Mcp/ToolkitEngine.cs
- src/TestCompanion/Entry.cs
- src/Bridge/CameraControl.cs
- 04. Интерфейс агента
- 11. Доступ агентов к игровой базе
- recipes/request.schema.json
- src/Story/BlueprintIndex.cs
- src/Bridge/AssetProbe.cs
- 09. Интерактивный браузер блюпринтов
- src/Token/Entry.cs
- checks/ApiCheck.py
- src/Bridge/SaveProfile.cs
- src/Metadata/refresh.py
- src/Wire.cs
- src/Story/RecipeValidator.cs
- checks/Graph.py
- src/Bridge/Bridge.csproj
- recipes/recipe.schema.json
- .github/workflows/offline.yml
- src/Story/ConditionModels.cs
- src/Story/SaveRanker.cs
- src/Metadata/companion.py
- 00. Среда разработки
- 07. Поддержка Kingmaker
- 19. Диалоги, квесты и отношения
- src/Story/BranchTracer.cs
- src/Bridge/Entry.cs
- src/Story/RecipeValidator.cs
- checks/DiscoveryCheck.py
- src/Metadata/api.py
- src/Story/ConditionModels.cs
- src/Wire.cs
- src/Story/ConditionModels.cs
- src/Story/SaveComparer.cs
- src/Metadata/modcheck.py
- checks/SaveStory.cjs
- checks/ModCheckTests.py
- 15. Управление персонажем и камерой
- src/Metadata/blueprints.py
- src/Story/SaveRanker.cs
- checks/token_asset_gen.py
- checks/IndexSurvey.py
- src/Story/ConditionModels.cs
- src/Story/ConditionModels.cs
- src/Story/SaveRanker.cs
- checks/RecipeTests.ps1
- checks/unity/PfKitAssetBuild.cs
- src/Metadata/progress.js
- src/Mcp/DetachedProcess.cs
- src/Story/SaveRanker.cs
- src/Story/SaveRanker.cs
- src/Metadata/save_panel.js
- src/Bridge/TokenProbe.cs
- src/Story/ConditionModels.cs
- src/Story/SaveRanker.cs
- checks/RecruitmentCheck.py
- src/Story/SaveRanker.cs
- checks/BlueprintIndexTests.py
- src/Story/SaveRanker.cs
- 16. Лаборатория 3D-моделей
- src/Story/SaveRanker.cs
- src/Kingmaker/Kingmaker.csproj
- src/TestCompanion/TestCompanion.csproj

## God Nodes (most connected - your core abstractions)
1. `Журнал проверок` - 145 edges
2. `Wire` - 89 edges
3. `Дорожная карта` - 84 edges
4. `Pathfinder Toolkit · Память проекта` - 63 edges
5. `Статусы задач Pathfinder Toolkit` - 58 edges
6. `ToolkitEngine` - 36 edges
7. `Control` - 33 edges
8. `ToolkitErrorException` - 33 edges
9. `ConditionNode` - 33 edges
10. `Локальный MCP-интерфейс PathfinderToolkit` - 33 edges

## Surprising Connections (you probably didn't know these)
- `Invoke-TestBuild()` --calls--> `dotnet`  [INFERRED]
  checks/BlueprintIdTests.ps1 → .mcp.json
- `Invoke-RecipePreview()` --calls--> `dotnet`  [INFERRED]
  checks/RecipeTests.ps1 → .mcp.json
- `Invoke-DialogCheck()` --calls--> `dotnet`  [INFERRED]
  checks/DialogCheck.ps1 → .mcp.json
- `Assert-RejectedRecipe()` --calls--> `dotnet`  [INFERRED]
  checks/StoryTests.ps1 → .mcp.json
- `Журнал проверок` --links--> `00.3.1 · Инвентаризация локальных артефактов`  [EXTRACTED]
  docs/LOG.md → tasks/00.3.1.md

## Import Cycles
- None detected.

## Communities (80 total, 27 thin omitted)

### Community 0 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.05
Nodes (35): GameControl, McpServer, RunRecord, cancelRequestedUtc, createdUtc, directory, error, maxAttempts (+27 more)

### Community 1 - "02. Изоляция и загрузка"
Cohesion: 0.05
Nodes (53): Invoke-BridgeSmoke(), Read-BridgeStatus(), Wait-BridgeMenu(), Get-HeroPosition(), Invoke-Action(), Invoke-Drive(), Read-Pose(), Invoke-DialogCheck() (+45 more)

### Community 2 - "03. Автономный тест мода"
Cohesion: 0.06
Nodes (36): Read-Units(), Test-AreaUnits(), Invoke-TestBuild(), Assert-CompanionLog(), Read-MeetingDialog(), Test-CompanionChoice(), Test-CompanionRoster(), Invoke-McpTool() (+28 more)

### Community 3 - "src/Wire.cs"
Cohesion: 0.03
Nodes (63): Wire, adapter, answerLists, answers, area, arg, assetBounds, assetDetail (+55 more)

### Community 4 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.05
Nodes (28): PathfinderToolkit.Mcp, PathfinderToolkit.Story, net8.0, dnlib (3.1.0), net8.0-windows, Microsoft.NET.Sdk, net8.0-windows, Microsoft.NET.Sdk (+20 more)

### Community 5 - "src/TestCompanion/Entry.cs"
Cohesion: 0.05
Nodes (4): Entry, JoinParty, Entry, TokenVisualComponent

### Community 6 - "src/Bridge/CameraControl.cs"
Cohesion: 0.08
Nodes (5): Control, View, ActionState, StoryProbe, RestObserver

### Community 7 - "04. Интерфейс агента"
Cohesion: 0.16
Nodes (31): Send-Rpc(), Test-McpEntry(), Pathfinder Toolkit, Pathfinder Toolkit · Память проекта, WotR · протокол наблюдения v1, Как вести задачи, Досье спутника, Проектные решения (+23 more)

### Community 8 - "11. Доступ агентов к игровой базе"
Cohesion: 0.12
Nodes (35): Поиск из проекта мода, Где искать данные Kingmaker и WotR, Статическая проверка мода до запуска игры, 11. Доступ агентов к игровой базе, 12. Механики, персонажи и ресурсы, 13. Рецепты и диагностика модов, 11.1.1 · Карта локальных индексов обеих игр, 11.1.2 · Проверка чтения метаданных .NET (+27 more)

### Community 9 - "recipes/request.schema.json"
Cohesion: 0.06
Nodes (31): additionalProperties, oneOf, const, properties, recipeId, revision, saveId, timeoutSeconds (+23 more)

### Community 10 - "src/Story/BlueprintIndex.cs"
Cohesion: 0.11
Nodes (14): BlueprintEntry, FullPath, Guid, Name, RelativePath, TypeName, BlueprintIndex, CacheDoc (+6 more)

### Community 12 - "09. Интерактивный браузер блюпринтов"
Cohesion: 0.17
Nodes (26): Дорожная карта, Форматы блюпринтов WotR и Kingmaker, Реестр идентификаторов модификации, Независимый спутник WotR · минимальный состав, 09. Интерактивный браузер блюпринтов, 14. Наблюдение за объектами WotR, 18. Независимый спутник WotR, 09.1.1 · Карта форматов двух дампов (+18 more)

### Community 15 - "src/Bridge/SaveProfile.cs"
Cohesion: 0.11
Nodes (3): SaveProfile, InputPath, SaveProfile

### Community 16 - "src/Metadata/refresh.py"
Cohesion: 0.21
Nodes (18): database(), managed(), inputs(), lookup(), matches(), rows(), schema(), snapshot() (+10 more)

### Community 17 - "src/Wire.cs"
Cohesion: 0.10
Nodes (19): AreaProbe, AreaPage, frame, issue, items, next, skipped, snapshot (+11 more)

### Community 18 - "src/Story/RecipeValidator.cs"
Cohesion: 0.15
Nodes (15): RecipeIssue, code, guid, message, stepId, RecipeValidationResult, baseCopyUnchanged, baseSaveSha256After (+7 more)

### Community 19 - "checks/Graph.py"
Cohesion: 0.11
Nodes (5): audit(), page(), build(), main(), write_dependencies()

### Community 20 - "src/Bridge/Bridge.csproj"
Cohesion: 0.22
Nodes (3): PathfinderToolkit, net48, Microsoft.NET.Sdk

### Community 21 - "recipes/recipe.schema.json"
Cohesion: 0.10
Nodes (20): const, additionalProperties, not, pattern, type, oneOf, const, properties (+12 more)

### Community 22 - ".github/workflows/offline.yml"
Cohesion: 0.10
Nodes (19): jobs, offline, name, runs-on, steps, timeout-minutes, on, pull_request (+11 more)

### Community 23 - "src/Story/ConditionModels.cs"
Cohesion: 0.10
Nodes (20): ConditionNode, children, currentDialog, etudeStates, exceptSpecifiedValues, flagValues, kind, maxValue (+12 more)

### Community 24 - "src/Story/SaveRanker.cs"
Cohesion: 0.10
Nodes (20): SaveSnapshot, Area, Campaign, Chapter, CompatibilityVersion, EtudeFacts, EtudeSavedStates, FileName (+12 more)

### Community 25 - "src/Metadata/companion.py"
Cohesion: 0.19
Nodes (11): camelia_recruitment(), catalog(), dossier(), guides(), normalize(), render(), romance_meta(), roster() (+3 more)

### Community 26 - "00. Среда разработки"
Cohesion: 0.18
Nodes (19): 00. Среда разработки, 01. Связь с WotR, 06. Собственные модели и иконки, 00.1.1 · Инвентаризация игр, 00.1.2 · Инструменты разработки, 00.2.1 · Жетон из Sculta в Blender, 00.2.2 · Проверка геометрии в двух Unity, 00.3.1 · Инвентаризация локальных артефактов (+11 more)

### Community 27 - "07. Поддержка Kingmaker"
Cohesion: 0.20
Nodes (19): 07. Поддержка Kingmaker, 08. Конструктор тестовых сценариев, 10. Автоматические проверки боевых механик, 07.1.1 · Карта различий Kingmaker, 07.1.2 · Отдельный адаптер Kingmaker, 07.2.1 · Независимые сохранения Kingmaker, 07.2.2 · Переключение между играми, 08.1.1 · Версия рецепта и два примера (+11 more)

### Community 28 - "19. Диалоги, квесты и отношения"
Cohesion: 0.20
Nodes (18): 19. Диалоги, квесты и отношения, 20. Контрольные точки и проверка маршрутов, 22. Совместимость сохранений между версиями мода, 19.1.1 · Описание диалогов и сборка блюпринтов, 19.1.2 · Визуальный редактор диалоговых веток, 19.2.1 · Личный квест с несколькими исходами, 19.2.2 · Реакции в чужом диалоге и на отдыхе, 19.2.3 · Роман, доверие и конфликт отношений (+10 more)

### Community 31 - "src/Story/RecipeValidator.cs"
Cohesion: 0.11
Nodes (18): RecipeStep, dependsOn, description, guid, id, kind, value, StoryRecipe (+10 more)

### Community 32 - "checks/DiscoveryCheck.py"
Cohesion: 0.21
Nodes (10): compare(), session(), call(), rpc(), call(), cli(), receive(), send() (+2 more)

### Community 33 - "src/Metadata/api.py"
Cohesion: 0.21
Nodes (7): build(), read_dll(), search(), add(), source_type(), compare(), copy_path()

### Community 34 - "src/Story/ConditionModels.cs"
Cohesion: 0.19
Nodes (10): ExampleState, answerAvailable, etudes, flags, label, objectives, quests, selectedAnswers (+2 more)

### Community 35 - "src/Wire.cs"
Cohesion: 0.13
Nodes (13): PartyProbe, EquipmentSlot, guid, occupied, slot, PartyMember, equipment, guid (+5 more)

### Community 36 - "src/Story/ConditionModels.cs"
Cohesion: 0.12
Nodes (17): BranchMap, alternativeGroups, ancestry, answerGuid, answerName, answerPath, availableExample, blockedExample (+9 more)

### Community 37 - "src/Story/SaveComparer.cs"
Cohesion: 0.12
Nodes (17): SaveComparisonReport, diffs, equal, etudeCountA, etudeCountB, excludedVolatileFields, fileA, fileB (+9 more)

### Community 38 - "src/Metadata/modcheck.py"
Cohesion: 0.28
Nodes (12): check(), check_api(), issue(), check_objects(), exists(), target(), translation(), walk() (+4 more)

### Community 39 - "checks/SaveStory.cjs"
Cohesion: 0.17
Nodes (9): assert, file(), fs, main(), path, root, fs, path (+1 more)

### Community 42 - "15. Управление персонажем и камерой"
Cohesion: 0.25
Nodes (15): 15. Управление персонажем и камерой, 17. Объекты в существующих областях, 21. Отдельные игровые области, 15.1.1 · Режимы управления и защита от повторов, 15.1.2 · Подход к NPC и взаимодействие, 15.1.3 · Прохождение разговора по доступным ответам, 15.2.1 · Камера и повторяемые снимки, 15.2.2 · Переход между областями и отдых (+7 more)

### Community 43 - "src/Metadata/blueprints.py"
Cohesion: 0.23
Nodes (12): build(), decode(), files(), linked(), neighbors(), objects(), query(), references() (+4 more)

### Community 44 - "src/Story/SaveRanker.cs"
Cohesion: 0.14
Nodes (14): RankedSaveCandidate, area, campaign, chapter, diffs, exactMatch, file, gameSaveTime (+6 more)

### Community 45 - "checks/token_asset_gen.py"
Cohesion: 0.19
Nodes (4): add_light(), dist_to_seg(), render_view(), checks/token.sculta (reference only)

### Community 46 - "checks/IndexSurvey.py"
Cohesion: 0.23
Nodes (5): check_missing(), graph_shape(), sources(), sqlite_shape(), survey()

### Community 47 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): EtudeInfo, activationConditions, conflictingGroups, cycleDetected, guid, linkedAreaPartGuid, linkedAreaPartName, linkedAreaPartPath (+5 more)

### Community 48 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): ParentStep, alignmentRequirement, cycleDetected, guid, mythicRequirement, name, nodeConditions, path (+5 more)

### Community 49 - "src/Story/SaveRanker.cs"
Cohesion: 0.15
Nodes (13): BranchTargetSpec, alternativeGroups, campaign, irreversiblePoints, requiredConditions, schemaVersion, targetAnswerGuid, unknownConditions (+5 more)

### Community 53 - "src/Metadata/progress.js"
Cohesion: 0.40
Nodes (10): groupsByKind, hasSave(), recorded(), recordProgress(), refreshProgress(), stepState(), summaryProgress(), valueText() (+2 more)

### Community 54 - "src/Mcp/DetachedProcess.cs"
Cohesion: 0.38
Nodes (3): DetachedProcess, PROCESS_INFORMATION, STARTUPINFO

### Community 58 - "src/Metadata/save_panel.js"
Cohesion: 0.25
Nodes (6): clearSave, commitSave(), drawSave(), message, panel, pick

### Community 60 - "src/Story/ConditionModels.cs"
Cohesion: 0.25
Nodes (8): LocationTriggerInfo, linkedAreaPartGuid, linkedAreaPartName, sourceGuid, sourceName, sourcePath, sourceType, triggerKind

### Community 61 - "src/Story/SaveRanker.cs"
Cohesion: 0.25
Nodes (8): RankReport, campaign, candidates, excluded, reason, scannedCount, status, targetAnswerGuid

### Community 62 - "checks/RecruitmentCheck.py"
Cohesion: 0.48
Nodes (3): one(), require(), snapshot()

### Community 63 - "src/Story/SaveRanker.cs"
Cohesion: 0.29
Nodes (7): ConditionDiff, actual, expected, kind, not, targetGuid, targetName

### Community 65 - "src/Story/SaveRanker.cs"
Cohesion: 0.33
Nodes (6): ExcludedSaveInfo, file, name, reason, reasonCode, sha256

### Community 66 - "16. Лаборатория 3D-моделей"
Cohesion: 0.70
Nodes (5): 16. Лаборатория 3D-моделей, 16.1.1 · Проверка модели и материалов SingingBlade, 16.1.2 · Иерархия префаба и точек крепления, 16.2.1 · Меч в руках и в движении, 16.2.2 · Сравнение визуальных сборок

### Community 68 - "src/Story/SaveRanker.cs"
Cohesion: 0.50
Nodes (4): EvalOutcome, Mismatched, Satisfied, Unknown

## Knowledge Gaps
- **394 isolated node(s):** `name`, `branches`, `branches`, `contents`, `runs-on` (+389 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 635 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **27 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Журнал проверок` connect `04. Интерфейс агента` to `02. Изоляция и загрузка`, `03. Автономный тест мода`, `src/Mcp/ToolkitEngine.cs`, `11. Доступ агентов к игровой базе`, `09. Интерактивный браузер блюпринтов`, `src/Token/Entry.cs`, `checks/ApiCheck.py`, `src/Metadata/refresh.py`, `checks/Graph.py`, `src/Bridge/Bridge.csproj`, `00. Среда разработки`, `07. Поддержка Kingmaker`, `19. Диалоги, квесты и отношения`, `checks/DiscoveryCheck.py`, `src/Metadata/api.py`, `src/Metadata/modcheck.py`, `checks/SaveStory.cjs`, `checks/TokenCheck.cs`, `15. Управление персонажем и камерой`, `src/Metadata/blueprints.py`, `checks/token_asset_gen.py`, `checks/IndexSurvey.py`, `checks/RecipeTests.ps1`, `src/Bridge/Info.json`, `checks/RecruitmentCheck.py`?**
  _High betweenness centrality (0.036) - this node is a cross-community bridge._
- **What connects `name`, `branches`, `branches` to the rest of the system?**
  _394 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `src/Mcp/ToolkitEngine.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.05270288578783363 - nodes in this community are weakly interconnected._
- **Why does `07.1.2 · Отдельный адаптер Kingmaker` connect `07. Поддержка Kingmaker` to `02. Изоляция и загрузка`, `src/Mcp/ToolkitEngine.cs`, `04. Интерфейс агента`, `src/Bridge/Bridge.csproj`, `src/Bridge/Info.json`?**
  _High betweenness centrality (0.020) - this node is a cross-community bridge._
- **Should `02. Изоляция и загрузка` be split into smaller, more focused modules?**
  _Cohesion score 0.05 - nodes in this community are weakly interconnected._
- **Why does `Kingmaker · границы адаптера` connect `02. Изоляция и загрузка` to `03. Автономный тест мода`, `07. Поддержка Kingmaker`, `04. Интерфейс агента`?**
  _High betweenness centrality (0.018) - this node is a cross-community bridge._
- **Should `03. Автономный тест мода` be split into smaller, more focused modules?**
  _Cohesion score 0.059076682316118935 - nodes in this community are weakly interconnected._
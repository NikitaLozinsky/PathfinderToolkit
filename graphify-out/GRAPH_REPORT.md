# Graph Report - PathfinderToolkit  (2026-12-24)

## Навигация по проекту

Откройте [граф проекта](graph.html), найдите номер задачи через поиск и выберите узел для просмотра связей. В [диаграммах по этапам](DEPENDENCIES.md) стрелки ведут от карточки к необходимым условиям. В JSON это рёбра `depends_on`.

[Сводка](../tasks/README.md) · [Дорожная карта](../ROADMAP.md) · [Код Bridge](../src/Bridge/Entry.cs) · [Клиент](../src/Client/Program.cs)

Состояние карточек и зависимости читаются из Markdown. Структура кода получена из AST Graphify. Архитектурные соответствия между этапами и реализацией помечены INFERRED. Файл checks/token.sculta представлен только ссылкой из Model.ps1. Для обновления запустите `./checks/Graph.ps1` в корне проекта после проверки статусов.

## Corpus Check
- 404 files · ~203,103 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 6 file(s) not represented in the graph (top: (none) 4, .props 1, .pyw 1)

## Summary
- 1932 nodes · 4824 edges · 100 communities (72 shown, 28 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 272 edges (avg confidence: 0.76)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- 02. Изоляция и загрузка
- checks/fixtures/TestCompanionV2/Entry.cs
- src/Wire.cs
- 11. Доступ агентов к игровой базе
- src/Mcp/ToolkitEngine.cs
- src/Bridge/CameraControl.cs
- 04. Интерфейс агента
- checks/BlueprintAcceptance.py
- src/Mcp/SceneSnapshot.cs
- src/Bridge/AssetProbe.cs
- 03. Автономный тест мода
- 14. Наблюдение за объектами WotR
- src/Mcp/SceneSnapshot.cs
- src/TestCompanion/TestCompanion.csproj
- recipes/request.schema.json
- src/Wire.cs
- 07. Поддержка Kingmaker
- src/Story/BlueprintIndex.cs
- src/Metadata/refresh.py
- src/Metadata/blueprint_diff.py
- checks/ViewerTests.cjs
- 13. Рецепты и диагностика модов
- src/Story/RecipeValidator.cs
- 05. Генератор сюжетных сохранений
- src/Mcp/RecipeCatalog.cs
- src/Story/SaveRanker.cs
- checks/CompanionChoice.ps1
- src/Bridge/SaveProfile.cs
- src/Bridge/Bridge.csproj
- src/Mcp/Mcp.csproj
- src/Metadata/blueprints.py
- src/Story/RecipeValidator.cs
- recipes/recipe.schema.json
- src/Story/SaveRanker.cs
- checks/BlueprintDiffTests.py
- checks/DiscoveryCheck.py
- src/Metadata/companion.py
- .github/workflows/offline.yml
- src/Story/ConditionModels.cs
- src/Story/SaveRanker.cs
- src/Mcp/McpServer.cs
- checks/BlueprintIdTests.ps1
- checks/RecruitmentCheck.py
- checks/IndexSurvey.py
- src/Mcp/Models.cs
- src/Mcp/SceneSnapshot.cs
- src/Story/ConditionModels.cs
- src/Bridge/Entry.cs
- src/Wire.cs
- src/Story/BranchTracer.cs
- src/Story/ConditionModels.cs
- src/Story/SaveComparer.cs
- src/Wire.cs
- 06. Собственные модели и иконки
- checks/Graph.py
- checks/ModCheckTests.py
- src/Bridge/BlueprintProbe.cs
- src/Metadata/modcheck.py
- src/Story/SaveRanker.cs
- 00. Среда разработки
- src/Story/ConditionModels.cs
- src/Story/ConditionModels.cs
- checks/BlueprintBenchmark.py
- src/Kingmaker/Kingmaker.csproj
- src/Story/Story.csproj
- src/Metadata/progress.js
- src/Bridge/BlueprintProbe.cs
- src/Wire.cs
- src/Story/SaveRanker.cs
- src/Mcp/SceneSnapshot.cs
- src/Mcp/ToolkitEngine.cs
- src/Metadata/save_panel.js
- src/Metadata/checkpoints.py
- checks/BlueprintIndexTests.py
- src/Mcp/DetachedProcess.cs
- src/Story/ConditionModels.cs
- src/Metadata/viewer.py
- checks/CheckpointTests.py
- src/Metadata/Metadata.csproj
- src/Bridge/BlueprintProbe.cs
- src/Wire.cs
- checks/SceneSnapshotLive.ps1
- checks/unity/PfKitAssetBuild.cs
- src/Bridge/BlueprintProbe.cs
- checks/TravelCheck.ps1

## God Nodes (most connected - your core abstractions)
1. `Журнал проверок` - 186 edges
2. `Wire` - 92 edges
3. `Дорожная карта` - 86 edges
4. `Pathfinder Toolkit · Память проекта` - 79 edges
5. `Статусы задач Pathfinder Toolkit` - 60 edges
6. `ToolkitErrorException` - 48 edges
7. `23. Лаборатория классов и геймдизайна` - 44 edges
8. `SceneSnapshot` - 41 edges
9. `ToolkitEngine` - 36 edges
10. `Локальный MCP-интерфейс PathfinderToolkit` - 36 edges

## Surprising Connections (you probably didn't know these)
- `Журнал проверок` --links--> `00.3.1 · Инвентаризация локальных артефактов`  [EXTRACTED]
  docs/LOG.md → tasks/00.3.1.md
- `00. Среда разработки` --related_to--> `Рабочее окружение`  [INFERRED]
  stages/00-environment.md → docs/TOOLS.md
- `01. Связь с WotR` --related_to--> `WotR · протокол наблюдения v1`  [INFERRED]
  stages/01-bridge.md → docs/BRIDGE.md
- `02. Изоляция и загрузка` --related_to--> `WotR · изолированная загрузка`  [INFERRED]
  stages/02-saves.md → docs/SAVES.md
- `06. Собственные модели и иконки` --related_to--> `Рабочее окружение`  [INFERRED]
  stages/06-assets.md → docs/TOOLS.md

## Import Cycles
- None detected.

## Communities (100 total, 28 thin omitted)

### Community 0 - "02. Изоляция и загрузка"
Cohesion: 0.06
Nodes (46): Send-Bridge(), Wait-BridgeState(), Invoke-BridgeSmoke(), Read-BridgeStatus(), Wait-BridgeMenu(), Get-HeroPosition(), Invoke-Action(), Invoke-Drive() (+38 more)

### Community 1 - "checks/fixtures/TestCompanionV2/Entry.cs"
Cohesion: 0.06
Nodes (6): Entry, JoinParty, Entry, JoinParty, Entry, TokenVisualComponent

### Community 2 - "src/Wire.cs"
Cohesion: 0.03
Nodes (64): Wire, adapter, answerLists, answers, area, arg, assetBounds, assetDetail (+56 more)

### Community 3 - "11. Доступ агентов к игровой базе"
Cohesion: 0.08
Nodes (60): 11. Доступ агентов к игровой базе, 12. Механики, персонажи и ресурсы, 23. Лаборатория классов и геймдизайна, 11.1.1 · Карта локальных индексов обеих игр, 11.2.1 · Единый поиск по локальным источникам, 11.2.2 · Поиск через действующий MCP Toolkit, 11.2.3 · Обнаружение базы из проектов модов, 11.3.1 · Обновление индексов после смены версии (+52 more)

### Community 4 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.13
Nodes (10): RunStore, RunStoreDocument, runs, schema, PathGuard, ToolkitErrorException, Code, Details (+2 more)

### Community 5 - "src/Bridge/CameraControl.cs"
Cohesion: 0.08
Nodes (5): Control, View, ActionState, StoryProbe, RestObserver

### Community 6 - "04. Интерфейс агента"
Cohesion: 0.12
Nodes (31): Send-Rpc(), Test-McpEntry(), Pathfinder Toolkit, Pathfinder Toolkit · Память проекта, WotR · протокол наблюдения v1, Как вести задачи, Досье спутника, Эталон спутника 22.1.1 (+23 more)

### Community 7 - "checks/BlueprintAcceptance.py"
Cohesion: 0.08
Nodes (6): main(), compare(), rpc(), audit(), page(), write()

### Community 8 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.17
Nodes (7): SceneSnapshot, BridgeSessionInfo, Hash, Key, Pid, SaveId, StartTicks

### Community 9 - "src/Bridge/AssetProbe.cs"
Cohesion: 0.13
Nodes (3): TokenCheck, PfKitEval, AssetProbe

### Community 10 - "03. Автономный тест мода"
Cohesion: 0.12
Nodes (19): Invoke-McpTool(), Send-Mcp(), Assert-TokenCount(), Invoke-TokenAction(), Read-Token(), Test-TokenPhase(), Complete-Scenario(), Export-TokenPackage() (+11 more)

### Community 11 - "14. Наблюдение за объектами WotR"
Cohesion: 0.14
Nodes (34): Дорожная карта, 14. Наблюдение за объектами WotR, 15. Управление персонажем и камерой, 16. Лаборатория 3D-моделей, 17. Объекты в существующих областях, 18. Независимый спутник WotR, 21. Отдельные игровые области, 14.1.1 · Снимок объектов активной области (+26 more)

### Community 12 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.06
Nodes (34): SavedArea, bridgeSnapshot, issue, items, skipped, total, SavedUnit, active (+26 more)

### Community 13 - "src/TestCompanion/TestCompanion.csproj"
Cohesion: 0.11
Nodes (4): PathfinderToken, PathfinderTestCompanion, net48, Microsoft.NET.Sdk

### Community 14 - "recipes/request.schema.json"
Cohesion: 0.06
Nodes (31): additionalProperties, oneOf, const, properties, recipeId, revision, saveId, timeoutSeconds (+23 more)

### Community 15 - "src/Wire.cs"
Cohesion: 0.07
Nodes (21): AreaProbe, TokenProbe, Enabled, AreaPage, frame, issue, items, next (+13 more)

### Community 16 - "07. Поддержка Kingmaker"
Cohesion: 0.10
Nodes (20): Проверки состояния WotR, 07. Поддержка Kingmaker, 08. Конструктор тестовых сценариев, 10. Автоматические проверки боевых механик, 07.1.1 · Карта различий Kingmaker, 07.1.2 · Отдельный адаптер Kingmaker, 07.2.1 · Независимые сохранения Kingmaker, 07.2.2 · Переключение между играми (+12 more)

### Community 17 - "src/Story/BlueprintIndex.cs"
Cohesion: 0.11
Nodes (14): BlueprintEntry, FullPath, Guid, Name, RelativePath, TypeName, BlueprintIndex, CacheDoc (+6 more)

### Community 18 - "src/Metadata/refresh.py"
Cohesion: 0.16
Nodes (21): build(), database(), managed(), read_dll(), search(), add(), inputs(), lookup() (+13 more)

### Community 19 - "src/Metadata/blueprint_diff.py"
Cohesion: 0.13
Nodes (19): add_light(), dist_to_seg(), render_view(), _build_provenance(), compare_snapshot(), _diff_components(), comp_key(), match_unmatched() (+11 more)

### Community 20 - "checks/ViewerTests.cjs"
Cohesion: 0.09
Nodes (15): assert, file(), fs, main(), path, root, assert, {chromium} (+7 more)

### Community 21 - "13. Рецепты и диагностика модов"
Cohesion: 0.15
Nodes (27): 13. Рецепты и диагностика модов, 19. Диалоги, квесты и отношения, 20. Контрольные точки и проверка маршрутов, 22. Совместимость сохранений между версиями мода, 11.1.3 · Индекс сигнатур игрового API, 13.1.3 · Реестр идентификаторов проекта, 13.1.4 · Связи исходников мода с игровыми объектами, 13.2.1 · Статическая проверка мода и блюпринтов (+19 more)

### Community 22 - "src/Story/RecipeValidator.cs"
Cohesion: 0.08
Nodes (26): ExpectedChange, guid, kind, state, value, RecipeBaseSave, file, saveId (+18 more)

### Community 23 - "05. Генератор сюжетных сохранений"
Cohesion: 0.16
Nodes (18): Compare-StoryCopies(), Форматы блюпринтов WotR и Kingmaker, Генератор сюжетных сохранений · Полный контур (05.1–05.2), 05. Генератор сюжетных сохранений, 09. Интерактивный браузер блюпринтов, 05.1.1 · Условия одной сцены компаньона, 05.1.2 · Ближайшее сохранение до развилки, 05.1.3 · Проверяемый рецепт прохождения (+10 more)

### Community 24 - "src/Mcp/RecipeCatalog.cs"
Cohesion: 0.19
Nodes (5): Recipe, RecipeCatalog, RecipePlan, verifyAtRuntime, RecipeStep

### Community 25 - "src/Story/SaveRanker.cs"
Cohesion: 0.11
Nodes (18): BranchTargetSpec, alternativeGroups, campaign, irreversiblePoints, requiredConditions, schemaVersion, targetAnswerGuid, unknownConditions (+10 more)

### Community 26 - "checks/CompanionChoice.ps1"
Cohesion: 0.17
Nodes (14): Read-Units(), Test-AreaUnits(), Assert-CompanionLog(), Read-MeetingDialog(), Test-CompanionChoice(), Test-CompanionRoster(), Invoke-RecipeSteps(), Test-RecipeDeadline() (+6 more)

### Community 27 - "src/Bridge/SaveProfile.cs"
Cohesion: 0.11
Nodes (3): SaveProfile, InputPath, SaveProfile

### Community 28 - "src/Bridge/Bridge.csproj"
Cohesion: 0.15
Nodes (5): PathfinderToolkit, net48, Microsoft.NET.Sdk, net8.0-windows, Microsoft.NET.Sdk

### Community 29 - "src/Mcp/Mcp.csproj"
Cohesion: 0.21
Nodes (3): PathfinderToolkit.Mcp, net8.0-windows, Microsoft.NET.Sdk

### Community 30 - "src/Metadata/blueprints.py"
Cohesion: 0.19
Nodes (18): _load_dump_entry(), build(), decode(), files(), linked(), neighbors(), objects(), query() (+10 more)

### Community 31 - "src/Story/RecipeValidator.cs"
Cohesion: 0.15
Nodes (15): RecipeIssue, code, guid, message, stepId, RecipeValidationResult, baseCopyUnchanged, baseSaveSha256After (+7 more)

### Community 32 - "recipes/recipe.schema.json"
Cohesion: 0.10
Nodes (20): const, additionalProperties, not, pattern, type, oneOf, const, properties (+12 more)

### Community 33 - "src/Story/SaveRanker.cs"
Cohesion: 0.10
Nodes (21): ConditionDiff, actual, expected, kind, not, targetGuid, targetName, RankedSaveCandidate (+13 more)

### Community 34 - "checks/BlueprintDiffTests.py"
Cohesion: 0.18
Nodes (9): check(), inspect(), mesh(), BladeTests, main(), make_agate_dump(), make_runtime_agate_data(), make_test_index() (+1 more)

### Community 35 - "checks/DiscoveryCheck.py"
Cohesion: 0.15
Nodes (11): compare(), session(), call(), rpc(), state(), call(), cli(), receive() (+3 more)

### Community 36 - "src/Metadata/companion.py"
Cohesion: 0.18
Nodes (12): camelia_recruitment(), catalog(), dossier(), guides(), normalize(), render(), romance_meta(), roster() (+4 more)

### Community 37 - ".github/workflows/offline.yml"
Cohesion: 0.10
Nodes (19): jobs, offline, name, runs-on, steps, timeout-minutes, on, pull_request (+11 more)

### Community 38 - "src/Story/ConditionModels.cs"
Cohesion: 0.10
Nodes (20): ConditionNode, children, currentDialog, etudeStates, exceptSpecifiedValues, flagValues, kind, maxValue (+12 more)

### Community 39 - "src/Story/SaveRanker.cs"
Cohesion: 0.10
Nodes (20): SaveSnapshot, Area, Campaign, Chapter, CompatibilityVersion, EtudeFacts, EtudeSavedStates, FileName (+12 more)

### Community 41 - "checks/BlueprintIdTests.ps1"
Cohesion: 0.15
Nodes (3): Реестр идентификаторов модификации, net48, Microsoft.NET.Sdk

### Community 42 - "checks/RecruitmentCheck.py"
Cohesion: 0.20
Nodes (9): one(), require(), snapshot(), source_type(), collect(), diagnose(), events(), compare() (+1 more)

### Community 43 - "checks/IndexSurvey.py"
Cohesion: 0.16
Nodes (8): check_missing(), graph_shape(), sources(), sqlite_shape(), survey(), main(), manifest(), references()

### Community 44 - "src/Mcp/Models.cs"
Cohesion: 0.11
Nodes (17): RunRecord, cancelRequestedUtc, createdUtc, directory, error, maxAttempts, negative, owner (+9 more)

### Community 45 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.11
Nodes (18): SavedEquipmentSlot, guid, occupied, slot, SavedParty, count, heroId, issues (+10 more)

### Community 47 - "src/Story/ConditionModels.cs"
Cohesion: 0.19
Nodes (10): ExampleState, answerAvailable, etudes, flags, label, objectives, quests, selectedAnswers (+2 more)

### Community 49 - "src/Wire.cs"
Cohesion: 0.13
Nodes (13): PartyProbe, EquipmentSlot, guid, occupied, slot, PartyMember, equipment, guid (+5 more)

### Community 51 - "src/Story/ConditionModels.cs"
Cohesion: 0.12
Nodes (17): BranchMap, alternativeGroups, ancestry, answerGuid, answerName, answerPath, availableExample, blockedExample (+9 more)

### Community 52 - "src/Story/SaveComparer.cs"
Cohesion: 0.12
Nodes (17): SaveComparisonReport, diffs, equal, etudeCountA, etudeCountB, excludedVolatileFields, fileA, fileB (+9 more)

### Community 53 - "src/Wire.cs"
Cohesion: 0.12
Nodes (17): BlueprintSnapshot, assembly, components, dataJson, evidence, found, guid, inPack (+9 more)

### Community 54 - "06. Собственные модели и иконки"
Cohesion: 0.23
Nodes (9): 00.3.1 · Локальные артефакты на 22.12.2026, Ресурсы, модели и иконки WotR · Этап 06, 06. Собственные модели и иконки, 06.1.1 · Выбор Unity для игровых ресурсов, 06.1.2 · Жетон с материалом и иконкой, 06.1.3 · Связь префаба с предметом, 06.2.1 · Визуальная проверка в WotR, 06.2.2 · Ресурсы после перезапуска и удаления (+1 more)

### Community 55 - "checks/Graph.py"
Cohesion: 0.15
Nodes (3): build(), main(), write_dependencies()

### Community 57 - "src/Bridge/BlueprintProbe.cs"
Cohesion: 0.20
Nodes (4): SafeSharedStringConverter, CanRead, SafeUnityObjectConverter, CanRead

### Community 58 - "src/Metadata/modcheck.py"
Cohesion: 0.25
Nodes (11): check(), check_api(), check_objects(), exists(), target(), translation(), walk(), main() (+3 more)

### Community 59 - "src/Story/SaveRanker.cs"
Cohesion: 0.14
Nodes (14): ExcludedSaveInfo, file, name, reason, reasonCode, sha256, RankReport, campaign (+6 more)

### Community 60 - "00. Среда разработки"
Cohesion: 0.26
Nodes (13): 00. Среда разработки, 01. Связь с WotR, 00.1.1 · Инвентаризация игр, 00.1.2 · Инструменты разработки, 00.2.1 · Жетон из Sculta в Blender, 00.2.2 · Проверка геометрии в двух Unity, 00.3.1 · Инвентаризация локальных артефактов, 01.1.1 · Когда меню действительно готово (+5 more)

### Community 63 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): EtudeInfo, activationConditions, conflictingGroups, cycleDetected, guid, linkedAreaPartGuid, linkedAreaPartName, linkedAreaPartPath (+5 more)

### Community 64 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): ParentStep, alignmentRequirement, cycleDetected, guid, mythicRequirement, name, nodeConditions, path (+5 more)

### Community 65 - "checks/BlueprintBenchmark.py"
Cohesion: 0.26
Nodes (3): measure(), peak_memory(), main()

### Community 67 - "src/Story/Story.csproj"
Cohesion: 0.24
Nodes (4): PathfinderToolkit.Story, StoryJson, net8.0-windows, Microsoft.NET.Sdk

### Community 68 - "src/Metadata/progress.js"
Cohesion: 0.40
Nodes (10): groupsByKind, hasSave(), recorded(), recordProgress(), refreshProgress(), stepState(), summaryProgress(), valueText() (+2 more)

### Community 70 - "src/Wire.cs"
Cohesion: 0.20
Nodes (10): BlueprintComponentInfo, assembly, disabled, index, modId, modVersion, name, type (+2 more)

### Community 72 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.22
Nodes (9): FreshnessState, activeSession, areaMatches, currentFrame, currentState, processAlive, sameSession, stale (+1 more)

### Community 73 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.22
Nodes (9): ToolError, code, details, message, ToolResult, data, error, ok (+1 more)

### Community 74 - "src/Metadata/save_panel.js"
Cohesion: 0.25
Nodes (6): clearSave, commitSave(), drawSave(), message, panel, pick

### Community 75 - "src/Metadata/checkpoints.py"
Cohesion: 0.43
Nodes (5): list_checkpoints(), load_catalog(), main(), rank_checkpoint(), _summarize_gaps()

### Community 77 - "src/Mcp/DetachedProcess.cs"
Cohesion: 0.57
Nodes (3): DetachedProcess, PROCESS_INFORMATION, STARTUPINFO

### Community 78 - "src/Story/ConditionModels.cs"
Cohesion: 0.25
Nodes (8): LocationTriggerInfo, linkedAreaPartGuid, linkedAreaPartName, sourceGuid, sourceName, sourcePath, sourceType, triggerKind

### Community 81 - "src/Metadata/Metadata.csproj"
Cohesion: 0.29
Nodes (3): net8.0, dnlib (3.1.0), Microsoft.NET.Sdk

### Community 83 - "src/Wire.cs"
Cohesion: 0.29
Nodes (7): BlueprintEvidence, assembly, detail, kind, modId, modVersion, typeName

### Community 84 - "checks/SceneSnapshotLive.ps1"
Cohesion: 0.47
Nodes (3): Invoke-DriveAction(), Invoke-McpTool(), Send-Mcp()

### Community 87 - "checks/TravelCheck.ps1"
Cohesion: 0.83
Nodes (3): Invoke-TravelCheck(), Test-Camp(), Test-Travel()

## Knowledge Gaps
- **494 isolated node(s):** `name`, `branches`, `branches`, `contents`, `runs-on` (+489 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 752 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **28 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Журнал проверок` connect `04. Интерфейс агента` to `02. Изоляция и загрузка`, `11. Доступ агентов к игровой базе`, `checks/BlueprintAcceptance.py`, `03. Автономный тест мода`, `14. Наблюдение за объектами WotR`, `src/TestCompanion/TestCompanion.csproj`, `07. Поддержка Kingmaker`, `src/Metadata/refresh.py`, `src/Metadata/blueprint_diff.py`, `checks/ViewerTests.cjs`, `13. Рецепты и диагностика модов`, `src/Story/RecipeValidator.cs`, `05. Генератор сюжетных сохранений`, `checks/CompanionChoice.ps1`, `src/Bridge/Bridge.csproj`, `src/Mcp/Mcp.csproj`, `src/Metadata/blueprints.py`, `checks/BlueprintDiffTests.py`, `checks/DiscoveryCheck.py`, `checks/BlueprintIdTests.ps1`, `checks/RecruitmentCheck.py`, `checks/IndexSurvey.py`, `checks/TokenCheck.cs`, `06. Собственные модели и иконки`, `src/Metadata/modcheck.py`, `00. Среда разработки`, `src/Bridge/Info.json`, `src/Story/Story.csproj`, `src/Metadata/checkpoints.py`, `checks/CheckpointTests.py`, `src/Metadata/Metadata.csproj`, `checks/SceneSnapshotLive.ps1`, `checks/TravelCheck.ps1`?**
  _High betweenness centrality (0.028) - this node is a cross-community bridge._
- **What connects `name`, `branches`, `branches` to the rest of the system?**
  _494 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `02. Изоляция и загрузка` be split into smaller, more focused modules?**
  _Cohesion score 0.05949367088607595 - nodes in this community are weakly interconnected._
- **Why does `Статусы задач Pathfinder Toolkit` connect `04. Интерфейс агента` to `02. Изоляция и загрузка`, `11. Доступ агентов к игровой базе`, `03. Автономный тест мода`, `14. Наблюдение за объектами WotR`, `07. Поддержка Kingmaker`, `13. Рецепты и диагностика модов`, `06. Собственные модели и иконки`, `05. Генератор сюжетных сохранений`, `00. Среда разработки`?**
  _High betweenness centrality (0.011) - this node is a cross-community bridge._
- **Should `checks/fixtures/TestCompanionV2/Entry.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.05669710806697108 - nodes in this community are weakly interconnected._
- **Should `src/Wire.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.030303030303030304 - nodes in this community are weakly interconnected._
- **Should `11. Доступ агентов к игровой базе` be split into smaller, more focused modules?**
  _Cohesion score 0.08135593220338982 - nodes in this community are weakly interconnected._
# Graph Report - PathfinderToolkit  (2026-12-22)

## Навигация по проекту

Откройте [граф проекта](graph.html), найдите номер задачи через поиск и выберите узел для просмотра связей. В [диаграммах по этапам](DEPENDENCIES.md) стрелки ведут от карточки к необходимым условиям. В JSON это рёбра `depends_on`.

[Сводка](../tasks/README.md) · [Дорожная карта](../ROADMAP.md) · [Код Bridge](../src/Bridge/Entry.cs) · [Клиент](../src/Client/Program.cs)

Состояние карточек и зависимости читаются из Markdown. Структура кода получена из AST Graphify. Архитектурные соответствия между этапами и реализацией помечены INFERRED. Файл checks/token.sculta представлен только ссылкой из Model.ps1. Для обновления запустите `./checks/Graph.ps1` в корне проекта после проверки статусов.

## Corpus Check
- 347 files · ~170,378 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 6 file(s) not represented in the graph (top: (none) 4, .props 1, .pyw 1)

## Summary
- 1620 nodes · 3952 edges · 100 communities (70 shown, 30 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 255 edges (avg confidence: 0.76)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- src/Wire.cs
- 04. Интерфейс агента
- src/TestCompanion/Entry.cs
- src/Bridge/CameraControl.cs
- checks/Saves.ps1
- checks/Graph.py
- src/Metadata/refresh.py
- recipes/request.schema.json
- checks/CompanionAudit.py
- src/Bridge/AssetProbe.cs
- src/Metadata/blueprints.py
- src/TestCompanion/TestCompanion.csproj
- checks/DiscoveryCheck.py
- checks/ViewerTests.cjs
- src/Mcp/RecipeCatalog.cs
- src/Bridge/SaveProfile.cs
- src/Story/BlueprintIndex.cs
- src/Mcp/ToolkitEngine.cs
- checks/CompanionChoice.ps1
- checks/TokenReport.ps1
- src/Wire.cs
- src/Story/RecipeValidator.cs
- 02. Изоляция и загрузка
- src/Mcp/Mcp.csproj
- recipes/recipe.schema.json
- src/Mcp/ToolkitEngine.cs
- 06. Собственные модели и иконки
- .github/workflows/offline.yml
- src/Kingmaker/Kingmaker.csproj
- src/Story/ConditionModels.cs
- src/Story/SaveRanker.cs
- checks/BlueprintIdTests.ps1
- src/Metadata/companion.py
- src/Bridge/Bridge.csproj
- 07. Поддержка Kingmaker
- 12. Механики, персонажи и ресурсы
- src/Story/BranchTracer.cs
- src/Bridge/Entry.cs
- src/Mcp/Models.cs
- checks/StoryRun.ps1
- src/Story/ConditionModels.cs
- src/Wire.cs
- src/Story/ConditionModels.cs
- src/Story/SaveComparer.cs
- 11. Доступ агентов к игровой базе
- src/Client/Client.csproj
- src/Metadata/modcheck.py
- checks/ModCheckTests.py
- 15. Управление персонажем и камерой
- src/Mcp/Models.cs
- src/Story/RecipeValidator.cs
- src/Story/SaveRanker.cs
- src/Mcp/McpServer.cs
- checks/IndexSurvey.py
- 00. Среда разработки
- src/Mcp/PathGuard.cs
- src/Story/ConditionModels.cs
- src/Story/ConditionModels.cs
- src/Story/SaveRanker.cs
- checks/RecipeTests.ps1
- src/Story/Story.csproj
- checks/token_asset_gen.py
- checks/unity/PfKitAssetBuild.cs
- src/Metadata/progress.js
- src/Mcp/DetachedProcess.cs
- 14. Наблюдение за объектами WotR
- 20. Контрольные точки и проверка маршрутов
- src/Story/SaveRanker.cs
- src/Story/SaveRanker.cs
- src/Mcp/ToolkitEngine.cs
- src/Metadata/save_panel.js
- checks/BlueprintIndexTests.py
- 18. Независимый спутник WotR
- src/Bridge/TokenProbe.cs
- src/Story/ConditionModels.cs
- src/Story/SaveRanker.cs
- src/Metadata/viewer.py
- src/Metadata/Metadata.csproj
- 19. Диалоги, квесты и отношения
- src/Story/RecipeValidator.cs
- src/Story/SaveRanker.cs
- checks/ControlCheck.ps1
- src/Story/SaveRanker.cs
- src/Mcp/GameControl.cs
- src/Story/RecipeValidator.cs
- checks/BridgeSmoke.ps1
- checks/TravelCheck.ps1
- src/Story/SaveRanker.cs
- HANDOFF.md

## God Nodes (most connected - your core abstractions)
1. `Журнал проверок` - 148 edges
2. `Wire` - 89 edges
3. `Дорожная карта` - 84 edges
4. `Pathfinder Toolkit · Память проекта` - 66 edges
5. `Статусы задач Pathfinder Toolkit` - 58 edges
6. `ToolkitEngine` - 36 edges
7. `Локальный MCP-интерфейс PathfinderToolkit` - 34 edges
8. `Control` - 33 edges
9. `ToolkitErrorException` - 33 edges
10. `ConditionNode` - 33 edges

## Surprising Connections (you probably didn't know these)
- `Invoke-TestBuild()` --calls--> `dotnet`  [INFERRED]
  checks/BlueprintIdTests.ps1 → .mcp.json
- `Invoke-RecipePreview()` --calls--> `dotnet`  [INFERRED]
  checks/RecipeTests.ps1 → .mcp.json
- `Invoke-Drive()` --calls--> `dotnet`  [INFERRED]
  checks/ControlCheck.ps1 → .mcp.json
- `Invoke-DialogCheck()` --calls--> `dotnet`  [INFERRED]
  checks/DialogCheck.ps1 → .mcp.json
- `Invoke-StageTool()` --calls--> `dotnet`  [INFERRED]
  checks/RecipeLive.ps1 → .mcp.json

## Import Cycles
- None detected.

## Communities (100 total, 30 thin omitted)

### Community 0 - "src/Wire.cs"
Cohesion: 0.03
Nodes (63): Wire, adapter, answerLists, answers, area, arg, assetBounds, assetDetail (+55 more)

### Community 1 - "04. Интерфейс агента"
Cohesion: 0.13
Nodes (45): Send-Rpc(), Test-McpEntry(), Pathfinder Toolkit, Pathfinder Toolkit · Память проекта, Дорожная карта, Форматы блюпринтов WotR и Kingmaker, WotR · протокол наблюдения v1, Как вести задачи (+37 more)

### Community 2 - "src/TestCompanion/Entry.cs"
Cohesion: 0.05
Nodes (4): Entry, JoinParty, Entry, TokenVisualComponent

### Community 3 - "src/Bridge/CameraControl.cs"
Cohesion: 0.08
Nodes (5): Control, View, ActionState, StoryProbe, RestObserver

### Community 4 - "checks/Saves.ps1"
Cohesion: 0.12
Nodes (24): Invoke-KmSession(), Send-Km(), Wait-Km(), Get-KmBaseline(), Import-KmSlot(), Move-KmSidecar(), New-KmProfile(), Read-KmSlot() (+16 more)

### Community 5 - "checks/Graph.py"
Cohesion: 0.09
Nodes (10): build(), main(), write_dependencies(), one(), require(), snapshot(), collect(), events() (+2 more)

### Community 6 - "src/Metadata/refresh.py"
Cohesion: 0.15
Nodes (24): build(), database(), managed(), read_dll(), search(), add(), source_type(), inputs() (+16 more)

### Community 7 - "recipes/request.schema.json"
Cohesion: 0.06
Nodes (31): additionalProperties, oneOf, const, properties, recipeId, revision, saveId, timeoutSeconds (+23 more)

### Community 10 - "src/Metadata/blueprints.py"
Cohesion: 0.13
Nodes (17): measure(), peak_memory(), build(), decode(), files(), linked(), neighbors(), objects() (+9 more)

### Community 11 - "src/TestCompanion/TestCompanion.csproj"
Cohesion: 0.10
Nodes (4): PathfinderToken, PathfinderTestCompanion, net48, Microsoft.NET.Sdk

### Community 12 - "checks/DiscoveryCheck.py"
Cohesion: 0.13
Nodes (14): main(), compare(), rpc(), compare(), session(), call(), rpc(), state() (+6 more)

### Community 13 - "checks/ViewerTests.cjs"
Cohesion: 0.09
Nodes (15): assert, file(), fs, main(), path, root, assert, {chromium} (+7 more)

### Community 14 - "src/Mcp/RecipeCatalog.cs"
Cohesion: 0.20
Nodes (5): Recipe, RecipeCatalog, RecipePlan, verifyAtRuntime, RecipeStep

### Community 15 - "src/Bridge/SaveProfile.cs"
Cohesion: 0.11
Nodes (3): SaveProfile, InputPath, SaveProfile

### Community 16 - "src/Story/BlueprintIndex.cs"
Cohesion: 0.13
Nodes (14): BlueprintEntry, FullPath, Guid, Name, RelativePath, TypeName, BlueprintIndex, CacheDoc (+6 more)

### Community 17 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.38
Nodes (3): ToolkitErrorException, Code, Details

### Community 18 - "checks/CompanionChoice.ps1"
Cohesion: 0.17
Nodes (18): Read-Units(), Test-AreaUnits(), Assert-CompanionLog(), Read-MeetingDialog(), Test-CompanionChoice(), Test-CompanionRoster(), Invoke-RecipeSteps(), Test-RecipeDeadline() (+10 more)

### Community 19 - "checks/TokenReport.ps1"
Cohesion: 0.15
Nodes (8): Invoke-McpTool(), Send-Mcp(), Complete-Scenario(), Export-TokenPackage(), Get-LogExceptions(), Get-SessionEvidence(), Test-NegativeCase(), Write-ScenarioReport()

### Community 20 - "src/Wire.cs"
Cohesion: 0.10
Nodes (19): AreaProbe, AreaPage, frame, issue, items, next, skipped, snapshot (+11 more)

### Community 21 - "src/Story/RecipeValidator.cs"
Cohesion: 0.15
Nodes (15): RecipeIssue, code, guid, message, stepId, RecipeValidationResult, baseCopyUnchanged, baseSaveSha256After (+7 more)

### Community 22 - "02. Изоляция и загрузка"
Cohesion: 0.18
Nodes (14): 02. Изоляция и загрузка, 03. Автономный тест мода, 02.1.1 · Границы тестового профиля, 02.1.2 · Запрет записи за пределами профиля, 02.1.3 · Каталог копий .zks, 02.2.1 · Загрузка выбранной копии, 02.2.2 · Запись и холодная загрузка, 02.2.3 · Сбой записи и возврат профиля (+6 more)

### Community 23 - "src/Mcp/Mcp.csproj"
Cohesion: 0.19
Nodes (3): PathfinderToolkit.Mcp, net8.0-windows, Microsoft.NET.Sdk

### Community 24 - "recipes/recipe.schema.json"
Cohesion: 0.10
Nodes (20): const, additionalProperties, not, pattern, type, oneOf, const, properties (+12 more)

### Community 26 - "06. Собственные модели и иконки"
Cohesion: 0.18
Nodes (10): 00.3.1 · Локальные артефакты на 22.12.2026, Ресурсы, модели и иконки WotR · Этап 06, Эталон спутника 22.1.1, 06. Собственные модели и иконки, 06.1.1 · Выбор Unity для игровых ресурсов, 06.1.2 · Жетон с материалом и иконкой, 06.1.3 · Связь префаба с предметом, 06.2.1 · Визуальная проверка в WotR (+2 more)

### Community 27 - ".github/workflows/offline.yml"
Cohesion: 0.10
Nodes (19): jobs, offline, name, runs-on, steps, timeout-minutes, on, pull_request (+11 more)

### Community 29 - "src/Story/ConditionModels.cs"
Cohesion: 0.10
Nodes (20): ConditionNode, children, currentDialog, etudeStates, exceptSpecifiedValues, flagValues, kind, maxValue (+12 more)

### Community 30 - "src/Story/SaveRanker.cs"
Cohesion: 0.10
Nodes (20): SaveSnapshot, Area, Campaign, Chapter, CompatibilityVersion, EtudeFacts, EtudeSavedStates, FileName (+12 more)

### Community 31 - "checks/BlueprintIdTests.ps1"
Cohesion: 0.15
Nodes (4): Invoke-TestBuild(), Реестр идентификаторов модификации, net48, Microsoft.NET.Sdk

### Community 33 - "src/Metadata/companion.py"
Cohesion: 0.19
Nodes (11): camelia_recruitment(), catalog(), dossier(), guides(), normalize(), render(), romance_meta(), roster() (+3 more)

### Community 34 - "src/Bridge/Bridge.csproj"
Cohesion: 0.18
Nodes (3): PathfinderToolkit, net48, Microsoft.NET.Sdk

### Community 35 - "07. Поддержка Kingmaker"
Cohesion: 0.20
Nodes (19): 07. Поддержка Kingmaker, 08. Конструктор тестовых сценариев, 10. Автоматические проверки боевых механик, 07.1.1 · Карта различий Kingmaker, 07.1.2 · Отдельный адаптер Kingmaker, 07.2.1 · Независимые сохранения Kingmaker, 07.2.2 · Переключение между играми, 08.1.1 · Версия рецепта и два примера (+11 more)

### Community 36 - "12. Механики, персонажи и ресурсы"
Cohesion: 0.20
Nodes (18): 12. Механики, персонажи и ресурсы, 11.2.1 · Единый поиск по локальным источникам, 11.2.2 · Поиск через действующий MCP Toolkit, 11.2.3 · Обнаружение базы из проектов модов, 12.1.1 · Способности, заклинания и эффекты, 12.1.2 · Прогрессии персонажей и требования, 12.1.3 · Предметы, оружие и зачарования, 12.1.4 · Противники и выбор действий ИИ (+10 more)

### Community 39 - "src/Mcp/Models.cs"
Cohesion: 0.11
Nodes (17): RunRecord, cancelRequestedUtc, createdUtc, directory, error, maxAttempts, negative, owner (+9 more)

### Community 40 - "checks/StoryRun.ps1"
Cohesion: 0.19
Nodes (9): Invoke-DialogCheck(), Compare-StoryCopies(), Invoke-StorySession(), Run-BreakRomanceBody(), Send-StoryCmd(), Wait-StoryState(), Assert-RejectedRecipe(), dotnet (+1 more)

### Community 41 - "src/Story/ConditionModels.cs"
Cohesion: 0.19
Nodes (10): ExampleState, answerAvailable, etudes, flags, label, objectives, quests, selectedAnswers (+2 more)

### Community 42 - "src/Wire.cs"
Cohesion: 0.13
Nodes (13): PartyProbe, EquipmentSlot, guid, occupied, slot, PartyMember, equipment, guid (+5 more)

### Community 43 - "src/Story/ConditionModels.cs"
Cohesion: 0.12
Nodes (17): BranchMap, alternativeGroups, ancestry, answerGuid, answerName, answerPath, availableExample, blockedExample (+9 more)

### Community 44 - "src/Story/SaveComparer.cs"
Cohesion: 0.12
Nodes (17): SaveComparisonReport, diffs, equal, etudeCountA, etudeCountB, excludedVolatileFields, fileA, fileB (+9 more)

### Community 45 - "11. Доступ агентов к игровой базе"
Cohesion: 0.23
Nodes (16): Где искать данные Kingmaker и WotR, 11. Доступ агентов к игровой базе, 13. Рецепты и диагностика модов, 11.1.1 · Карта локальных индексов обеих игр, 11.1.2 · Проверка чтения метаданных .NET, 11.1.3 · Индекс сигнатур игрового API, 11.3.1 · Обновление индексов после смены версии, 13.1.1 · Каталог проверяемых рецептов моддинга (+8 more)

### Community 47 - "src/Metadata/modcheck.py"
Cohesion: 0.29
Nodes (12): check(), check_api(), issue(), check_objects(), exists(), target(), translation(), walk() (+4 more)

### Community 49 - "15. Управление персонажем и камерой"
Cohesion: 0.24
Nodes (15): 15. Управление персонажем и камерой, 17. Объекты в существующих областях, 21. Отдельные игровые области, 15.1.1 · Режимы управления и защита от повторов, 15.1.2 · Подход к NPC и взаимодействие, 15.2.1 · Камера и повторяемые снимки, 15.2.2 · Переход между областями и отдых, 17.1.1 · Декорация в существующей области (+7 more)

### Community 50 - "src/Mcp/Models.cs"
Cohesion: 0.26
Nodes (5): RunStore, RunStoreDocument, runs, schema, StoryJson

### Community 51 - "src/Story/RecipeValidator.cs"
Cohesion: 0.14
Nodes (14): RecipeBaseSave, file, saveId, StoryRecipe, baseSave, campaign, expectedAvailable, expectedChanges (+6 more)

### Community 52 - "src/Story/SaveRanker.cs"
Cohesion: 0.14
Nodes (14): RankedSaveCandidate, area, campaign, chapter, diffs, exactMatch, file, gameSaveTime (+6 more)

### Community 54 - "checks/IndexSurvey.py"
Cohesion: 0.23
Nodes (5): check_missing(), graph_shape(), sources(), sqlite_shape(), survey()

### Community 55 - "00. Среда разработки"
Cohesion: 0.26
Nodes (13): 00. Среда разработки, 01. Связь с WotR, 00.1.1 · Инвентаризация игр, 00.1.2 · Инструменты разработки, 00.2.1 · Жетон из Sculta в Blender, 00.2.2 · Проверка геометрии в двух Unity, 00.3.1 · Инвентаризация локальных артефактов, 01.1.1 · Когда меню действительно готово (+5 more)

### Community 57 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): EtudeInfo, activationConditions, conflictingGroups, cycleDetected, guid, linkedAreaPartGuid, linkedAreaPartName, linkedAreaPartPath (+5 more)

### Community 58 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): ParentStep, alignmentRequirement, cycleDetected, guid, mythicRequirement, name, nodeConditions, path (+5 more)

### Community 59 - "src/Story/SaveRanker.cs"
Cohesion: 0.15
Nodes (13): BranchTargetSpec, alternativeGroups, campaign, irreversiblePoints, requiredConditions, schemaVersion, targetAnswerGuid, unknownConditions (+5 more)

### Community 61 - "src/Story/Story.csproj"
Cohesion: 0.30
Nodes (3): PathfinderToolkit.Story, net8.0-windows, Microsoft.NET.Sdk

### Community 62 - "checks/token_asset_gen.py"
Cohesion: 0.24
Nodes (3): add_light(), dist_to_seg(), render_view()

### Community 64 - "src/Metadata/progress.js"
Cohesion: 0.40
Nodes (10): groupsByKind, hasSave(), recorded(), recordProgress(), refreshProgress(), stepState(), summaryProgress(), valueText() (+2 more)

### Community 65 - "src/Mcp/DetachedProcess.cs"
Cohesion: 0.38
Nodes (3): DetachedProcess, PROCESS_INFORMATION, STARTUPINFO

### Community 66 - "14. Наблюдение за объектами WotR"
Cohesion: 0.33
Nodes (10): 14. Наблюдение за объектами WotR, 16. Лаборатория 3D-моделей, 14.1.1 · Снимок объектов активной области, 14.1.2 · Состояние спутника и группы, 14.1.3 · Различия дампа и загруженного блюпринта, 14.2.1 · Снимки и сравнение через CLI и MCP, 16.1.1 · Проверка модели и материалов SingingBlade, 16.1.2 · Иерархия префаба и точек крепления (+2 more)

### Community 67 - "20. Контрольные точки и проверка маршрутов"
Cohesion: 0.33
Nodes (10): 20. Контрольные точки и проверка маршрутов, 22. Совместимость сохранений между версиями мода, 20.1.1 · Каталог сюжетных контрольных точек, 20.1.2 · Лабораторная подготовка состояния, 20.2.1 · Проверка достижимости веток, 20.2.2 · Симуляция решений и покрытие маршрутов, 20.3.1 · Прогон маршрутов в WotR через MCP, 22.1.1 · Эталон сохранения предыдущей версии (+2 more)

### Community 70 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.22
Nodes (9): ToolError, code, details, message, ToolResult, data, error, ok (+1 more)

### Community 71 - "src/Metadata/save_panel.js"
Cohesion: 0.25
Nodes (6): clearSave, commitSave(), drawSave(), message, panel, pick

### Community 73 - "18. Независимый спутник WotR"
Cohesion: 0.50
Nodes (8): 18. Независимый спутник WotR, 18.1.1 · Технический паспорт ванильного спутника, 18.1.2 · Минимальный состав независимого спутника, 18.1.3 · PathfinderTestCompanion в существующей области, 18.2.1 · Найм, отказ и холодная загрузка, 18.2.2 · Резерв, возвращение и окончательный уход, 18.2.3 · Прогрессия, экипировка и выживание, 18.3.1 · Генератор каркаса второго спутника

### Community 75 - "src/Story/ConditionModels.cs"
Cohesion: 0.25
Nodes (8): LocationTriggerInfo, linkedAreaPartGuid, linkedAreaPartName, sourceGuid, sourceName, sourcePath, sourceType, triggerKind

### Community 76 - "src/Story/SaveRanker.cs"
Cohesion: 0.25
Nodes (8): RankReport, campaign, candidates, excluded, reason, scannedCount, status, targetAnswerGuid

### Community 78 - "src/Metadata/Metadata.csproj"
Cohesion: 0.29
Nodes (3): net8.0, dnlib (3.1.0), Microsoft.NET.Sdk

### Community 79 - "19. Диалоги, квесты и отношения"
Cohesion: 0.57
Nodes (7): 19. Диалоги, квесты и отношения, 19.1.1 · Описание диалогов и сборка блюпринтов, 19.1.2 · Визуальный редактор диалоговых веток, 19.2.1 · Личный квест с несколькими исходами, 19.2.2 · Реакции в чужом диалоге и на отдыхе, 19.2.3 · Роман, доверие и конфликт отношений, 19.3.1 · Финал личной истории и слайды

### Community 80 - "src/Story/RecipeValidator.cs"
Cohesion: 0.29
Nodes (7): RecipeStep, dependsOn, description, guid, id, kind, value

### Community 81 - "src/Story/SaveRanker.cs"
Cohesion: 0.29
Nodes (7): ConditionDiff, actual, expected, kind, not, targetGuid, targetName

### Community 82 - "checks/ControlCheck.ps1"
Cohesion: 0.53
Nodes (4): Get-HeroPosition(), Invoke-Action(), Invoke-Drive(), Read-Pose()

### Community 83 - "src/Story/SaveRanker.cs"
Cohesion: 0.33
Nodes (6): ExcludedSaveInfo, file, name, reason, reasonCode, sha256

### Community 85 - "src/Story/RecipeValidator.cs"
Cohesion: 0.40
Nodes (5): ExpectedChange, guid, kind, state, value

### Community 86 - "checks/BridgeSmoke.ps1"
Cohesion: 1.00
Nodes (3): Invoke-BridgeSmoke(), Read-BridgeStatus(), Wait-BridgeMenu()

### Community 87 - "checks/TravelCheck.ps1"
Cohesion: 0.83
Nodes (3): Invoke-TravelCheck(), Test-Camp(), Test-Travel()

### Community 88 - "src/Story/SaveRanker.cs"
Cohesion: 0.50
Nodes (4): EvalOutcome, Mismatched, Satisfied, Unknown

## Knowledge Gaps
- **400 isolated node(s):** `name`, `branches`, `branches`, `contents`, `runs-on` (+395 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 655 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **30 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Журнал проверок` connect `04. Интерфейс агента` to `checks/Saves.ps1`, `checks/Graph.py`, `src/Metadata/refresh.py`, `checks/CompanionAudit.py`, `src/Metadata/blueprints.py`, `src/TestCompanion/TestCompanion.csproj`, `checks/DiscoveryCheck.py`, `checks/ViewerTests.cjs`, `checks/TokenReport.ps1`, `02. Изоляция и загрузка`, `src/Mcp/Mcp.csproj`, `06. Собственные модели и иконки`, `checks/BlueprintIdTests.ps1`, `checks/TokenCheck.cs`, `src/Bridge/Bridge.csproj`, `07. Поддержка Kingmaker`, `12. Механики, персонажи и ресурсы`, `checks/StoryRun.ps1`, `11. Доступ агентов к игровой базе`, `src/Client/Client.csproj`, `src/Metadata/modcheck.py`, `15. Управление персонажем и камерой`, `checks/IndexSurvey.py`, `00. Среда разработки`, `checks/RecipeTests.ps1`, `src/Story/Story.csproj`, `checks/token_asset_gen.py`, `18. Независимый спутник WotR`, `checks/ControlCheck.ps1`, `checks/TravelCheck.ps1`?**
  _High betweenness centrality (0.016) - this node is a cross-community bridge._
- **What connects `name`, `branches`, `branches` to the rest of the system?**
  _400 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `src/Wire.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.03076923076923077 - nodes in this community are weakly interconnected._
- **Why does `15.1.1 · Режимы управления и защита от повторов` connect `15. Управление персонажем и камерой` to `14. Наблюдение за объектами WotR`?**
  _High betweenness centrality (0.009) - this node is a cross-community bridge._
- **Should `04. Интерфейс агента` be split into smaller, more focused modules?**
  _Cohesion score 0.13114754098360656 - nodes in this community are weakly interconnected._
- **Why does `14.1.1 · Снимок объектов активной области` connect `14. Наблюдение за объектами WotR` to `07. Поддержка Kingmaker`?**
  _High betweenness centrality (0.009) - this node is a cross-community bridge._
- **Should `src/TestCompanion/Entry.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.05454545454545454 - nodes in this community are weakly interconnected._
# Graph Report - PathfinderToolkit  (2026-12-28)

## Навигация по проекту

Откройте [граф проекта](graph.html), найдите номер задачи через поиск и выберите узел для просмотра связей. В [диаграммах по этапам](DEPENDENCIES.md) стрелки ведут от карточки к необходимым условиям. В JSON это рёбра `depends_on`.

[Сводка](../tasks/README.md) · [Дорожная карта](../ROADMAP.md) · [Код Bridge](../src/Bridge/Entry.cs) · [Клиент](../src/Client/Program.cs)

Состояние карточек и зависимости читаются из Markdown. Структура кода получена из AST Graphify. Архитектурные соответствия между этапами и реализацией помечены INFERRED. Файл checks/token.sculta представлен только ссылкой из Model.ps1. Для обновления запустите `./checks/Graph.ps1` в корне проекта после проверки статусов.

## Corpus Check
- Large corpus: 517 files · ~371,134 words. Semantic extraction will be expensive (many Claude tokens). Consider running on a subfolder.

## Summary
- 3064 nodes · 8027 edges · 156 communities (101 shown, 55 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 375 edges (avg confidence: 0.79)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- src/Metadata/progressions.py
- 25. Сюжетный атлас диалогов и квестов
- checks/BlueprintMcpTests.py
- src/Wire.cs
- src/Metadata/dialog_builder.py
- checks/BladeCompare.py
- src/Metadata/patch_map.py
- src/Mcp/SceneSnapshot.cs
- checks/RomanceTests.cjs
- src/Metadata/story_atlas_ui/app.js
- src/Mcp/RecipeCatalog.cs
- src/Story/SaveRanker.cs
- src/Story/BlueprintIndex.cs
- src/Wire.cs
- checks/Saves.ps1
- src/Metadata/class_evidence.py
- src/Mcp/ToolkitEngine.cs
- recipes/recipe-v2.schema.json
- src/Bridge/UiControl.cs
- 23. Лаборатория классов и геймдизайна
- checks/StoryAtlasSaveTests.py
- src/TestCompanion/TestCompanion.csproj
- src/Story/ConditionModels.cs
- src/Bridge/AssetProbe.cs
- src/Mcp/Models.cs
- src/Metadata/modcheck.py
- src/Metadata/story_atlas.py
- checks/StoryAtlasWebTests.py
- src/Mcp/Mcp.csproj
- checks/CompanionChoice.ps1
- src/Metadata/companion_scaffold.py
- checks/TokenReport.ps1
- recipes/request.schema.json
- src/Bridge/Bridge.csproj
- 09. Интерактивный браузер блюпринтов
- src/Metadata/story_atlas_ui/graph.js
- recipes/request-v2.schema.json
- src/Metadata/blueprint_diff.py
- src/TestCompanion/Entry.cs
- checks/CompanionMigration.ps1
- src/Metadata/refresh.py
- recipes/request.schema.json
- checks/fixtures/TestCompanionV2/Entry.cs
- src/Story/RecipeValidator.cs
- src/Bridge/SaveProfile.cs
- 12. Механики, персонажи и ресурсы
- checks/StoryRun.ps1
- src/Metadata/story_viewer.py
- src/Story/ConditionModels.cs
- 00. Среда разработки
- checks/RunRecipe.ps1
- src/Wire.cs
- checks/ClassCombatTests.py
- recipes/recipe.schema.json
- src/Story/SaveRanker.cs
- src/Bridge/BladePoses.cs
- src/Metadata/companion.py
- src/Bridge/PartyProbe.cs
- 08. Конструктор тестовых сценариев
- .github/workflows/offline.yml
- src/Metadata/story_atlas_query.py
- 06. Собственные модели и иконки
- 11. Доступ агентов к игровой базе
- src/Mcp/SceneSnapshot.cs
- src/Mcp/SceneSnapshot.cs
- src/Metadata/story_atlas_ui/inspector.js
- checks/ModCheckTests.py
- src/Mcp/PathGuard.cs
- src/Metadata/story_atlas_save.py
- src/Story/SaveComparer.cs
- src/Wire.cs
- src/Token/Entry.cs
- checks/DialogBuilderTests.py
- src/Bridge/BlueprintProbe.cs
- src/Metadata/story_atlas.py
- src/Mcp/McpServer.cs
- 19. Диалоги, квесты и отношения
- src/Bridge/TokenProbe.cs
- src/Story/SaveRanker.cs
- 03. Автономный тест мода
- src/Mcp/SceneSnapshot.cs
- src/Wire.cs
- src/Story/ConditionModels.cs
- src/Story/ConditionModels.cs
- src/Bridge/BlueprintProbe.cs
- checks/MechanicsTests.py
- src/Metadata/progress.js
- src/Wire.cs
- src/Wire.cs
- checks/DialogAuthoringLive.ps1
- checks/PatchMapTests.py
- checks/UpdateImpactTests.py
- src/Bridge/WeaponProbe.cs
- 04. Интерфейс агента
- src/Wire.cs
- src/Wire.cs
- src/Bridge/StoryProbe.cs
- checks/ClassRegistryTests.py
- src/Mcp/DetachedProcess.cs
- src/Metadata/Metadata.csproj
- src/Wire.cs
- checks/McpTestClient.ps1
- 02. Изоляция и загрузка
- 05. Генератор сюжетных сохранений
- src/Story/SaveRanker.cs
- src/Bridge/Entry.cs
- src/Mcp/SceneSnapshot.cs
- src/Mcp/ToolkitEngine.cs
- src/Metadata/save_panel.js
- src/Story/ConditionModels.cs
- checks/BlueprintIndexTests.py
- checks/ClassLabTests.py
- src/Metadata/story_atlas_ui/save_overlay.js
- src/Kingmaker/Kingmaker.csproj
- src/Metadata/story_viewer.py
- src/Metadata/viewer.py
- src/Wire.cs
- src/Wire.cs
- checks/ClassEvidenceTests.py
- checks/ControlCheck.ps1
- checks/StoryAtlasIndexTests.py
- src/Bridge/BlueprintProbe.cs
- src/Mcp/RecipeCatalog.cs
- checks/DialogEditorTests.py
- checks/ProgressionsTests.py
- src/Bridge/BlueprintProbe.cs
- src/Bridge/CameraControl.cs
- checks/ResourceTests.py
- src/Bridge/TravelControl.cs
- src/Wire.cs
- tasks/graph/DEPENDENCIES.md

## God Nodes (most connected - your core abstractions)
1. `Журнал проверок` - 294 edges
2. `Pathfinder Toolkit · Память проекта` - 153 edges
3. `Wire` - 100 edges
4. `Дорожная карта` - 92 edges
5. `Статусы задач Pathfinder Toolkit` - 64 edges
6. `ToolkitErrorException` - 52 edges
7. `Control` - 50 edges
8. `23. Лаборатория классов и геймдизайна` - 44 edges
9. `SceneSnapshot` - 43 edges
10. `Локальный MCP-интерфейс PathfinderToolkit` - 39 edges

## Surprising Connections (you probably didn't know these)
- `Invoke-TestBuild()` --calls--> `dotnet`  [INFERRED]
  checks/BlueprintIdTests.ps1 → .mcp.json
- `changes()` --calls--> `diff_class_and_archetype()`  [INFERRED]
  checks/ClassBuildTests.py → src/Metadata/progressions.py
- `Invoke-Drive()` --calls--> `dotnet`  [INFERRED]
  checks/ControlCheck.ps1 → .mcp.json
- `Invoke-DialogCheck()` --calls--> `dotnet`  [INFERRED]
  checks/DialogCheck.ps1 → .mcp.json
- `MechanicsTests` --uses--> `Reports`  [INFERRED]
  checks/MechanicsTests.py → src/Metadata/mechanics.py

## Import Cycles
- None detected.

## Communities (156 total, 55 thin omitted)

### Community 0 - "src/Metadata/progressions.py"
Cohesion: 0.07
Nodes (49): report(), compare(), main(), replay(), requirements(), export(), profile(), classify() (+41 more)

### Community 1 - "25. Сюжетный атлас диалогов и квестов"
Cohesion: 0.06
Nodes (26): _make_bp_db(), _write_bp(), StoryAtlasCliTests, materialize_fixture(), Pathfinder Toolkit · Память проекта, 00.3.1 · Локальные артефакты на 22.12.2026, Форматы блюпринтов WotR и Kingmaker, Реестр идентификаторов модификации (+18 more)

### Community 2 - "checks/BlueprintMcpTests.py"
Cohesion: 0.06
Nodes (35): main(), compare(), rpc(), main(), make_agate_dump(), make_runtime_agate_data(), make_test_index(), make_wire() (+27 more)

### Community 3 - "src/Wire.cs"
Cohesion: 0.03
Nodes (67): Wire, adapter, answerLists, answers, area, arg, assetBounds, assetDetail (+59 more)

### Community 4 - "src/Metadata/dialog_builder.py"
Cohesion: 0.08
Nodes (28): check_vanilla_conflicts(), cs_ident(), cs_str(), _emit_actions_expr(), _emit_conditions_expr(), emit_csharp(), _emit_cue_selection_expr(), JsonLineParser (+20 more)

### Community 5 - "checks/BladeCompare.py"
Cohesion: 0.06
Nodes (13): check(), inspect(), mesh(), BladeTests, compare(), difference(), equal(), page() (+5 more)

### Community 6 - "src/Metadata/patch_map.py"
Cohesion: 0.07
Nodes (41): files(), analyze_owlcat_patches(), build_harmony_targets_and_overlaps(), build_patch_map(), check_environment(), _check_injections(), _collect_patch_field_ops(), default_omm_dir() (+33 more)

### Community 7 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.09
Nodes (17): SceneSnapshot, BridgeSessionInfo, Hash, Key, Pid, SaveId, StartTicks, SavedEquipmentSlot (+9 more)

### Community 8 - "checks/RomanceTests.cjs"
Cohesion: 0.05
Nodes (38): assert, browserTest(), {chromium}, file(), flag, fs, path, {pathToFileURL} (+30 more)

### Community 9 - "src/Metadata/story_atlas_ui/app.js"
Cohesion: 0.13
Nodes (47): api(), applyAccent(), applyDensity(), applyLang(), applySidebar(), applyTheme(), applyZoom(), buildMacroMapSvg() (+39 more)

### Community 10 - "src/Mcp/RecipeCatalog.cs"
Cohesion: 0.13
Nodes (9): FieldRef, Recipe, RecipeCatalog, RecipePlan, verifyAtRuntime, RecipeStep, RecipeTargetMod, UiSelector (+1 more)

### Community 11 - "src/Story/SaveRanker.cs"
Cohesion: 0.06
Nodes (38): BranchTargetSpec, alternativeGroups, campaign, irreversiblePoints, requiredConditions, schemaVersion, targetAnswerGuid, unknownConditions (+30 more)

### Community 12 - "src/Story/BlueprintIndex.cs"
Cohesion: 0.07
Nodes (29): BlueprintEntry, FullPath, Guid, Name, RelativePath, TypeName, BlueprintIndex, CacheDoc (+21 more)

### Community 13 - "src/Wire.cs"
Cohesion: 0.04
Nodes (45): UiElementInfo, activeInHierarchy, activeSelf, anchoredX, anchoredY, canvasRenderMode, canvasScaleFactor, childCount (+37 more)

### Community 14 - "checks/Saves.ps1"
Cohesion: 0.12
Nodes (24): Send-Bridge(), Wait-BridgeState(), Run-Session(), Send-Cmd(), Wait-Until(), Invoke-KmSession(), Send-Km(), Wait-Km() (+16 more)

### Community 15 - "src/Metadata/class_evidence.py"
Cohesion: 0.08
Nodes (19): audit(), page(), _emit(), evaluate_property_claims(), evaluate_staleness(), extract_class_claims(), _find_code_symbol(), main() (+11 more)

### Community 16 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.20
Nodes (5): ToolkitErrorException, Code, Details, ToolkitEngine, RepoRoot

### Community 17 - "recipes/recipe-v2.schema.json"
Cohesion: 0.05
Nodes (40): const, additionalProperties, type, pattern, type, type, pattern, type (+32 more)

### Community 19 - "23. Лаборатория классов и геймдизайна"
Cohesion: 0.14
Nodes (38): 23. Лаборатория классов и геймдизайна, 12.1.1 · Способности, заклинания и эффекты, 12.1.2 · Прогрессии персонажей и требования, 23.1.1 · Реестр игровых классов и границы охвата, 23.1.2 · Источники и достоверность выводов о классе, 23.1.3 · Паспорт классовой книги заклинаний, 23.1.4 · Структурное досье класса, 23.1.5 · Проверка полноты досье обеих игр (+30 more)

### Community 20 - "checks/StoryAtlasSaveTests.py"
Cohesion: 0.09
Nodes (16): main(), make_save(), one(), require(), snapshot(), inspect(), sha256_file(), StoryAtlasSaveTests (+8 more)

### Community 21 - "src/TestCompanion/TestCompanion.csproj"
Cohesion: 0.12
Nodes (7): PathfinderToken, PathfinderTestCompanion, Авторское описание диалогов и сборка блюпринтов WotR (19.1.1 и 19.1.2), Рецепты разработки модов, Независимый спутник WotR · минимальный состав, net48, Microsoft.NET.Sdk

### Community 22 - "src/Story/ConditionModels.cs"
Cohesion: 0.10
Nodes (21): BranchTracer, ConditionNode, children, currentDialog, etudeStates, exceptSpecifiedValues, flagValues, kind (+13 more)

### Community 23 - "src/Bridge/AssetProbe.cs"
Cohesion: 0.13
Nodes (4): TokenCheck, PfKitAssetBuild, PfKitEval, AssetProbe

### Community 24 - "src/Mcp/Models.cs"
Cohesion: 0.08
Nodes (22): RunRecord, cancelRequestedUtc, createdUtc, directory, error, maxAttempts, negative, owner (+14 more)

### Community 25 - "src/Metadata/modcheck.py"
Cohesion: 0.12
Nodes (30): _load_dump_entry(), build(), decode(), linked(), neighbors(), objects(), query(), references() (+22 more)

### Community 26 - "src/Metadata/story_atlas.py"
Cohesion: 0.13
Nodes (31): act_tag_for(), blueprints_revision(), build(), build_analytical_views(), check_conflicts(), _exit_code(), export_markdown(), extract_attrs() (+23 more)

### Community 27 - "checks/StoryAtlasWebTests.py"
Cohesion: 0.10
Nodes (16): measure(), peak_memory(), cli_story(), main(), mcp_story(), rpc(), sha256_file(), strip_ephemeral() (+8 more)

### Community 28 - "src/Mcp/Mcp.csproj"
Cohesion: 0.14
Nodes (7): PathfinderToolkit.Mcp, PathfinderToolkit.Story, Pathfinder Toolkit после этапа 07 · управление игрой, разработка и проверка модов, net8.0-windows, Microsoft.NET.Sdk, net8.0-windows, Microsoft.NET.Sdk

### Community 29 - "checks/CompanionChoice.ps1"
Cohesion: 0.11
Nodes (19): Read-Units(), Test-AreaUnits(), Assert-CompanionLog(), Read-MeetingDialog(), Test-CompanionChoice(), Test-CompanionRoster(), Assert-CompanionIdentity(), Invoke-ProgressionStep() (+11 more)

### Community 30 - "src/Metadata/companion_scaffold.py"
Cohesion: 0.11
Nodes (16): build(), main(), write_dependencies(), cs_str(), deterministic_guid(), generate(), load_existing_project_guids(), main() (+8 more)

### Community 31 - "checks/TokenReport.ps1"
Cohesion: 0.11
Nodes (14): Invoke-McpTool(), Send-Mcp(), Assert-TokenCount(), Invoke-TokenAction(), Read-Token(), Test-TokenPhase(), Complete-Scenario(), Export-TokenPackage() (+6 more)

### Community 32 - "recipes/request.schema.json"
Cohesion: 0.10
Nodes (14): Invoke-BridgeSmoke(), Read-BridgeStatus(), Wait-BridgeMenu(), Send-Rpc(), Test-McpEntry(), WotR · протокол наблюдения v1, Проектные решения, Локальный MCP-интерфейс PathfinderToolkit (+6 more)

### Community 33 - "src/Bridge/Bridge.csproj"
Cohesion: 0.19
Nodes (3): PathfinderToolkit, net48, Microsoft.NET.Sdk

### Community 34 - "09. Интерактивный браузер блюпринтов"
Cohesion: 0.17
Nodes (32): Дорожная карта, 09. Интерактивный браузер блюпринтов, 14. Наблюдение за объектами WotR, 15. Управление персонажем и камерой, 16. Лаборатория 3D-моделей, 18. Независимый спутник WotR, 09.1.1 · Карта форматов двух дампов, 09.1.2 · Индекс с указанием источника и полноты (+24 more)

### Community 35 - "src/Metadata/story_atlas_ui/graph.js"
Cohesion: 0.17
Nodes (29): buildTopology(), computeLayout(), computeRootPaths(), computeVisibility(), el(), formatEdgeBadge(), getNodeBadges(), measureNode() (+21 more)

### Community 36 - "recipes/request-v2.schema.json"
Cohesion: 0.06
Nodes (30): additionalProperties, oneOf, const, properties, recipeId, revision, saveId, timeoutSeconds (+22 more)

### Community 37 - "src/Metadata/blueprint_diff.py"
Cohesion: 0.13
Nodes (19): add_light(), dist_to_seg(), render_view(), _build_provenance(), compare_snapshot(), _diff_components(), comp_key(), match_unmatched() (+11 more)

### Community 39 - "checks/CompanionMigration.ps1"
Cohesion: 0.10
Nodes (7): Invoke-TestBuild(), net48, Microsoft.NET.Sdk, Invoke-DriveAction(), Invoke-McpTool(), Send-Mcp(), Эталон спутника 22.1.1

### Community 40 - "src/Metadata/refresh.py"
Cohesion: 0.17
Nodes (21): build(), database(), managed(), read_dll(), search(), add(), inputs(), matches() (+13 more)

### Community 41 - "recipes/request.schema.json"
Cohesion: 0.07
Nodes (27): oneOf, const, properties, recipeId, revision, saveId, timeoutSeconds, values (+19 more)

### Community 42 - "checks/fixtures/TestCompanionV2/Entry.cs"
Cohesion: 0.11
Nodes (3): Entry, JoinParty, JoinParty

### Community 43 - "src/Story/RecipeValidator.cs"
Cohesion: 0.08
Nodes (26): ExpectedChange, guid, kind, state, value, RecipeBaseSave, file, saveId (+18 more)

### Community 44 - "src/Bridge/SaveProfile.cs"
Cohesion: 0.11
Nodes (3): SaveProfile, InputPath, SaveProfile

### Community 45 - "12. Механики, персонажи и ресурсы"
Cohesion: 0.11
Nodes (18): Досье спутника, Kingmaker · развилки романов, Романы WotR · статическая сверка развилок, Романы WotR — статическая проверка, 12. Механики, персонажи и ресурсы, 12.1.3 · Предметы, оружие и зачарования, 12.1.4 · Противники и выбор действий ИИ, 12.1.5 · Королевство и крестовый поход (+10 more)

### Community 46 - "checks/StoryRun.ps1"
Cohesion: 0.12
Nodes (13): Invoke-DialogCheck(), Invoke-RecipePreview(), Compare-StoryCopies(), Invoke-StorySession(), Run-BreakRomanceBody(), Send-StoryCmd(), Wait-StoryState(), Assert-RejectedRecipe() (+5 more)

### Community 47 - "src/Metadata/story_viewer.py"
Cohesion: 0.16
Nodes (14): create_server(), dispatch(), _game_status(), main(), _open_ro(), _pick_title(), query_act_items(), query_dialog_graph() (+6 more)

### Community 48 - "src/Story/ConditionModels.cs"
Cohesion: 0.08
Nodes (25): BranchMap, alternativeGroups, ancestry, answerGuid, answerName, answerPath, availableExample, blockedExample (+17 more)

### Community 49 - "00. Среда разработки"
Cohesion: 0.18
Nodes (18): Pathfinder Toolkit, Как вести задачи, НОМЕР · Название, Рабочее окружение, 00. Среда разработки, 01. Связь с WotR, 00.1.1 · Инвентаризация игр, 00.1.2 · Инструменты разработки (+10 more)

### Community 50 - "checks/RunRecipe.ps1"
Cohesion: 0.21
Nodes (17): Compare-RecipeOrder(), Compare-RecipeValues(), Get-RecipeFieldValue(), Invoke-RecipeSteps(), Test-RecipeDeadline(), Test-RecipeNumber(), Test-RecipeStepProp(), Test-Reply() (+9 more)

### Community 51 - "src/Wire.cs"
Cohesion: 0.10
Nodes (19): AreaProbe, AreaPage, frame, issue, items, next, skipped, snapshot (+11 more)

### Community 53 - "checks/ClassCombatTests.py"
Cohesion: 0.15
Nodes (12): blueprint(), capacity(), component(), spend(), check_missing(), graph_shape(), sources(), sqlite_shape() (+4 more)

### Community 54 - "recipes/recipe.schema.json"
Cohesion: 0.10
Nodes (20): const, additionalProperties, not, pattern, type, oneOf, const, properties (+12 more)

### Community 55 - "src/Story/SaveRanker.cs"
Cohesion: 0.10
Nodes (21): ConditionDiff, actual, expected, kind, not, targetGuid, targetName, RankedSaveCandidate (+13 more)

### Community 56 - "src/Bridge/BladePoses.cs"
Cohesion: 0.13
Nodes (3): BladePoses, ComputeOverlapArea(), TryGetScreenRect()

### Community 57 - "src/Metadata/companion.py"
Cohesion: 0.18
Nodes (12): camelia_recruitment(), catalog(), decisions(), dossier(), guides(), normalize(), render(), romance_meta() (+4 more)

### Community 59 - "08. Конструктор тестовых сценариев"
Cohesion: 0.19
Nodes (20): 08. Конструктор тестовых сценариев, 10. Автоматические проверки боевых механик, 24. Универсальная проверка внешних модов, 08.1.1 · Версия рецепта и два примера, 08.1.2 · Каталог и предварительная проверка рецептов, 08.2.1 · Выполнение рецепта из CLI на изолированной копии, 08.2.2 · Запуск рецептов через существующий MCP, 08.3.1 · Две живые проверки без изменения моста (+12 more)

### Community 60 - ".github/workflows/offline.yml"
Cohesion: 0.10
Nodes (19): jobs, offline, name, runs-on, steps, timeout-minutes, on, pull_request (+11 more)

### Community 61 - "src/Metadata/story_atlas_query.py"
Cohesion: 0.34
Nodes (15): check_revision(), clip_text(), export_markdown(), make_cursor_token(), _mermaid_label(), parse_cursor(), pick_texts(), query_catalog() (+7 more)

### Community 62 - "06. Собственные модели и иконки"
Cohesion: 0.19
Nodes (17): Ресурсы, модели и иконки WotR · Этап 06, 06. Собственные модели и иконки, 17. Объекты в существующих областях, 21. Отдельные игровые области, 06.1.1 · Выбор Unity для игровых ресурсов, 06.1.2 · Жетон с материалом и иконкой, 06.1.3 · Связь префаба с предметом, 06.2.1 · Визуальная проверка в WotR (+9 more)

### Community 63 - "11. Доступ агентов к игровой базе"
Cohesion: 0.23
Nodes (19): Где искать данные Kingmaker и WotR, Статическая проверка мода до запуска игры, Карта пересечений Harmony и патчей Owlcat, 11. Доступ агентов к игровой базе, 13. Рецепты и диагностика модов, 11.1.1 · Карта локальных индексов обеих игр, 11.1.2 · Проверка чтения метаданных .NET, 11.1.3 · Индекс сигнатур игрового API (+11 more)

### Community 64 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.11
Nodes (18): StoredSnapshot, adapter, area, areaFrame, areaUnits, bridgeBuild, bridgeHash, capturedAtUtc (+10 more)

### Community 65 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.11
Nodes (16): SavedArea, bridgeSnapshot, issue, items, skipped, total, SavedUnit, active (+8 more)

### Community 66 - "src/Metadata/story_atlas_ui/inspector.js"
Cohesion: 0.26
Nodes (18): buildHookSnippet(), collectNodeStateRefs(), walkAct(), walkCond(), createInspector(), onRefClick(), renderActionList(), renderBody() (+10 more)

### Community 69 - "src/Metadata/story_atlas_save.py"
Cohesion: 0.23
Nodes (10): check_etude_conflicts(), eval_ast(), eval_atom(), evaluate_dialog_node(), _flip(), _linked(), load_save_state(), read_set() (+2 more)

### Community 70 - "src/Story/SaveComparer.cs"
Cohesion: 0.12
Nodes (17): SaveComparisonReport, diffs, equal, etudeCountA, etudeCountB, excludedVolatileFields, fileA, fileB (+9 more)

### Community 71 - "src/Wire.cs"
Cohesion: 0.12
Nodes (17): BlueprintSnapshot, assembly, components, dataJson, evidence, found, guid, inPack (+9 more)

### Community 75 - "src/Bridge/BlueprintProbe.cs"
Cohesion: 0.21
Nodes (4): SafeSharedStringConverter, CanRead, SafeUnityObjectConverter, CanRead

### Community 77 - "src/Metadata/story_atlas.py"
Cohesion: 0.22
Nodes (14): classify_condition(), condition_target_and_params(), decode_doc(), extract_action_target_and_params(), extract_guid(), extract_node_details(), add_cue_selection(), add_ref_list() (+6 more)

### Community 79 - "19. Диалоги, квесты и отношения"
Cohesion: 0.26
Nodes (14): 19. Диалоги, квесты и отношения, 20. Контрольные точки и проверка маршрутов, 19.1.1 · Описание диалогов и сборка блюпринтов, 19.1.2 · Визуальный редактор диалоговых веток, 19.2.1 · Личный квест с несколькими исходами, 19.2.2 · Реакции в чужом диалоге и на отдыхе, 19.2.3 · Роман, доверие и конфликт отношений, 19.3.1 · Финал личной истории и слайды (+6 more)

### Community 81 - "src/Story/SaveRanker.cs"
Cohesion: 0.14
Nodes (14): ExcludedSaveInfo, file, name, reason, reasonCode, sha256, RankReport, campaign (+6 more)

### Community 83 - "03. Автономный тест мода"
Cohesion: 0.26
Nodes (13): 03. Автономный тест мода, 22. Совместимость сохранений между версиями мода, 03.1.1 · Что должен делать демонстрационный мод, 03.1.2 · Сборка без устаревшей DLL, 03.1.3 · Подтверждение версии внутри игры, 03.2.1 · Предмет и локализация после загрузки, 03.2.2 · Доказать, что тест замечает ошибку, 03.2.3 · Мод за один запрос (+5 more)

### Community 84 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.15
Nodes (12): SavedPartyMember, activatableAbilities, buffs, equipment, guid, handSet, instance, name (+4 more)

### Community 85 - "src/Wire.cs"
Cohesion: 0.15
Nodes (11): ModProbe, ModStateInfo, active, assemblyName, assemblyVersion, dllSha256, enabled, found (+3 more)

### Community 86 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): EtudeInfo, activationConditions, conflictingGroups, cycleDetected, guid, linkedAreaPartGuid, linkedAreaPartName, linkedAreaPartPath (+5 more)

### Community 87 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): ParentStep, alignmentRequirement, cycleDetected, guid, mythicRequirement, name, nodeConditions, path (+5 more)

### Community 90 - "src/Metadata/progress.js"
Cohesion: 0.41
Nodes (11): branchDetails(), groupsByKind, hasSave(), recorded(), recordProgress(), refreshProgress(), stepState(), summaryProgress() (+3 more)

### Community 91 - "src/Wire.cs"
Cohesion: 0.17
Nodes (12): PartyMember, activatableAbilities, buffs, equipment, guid, handSet, instance, name (+4 more)

### Community 92 - "src/Wire.cs"
Cohesion: 0.17
Nodes (12): UnitStateSnapshot, activatableAbilities, buffs, guid, instance, issues, matchedCount, name (+4 more)

### Community 93 - "checks/DialogAuthoringLive.ps1"
Cohesion: 0.20
Nodes (4): Invoke-DriveAction(), Invoke-McpTool(), net8.0-windows, Microsoft.NET.Sdk

### Community 95 - "checks/UpdateImpactTests.py"
Cohesion: 0.51
Nodes (4): make_api_db(), make_bp_db(), make_patch_map(), UpdateImpactTests

### Community 96 - "src/Bridge/WeaponProbe.cs"
Cohesion: 0.27
Nodes (3): FindUiObjects(), GetHierarchyPath(), WeaponProbe

### Community 97 - "04. Интерфейс агента"
Cohesion: 0.31
Nodes (11): 04. Интерфейс агента, 07. Поддержка Kingmaker, 04.1.1 · Контракт MCP поверх исполнителя, 04.1.2 · Повторные и конкурирующие запросы, 04.2.1 · Подключение локального MCP, 04.2.2 · Продолжение наблюдения после обрыва, 04.3.1 · Проверка интерфейса агента при сбоях, 07.1.1 · Карта различий Kingmaker (+3 more)

### Community 98 - "src/Wire.cs"
Cohesion: 0.18
Nodes (11): UnitActivatableAbilityInfo, buffGuid, guid, hasIcon, iconId, iconName, isAvailable, isCustomIcon (+3 more)

### Community 99 - "src/Wire.cs"
Cohesion: 0.18
Nodes (11): UnitPortraitInfo, blueprintGuid, customId, hasSmallSprite, id, isCustom, smallSpriteId, smallSpriteName (+3 more)

### Community 101 - "checks/ClassRegistryTests.py"
Cohesion: 0.33
Nodes (3): ClassRegistryTests, _make_bp_db(), _write_bp()

### Community 102 - "src/Mcp/DetachedProcess.cs"
Cohesion: 0.38
Nodes (3): DetachedProcess, PROCESS_INFORMATION, STARTUPINFO

### Community 103 - "src/Metadata/Metadata.csproj"
Cohesion: 0.22
Nodes (4): net8.0, dnlib (3.1.0), Microsoft.NET.Sdk, PatchTargetSpec

### Community 105 - "src/Wire.cs"
Cohesion: 0.20
Nodes (10): BlueprintComponentInfo, assembly, disabled, index, modId, modVersion, name, type (+2 more)

### Community 107 - "checks/McpTestClient.ps1"
Cohesion: 0.47
Nodes (5): Call-Tool(), Close-Mcp(), Open-ConfiguredMcp(), Send-Rpc(), Invoke-StageTool()

### Community 108 - "02. Изоляция и загрузка"
Cohesion: 0.39
Nodes (7): 02. Изоляция и загрузка, 02.1.1 · Границы тестового профиля, 02.1.2 · Запрет записи за пределами профиля, 02.1.3 · Каталог копий .zks, 02.2.1 · Загрузка выбранной копии, 02.2.2 · Запись и холодная загрузка, 02.2.3 · Сбой записи и возврат профиля

### Community 109 - "05. Генератор сюжетных сохранений"
Cohesion: 0.56
Nodes (9): Генератор сюжетных сохранений · Полный контур (05.1–05.2), 05. Генератор сюжетных сохранений, 05.1.1 · Условия одной сцены компаньона, 05.1.2 · Ближайшее сохранение до развилки, 05.1.3 · Проверяемый рецепт прохождения, 05.2.1 · Выбор ответа с последствиями, 05.2.2 · Два сейва для одной реплики, 05.2.3 · Повторяемость сюжетного рецепта (+1 more)

### Community 112 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.22
Nodes (9): FreshnessState, activeSession, areaMatches, currentFrame, currentState, processAlive, sameSession, stale (+1 more)

### Community 113 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.22
Nodes (9): ToolError, code, details, message, ToolResult, data, error, ok (+1 more)

### Community 114 - "src/Metadata/save_panel.js"
Cohesion: 0.25
Nodes (6): clearSave, commitSave(), drawSave(), message, panel, pick

### Community 115 - "src/Story/ConditionModels.cs"
Cohesion: 0.22
Nodes (9): ExampleState, answerAvailable, etudes, flags, label, objectives, quests, selectedAnswers (+1 more)

### Community 118 - "src/Metadata/story_atlas_ui/save_overlay.js"
Cohesion: 0.43
Nodes (6): compareDialogNode(), evalAst(), walk(), evalAtom(), evaluateDialogNode(), flip()

### Community 123 - "src/Wire.cs"
Cohesion: 0.29
Nodes (7): BlueprintEvidence, assembly, detail, kind, modId, modVersion, typeName

### Community 124 - "src/Wire.cs"
Cohesion: 0.29
Nodes (7): UnitBuffInfo, guid, hasIcon, iconId, iconName, isCustomIcon, name

### Community 126 - "checks/ControlCheck.ps1"
Cohesion: 0.53
Nodes (4): Get-HeroPosition(), Invoke-Action(), Invoke-Drive(), Read-Pose()

### Community 129 - "src/Mcp/RecipeCatalog.cs"
Cohesion: 0.33
Nodes (6): FieldKind, Bool, Guid, Int, Number, String

### Community 136 - "src/Wire.cs"
Cohesion: 0.50
Nodes (4): EquipmentSlot, guid, occupied, slot

## Knowledge Gaps
- **663 isolated node(s):** `name`, `branches`, `branches`, `contents`, `runs-on` (+658 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1107 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **55 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Журнал проверок` connect `25. Сюжетный атлас диалогов и квестов` to `src/Metadata/progressions.py`, `checks/BlueprintMcpTests.py`, `src/Metadata/dialog_builder.py`, `checks/BladeCompare.py`, `src/Metadata/patch_map.py`, `checks/RomanceTests.cjs`, `checks/Saves.ps1`, `src/Metadata/class_evidence.py`, `23. Лаборатория классов и геймдизайна`, `checks/StoryAtlasSaveTests.py`, `src/TestCompanion/TestCompanion.csproj`, `src/Metadata/modcheck.py`, `src/Metadata/story_atlas.py`, `checks/StoryAtlasWebTests.py`, `src/Mcp/Mcp.csproj`, `checks/CompanionChoice.ps1`, `src/Metadata/companion_scaffold.py`, `checks/TokenReport.ps1`, `recipes/request.schema.json`, `src/Bridge/Bridge.csproj`, `09. Интерактивный браузер блюпринтов`, `src/Metadata/story_atlas_ui/graph.js`, `src/Metadata/blueprint_diff.py`, `checks/CompanionMigration.ps1`, `src/Metadata/refresh.py`, `12. Механики, персонажи и ресурсы`, `checks/StoryRun.ps1`, `src/Metadata/story_viewer.py`, `00. Среда разработки`, `checks/RunRecipe.ps1`, `checks/ClassCombatTests.py`, `08. Конструктор тестовых сценариев`, `src/Metadata/story_atlas_query.py`, `06. Собственные модели и иконки`, `11. Доступ агентов к игровой базе`, `src/Metadata/story_atlas_ui/inspector.js`, `src/Metadata/story_atlas_save.py`, `src/Bridge/Info.json`, `19. Диалоги, квесты и отношения`, `checks/TokenCheck.cs`, `03. Автономный тест мода`, `checks/DialogAuthoringLive.ps1`, `04. Интерфейс агента`, `checks/ClassRegistryTests.py`, `src/Metadata/Metadata.csproj`, `src/TestCompanion/Progression.cs`, `checks/McpTestClient.ps1`, `02. Изоляция и загрузка`, `05. Генератор сюжетных сохранений`, `src/Metadata/story_atlas_ui/save_overlay.js`, `src/Kingmaker/Kingmaker.csproj`, `checks/ControlCheck.ps1`?**
  _High betweenness centrality (0.041) - this node is a cross-community bridge._
- **What connects `name`, `branches`, `branches` to the rest of the system?**
  _663 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `src/Metadata/progressions.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06815968841285297 - nodes in this community are weakly interconnected._
- **Why does `07.1.2 · Отдельный адаптер Kingmaker` connect `04. Интерфейс агента` to `src/Bridge/Bridge.csproj`, `src/Bridge/Info.json`, `checks/DialogAuthoringLive.ps1`, `checks/Saves.ps1`?**
  _High betweenness centrality (0.033) - this node is a cross-community bridge._
- **Should `25. Сюжетный атлас диалогов и квестов` be split into smaller, more focused modules?**
  _Cohesion score 0.06416275430359937 - nodes in this community are weakly interconnected._
- **Why does `07.1.1 · Карта различий Kingmaker` connect `04. Интерфейс агента` to `00. Среда разработки`, `checks/Saves.ps1`?**
  _High betweenness centrality (0.026) - this node is a cross-community bridge._
- **Should `checks/BlueprintMcpTests.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05674044265593561 - nodes in this community are weakly interconnected._
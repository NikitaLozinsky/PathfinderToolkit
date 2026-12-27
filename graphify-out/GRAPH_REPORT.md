# Graph Report - PathfinderToolkit  (2026-12-27)

## Навигация по проекту

Откройте [граф проекта](graph.html), найдите номер задачи через поиск и выберите узел для просмотра связей. В [диаграммах по этапам](DEPENDENCIES.md) стрелки ведут от карточки к необходимым условиям. В JSON это рёбра `depends_on`.

[Сводка](../tasks/README.md) · [Дорожная карта](../ROADMAP.md) · [Код Bridge](../src/Bridge/Entry.cs) · [Клиент](../src/Client/Program.cs)

Состояние карточек и зависимости читаются из Markdown. Структура кода получена из AST Graphify. Архитектурные соответствия между этапами и реализацией помечены INFERRED. Файл checks/token.sculta представлен только ссылкой из Model.ps1. Для обновления запустите `./checks/Graph.ps1` в корне проекта после проверки статусов.

## Corpus Check
- 474 files · ~330,935 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 8 file(s) not represented in the graph (top: (none) 4, .pyw 2, .props 1)

## Summary
- 2775 nodes · 7131 edges · 135 communities (94 shown, 41 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 341 edges (avg confidence: 0.78)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- src/Bridge/UiControl.cs
- checks/fixtures/TestCompanionV2/Entry.cs
- checks/StoryAtlasIndexTests.py
- 03. Автономный тест мода
- src/Wire.cs
- 11. Доступ агентов к игровой базе
- 02. Изоляция и загрузка
- 12. Механики, персонажи и ресурсы
- src/Metadata/story_atlas_ui/app.js
- 04. Интерфейс агента
- 09. Интерактивный браузер блюпринтов
- src/Mcp/ToolkitEngine.cs
- src/Story/SaveRanker.cs
- src/Story/BlueprintIndex.cs
- src/Mcp/RecipeCatalog.cs
- src/Wire.cs
- src/Metadata/class_registry.py
- src/Mcp/SceneSnapshot.cs
- src/Metadata/companion.py
- recipes/recipe-v2.schema.json
- checks/StoryAtlasViewerTests.cjs
- src/Metadata/dialog_builder.py
- src/Metadata/patch_map.py
- src/Story/ConditionModels.cs
- src/Story/SaveRanker.cs
- src/Metadata/story_atlas.py
- src/Story/ConditionModels.cs
- checks/DiscoveryCheck.py
- src/Client/Client.csproj
- checks/BlueprintDiffTests.py
- src/Bridge/AssetProbe.cs
- recipes/request.schema.json
- src/Metadata/story_atlas_ui/graph.js
- checks/fixtures/TestCompanionV2/TestCompanionV2.csproj
- src/Mcp/Models.cs
- recipes/request-v2.schema.json
- checks/ControlCheck.ps1
- src/Metadata/blueprint_diff.py
- checks/StoryAtlasSaveTests.py
- src/Story/RecipeValidator.cs
- src/Bridge/SaveProfile.cs
- checks/CompanionMigration.ps1
- src/Metadata/modcheck.py
- checks/McpTestClient.ps1
- src/Metadata/story_viewer.py
- checks/Graph.py
- src/Metadata/blueprints.py
- 00. Среда разработки
- checks/RunRecipe.ps1
- checks/StoryAtlasAcceptance.py
- src/Bridge/Bridge.csproj
- src/Bridge/PartyProbe.cs
- recipes/recipe.schema.json
- src/Wire.cs
- .github/workflows/offline.yml
- src/Metadata/story_atlas_query.py
- src/Bridge/AbilityControl.cs
- src/Metadata/progressions.py
- src/Metadata/story_atlas_ui/inspector.js
- src/Bridge/Entry.cs
- src/Mcp/SceneSnapshot.cs
- src/Metadata/update_impact.py
- checks/ModCheckTests.py
- src/Mcp/PathGuard.cs
- src/Metadata/story_atlas_save.py
- src/Story/SaveComparer.cs
- src/Wire.cs
- checks/DialogBuilderTests.py
- src/Bridge/BlueprintProbe.cs
- src/Metadata/story_atlas.py
- src/Mcp/McpServer.cs
- 08. Конструктор тестовых сценариев
- src/Mcp/SceneSnapshot.cs
- src/Story/ConditionModels.cs
- src/Story/ConditionModels.cs
- src/Bridge/BlueprintProbe.cs
- src/Wire.cs
- src/Wire.cs
- 01. Связь с WotR
- checks/PatchMapTests.py
- checks/UpdateImpactTests.py
- src/Metadata/progress.js
- src/Wire.cs
- src/Wire.cs
- src/Mcp/DetachedProcess.cs
- src/Metadata/Metadata.csproj
- src/Mcp/SceneSnapshot.cs
- src/Wire.cs
- src/Wire.cs
- src/Bridge/TokenProbe.cs
- src/Story/SaveRanker.cs
- src/Mcp/SceneSnapshot.cs
- src/Mcp/ToolkitEngine.cs
- src/Metadata/save_panel.js
- checks/BlueprintIndexTests.py
- checks/StoryAtlasWebTests.py
- src/Mcp/SceneSnapshot.cs
- src/Metadata/story_atlas_ui/save_overlay.js
- checks/ClassRegistryTests.py
- checks/unity/PfKitAssetBuild.cs
- src/Mcp/SceneSnapshot.cs
- src/Metadata/story_viewer.py
- src/Metadata/viewer.py
- src/Wire.cs
- src/Wire.cs
- src/Bridge/UiProbe.cs
- checks/ClassEvidenceTests.py
- src/Bridge/BlueprintProbe.cs
- src/Mcp/RecipeCatalog.cs
- src/Mcp/SceneSnapshot.cs
- checks/UnityResourceSurvey.py
- src/Bridge/BlueprintProbe.cs
- src/Bridge/UiProbe.cs
- src/Wire.cs
- src/Kingmaker/Kingmaker.csproj
- tasks/graph/DEPENDENCIES.md

## God Nodes (most connected - your core abstractions)
1. `Журнал проверок` - 261 edges
2. `Pathfinder Toolkit · Память проекта` - 137 edges
3. `Wire` - 100 edges
4. `Дорожная карта` - 92 edges
5. `Статусы задач Pathfinder Toolkit` - 64 edges
6. `ToolkitErrorException` - 52 edges
7. `Control` - 50 edges
8. `23. Лаборатория классов и геймдизайна` - 45 edges
9. `SceneSnapshot` - 43 edges
10. `Локальный MCP-интерфейс PathfinderToolkit` - 39 edges

## Surprising Connections (you probably didn't know these)
- `Invoke-TestBuild()` --calls--> `dotnet`  [INFERRED]
  checks/BlueprintIdTests.ps1 → .mcp.json
- `Invoke-RecipePreview()` --calls--> `dotnet`  [INFERRED]
  checks/RecipeTests.ps1 → .mcp.json
- `Invoke-DialogCheck()` --calls--> `dotnet`  [INFERRED]
  checks/DialogCheck.ps1 → .mcp.json
- `Invoke-StageTool()` --calls--> `dotnet`  [INFERRED]
  checks/RecipeLive.ps1 → .mcp.json
- `Invoke-RecipeV2Preflight()` --calls--> `dotnet`  [INFERRED]
  checks/RunRecipe.ps1 → .mcp.json

## Import Cycles
- None detected.

## Communities (135 total, 41 thin omitted)

### Community 0 - "src/Bridge/UiControl.cs"
Cohesion: 0.07
Nodes (5): Control, View, ActionState, StoryProbe, RestObserver

### Community 1 - "checks/fixtures/TestCompanionV2/Entry.cs"
Cohesion: 0.06
Nodes (6): Entry, JoinParty, Entry, JoinParty, Entry, TokenVisualComponent

### Community 2 - "checks/StoryAtlasIndexTests.py"
Cohesion: 0.06
Nodes (5): write(), StoryAtlasCliTests, materialize_fixture(), StoryAtlasIndexTests, Лаборатория классов и геймдизайна (WotR и Kingmaker)

### Community 3 - "03. Автономный тест мода"
Cohesion: 0.06
Nodes (34): Read-Units(), Test-AreaUnits(), Invoke-TestBuild(), Assert-CompanionLog(), Read-MeetingDialog(), Test-CompanionChoice(), Test-CompanionRoster(), Invoke-McpTool() (+26 more)

### Community 4 - "src/Wire.cs"
Cohesion: 0.03
Nodes (67): Wire, adapter, answerLists, answers, area, arg, assetBounds, assetDetail (+59 more)

### Community 5 - "11. Доступ агентов к игровой базе"
Cohesion: 0.10
Nodes (51): Журнал проверок, Источники Unity-ресурсов, 11. Доступ агентов к игровой базе, 13. Рецепты и диагностика модов, 19. Диалоги, квесты и отношения, 20. Контрольные точки и проверка маршрутов, 22. Совместимость сохранений между версиями мода, 25. Сюжетный атлас диалогов и квестов (+43 more)

### Community 6 - "02. Изоляция и загрузка"
Cohesion: 0.11
Nodes (33): Send-Bridge(), Wait-BridgeState(), Invoke-KmSession(), Send-Km(), Wait-Km(), Get-KmBaseline(), Import-KmSlot(), Move-KmSidecar() (+25 more)

### Community 7 - "12. Механики, персонажи и ресурсы"
Cohesion: 0.10
Nodes (51): 12. Механики, персонажи и ресурсы, 23. Лаборатория классов и геймдизайна, 11.2.1 · Единый поиск по локальным источникам, 11.2.3 · Обнаружение базы из проектов модов, 12.1.1 · Способности, заклинания и эффекты, 12.1.2 · Прогрессии персонажей и требования, 12.1.3 · Предметы, оружие и зачарования, 12.1.4 · Противники и выбор действий ИИ (+43 more)

### Community 8 - "src/Metadata/story_atlas_ui/app.js"
Cohesion: 0.13
Nodes (47): api(), applyAccent(), applyDensity(), applyLang(), applySidebar(), applyTheme(), applyZoom(), buildMacroMapSvg() (+39 more)

### Community 9 - "04. Интерфейс агента"
Cohesion: 0.13
Nodes (37): Send-Rpc(), Test-McpEntry(), Pathfinder Toolkit, Pathfinder Toolkit · Память проекта, WotR · протокол наблюдения v1, Как вести задачи, Досье спутника, Проектные решения (+29 more)

### Community 10 - "09. Интерактивный браузер блюпринтов"
Cohesion: 0.11
Nodes (48): Дорожная карта, Форматы блюпринтов WotR и Kingmaker, 09. Интерактивный браузер блюпринтов, 14. Наблюдение за объектами WotR, 15. Управление персонажем и камерой, 16. Лаборатория 3D-моделей, 17. Объекты в существующих областях, 18. Независимый спутник WotR (+40 more)

### Community 11 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.17
Nodes (5): ToolkitErrorException, Code, Details, ToolkitEngine, RepoRoot

### Community 12 - "src/Story/SaveRanker.cs"
Cohesion: 0.06
Nodes (38): BranchTargetSpec, alternativeGroups, campaign, irreversiblePoints, requiredConditions, schemaVersion, targetAnswerGuid, unknownConditions (+30 more)

### Community 13 - "src/Story/BlueprintIndex.cs"
Cohesion: 0.07
Nodes (29): BlueprintEntry, FullPath, Guid, Name, RelativePath, TypeName, BlueprintIndex, CacheDoc (+21 more)

### Community 14 - "src/Mcp/RecipeCatalog.cs"
Cohesion: 0.13
Nodes (9): FieldRef, Recipe, RecipeCatalog, RecipePlan, verifyAtRuntime, RecipeStep, RecipeTargetMod, UiSelector (+1 more)

### Community 15 - "src/Wire.cs"
Cohesion: 0.04
Nodes (45): UiElementInfo, activeInHierarchy, activeSelf, anchoredX, anchoredY, canvasRenderMode, canvasScaleFactor, childCount (+37 more)

### Community 16 - "src/Metadata/class_registry.py"
Cohesion: 0.09
Nodes (28): check_missing(), graph_shape(), sources(), sqlite_shape(), survey(), build(), read_dll(), search() (+20 more)

### Community 17 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.15
Nodes (5): SceneSnapshot, SavedEquipmentSlot, guid, occupied, slot

### Community 18 - "src/Metadata/companion.py"
Cohesion: 0.11
Nodes (28): managed(), camelia_recruitment(), catalog(), dossier(), guides(), normalize(), render(), romance_meta() (+20 more)

### Community 19 - "recipes/recipe-v2.schema.json"
Cohesion: 0.05
Nodes (40): const, additionalProperties, type, pattern, type, type, pattern, type (+32 more)

### Community 20 - "checks/StoryAtlasViewerTests.cjs"
Cohesion: 0.06
Nodes (26): assert, file(), fs, main(), path, root, assert, { chromium } (+18 more)

### Community 21 - "src/Metadata/dialog_builder.py"
Cohesion: 0.13
Nodes (22): check_vanilla_conflicts(), cs_ident(), cs_str(), _emit_actions_expr(), _emit_conditions_expr(), emit_csharp(), _emit_cue_selection_expr(), JsonLineParser (+14 more)

### Community 22 - "src/Metadata/patch_map.py"
Cohesion: 0.10
Nodes (27): analyze_owlcat_patches(), build_harmony_targets_and_overlaps(), build_patch_map(), check_environment(), _check_injections(), _collect_patch_field_ops(), default_omm_dir(), default_omm_settings() (+19 more)

### Community 23 - "src/Story/ConditionModels.cs"
Cohesion: 0.10
Nodes (21): BranchTracer, ConditionNode, children, currentDialog, etudeStates, exceptSpecifiedValues, flagValues, kind (+13 more)

### Community 24 - "src/Story/SaveRanker.cs"
Cohesion: 0.06
Nodes (35): ConditionDiff, actual, expected, kind, not, targetGuid, targetName, ExcludedSaveInfo (+27 more)

### Community 25 - "src/Metadata/story_atlas.py"
Cohesion: 0.13
Nodes (31): act_tag_for(), blueprints_revision(), build(), build_analytical_views(), check_conflicts(), _exit_code(), export_markdown(), extract_attrs() (+23 more)

### Community 26 - "src/Story/ConditionModels.cs"
Cohesion: 0.06
Nodes (35): BranchMap, alternativeGroups, ancestry, answerGuid, answerName, answerPath, availableExample, blockedExample (+27 more)

### Community 27 - "checks/DiscoveryCheck.py"
Cohesion: 0.09
Nodes (20): main(), compare(), rpc(), compare(), session(), call(), rpc(), state() (+12 more)

### Community 28 - "src/Client/Client.csproj"
Cohesion: 0.12
Nodes (8): PathfinderToolkit.Mcp, PathfinderToolkit.Story, net8.0-windows, Microsoft.NET.Sdk, net8.0-windows, Microsoft.NET.Sdk, net8.0-windows, Microsoft.NET.Sdk

### Community 29 - "checks/BlueprintDiffTests.py"
Cohesion: 0.11
Nodes (17): check(), inspect(), mesh(), BladeTests, main(), make_agate_dump(), make_runtime_agate_data(), make_test_index() (+9 more)

### Community 30 - "src/Bridge/AssetProbe.cs"
Cohesion: 0.14
Nodes (3): TokenCheck, PfKitEval, AssetProbe

### Community 31 - "recipes/request.schema.json"
Cohesion: 0.06
Nodes (31): additionalProperties, oneOf, const, properties, recipeId, revision, saveId, timeoutSeconds (+23 more)

### Community 32 - "src/Metadata/story_atlas_ui/graph.js"
Cohesion: 0.17
Nodes (29): buildTopology(), computeLayout(), computeRootPaths(), computeVisibility(), el(), formatEdgeBadge(), getNodeBadges(), measureNode() (+21 more)

### Community 33 - "checks/fixtures/TestCompanionV2/TestCompanionV2.csproj"
Cohesion: 0.11
Nodes (4): net48, Microsoft.NET.Sdk, PathfinderToken, PathfinderTestCompanion

### Community 34 - "src/Mcp/Models.cs"
Cohesion: 0.09
Nodes (21): RunRecord, cancelRequestedUtc, createdUtc, directory, error, maxAttempts, negative, owner (+13 more)

### Community 35 - "recipes/request-v2.schema.json"
Cohesion: 0.06
Nodes (30): additionalProperties, oneOf, const, properties, recipeId, revision, saveId, timeoutSeconds (+22 more)

### Community 36 - "checks/ControlCheck.ps1"
Cohesion: 0.11
Nodes (16): Get-HeroPosition(), Invoke-Action(), Invoke-Drive(), Read-Pose(), Invoke-DialogCheck(), Compare-StoryCopies(), Invoke-StorySession(), Run-BreakRomanceBody() (+8 more)

### Community 37 - "src/Metadata/blueprint_diff.py"
Cohesion: 0.14
Nodes (19): add_light(), dist_to_seg(), render_view(), _build_provenance(), compare_snapshot(), _diff_components(), comp_key(), match_unmatched() (+11 more)

### Community 38 - "checks/StoryAtlasSaveTests.py"
Cohesion: 0.11
Nodes (11): main(), make_save(), one(), require(), snapshot(), sha256_file(), StoryAtlasSaveTests, ev() (+3 more)

### Community 39 - "src/Story/RecipeValidator.cs"
Cohesion: 0.08
Nodes (26): ExpectedChange, guid, kind, state, value, RecipeBaseSave, file, saveId (+18 more)

### Community 40 - "src/Bridge/SaveProfile.cs"
Cohesion: 0.10
Nodes (3): SaveProfile, InputPath, SaveProfile

### Community 41 - "checks/CompanionMigration.ps1"
Cohesion: 0.11
Nodes (9): Invoke-DriveAction(), Invoke-McpTool(), Invoke-DriveAction(), Invoke-McpTool(), Send-Mcp(), Эталон спутника 22.1.1, Авторское описание диалогов и сборка блюпринтов WotR (19.1.1), net48 (+1 more)

### Community 42 - "src/Metadata/modcheck.py"
Cohesion: 0.16
Nodes (17): database(), collect(), diagnose(), events(), check(), check_api(), check_harmony(), issue() (+9 more)

### Community 43 - "checks/McpTestClient.ps1"
Cohesion: 0.11
Nodes (7): Call-Tool(), Close-Mcp(), Open-ConfiguredMcp(), Send-Rpc(), Invoke-StageTool(), Invoke-RecipePreview(), Проверки состояния WotR

### Community 44 - "src/Metadata/story_viewer.py"
Cohesion: 0.16
Nodes (14): create_server(), dispatch(), _game_status(), main(), _open_ro(), _pick_title(), query_act_items(), query_dialog_graph() (+6 more)

### Community 45 - "checks/Graph.py"
Cohesion: 0.09
Nodes (5): audit(), page(), build(), main(), write_dependencies()

### Community 46 - "src/Metadata/blueprints.py"
Cohesion: 0.17
Nodes (18): _load_dump_entry(), build(), decode(), files(), linked(), neighbors(), objects(), query() (+10 more)

### Community 47 - "00. Среда разработки"
Cohesion: 0.15
Nodes (14): 00.3.1 · Локальные артефакты на 22.12.2026, Ресурсы, модели и иконки WotR · Этап 06, 00. Среда разработки, 06. Собственные модели и иконки, 00.1.2 · Инструменты разработки, 00.2.1 · Жетон из Sculta в Blender, 00.2.2 · Проверка геометрии в двух Unity, 00.3.1 · Инвентаризация локальных артефактов (+6 more)

### Community 48 - "checks/RunRecipe.ps1"
Cohesion: 0.20
Nodes (17): Compare-RecipeOrder(), Compare-RecipeValues(), Get-RecipeFieldValue(), Invoke-RecipeSteps(), Test-RecipeDeadline(), Test-RecipeNumber(), Test-RecipeStepProp(), Test-Reply() (+9 more)

### Community 49 - "checks/StoryAtlasAcceptance.py"
Cohesion: 0.16
Nodes (12): measure(), peak_memory(), cli_story(), main(), mcp_story(), rpc(), sha256_file(), strip_ephemeral() (+4 more)

### Community 52 - "recipes/recipe.schema.json"
Cohesion: 0.10
Nodes (20): const, additionalProperties, not, pattern, type, oneOf, const, properties (+12 more)

### Community 53 - "src/Wire.cs"
Cohesion: 0.10
Nodes (19): AreaProbe, AreaPage, frame, issue, items, next, skipped, snapshot (+11 more)

### Community 54 - ".github/workflows/offline.yml"
Cohesion: 0.10
Nodes (19): jobs, offline, name, runs-on, steps, timeout-minutes, on, pull_request (+11 more)

### Community 55 - "src/Metadata/story_atlas_query.py"
Cohesion: 0.34
Nodes (15): check_revision(), clip_text(), export_markdown(), make_cursor_token(), _mermaid_label(), parse_cursor(), pick_texts(), query_catalog() (+7 more)

### Community 57 - "src/Metadata/progressions.py"
Cohesion: 0.19
Nodes (14): _annotate_grant(), _bp_root_dir(), build_progression_index(), default_progression_path(), diff_class_and_archetype(), _emit(), _extract_level_entries(), _load_doc() (+6 more)

### Community 58 - "src/Metadata/story_atlas_ui/inspector.js"
Cohesion: 0.26
Nodes (18): buildHookSnippet(), collectNodeStateRefs(), walkAct(), walkCond(), createInspector(), onRefClick(), renderActionList(), renderBody() (+10 more)

### Community 59 - "src/Bridge/Entry.cs"
Cohesion: 0.13
Nodes (3): Entry, Request, ModProbe

### Community 60 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.11
Nodes (18): StoredSnapshot, adapter, area, areaFrame, areaUnits, bridgeBuild, bridgeHash, capturedAtUtc (+10 more)

### Community 61 - "src/Metadata/update_impact.py"
Cohesion: 0.22
Nodes (14): api_track_key(), capture_snapshot(), compare_snapshots(), default_baseline_path(), _emit_json(), _extract_consumers_from_patch_map(), _inspect_api_db(), _inspect_bp_db() (+6 more)

### Community 64 - "src/Metadata/story_atlas_save.py"
Cohesion: 0.23
Nodes (10): check_etude_conflicts(), eval_ast(), eval_atom(), evaluate_dialog_node(), _flip(), _linked(), load_save_state(), read_set() (+2 more)

### Community 65 - "src/Story/SaveComparer.cs"
Cohesion: 0.12
Nodes (17): SaveComparisonReport, diffs, equal, etudeCountA, etudeCountB, excludedVolatileFields, fileA, fileB (+9 more)

### Community 66 - "src/Wire.cs"
Cohesion: 0.12
Nodes (17): BlueprintSnapshot, assembly, components, dataJson, evidence, found, guid, inPack (+9 more)

### Community 68 - "src/Bridge/BlueprintProbe.cs"
Cohesion: 0.21
Nodes (4): SafeSharedStringConverter, CanRead, SafeUnityObjectConverter, CanRead

### Community 69 - "src/Metadata/story_atlas.py"
Cohesion: 0.22
Nodes (14): classify_condition(), condition_target_and_params(), decode_doc(), extract_action_target_and_params(), extract_guid(), extract_node_details(), add_cue_selection(), add_ref_list() (+6 more)

### Community 72 - "08. Конструктор тестовых сценариев"
Cohesion: 0.27
Nodes (14): 08. Конструктор тестовых сценариев, 10. Автоматические проверки боевых механик, 08.1.1 · Версия рецепта и два примера, 08.1.2 · Каталог и предварительная проверка рецептов, 08.2.1 · Выполнение рецепта из CLI на изолированной копии, 08.2.2 · Запуск рецептов через существующий MCP, 08.3.1 · Две живые проверки без изменения моста, 10.1.1 · Воспроизводимая сцена и правила проверки (+6 more)

### Community 74 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.15
Nodes (12): SavedPartyMember, activatableAbilities, buffs, equipment, guid, handSet, instance, name (+4 more)

### Community 75 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): EtudeInfo, activationConditions, conflictingGroups, cycleDetected, guid, linkedAreaPartGuid, linkedAreaPartName, linkedAreaPartPath (+5 more)

### Community 76 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): ParentStep, alignmentRequirement, cycleDetected, guid, mythicRequirement, name, nodeConditions, path (+5 more)

### Community 79 - "src/Wire.cs"
Cohesion: 0.17
Nodes (12): PartyMember, activatableAbilities, buffs, equipment, guid, handSet, instance, name (+4 more)

### Community 80 - "src/Wire.cs"
Cohesion: 0.17
Nodes (12): UnitStateSnapshot, activatableAbilities, buffs, guid, instance, issues, matchedCount, name (+4 more)

### Community 81 - "01. Связь с WotR"
Cohesion: 0.33
Nodes (10): Invoke-BridgeSmoke(), Read-BridgeStatus(), Wait-BridgeMenu(), 01. Связь с WotR, 01.1.1 · Когда меню действительно готово, 01.1.2 · Разделить клиент и игровой мод, 01.1.3 · Канал связи и главный поток, 01.2.1 · Запуск только своей сборки (+2 more)

### Community 83 - "checks/UpdateImpactTests.py"
Cohesion: 0.51
Nodes (4): make_api_db(), make_bp_db(), make_patch_map(), UpdateImpactTests

### Community 84 - "src/Metadata/progress.js"
Cohesion: 0.40
Nodes (10): groupsByKind, hasSave(), recorded(), recordProgress(), refreshProgress(), stepState(), summaryProgress(), valueText() (+2 more)

### Community 85 - "src/Wire.cs"
Cohesion: 0.18
Nodes (11): UnitActivatableAbilityInfo, buffGuid, guid, hasIcon, iconId, iconName, isAvailable, isCustomIcon (+3 more)

### Community 86 - "src/Wire.cs"
Cohesion: 0.18
Nodes (11): UnitPortraitInfo, blueprintGuid, customId, hasSmallSprite, id, isCustom, smallSpriteId, smallSpriteName (+3 more)

### Community 87 - "src/Mcp/DetachedProcess.cs"
Cohesion: 0.38
Nodes (3): DetachedProcess, PROCESS_INFORMATION, STARTUPINFO

### Community 88 - "src/Metadata/Metadata.csproj"
Cohesion: 0.22
Nodes (4): net8.0, dnlib (3.1.0), Microsoft.NET.Sdk, PatchTargetSpec

### Community 89 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.20
Nodes (10): SavedUnit, active, guid, instance, orientation, originalGuid, playerFaction, x (+2 more)

### Community 90 - "src/Wire.cs"
Cohesion: 0.20
Nodes (10): BlueprintComponentInfo, assembly, disabled, index, modId, modVersion, name, type (+2 more)

### Community 91 - "src/Wire.cs"
Cohesion: 0.20
Nodes (10): ModStateInfo, active, assemblyName, assemblyVersion, dllSha256, enabled, found, id (+2 more)

### Community 94 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.22
Nodes (9): FreshnessState, activeSession, areaMatches, currentFrame, currentState, processAlive, sameSession, stale (+1 more)

### Community 95 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.22
Nodes (9): ToolError, code, details, message, ToolResult, data, error, ok (+1 more)

### Community 96 - "src/Metadata/save_panel.js"
Cohesion: 0.25
Nodes (6): clearSave, commitSave(), drawSave(), message, panel, pick

### Community 98 - "checks/StoryAtlasWebTests.py"
Cohesion: 0.32
Nodes (4): http_get(), http_post(), run_viewer(), StoryAtlasWebTests

### Community 99 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.25
Nodes (6): SavedParty, count, heroId, issues, portraits, roster

### Community 100 - "src/Metadata/story_atlas_ui/save_overlay.js"
Cohesion: 0.43
Nodes (6): compareDialogNode(), evalAst(), walk(), evalAtom(), evaluateDialogNode(), flip()

### Community 101 - "checks/ClassRegistryTests.py"
Cohesion: 0.48
Nodes (3): ClassRegistryTests, _make_bp_db(), _write_bp()

### Community 103 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.29
Nodes (6): SavedArea, bridgeSnapshot, issue, items, skipped, total

### Community 106 - "src/Wire.cs"
Cohesion: 0.29
Nodes (7): BlueprintEvidence, assembly, detail, kind, modId, modVersion, typeName

### Community 107 - "src/Wire.cs"
Cohesion: 0.29
Nodes (7): UnitBuffInfo, guid, hasIcon, iconId, iconName, isCustomIcon, name

### Community 111 - "src/Mcp/RecipeCatalog.cs"
Cohesion: 0.33
Nodes (6): FieldKind, Bool, Guid, Int, Number, String

### Community 112 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.33
Nodes (6): BridgeSessionInfo, Hash, Key, Pid, SaveId, StartTicks

### Community 113 - "checks/UnityResourceSurvey.py"
Cohesion: 0.60
Nodes (3): main(), manifest(), references()

### Community 116 - "src/Wire.cs"
Cohesion: 0.50
Nodes (4): EquipmentSlot, guid, occupied, slot

## Knowledge Gaps
- **655 isolated node(s):** `name`, `branches`, `branches`, `contents`, `runs-on` (+650 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1024 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **41 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Журнал проверок` connect `11. Доступ агентов к игровой базе` to `checks/StoryAtlasIndexTests.py`, `03. Автономный тест мода`, `02. Изоляция и загрузка`, `12. Механики, персонажи и ресурсы`, `04. Интерфейс агента`, `09. Интерактивный браузер блюпринтов`, `src/Metadata/class_registry.py`, `src/Metadata/companion.py`, `checks/StoryAtlasViewerTests.cjs`, `src/Metadata/dialog_builder.py`, `src/Metadata/patch_map.py`, `src/Metadata/story_atlas.py`, `checks/DiscoveryCheck.py`, `src/Client/Client.csproj`, `checks/BlueprintDiffTests.py`, `src/Metadata/story_atlas_ui/graph.js`, `checks/fixtures/TestCompanionV2/TestCompanionV2.csproj`, `checks/ControlCheck.ps1`, `src/Metadata/blueprint_diff.py`, `checks/StoryAtlasSaveTests.py`, `src/Story/RecipeValidator.cs`, `checks/CompanionMigration.ps1`, `src/Metadata/modcheck.py`, `checks/McpTestClient.ps1`, `src/Metadata/story_viewer.py`, `checks/Graph.py`, `src/Metadata/blueprints.py`, `00. Среда разработки`, `checks/RunRecipe.ps1`, `checks/StoryAtlasAcceptance.py`, `src/Bridge/Bridge.csproj`, `src/Metadata/story_atlas_query.py`, `src/Bridge/AbilityControl.cs`, `src/Metadata/progressions.py`, `src/Metadata/story_atlas_ui/inspector.js`, `src/Metadata/update_impact.py`, `src/Metadata/story_atlas_save.py`, `checks/TokenCheck.cs`, `08. Конструктор тестовых сценариев`, `src/Bridge/Info.json`, `01. Связь с WotR`, `src/Metadata/Metadata.csproj`, `src/Metadata/story_atlas_ui/save_overlay.js`, `checks/UnityResourceSurvey.py`?**
  _High betweenness centrality (0.022) - this node is a cross-community bridge._
- **What connects `name`, `branches`, `branches` to the rest of the system?**
  _655 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `src/Bridge/UiControl.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.06887366818873668 - nodes in this community are weakly interconnected._
- **Why does `07.1.2 · Отдельный адаптер Kingmaker` connect `02. Изоляция и загрузка` to `src/Bridge/AbilityControl.cs`, `04. Интерфейс агента`, `src/Client/Client.csproj`, `src/Bridge/Info.json`?**
  _High betweenness centrality (0.017) - this node is a cross-community bridge._
- **Should `checks/fixtures/TestCompanionV2/Entry.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.056338028169014086 - nodes in this community are weakly interconnected._
- **Why does `07.1.1 · Карта различий Kingmaker` connect `02. Изоляция и загрузка` to `04. Интерфейс агента`?**
  _High betweenness centrality (0.014) - this node is a cross-community bridge._
- **Should `checks/StoryAtlasIndexTests.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06128364389233954 - nodes in this community are weakly interconnected._
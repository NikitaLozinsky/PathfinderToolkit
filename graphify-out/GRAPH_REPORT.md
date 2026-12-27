# Graph Report - PathfinderToolkit  (2026-12-27)

## Навигация по проекту

Откройте [граф проекта](graph.html), найдите номер задачи через поиск и выберите узел для просмотра связей. В [диаграммах по этапам](DEPENDENCIES.md) стрелки ведут от карточки к необходимым условиям. В JSON это рёбра `depends_on`.

[Сводка](../tasks/README.md) · [Дорожная карта](../ROADMAP.md) · [Код Bridge](../src/Bridge/Entry.cs) · [Клиент](../src/Client/Program.cs)

Состояние карточек и зависимости читаются из Markdown. Структура кода получена из AST Graphify. Архитектурные соответствия между этапами и реализацией помечены INFERRED. Файл checks/token.sculta представлен только ссылкой из Model.ps1. Для обновления запустите `./checks/Graph.ps1` в корне проекта после проверки статусов.

## Corpus Check
- 489 files · ~349,746 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 9 file(s) not represented in the graph (top: (none) 4, .pyw 3, .props 1)

## Summary
- 2898 nodes · 7520 edges · 135 communities (96 shown, 39 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 360 edges (avg confidence: 0.78)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- checks/StoryAtlasIndexTests.py
- src/Metadata/progressions.py
- 04. Интерфейс агента
- src/Bridge/UiControl.cs
- checks/fixtures/TestCompanionV2/Entry.cs
- src/Wire.cs
- src/Metadata/dialog_builder.py
- src/Mcp/SceneSnapshot.cs
- 14. Наблюдение за объектами WotR
- 03. Автономный тест мода
- 02. Изоляция и загрузка
- src/Metadata/story_atlas_ui/app.js
- src/Mcp/RecipeCatalog.cs
- src/Metadata/class_evidence.py
- src/Story/SaveRanker.cs
- src/Wire.cs
- src/Story/BlueprintIndex.cs
- src/Mcp/ToolkitEngine.cs
- recipes/recipe-v2.schema.json
- src/Client/Client.csproj
- checks/StoryAtlasViewerTests.cjs
- 00. Среда разработки
- 23. Лаборатория классов и геймдизайна
- src/Metadata/patch_map.py
- src/Metadata/story_atlas.py
- 07. Поддержка Kingmaker
- src/Story/ConditionModels.cs
- checks/StoryAtlasAcceptance.py
- checks/ProgressionsTests.py
- src/Bridge/AssetProbe.cs
- recipes/request.schema.json
- src/Metadata/story_atlas_ui/graph.js
- checks/Graph.py
- checks/fixtures/TestCompanionV2/TestCompanionV2.csproj
- recipes/request-v2.schema.json
- 11. Доступ агентов к игровой базе
- src/Metadata/blueprint_diff.py
- checks/CompanionMigration.ps1
- checks/ControlCheck.ps1
- src/Metadata/story_viewer.py
- src/Metadata/refresh.py
- src/Bridge/SaveProfile.cs
- checks/StoryAtlasSaveTests.py
- src/Story/RecipeValidator.cs
- src/Story/SaveComparer.cs
- checks/RunRecipe.ps1
- src/Bridge/Bridge.csproj
- src/Bridge/UiProbe.cs
- src/Wire.cs
- recipes/recipe.schema.json
- src/Metadata/blueprints.py
- src/Story/SaveRanker.cs
- .github/workflows/offline.yml
- src/Metadata/story_atlas_query.py
- src/Story/ConditionModels.cs
- src/Story/RecipeValidator.cs
- src/Mcp/McpServer.cs
- src/Metadata/companion.py
- src/Mcp/SceneSnapshot.cs
- src/Metadata/story_atlas_ui/inspector.js
- src/Mcp/Models.cs
- src/Metadata/update_impact.py
- checks/ModCheckTests.py
- src/Mcp/Models.cs
- src/Metadata/story_atlas_save.py
- src/Wire.cs
- checks/DialogBuilderTests.py
- src/Bridge/BlueprintProbe.cs
- src/Metadata/modcheck.py
- src/Bridge/TokenProbe.cs
- src/Metadata/story_atlas.py
- src/Story/SaveRanker.cs
- src/Bridge/PartyProbe.cs
- src/Mcp/SceneSnapshot.cs
- src/Wire.cs
- src/Story/ConditionModels.cs
- src/Story/ConditionModels.cs
- src/Bridge/BlueprintProbe.cs
- checks/StoryAtlasBenchmark.py
- src/Mcp/PathGuard.cs
- src/Wire.cs
- src/Wire.cs
- checks/PatchMapTests.py
- checks/UpdateImpactTests.py
- src/Metadata/progress.js
- src/Wire.cs
- src/Wire.cs
- checks/BladeAssets.py
- src/Mcp/DetachedProcess.cs
- src/Metadata/Metadata.csproj
- src/Mcp/SceneSnapshot.cs
- src/Wire.cs
- src/Story/SaveRanker.cs
- src/Bridge/Entry.cs
- src/Mcp/SceneSnapshot.cs
- src/Mcp/ToolkitEngine.cs
- src/Metadata/save_panel.js
- checks/BlueprintIndexTests.py
- checks/StoryAtlasWebTests.py
- src/Metadata/story_atlas_ui/save_overlay.js
- checks/ClassCombatTests.py
- checks/ClassRegistryTests.py
- checks/unity/PfKitAssetBuild.cs
- src/Metadata/story_viewer.py
- src/Metadata/viewer.py
- src/Wire.cs
- src/Wire.cs
- checks/ClassEvidenceTests.py
- src/Bridge/BlueprintProbe.cs
- src/Mcp/RecipeCatalog.cs
- checks/DialogEditorTests.py
- src/Bridge/BlueprintProbe.cs
- checks/BridgeSmoke.ps1
- src/Wire.cs
- src/Kingmaker/Kingmaker.csproj
- tasks/graph/DEPENDENCIES.md

## God Nodes (most connected - your core abstractions)
1. `Журнал проверок` - 277 edges
2. `Pathfinder Toolkit · Память проекта` - 145 edges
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
- `Invoke-RecipePreview()` --calls--> `dotnet`  [INFERRED]
  checks/RecipeTests.ps1 → .mcp.json
- `Invoke-DialogCheck()` --calls--> `dotnet`  [INFERRED]
  checks/DialogCheck.ps1 → .mcp.json
- `Invoke-StageTool()` --calls--> `dotnet`  [INFERRED]
  checks/RecipeLive.ps1 → .mcp.json

## Import Cycles
- None detected.

## Communities (135 total, 39 thin omitted)

### Community 0 - "checks/StoryAtlasIndexTests.py"
Cohesion: 0.05
Nodes (5): changes(), write(), StoryAtlasCliTests, materialize_fixture(), StoryAtlasIndexTests

### Community 1 - "src/Metadata/progressions.py"
Cohesion: 0.05
Nodes (45): ClassLabTests, MechanicsTests, report(), references(), compare(), main(), replay(), requirements() (+37 more)

### Community 2 - "04. Интерфейс агента"
Cohesion: 0.09
Nodes (57): Send-Rpc(), Test-McpEntry(), Pathfinder Toolkit · Память проекта, Форматы блюпринтов WotR и Kingmaker, Реестр идентификаторов модификации, WotR · протокол наблюдения v1, Замысел класса · защитник за счёт парирований, Досье классов и обработчики движка (+49 more)

### Community 3 - "src/Bridge/UiControl.cs"
Cohesion: 0.07
Nodes (5): Control, View, ActionState, StoryProbe, RestObserver

### Community 4 - "checks/fixtures/TestCompanionV2/Entry.cs"
Cohesion: 0.06
Nodes (6): Entry, JoinParty, Entry, JoinParty, Entry, TokenVisualComponent

### Community 5 - "src/Wire.cs"
Cohesion: 0.03
Nodes (67): Wire, adapter, answerLists, answers, area, arg, assetBounds, assetDetail (+59 more)

### Community 6 - "src/Metadata/dialog_builder.py"
Cohesion: 0.08
Nodes (28): check_vanilla_conflicts(), cs_ident(), cs_str(), _emit_actions_expr(), _emit_conditions_expr(), emit_csharp(), _emit_cue_selection_expr(), JsonLineParser (+20 more)

### Community 7 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.07
Nodes (23): SceneSnapshot, BridgeSessionInfo, Hash, Key, Pid, SaveId, StartTicks, SavedArea (+15 more)

### Community 8 - "14. Наблюдение за объектами WotR"
Cohesion: 0.08
Nodes (61): Дорожная карта, Независимый спутник WotR · минимальный состав, 14. Наблюдение за объектами WotR, 15. Управление персонажем и камерой, 16. Лаборатория 3D-моделей, 17. Объекты в существующих областях, 18. Независимый спутник WotR, 19. Диалоги, квесты и отношения (+53 more)

### Community 9 - "03. Автономный тест мода"
Cohesion: 0.08
Nodes (32): Read-Units(), Test-AreaUnits(), Assert-CompanionLog(), Read-MeetingDialog(), Test-CompanionChoice(), Test-CompanionRoster(), Invoke-McpTool(), Send-Mcp() (+24 more)

### Community 10 - "02. Изоляция и загрузка"
Cohesion: 0.10
Nodes (35): Send-Bridge(), Wait-BridgeState(), Invoke-KmSession(), Send-Km(), Wait-Km(), Get-KmBaseline(), Import-KmSlot(), Move-KmSidecar() (+27 more)

### Community 11 - "src/Metadata/story_atlas_ui/app.js"
Cohesion: 0.13
Nodes (47): api(), applyAccent(), applyDensity(), applyLang(), applySidebar(), applyTheme(), applyZoom(), buildMacroMapSvg() (+39 more)

### Community 12 - "src/Mcp/RecipeCatalog.cs"
Cohesion: 0.13
Nodes (9): FieldRef, Recipe, RecipeCatalog, RecipePlan, verifyAtRuntime, RecipeStep, RecipeTargetMod, UiSelector (+1 more)

### Community 13 - "src/Metadata/class_evidence.py"
Cohesion: 0.08
Nodes (26): audit(), page(), check_missing(), graph_shape(), sources(), sqlite_shape(), survey(), _emit() (+18 more)

### Community 14 - "src/Story/SaveRanker.cs"
Cohesion: 0.06
Nodes (38): BranchTargetSpec, alternativeGroups, campaign, irreversiblePoints, requiredConditions, schemaVersion, targetAnswerGuid, unknownConditions (+30 more)

### Community 15 - "src/Wire.cs"
Cohesion: 0.04
Nodes (45): UiElementInfo, activeInHierarchy, activeSelf, anchoredX, anchoredY, canvasRenderMode, canvasScaleFactor, childCount (+37 more)

### Community 16 - "src/Story/BlueprintIndex.cs"
Cohesion: 0.10
Nodes (15): BlueprintEntry, FullPath, Guid, Name, RelativePath, TypeName, BlueprintIndex, CacheDoc (+7 more)

### Community 17 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.20
Nodes (5): ToolkitErrorException, Code, Details, ToolkitEngine, RepoRoot

### Community 18 - "recipes/recipe-v2.schema.json"
Cohesion: 0.05
Nodes (40): const, additionalProperties, type, pattern, type, type, pattern, type (+32 more)

### Community 19 - "src/Client/Client.csproj"
Cohesion: 0.11
Nodes (9): PathfinderToolkit.Mcp, PathfinderToolkit.Story, net8.0-windows, Microsoft.NET.Sdk, net8.0-windows, Microsoft.NET.Sdk, StoryJson, net8.0-windows (+1 more)

### Community 20 - "checks/StoryAtlasViewerTests.cjs"
Cohesion: 0.06
Nodes (26): assert, file(), fs, main(), path, root, assert, { chromium } (+18 more)

### Community 21 - "00. Среда разработки"
Cohesion: 0.12
Nodes (27): Pathfinder Toolkit, 00.3.1 · Локальные артефакты на 22.12.2026, Ресурсы, модели и иконки WotR · Этап 06, Как вести задачи, НОМЕР · Название, Рабочее окружение, 00. Среда разработки, 01. Связь с WotR (+19 more)

### Community 22 - "23. Лаборатория классов и геймдизайна"
Cohesion: 0.14
Nodes (38): 23. Лаборатория классов и геймдизайна, 12.1.1 · Способности, заклинания и эффекты, 12.1.2 · Прогрессии персонажей и требования, 23.1.1 · Реестр игровых классов и границы охвата, 23.1.2 · Источники и достоверность выводов о классе, 23.1.3 · Паспорт классовой книги заклинаний, 23.1.4 · Структурное досье класса, 23.1.5 · Проверка полноты досье обеих игр (+30 more)

### Community 23 - "src/Metadata/patch_map.py"
Cohesion: 0.10
Nodes (27): analyze_owlcat_patches(), build_harmony_targets_and_overlaps(), build_patch_map(), check_environment(), _check_injections(), _collect_patch_field_ops(), default_omm_dir(), default_omm_settings() (+19 more)

### Community 24 - "src/Metadata/story_atlas.py"
Cohesion: 0.12
Nodes (32): act_tag_for(), blueprints_revision(), build(), build_analytical_views(), check_conflicts(), decode_doc(), _exit_code(), export_markdown() (+24 more)

### Community 25 - "07. Поддержка Kingmaker"
Cohesion: 0.09
Nodes (21): Invoke-RecipePreview(), Проверки состояния WotR, 07. Поддержка Kingmaker, 08. Конструктор тестовых сценариев, 10. Автоматические проверки боевых механик, 07.1.1 · Карта различий Kingmaker, 07.1.2 · Отдельный адаптер Kingmaker, 07.2.1 · Независимые сохранения Kingmaker (+13 more)

### Community 26 - "src/Story/ConditionModels.cs"
Cohesion: 0.06
Nodes (34): BranchMap, alternativeGroups, ancestry, answerGuid, answerName, answerPath, availableExample, blockedExample (+26 more)

### Community 27 - "checks/StoryAtlasAcceptance.py"
Cohesion: 0.09
Nodes (22): main(), compare(), rpc(), compare(), session(), call(), rpc(), state() (+14 more)

### Community 28 - "checks/ProgressionsTests.py"
Cohesion: 0.11
Nodes (17): main(), make_agate_dump(), make_runtime_agate_data(), make_test_index(), make_wire(), call(), cli(), receive() (+9 more)

### Community 29 - "src/Bridge/AssetProbe.cs"
Cohesion: 0.14
Nodes (3): TokenCheck, PfKitEval, AssetProbe

### Community 30 - "recipes/request.schema.json"
Cohesion: 0.06
Nodes (31): additionalProperties, oneOf, const, properties, recipeId, revision, saveId, timeoutSeconds (+23 more)

### Community 31 - "src/Metadata/story_atlas_ui/graph.js"
Cohesion: 0.17
Nodes (29): buildTopology(), computeLayout(), computeRootPaths(), computeVisibility(), el(), formatEdgeBadge(), getNodeBadges(), measureNode() (+21 more)

### Community 32 - "checks/Graph.py"
Cohesion: 0.09
Nodes (10): build(), main(), write_dependencies(), main(), manifest(), references(), source_type(), collect() (+2 more)

### Community 33 - "checks/fixtures/TestCompanionV2/TestCompanionV2.csproj"
Cohesion: 0.11
Nodes (4): net48, Microsoft.NET.Sdk, PathfinderToken, PathfinderTestCompanion

### Community 34 - "recipes/request-v2.schema.json"
Cohesion: 0.06
Nodes (30): additionalProperties, oneOf, const, properties, recipeId, revision, saveId, timeoutSeconds (+22 more)

### Community 35 - "11. Доступ агентов к игровой базе"
Cohesion: 0.14
Nodes (30): Где искать данные Kingmaker и WotR, Статическая проверка мода до запуска игры, Карта пересечений Harmony и патчей Owlcat, 11. Доступ агентов к игровой базе, 12. Механики, персонажи и ресурсы, 13. Рецепты и диагностика модов, 11.1.1 · Карта локальных индексов обеих игр, 11.1.2 · Проверка чтения метаданных .NET (+22 more)

### Community 36 - "src/Metadata/blueprint_diff.py"
Cohesion: 0.13
Nodes (19): add_light(), dist_to_seg(), render_view(), _build_provenance(), compare_snapshot(), _diff_components(), comp_key(), match_unmatched() (+11 more)

### Community 37 - "checks/CompanionMigration.ps1"
Cohesion: 0.10
Nodes (7): Invoke-TestBuild(), Invoke-DriveAction(), Invoke-McpTool(), Invoke-DriveAction(), Invoke-McpTool(), Send-Mcp(), Эталон спутника 22.1.1

### Community 38 - "checks/ControlCheck.ps1"
Cohesion: 0.11
Nodes (16): Get-HeroPosition(), Invoke-Action(), Invoke-Drive(), Read-Pose(), Invoke-DialogCheck(), Compare-StoryCopies(), Invoke-StorySession(), Run-BreakRomanceBody() (+8 more)

### Community 39 - "src/Metadata/story_viewer.py"
Cohesion: 0.15
Nodes (14): create_server(), dispatch(), _game_status(), main(), _open_ro(), _pick_title(), query_act_items(), query_dialog_graph() (+6 more)

### Community 40 - "src/Metadata/refresh.py"
Cohesion: 0.17
Nodes (19): build(), database(), managed(), read_dll(), search(), add(), inputs(), schema() (+11 more)

### Community 41 - "src/Bridge/SaveProfile.cs"
Cohesion: 0.10
Nodes (3): SaveProfile, InputPath, SaveProfile

### Community 42 - "checks/StoryAtlasSaveTests.py"
Cohesion: 0.12
Nodes (10): main(), make_save(), one(), require(), snapshot(), sha256_file(), StoryAtlasSaveTests, write_zks() (+2 more)

### Community 43 - "src/Story/RecipeValidator.cs"
Cohesion: 0.08
Nodes (26): ExpectedChange, guid, kind, state, value, RecipeBaseSave, file, saveId (+18 more)

### Community 44 - "src/Story/SaveComparer.cs"
Cohesion: 0.11
Nodes (18): SaveComparer, SaveComparisonReport, diffs, equal, etudeCountA, etudeCountB, excludedVolatileFields, fileA (+10 more)

### Community 45 - "checks/RunRecipe.ps1"
Cohesion: 0.20
Nodes (17): Compare-RecipeOrder(), Compare-RecipeValues(), Get-RecipeFieldValue(), Invoke-RecipeSteps(), Test-RecipeDeadline(), Test-RecipeNumber(), Test-RecipeStepProp(), Test-Reply() (+9 more)

### Community 46 - "src/Bridge/Bridge.csproj"
Cohesion: 0.20
Nodes (3): PathfinderToolkit, net48, Microsoft.NET.Sdk

### Community 47 - "src/Bridge/UiProbe.cs"
Cohesion: 0.13
Nodes (4): ComputeOverlapArea(), FindUiObjects(), GetHierarchyPath(), TryGetScreenRect()

### Community 48 - "src/Wire.cs"
Cohesion: 0.10
Nodes (19): AreaProbe, AreaPage, frame, issue, items, next, skipped, snapshot (+11 more)

### Community 49 - "recipes/recipe.schema.json"
Cohesion: 0.10
Nodes (20): const, additionalProperties, not, pattern, type, oneOf, const, properties (+12 more)

### Community 50 - "src/Metadata/blueprints.py"
Cohesion: 0.20
Nodes (17): _load_dump_entry(), build(), decode(), files(), linked(), neighbors(), objects(), query() (+9 more)

### Community 51 - "src/Story/SaveRanker.cs"
Cohesion: 0.10
Nodes (21): ConditionDiff, actual, expected, kind, not, targetGuid, targetName, RankedSaveCandidate (+13 more)

### Community 52 - ".github/workflows/offline.yml"
Cohesion: 0.10
Nodes (19): jobs, offline, name, runs-on, steps, timeout-minutes, on, pull_request (+11 more)

### Community 53 - "src/Metadata/story_atlas_query.py"
Cohesion: 0.34
Nodes (15): check_revision(), clip_text(), export_markdown(), make_cursor_token(), _mermaid_label(), parse_cursor(), pick_texts(), query_catalog() (+7 more)

### Community 54 - "src/Story/ConditionModels.cs"
Cohesion: 0.10
Nodes (20): ConditionNode, children, currentDialog, etudeStates, exceptSpecifiedValues, flagValues, kind, maxValue (+12 more)

### Community 55 - "src/Story/RecipeValidator.cs"
Cohesion: 0.15
Nodes (15): RecipeIssue, code, guid, message, stepId, RecipeValidationResult, baseCopyUnchanged, baseSaveSha256After (+7 more)

### Community 57 - "src/Metadata/companion.py"
Cohesion: 0.19
Nodes (11): camelia_recruitment(), catalog(), dossier(), guides(), normalize(), render(), romance_meta(), roster() (+3 more)

### Community 58 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.11
Nodes (18): StoredSnapshot, adapter, area, areaFrame, areaUnits, bridgeBuild, bridgeHash, capturedAtUtc (+10 more)

### Community 59 - "src/Metadata/story_atlas_ui/inspector.js"
Cohesion: 0.26
Nodes (18): buildHookSnippet(), collectNodeStateRefs(), walkAct(), walkCond(), createInspector(), onRefClick(), renderActionList(), renderBody() (+10 more)

### Community 60 - "src/Mcp/Models.cs"
Cohesion: 0.11
Nodes (17): RunRecord, cancelRequestedUtc, createdUtc, directory, error, maxAttempts, negative, owner (+9 more)

### Community 61 - "src/Metadata/update_impact.py"
Cohesion: 0.22
Nodes (14): api_track_key(), capture_snapshot(), compare_snapshots(), default_baseline_path(), _emit_json(), _extract_consumers_from_patch_map(), _inspect_api_db(), _inspect_bp_db() (+6 more)

### Community 63 - "src/Mcp/Models.cs"
Cohesion: 0.22
Nodes (4): RunStore, RunStoreDocument, runs, schema

### Community 65 - "src/Metadata/story_atlas_save.py"
Cohesion: 0.23
Nodes (10): check_etude_conflicts(), eval_ast(), eval_atom(), evaluate_dialog_node(), _flip(), _linked(), load_save_state(), read_set() (+2 more)

### Community 66 - "src/Wire.cs"
Cohesion: 0.12
Nodes (17): BlueprintSnapshot, assembly, components, dataJson, evidence, found, guid, inPack (+9 more)

### Community 68 - "src/Bridge/BlueprintProbe.cs"
Cohesion: 0.21
Nodes (4): SafeSharedStringConverter, CanRead, SafeUnityObjectConverter, CanRead

### Community 69 - "src/Metadata/modcheck.py"
Cohesion: 0.30
Nodes (13): check(), check_api(), check_harmony(), issue(), check_objects(), exists(), target(), translation() (+5 more)

### Community 72 - "src/Metadata/story_atlas.py"
Cohesion: 0.24
Nodes (13): classify_condition(), condition_target_and_params(), extract_action_target_and_params(), extract_guid(), extract_node_details(), add_cue_selection(), add_ref_list(), add_single_ref() (+5 more)

### Community 73 - "src/Story/SaveRanker.cs"
Cohesion: 0.14
Nodes (14): ExcludedSaveInfo, file, name, reason, reasonCode, sha256, RankReport, campaign (+6 more)

### Community 76 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.15
Nodes (12): SavedPartyMember, activatableAbilities, buffs, equipment, guid, handSet, instance, name (+4 more)

### Community 77 - "src/Wire.cs"
Cohesion: 0.15
Nodes (11): ModProbe, ModStateInfo, active, assemblyName, assemblyVersion, dllSha256, enabled, found (+3 more)

### Community 78 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): EtudeInfo, activationConditions, conflictingGroups, cycleDetected, guid, linkedAreaPartGuid, linkedAreaPartName, linkedAreaPartPath (+5 more)

### Community 79 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): ParentStep, alignmentRequirement, cycleDetected, guid, mythicRequirement, name, nodeConditions, path (+5 more)

### Community 81 - "checks/StoryAtlasBenchmark.py"
Cohesion: 0.27
Nodes (6): measure(), peak_memory(), bench(), main(), measure_game(), peak_memory()

### Community 83 - "src/Wire.cs"
Cohesion: 0.17
Nodes (12): PartyMember, activatableAbilities, buffs, equipment, guid, handSet, instance, name (+4 more)

### Community 84 - "src/Wire.cs"
Cohesion: 0.17
Nodes (12): UnitStateSnapshot, activatableAbilities, buffs, guid, instance, issues, matchedCount, name (+4 more)

### Community 86 - "checks/UpdateImpactTests.py"
Cohesion: 0.51
Nodes (4): make_api_db(), make_bp_db(), make_patch_map(), UpdateImpactTests

### Community 87 - "src/Metadata/progress.js"
Cohesion: 0.40
Nodes (10): groupsByKind, hasSave(), recorded(), recordProgress(), refreshProgress(), stepState(), summaryProgress(), valueText() (+2 more)

### Community 88 - "src/Wire.cs"
Cohesion: 0.18
Nodes (11): UnitActivatableAbilityInfo, buffGuid, guid, hasIcon, iconId, iconName, isAvailable, isCustomIcon (+3 more)

### Community 89 - "src/Wire.cs"
Cohesion: 0.18
Nodes (11): UnitPortraitInfo, blueprintGuid, customId, hasSmallSprite, id, isCustom, smallSpriteId, smallSpriteName (+3 more)

### Community 90 - "checks/BladeAssets.py"
Cohesion: 0.31
Nodes (4): check(), inspect(), mesh(), BladeTests

### Community 91 - "src/Mcp/DetachedProcess.cs"
Cohesion: 0.38
Nodes (3): DetachedProcess, PROCESS_INFORMATION, STARTUPINFO

### Community 92 - "src/Metadata/Metadata.csproj"
Cohesion: 0.22
Nodes (4): net8.0, dnlib (3.1.0), Microsoft.NET.Sdk, PatchTargetSpec

### Community 93 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.20
Nodes (10): SavedUnit, active, guid, instance, orientation, originalGuid, playerFaction, x (+2 more)

### Community 94 - "src/Wire.cs"
Cohesion: 0.20
Nodes (10): BlueprintComponentInfo, assembly, disabled, index, modId, modVersion, name, type (+2 more)

### Community 97 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.22
Nodes (9): FreshnessState, activeSession, areaMatches, currentFrame, currentState, processAlive, sameSession, stale (+1 more)

### Community 98 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.22
Nodes (9): ToolError, code, details, message, ToolResult, data, error, ok (+1 more)

### Community 99 - "src/Metadata/save_panel.js"
Cohesion: 0.25
Nodes (6): clearSave, commitSave(), drawSave(), message, panel, pick

### Community 101 - "checks/StoryAtlasWebTests.py"
Cohesion: 0.32
Nodes (4): http_get(), http_post(), run_viewer(), StoryAtlasWebTests

### Community 102 - "src/Metadata/story_atlas_ui/save_overlay.js"
Cohesion: 0.43
Nodes (6): compareDialogNode(), evalAst(), walk(), evalAtom(), evaluateDialogNode(), flip()

### Community 103 - "checks/ClassCombatTests.py"
Cohesion: 0.43
Nodes (4): blueprint(), capacity(), component(), spend()

### Community 104 - "checks/ClassRegistryTests.py"
Cohesion: 0.48
Nodes (3): ClassRegistryTests, _make_bp_db(), _write_bp()

### Community 108 - "src/Wire.cs"
Cohesion: 0.29
Nodes (7): BlueprintEvidence, assembly, detail, kind, modId, modVersion, typeName

### Community 109 - "src/Wire.cs"
Cohesion: 0.29
Nodes (7): UnitBuffInfo, guid, hasIcon, iconId, iconName, isCustomIcon, name

### Community 112 - "src/Mcp/RecipeCatalog.cs"
Cohesion: 0.33
Nodes (6): FieldKind, Bool, Guid, Int, Number, String

### Community 115 - "checks/BridgeSmoke.ps1"
Cohesion: 1.00
Nodes (3): Invoke-BridgeSmoke(), Read-BridgeStatus(), Wait-BridgeMenu()

### Community 116 - "src/Wire.cs"
Cohesion: 0.50
Nodes (4): EquipmentSlot, guid, occupied, slot

## Knowledge Gaps
- **655 isolated node(s):** `name`, `branches`, `branches`, `contents`, `runs-on` (+650 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1054 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **39 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Журнал проверок` connect `04. Интерфейс агента` to `checks/StoryAtlasIndexTests.py`, `src/Metadata/progressions.py`, `src/Metadata/dialog_builder.py`, `14. Наблюдение за объектами WotR`, `03. Автономный тест мода`, `02. Изоляция и загрузка`, `src/Metadata/class_evidence.py`, `src/Client/Client.csproj`, `checks/StoryAtlasViewerTests.cjs`, `00. Среда разработки`, `23. Лаборатория классов и геймдизайна`, `src/Metadata/patch_map.py`, `src/Metadata/story_atlas.py`, `07. Поддержка Kingmaker`, `checks/StoryAtlasAcceptance.py`, `checks/ProgressionsTests.py`, `src/Metadata/story_atlas_ui/graph.js`, `checks/Graph.py`, `checks/fixtures/TestCompanionV2/TestCompanionV2.csproj`, `11. Доступ агентов к игровой базе`, `src/Metadata/blueprint_diff.py`, `checks/CompanionMigration.ps1`, `checks/ControlCheck.ps1`, `src/Metadata/story_viewer.py`, `src/Metadata/refresh.py`, `checks/StoryAtlasSaveTests.py`, `checks/RunRecipe.ps1`, `src/Bridge/Bridge.csproj`, `src/Bridge/UiProbe.cs`, `src/Metadata/blueprints.py`, `src/Metadata/story_atlas_query.py`, `src/Metadata/story_atlas_ui/inspector.js`, `src/Metadata/update_impact.py`, `src/Metadata/story_atlas_save.py`, `src/Metadata/modcheck.py`, `checks/TokenCheck.cs`, `src/Bridge/Info.json`, `checks/StoryAtlasBenchmark.py`, `checks/BladeAssets.py`, `src/Metadata/Metadata.csproj`, `src/Metadata/story_atlas_ui/save_overlay.js`, `checks/ClassCombatTests.py`?**
  _High betweenness centrality (0.023) - this node is a cross-community bridge._
- **What connects `name`, `branches`, `branches` to the rest of the system?**
  _655 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `checks/StoryAtlasIndexTests.py` be split into smaller, more focused modules?**
  _Cohesion score 0.047046244319700614 - nodes in this community are weakly interconnected._
- **Why does `07.1.2 · Отдельный адаптер Kingmaker` connect `07. Поддержка Kingmaker` to `04. Интерфейс агента`, `02. Изоляция и загрузка`, `src/Bridge/Info.json`, `src/Bridge/Bridge.csproj`, `src/Client/Client.csproj`?**
  _High betweenness centrality (0.018) - this node is a cross-community bridge._
- **Should `src/Metadata/progressions.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05499316005471956 - nodes in this community are weakly interconnected._
- **Should `04. Интерфейс агента` be split into smaller, more focused modules?**
  _Cohesion score 0.09246575342465753 - nodes in this community are weakly interconnected._
- **Should `src/Bridge/UiControl.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.07042253521126761 - nodes in this community are weakly interconnected._
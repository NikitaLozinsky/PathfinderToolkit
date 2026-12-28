# Graph Report - PathfinderToolkit  (2026-12-28)

## Навигация по проекту

Откройте [граф проекта](graph.html), найдите номер задачи через поиск и выберите узел для просмотра связей. В [диаграммах по этапам](DEPENDENCIES.md) стрелки ведут от карточки к необходимым условиям. В JSON это рёбра `depends_on`.

[Сводка](../tasks/README.md) · [Дорожная карта](../ROADMAP.md) · [Код Bridge](../src/Bridge/Entry.cs) · [Клиент](../src/Client/Program.cs)

Состояние карточек и зависимости читаются из Markdown. Структура кода получена из AST Graphify. Архитектурные соответствия между этапами и реализацией помечены INFERRED. Файл checks/token.sculta представлен только ссылкой из Model.ps1. Для обновления запустите `./checks/Graph.ps1` в корне проекта после проверки статусов.

## Corpus Check
- Large corpus: 576 files · ~399,255 words. Semantic extraction will be expensive (many Claude tokens). Consider running on a subfolder.

## Summary
- 3275 nodes · 8727 edges · 157 communities (109 shown, 48 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 429 edges (avg confidence: 0.79)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- checks/StoryAtlasIndexTests.py
- src/Metadata/progressions.py
- src/Bridge/UiControl.cs
- src/Wire.cs
- 02. Изоляция и загрузка
- src/Metadata/dialog_builder.py
- src/Metadata/patch_map.py
- checks/BlueprintMcpTests.py
- src/Mcp/SceneSnapshot.cs
- src/Metadata/story_atlas_ui/app.js
- src/Mcp/ToolkitEngine.cs
- 03. Автономный тест мода
- checks/RoomProbe.ps1
- 05. Генератор сюжетных сохранений
- 09. Интерактивный браузер блюпринтов
- src/Mcp/RecipeCatalog.cs
- src/Story/SaveRanker.cs
- src/Wire.cs
- 00. Среда разработки
- checks/RecruitmentCheck.py
- src/TestCompanion/Book.cs
- checks/BladeCompare.py
- recipes/recipe-v2.schema.json
- src/Story/BlueprintIndex.cs
- 04. Интерфейс агента
- 23. Лаборатория классов и геймдизайна
- src/Metadata/story_atlas.py
- src/Mcp/Mcp.csproj
- src/Story/SaveRanker.cs
- checks/RunRecipe.ps1
- src/Metadata/refresh.py
- 11. Доступ агентов к игровой базе
- checks/DialogAuthoringLive.ps1
- src/TestCompanion/TestCompanion.csproj
- src/TestCompanion/Finale.cs
- src/Bridge/AssetProbe.cs
- recipes/request.schema.json
- src/Metadata/story_atlas_ui/graph.js
- checks/ControlCheck.ps1
- src/Metadata/companion_scaffold.py
- 19. Диалоги, квесты и отношения
- recipes/request-v2.schema.json
- src/Metadata/blueprint_diff.py
- checks/McpConfig.ps1
- src/Metadata/class_evidence.py
- src/Token/Entry.cs
- src/Bridge/SaveProfile.cs
- src/Story/ConditionModels.cs
- checks/ModRecipeCheck.ps1
- src/Metadata/update_impact.py
- src/Story/RecipeValidator.cs
- src/Mcp/SceneSnapshot.cs
- checks/fixtures/TestCompanionV2/Entry.cs
- src/Bridge/PartyProbe.cs
- src/Metadata/companion.py
- src/Wire.cs
- src/Bridge/BladePoses.cs
- checks/StoryAtlasBenchmark.py
- .github/workflows/offline.yml
- recipes/recipe.schema.json
- src/Story/RecipeValidator.cs
- src/Metadata/story_atlas_query.py
- src/Story/ConditionModels.cs
- src/Metadata/story_atlas_ui/inspector.js
- src/Mcp/Models.cs
- src/Metadata/story_viewer.py
- checks/ModCheckTests.py
- src/Metadata/story_atlas_save.py
- src/Story/SaveComparer.cs
- src/Wire.cs
- src/Kingmaker/KmDialog.cs
- src/Mcp/PathGuard.cs
- src/Bridge/BlueprintProbe.cs
- src/Mcp/Models.cs
- checks/DialogBuilderTests.py
- checks/SaveStory.cjs
- src/Metadata/modcheck.py
- src/Mcp/McpServer.cs
- checks/CompanionMigration.ps1
- src/Bridge/TokenProbe.cs
- checks/RomanceTests.cjs
- checks/StoryAtlasViewerTests.cjs
- src/Mcp/SceneSnapshot.cs
- src/Story/ConditionModels.cs
- src/Story/ConditionModels.cs
- checks/MechanicsTests.py
- src/Metadata/progress.js
- src/Metadata/story_atlas.py
- src/Wire.cs
- src/Wire.cs
- checks/BondTests.cjs
- checks/PatchMapTests.py
- checks/UpdateImpactTests.py
- checks/ViewerTests.cjs
- src/Bridge/WeaponProbe.cs
- src/Kingmaker/Kingmaker.csproj
- src/Wire.cs
- src/Wire.cs
- src/Bridge/BlueprintProbe.cs
- src/Mcp/DetachedProcess.cs
- src/Metadata/Metadata.csproj
- src/Mcp/SceneSnapshot.cs
- src/Wire.cs
- src/Wire.cs
- src/Story/SaveRanker.cs
- src/Mcp/SceneSnapshot.cs
- src/Mcp/ToolkitEngine.cs
- src/Metadata/save_panel.js
- checks/BlueprintDiffTests.py
- checks/BlueprintIndexTests.py
- checks/StoryAtlasWebTests.py
- src/Metadata/story_atlas_ui/save_overlay.js
- src/Story/ConditionModels.cs
- checks/ClassCombatTests.py
- checks/ClassRegistryTests.py
- src/Mcp/SceneSnapshot.cs
- src/Bridge/BlueprintProbe.cs
- src/Metadata/story_viewer.py
- src/Metadata/viewer.py
- src/Wire.cs
- src/Wire.cs
- checks/ClassEvidenceTests.py
- checks/SceneSnapshotLive.ps1
- checks/unity/PfKitAssetBuild.cs
- src/Mcp/RecipeCatalog.cs
- checks/DialogEditorTests.py
- checks/ProgressionsTests.py
- checks/ResourceTests.py
- src/Bridge/BlueprintProbe.cs
- src/TestCompanion/Bond.cs
- src/Wire.cs
- tasks/graph/DEPENDENCIES.md

## God Nodes (most connected - your core abstractions)
1. `Журнал проверок` - 311 edges
2. `Pathfinder Toolkit · Память проекта` - 164 edges
3. `Дорожная карта` - 101 edges
4. `Wire` - 100 edges
5. `Entry` - 92 edges
6. `Статусы задач Pathfinder Toolkit` - 66 edges
7. `ToolkitErrorException` - 53 edges
8. `Control` - 50 edges
9. `Независимый спутник WotR · минимальный состав` - 46 edges
10. `23. Лаборатория классов и геймдизайна` - 44 edges

## Surprising Connections (you probably didn't know these)
- `Invoke-TestBuild()` --calls--> `dotnet`  [INFERRED]
  checks/BlueprintIdTests.ps1 → .mcp.json
- `changes()` --calls--> `diff_class_and_archetype()`  [INFERRED]
  checks/ClassBuildTests.py → src/Metadata/progressions.py
- `Invoke-DialogCheck()` --calls--> `dotnet`  [INFERRED]
  checks/DialogCheck.ps1 → .mcp.json
- `MechanicsTests` --uses--> `Reports`  [INFERRED]
  checks/MechanicsTests.py → src/Metadata/mechanics.py
- `Invoke-StageTool()` --calls--> `dotnet`  [INFERRED]
  checks/RecipeLive.ps1 → .mcp.json

## Import Cycles
- None detected.

## Communities (157 total, 48 thin omitted)

### Community 0 - "checks/StoryAtlasIndexTests.py"
Cohesion: 0.03
Nodes (11): changes(), audit(), page(), write(), StoryAtlasCliTests, materialize_fixture(), StoryAtlasIndexTests, sha256_file() (+3 more)

### Community 1 - "src/Metadata/progressions.py"
Cohesion: 0.06
Nodes (53): ClassLabTests, report(), Досье классов и обработчики движка, references(), compare(), main(), replay(), requirements() (+45 more)

### Community 2 - "src/Bridge/UiControl.cs"
Cohesion: 0.06
Nodes (7): Control, View, ActionState, Entry, Request, StoryProbe, RestObserver

### Community 3 - "src/Wire.cs"
Cohesion: 0.03
Nodes (67): Wire, adapter, answerLists, answers, area, arg, assetBounds, assetDetail (+59 more)

### Community 4 - "02. Изоляция и загрузка"
Cohesion: 0.08
Nodes (40): Send-Bridge(), Wait-BridgeState(), Run-Session(), Send-Cmd(), Wait-Until(), Assert-KmActive(), Invoke-KmSession(), Publish-KmSession() (+32 more)

### Community 5 - "src/Metadata/dialog_builder.py"
Cohesion: 0.08
Nodes (28): check_vanilla_conflicts(), cs_ident(), cs_str(), _emit_actions_expr(), _emit_conditions_expr(), emit_csharp(), _emit_cue_selection_expr(), JsonLineParser (+20 more)

### Community 6 - "src/Metadata/patch_map.py"
Cohesion: 0.07
Nodes (44): build(), decode(), files(), linked(), neighbors(), objects(), query(), scan() (+36 more)

### Community 7 - "checks/BlueprintMcpTests.py"
Cohesion: 0.07
Nodes (34): main(), compare(), rpc(), classes(), compare(), mechanics(), session(), call() (+26 more)

### Community 8 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.12
Nodes (11): SceneSnapshot, BridgeSessionInfo, Hash, Key, Pid, SaveId, StartTicks, SavedEquipmentSlot (+3 more)

### Community 9 - "src/Metadata/story_atlas_ui/app.js"
Cohesion: 0.13
Nodes (47): api(), applyAccent(), applyDensity(), applyLang(), applySidebar(), applyTheme(), applyZoom(), buildMacroMapSvg() (+39 more)

### Community 10 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.17
Nodes (6): ToolkitErrorException, Code, Details, ToolkitEngine, KmBridge, RepoRoot

### Community 11 - "03. Автономный тест мода"
Cohesion: 0.08
Nodes (20): Invoke-TestBuild(), Invoke-McpTool(), Send-Mcp(), Assert-TokenCount(), Invoke-TokenAction(), Read-Token(), Test-TokenPhase(), Complete-Scenario() (+12 more)

### Community 12 - "checks/RoomProbe.ps1"
Cohesion: 0.09
Nodes (38): Read-Units(), Test-AreaUnits(), Test-BondChoice(), Test-SentryBond(), Assert-CompanionLog(), Read-MeetingDialog(), Test-CompanionChoice(), Test-CompanionRoster() (+30 more)

### Community 13 - "05. Генератор сюжетных сохранений"
Cohesion: 0.12
Nodes (38): Pathfinder Toolkit · Память проекта, Передача работы · 29.12.2026, Замысел класса · защитник за счёт парирований, Журнал проверок, Kingmaker · развилки романов, Спецификация Сюжетного Атласа (`story_atlas` · схема v1), Генератор сюжетных сохранений · Полный контур (05.1–05.2), 05. Генератор сюжетных сохранений (+30 more)

### Community 14 - "09. Интерактивный браузер блюпринтов"
Cohesion: 0.11
Nodes (44): Дорожная карта, Форматы блюпринтов WotR и Kingmaker, Реестр идентификаторов модификации, 09. Интерактивный браузер блюпринтов, 14. Наблюдение за объектами WotR, 15. Управление персонажем и камерой, 16. Лаборатория 3D-моделей, 18. Независимый спутник WotR (+36 more)

### Community 15 - "src/Mcp/RecipeCatalog.cs"
Cohesion: 0.12
Nodes (9): FieldRef, Recipe, RecipeCatalog, RecipePlan, verifyAtRuntime, RecipeStep, RecipeTargetMod, UiSelector (+1 more)

### Community 16 - "src/Story/SaveRanker.cs"
Cohesion: 0.06
Nodes (38): BranchTargetSpec, alternativeGroups, campaign, irreversiblePoints, requiredConditions, schemaVersion, targetAnswerGuid, unknownConditions (+30 more)

### Community 17 - "src/Wire.cs"
Cohesion: 0.04
Nodes (45): UiElementInfo, activeInHierarchy, activeSelf, anchoredX, anchoredY, canvasRenderMode, canvasScaleFactor, childCount (+37 more)

### Community 18 - "00. Среда разработки"
Cohesion: 0.10
Nodes (30): Invoke-BridgeSmoke(), Read-BridgeStatus(), Wait-BridgeMenu(), Pathfinder Toolkit, 00.3.1 · Локальные артефакты на 22.12.2026, Ресурсы, модели и иконки WotR · Этап 06, Как вести задачи, НОМЕР · Название (+22 more)

### Community 19 - "checks/RecruitmentCheck.py"
Cohesion: 0.09
Nodes (15): main(), make_save(), main(), sha256_tree(), write_dependencies(), one(), require(), snapshot() (+7 more)

### Community 20 - "src/TestCompanion/Book.cs"
Cohesion: 0.11
Nodes (5): Entry, RestListener, RoomInstalled, CampTalk, SealIds

### Community 21 - "checks/BladeCompare.py"
Cohesion: 0.08
Nodes (16): check(), inspect(), mesh(), BladeTests, compare(), difference(), equal(), page() (+8 more)

### Community 22 - "recipes/recipe-v2.schema.json"
Cohesion: 0.05
Nodes (40): const, additionalProperties, type, pattern, type, type, pattern, type (+32 more)

### Community 23 - "src/Story/BlueprintIndex.cs"
Cohesion: 0.11
Nodes (15): BlueprintEntry, FullPath, Guid, Name, RelativePath, TypeName, BlueprintIndex, CacheDoc (+7 more)

### Community 24 - "04. Интерфейс агента"
Cohesion: 0.10
Nodes (39): 04. Интерфейс агента, 07. Поддержка Kingmaker, 08. Конструктор тестовых сценариев, 10. Автоматические проверки боевых механик, 26. Автономное тестирование сюжетных ветвей, 04.1.1 · Контракт MCP поверх исполнителя, 04.1.2 · Повторные и конкурирующие запросы, 04.2.1 · Подключение локального MCP (+31 more)

### Community 25 - "23. Лаборатория классов и геймдизайна"
Cohesion: 0.14
Nodes (38): 23. Лаборатория классов и геймдизайна, 12.1.1 · Способности, заклинания и эффекты, 12.1.2 · Прогрессии персонажей и требования, 23.1.1 · Реестр игровых классов и границы охвата, 23.1.2 · Источники и достоверность выводов о классе, 23.1.3 · Паспорт классовой книги заклинаний, 23.1.4 · Структурное досье класса, 23.1.5 · Проверка полноты досье обеих игр (+30 more)

### Community 26 - "src/Metadata/story_atlas.py"
Cohesion: 0.12
Nodes (32): act_tag_for(), build_analytical_views(), check_conflicts(), classify_condition(), condition_target_and_params(), decode_doc(), extract_action_target_and_params(), extract_attrs() (+24 more)

### Community 27 - "src/Mcp/Mcp.csproj"
Cohesion: 0.12
Nodes (6): PathfinderToolkit.Mcp, PathfinderToolkit.Story, net8.0-windows, Microsoft.NET.Sdk, net8.0-windows, Microsoft.NET.Sdk

### Community 28 - "src/Story/SaveRanker.cs"
Cohesion: 0.06
Nodes (35): ConditionDiff, actual, expected, kind, not, targetGuid, targetName, ExcludedSaveInfo (+27 more)

### Community 29 - "checks/RunRecipe.ps1"
Cohesion: 0.12
Nodes (17): Compare-RecipeOrder(), Compare-RecipeValues(), Get-RecipeFieldValue(), Invoke-RecipeSteps(), Test-RecipeDeadline(), Test-RecipeNumber(), Test-RecipeStepProp(), Test-Reply() (+9 more)

### Community 30 - "src/Metadata/refresh.py"
Cohesion: 0.13
Nodes (23): check(), reject(), snapshot(), build(), build_reader(), database(), managed(), read_dll() (+15 more)

### Community 31 - "11. Доступ агентов к игровой базе"
Cohesion: 0.13
Nodes (34): Поиск из проекта мода, Где искать данные Kingmaker и WotR, Статическая проверка мода до запуска игры, Карта пересечений Harmony и патчей Owlcat, 11. Доступ агентов к игровой базе, 12. Механики, персонажи и ресурсы, 13. Рецепты и диагностика модов, 03.2.2 · Доказать, что тест замечает ошибку (+26 more)

### Community 32 - "checks/DialogAuthoringLive.ps1"
Cohesion: 0.10
Nodes (7): Invoke-DriveAction(), Invoke-McpTool(), PathfinderToolkit, net48, Microsoft.NET.Sdk, net8.0-windows, Microsoft.NET.Sdk

### Community 33 - "src/TestCompanion/TestCompanion.csproj"
Cohesion: 0.19
Nodes (3): PathfinderTestCompanion, net48, Microsoft.NET.Sdk

### Community 34 - "src/TestCompanion/Finale.cs"
Cohesion: 0.11
Nodes (4): BondAvailable, CanComment, HasEnding, SealAvailable

### Community 35 - "src/Bridge/AssetProbe.cs"
Cohesion: 0.15
Nodes (3): TokenCheck, PfKitEval, AssetProbe

### Community 36 - "recipes/request.schema.json"
Cohesion: 0.06
Nodes (31): additionalProperties, oneOf, const, properties, recipeId, revision, saveId, timeoutSeconds (+23 more)

### Community 37 - "src/Metadata/story_atlas_ui/graph.js"
Cohesion: 0.17
Nodes (29): buildTopology(), computeLayout(), computeRootPaths(), computeVisibility(), el(), formatEdgeBadge(), getNodeBadges(), measureNode() (+21 more)

### Community 38 - "checks/ControlCheck.ps1"
Cohesion: 0.10
Nodes (17): Get-HeroPosition(), Invoke-Action(), Invoke-Drive(), Read-Pose(), Invoke-DialogCheck(), Invoke-RecipePreview(), Compare-StoryCopies(), Invoke-StorySession() (+9 more)

### Community 39 - "src/Metadata/companion_scaffold.py"
Cohesion: 0.11
Nodes (15): build(), main(), cs_str(), deterministic_guid(), generate(), load_existing_project_guids(), main(), render_authored_dialog() (+7 more)

### Community 40 - "19. Диалоги, квесты и отношения"
Cohesion: 0.15
Nodes (31): 19. Диалоги, квесты и отношения, 20. Контрольные точки и проверка маршрутов, 22. Совместимость сохранений между версиями мода, 27. Pathfinder Companion Studio, 19.1.1 · Описание диалогов и сборка блюпринтов, 19.1.2 · Визуальный редактор диалоговых веток, 19.2.1 · Личный квест с несколькими исходами, 19.2.2 · Реакции в чужом диалоге и на отдыхе (+23 more)

### Community 41 - "recipes/request-v2.schema.json"
Cohesion: 0.06
Nodes (30): additionalProperties, oneOf, const, properties, recipeId, revision, saveId, timeoutSeconds (+22 more)

### Community 42 - "src/Metadata/blueprint_diff.py"
Cohesion: 0.12
Nodes (20): add_light(), dist_to_seg(), render_view(), _build_provenance(), compare_snapshot(), _diff_components(), comp_key(), match_unmatched() (+12 more)

### Community 43 - "checks/McpConfig.ps1"
Cohesion: 0.11
Nodes (12): Send-Rpc(), Test-McpEntry(), WotR · протокол наблюдения v1, Досье спутника, Проектные решения, Локальный MCP-интерфейс PathfinderToolkit, Рецепты разработки модов, Pathfinder Toolkit после этапа 07 · управление игрой, разработка и проверка модов (+4 more)

### Community 44 - "src/Metadata/class_evidence.py"
Cohesion: 0.12
Nodes (20): _make_bp_db(), _emit(), evaluate_property_claims(), evaluate_staleness(), extract_class_claims(), _find_code_symbol(), main(), make_claim() (+12 more)

### Community 46 - "src/Bridge/SaveProfile.cs"
Cohesion: 0.10
Nodes (4): ModProbe, SaveProfile, InputPath, SaveProfile

### Community 47 - "src/Story/ConditionModels.cs"
Cohesion: 0.08
Nodes (26): BranchMap, alternativeGroups, ancestry, answerGuid, answerName, answerPath, availableExample, blockedExample (+18 more)

### Community 49 - "src/Metadata/update_impact.py"
Cohesion: 0.14
Nodes (19): check_missing(), graph_shape(), sources(), sqlite_shape(), survey(), api_track_key(), capture_snapshot(), compare_snapshots() (+11 more)

### Community 50 - "src/Story/RecipeValidator.cs"
Cohesion: 0.08
Nodes (26): ExpectedChange, guid, kind, state, value, RecipeBaseSave, file, saveId (+18 more)

### Community 51 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.08
Nodes (24): SavedParty, count, heroId, issues, portraits, roster, StoredSnapshot, adapter (+16 more)

### Community 52 - "checks/fixtures/TestCompanionV2/Entry.cs"
Cohesion: 0.12
Nodes (4): Entry, JoinParty, JoinParty, SealDecision

### Community 54 - "src/Bridge/PartyProbe.cs"
Cohesion: 0.17
Nodes (6): PartyProbe, SaveComparer, Stage, History, Name, Options

### Community 56 - "src/Metadata/companion.py"
Cohesion: 0.18
Nodes (14): camelia_recruitment(), catalog(), decisions(), dossier(), guides(), normalize(), render(), romance_meta() (+6 more)

### Community 57 - "src/Wire.cs"
Cohesion: 0.10
Nodes (19): AreaProbe, AreaPage, frame, issue, items, next, skipped, snapshot (+11 more)

### Community 58 - "src/Bridge/BladePoses.cs"
Cohesion: 0.12
Nodes (4): RoomBuild, BladePoses, ComputeOverlapArea(), TryGetScreenRect()

### Community 59 - "checks/StoryAtlasBenchmark.py"
Cohesion: 0.17
Nodes (9): measure(), peak_memory(), bench(), main(), measure_game(), peak_memory(), create_server(), main() (+1 more)

### Community 60 - ".github/workflows/offline.yml"
Cohesion: 0.10
Nodes (20): jobs, offline, name, runs-on, steps, timeout-minutes, on, pull_request (+12 more)

### Community 61 - "recipes/recipe.schema.json"
Cohesion: 0.10
Nodes (20): const, additionalProperties, not, pattern, type, oneOf, const, properties (+12 more)

### Community 62 - "src/Story/RecipeValidator.cs"
Cohesion: 0.15
Nodes (15): RecipeIssue, code, guid, message, stepId, RecipeValidationResult, baseCopyUnchanged, baseSaveSha256After (+7 more)

### Community 63 - "src/Metadata/story_atlas_query.py"
Cohesion: 0.34
Nodes (15): check_revision(), clip_text(), export_markdown(), make_cursor_token(), _mermaid_label(), parse_cursor(), pick_texts(), query_catalog() (+7 more)

### Community 64 - "src/Story/ConditionModels.cs"
Cohesion: 0.10
Nodes (20): ConditionNode, children, currentDialog, etudeStates, exceptSpecifiedValues, flagValues, kind, maxValue (+12 more)

### Community 65 - "src/Metadata/story_atlas_ui/inspector.js"
Cohesion: 0.26
Nodes (18): buildHookSnippet(), collectNodeStateRefs(), walkAct(), walkCond(), createInspector(), onRefClick(), renderActionList(), renderBody() (+10 more)

### Community 66 - "src/Mcp/Models.cs"
Cohesion: 0.11
Nodes (17): RunRecord, cancelRequestedUtc, createdUtc, directory, error, maxAttempts, negative, owner (+9 more)

### Community 67 - "src/Metadata/story_viewer.py"
Cohesion: 0.24
Nodes (11): dispatch(), _game_status(), _open_ro(), _pick_title(), query_act_items(), query_dialog_graph(), query_quest_map(), query_raw_node() (+3 more)

### Community 69 - "src/Metadata/story_atlas_save.py"
Cohesion: 0.23
Nodes (10): check_etude_conflicts(), eval_ast(), eval_atom(), evaluate_dialog_node(), _flip(), _linked(), load_save_state(), read_set() (+2 more)

### Community 70 - "src/Story/SaveComparer.cs"
Cohesion: 0.12
Nodes (17): SaveComparisonReport, diffs, equal, etudeCountA, etudeCountB, excludedVolatileFields, fileA, fileB (+9 more)

### Community 71 - "src/Wire.cs"
Cohesion: 0.12
Nodes (17): BlueprintSnapshot, assembly, components, dataJson, evidence, found, guid, inPack (+9 more)

### Community 74 - "src/Bridge/BlueprintProbe.cs"
Cohesion: 0.17
Nodes (4): SafeSharedStringConverter, CanRead, SafeUnityObjectConverter, CanRead

### Community 75 - "src/Mcp/Models.cs"
Cohesion: 0.23
Nodes (5): RunStore, RunStoreDocument, runs, schema, StoryJson

### Community 77 - "checks/SaveStory.cjs"
Cohesion: 0.19
Nodes (9): assert, file(), fs, main(), path, root, fs, path (+1 more)

### Community 78 - "src/Metadata/modcheck.py"
Cohesion: 0.30
Nodes (13): check(), check_api(), check_harmony(), issue(), check_objects(), exists(), target(), translation() (+5 more)

### Community 80 - "checks/CompanionMigration.ps1"
Cohesion: 0.22
Nodes (3): net48, Microsoft.NET.Sdk, Эталон спутника 22.1.1

### Community 83 - "checks/RomanceTests.cjs"
Cohesion: 0.19
Nodes (12): assert, browserTest(), {chromium}, file(), flag, fs, path, {pathToFileURL} (+4 more)

### Community 84 - "checks/StoryAtlasViewerTests.cjs"
Cohesion: 0.15
Nodes (11): assert, { chromium }, fs, KM_ZKS, NEG_ZKS, { once }, OUTPUT, path (+3 more)

### Community 85 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.15
Nodes (12): SavedPartyMember, activatableAbilities, buffs, equipment, guid, handSet, instance, name (+4 more)

### Community 86 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): EtudeInfo, activationConditions, conflictingGroups, cycleDetected, guid, linkedAreaPartGuid, linkedAreaPartName, linkedAreaPartPath (+5 more)

### Community 87 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): ParentStep, alignmentRequirement, cycleDetected, guid, mythicRequirement, name, nodeConditions, path (+5 more)

### Community 89 - "src/Metadata/progress.js"
Cohesion: 0.41
Nodes (11): branchDetails(), groupsByKind, hasSave(), recorded(), recordProgress(), refreshProgress(), stepState(), summaryProgress() (+3 more)

### Community 90 - "src/Metadata/story_atlas.py"
Cohesion: 0.27
Nodes (11): _exit_code(), export_markdown(), main(), open_readonly(), query_catalog(), query_dialog(), query_hooks(), query_impact() (+3 more)

### Community 91 - "src/Wire.cs"
Cohesion: 0.17
Nodes (12): PartyMember, activatableAbilities, buffs, equipment, guid, handSet, instance, name (+4 more)

### Community 92 - "src/Wire.cs"
Cohesion: 0.17
Nodes (12): UnitStateSnapshot, activatableAbilities, buffs, guid, instance, issues, matchedCount, name (+4 more)

### Community 93 - "checks/BondTests.cjs"
Cohesion: 0.20
Nodes (8): assert, {chromium}, fs, path, {pathToFileURL}, rules, visit(), visited

### Community 95 - "checks/UpdateImpactTests.py"
Cohesion: 0.51
Nodes (4): make_api_db(), make_bp_db(), make_patch_map(), UpdateImpactTests

### Community 96 - "checks/ViewerTests.cjs"
Cohesion: 0.18
Nodes (6): assert, {chromium}, fs, {once}, run(), {spawn}

### Community 97 - "src/Bridge/WeaponProbe.cs"
Cohesion: 0.27
Nodes (3): FindUiObjects(), GetHierarchyPath(), WeaponProbe

### Community 98 - "src/Kingmaker/Kingmaker.csproj"
Cohesion: 0.18
Nodes (3): Независимый спутник WotR · минимальный состав, net48, Microsoft.NET.Sdk

### Community 99 - "src/Wire.cs"
Cohesion: 0.18
Nodes (11): UnitActivatableAbilityInfo, buffGuid, guid, hasIcon, iconId, iconName, isAvailable, isCustomIcon (+3 more)

### Community 100 - "src/Wire.cs"
Cohesion: 0.18
Nodes (11): UnitPortraitInfo, blueprintGuid, customId, hasSmallSprite, id, isCustom, smallSpriteId, smallSpriteName (+3 more)

### Community 102 - "src/Mcp/DetachedProcess.cs"
Cohesion: 0.38
Nodes (3): DetachedProcess, PROCESS_INFORMATION, STARTUPINFO

### Community 103 - "src/Metadata/Metadata.csproj"
Cohesion: 0.22
Nodes (4): net8.0, dnlib (3.1.0), Microsoft.NET.Sdk, PatchTargetSpec

### Community 105 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.20
Nodes (10): SavedUnit, active, guid, instance, orientation, originalGuid, playerFaction, x (+2 more)

### Community 106 - "src/Wire.cs"
Cohesion: 0.20
Nodes (10): BlueprintComponentInfo, assembly, disabled, index, modId, modVersion, name, type (+2 more)

### Community 107 - "src/Wire.cs"
Cohesion: 0.20
Nodes (10): ModStateInfo, active, assemblyName, assemblyVersion, dllSha256, enabled, found, id (+2 more)

### Community 110 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.22
Nodes (9): FreshnessState, activeSession, areaMatches, currentFrame, currentState, processAlive, sameSession, stale (+1 more)

### Community 111 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.22
Nodes (9): ToolError, code, details, message, ToolResult, data, error, ok (+1 more)

### Community 112 - "src/Metadata/save_panel.js"
Cohesion: 0.25
Nodes (6): clearSave, commitSave(), drawSave(), message, panel, pick

### Community 114 - "checks/BlueprintDiffTests.py"
Cohesion: 0.43
Nodes (5): main(), make_agate_dump(), make_runtime_agate_data(), make_test_index(), make_wire()

### Community 116 - "checks/StoryAtlasWebTests.py"
Cohesion: 0.32
Nodes (4): http_get(), http_post(), run_viewer(), StoryAtlasWebTests

### Community 117 - "src/Metadata/story_atlas_ui/save_overlay.js"
Cohesion: 0.43
Nodes (6): compareDialogNode(), evalAst(), walk(), evalAtom(), evaluateDialogNode(), flip()

### Community 118 - "src/Story/ConditionModels.cs"
Cohesion: 0.25
Nodes (8): LocationTriggerInfo, linkedAreaPartGuid, linkedAreaPartName, sourceGuid, sourceName, sourcePath, sourceType, triggerKind

### Community 119 - "checks/ClassCombatTests.py"
Cohesion: 0.43
Nodes (4): blueprint(), capacity(), component(), spend()

### Community 120 - "checks/ClassRegistryTests.py"
Cohesion: 0.48
Nodes (3): ClassRegistryTests, _make_bp_db(), _write_bp()

### Community 121 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.29
Nodes (6): SavedArea, bridgeSnapshot, issue, items, skipped, total

### Community 125 - "src/Wire.cs"
Cohesion: 0.29
Nodes (7): BlueprintEvidence, assembly, detail, kind, modId, modVersion, typeName

### Community 126 - "src/Wire.cs"
Cohesion: 0.29
Nodes (7): UnitBuffInfo, guid, hasIcon, iconId, iconName, isCustomIcon, name

### Community 128 - "checks/SceneSnapshotLive.ps1"
Cohesion: 0.47
Nodes (3): Invoke-DriveAction(), Invoke-McpTool(), Send-Mcp()

### Community 130 - "src/Mcp/RecipeCatalog.cs"
Cohesion: 0.33
Nodes (6): FieldKind, Bool, Guid, Int, Number, String

### Community 136 - "src/TestCompanion/Bond.cs"
Cohesion: 0.50
Nodes (3): BondRules, Lines, Stages

### Community 137 - "src/Wire.cs"
Cohesion: 0.50
Nodes (4): EquipmentSlot, guid, occupied, slot

## Knowledge Gaps
- **677 isolated node(s):** `name`, `branches`, `branches`, `contents`, `runs-on` (+672 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1153 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **48 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Журнал проверок` connect `05. Генератор сюжетных сохранений` to `checks/StoryAtlasIndexTests.py`, `checks/SceneSnapshotLive.ps1`, `src/Metadata/progressions.py`, `02. Изоляция и загрузка`, `src/Metadata/dialog_builder.py`, `src/Metadata/patch_map.py`, `checks/BlueprintMcpTests.py`, `03. Автономный тест мода`, `checks/RoomProbe.ps1`, `09. Интерактивный браузер блюпринтов`, `00. Среда разработки`, `checks/RecruitmentCheck.py`, `checks/BladeCompare.py`, `04. Интерфейс агента`, `23. Лаборатория классов и геймдизайна`, `src/Metadata/story_atlas.py`, `src/Mcp/Mcp.csproj`, `checks/RunRecipe.ps1`, `src/Metadata/refresh.py`, `11. Доступ агентов к игровой базе`, `checks/DialogAuthoringLive.ps1`, `src/TestCompanion/TestCompanion.csproj`, `src/Metadata/story_atlas_ui/graph.js`, `checks/ControlCheck.ps1`, `src/Metadata/companion_scaffold.py`, `19. Диалоги, квесты и отношения`, `src/Metadata/blueprint_diff.py`, `checks/McpConfig.ps1`, `src/Metadata/class_evidence.py`, `checks/ModRecipeCheck.ps1`, `src/Metadata/update_impact.py`, `checks/BuildRoom.ps1`, `checks/StoryAtlasBenchmark.py`, `src/Metadata/story_atlas_query.py`, `src/Metadata/story_atlas_ui/inspector.js`, `src/Metadata/story_viewer.py`, `src/Metadata/story_atlas_save.py`, `checks/SaveStory.cjs`, `src/Metadata/modcheck.py`, `checks/CompanionMigration.ps1`, `src/Bridge/Info.json`, `checks/StoryAtlasViewerTests.cjs`, `src/Kingmaker/Kingmaker.csproj`, `src/Metadata/Metadata.csproj`, `src/TestCompanion/Progression.cs`, `checks/BlueprintDiffTests.py`, `src/Metadata/story_atlas_ui/save_overlay.js`, `checks/ClassCombatTests.py`?**
  _High betweenness centrality (0.020) - this node is a cross-community bridge._
- **What connects `name`, `branches`, `branches` to the rest of the system?**
  _677 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `checks/StoryAtlasIndexTests.py` be split into smaller, more focused modules?**
  _Cohesion score 0.034040734938043014 - nodes in this community are weakly interconnected._
- **Why does `17.1.1 · Декорация в существующей области` connect `05. Генератор сюжетных сохранений` to `00. Среда разработки`, `09. Интерактивный браузер блюпринтов`?**
  _High betweenness centrality (0.009) - this node is a cross-community bridge._
- **Should `src/Metadata/progressions.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05642633228840126 - nodes in this community are weakly interconnected._
- **Why does `07.1.2 · Отдельный адаптер Kingmaker` connect `04. Интерфейс агента` to `checks/DialogAuthoringLive.ps1`, `src/Bridge/Info.json`, `src/Mcp/Mcp.csproj`, `02. Изоляция и загрузка`?**
  _High betweenness centrality (0.006) - this node is a cross-community bridge._
- **Should `src/Bridge/UiControl.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.060694579681921455 - nodes in this community are weakly interconnected._
# Graph Report - PathfinderToolkit  (2026-12-26)

## Навигация по проекту

Откройте [граф проекта](graph.html), найдите номер задачи через поиск и выберите узел для просмотра связей. В [диаграммах по этапам](DEPENDENCIES.md) стрелки ведут от карточки к необходимым условиям. В JSON это рёбра `depends_on`.

[Сводка](../tasks/README.md) · [Дорожная карта](../ROADMAP.md) · [Код Bridge](../src/Bridge/Entry.cs) · [Клиент](../src/Client/Program.cs)

Состояние карточек и зависимости читаются из Markdown. Структура кода получена из AST Graphify. Архитектурные соответствия между этапами и реализацией помечены INFERRED. Файл checks/token.sculta представлен только ссылкой из Model.ps1. Для обновления запустите `./checks/Graph.ps1` в корне проекта после проверки статусов.

## Corpus Check
- 464 files · ~312,497 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 8 file(s) not represented in the graph (top: (none) 4, .pyw 2, .props 1)

## Summary
- 2698 nodes · 6895 edges · 124 communities (85 shown, 39 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 341 edges (avg confidence: 0.78)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- src/Bridge/UiControl.cs
- checks/fixtures/TestCompanionV2/Entry.cs
- 03. Автономный тест мода
- src/Wire.cs
- checks/IndexSurvey.py
- src/Metadata/companion.py
- 00. Среда разработки
- src/Metadata/story_viewer.py
- 02. Изоляция и загрузка
- 04. Интерфейс агента
- src/Mcp/ToolkitEngine.cs
- src/Metadata/story_atlas.py
- 12. Механики, персонажи и ресурсы
- src/Metadata/dialog_builder.py
- src/Metadata/story_atlas_ui/app.js
- src/Mcp/RecipeCatalog.cs
- src/Mcp/ToolkitEngine.cs
- src/Wire.cs
- src/Mcp/SceneSnapshot.cs
- checks/StoryAtlasWebTests.py
- recipes/recipe-v2.schema.json
- checks/StoryAtlasViewerTests.cjs
- checks/BlueprintDiffTests.py
- src/Story/RecipeValidator.cs
- src/Metadata/patch_map.py
- src/Metadata/modcheck.py
- src/Story/SaveRanker.cs
- src/Bridge/AssetProbe.cs
- recipes/request.schema.json
- src/Metadata/story_atlas_ui/graph.js
- checks/fixtures/TestCompanionV2/TestCompanionV2.csproj
- src/Mcp/Models.cs
- recipes/request-v2.schema.json
- 08. Конструктор тестовых сценариев
- src/Metadata/blueprint_diff.py
- src/Story/SaveRanker.cs
- checks/DiscoveryCheck.py
- checks/ControlCheck.ps1
- src/Story/RecipeValidator.cs
- src/Story/BranchTracer.cs
- src/Bridge/SaveProfile.cs
- checks/RunRecipe.ps1
- src/Bridge/Bridge.csproj
- src/Wire.cs
- src/Mcp/McpServer.cs
- checks/McpConfig.ps1
- checks/Graph.py
- recipes/recipe.schema.json
- src/Story/SaveRanker.cs
- 11. Доступ агентов к игровой базе
- .github/workflows/offline.yml
- src/Story/ConditionModels.cs
- src/Bridge/AbilityControl.cs
- src/Metadata/update_impact.py
- src/Metadata/story_atlas_ui/inspector.js
- checks/StoryAtlasIndexTests.py
- src/Story/ConditionModels.cs
- src/Mcp/SceneSnapshot.cs
- checks/ModCheckTests.py
- src/Story/ConditionModels.cs
- src/Story/ConditionModels.cs
- src/Story/SaveComparer.cs
- src/Wire.cs
- 06. Собственные модели и иконки
- checks/DialogBuilderTests.py
- src/Bridge/BlueprintProbe.cs
- src/Bridge/TokenProbe.cs
- src/Bridge/PartyProbe.cs
- src/Mcp/SceneSnapshot.cs
- src/Wire.cs
- src/Story/ConditionModels.cs
- src/Story/ConditionModels.cs
- src/Bridge/BlueprintProbe.cs
- src/Mcp/PathGuard.cs
- src/Wire.cs
- src/Wire.cs
- 01. Связь с WotR
- checks/CompanionMigration.ps1
- checks/PatchMapTests.py
- checks/UpdateImpactTests.py
- src/Metadata/progress.js
- src/Wire.cs
- src/Wire.cs
- src/Mcp/SceneSnapshot.cs
- src/Wire.cs
- src/Story/SaveRanker.cs
- src/Bridge/Entry.cs
- src/Mcp/SceneSnapshot.cs
- src/Metadata/save_panel.js
- checks/BlueprintIndexTests.py
- src/Mcp/SceneSnapshot.cs
- src/Metadata/story_atlas_ui/save_overlay.js
- checks/unity/PfKitAssetBuild.cs
- src/Mcp/SceneSnapshot.cs
- src/Metadata/viewer.py
- src/Wire.cs
- src/Wire.cs
- src/Bridge/UiProbe.cs
- src/Bridge/BlueprintProbe.cs
- src/Mcp/RecipeCatalog.cs
- src/Mcp/SceneSnapshot.cs
- checks/UnityResourceSurvey.py
- src/Bridge/BlueprintProbe.cs
- src/Bridge/UiProbe.cs
- src/Wire.cs
- src/Kingmaker/Kingmaker.csproj

## God Nodes (most connected - your core abstractions)
1. `Журнал проверок` - 246 edges
2. `Pathfinder Toolkit · Память проекта` - 127 edges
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

## Communities (124 total, 39 thin omitted)

### Community 0 - "src/Bridge/UiControl.cs"
Cohesion: 0.07
Nodes (5): Control, View, ActionState, StoryProbe, RestObserver

### Community 1 - "checks/fixtures/TestCompanionV2/Entry.cs"
Cohesion: 0.06
Nodes (6): Entry, JoinParty, Entry, JoinParty, Entry, TokenVisualComponent

### Community 2 - "03. Автономный тест мода"
Cohesion: 0.06
Nodes (34): Read-Units(), Test-AreaUnits(), Invoke-TestBuild(), Assert-CompanionLog(), Read-MeetingDialog(), Test-CompanionChoice(), Test-CompanionRoster(), Invoke-McpTool() (+26 more)

### Community 3 - "src/Wire.cs"
Cohesion: 0.03
Nodes (67): Wire, adapter, answerLists, answers, area, arg, assetBounds, assetDetail (+59 more)

### Community 4 - "checks/IndexSurvey.py"
Cohesion: 0.06
Nodes (10): check(), inspect(), mesh(), BladeTests, check_missing(), graph_shape(), sources(), sqlite_shape() (+2 more)

### Community 5 - "src/Metadata/companion.py"
Cohesion: 0.07
Nodes (40): ev(), build(), database(), managed(), read_dll(), search(), add(), source_type() (+32 more)

### Community 6 - "00. Среда разработки"
Cohesion: 0.09
Nodes (63): Дорожная карта, Форматы блюпринтов WotR и Kingmaker, Как вести задачи, НОМЕР · Название, 00. Среда разработки, 09. Интерактивный браузер блюпринтов, 14. Наблюдение за объектами WotR, 15. Управление персонажем и камерой (+55 more)

### Community 7 - "src/Metadata/story_viewer.py"
Cohesion: 0.08
Nodes (37): check_revision(), clip_text(), export_markdown(), make_cursor_token(), _mermaid_label(), parse_cursor(), pick_texts(), query_catalog() (+29 more)

### Community 8 - "02. Изоляция и загрузка"
Cohesion: 0.09
Nodes (38): Send-Bridge(), Wait-BridgeState(), Invoke-KmSession(), Send-Km(), Wait-Km(), Get-KmBaseline(), Import-KmSlot(), Move-KmSidecar() (+30 more)

### Community 9 - "04. Интерфейс агента"
Cohesion: 0.10
Nodes (49): Pathfinder Toolkit · Память проекта, Авторское описание диалогов и сборка блюпринтов WotR (19.1.1), Журнал проверок, Спецификация Сюжетного Атласа (`story_atlas` · схема v1), Генератор сюжетных сохранений · Полный контур (05.1–05.2), Источники Unity-ресурсов, 04. Интерфейс агента, 05. Генератор сюжетных сохранений (+41 more)

### Community 10 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.07
Nodes (19): PathfinderToolkit.Mcp, net8.0, dnlib (3.1.0), DetachedProcess, PROCESS_INFORMATION, STARTUPINFO, net8.0-windows, Microsoft.NET.Sdk (+11 more)

### Community 11 - "src/Metadata/story_atlas.py"
Cohesion: 0.09
Nodes (45): act_tag_for(), blueprints_revision(), build(), build_analytical_views(), check_conflicts(), classify_condition(), condition_target_and_params(), decode_doc() (+37 more)

### Community 12 - "12. Механики, персонажи и ресурсы"
Cohesion: 0.09
Nodes (51): 12. Механики, персонажи и ресурсы, 23. Лаборатория классов и геймдизайна, 12.1.1 · Способности, заклинания и эффекты, 12.1.2 · Прогрессии персонажей и требования, 12.1.3 · Предметы, оружие и зачарования, 12.1.4 · Противники и выбор действий ИИ, 12.1.5 · Королевство и крестовый поход, 12.1.6 · Поиск по стратегическим событиям (+43 more)

### Community 13 - "src/Metadata/dialog_builder.py"
Cohesion: 0.08
Nodes (29): Invoke-DriveAction(), Invoke-McpTool(), Invoke-DriveAction(), Invoke-McpTool(), Send-Mcp(), net8.0-windows, Microsoft.NET.Sdk, check_vanilla_conflicts() (+21 more)

### Community 14 - "src/Metadata/story_atlas_ui/app.js"
Cohesion: 0.13
Nodes (47): api(), applyAccent(), applyDensity(), applyLang(), applySidebar(), applyTheme(), applyZoom(), buildMacroMapSvg() (+39 more)

### Community 15 - "src/Mcp/RecipeCatalog.cs"
Cohesion: 0.12
Nodes (9): FieldRef, Recipe, RecipeCatalog, RecipePlan, verifyAtRuntime, RecipeStep, RecipeTargetMod, UiSelector (+1 more)

### Community 16 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.18
Nodes (5): ToolkitErrorException, Code, Details, ToolkitEngine, RepoRoot

### Community 17 - "src/Wire.cs"
Cohesion: 0.04
Nodes (45): UiElementInfo, activeInHierarchy, activeSelf, anchoredX, anchoredY, canvasRenderMode, canvasScaleFactor, childCount (+37 more)

### Community 18 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.15
Nodes (5): SceneSnapshot, SavedEquipmentSlot, guid, occupied, slot

### Community 19 - "checks/StoryAtlasWebTests.py"
Cohesion: 0.08
Nodes (19): measure(), peak_memory(), cli_story(), main(), mcp_story(), rpc(), sha256_file(), strip_ephemeral() (+11 more)

### Community 20 - "recipes/recipe-v2.schema.json"
Cohesion: 0.05
Nodes (40): const, additionalProperties, type, pattern, type, type, pattern, type (+32 more)

### Community 21 - "checks/StoryAtlasViewerTests.cjs"
Cohesion: 0.06
Nodes (26): assert, file(), fs, main(), path, root, assert, { chromium } (+18 more)

### Community 22 - "checks/BlueprintDiffTests.py"
Cohesion: 0.10
Nodes (18): main(), compare(), rpc(), main(), make_agate_dump(), make_runtime_agate_data(), make_test_index(), make_wire() (+10 more)

### Community 23 - "src/Story/RecipeValidator.cs"
Cohesion: 0.09
Nodes (23): BlueprintIndex, CacheDoc, entries, fullScan, root, schema, Count, RootDir (+15 more)

### Community 24 - "src/Metadata/patch_map.py"
Cohesion: 0.10
Nodes (27): analyze_owlcat_patches(), build_harmony_targets_and_overlaps(), build_patch_map(), check_environment(), _check_injections(), _collect_patch_field_ops(), default_omm_dir(), default_omm_settings() (+19 more)

### Community 25 - "src/Metadata/modcheck.py"
Cohesion: 0.12
Nodes (31): _load_dump_entry(), build(), decode(), files(), linked(), neighbors(), objects(), query() (+23 more)

### Community 26 - "src/Story/SaveRanker.cs"
Cohesion: 0.08
Nodes (25): SaveRanker, EvalOutcome, Mismatched, Satisfied, Unknown, SaveSnapshot, Area, Campaign (+17 more)

### Community 27 - "src/Bridge/AssetProbe.cs"
Cohesion: 0.14
Nodes (3): TokenCheck, PfKitEval, AssetProbe

### Community 28 - "recipes/request.schema.json"
Cohesion: 0.06
Nodes (31): additionalProperties, oneOf, const, properties, recipeId, revision, saveId, timeoutSeconds (+23 more)

### Community 29 - "src/Metadata/story_atlas_ui/graph.js"
Cohesion: 0.17
Nodes (29): buildTopology(), computeLayout(), computeRootPaths(), computeVisibility(), el(), formatEdgeBadge(), getNodeBadges(), measureNode() (+21 more)

### Community 30 - "checks/fixtures/TestCompanionV2/TestCompanionV2.csproj"
Cohesion: 0.11
Nodes (4): net48, Microsoft.NET.Sdk, PathfinderToken, PathfinderTestCompanion

### Community 31 - "src/Mcp/Models.cs"
Cohesion: 0.09
Nodes (21): RunRecord, cancelRequestedUtc, createdUtc, directory, error, maxAttempts, negative, owner (+13 more)

### Community 32 - "recipes/request-v2.schema.json"
Cohesion: 0.06
Nodes (30): additionalProperties, oneOf, const, properties, recipeId, revision, saveId, timeoutSeconds (+22 more)

### Community 33 - "08. Конструктор тестовых сценариев"
Cohesion: 0.10
Nodes (16): Invoke-RecipePreview(), Проверки состояния WotR, 08. Конструктор тестовых сценариев, 10. Автоматические проверки боевых механик, 08.1.1 · Версия рецепта и два примера, 08.1.2 · Каталог и предварительная проверка рецептов, 08.2.1 · Выполнение рецепта из CLI на изолированной копии, 08.2.2 · Запуск рецептов через существующий MCP (+8 more)

### Community 34 - "src/Metadata/blueprint_diff.py"
Cohesion: 0.13
Nodes (19): add_light(), dist_to_seg(), render_view(), _build_provenance(), compare_snapshot(), _diff_components(), comp_key(), match_unmatched() (+11 more)

### Community 35 - "src/Story/SaveRanker.cs"
Cohesion: 0.07
Nodes (27): BranchTargetSpec, alternativeGroups, campaign, irreversiblePoints, requiredConditions, schemaVersion, targetAnswerGuid, unknownConditions (+19 more)

### Community 36 - "checks/DiscoveryCheck.py"
Cohesion: 0.12
Nodes (17): compare(), session(), call(), rpc(), state(), call(), cli(), receive() (+9 more)

### Community 37 - "checks/ControlCheck.ps1"
Cohesion: 0.11
Nodes (16): Get-HeroPosition(), Invoke-Action(), Invoke-Drive(), Read-Pose(), Invoke-DialogCheck(), Compare-StoryCopies(), Invoke-StorySession(), Run-BreakRomanceBody() (+8 more)

### Community 38 - "src/Story/RecipeValidator.cs"
Cohesion: 0.08
Nodes (26): ExpectedChange, guid, kind, state, value, RecipeBaseSave, file, saveId (+18 more)

### Community 39 - "src/Story/BranchTracer.cs"
Cohesion: 0.17
Nodes (7): BlueprintEntry, FullPath, Guid, Name, RelativePath, TypeName, BranchTracer

### Community 40 - "src/Bridge/SaveProfile.cs"
Cohesion: 0.12
Nodes (3): SaveProfile, InputPath, SaveProfile

### Community 41 - "checks/RunRecipe.ps1"
Cohesion: 0.20
Nodes (17): Compare-RecipeOrder(), Compare-RecipeValues(), Get-RecipeFieldValue(), Invoke-RecipeSteps(), Test-RecipeDeadline(), Test-RecipeNumber(), Test-RecipeStepProp(), Test-Reply() (+9 more)

### Community 43 - "src/Wire.cs"
Cohesion: 0.10
Nodes (19): AreaProbe, AreaPage, frame, issue, items, next, skipped, snapshot (+11 more)

### Community 45 - "checks/McpConfig.ps1"
Cohesion: 0.21
Nodes (12): Send-Rpc(), Test-McpEntry(), Pathfinder Toolkit, WotR · протокол наблюдения v1, Досье спутника, Проектные решения, Локальный MCP-интерфейс PathfinderToolkit, Рецепты разработки модов (+4 more)

### Community 46 - "checks/Graph.py"
Cohesion: 0.11
Nodes (5): audit(), page(), build(), main(), write_dependencies()

### Community 47 - "recipes/recipe.schema.json"
Cohesion: 0.10
Nodes (20): const, additionalProperties, not, pattern, type, oneOf, const, properties (+12 more)

### Community 48 - "src/Story/SaveRanker.cs"
Cohesion: 0.10
Nodes (21): ConditionDiff, actual, expected, kind, not, targetGuid, targetName, RankedSaveCandidate (+13 more)

### Community 49 - "11. Доступ агентов к игровой базе"
Cohesion: 0.24
Nodes (20): Поиск из проекта мода, Где искать данные Kingmaker и WotR, Статическая проверка мода до запуска игры, Карта пересечений Harmony и патчей Owlcat, 11. Доступ агентов к игровой базе, 13. Рецепты и диагностика модов, 11.1.1 · Карта локальных индексов обеих игр, 11.1.2 · Проверка чтения метаданных .NET (+12 more)

### Community 50 - ".github/workflows/offline.yml"
Cohesion: 0.10
Nodes (19): jobs, offline, name, runs-on, steps, timeout-minutes, on, pull_request (+11 more)

### Community 51 - "src/Story/ConditionModels.cs"
Cohesion: 0.10
Nodes (20): ConditionNode, children, currentDialog, etudeStates, exceptSpecifiedValues, flagValues, kind, maxValue (+12 more)

### Community 53 - "src/Metadata/update_impact.py"
Cohesion: 0.20
Nodes (14): api_track_key(), capture_snapshot(), compare_snapshots(), default_baseline_path(), _emit_json(), _extract_consumers_from_patch_map(), _inspect_api_db(), _inspect_bp_db() (+6 more)

### Community 54 - "src/Metadata/story_atlas_ui/inspector.js"
Cohesion: 0.26
Nodes (18): buildHookSnippet(), collectNodeStateRefs(), walkAct(), walkCond(), createInspector(), onRefClick(), renderActionList(), renderBody() (+10 more)

### Community 55 - "checks/StoryAtlasIndexTests.py"
Cohesion: 0.12
Nodes (6): StoryAtlasCliTests, materialize_fixture(), StoryAtlasIndexTests, sha256_file(), StoryAtlasSaveTests, write_zks()

### Community 56 - "src/Story/ConditionModels.cs"
Cohesion: 0.13
Nodes (12): PathfinderToolkit.Story, LocationTriggerInfo, linkedAreaPartGuid, linkedAreaPartName, sourceGuid, sourceName, sourcePath, sourceType (+4 more)

### Community 57 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.11
Nodes (18): StoredSnapshot, adapter, area, areaFrame, areaUnits, bridgeBuild, bridgeHash, capturedAtUtc (+10 more)

### Community 59 - "src/Story/ConditionModels.cs"
Cohesion: 0.19
Nodes (10): ExampleState, answerAvailable, etudes, flags, label, objectives, quests, selectedAnswers (+2 more)

### Community 60 - "src/Story/ConditionModels.cs"
Cohesion: 0.12
Nodes (17): BranchMap, alternativeGroups, ancestry, answerGuid, answerName, answerPath, availableExample, blockedExample (+9 more)

### Community 61 - "src/Story/SaveComparer.cs"
Cohesion: 0.12
Nodes (17): SaveComparisonReport, diffs, equal, etudeCountA, etudeCountB, excludedVolatileFields, fileA, fileB (+9 more)

### Community 62 - "src/Wire.cs"
Cohesion: 0.12
Nodes (17): BlueprintSnapshot, assembly, components, dataJson, evidence, found, guid, inPack (+9 more)

### Community 63 - "06. Собственные модели и иконки"
Cohesion: 0.26
Nodes (9): 00.3.1 · Локальные артефакты на 22.12.2026, Ресурсы, модели и иконки WotR · Этап 06, 06. Собственные модели и иконки, 06.1.1 · Выбор Unity для игровых ресурсов, 06.1.2 · Жетон с материалом и иконкой, 06.1.3 · Связь префаба с предметом, 06.2.1 · Визуальная проверка в WotR, 06.2.2 · Ресурсы после перезапуска и удаления (+1 more)

### Community 65 - "src/Bridge/BlueprintProbe.cs"
Cohesion: 0.21
Nodes (4): SafeSharedStringConverter, CanRead, SafeUnityObjectConverter, CanRead

### Community 70 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.15
Nodes (12): SavedPartyMember, activatableAbilities, buffs, equipment, guid, handSet, instance, name (+4 more)

### Community 71 - "src/Wire.cs"
Cohesion: 0.15
Nodes (11): ModProbe, ModStateInfo, active, assemblyName, assemblyVersion, dllSha256, enabled, found (+3 more)

### Community 72 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): EtudeInfo, activationConditions, conflictingGroups, cycleDetected, guid, linkedAreaPartGuid, linkedAreaPartName, linkedAreaPartPath (+5 more)

### Community 73 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): ParentStep, alignmentRequirement, cycleDetected, guid, mythicRequirement, name, nodeConditions, path (+5 more)

### Community 77 - "src/Wire.cs"
Cohesion: 0.17
Nodes (12): PartyMember, activatableAbilities, buffs, equipment, guid, handSet, instance, name (+4 more)

### Community 78 - "src/Wire.cs"
Cohesion: 0.17
Nodes (12): UnitStateSnapshot, activatableAbilities, buffs, guid, instance, issues, matchedCount, name (+4 more)

### Community 79 - "01. Связь с WotR"
Cohesion: 0.33
Nodes (10): Invoke-BridgeSmoke(), Read-BridgeStatus(), Wait-BridgeMenu(), 01. Связь с WotR, 01.1.1 · Когда меню действительно готово, 01.1.2 · Разделить клиент и игровой мод, 01.1.3 · Канал связи и главный поток, 01.2.1 · Запуск только своей сборки (+2 more)

### Community 82 - "checks/UpdateImpactTests.py"
Cohesion: 0.51
Nodes (4): make_api_db(), make_bp_db(), make_patch_map(), UpdateImpactTests

### Community 83 - "src/Metadata/progress.js"
Cohesion: 0.40
Nodes (10): groupsByKind, hasSave(), recorded(), recordProgress(), refreshProgress(), stepState(), summaryProgress(), valueText() (+2 more)

### Community 84 - "src/Wire.cs"
Cohesion: 0.18
Nodes (11): UnitActivatableAbilityInfo, buffGuid, guid, hasIcon, iconId, iconName, isAvailable, isCustomIcon (+3 more)

### Community 85 - "src/Wire.cs"
Cohesion: 0.18
Nodes (11): UnitPortraitInfo, blueprintGuid, customId, hasSmallSprite, id, isCustom, smallSpriteId, smallSpriteName (+3 more)

### Community 86 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.20
Nodes (10): SavedUnit, active, guid, instance, orientation, originalGuid, playerFaction, x (+2 more)

### Community 87 - "src/Wire.cs"
Cohesion: 0.20
Nodes (10): BlueprintComponentInfo, assembly, disabled, index, modId, modVersion, name, type (+2 more)

### Community 90 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.22
Nodes (9): FreshnessState, activeSession, areaMatches, currentFrame, currentState, processAlive, sameSession, stale (+1 more)

### Community 91 - "src/Metadata/save_panel.js"
Cohesion: 0.25
Nodes (6): clearSave, commitSave(), drawSave(), message, panel, pick

### Community 93 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.25
Nodes (6): SavedParty, count, heroId, issues, portraits, roster

### Community 94 - "src/Metadata/story_atlas_ui/save_overlay.js"
Cohesion: 0.43
Nodes (6): compareDialogNode(), evalAst(), walk(), evalAtom(), evaluateDialogNode(), flip()

### Community 96 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.29
Nodes (6): SavedArea, bridgeSnapshot, issue, items, skipped, total

### Community 98 - "src/Wire.cs"
Cohesion: 0.29
Nodes (7): BlueprintEvidence, assembly, detail, kind, modId, modVersion, typeName

### Community 99 - "src/Wire.cs"
Cohesion: 0.29
Nodes (7): UnitBuffInfo, guid, hasIcon, iconId, iconName, isCustomIcon, name

### Community 102 - "src/Mcp/RecipeCatalog.cs"
Cohesion: 0.33
Nodes (6): FieldKind, Bool, Guid, Int, Number, String

### Community 103 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.33
Nodes (6): BridgeSessionInfo, Hash, Key, Pid, SaveId, StartTicks

### Community 104 - "checks/UnityResourceSurvey.py"
Cohesion: 0.60
Nodes (3): main(), manifest(), references()

### Community 107 - "src/Wire.cs"
Cohesion: 0.50
Nodes (4): EquipmentSlot, guid, occupied, slot

## Knowledge Gaps
- **654 isolated node(s):** `name`, `branches`, `branches`, `contents`, `runs-on` (+649 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1000 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **39 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Журнал проверок` connect `04. Интерфейс агента` to `03. Автономный тест мода`, `checks/IndexSurvey.py`, `src/Metadata/companion.py`, `00. Среда разработки`, `src/Metadata/story_viewer.py`, `02. Изоляция и загрузка`, `src/Mcp/ToolkitEngine.cs`, `src/Metadata/story_atlas.py`, `12. Механики, персонажи и ресурсы`, `src/Metadata/dialog_builder.py`, `checks/StoryAtlasWebTests.py`, `checks/StoryAtlasViewerTests.cjs`, `checks/BlueprintDiffTests.py`, `src/Metadata/patch_map.py`, `src/Metadata/modcheck.py`, `src/Metadata/story_atlas_ui/graph.js`, `checks/fixtures/TestCompanionV2/TestCompanionV2.csproj`, `08. Конструктор тестовых сценариев`, `src/Metadata/blueprint_diff.py`, `checks/DiscoveryCheck.py`, `checks/ControlCheck.ps1`, `src/Story/RecipeValidator.cs`, `checks/RunRecipe.ps1`, `src/Bridge/Bridge.csproj`, `checks/McpConfig.ps1`, `checks/Graph.py`, `11. Доступ агентов к игровой базе`, `src/Bridge/AbilityControl.cs`, `src/Metadata/update_impact.py`, `src/Metadata/story_atlas_ui/inspector.js`, `src/Story/ConditionModels.cs`, `06. Собственные модели и иконки`, `checks/TokenCheck.cs`, `src/Bridge/Info.json`, `01. Связь с WotR`, `checks/CompanionMigration.ps1`, `src/Metadata/story_atlas_ui/save_overlay.js`, `checks/UnityResourceSurvey.py`?**
  _High betweenness centrality (0.040) - this node is a cross-community bridge._
- **What connects `name`, `branches`, `branches` to the rest of the system?**
  _654 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `src/Bridge/UiControl.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.07042253521126761 - nodes in this community are weakly interconnected._
- **Why does `07.1.2 · Отдельный адаптер Kingmaker` connect `02. Изоляция и загрузка` to `04. Интерфейс агента`, `src/Mcp/ToolkitEngine.cs`, `src/Bridge/Info.json`, `src/Bridge/AbilityControl.cs`?**
  _High betweenness centrality (0.039) - this node is a cross-community bridge._
- **Should `checks/fixtures/TestCompanionV2/Entry.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.056338028169014086 - nodes in this community are weakly interconnected._
- **Why does `07.1.1 · Карта различий Kingmaker` connect `02. Изоляция и загрузка` to `00. Среда разработки`?**
  _High betweenness centrality (0.033) - this node is a cross-community bridge._
- **Should `03. Автономный тест мода` be split into smaller, more focused modules?**
  _Cohesion score 0.06169772256728778 - nodes in this community are weakly interconnected._
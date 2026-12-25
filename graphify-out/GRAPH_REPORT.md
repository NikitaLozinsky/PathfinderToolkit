# Graph Report - PathfinderToolkit  (2026-12-25)

## Навигация по проекту

Откройте [граф проекта](graph.html), найдите номер задачи через поиск и выберите узел для просмотра связей. В [диаграммах по этапам](DEPENDENCIES.md) стрелки ведут от карточки к необходимым условиям. В JSON это рёбра `depends_on`.

[Сводка](../tasks/README.md) · [Дорожная карта](../ROADMAP.md) · [Код Bridge](../src/Bridge/Entry.cs) · [Клиент](../src/Client/Program.cs)

Состояние карточек и зависимости читаются из Markdown. Структура кода получена из AST Graphify. Архитектурные соответствия между этапами и реализацией помечены INFERRED. Файл checks/token.sculta представлен только ссылкой из Model.ps1. Для обновления запустите `./checks/Graph.ps1` в корне проекта после проверки статусов.

## Corpus Check
- 455 files · ~288,620 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 8 file(s) not represented in the graph (top: (none) 4, .pyw 2, .props 1)

## Summary
- 2568 nodes · 6499 edges · 126 communities (90 shown, 36 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 337 edges (avg confidence: 0.78)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- src/Bridge/UiControl.cs
- checks/fixtures/TestCompanionV2/Entry.cs
- src/Wire.cs
- checks/StoryAtlasIndexTests.py
- 03. Автономный тест мода
- 11. Доступ агентов к игровой базе
- 02. Изоляция и загрузка
- 09. Интерактивный браузер блюпринтов
- src/Mcp/RecipeCatalog.cs
- src/Mcp/ToolkitEngine.cs
- src/Mcp/SceneSnapshot.cs
- src/Metadata/story_atlas_ui/app.js
- src/Wire.cs
- src/Mcp/SceneSnapshot.cs
- src/Metadata/companion.py
- 13. Рецепты и диагностика модов
- recipes/recipe-v2.schema.json
- src/Metadata/story_atlas.py
- 00. Среда разработки
- src/Metadata/dialog_builder.py
- src/Metadata/patch_map.py
- src/Story/BlueprintIndex.cs
- checks/CompanionMigration.ps1
- src/Story/SaveRanker.cs
- checks/BlueprintDiffTests.py
- src/Bridge/AssetProbe.cs
- 05. Генератор сюжетных сохранений
- recipes/request.schema.json
- src/Mcp/Models.cs
- recipes/request-v2.schema.json
- checks/fixtures/TestCompanionV2/TestCompanionV2.csproj
- src/Metadata/blueprint_diff.py
- src/Story/SaveRanker.cs
- checks/ControlCheck.ps1
- checks/ViewerTests.cjs
- checks/StoryAtlasSaveTests.py
- src/Story/ConditionModels.cs
- src/Story/RecipeValidator.cs
- src/Bridge/SaveProfile.cs
- src/Metadata/modcheck.py
- src/Mcp/Mcp.csproj
- src/Story/SaveRanker.cs
- checks/McpTestClient.ps1
- 04. Интерфейс агента
- checks/Graph.py
- src/Metadata/blueprints.py
- src/Story/ConditionModels.cs
- src/Metadata/story_viewer.py
- src/Wire.cs
- src/Story/ConditionModels.cs
- recipes/recipe.schema.json
- src/Story/RecipeValidator.cs
- src/Story/SaveRanker.cs
- .github/workflows/offline.yml
- src/Metadata/story_atlas_query.py
- src/Bridge/AbilityControl.cs
- src/Bridge/Bridge.csproj
- checks/ModCheckTests.py
- src/Metadata/story_atlas_save.py
- src/Wire.cs
- checks/RecipeSteps.ps1
- checks/DialogBuilderTests.py
- src/Bridge/BlueprintProbe.cs
- src/Bridge/UiProbe.cs
- src/Mcp/McpServer.cs
- src/Bridge/TokenProbe.cs
- checks/RecruitmentCheck.py
- src/Bridge/PartyProbe.cs
- src/Mcp/SceneSnapshot.cs
- src/Wire.cs
- src/Story/ConditionModels.cs
- src/Bridge/BlueprintProbe.cs
- checks/BlueprintAcceptance.py
- src/Mcp/PathGuard.cs
- src/Metadata/story_atlas.py
- src/Wire.cs
- src/Wire.cs
- checks/PatchMapTests.py
- src/Metadata/progress.js
- src/Wire.cs
- src/Wire.cs
- checks/BladeAssets.py
- src/Mcp/DetachedProcess.cs
- src/Metadata/Metadata.csproj
- src/Wire.cs
- checks/StoryAtlasMcpTests.py
- src/Bridge/Entry.cs
- src/Mcp/SceneSnapshot.cs
- src/Mcp/ToolkitEngine.cs
- src/Metadata/save_panel.js
- checks/BlueprintIndexTests.py
- checks/StoryAtlasWebTests.py
- src/Story/ConditionModels.cs
- checks/unity/PfKitAssetBuild.cs
- src/Mcp/SceneSnapshot.cs
- src/Mcp/SceneSnapshot.cs
- src/Metadata/story_viewer.py
- src/Metadata/viewer.py
- src/Wire.cs
- src/Wire.cs
- src/Bridge/BlueprintProbe.cs
- src/Mcp/RecipeCatalog.cs
- src/Mcp/SceneSnapshot.cs
- checks/UnityResourceSurvey.py
- src/Bridge/BlueprintProbe.cs
- checks/BridgeSmoke.ps1
- src/Wire.cs
- src/Kingmaker/Kingmaker.csproj

## God Nodes (most connected - your core abstractions)
1. `Журнал проверок` - 234 edges
2. `Pathfinder Toolkit · Память проекта` - 116 edges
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

## Communities (126 total, 36 thin omitted)

### Community 0 - "src/Bridge/UiControl.cs"
Cohesion: 0.07
Nodes (5): Control, View, ActionState, StoryProbe, RestObserver

### Community 1 - "checks/fixtures/TestCompanionV2/Entry.cs"
Cohesion: 0.06
Nodes (6): Entry, JoinParty, Entry, JoinParty, Entry, TokenVisualComponent

### Community 2 - "src/Wire.cs"
Cohesion: 0.03
Nodes (67): Wire, adapter, answerLists, answers, area, arg, assetBounds, assetDetail (+59 more)

### Community 3 - "checks/StoryAtlasIndexTests.py"
Cohesion: 0.06
Nodes (4): write(), StoryAtlasCliTests, materialize_fixture(), StoryAtlasIndexTests

### Community 4 - "03. Автономный тест мода"
Cohesion: 0.07
Nodes (32): Read-Units(), Test-AreaUnits(), Assert-CompanionLog(), Read-MeetingDialog(), Test-CompanionChoice(), Test-CompanionRoster(), Invoke-McpTool(), Send-Mcp() (+24 more)

### Community 5 - "11. Доступ агентов к игровой базе"
Cohesion: 0.08
Nodes (62): Где искать данные Kingmaker и WotR, 11. Доступ агентов к игровой базе, 12. Механики, персонажи и ресурсы, 23. Лаборатория классов и геймдизайна, 11.1.1 · Карта локальных индексов обеих игр, 11.1.2 · Проверка чтения метаданных .NET, 11.2.1 · Единый поиск по локальным источникам, 11.2.2 · Поиск через действующий MCP Toolkit (+54 more)

### Community 6 - "02. Изоляция и загрузка"
Cohesion: 0.11
Nodes (30): Send-Bridge(), Wait-BridgeState(), Invoke-KmSession(), Send-Km(), Wait-Km(), Get-KmBaseline(), Import-KmSlot(), Move-KmSidecar() (+22 more)

### Community 7 - "09. Интерактивный браузер блюпринтов"
Cohesion: 0.10
Nodes (49): Дорожная карта, Независимый спутник WotR · минимальный состав, 09. Интерактивный браузер блюпринтов, 14. Наблюдение за объектами WotR, 15. Управление персонажем и камерой, 16. Лаборатория 3D-моделей, 17. Объекты в существующих областях, 18. Независимый спутник WotR (+41 more)

### Community 8 - "src/Mcp/RecipeCatalog.cs"
Cohesion: 0.12
Nodes (9): FieldRef, Recipe, RecipeCatalog, RecipePlan, verifyAtRuntime, RecipeStep, RecipeTargetMod, UiSelector (+1 more)

### Community 9 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.18
Nodes (5): ToolkitErrorException, Code, Details, ToolkitEngine, RepoRoot

### Community 10 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.04
Nodes (45): SavedUnit, active, guid, instance, orientation, originalGuid, playerFaction, x (+37 more)

### Community 11 - "src/Metadata/story_atlas_ui/app.js"
Cohesion: 0.13
Nodes (42): api(), applyAccent(), applyDensity(), applyLang(), applySidebar(), applyTheme(), applyZoom(), buildMacroMapSvg() (+34 more)

### Community 12 - "src/Wire.cs"
Cohesion: 0.04
Nodes (45): UiElementInfo, activeInHierarchy, activeSelf, anchoredX, anchoredY, canvasRenderMode, canvasScaleFactor, childCount (+37 more)

### Community 13 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.15
Nodes (5): SceneSnapshot, SavedEquipmentSlot, guid, occupied, slot

### Community 14 - "src/Metadata/companion.py"
Cohesion: 0.11
Nodes (28): managed(), camelia_recruitment(), catalog(), dossier(), guides(), normalize(), render(), romance_meta() (+20 more)

### Community 15 - "13. Рецепты и диагностика модов"
Cohesion: 0.12
Nodes (42): Авторское описание диалогов и сборка блюпринтов WotR (19.1.1), Журнал проверок, Статическая проверка мода до запуска игры, Карта пересечений Harmony и патчей Owlcat, 13. Рецепты и диагностика модов, 19. Диалоги, квесты и отношения, 20. Контрольные точки и проверка маршрутов, 22. Совместимость сохранений между версиями мода (+34 more)

### Community 16 - "recipes/recipe-v2.schema.json"
Cohesion: 0.05
Nodes (40): const, additionalProperties, type, pattern, type, type, pattern, type (+32 more)

### Community 17 - "src/Metadata/story_atlas.py"
Cohesion: 0.11
Nodes (34): act_tag_for(), blueprints_revision(), build(), build_analytical_views(), check_conflicts(), classify_condition(), condition_target_and_params(), decode_doc() (+26 more)

### Community 18 - "00. Среда разработки"
Cohesion: 0.12
Nodes (27): Pathfinder Toolkit, 00.3.1 · Локальные артефакты на 22.12.2026, Ресурсы, модели и иконки WotR · Этап 06, Как вести задачи, НОМЕР · Название, Рабочее окружение, 00. Среда разработки, 01. Связь с WotR (+19 more)

### Community 19 - "src/Metadata/dialog_builder.py"
Cohesion: 0.13
Nodes (22): check_vanilla_conflicts(), cs_ident(), cs_str(), _emit_actions_expr(), _emit_conditions_expr(), emit_csharp(), _emit_cue_selection_expr(), JsonLineParser (+14 more)

### Community 20 - "src/Metadata/patch_map.py"
Cohesion: 0.10
Nodes (26): analyze_owlcat_patches(), build_harmony_targets_and_overlaps(), build_patch_map(), _check_injections(), _collect_patch_field_ops(), default_omm_dir(), default_omm_settings(), default_umm_dir() (+18 more)

### Community 21 - "src/Story/BlueprintIndex.cs"
Cohesion: 0.11
Nodes (15): BlueprintEntry, FullPath, Guid, Name, RelativePath, TypeName, BlueprintIndex, CacheDoc (+7 more)

### Community 22 - "checks/CompanionMigration.ps1"
Cohesion: 0.08
Nodes (11): Invoke-TestBuild(), Invoke-DriveAction(), Invoke-McpTool(), Invoke-DriveAction(), Invoke-McpTool(), Send-Mcp(), Эталон спутника 22.1.1, net8.0-windows (+3 more)

### Community 23 - "src/Story/SaveRanker.cs"
Cohesion: 0.08
Nodes (25): SaveRanker, EvalOutcome, Mismatched, Satisfied, Unknown, SaveSnapshot, Area, Campaign (+17 more)

### Community 24 - "checks/BlueprintDiffTests.py"
Cohesion: 0.12
Nodes (19): main(), make_agate_dump(), make_runtime_agate_data(), make_test_index(), make_wire(), call(), cli(), receive() (+11 more)

### Community 25 - "src/Bridge/AssetProbe.cs"
Cohesion: 0.14
Nodes (3): TokenCheck, PfKitEval, AssetProbe

### Community 26 - "05. Генератор сюжетных сохранений"
Cohesion: 0.15
Nodes (22): Send-Rpc(), Test-McpEntry(), Форматы блюпринтов WotR и Kingmaker, Реестр идентификаторов модификации, WotR · протокол наблюдения v1, Досье спутника, Проектные решения, Поиск из проекта мода (+14 more)

### Community 27 - "recipes/request.schema.json"
Cohesion: 0.06
Nodes (31): additionalProperties, oneOf, const, properties, recipeId, revision, saveId, timeoutSeconds (+23 more)

### Community 28 - "src/Mcp/Models.cs"
Cohesion: 0.09
Nodes (21): RunRecord, cancelRequestedUtc, createdUtc, directory, error, maxAttempts, negative, owner (+13 more)

### Community 29 - "recipes/request-v2.schema.json"
Cohesion: 0.06
Nodes (30): additionalProperties, oneOf, const, properties, recipeId, revision, saveId, timeoutSeconds (+22 more)

### Community 30 - "checks/fixtures/TestCompanionV2/TestCompanionV2.csproj"
Cohesion: 0.12
Nodes (4): net48, Microsoft.NET.Sdk, PathfinderToken, PathfinderTestCompanion

### Community 31 - "src/Metadata/blueprint_diff.py"
Cohesion: 0.13
Nodes (19): add_light(), dist_to_seg(), render_view(), _build_provenance(), compare_snapshot(), _diff_components(), comp_key(), match_unmatched() (+11 more)

### Community 32 - "src/Story/SaveRanker.cs"
Cohesion: 0.07
Nodes (27): BranchTargetSpec, alternativeGroups, campaign, irreversiblePoints, requiredConditions, schemaVersion, targetAnswerGuid, unknownConditions (+19 more)

### Community 33 - "checks/ControlCheck.ps1"
Cohesion: 0.11
Nodes (16): Get-HeroPosition(), Invoke-Action(), Invoke-Drive(), Read-Pose(), Invoke-DialogCheck(), Compare-StoryCopies(), Invoke-StorySession(), Run-BreakRomanceBody() (+8 more)

### Community 34 - "checks/ViewerTests.cjs"
Cohesion: 0.09
Nodes (15): assert, file(), fs, main(), path, root, assert, {chromium} (+7 more)

### Community 35 - "checks/StoryAtlasSaveTests.py"
Cohesion: 0.12
Nodes (14): sha256_file(), StoryAtlasSaveTests, ev(), write_zks(), build(), read_dll(), search(), add() (+6 more)

### Community 36 - "src/Story/ConditionModels.cs"
Cohesion: 0.08
Nodes (26): BranchMap, alternativeGroups, ancestry, answerGuid, answerName, answerPath, availableExample, blockedExample (+18 more)

### Community 37 - "src/Story/RecipeValidator.cs"
Cohesion: 0.08
Nodes (26): ExpectedChange, guid, kind, state, value, RecipeBaseSave, file, saveId (+18 more)

### Community 38 - "src/Bridge/SaveProfile.cs"
Cohesion: 0.10
Nodes (3): SaveProfile, InputPath, SaveProfile

### Community 39 - "src/Metadata/modcheck.py"
Cohesion: 0.15
Nodes (21): compare(), session(), call(), rpc(), state(), server(), survey(), database() (+13 more)

### Community 40 - "src/Mcp/Mcp.csproj"
Cohesion: 0.19
Nodes (5): PathfinderToolkit.Mcp, Pathfinder Toolkit · Память проекта, Источники Unity-ресурсов, net8.0-windows, Microsoft.NET.Sdk

### Community 41 - "src/Story/SaveRanker.cs"
Cohesion: 0.14
Nodes (3): GameControl, SaveComparer, SaveReader

### Community 42 - "checks/McpTestClient.ps1"
Cohesion: 0.11
Nodes (7): Call-Tool(), Close-Mcp(), Open-ConfiguredMcp(), Send-Rpc(), Invoke-StageTool(), Invoke-RecipePreview(), Проверки состояния WotR

### Community 43 - "04. Интерфейс агента"
Cohesion: 0.15
Nodes (25): 04. Интерфейс агента, 07. Поддержка Kingmaker, 08. Конструктор тестовых сценариев, 10. Автоматические проверки боевых механик, 04.1.1 · Контракт MCP поверх исполнителя, 04.1.2 · Повторные и конкурирующие запросы, 04.2.1 · Подключение локального MCP, 04.2.2 · Продолжение наблюдения после обрыва (+17 more)

### Community 44 - "checks/Graph.py"
Cohesion: 0.09
Nodes (5): audit(), page(), build(), main(), write_dependencies()

### Community 45 - "src/Metadata/blueprints.py"
Cohesion: 0.18
Nodes (19): _load_dump_entry(), build(), decode(), files(), linked(), neighbors(), objects(), query() (+11 more)

### Community 46 - "src/Story/ConditionModels.cs"
Cohesion: 0.10
Nodes (17): PathfinderToolkit.Story, EtudeInfo, activationConditions, conflictingGroups, cycleDetected, guid, linkedAreaPartGuid, linkedAreaPartName (+9 more)

### Community 47 - "src/Metadata/story_viewer.py"
Cohesion: 0.19
Nodes (11): create_server(), dispatch(), _game_status(), main(), _open_ro(), _pick_title(), query_act_items(), query_quest_map() (+3 more)

### Community 48 - "src/Wire.cs"
Cohesion: 0.10
Nodes (19): AreaProbe, AreaPage, frame, issue, items, next, skipped, snapshot (+11 more)

### Community 49 - "src/Story/ConditionModels.cs"
Cohesion: 0.10
Nodes (20): ConditionNode, children, currentDialog, etudeStates, exceptSpecifiedValues, flagValues, kind, maxValue (+12 more)

### Community 50 - "recipes/recipe.schema.json"
Cohesion: 0.10
Nodes (20): const, additionalProperties, not, pattern, type, oneOf, const, properties (+12 more)

### Community 51 - "src/Story/RecipeValidator.cs"
Cohesion: 0.15
Nodes (15): RecipeIssue, code, guid, message, stepId, RecipeValidationResult, baseCopyUnchanged, baseSaveSha256After (+7 more)

### Community 52 - "src/Story/SaveRanker.cs"
Cohesion: 0.10
Nodes (21): ConditionDiff, actual, expected, kind, not, targetGuid, targetName, RankedSaveCandidate (+13 more)

### Community 53 - ".github/workflows/offline.yml"
Cohesion: 0.10
Nodes (19): jobs, offline, name, runs-on, steps, timeout-minutes, on, pull_request (+11 more)

### Community 54 - "src/Metadata/story_atlas_query.py"
Cohesion: 0.34
Nodes (15): check_revision(), clip_text(), export_markdown(), make_cursor_token(), _mermaid_label(), parse_cursor(), pick_texts(), query_catalog() (+7 more)

### Community 58 - "src/Metadata/story_atlas_save.py"
Cohesion: 0.23
Nodes (10): check_etude_conflicts(), eval_ast(), eval_atom(), evaluate_dialog_node(), _flip(), _linked(), load_save_state(), read_set() (+2 more)

### Community 59 - "src/Wire.cs"
Cohesion: 0.12
Nodes (17): BlueprintSnapshot, assembly, components, dataJson, evidence, found, guid, inPack (+9 more)

### Community 60 - "checks/RecipeSteps.ps1"
Cohesion: 0.28
Nodes (15): Compare-RecipeOrder(), Compare-RecipeValues(), Get-RecipeFieldValue(), Invoke-RecipeSteps(), Test-RecipeDeadline(), Test-RecipeNumber(), Test-RecipeStepProp(), Test-Reply() (+7 more)

### Community 63 - "src/Bridge/BlueprintProbe.cs"
Cohesion: 0.21
Nodes (4): SafeSharedStringConverter, CanRead, SafeUnityObjectConverter, CanRead

### Community 64 - "src/Bridge/UiProbe.cs"
Cohesion: 0.18
Nodes (4): ComputeOverlapArea(), FindUiObjects(), GetHierarchyPath(), TryGetScreenRect()

### Community 67 - "checks/RecruitmentCheck.py"
Cohesion: 0.24
Nodes (5): main(), make_save(), one(), require(), snapshot()

### Community 71 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.15
Nodes (12): SavedPartyMember, activatableAbilities, buffs, equipment, guid, handSet, instance, name (+4 more)

### Community 72 - "src/Wire.cs"
Cohesion: 0.15
Nodes (11): ModProbe, ModStateInfo, active, assemblyName, assemblyVersion, dllSha256, enabled, found (+3 more)

### Community 73 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): ParentStep, alignmentRequirement, cycleDetected, guid, mythicRequirement, name, nodeConditions, path (+5 more)

### Community 75 - "checks/BlueprintAcceptance.py"
Cohesion: 0.23
Nodes (5): main(), compare(), rpc(), measure(), peak_memory()

### Community 77 - "src/Metadata/story_atlas.py"
Cohesion: 0.27
Nodes (11): _exit_code(), export_markdown(), main(), open_readonly(), query_catalog(), query_dialog(), query_hooks(), query_impact() (+3 more)

### Community 78 - "src/Wire.cs"
Cohesion: 0.17
Nodes (12): PartyMember, activatableAbilities, buffs, equipment, guid, handSet, instance, name (+4 more)

### Community 79 - "src/Wire.cs"
Cohesion: 0.17
Nodes (12): UnitStateSnapshot, activatableAbilities, buffs, guid, instance, issues, matchedCount, name (+4 more)

### Community 81 - "src/Metadata/progress.js"
Cohesion: 0.40
Nodes (10): groupsByKind, hasSave(), recorded(), recordProgress(), refreshProgress(), stepState(), summaryProgress(), valueText() (+2 more)

### Community 82 - "src/Wire.cs"
Cohesion: 0.18
Nodes (11): UnitActivatableAbilityInfo, buffGuid, guid, hasIcon, iconId, iconName, isAvailable, isCustomIcon (+3 more)

### Community 83 - "src/Wire.cs"
Cohesion: 0.18
Nodes (11): UnitPortraitInfo, blueprintGuid, customId, hasSmallSprite, id, isCustom, smallSpriteId, smallSpriteName (+3 more)

### Community 84 - "checks/BladeAssets.py"
Cohesion: 0.31
Nodes (4): check(), inspect(), mesh(), BladeTests

### Community 85 - "src/Mcp/DetachedProcess.cs"
Cohesion: 0.38
Nodes (3): DetachedProcess, PROCESS_INFORMATION, STARTUPINFO

### Community 86 - "src/Metadata/Metadata.csproj"
Cohesion: 0.22
Nodes (4): net8.0, dnlib (3.1.0), Microsoft.NET.Sdk, PatchTargetSpec

### Community 87 - "src/Wire.cs"
Cohesion: 0.20
Nodes (10): BlueprintComponentInfo, assembly, disabled, index, modId, modVersion, name, type (+2 more)

### Community 88 - "checks/StoryAtlasMcpTests.py"
Cohesion: 0.42
Nodes (6): cli_call(), main(), session(), call(), rpc(), sha256_file()

### Community 90 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.22
Nodes (9): FreshnessState, activeSession, areaMatches, currentFrame, currentState, processAlive, sameSession, stale (+1 more)

### Community 91 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.22
Nodes (9): ToolError, code, details, message, ToolResult, data, error, ok (+1 more)

### Community 92 - "src/Metadata/save_panel.js"
Cohesion: 0.25
Nodes (6): clearSave, commitSave(), drawSave(), message, panel, pick

### Community 94 - "checks/StoryAtlasWebTests.py"
Cohesion: 0.32
Nodes (4): http_get(), http_post(), run_viewer(), StoryAtlasWebTests

### Community 95 - "src/Story/ConditionModels.cs"
Cohesion: 0.25
Nodes (8): LocationTriggerInfo, linkedAreaPartGuid, linkedAreaPartName, sourceGuid, sourceName, sourcePath, sourceType, triggerKind

### Community 97 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.29
Nodes (6): SavedParty, count, heroId, issues, portraits, roster

### Community 98 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.29
Nodes (6): SavedArea, bridgeSnapshot, issue, items, skipped, total

### Community 101 - "src/Wire.cs"
Cohesion: 0.29
Nodes (7): BlueprintEvidence, assembly, detail, kind, modId, modVersion, typeName

### Community 102 - "src/Wire.cs"
Cohesion: 0.29
Nodes (7): UnitBuffInfo, guid, hasIcon, iconId, iconName, isCustomIcon, name

### Community 104 - "src/Mcp/RecipeCatalog.cs"
Cohesion: 0.33
Nodes (6): FieldKind, Bool, Guid, Int, Number, String

### Community 105 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.33
Nodes (6): BridgeSessionInfo, Hash, Key, Pid, SaveId, StartTicks

### Community 106 - "checks/UnityResourceSurvey.py"
Cohesion: 0.60
Nodes (3): main(), manifest(), references()

### Community 108 - "checks/BridgeSmoke.ps1"
Cohesion: 1.00
Nodes (3): Invoke-BridgeSmoke(), Read-BridgeStatus(), Wait-BridgeMenu()

### Community 109 - "src/Wire.cs"
Cohesion: 0.50
Nodes (4): EquipmentSlot, guid, occupied, slot

## Knowledge Gaps
- **643 isolated node(s):** `name`, `branches`, `branches`, `contents`, `runs-on` (+638 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 978 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **36 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Журнал проверок` connect `13. Рецепты и диагностика модов` to `checks/StoryAtlasIndexTests.py`, `03. Автономный тест мода`, `11. Доступ агентов к игровой базе`, `02. Изоляция и загрузка`, `09. Интерактивный браузер блюпринтов`, `src/Metadata/companion.py`, `src/Metadata/story_atlas.py`, `00. Среда разработки`, `src/Metadata/dialog_builder.py`, `src/Metadata/patch_map.py`, `checks/CompanionMigration.ps1`, `checks/BlueprintDiffTests.py`, `05. Генератор сюжетных сохранений`, `checks/fixtures/TestCompanionV2/TestCompanionV2.csproj`, `src/Metadata/blueprint_diff.py`, `checks/ControlCheck.ps1`, `checks/ViewerTests.cjs`, `checks/StoryAtlasSaveTests.py`, `src/Story/RecipeValidator.cs`, `src/Metadata/modcheck.py`, `src/Mcp/Mcp.csproj`, `checks/McpTestClient.ps1`, `04. Интерфейс агента`, `checks/Graph.py`, `src/Metadata/blueprints.py`, `src/Story/ConditionModels.cs`, `src/Metadata/story_viewer.py`, `src/Metadata/story_atlas_query.py`, `src/Bridge/AbilityControl.cs`, `src/Bridge/Bridge.csproj`, `src/Metadata/story_atlas_save.py`, `checks/RecipeSteps.ps1`, `checks/TokenCheck.cs`, `src/Bridge/UiProbe.cs`, `checks/RecruitmentCheck.py`, `src/Bridge/Info.json`, `checks/BladeAssets.py`, `src/Metadata/Metadata.csproj`, `checks/StoryAtlasMcpTests.py`, `checks/UnityResourceSurvey.py`?**
  _High betweenness centrality (0.027) - this node is a cross-community bridge._
- **What connects `name`, `branches`, `branches` to the rest of the system?**
  _643 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `src/Bridge/UiControl.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.07042253521126761 - nodes in this community are weakly interconnected._
- **Should `checks/fixtures/TestCompanionV2/Entry.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.056338028169014086 - nodes in this community are weakly interconnected._
- **Should `src/Wire.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.028985507246376812 - nodes in this community are weakly interconnected._
- **Should `checks/StoryAtlasIndexTests.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06400409626216078 - nodes in this community are weakly interconnected._
- **Should `03. Автономный тест мода` be split into smaller, more focused modules?**
  _Cohesion score 0.0706605222734255 - nodes in this community are weakly interconnected._
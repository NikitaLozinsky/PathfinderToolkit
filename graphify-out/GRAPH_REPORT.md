# Graph Report - PathfinderToolkit  (2026-12-25)

## Навигация по проекту

Откройте [граф проекта](graph.html), найдите номер задачи через поиск и выберите узел для просмотра связей. В [диаграммах по этапам](DEPENDENCIES.md) стрелки ведут от карточки к необходимым условиям. В JSON это рёбра `depends_on`.

[Сводка](../tasks/README.md) · [Дорожная карта](../ROADMAP.md) · [Код Bridge](../src/Bridge/Entry.cs) · [Клиент](../src/Client/Program.cs)

Состояние карточек и зависимости читаются из Markdown. Структура кода получена из AST Graphify. Архитектурные соответствия между этапами и реализацией помечены INFERRED. Файл checks/token.sculta представлен только ссылкой из Model.ps1. Для обновления запустите `./checks/Graph.ps1` в корне проекта после проверки статусов.

## Corpus Check
- 442 files · ~249,246 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 6 file(s) not represented in the graph (top: (none) 4, .props 1, .pyw 1)

## Summary
- 2360 nodes · 5808 edges · 120 communities (86 shown, 34 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 334 edges (avg confidence: 0.78)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- src/Bridge/UiControl.cs
- checks/fixtures/TestCompanionV2/Entry.cs
- 03. Автономный тест мода
- src/Wire.cs
- 12. Механики, персонажи и ресурсы
- 04. Интерфейс агента
- 02. Изоляция и загрузка
- 09. Интерактивный браузер блюпринтов
- src/Mcp/ToolkitEngine.cs
- src/Mcp/RecipeCatalog.cs
- src/Wire.cs
- src/Mcp/SceneSnapshot.cs
- checks/CompanionAudit.py
- recipes/recipe-v2.schema.json
- src/Metadata/dialog_builder.py
- src/Metadata/patch_map.py
- src/Story/ConditionModels.cs
- 11. Доступ агентов к игровой базе
- src/Story/SaveRanker.cs
- src/Bridge/AssetProbe.cs
- recipes/request.schema.json
- src/Metadata/blueprints.py
- checks/fixtures/TestCompanionV2/TestCompanionV2.csproj
- recipes/request-v2.schema.json
- src/Metadata/blueprint_diff.py
- 00. Среда разработки
- src/Metadata/modcheck.py
- checks/ControlCheck.ps1
- checks/ViewerTests.cjs
- src/Bridge/SaveProfile.cs
- src/Story/RecipeValidator.cs
- src/Mcp/Mcp.csproj
- src/Metadata/api.py
- src/Metadata/refresh.py
- checks/BlueprintDiffTests.py
- src/Story/BlueprintIndex.cs
- checks/RunRecipe.ps1
- src/Bridge/Bridge.csproj
- src/Bridge/PartyProbe.cs
- src/Bridge/UiProbe.cs
- src/Wire.cs
- src/Story/RecipeValidator.cs
- checks/CompanionMigration.ps1
- 05. Генератор сюжетных сохранений
- recipes/recipe.schema.json
- src/Story/SaveRanker.cs
- .github/workflows/offline.yml
- src/Story/ConditionModels.cs
- src/Metadata/companion.py
- 07. Поддержка Kingmaker
- src/Metadata/checkpoints.py
- checks/IndexSurvey.py
- src/Mcp/Models.cs
- src/Mcp/SceneSnapshot.cs
- checks/ModCheckTests.py
- src/Mcp/PathGuard.cs
- src/Story/BranchTracer.cs
- src/Story/SaveComparer.cs
- src/Wire.cs
- checks/DialogBuilderTests.py
- checks/Graph.py
- src/Bridge/BlueprintProbe.cs
- src/Story/SaveRanker.cs
- src/Mcp/McpServer.cs
- src/Bridge/TokenProbe.cs
- src/Story/SaveRanker.cs
- checks/RecruitmentCheck.py
- src/Mcp/SceneSnapshot.cs
- src/Wire.cs
- src/Story/ConditionModels.cs
- src/Story/ConditionModels.cs
- src/Bridge/BlueprintProbe.cs
- src/Wire.cs
- src/Wire.cs
- checks/PatchMapTests.py
- src/Mcp/Models.cs
- src/Metadata/progress.js
- src/Wire.cs
- src/Wire.cs
- src/Mcp/DetachedProcess.cs
- src/Mcp/SceneSnapshot.cs
- src/Wire.cs
- src/Story/SaveRanker.cs
- src/Bridge/Entry.cs
- src/Mcp/SceneSnapshot.cs
- src/Mcp/ToolkitEngine.cs
- src/Metadata/save_panel.js
- checks/BlueprintIndexTests.py
- src/Metadata/Metadata.csproj
- src/Mcp/SceneSnapshot.cs
- src/Metadata/viewer.py
- checks/unity/PfKitAssetBuild.cs
- src/Mcp/SceneSnapshot.cs
- src/Wire.cs
- src/Wire.cs
- src/Bridge/BlueprintProbe.cs
- src/Mcp/RecipeCatalog.cs
- src/Mcp/SceneSnapshot.cs
- src/Bridge/BlueprintProbe.cs
- checks/BridgeSmoke.ps1
- src/Wire.cs
- src/Client/Client.csproj
- src/Kingmaker/Kingmaker.csproj

## God Nodes (most connected - your core abstractions)
1. `Журнал проверок` - 213 edges
2. `Wire` - 100 edges
3. `Pathfinder Toolkit · Память проекта` - 100 edges
4. `Дорожная карта` - 92 edges
5. `Статусы задач Pathfinder Toolkit` - 64 edges
6. `ToolkitErrorException` - 51 edges
7. `Control` - 50 edges
8. `23. Лаборатория классов и геймдизайна` - 44 edges
9. `SceneSnapshot` - 43 edges
10. `ToolkitEngine` - 36 edges

## Surprising Connections (you probably didn't know these)
- `Invoke-TestBuild()` --calls--> `dotnet`  [INFERRED]
  checks/BlueprintIdTests.ps1 → .mcp.json
- `Invoke-DialogCheck()` --calls--> `dotnet`  [INFERRED]
  checks/DialogCheck.ps1 → .mcp.json
- `Invoke-StageTool()` --calls--> `dotnet`  [INFERRED]
  checks/RecipeLive.ps1 → .mcp.json
- `Invoke-RecipePreview()` --calls--> `dotnet`  [INFERRED]
  checks/RecipeTests.ps1 → .mcp.json
- `Invoke-RecipeV2Preflight()` --calls--> `dotnet`  [INFERRED]
  checks/RunRecipe.ps1 → .mcp.json

## Import Cycles
- None detected.

## Communities (120 total, 34 thin omitted)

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

### Community 4 - "12. Механики, персонажи и ресурсы"
Cohesion: 0.07
Nodes (66): 12. Механики, персонажи и ресурсы, 23. Лаборатория классов и геймдизайна, 25. Сюжетный атлас диалогов и квестов, 11.2.1 · Единый поиск по локальным источникам, 11.2.3 · Обнаружение базы из проектов модов, 12.1.1 · Способности, заклинания и эффекты, 12.1.2 · Прогрессии персонажей и требования, 12.1.3 · Предметы, оружие и зачарования (+58 more)

### Community 5 - "04. Интерфейс агента"
Cohesion: 0.10
Nodes (31): Invoke-DialogCheck(), Send-Rpc(), Test-McpEntry(), Pathfinder Toolkit, Pathfinder Toolkit · Память проекта, WotR · протокол наблюдения v1, Как вести задачи, Досье спутника (+23 more)

### Community 6 - "02. Изоляция и загрузка"
Cohesion: 0.10
Nodes (33): Send-Bridge(), Wait-BridgeState(), Invoke-KmSession(), Send-Km(), Wait-Km(), Get-KmBaseline(), Import-KmSlot(), Move-KmSidecar() (+25 more)

### Community 7 - "09. Интерактивный браузер блюпринтов"
Cohesion: 0.11
Nodes (48): Дорожная карта, Форматы блюпринтов WotR и Kingmaker, 09. Интерактивный браузер блюпринтов, 14. Наблюдение за объектами WotR, 15. Управление персонажем и камерой, 16. Лаборатория 3D-моделей, 17. Объекты в существующих областях, 18. Независимый спутник WotR (+40 more)

### Community 8 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.16
Nodes (5): ToolkitErrorException, Code, Details, ToolkitEngine, RepoRoot

### Community 9 - "src/Mcp/RecipeCatalog.cs"
Cohesion: 0.13
Nodes (9): FieldRef, Recipe, RecipeCatalog, RecipePlan, verifyAtRuntime, RecipeStep, RecipeTargetMod, UiSelector (+1 more)

### Community 10 - "src/Wire.cs"
Cohesion: 0.04
Nodes (45): UiElementInfo, activeInHierarchy, activeSelf, anchoredX, anchoredY, canvasRenderMode, canvasScaleFactor, childCount (+37 more)

### Community 11 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.15
Nodes (5): SceneSnapshot, SavedEquipmentSlot, guid, occupied, slot

### Community 12 - "checks/CompanionAudit.py"
Cohesion: 0.08
Nodes (3): audit(), page(), write()

### Community 13 - "recipes/recipe-v2.schema.json"
Cohesion: 0.05
Nodes (40): const, additionalProperties, type, pattern, type, type, pattern, type (+32 more)

### Community 14 - "src/Metadata/dialog_builder.py"
Cohesion: 0.13
Nodes (22): check_vanilla_conflicts(), cs_ident(), cs_str(), _emit_actions_expr(), _emit_conditions_expr(), emit_csharp(), _emit_cue_selection_expr(), JsonLineParser (+14 more)

### Community 15 - "src/Metadata/patch_map.py"
Cohesion: 0.10
Nodes (27): files(), analyze_owlcat_patches(), build_harmony_targets_and_overlaps(), build_patch_map(), _check_injections(), _collect_patch_field_ops(), default_omm_dir(), default_omm_settings() (+19 more)

### Community 16 - "src/Story/ConditionModels.cs"
Cohesion: 0.06
Nodes (35): BranchMap, alternativeGroups, ancestry, answerGuid, answerName, answerPath, availableExample, blockedExample (+27 more)

### Community 17 - "11. Доступ агентов к игровой базе"
Cohesion: 0.11
Nodes (35): Где искать данные Kingmaker и WotR, 11. Доступ агентов к игровой базе, 13. Рецепты и диагностика модов, 19. Диалоги, квесты и отношения, 20. Контрольные точки и проверка маршрутов, 22. Совместимость сохранений между версиями мода, 11.1.1 · Карта локальных индексов обеих игр, 11.1.2 · Проверка чтения метаданных .NET (+27 more)

### Community 18 - "src/Story/SaveRanker.cs"
Cohesion: 0.08
Nodes (25): SaveRanker, EvalOutcome, Mismatched, Satisfied, Unknown, SaveSnapshot, Area, Campaign (+17 more)

### Community 19 - "src/Bridge/AssetProbe.cs"
Cohesion: 0.14
Nodes (3): TokenCheck, PfKitEval, AssetProbe

### Community 20 - "recipes/request.schema.json"
Cohesion: 0.06
Nodes (31): additionalProperties, oneOf, const, properties, recipeId, revision, saveId, timeoutSeconds (+23 more)

### Community 21 - "src/Metadata/blueprints.py"
Cohesion: 0.13
Nodes (20): measure(), peak_memory(), _load_dump_entry(), build(), decode(), linked(), neighbors(), objects() (+12 more)

### Community 22 - "checks/fixtures/TestCompanionV2/TestCompanionV2.csproj"
Cohesion: 0.11
Nodes (4): net48, Microsoft.NET.Sdk, PathfinderToken, PathfinderTestCompanion

### Community 23 - "recipes/request-v2.schema.json"
Cohesion: 0.06
Nodes (30): additionalProperties, oneOf, const, properties, recipeId, revision, saveId, timeoutSeconds (+22 more)

### Community 24 - "src/Metadata/blueprint_diff.py"
Cohesion: 0.13
Nodes (19): add_light(), dist_to_seg(), render_view(), _build_provenance(), compare_snapshot(), _diff_components(), comp_key(), match_unmatched() (+11 more)

### Community 25 - "00. Среда разработки"
Cohesion: 0.13
Nodes (22): 00.3.1 · Локальные артефакты на 22.12.2026, Ресурсы, модели и иконки WotR · Этап 06, 00. Среда разработки, 01. Связь с WotR, 06. Собственные модели и иконки, 00.1.1 · Инвентаризация игр, 00.1.2 · Инструменты разработки, 00.2.1 · Жетон из Sculta в Blender (+14 more)

### Community 26 - "src/Metadata/modcheck.py"
Cohesion: 0.15
Nodes (20): compare(), session(), call(), rpc(), state(), server(), survey(), check() (+12 more)

### Community 27 - "checks/ControlCheck.ps1"
Cohesion: 0.12
Nodes (16): Get-HeroPosition(), Invoke-Action(), Invoke-Drive(), Read-Pose(), Invoke-RecipePreview(), Compare-StoryCopies(), Invoke-StorySession(), Run-BreakRomanceBody() (+8 more)

### Community 28 - "checks/ViewerTests.cjs"
Cohesion: 0.09
Nodes (15): assert, file(), fs, main(), path, root, assert, {chromium} (+7 more)

### Community 29 - "src/Bridge/SaveProfile.cs"
Cohesion: 0.10
Nodes (3): SaveProfile, InputPath, SaveProfile

### Community 30 - "src/Story/RecipeValidator.cs"
Cohesion: 0.08
Nodes (26): ExpectedChange, guid, kind, state, value, RecipeBaseSave, file, saveId (+18 more)

### Community 31 - "src/Mcp/Mcp.csproj"
Cohesion: 0.18
Nodes (3): PathfinderToolkit.Mcp, net8.0-windows, Microsoft.NET.Sdk

### Community 32 - "src/Metadata/api.py"
Cohesion: 0.18
Nodes (12): build(), database(), read_dll(), search(), add(), source_type(), collect(), diagnose() (+4 more)

### Community 33 - "src/Metadata/refresh.py"
Cohesion: 0.20
Nodes (17): managed(), inputs(), lookup(), matches(), rows(), schema(), snapshot(), digest() (+9 more)

### Community 34 - "checks/BlueprintDiffTests.py"
Cohesion: 0.15
Nodes (12): main(), compare(), rpc(), main(), make_agate_dump(), make_runtime_agate_data(), make_test_index(), make_wire() (+4 more)

### Community 35 - "src/Story/BlueprintIndex.cs"
Cohesion: 0.13
Nodes (14): BlueprintEntry, FullPath, Guid, Name, RelativePath, TypeName, BlueprintIndex, CacheDoc (+6 more)

### Community 36 - "checks/RunRecipe.ps1"
Cohesion: 0.20
Nodes (17): Compare-RecipeOrder(), Compare-RecipeValues(), Get-RecipeFieldValue(), Invoke-RecipeSteps(), Test-RecipeDeadline(), Test-RecipeNumber(), Test-RecipeStepProp(), Test-Reply() (+9 more)

### Community 37 - "src/Bridge/Bridge.csproj"
Cohesion: 0.20
Nodes (3): PathfinderToolkit, net48, Microsoft.NET.Sdk

### Community 38 - "src/Bridge/PartyProbe.cs"
Cohesion: 0.20
Nodes (3): PartyProbe, PatchTargetSpec, SaveComparer

### Community 39 - "src/Bridge/UiProbe.cs"
Cohesion: 0.13
Nodes (4): ComputeOverlapArea(), FindUiObjects(), GetHierarchyPath(), TryGetScreenRect()

### Community 40 - "src/Wire.cs"
Cohesion: 0.10
Nodes (19): AreaProbe, AreaPage, frame, issue, items, next, skipped, snapshot (+11 more)

### Community 41 - "src/Story/RecipeValidator.cs"
Cohesion: 0.15
Nodes (15): RecipeIssue, code, guid, message, stepId, RecipeValidationResult, baseCopyUnchanged, baseSaveSha256After (+7 more)

### Community 42 - "checks/CompanionMigration.ps1"
Cohesion: 0.14
Nodes (6): Invoke-DriveAction(), Invoke-McpTool(), Invoke-DriveAction(), Invoke-McpTool(), Send-Mcp(), Эталон спутника 22.1.1

### Community 43 - "05. Генератор сюжетных сохранений"
Cohesion: 0.19
Nodes (13): PathfinderToolkit.Story, Pathfinder Toolkit после этапа 07 · управление игрой, разработка и проверка модов, Генератор сюжетных сохранений · Полный контур (05.1–05.2), 05. Генератор сюжетных сохранений, 05.1.1 · Условия одной сцены компаньона, 05.1.2 · Ближайшее сохранение до развилки, 05.1.3 · Проверяемый рецепт прохождения, 05.2.1 · Выбор ответа с последствиями (+5 more)

### Community 44 - "recipes/recipe.schema.json"
Cohesion: 0.10
Nodes (20): const, additionalProperties, not, pattern, type, oneOf, const, properties (+12 more)

### Community 45 - "src/Story/SaveRanker.cs"
Cohesion: 0.10
Nodes (21): ConditionDiff, actual, expected, kind, not, targetGuid, targetName, RankedSaveCandidate (+13 more)

### Community 46 - ".github/workflows/offline.yml"
Cohesion: 0.10
Nodes (19): jobs, offline, name, runs-on, steps, timeout-minutes, on, pull_request (+11 more)

### Community 47 - "src/Story/ConditionModels.cs"
Cohesion: 0.10
Nodes (20): ConditionNode, children, currentDialog, etudeStates, exceptSpecifiedValues, flagValues, kind, maxValue (+12 more)

### Community 48 - "src/Metadata/companion.py"
Cohesion: 0.19
Nodes (11): camelia_recruitment(), catalog(), dossier(), guides(), normalize(), render(), romance_meta(), roster() (+3 more)

### Community 49 - "07. Поддержка Kingmaker"
Cohesion: 0.20
Nodes (19): 07. Поддержка Kingmaker, 08. Конструктор тестовых сценариев, 10. Автоматические проверки боевых механик, 07.1.1 · Карта различий Kingmaker, 07.1.2 · Отдельный адаптер Kingmaker, 07.2.1 · Независимые сохранения Kingmaker, 07.2.2 · Переключение между играми, 08.1.1 · Версия рецепта и два примера (+11 more)

### Community 50 - "src/Metadata/checkpoints.py"
Cohesion: 0.18
Nodes (9): check(), inspect(), mesh(), BladeTests, list_checkpoints(), load_catalog(), main(), rank_checkpoint() (+1 more)

### Community 51 - "checks/IndexSurvey.py"
Cohesion: 0.16
Nodes (8): check_missing(), graph_shape(), sources(), sqlite_shape(), survey(), main(), manifest(), references()

### Community 52 - "src/Mcp/Models.cs"
Cohesion: 0.11
Nodes (17): RunRecord, cancelRequestedUtc, createdUtc, directory, error, maxAttempts, negative, owner (+9 more)

### Community 53 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.11
Nodes (18): StoredSnapshot, adapter, area, areaFrame, areaUnits, bridgeBuild, bridgeHash, capturedAtUtc (+10 more)

### Community 58 - "src/Story/SaveComparer.cs"
Cohesion: 0.12
Nodes (17): SaveComparisonReport, diffs, equal, etudeCountA, etudeCountB, excludedVolatileFields, fileA, fileB (+9 more)

### Community 59 - "src/Wire.cs"
Cohesion: 0.12
Nodes (17): BlueprintSnapshot, assembly, components, dataJson, evidence, found, guid, inPack (+9 more)

### Community 61 - "checks/Graph.py"
Cohesion: 0.15
Nodes (3): build(), main(), write_dependencies()

### Community 62 - "src/Bridge/BlueprintProbe.cs"
Cohesion: 0.21
Nodes (4): SafeSharedStringConverter, CanRead, SafeUnityObjectConverter, CanRead

### Community 63 - "src/Story/SaveRanker.cs"
Cohesion: 0.14
Nodes (13): BranchTargetSpec, alternativeGroups, campaign, irreversiblePoints, requiredConditions, schemaVersion, targetAnswerGuid, unknownConditions (+5 more)

### Community 67 - "src/Story/SaveRanker.cs"
Cohesion: 0.14
Nodes (14): ExcludedSaveInfo, file, name, reason, reasonCode, sha256, RankReport, campaign (+6 more)

### Community 68 - "checks/RecruitmentCheck.py"
Cohesion: 0.24
Nodes (5): main(), make_save(), one(), require(), snapshot()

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

### Community 75 - "src/Wire.cs"
Cohesion: 0.17
Nodes (12): PartyMember, activatableAbilities, buffs, equipment, guid, handSet, instance, name (+4 more)

### Community 76 - "src/Wire.cs"
Cohesion: 0.17
Nodes (12): UnitStateSnapshot, activatableAbilities, buffs, guid, instance, issues, matchedCount, name (+4 more)

### Community 78 - "src/Mcp/Models.cs"
Cohesion: 0.36
Nodes (4): RunStore, RunStoreDocument, runs, schema

### Community 79 - "src/Metadata/progress.js"
Cohesion: 0.40
Nodes (10): groupsByKind, hasSave(), recorded(), recordProgress(), refreshProgress(), stepState(), summaryProgress(), valueText() (+2 more)

### Community 80 - "src/Wire.cs"
Cohesion: 0.18
Nodes (11): UnitActivatableAbilityInfo, buffGuid, guid, hasIcon, iconId, iconName, isAvailable, isCustomIcon (+3 more)

### Community 81 - "src/Wire.cs"
Cohesion: 0.18
Nodes (11): UnitPortraitInfo, blueprintGuid, customId, hasSmallSprite, id, isCustom, smallSpriteId, smallSpriteName (+3 more)

### Community 82 - "src/Mcp/DetachedProcess.cs"
Cohesion: 0.38
Nodes (3): DetachedProcess, PROCESS_INFORMATION, STARTUPINFO

### Community 83 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.20
Nodes (10): SavedUnit, active, guid, instance, orientation, originalGuid, playerFaction, x (+2 more)

### Community 84 - "src/Wire.cs"
Cohesion: 0.20
Nodes (10): BlueprintComponentInfo, assembly, disabled, index, modId, modVersion, name, type (+2 more)

### Community 87 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.22
Nodes (9): FreshnessState, activeSession, areaMatches, currentFrame, currentState, processAlive, sameSession, stale (+1 more)

### Community 88 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.22
Nodes (9): ToolError, code, details, message, ToolResult, data, error, ok (+1 more)

### Community 89 - "src/Metadata/save_panel.js"
Cohesion: 0.25
Nodes (6): clearSave, commitSave(), drawSave(), message, panel, pick

### Community 91 - "src/Metadata/Metadata.csproj"
Cohesion: 0.25
Nodes (3): net8.0, dnlib (3.1.0), Microsoft.NET.Sdk

### Community 92 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.25
Nodes (6): SavedParty, count, heroId, issues, portraits, roster

### Community 95 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.29
Nodes (6): SavedArea, bridgeSnapshot, issue, items, skipped, total

### Community 96 - "src/Wire.cs"
Cohesion: 0.29
Nodes (7): BlueprintEvidence, assembly, detail, kind, modId, modVersion, typeName

### Community 97 - "src/Wire.cs"
Cohesion: 0.29
Nodes (7): UnitBuffInfo, guid, hasIcon, iconId, iconName, isCustomIcon, name

### Community 99 - "src/Mcp/RecipeCatalog.cs"
Cohesion: 0.33
Nodes (6): FieldKind, Bool, Guid, Int, Number, String

### Community 100 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.33
Nodes (6): BridgeSessionInfo, Hash, Key, Pid, SaveId, StartTicks

### Community 102 - "checks/BridgeSmoke.ps1"
Cohesion: 1.00
Nodes (3): Invoke-BridgeSmoke(), Read-BridgeStatus(), Wait-BridgeMenu()

### Community 103 - "src/Wire.cs"
Cohesion: 0.50
Nodes (4): EquipmentSlot, guid, occupied, slot

## Knowledge Gaps
- **643 isolated node(s):** `name`, `branches`, `branches`, `contents`, `runs-on` (+638 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 945 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **34 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `07.1.2 · Отдельный адаптер Kingmaker` connect `07. Поддержка Kingmaker` to `src/Bridge/Bridge.csproj`, `src/Bridge/Info.json`, `04. Интерфейс агента`, `02. Изоляция и загрузка`, `src/Mcp/Mcp.csproj`?**
  _High betweenness centrality (0.037) - this node is a cross-community bridge._
- **What connects `name`, `branches`, `branches` to the rest of the system?**
  _643 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `src/Bridge/UiControl.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.07042253521126761 - nodes in this community are weakly interconnected._
- **Why does `Журнал проверок` connect `04. Интерфейс агента` to `03. Автономный тест мода`, `12. Механики, персонажи и ресурсы`, `02. Изоляция и загрузка`, `09. Интерактивный браузер блюпринтов`, `checks/CompanionAudit.py`, `src/Metadata/dialog_builder.py`, `src/Metadata/patch_map.py`, `11. Доступ агентов к игровой базе`, `src/Metadata/blueprints.py`, `checks/fixtures/TestCompanionV2/TestCompanionV2.csproj`, `src/Metadata/blueprint_diff.py`, `00. Среда разработки`, `src/Metadata/modcheck.py`, `checks/ControlCheck.ps1`, `checks/ViewerTests.cjs`, `src/Mcp/Mcp.csproj`, `src/Metadata/api.py`, `src/Metadata/refresh.py`, `checks/BlueprintDiffTests.py`, `checks/RunRecipe.ps1`, `src/Bridge/Bridge.csproj`, `src/Bridge/UiProbe.cs`, `checks/CompanionMigration.ps1`, `05. Генератор сюжетных сохранений`, `07. Поддержка Kingmaker`, `src/Metadata/checkpoints.py`, `checks/IndexSurvey.py`, `checks/TokenCheck.cs`, `checks/RecruitmentCheck.py`, `src/Bridge/Info.json`, `src/Metadata/Metadata.csproj`?**
  _High betweenness centrality (0.032) - this node is a cross-community bridge._
- **Should `checks/fixtures/TestCompanionV2/Entry.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.056338028169014086 - nodes in this community are weakly interconnected._
- **Why does `07.1.1 · Карта различий Kingmaker` connect `07. Поддержка Kingmaker` to `00. Среда разработки`, `02. Изоляция и загрузка`?**
  _High betweenness centrality (0.031) - this node is a cross-community bridge._
- **Should `03. Автономный тест мода` be split into smaller, more focused modules?**
  _Cohesion score 0.06169772256728778 - nodes in this community are weakly interconnected._
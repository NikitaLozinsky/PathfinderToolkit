# Graph Report - PathfinderToolkit  (2026-12-30)

## Навигация по проекту

Откройте [граф проекта](graph.html), найдите номер задачи через поиск и выберите узел для просмотра связей. В [диаграммах по этапам](DEPENDENCIES.md) стрелки ведут от карточки к необходимым условиям. В JSON это рёбра `depends_on`.

[Сводка](../tasks/README.md) · [Дорожная карта](../ROADMAP.md) · [Код Bridge](../src/Bridge/Entry.cs) · [Клиент](../src/Client/Program.cs)

Состояние карточек и зависимости читаются из Markdown. Структура кода получена из AST Graphify. Архитектурные соответствия между этапами и реализацией помечены INFERRED. Файл checks/token.sculta представлен только ссылкой из Model.ps1. Для обновления запустите `./checks/Graph.ps1` в корне проекта после проверки статусов.

## Corpus Check
- Large corpus: 791 files · ~552,834 words. Semantic extraction will be expensive (many Claude tokens). Consider running on a subfolder.

## Summary
- 4528 nodes · 12896 edges · 189 communities (123 shown, 66 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 841 edges (avg confidence: 0.82)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- checks/BladeCompare.py
- src/Metadata/progressions.py
- src/Bridge/CameraControl.cs
- checks/KingmakerWalk.ps1
- src/Wire.cs
- src/Metadata/companion/Party.cs
- 02. Изоляция и загрузка
- src/TestCompanion/Bond.cs
- src/Metadata/companion/Story.cs
- 09. Интерактивный браузер блюпринтов
- 03. Автономный тест мода
- 08. Конструктор тестовых сценариев
- src/Metadata/companion_scaffold.py
- 11. Доступ агентов к игровой базе
- src/Metadata/story_atlas_ui/inspector.js
- src/Metadata/combat.py
- 19. Диалоги, квесты и отношения
- src/Mcp/RecipeCatalog.cs
- src/Metadata/story_atlas_ui/app.js
- src/Metadata/Metadata.csproj
- checks/CombatMod/CombatMod.csproj
- src/TestCompanion/TestCompanion.csproj
- src/Metadata/companion.py
- src/Metadata/story_atlas.py
- src/Metadata/companion/Story.cs
- src/Mcp/ToolkitEngine.cs
- src/Metadata/modcheck.py
- src/Metadata/patch_map.py
- src/Metadata/companion_story.py
- src/Wire.cs
- src/Metadata/refresh.py
- src/Metadata/companion/Models.cs
- src/Token/Entry.cs
- checks/BlueprintMcpTests.py
- src/Mcp/SceneSnapshot.cs
- checks/fixtures/TestCompanionV2/Entry.cs
- src/Story/RecipeValidator.cs
- checks/CompanionRun.ps1
- checks/Witness/PfPlayerWitness.csproj
- 23. Лаборатория классов и геймдизайна
- src/Bridge/CombatTrace.cs
- src/Metadata/dialog_builder.py
- checks/StoryAtlasWebTests.py
- src/Bridge/Bridge.csproj
- checks/StoryAtlasSaveTests.py
- src/Mcp/SceneSnapshot.cs
- src/Metadata/companion_studio.py
- 00. Среда разработки
- src/Metadata/update_impact.py
- 05. Генератор сюжетных сохранений
- src/Metadata/companion_project.py
- src/Mcp/Models.cs
- src/Bridge/CombatLab.cs
- src/Bridge/AssetProbe.cs
- src/Bridge/StoryTimeline.cs
- recipes/request.schema.json
- src/Metadata/story_atlas_ui/graph.js
- src/Story/SaveRanker.cs
- src/Metadata/class_evidence.py
- recipes/request-v2.schema.json
- src/Metadata/companion_routes.py
- recipes/lantern/authored/Prism.cs
- checks/CombatTests.py
- .serena/project.yml
- src/Metadata/tk_ui.py
- src/Story/RecipeValidator.cs
- src/Bridge/SaveProfile.cs
- src/Kingmaker/KmDialog.cs
- src/Metadata/story_viewer.py
- src/Story/BranchTracer.cs
- src/Metadata/dialog_editor.py
- src/Story/ConditionModels.cs
- checks/CompanionMigration.ps1
- checks/CompanionStateTests.py
- src/Bridge/RomanceLab.cs
- 04. Интерфейс агента
- src/Wire.cs
- src/Mcp/SceneSnapshot.cs
- src/Metadata/story_atlas_query.py
- src/Metadata/ui_language.py
- checks/UpdateImpactTests.py
- .github/workflows/offline.yml
- recipes/recipe.schema.json
- src/Story/SaveRanker.cs
- src/Metadata/companion/Road.cs
- checks/CompanionStoryTests.py
- src/Story/ConditionModels.cs
- checks/unity/CompanionAssets.cs
- checks/CompanionRoute.ps1
- src/Metadata/story_atlas_save.py
- src/Kingmaker/Kingmaker.csproj
- src/Metadata/blueprint_diff.py
- checks/ModCheckTests.py
- recipes/lantern/art/make_models.py
- src/Story/SaveComparer.cs
- src/Wire.cs
- checks/RomanceLab.cjs
- src/Metadata/checkpoint_decision.cjs
- src/Wire.cs
- src/Bridge/BladePoses.cs
- checks/DialogBuilderTests.py
- src/Mcp/McpServer.cs
- checks/RomanceTests.cjs
- src/Bridge/TokenProbe.cs
- src/Bridge/BlueprintProbe.cs
- src/Client/SessionTrace.cs
- src/Metadata/progress.js
- src/Story/SaveRanker.cs
- checks/unity/PfKitAssetBuild.cs
- src/Metadata/story_atlas_ui/save_overlay.js
- src/Story/ConditionModels.cs
- src/Story/ConditionModels.cs
- src/Story/SaveRanker.cs
- checks/DossierUiTests.cjs
- checks/McpTestClient.ps1
- checks/MechanicsTests.py
- checks/StoryAtlasViewerTests.cjs
- checks/ViewerTests.cjs
- src/Bridge/PartyProbe.cs
- src/Wire.cs
- src/Metadata/tk_ui.py
- src/Wire.cs
- checks/PatchMapTests.py
- src/Bridge/Entry.cs
- src/Mcp/CombatCheck.cs
- src/Wire.cs
- src/Wire.cs
- checks/BondTests.cjs
- checks/CompanionSimulationTests.py
- checks/TimelineTests.cjs
- src/Wire.cs
- src/Bridge/BlueprintProbe.cs
- checks/CompanionRouteTests.py
- src/Mcp/PathGuard.cs
- src/Story/SaveRanker.cs
- src/Mcp/SceneSnapshot.cs
- src/Mcp/ToolkitEngine.cs
- src/Metadata/dialog_editor.py
- src/Story/ConditionModels.cs
- src/Bridge/StoryView.cs
- checks/BlueprintIndexTests.py
- checks/CompanionBuildTests.py
- checks/SaveStory.cjs
- src/Mcp/DetachedProcess.cs
- src/Metadata/desktop.py
- checks/ClassCombatTests.py
- src/Bridge/BlueprintProbe.cs
- src/Wire.cs
- src/Wire.cs
- src/Metadata/companion/Talk.cs
- checks/ClassEvidenceTests.py
- checks/ControlCheck.ps1
- src/Bridge/BlueprintProbe.cs
- checks/DialogEditorTests.py
- checks/ProgressionsTests.py
- checks/WindowsLauncher.cs
- src/Metadata/companion_studio.py
- checks/ResourceTests.py
- checks/WindowsSmoke.py
- src/Wire.cs
- tasks/graph/DEPENDENCIES.md

## God Nodes (most connected - your core abstractions)
1. `Журнал проверок` - 403 edges
2. `Pathfinder Toolkit · Память проекта` - 196 edges
3. `Entry` - 167 edges
4. `Wire` - 122 edges
5. `Дорожная карта` - 103 edges
6. `Entry` - 89 edges
7. `Control` - 75 edges
8. `Новый сюжетный спутник WotR` - 73 edges
9. `Статусы задач Pathfinder Toolkit` - 66 edges
10. `Recorder` - 54 edges

## Surprising Connections (you probably didn't know these)
- `changes()` --calls--> `diff_class_and_archetype()`  [INFERRED]
  checks/ClassBuildTests.py → src/Metadata/progressions.py
- `compare()` --calls--> `query()`  [INFERRED]
  checks/BladeHierarchy.py → src/Metadata/resources.py
- `reject()` --calls--> `read_project()`  [INFERRED]
  checks/CompanionProjectTests.py → src/Metadata/companion_project.py
- `check()` --calls--> `read_project()`  [INFERRED]
  checks/CompanionProjectTests.py → src/Metadata/companion_project.py
- `observe()` --calls--> `snapshot()`  [INFERRED]
  checks/CompanionUpgrade.py → src/Metadata/companion_state.py

## Import Cycles
- None detected.

## Communities (189 total, 66 thin omitted)

### Community 0 - "checks/BladeCompare.py"
Cohesion: 0.02
Nodes (31): check(), inspect(), mesh(), BladeTests, compare(), difference(), equal(), page() (+23 more)

### Community 1 - "src/Metadata/progressions.py"
Cohesion: 0.05
Nodes (66): ClassLabTests, files(), linked(), neighbors(), objects(), query(), references(), scan() (+58 more)

### Community 2 - "src/Bridge/CameraControl.cs"
Cohesion: 0.05
Nodes (7): Control, View, ActionState, StoryProbe, Arrival, RestObserver, RoadObserver

### Community 3 - "checks/KingmakerWalk.ps1"
Cohesion: 0.05
Nodes (64): Read-Units(), Test-AreaUnits(), Test-BondChoice(), Test-SentryBond(), Assert-CompanionLog(), Read-MeetingDialog(), Test-CompanionChoice(), Test-CompanionRoster() (+56 more)

### Community 4 - "src/Wire.cs"
Cohesion: 0.03
Nodes (75): Wire, adapter, answerLists, answers, area, arg, assetBounds, assetDetail (+67 more)

### Community 5 - "src/Metadata/companion/Party.cs"
Cohesion: 0.06
Nodes (12): Entry, Ambush, AmbushDeaths, ChooseAmbush, Assets, ChangeRoster, Identity, Story (+4 more)

### Community 6 - "02. Изоляция и загрузка"
Cohesion: 0.07
Nodes (30): Send-Bridge(), Wait-BridgeState(), Restore-CleanPlayerDirectory(), Restore-PlayerFile(), Set-CleanPlayerDirectory(), Read-CombatOrders(), Run-Session(), Send-Cmd() (+22 more)

### Community 7 - "src/TestCompanion/Bond.cs"
Cohesion: 0.05
Nodes (16): Entry, BondAvailable, BondRules, Lines, Stages, Stage, History, Name (+8 more)

### Community 8 - "src/Metadata/companion/Story.cs"
Cohesion: 0.07
Nodes (6): AtCamp, RosterChoice, EventCondition, PatchTargetSpec, CanComment, SealAvailable

### Community 9 - "09. Интерактивный браузер блюпринтов"
Cohesion: 0.08
Nodes (61): Pathfinder Toolkit, Дорожная карта, Форматы блюпринтов WotR и Kingmaker, Как вести задачи, НОМЕР · Название, 09. Интерактивный браузер блюпринтов, 13. Рецепты и диагностика модов, 14. Наблюдение за объектами WotR (+53 more)

### Community 10 - "03. Автономный тест мода"
Cohesion: 0.07
Nodes (25): Assert-TokenCount(), Invoke-TokenAction(), Read-Token(), Test-TokenPhase(), Complete-Scenario(), Export-TokenPackage(), Get-LogExceptions(), Get-SessionEvidence() (+17 more)

### Community 11 - "08. Конструктор тестовых сценариев"
Cohesion: 0.06
Nodes (29): Invoke-BridgeSmoke(), Read-BridgeStatus(), Read-SessionStatus(), Wait-BridgeMenu(), Send-Rpc(), Test-McpEntry(), WotR · протокол наблюдения v1, Замысел класса · защитник за счёт парирований (+21 more)

### Community 12 - "src/Metadata/companion_scaffold.py"
Cohesion: 0.08
Nodes (31): main(), make_agate_dump(), make_runtime_agate_data(), make_test_index(), make_wire(), check_import(), test(), audit() (+23 more)

### Community 13 - "11. Доступ агентов к игровой базе"
Cohesion: 0.09
Nodes (50): Досье спутника, Поиск из проекта мода, Где искать данные Kingmaker и WotR, Журнал проверок, Статическая проверка мода до запуска игры, Карта пересечений Harmony и патчей Owlcat, Kingmaker · развилки романов, Романы WotR · статическая сверка развилок (+42 more)

### Community 14 - "src/Metadata/story_atlas_ui/inspector.js"
Cohesion: 0.06
Nodes (35): clearSave, commitSave(), drawLanguage(), drawSave(), englishNames, localeBox, message, panel (+27 more)

### Community 15 - "src/Metadata/combat.py"
Cohesion: 0.10
Nodes (42): Invoke-CombatCast(), Invoke-CombatPlan(), Read-CombatReply(), Receive-CombatTrace(), Send-V2(), Compare-RecipeOrder(), Compare-RecipeValues(), Get-RecipeFieldValue() (+34 more)

### Community 16 - "19. Диалоги, квесты и отношения"
Cohesion: 0.08
Nodes (40): RainCourier, Pathfinder Toolkit · Память проекта, Независимый спутник WotR · минимальный состав, 19. Диалоги, квесты и отношения, 20. Контрольные точки и проверка маршрутов, 22. Совместимость сохранений между версиями мода, 27. Pathfinder Companion Studio, 19.1.1 · Описание диалогов и сборка блюпринтов (+32 more)

### Community 17 - "src/Mcp/RecipeCatalog.cs"
Cohesion: 0.11
Nodes (15): RecipeCatalog, FieldRef, Recipe, FieldKind, Bool, Guid, Int, Number (+7 more)

### Community 18 - "src/Metadata/story_atlas_ui/app.js"
Cohesion: 0.12
Nodes (50): api(), applyAccent(), applyDensity(), applyLang(), applySidebar(), applyTheme(), applyZoom(), buildMacroMapSvg() (+42 more)

### Community 19 - "src/Metadata/Metadata.csproj"
Cohesion: 0.08
Nodes (12): PathfinderToolkit.Mcp, PathfinderToolkit.Story, Pathfinder Toolkit после этапа 07 · управление игрой, разработка и проверка модов, net8.0, dnlib (3.1.0), net8.0-windows, Microsoft.NET.Sdk, net8.0-windows (+4 more)

### Community 20 - "checks/CombatMod/CombatMod.csproj"
Cohesion: 0.06
Nodes (4): net48, Microsoft.NET.Sdk, LanternWarden, PfKitCinder

### Community 21 - "src/TestCompanion/TestCompanion.csproj"
Cohesion: 0.14
Nodes (4): StockPatch, PathfinderTestCompanion, net48, Microsoft.NET.Sdk

### Community 22 - "src/Metadata/companion.py"
Cohesion: 0.09
Nodes (31): camelia_recruitment(), catalog(), decisions(), dossier(), english_texts(), guides(), normalize(), render() (+23 more)

### Community 23 - "src/Metadata/story_atlas.py"
Cohesion: 0.09
Nodes (43): act_tag_for(), blueprints_revision(), build(), build_analytical_views(), check_conflicts(), classify_condition(), condition_target_and_params(), decode_doc() (+35 more)

### Community 24 - "src/Metadata/companion/Story.cs"
Cohesion: 0.09
Nodes (4): Bandit, Battle, HasEnding, AtAnchor

### Community 25 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.18
Nodes (6): ToolkitErrorException, Code, Details, ToolkitEngine, KmBridge, RepoRoot

### Community 26 - "src/Metadata/modcheck.py"
Cohesion: 0.07
Nodes (23): build(), main(), write_dependencies(), main(), manifest(), references(), source_type(), collect() (+15 more)

### Community 27 - "src/Metadata/patch_map.py"
Cohesion: 0.08
Nodes (34): decode(), apply(), check_folder(), check_update(), read_layout(), unpack(), verify_installed(), analyze_owlcat_patches() (+26 more)

### Community 28 - "src/Metadata/companion_story.py"
Cohesion: 0.10
Nodes (33): blender(), cook(), files(), named(), run_tool(), unity(), validate(), keys() (+25 more)

### Community 29 - "src/Wire.cs"
Cohesion: 0.04
Nodes (45): UiElementInfo, activeInHierarchy, activeSelf, anchoredX, anchoredY, canvasRenderMode, canvasScaleFactor, childCount (+37 more)

### Community 30 - "src/Metadata/refresh.py"
Cohesion: 0.09
Nodes (30): check(), reject(), snapshot(), survey(), build(), build_reader(), database(), managed() (+22 more)

### Community 31 - "src/Metadata/companion/Models.cs"
Cohesion: 0.08
Nodes (5): FindUiObjects(), GetHierarchyPath(), WeaponProbe, Wear, RoomEffect

### Community 32 - "src/Token/Entry.cs"
Cohesion: 0.09
Nodes (7): Entry, Entry, Entry, Entry, Edits, Label, Entry

### Community 33 - "checks/BlueprintMcpTests.py"
Cohesion: 0.09
Nodes (29): classes(), compare(), mechanics(), session(), call(), rpc(), state(), call() (+21 more)

### Community 34 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.15
Nodes (7): SceneSnapshot, BridgeSessionInfo, Hash, Key, Pid, SaveId, StartTicks

### Community 36 - "src/Story/RecipeValidator.cs"
Cohesion: 0.09
Nodes (24): BlueprintIndex, CacheDoc, entries, fullScan, root, schema, Count, RootDir (+16 more)

### Community 37 - "checks/CompanionRun.ps1"
Cohesion: 0.16
Nodes (11): Get-PackageFiles(), Import-GameCopy(), Invoke-GameAction(), Read-Game(), Save-GameCopy(), Save-ModelPreview(), Wait-Game(), Windows x64 · Nexus Mods · 30.12.2026 (+3 more)

### Community 38 - "checks/Witness/PfPlayerWitness.csproj"
Cohesion: 0.13
Nodes (3): net48, Microsoft.NET.Sdk, CompanionMod

### Community 39 - "23. Лаборатория классов и геймдизайна"
Cohesion: 0.14
Nodes (38): 23. Лаборатория классов и геймдизайна, 12.1.1 · Способности, заклинания и эффекты, 12.1.2 · Прогрессии персонажей и требования, 23.1.1 · Реестр игровых классов и границы охвата, 23.1.2 · Источники и достоверность выводов о классе, 23.1.3 · Паспорт классовой книги заклинаний, 23.1.4 · Структурное досье класса, 23.1.5 · Проверка полноты досье обеих игр (+30 more)

### Community 42 - "src/Metadata/dialog_builder.py"
Cohesion: 0.13
Nodes (22): check_vanilla_conflicts(), cs_ident(), cs_str(), _emit_actions_expr(), _emit_conditions_expr(), emit_csharp(), _emit_cue_selection_expr(), JsonLineParser (+14 more)

### Community 43 - "checks/StoryAtlasWebTests.py"
Cohesion: 0.10
Nodes (16): measure(), peak_memory(), cli_story(), main(), mcp_story(), rpc(), sha256_file(), strip_ephemeral() (+8 more)

### Community 44 - "src/Bridge/Bridge.csproj"
Cohesion: 0.11
Nodes (3): PathfinderToolkit, net48, Microsoft.NET.Sdk

### Community 45 - "checks/StoryAtlasSaveTests.py"
Cohesion: 0.08
Nodes (11): main(), make_save(), one(), require(), snapshot(), StoryAtlasCliTests, materialize_fixture(), StoryAtlasIndexTests (+3 more)

### Community 46 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.06
Nodes (34): SavedArea, bridgeSnapshot, issue, items, skipped, total, SavedUnit, active (+26 more)

### Community 47 - "src/Metadata/companion_studio.py"
Cohesion: 0.15
Nodes (11): english(), main(), Studio, poll(), progress(), run(), check(), display_error() (+3 more)

### Community 48 - "00. Среда разработки"
Cohesion: 0.11
Nodes (22): 00.3.1 · Локальные артефакты на 22.12.2026, Ресурсы, модели и иконки WotR · Этап 06, 00. Среда разработки, 01. Связь с WotR, 06. Собственные модели и иконки, 00.1.1 · Инвентаризация игр, 00.1.2 · Инструменты разработки, 00.2.1 · Жетон из Sculta в Blender (+14 more)

### Community 49 - "src/Metadata/update_impact.py"
Cohesion: 0.11
Nodes (18): ClassRegistryTests, _make_bp_db(), _write_bp(), main(), api_track_key(), capture_snapshot(), compare_snapshots(), default_baseline_path() (+10 more)

### Community 50 - "05. Генератор сюжетных сохранений"
Cohesion: 0.12
Nodes (19): Other-Entries(), Restore-CombatPortraitCache(), Compare-StoryCopies(), Close-LabDialog(), Open-LabDialog(), Read-LabInput(), Run-BreakRomanceBody(), Invoke-StorySession() (+11 more)

### Community 51 - "src/Metadata/companion_project.py"
Cohesion: 0.11
Nodes (14): ProjectTests, check_png(), compatibility(), contract(), copy_project(), copy_sources(), create(), freeze() (+6 more)

### Community 52 - "src/Mcp/Models.cs"
Cohesion: 0.08
Nodes (22): RunRecord, cancelRequestedUtc, createdUtc, directory, error, maxAttempts, negative, owner (+14 more)

### Community 54 - "src/Bridge/AssetProbe.cs"
Cohesion: 0.14
Nodes (3): TokenCheck, PfKitEval, AssetProbe

### Community 56 - "recipes/request.schema.json"
Cohesion: 0.06
Nodes (31): additionalProperties, oneOf, const, properties, recipeId, revision, saveId, timeoutSeconds (+23 more)

### Community 57 - "src/Metadata/story_atlas_ui/graph.js"
Cohesion: 0.17
Nodes (29): buildTopology(), computeLayout(), computeRootPaths(), computeVisibility(), el(), formatEdgeBadge(), getNodeBadges(), measureNode() (+21 more)

### Community 58 - "src/Story/SaveRanker.cs"
Cohesion: 0.08
Nodes (25): SaveRanker, EvalOutcome, Mismatched, Satisfied, Unknown, SaveSnapshot, Area, Campaign (+17 more)

### Community 59 - "src/Metadata/class_evidence.py"
Cohesion: 0.11
Nodes (18): inspect(), _emit(), evaluate_property_claims(), evaluate_staleness(), extract_class_claims(), _find_code_symbol(), main(), make_claim() (+10 more)

### Community 60 - "recipes/request-v2.schema.json"
Cohesion: 0.06
Nodes (30): additionalProperties, oneOf, const, properties, recipeId, revision, saveId, timeoutSeconds (+22 more)

### Community 61 - "src/Metadata/companion_routes.py"
Cohesion: 0.14
Nodes (20): bindings(), conflict(), contradiction(), external(), graph(), path(), walk(), apply() (+12 more)

### Community 62 - "recipes/lantern/authored/Prism.cs"
Cohesion: 0.10
Nodes (5): Entry, CarriesLens, LostLens, RememberLight, StorySignals

### Community 63 - "checks/CombatTests.py"
Cohesion: 0.10
Nodes (8): BuffTests, CaptureTests, FireTests, fixture(), insert(), LevelTests, check(), OrderTests

### Community 64 - ".serena/project.yml"
Cohesion: 0.07
Nodes (27): activation_command, activation_command_timeout, added_modes, agent_interface, default_modes, encoding, excluded_apis, excluded_tools (+19 more)

### Community 65 - "src/Metadata/tk_ui.py"
Cohesion: 0.15
Nodes (11): play_route(), issue_text(), main(), problem_text(), dark_window(), MessageBox, _prompt(), report_view() (+3 more)

### Community 66 - "src/Story/RecipeValidator.cs"
Cohesion: 0.07
Nodes (27): ExpectedChange, guid, kind, state, value, RecipeBaseSave, file, saveId (+19 more)

### Community 67 - "src/Bridge/SaveProfile.cs"
Cohesion: 0.11
Nodes (3): SaveProfile, InputPath, SaveProfile

### Community 68 - "src/Kingmaker/KmDialog.cs"
Cohesion: 0.12
Nodes (5): KmDialog, KmStory, Group, Moving, SaveComparer

### Community 69 - "src/Metadata/story_viewer.py"
Cohesion: 0.15
Nodes (15): query_dialog(), query_impact(), create_server(), dispatch(), _game_status(), main(), _open_ro(), _pick_title() (+7 more)

### Community 70 - "src/Story/BranchTracer.cs"
Cohesion: 0.16
Nodes (7): BlueprintEntry, FullPath, Guid, Name, RelativePath, TypeName, BranchTracer

### Community 71 - "src/Metadata/dialog_editor.py"
Cohesion: 0.23
Nodes (3): Editor, layout(), targets()

### Community 72 - "src/Story/ConditionModels.cs"
Cohesion: 0.08
Nodes (25): BranchMap, alternativeGroups, ancestry, answerGuid, answerName, answerPath, availableExample, blockedExample (+17 more)

### Community 73 - "checks/CompanionMigration.ps1"
Cohesion: 0.12
Nodes (8): Invoke-DriveAction(), Invoke-McpTool(), net48, Microsoft.NET.Sdk, Invoke-DriveAction(), Invoke-McpTool(), Send-Mcp(), Эталон спутника 22.1.1

### Community 74 - "checks/CompanionStateTests.py"
Cohesion: 0.15
Nodes (9): ProgressTests, check_case(), compare(), confirm_load(), evaluate(), local(), main(), observe() (+1 more)

### Community 76 - "04. Интерфейс агента"
Cohesion: 0.18
Nodes (23): Kingmaker · границы адаптера, 04. Интерфейс агента, 07. Поддержка Kingmaker, 26. Автономное тестирование сюжетных ветвей, 04.1.1 · Контракт MCP поверх исполнителя, 04.1.2 · Повторные и конкурирующие запросы, 04.2.1 · Подключение локального MCP, 04.2.2 · Продолжение наблюдения после обрыва (+15 more)

### Community 77 - "src/Wire.cs"
Cohesion: 0.10
Nodes (19): AreaProbe, AreaPage, frame, issue, items, next, skipped, snapshot (+11 more)

### Community 78 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.09
Nodes (22): SavedEquipmentSlot, guid, occupied, slot, SavedParty, count, heroId, issues (+14 more)

### Community 79 - "src/Metadata/story_atlas_query.py"
Cohesion: 0.29
Nodes (16): check_revision(), clip_text(), export_markdown(), make_cursor_token(), _mermaid_label(), parse_cursor(), pick_texts(), query_catalog() (+8 more)

### Community 80 - "src/Metadata/ui_language.py"
Cohesion: 0.15
Nodes (6): StoryAtlasHandler, get_locale(), _path(), set_locale(), show_launch_error(), Handler

### Community 81 - "checks/UpdateImpactTests.py"
Cohesion: 0.20
Nodes (7): main(), compare(), rpc(), make_api_db(), make_bp_db(), make_patch_map(), UpdateImpactTests

### Community 82 - ".github/workflows/offline.yml"
Cohesion: 0.10
Nodes (20): jobs, offline, name, runs-on, steps, timeout-minutes, on, pull_request (+12 more)

### Community 83 - "recipes/recipe.schema.json"
Cohesion: 0.10
Nodes (20): const, additionalProperties, not, pattern, type, oneOf, const, properties (+12 more)

### Community 84 - "src/Story/SaveRanker.cs"
Cohesion: 0.10
Nodes (21): ConditionDiff, actual, expected, kind, not, targetGuid, targetName, RankedSaveCandidate (+13 more)

### Community 85 - "src/Metadata/companion/Road.cs"
Cohesion: 0.13
Nodes (3): ComputeOverlapArea(), MapPin, RoadSampler

### Community 87 - "src/Story/ConditionModels.cs"
Cohesion: 0.10
Nodes (20): ConditionNode, children, currentDialog, etudeStates, exceptSpecifiedValues, flagValues, kind, maxValue (+12 more)

### Community 88 - "checks/unity/CompanionAssets.cs"
Cohesion: 0.20
Nodes (6): CompanionAssets, Job, Piece, Room, Source, RoomBuild

### Community 89 - "checks/CompanionRoute.ps1"
Cohesion: 0.23
Nodes (10): Assert-Running(), Confirm-Facts(), Connect-Route(), Invoke-Meeting(), Invoke-Route(), Test-Route(), Invoke-McpTool(), Send-Mcp() (+2 more)

### Community 90 - "src/Metadata/story_atlas_save.py"
Cohesion: 0.19
Nodes (10): check_etude_conflicts(), eval_ast(), eval_atom(), evaluate_dialog_node(), _flip(), _linked(), load_save_state(), read_set() (+2 more)

### Community 92 - "src/Metadata/blueprint_diff.py"
Cohesion: 0.22
Nodes (17): _build_provenance(), compare_snapshot(), _diff_components(), comp_key(), match_unmatched(), _diff_links(), _diff_values(), _extract_links() (+9 more)

### Community 94 - "recipes/lantern/art/make_models.py"
Cohesion: 0.23
Nodes (13): bow(), lantern(), mantle(), merge(), reset(), rod(), sentry(), attach() (+5 more)

### Community 95 - "src/Story/SaveComparer.cs"
Cohesion: 0.12
Nodes (17): SaveComparisonReport, diffs, equal, etudeCountA, etudeCountB, excludedVolatileFields, fileA, fileB (+9 more)

### Community 96 - "src/Wire.cs"
Cohesion: 0.12
Nodes (17): BlueprintSnapshot, assembly, components, dataJson, evidence, found, guid, inPack (+9 more)

### Community 97 - "checks/RomanceLab.cjs"
Cohesion: 0.23
Nodes (15): ancestor(), array(), assert, checkCoverage(), dossier(), fs, groups, path (+7 more)

### Community 98 - "src/Metadata/checkpoint_decision.cjs"
Cohesion: 0.18
Nodes (8): fs, main(), path, fs, path, StorySave, fs, path

### Community 99 - "src/Wire.cs"
Cohesion: 0.12
Nodes (16): PartyMember, activatableAbilities, buffs, capital, equipment, guid, handSet, inGame (+8 more)

### Community 103 - "checks/RomanceTests.cjs"
Cohesion: 0.21
Nodes (13): assert, browserTest(), {chromium}, file(), flag, fs, labBrowser(), path (+5 more)

### Community 105 - "src/Bridge/BlueprintProbe.cs"
Cohesion: 0.20
Nodes (4): SafeSharedStringConverter, CanRead, SafeUnityObjectConverter, CanRead

### Community 106 - "src/Client/SessionTrace.cs"
Cohesion: 0.25
Nodes (4): SessionTrace, Confirmed, file, Step

### Community 107 - "src/Metadata/progress.js"
Cohesion: 0.35
Nodes (12): branchDetails(), branchLink(), groupsByKind, hasSave(), recorded(), recordProgress(), refreshProgress(), rollbackSearch() (+4 more)

### Community 108 - "src/Story/SaveRanker.cs"
Cohesion: 0.14
Nodes (14): ExcludedSaveInfo, file, name, reason, reasonCode, sha256, RankReport, campaign (+6 more)

### Community 110 - "src/Metadata/story_atlas_ui/save_overlay.js"
Cohesion: 0.22
Nodes (6): compareDialogNode(), evalAst(), walk(), evalAtom(), evaluateDialogNode(), flip()

### Community 111 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): EtudeInfo, activationConditions, conflictingGroups, cycleDetected, guid, linkedAreaPartGuid, linkedAreaPartName, linkedAreaPartPath (+5 more)

### Community 112 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): ParentStep, alignmentRequirement, cycleDetected, guid, mythicRequirement, name, nodeConditions, path (+5 more)

### Community 113 - "src/Story/SaveRanker.cs"
Cohesion: 0.15
Nodes (13): BranchTargetSpec, alternativeGroups, campaign, irreversiblePoints, requiredConditions, schemaVersion, targetAnswerGuid, unknownConditions (+5 more)

### Community 114 - "checks/DossierUiTests.cjs"
Cohesion: 0.18
Nodes (9): assert, {chromium}, exercise(), check(), fs, path, {pathToFileURL}, root (+1 more)

### Community 115 - "checks/McpTestClient.ps1"
Cohesion: 0.38
Nodes (6): Invoke-KmDialogStep(), Call-Tool(), Close-Mcp(), Open-ConfiguredMcp(), Send-Rpc(), Invoke-StageTool()

### Community 117 - "checks/StoryAtlasViewerTests.cjs"
Cohesion: 0.17
Nodes (10): assert, { chromium }, fs, KM_ZKS, NEG_ZKS, { once }, path, POS_ZKS (+2 more)

### Community 118 - "checks/ViewerTests.cjs"
Cohesion: 0.17
Nodes (7): assert, {chromium}, fs, {once}, path, run(), {spawn}

### Community 120 - "src/Wire.cs"
Cohesion: 0.17
Nodes (11): ModProbe, ModStateInfo, active, assemblyName, assemblyVersion, dllSha256, enabled, found (+3 more)

### Community 122 - "src/Wire.cs"
Cohesion: 0.17
Nodes (12): UnitStateSnapshot, activatableAbilities, buffs, guid, instance, issues, matchedCount, name (+4 more)

### Community 125 - "src/Mcp/CombatCheck.cs"
Cohesion: 0.33
Nodes (3): CombatCheck, QuerySchema, GameControl

### Community 126 - "src/Wire.cs"
Cohesion: 0.18
Nodes (11): UnitActivatableAbilityInfo, buffGuid, guid, hasIcon, iconId, iconName, isAvailable, isCustomIcon (+3 more)

### Community 127 - "src/Wire.cs"
Cohesion: 0.18
Nodes (11): UnitPortraitInfo, blueprintGuid, customId, hasSmallSprite, id, isCustom, smallSpriteId, smallSpriteName (+3 more)

### Community 128 - "checks/BondTests.cjs"
Cohesion: 0.22
Nodes (8): assert, {chromium}, fs, path, {pathToFileURL}, rules, visit(), visited

### Community 130 - "checks/TimelineTests.cjs"
Cohesion: 0.33
Nodes (8): assert, interrupted, main(), verify(), readRows(), timeline(), copy(), read()

### Community 132 - "src/Wire.cs"
Cohesion: 0.20
Nodes (10): BlueprintComponentInfo, assembly, disabled, index, modId, modVersion, name, type (+2 more)

### Community 137 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.22
Nodes (9): FreshnessState, activeSession, areaMatches, currentFrame, currentState, processAlive, sameSession, stale (+1 more)

### Community 138 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.22
Nodes (9): ToolError, code, details, message, ToolResult, data, error, ok (+1 more)

### Community 140 - "src/Story/ConditionModels.cs"
Cohesion: 0.22
Nodes (9): ExampleState, answerAvailable, etudes, flags, label, objectives, quests, selectedAnswers (+1 more)

### Community 144 - "checks/SaveStory.cjs"
Cohesion: 0.32
Nodes (6): assert, file(), fs, main(), path, root

### Community 145 - "src/Mcp/DetachedProcess.cs"
Cohesion: 0.57
Nodes (3): DetachedProcess, PROCESS_INFORMATION, STARTUPINFO

### Community 146 - "src/Metadata/desktop.py"
Cohesion: 0.46
Nodes (7): dashboard(), build(), poll(), choose(), launch(), report(), update()

### Community 147 - "checks/ClassCombatTests.py"
Cohesion: 0.43
Nodes (4): blueprint(), capacity(), component(), spend()

### Community 149 - "src/Wire.cs"
Cohesion: 0.29
Nodes (7): BlueprintEvidence, assembly, detail, kind, modId, modVersion, typeName

### Community 150 - "src/Wire.cs"
Cohesion: 0.29
Nodes (7): UnitBuffInfo, guid, hasIcon, iconId, iconName, isCustomIcon, name

### Community 153 - "checks/ControlCheck.ps1"
Cohesion: 0.53
Nodes (4): Get-HeroPosition(), Invoke-Action(), Invoke-Drive(), Read-Pose()

### Community 162 - "src/Wire.cs"
Cohesion: 0.50
Nodes (4): EquipmentSlot, guid, occupied, slot

## Knowledge Gaps
- **734 isolated node(s):** `name`, `branches`, `branches`, `contents`, `runs-on` (+729 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1462 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **66 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Журнал проверок` connect `11. Доступ агентов к игровой базе` to `checks/BladeCompare.py`, `src/Metadata/progressions.py`, `checks/KingmakerWalk.ps1`, `02. Изоляция и загрузка`, `09. Интерактивный браузер блюпринтов`, `03. Автономный тест мода`, `08. Конструктор тестовых сценариев`, `src/Metadata/companion_scaffold.py`, `src/Metadata/story_atlas_ui/inspector.js`, `src/Metadata/combat.py`, `checks/SaveStory.cjs`, `19. Диалоги, квесты и отношения`, `checks/ClassCombatTests.py`, `checks/CombatMod/CombatMod.csproj`, `src/TestCompanion/TestCompanion.csproj`, `src/Metadata/Metadata.csproj`, `src/Metadata/story_atlas.py`, `checks/ControlCheck.ps1`, `src/Metadata/modcheck.py`, `src/Metadata/patch_map.py`, `src/Metadata/companion_story.py`, `src/Metadata/refresh.py`, `checks/BlueprintMcpTests.py`, `checks/CompanionRun.ps1`, `checks/Witness/PfPlayerWitness.csproj`, `23. Лаборатория классов и геймдизайна`, `checks/BuildRoom.ps1`, `src/Metadata/dialog_builder.py`, `checks/StoryAtlasWebTests.py`, `src/Bridge/Bridge.csproj`, `checks/StoryAtlasSaveTests.py`, `00. Среда разработки`, `src/Metadata/update_impact.py`, `05. Генератор сюжетных сохранений`, `src/Metadata/companion_project.py`, `src/Metadata/story_atlas_ui/graph.js`, `src/Metadata/class_evidence.py`, `src/Metadata/companion_routes.py`, `checks/CombatTests.py`, `src/Metadata/tk_ui.py`, `src/Metadata/story_viewer.py`, `checks/CompanionMigration.ps1`, `checks/CompanionStateTests.py`, `04. Интерфейс агента`, `src/Metadata/story_atlas_query.py`, `src/Metadata/ui_language.py`, `checks/UpdateImpactTests.py`, `checks/CompanionRoute.ps1`, `src/Metadata/story_atlas_save.py`, `src/Kingmaker/Kingmaker.csproj`, `src/Metadata/blueprint_diff.py`, `recipes/lantern/art/make_models.py`, `src/Metadata/checkpoint_decision.cjs`, `src/Metadata/story_atlas_ui/save_overlay.js`, `checks/McpTestClient.ps1`, `checks/StoryAtlasViewerTests.cjs`?**
  _High betweenness centrality (0.019) - this node is a cross-community bridge._
- **What connects `name`, `branches`, `branches` to the rest of the system?**
  _734 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `checks/BladeCompare.py` be split into smaller, more focused modules?**
  _Cohesion score 0.024991298294465714 - nodes in this community are weakly interconnected._
- **Why does `07.1.2 · Отдельный адаптер Kingmaker` connect `04. Интерфейс агента` to `03. Автономный тест мода`, `src/Metadata/Metadata.csproj`, `src/Bridge/Bridge.csproj`, `02. Изоляция и загрузка`?**
  _High betweenness centrality (0.012) - this node is a cross-community bridge._
- **Should `src/Metadata/progressions.py` be split into smaller, more focused modules?**
  _Cohesion score 0.04761065067889261 - nodes in this community are weakly interconnected._
- **Why does `07.1.1 · Карта различий Kingmaker` connect `04. Интерфейс агента` to `00. Среда разработки`?**
  _High betweenness centrality (0.012) - this node is a cross-community bridge._
- **Should `src/Bridge/CameraControl.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.05292929292929293 - nodes in this community are weakly interconnected._
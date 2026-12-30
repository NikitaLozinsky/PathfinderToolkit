# Graph Report - PathfinderToolkit  (2026-12-30)

## Навигация по проекту

Откройте [граф проекта](graph.html), найдите номер задачи через поиск и выберите узел для просмотра связей. В [диаграммах по этапам](DEPENDENCIES.md) стрелки ведут от карточки к необходимым условиям. В JSON это рёбра `depends_on`.

[Сводка](../tasks/README.md) · [Дорожная карта](../ROADMAP.md) · [Код Bridge](../src/Bridge/Entry.cs) · [Клиент](../src/Client/Program.cs)

Состояние карточек и зависимости читаются из Markdown. Структура кода получена из AST Graphify. Архитектурные соответствия между этапами и реализацией помечены INFERRED. Файл checks/token.sculta представлен только ссылкой из Model.ps1. Для обновления запустите `./checks/Graph.ps1` в корне проекта после проверки статусов.

## Corpus Check
- Large corpus: 713 files · ~531,741 words. Semantic extraction will be expensive (many Claude tokens). Consider running on a subfolder.

## Summary
- 4410 nodes · 12471 edges · 192 communities (113 shown, 79 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 793 edges (avg confidence: 0.82)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- checks/StoryAtlasIndexTests.py
- 02. Изоляция и загрузка
- src/Metadata/class_evidence.py
- src/Metadata/companion/Story.cs
- src/Metadata/progressions.py
- src/Wire.cs
- src/TestCompanion/Book.cs
- src/Metadata/refresh.py
- 03. Автономный тест мода
- src/Metadata/story_atlas_save.py
- 05. Генератор сюжетных сохранений
- 11. Доступ агентов к игровой базе
- 09. Интерактивный браузер блюпринтов
- checks/RoomProbe.ps1
- src/Metadata/combat.py
- src/Metadata/story_atlas_ui/inspector.js
- src/Metadata/companion/Models.cs
- src/Metadata/story_atlas_ui/app.js
- src/Mcp/RecipeCatalog.cs
- src/TestCompanion/TestCompanion.csproj
- src/Mcp/ToolkitEngine.cs
- checks/CombatMod/CombatMod.csproj
- src/Story/RecipeValidator.cs
- 13. Рецепты и диагностика модов
- checks/McpConfig.ps1
- src/Metadata/patch_map.py
- src/Metadata/blueprint_diff.py
- src/Wire.cs
- 08. Конструктор тестовых сценариев
- src/Mcp/SceneSnapshot.cs
- src/Token/Entry.cs
- src/Wire.cs
- checks/fixtures/TestCompanionV2/Entry.cs
- src/Bridge/RomanceLab.cs
- src/Metadata/game_compare.py
- src/Metadata/story_atlas.py
- src/Metadata/companion_story.py
- src/Bridge/PartyProbe.cs
- src/Bridge/CombatTrace.cs
- src/Bridge/Bridge.csproj
- 00. Среда разработки
- checks/StoryAtlasWebTests.py
- checks/CompanionRun.ps1
- src/Metadata/dialog_builder.py
- src/Mcp/SceneSnapshot.cs
- src/Bridge/StoryTimeline.cs
- src/Mcp/SceneSnapshot.cs
- src/Metadata/companion_studio.py
- checks/Witness/PfPlayerWitness.csproj
- src/Bridge/CombatLab.cs
- recipes/lantern/authored/Prism.cs
- src/Metadata/companion_project.py
- recipes/request.schema.json
- src/Metadata/story_atlas_ui/graph.js
- src/Story/SaveRanker.cs
- src/Bridge/AssetProbe.cs
- recipes/request-v2.schema.json
- src/Mcp/Models.cs
- src/Story/SaveRanker.cs
- 04. Интерфейс агента
- src/Metadata/companion/Party.cs
- .serena/project.yml
- src/Metadata/tk_ui.py
- checks/BladeCompare.py
- src/Metadata/update_impact.py
- src/Bridge/SaveProfile.cs
- src/Metadata/companion.py
- src/Metadata/dialog_editor.py
- src/Story/ConditionModels.cs
- checks/CompanionStateTests.py
- checks/ModRecipeCheck.ps1
- src/Story/BlueprintIndex.cs
- src/Kingmaker/Kingmaker.csproj
- src/Wire.cs
- .github/workflows/offline.yml
- recipes/recipe.schema.json
- src/Metadata/story_viewer.py
- src/Metadata/companion_scaffold.py
- src/Story/SaveRanker.cs
- checks/CompanionMigration.ps1
- src/Metadata/story_atlas_query.py
- src/Story/ConditionModels.cs
- src/Bridge/CameraControl.cs
- checks/ModCheckTests.py
- src/Story/ConditionModels.cs
- src/Metadata/story_viewer.py
- src/Bridge/CameraControl.cs
- recipes/lantern/art/make_models.py
- src/Story/BranchTracer.cs
- src/Story/SaveComparer.cs
- src/Wire.cs
- checks/CombatTests.py
- checks/RomanceLab.cjs
- src/Metadata/checkpoint_decision.cjs
- checks/unity/CompanionAssets.cs
- src/Bridge/StoryProbe.cs
- checks/DialogBuilderTests.py
- checks/Graph.py
- src/Mcp/McpServer.cs
- checks/RomanceTests.cjs
- src/Bridge/TokenProbe.cs
- src/Bridge/BlueprintProbe.cs
- src/Client/SessionTrace.cs
- src/Metadata/progress.js
- src/Bridge/TransitionPause.cs
- checks/unity/PfKitAssetBuild.cs
- src/Mcp/PathGuard.cs
- src/Metadata/story_atlas.py
- src/Metadata/story_atlas_ui/save_overlay.js
- src/Story/ConditionModels.cs
- src/Story/ConditionModels.cs
- checks/CompanionStoryTests.py
- checks/DossierUiTests.cjs
- checks/McpTestClient.ps1
- checks/MechanicsTests.py
- checks/StoryAtlasViewerTests.cjs
- checks/ViewerTests.cjs
- src/Wire.cs
- src/Mcp/CombatCheck.cs
- src/Metadata/tk_ui.py
- checks/PatchMapTests.py
- checks/UpdateImpactTests.py
- src/Bridge/Entry.cs
- checks/BondTests.cjs
- checks/TimelineTests.cjs
- src/Metadata/Metadata.csproj
- src/Bridge/TravelControl.cs
- src/Wire.cs
- src/Bridge/BlueprintProbe.cs
- checks/CompanionRouteTests.py
- src/Story/SaveRanker.cs
- src/Mcp/SceneSnapshot.cs
- src/Mcp/ToolkitEngine.cs
- checks/BlueprintIndexTests.py
- checks/CompanionBuildTests.py
- checks/SaveStory.cjs
- src/Mcp/DetachedProcess.cs
- src/Metadata/dialog_editor.py
- src/Metadata/companion/Talk.cs
- checks/ClassCombatTests.py
- checks/ClassRegistryTests.py
- checks/ProgressionsTests.py
- src/Bridge/BlueprintProbe.cs
- src/Metadata/viewer.py
- src/Wire.cs
- checks/ClassEvidenceTests.py
- checks/ControlCheck.ps1
- checks/unity/RoomBuild.cs
- src/Bridge/BlueprintProbe.cs
- checks/CombatTests.py
- checks/DialogEditorTests.py
- checks/UnityResourceSurvey.py
- src/Bridge/WorldControl.cs
- src/Metadata/companion_studio.py
- src/Bridge/CameraControl.cs
- checks/CombatTests.py
- checks/DialogAuthoringLive.ps1
- checks/ResourceTests.py
- tasks/graph/DEPENDENCIES.md

## God Nodes (most connected - your core abstractions)
1. `Журнал проверок` - 385 edges
2. `Pathfinder Toolkit · Память проекта` - 184 edges
3. `Entry` - 136 edges
4. `Wire` - 122 edges
5. `Дорожная карта` - 101 edges
6. `Entry` - 89 edges
7. `Control` - 74 edges
8. `Статусы задач Pathfinder Toolkit` - 66 edges
9. `Новый сюжетный спутник WotR` - 62 edges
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

## Communities (192 total, 79 thin omitted)

### Community 0 - "checks/StoryAtlasIndexTests.py"
Cohesion: 0.03
Nodes (19): check(), inspect(), mesh(), BladeTests, compare(), diagnose(), inspect(), validate() (+11 more)

### Community 1 - "02. Изоляция и загрузка"
Cohesion: 0.05
Nodes (61): Send-Bridge(), Wait-BridgeState(), Restore-CleanPlayerDirectory(), Restore-PlayerFile(), Set-CleanPlayerDirectory(), Other-Entries(), Restore-CombatPortraitCache(), Run-Session() (+53 more)

### Community 2 - "src/Metadata/class_evidence.py"
Cohesion: 0.06
Nodes (53): main(), make_agate_dump(), make_runtime_agate_data(), make_test_index(), make_wire(), audit(), page(), build() (+45 more)

### Community 3 - "src/Metadata/companion/Story.cs"
Cohesion: 0.05
Nodes (15): RememberLight, Entry, AtCamp, HasEnding, AtAnchor, Assets, Identity, RosterChoice (+7 more)

### Community 4 - "src/Metadata/progressions.py"
Cohesion: 0.06
Nodes (51): ClassLabTests, compare(), main(), replay(), requirements(), export(), profile(), classify() (+43 more)

### Community 5 - "src/Wire.cs"
Cohesion: 0.03
Nodes (75): Wire, adapter, answerLists, answers, area, arg, assetBounds, assetDetail (+67 more)

### Community 6 - "src/TestCompanion/Book.cs"
Cohesion: 0.06
Nodes (12): Entry, BondAvailable, CanComment, RestListener, JoinParty, HasEnding, PageObserver, RoomInstalled (+4 more)

### Community 7 - "src/Metadata/refresh.py"
Cohesion: 0.05
Nodes (47): main(), compare(), rpc(), classes(), compare(), mechanics(), session(), call() (+39 more)

### Community 8 - "03. Автономный тест мода"
Cohesion: 0.06
Nodes (20): Assert-TokenCount(), Invoke-TokenAction(), Read-Token(), Test-TokenPhase(), Complete-Scenario(), Export-TokenPackage(), Get-LogExceptions(), Get-SessionEvidence() (+12 more)

### Community 9 - "src/Metadata/story_atlas_save.py"
Cohesion: 0.07
Nodes (31): SimulationTests, bindings(), conflict(), contradiction(), external(), graph(), path(), walk() (+23 more)

### Community 10 - "05. Генератор сюжетных сохранений"
Cohesion: 0.10
Nodes (31): PathfinderToolkit.Mcp, Pathfinder Toolkit · Память проекта, Авторское описание диалогов и сборка блюпринтов WotR (19.1.1 и 19.1.2), Журнал проверок, Kingmaker · развилки романов, Спецификация Сюжетного Атласа (`story_atlas` · схема v1), Генератор сюжетных сохранений · Полный контур (05.1–05.2), 05. Генератор сюжетных сохранений (+23 more)

### Community 11 - "11. Доступ агентов к игровой базе"
Cohesion: 0.09
Nodes (58): Где искать данные Kingmaker и WotR, 11. Доступ агентов к игровой базе, 12. Механики, персонажи и ресурсы, 23. Лаборатория классов и геймдизайна, 11.1.1 · Карта локальных индексов обеих игр, 11.1.2 · Проверка чтения метаданных .NET, 11.2.1 · Единый поиск по локальным источникам, 11.2.2 · Поиск через действующий MCP Toolkit (+50 more)

### Community 12 - "09. Интерактивный браузер блюпринтов"
Cohesion: 0.09
Nodes (52): Pathfinder Toolkit, Дорожная карта, Форматы блюпринтов WotR и Kingmaker, Как вести задачи, НОМЕР · Название, 09. Интерактивный браузер блюпринтов, 14. Наблюдение за объектами WotR, 15. Управление персонажем и камерой (+44 more)

### Community 13 - "checks/RoomProbe.ps1"
Cohesion: 0.07
Nodes (42): Read-Units(), Test-AreaUnits(), Test-BondChoice(), Test-SentryBond(), Assert-CompanionLog(), Read-MeetingDialog(), Test-CompanionChoice(), Test-CompanionRoster() (+34 more)

### Community 14 - "src/Metadata/combat.py"
Cohesion: 0.09
Nodes (43): Invoke-CombatCast(), Invoke-CombatPlan(), Read-CombatOrders(), Read-CombatReply(), Receive-CombatTrace(), Send-V2(), Compare-RecipeOrder(), Compare-RecipeValues() (+35 more)

### Community 15 - "src/Metadata/story_atlas_ui/inspector.js"
Cohesion: 0.06
Nodes (35): clearSave, commitSave(), drawLanguage(), drawSave(), englishNames, localeBox, message, panel (+27 more)

### Community 16 - "src/Metadata/companion/Models.cs"
Cohesion: 0.07
Nodes (6): BladePoses, FindUiObjects(), GetHierarchyPath(), WeaponProbe, Wear, RoomEffect

### Community 17 - "src/Metadata/story_atlas_ui/app.js"
Cohesion: 0.12
Nodes (50): api(), applyAccent(), applyDensity(), applyLang(), applySidebar(), applyTheme(), applyZoom(), buildMacroMapSvg() (+42 more)

### Community 18 - "src/Mcp/RecipeCatalog.cs"
Cohesion: 0.11
Nodes (15): RecipeCatalog, FieldRef, Recipe, FieldKind, Bool, Guid, Int, Number (+7 more)

### Community 19 - "src/TestCompanion/TestCompanion.csproj"
Cohesion: 0.16
Nodes (4): CompanionMod, PathfinderTestCompanion, net48, Microsoft.NET.Sdk

### Community 20 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.16
Nodes (6): ToolkitErrorException, Code, Details, ToolkitEngine, KmBridge, RepoRoot

### Community 21 - "checks/CombatMod/CombatMod.csproj"
Cohesion: 0.06
Nodes (4): net48, Microsoft.NET.Sdk, LanternWarden, PfKitCinder

### Community 22 - "src/Story/RecipeValidator.cs"
Cohesion: 0.06
Nodes (43): ExpectedChange, guid, kind, state, value, RecipeBaseSave, file, saveId (+35 more)

### Community 23 - "13. Рецепты и диагностика модов"
Cohesion: 0.10
Nodes (48): Статическая проверка мода до запуска игры, Карта пересечений Harmony и патчей Owlcat, 13. Рецепты и диагностика модов, 19. Диалоги, квесты и отношения, 20. Контрольные точки и проверка маршрутов, 22. Совместимость сохранений между версиями мода, 27. Pathfinder Companion Studio, 11.1.3 · Индекс сигнатур игрового API (+40 more)

### Community 24 - "checks/McpConfig.ps1"
Cohesion: 0.09
Nodes (19): Send-Rpc(), Test-McpEntry(), RainCourier, Восемь проверок WotR · 30.12.2026, WotR · протокол наблюдения v1, Досье спутника, Сюжетный спутник WotR · приёмка, Новый сюжетный спутник WotR (+11 more)

### Community 25 - "src/Metadata/patch_map.py"
Cohesion: 0.08
Nodes (33): apply(), check_folder(), check_update(), read_layout(), unpack(), verify_installed(), analyze_owlcat_patches(), build_harmony_targets_and_overlaps() (+25 more)

### Community 26 - "src/Metadata/blueprint_diff.py"
Cohesion: 0.10
Nodes (39): _build_provenance(), compare_snapshot(), _diff_components(), comp_key(), match_unmatched(), _diff_links(), _diff_values(), _extract_links() (+31 more)

### Community 27 - "src/Wire.cs"
Cohesion: 0.04
Nodes (45): UiElementInfo, activeInHierarchy, activeSelf, anchoredX, anchoredY, canvasRenderMode, canvasScaleFactor, childCount (+37 more)

### Community 28 - "08. Конструктор тестовых сценариев"
Cohesion: 0.06
Nodes (18): Замысел класса · защитник за счёт парирований, Досье классов и обработчики движка, Проверка способности и повышения уровня в WotR, Проверки состояния WotR, 08. Конструктор тестовых сценариев, 10. Автоматические проверки боевых механик, 08.1.1 · Версия рецепта и два примера, 08.1.2 · Каталог и предварительная проверка рецептов (+10 more)

### Community 29 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.05
Nodes (40): SavedEquipmentSlot, guid, occupied, slot, SavedParty, count, heroId, issues (+32 more)

### Community 30 - "src/Token/Entry.cs"
Cohesion: 0.09
Nodes (7): Entry, Entry, Entry, Entry, Edits, Label, Entry

### Community 31 - "src/Wire.cs"
Cohesion: 0.05
Nodes (43): EquipmentSlot, guid, occupied, slot, PartyMember, activatableAbilities, buffs, capital (+35 more)

### Community 34 - "src/Metadata/game_compare.py"
Cohesion: 0.09
Nodes (21): main(), make_save(), one(), require(), snapshot(), inspect(), sha256_file(), StoryAtlasSaveTests (+13 more)

### Community 35 - "src/Metadata/story_atlas.py"
Cohesion: 0.11
Nodes (34): act_tag_for(), blueprints_revision(), build(), build_analytical_views(), check_conflicts(), classify_condition(), condition_target_and_params(), decode_doc() (+26 more)

### Community 36 - "src/Metadata/companion_story.py"
Cohesion: 0.12
Nodes (27): blender(), cook(), files(), named(), run_tool(), unity(), validate(), escape() (+19 more)

### Community 37 - "src/Bridge/PartyProbe.cs"
Cohesion: 0.09
Nodes (12): PartyProbe, KmStory, Group, Moving, SaveComparer, BondRules, Lines, Stages (+4 more)

### Community 39 - "src/Bridge/Bridge.csproj"
Cohesion: 0.09
Nodes (4): net48, Microsoft.NET.Sdk, ComputeOverlapArea(), TryGetScreenRect()

### Community 40 - "00. Среда разработки"
Cohesion: 0.10
Nodes (26): Invoke-BridgeSmoke(), Read-BridgeStatus(), Read-SessionStatus(), Wait-BridgeMenu(), 00.3.1 · Локальные артефакты на 22.12.2026, Ресурсы, модели и иконки WotR · Этап 06, 00. Среда разработки, 01. Связь с WotR (+18 more)

### Community 41 - "checks/StoryAtlasWebTests.py"
Cohesion: 0.10
Nodes (16): measure(), peak_memory(), cli_story(), main(), mcp_story(), rpc(), sha256_file(), strip_ephemeral() (+8 more)

### Community 42 - "checks/CompanionRun.ps1"
Cohesion: 0.15
Nodes (17): Assert-Running(), Confirm-Facts(), Connect-Route(), Invoke-Meeting(), Invoke-Route(), Test-Route(), Get-PackageFiles(), Import-GameCopy() (+9 more)

### Community 43 - "src/Metadata/dialog_builder.py"
Cohesion: 0.13
Nodes (22): check_vanilla_conflicts(), cs_ident(), cs_str(), _emit_actions_expr(), _emit_conditions_expr(), emit_csharp(), _emit_cue_selection_expr(), JsonLineParser (+14 more)

### Community 44 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.18
Nodes (7): SceneSnapshot, BridgeSessionInfo, Hash, Key, Pid, SaveId, StartTicks

### Community 46 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.06
Nodes (34): SavedArea, bridgeSnapshot, issue, items, skipped, total, SavedUnit, active (+26 more)

### Community 47 - "src/Metadata/companion_studio.py"
Cohesion: 0.15
Nodes (11): english(), main(), Studio, poll(), progress(), run(), check(), display_error() (+3 more)

### Community 48 - "checks/Witness/PfPlayerWitness.csproj"
Cohesion: 0.11
Nodes (5): net48, Microsoft.NET.Sdk, PathfinderToolkit, net8.0-windows, Microsoft.NET.Sdk

### Community 50 - "recipes/lantern/authored/Prism.cs"
Cohesion: 0.09
Nodes (4): Entry, CarriesLens, LostLens, StorySignals

### Community 51 - "src/Metadata/companion_project.py"
Cohesion: 0.11
Nodes (13): ProjectTests, check_portrait(), compatibility(), contract(), copy_project(), copy_sources(), create(), freeze() (+5 more)

### Community 52 - "recipes/request.schema.json"
Cohesion: 0.06
Nodes (31): additionalProperties, oneOf, const, properties, recipeId, revision, saveId, timeoutSeconds (+23 more)

### Community 53 - "src/Metadata/story_atlas_ui/graph.js"
Cohesion: 0.17
Nodes (29): buildTopology(), computeLayout(), computeRootPaths(), computeVisibility(), el(), formatEdgeBadge(), getNodeBadges(), measureNode() (+21 more)

### Community 54 - "src/Story/SaveRanker.cs"
Cohesion: 0.08
Nodes (25): SaveRanker, EvalOutcome, Mismatched, Satisfied, Unknown, SaveSnapshot, Area, Campaign (+17 more)

### Community 55 - "src/Bridge/AssetProbe.cs"
Cohesion: 0.15
Nodes (3): TokenCheck, PfKitEval, AssetProbe

### Community 56 - "recipes/request-v2.schema.json"
Cohesion: 0.06
Nodes (30): additionalProperties, oneOf, const, properties, recipeId, revision, saveId, timeoutSeconds (+22 more)

### Community 57 - "src/Mcp/Models.cs"
Cohesion: 0.09
Nodes (21): RunRecord, cancelRequestedUtc, createdUtc, directory, error, maxAttempts, negative, owner (+13 more)

### Community 58 - "src/Story/SaveRanker.cs"
Cohesion: 0.07
Nodes (27): BranchTargetSpec, alternativeGroups, campaign, irreversiblePoints, requiredConditions, schemaVersion, targetAnswerGuid, unknownConditions (+19 more)

### Community 59 - "04. Интерфейс агента"
Cohesion: 0.16
Nodes (26): Kingmaker · границы адаптера, 04. Интерфейс агента, 07. Поддержка Kingmaker, 26. Автономное тестирование сюжетных ветвей, 04.1.1 · Контракт MCP поверх исполнителя, 04.1.2 · Повторные и конкурирующие запросы, 04.2.1 · Подключение локального MCP, 04.2.2 · Продолжение наблюдения после обрыва (+18 more)

### Community 61 - ".serena/project.yml"
Cohesion: 0.07
Nodes (27): activation_command, activation_command_timeout, added_modes, agent_interface, default_modes, encoding, excluded_apis, excluded_tools (+19 more)

### Community 62 - "src/Metadata/tk_ui.py"
Cohesion: 0.14
Nodes (12): play_route(), compile_spec(), issue_text(), main(), problem_text(), dark_window(), MessageBox, _prompt() (+4 more)

### Community 64 - "checks/BladeCompare.py"
Cohesion: 0.11
Nodes (7): compare(), difference(), equal(), page(), add_light(), dist_to_seg(), render_view()

### Community 65 - "src/Metadata/update_impact.py"
Cohesion: 0.14
Nodes (19): check_missing(), graph_shape(), sources(), sqlite_shape(), survey(), api_track_key(), capture_snapshot(), compare_snapshots() (+11 more)

### Community 66 - "src/Bridge/SaveProfile.cs"
Cohesion: 0.11
Nodes (3): SaveProfile, InputPath, SaveProfile

### Community 67 - "src/Metadata/companion.py"
Cohesion: 0.15
Nodes (16): camelia_recruitment(), catalog(), decisions(), dossier(), english_texts(), guides(), normalize(), render() (+8 more)

### Community 68 - "src/Metadata/dialog_editor.py"
Cohesion: 0.23
Nodes (3): Editor, layout(), targets()

### Community 69 - "src/Story/ConditionModels.cs"
Cohesion: 0.08
Nodes (25): BranchMap, alternativeGroups, ancestry, answerGuid, answerName, answerPath, availableExample, blockedExample (+17 more)

### Community 70 - "checks/CompanionStateTests.py"
Cohesion: 0.15
Nodes (9): ProgressTests, check_case(), compare(), confirm_load(), evaluate(), local(), main(), observe() (+1 more)

### Community 72 - "src/Story/BlueprintIndex.cs"
Cohesion: 0.14
Nodes (14): BlueprintEntry, FullPath, Guid, Name, RelativePath, TypeName, BlueprintIndex, CacheDoc (+6 more)

### Community 74 - "src/Wire.cs"
Cohesion: 0.10
Nodes (19): AreaProbe, AreaPage, frame, issue, items, next, skipped, snapshot (+11 more)

### Community 75 - ".github/workflows/offline.yml"
Cohesion: 0.10
Nodes (20): jobs, offline, name, runs-on, steps, timeout-minutes, on, pull_request (+12 more)

### Community 76 - "recipes/recipe.schema.json"
Cohesion: 0.10
Nodes (20): const, additionalProperties, not, pattern, type, oneOf, const, properties (+12 more)

### Community 77 - "src/Metadata/story_viewer.py"
Cohesion: 0.14
Nodes (8): create_server(), main(), StoryAtlasHandler, get_locale(), _path(), set_locale(), show_launch_error(), main()

### Community 78 - "src/Metadata/companion_scaffold.py"
Cohesion: 0.21
Nodes (15): cs_str(), deterministic_guid(), generate(), load_existing_project_guids(), main(), render_authored_dialog(), render_authored_hooks(), render_csproj() (+7 more)

### Community 79 - "src/Story/SaveRanker.cs"
Cohesion: 0.10
Nodes (21): ConditionDiff, actual, expected, kind, not, targetGuid, targetName, RankedSaveCandidate (+13 more)

### Community 80 - "checks/CompanionMigration.ps1"
Cohesion: 0.15
Nodes (6): net48, Microsoft.NET.Sdk, Invoke-DriveAction(), Invoke-McpTool(), Send-Mcp(), Эталон спутника 22.1.1

### Community 81 - "src/Metadata/story_atlas_query.py"
Cohesion: 0.34
Nodes (15): check_revision(), clip_text(), export_markdown(), make_cursor_token(), _mermaid_label(), parse_cursor(), pick_texts(), query_catalog() (+7 more)

### Community 82 - "src/Story/ConditionModels.cs"
Cohesion: 0.10
Nodes (20): ConditionNode, children, currentDialog, etudeStates, exceptSpecifiedValues, flagValues, kind, maxValue (+12 more)

### Community 85 - "src/Story/ConditionModels.cs"
Cohesion: 0.12
Nodes (13): PathfinderToolkit.Story, ExampleState, answerAvailable, etudes, flags, label, objectives, quests (+5 more)

### Community 86 - "src/Metadata/story_viewer.py"
Cohesion: 0.19
Nodes (10): _game_status(), _open_ro(), _pick_title(), query_act_items(), query_dialog_graph(), query_quest_map(), query_raw_node(), query_reactivity_overview() (+2 more)

### Community 88 - "recipes/lantern/art/make_models.py"
Cohesion: 0.23
Nodes (13): bow(), lantern(), mantle(), merge(), reset(), rod(), sentry(), attach() (+5 more)

### Community 90 - "src/Story/SaveComparer.cs"
Cohesion: 0.12
Nodes (17): SaveComparisonReport, diffs, equal, etudeCountA, etudeCountB, excludedVolatileFields, fileA, fileB (+9 more)

### Community 91 - "src/Wire.cs"
Cohesion: 0.12
Nodes (17): BlueprintSnapshot, assembly, components, dataJson, evidence, found, guid, inPack (+9 more)

### Community 92 - "checks/CombatTests.py"
Cohesion: 0.17
Nodes (6): CaptureTests, fixture(), insert(), LevelTests, check(), OrderTests

### Community 93 - "checks/RomanceLab.cjs"
Cohesion: 0.23
Nodes (15): ancestor(), array(), assert, checkCoverage(), dossier(), fs, groups, path (+7 more)

### Community 94 - "src/Metadata/checkpoint_decision.cjs"
Cohesion: 0.18
Nodes (8): fs, main(), path, fs, path, StorySave, fs, path

### Community 95 - "checks/unity/CompanionAssets.cs"
Cohesion: 0.29
Nodes (5): CompanionAssets, Job, Piece, Room, Source

### Community 98 - "checks/Graph.py"
Cohesion: 0.15
Nodes (3): build(), main(), write_dependencies()

### Community 100 - "checks/RomanceTests.cjs"
Cohesion: 0.21
Nodes (13): assert, browserTest(), {chromium}, file(), flag, fs, labBrowser(), path (+5 more)

### Community 102 - "src/Bridge/BlueprintProbe.cs"
Cohesion: 0.20
Nodes (4): SafeSharedStringConverter, CanRead, SafeUnityObjectConverter, CanRead

### Community 103 - "src/Client/SessionTrace.cs"
Cohesion: 0.25
Nodes (4): SessionTrace, Confirmed, file, Step

### Community 104 - "src/Metadata/progress.js"
Cohesion: 0.35
Nodes (12): branchDetails(), branchLink(), groupsByKind, hasSave(), recorded(), recordProgress(), refreshProgress(), rollbackSearch() (+4 more)

### Community 109 - "src/Metadata/story_atlas.py"
Cohesion: 0.29
Nodes (12): _exit_code(), export_markdown(), main(), open_readonly(), query_catalog(), query_dialog(), query_hooks(), query_impact() (+4 more)

### Community 110 - "src/Metadata/story_atlas_ui/save_overlay.js"
Cohesion: 0.22
Nodes (6): compareDialogNode(), evalAst(), walk(), evalAtom(), evaluateDialogNode(), flip()

### Community 111 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): EtudeInfo, activationConditions, conflictingGroups, cycleDetected, guid, linkedAreaPartGuid, linkedAreaPartName, linkedAreaPartPath (+5 more)

### Community 112 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): ParentStep, alignmentRequirement, cycleDetected, guid, mythicRequirement, name, nodeConditions, path (+5 more)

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

### Community 119 - "src/Wire.cs"
Cohesion: 0.17
Nodes (11): ModProbe, ModStateInfo, active, assemblyName, assemblyVersion, dllSha256, enabled, found (+3 more)

### Community 120 - "src/Mcp/CombatCheck.cs"
Cohesion: 0.30
Nodes (3): CombatCheck, QuerySchema, GameControl

### Community 123 - "checks/UpdateImpactTests.py"
Cohesion: 0.51
Nodes (4): make_api_db(), make_bp_db(), make_patch_map(), UpdateImpactTests

### Community 125 - "checks/BondTests.cjs"
Cohesion: 0.22
Nodes (8): assert, {chromium}, fs, path, {pathToFileURL}, rules, visit(), visited

### Community 126 - "checks/TimelineTests.cjs"
Cohesion: 0.33
Nodes (8): assert, interrupted, main(), verify(), readRows(), timeline(), copy(), read()

### Community 128 - "src/Metadata/Metadata.csproj"
Cohesion: 0.20
Nodes (4): net8.0, dnlib (3.1.0), Microsoft.NET.Sdk, PatchTargetSpec

### Community 130 - "src/Wire.cs"
Cohesion: 0.20
Nodes (10): BlueprintComponentInfo, assembly, disabled, index, modId, modVersion, name, type (+2 more)

### Community 134 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.22
Nodes (9): FreshnessState, activeSession, areaMatches, currentFrame, currentState, processAlive, sameSession, stale (+1 more)

### Community 135 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.22
Nodes (9): ToolError, code, details, message, ToolResult, data, error, ok (+1 more)

### Community 139 - "checks/SaveStory.cjs"
Cohesion: 0.32
Nodes (6): assert, file(), fs, main(), path, root

### Community 140 - "src/Mcp/DetachedProcess.cs"
Cohesion: 0.57
Nodes (3): DetachedProcess, PROCESS_INFORMATION, STARTUPINFO

### Community 143 - "checks/ClassCombatTests.py"
Cohesion: 0.43
Nodes (4): blueprint(), capacity(), component(), spend()

### Community 144 - "checks/ClassRegistryTests.py"
Cohesion: 0.48
Nodes (3): ClassRegistryTests, _make_bp_db(), _write_bp()

### Community 145 - "checks/ProgressionsTests.py"
Cohesion: 0.43
Nodes (3): _make_bp_db(), ProgressionsTests, _write_bp()

### Community 148 - "src/Wire.cs"
Cohesion: 0.29
Nodes (7): BlueprintEvidence, assembly, detail, kind, modId, modVersion, typeName

### Community 150 - "checks/ControlCheck.ps1"
Cohesion: 0.53
Nodes (4): Get-HeroPosition(), Invoke-Action(), Invoke-Drive(), Read-Pose()

### Community 155 - "checks/UnityResourceSurvey.py"
Cohesion: 0.60
Nodes (3): main(), manifest(), references()

## Knowledge Gaps
- **733 isolated node(s):** `name`, `branches`, `branches`, `contents`, `runs-on` (+728 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1435 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **79 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Журнал проверок` connect `05. Генератор сюжетных сохранений` to `checks/StoryAtlasIndexTests.py`, `02. Изоляция и загрузка`, `src/Metadata/class_evidence.py`, `src/Metadata/Metadata.csproj`, `src/Metadata/progressions.py`, `src/Metadata/refresh.py`, `03. Автономный тест мода`, `src/Metadata/story_atlas_save.py`, `checks/SaveStory.cjs`, `09. Интерактивный браузер блюпринтов`, `checks/RoomProbe.ps1`, `src/Metadata/combat.py`, `checks/ClassCombatTests.py`, `11. Доступ агентов к игровой базе`, `src/Metadata/story_atlas_ui/inspector.js`, `src/TestCompanion/TestCompanion.csproj`, `checks/CombatMod/CombatMod.csproj`, `checks/ControlCheck.ps1`, `13. Рецепты и диагностика модов`, `checks/McpConfig.ps1`, `src/Metadata/patch_map.py`, `src/Metadata/blueprint_diff.py`, `checks/UnityResourceSurvey.py`, `08. Конструктор тестовых сценариев`, `src/Story/RecipeValidator.cs`, `checks/DialogAuthoringLive.ps1`, `src/Metadata/game_compare.py`, `src/Metadata/story_atlas.py`, `src/Metadata/companion_story.py`, `src/Bridge/Bridge.csproj`, `00. Среда разработки`, `checks/StoryAtlasWebTests.py`, `checks/CompanionRun.ps1`, `src/Metadata/dialog_builder.py`, `checks/Witness/PfPlayerWitness.csproj`, `src/Metadata/companion_project.py`, `src/Metadata/story_atlas_ui/graph.js`, `04. Интерфейс агента`, `src/Metadata/tk_ui.py`, `checks/BuildRoom.ps1`, `checks/BladeCompare.py`, `src/Metadata/update_impact.py`, `checks/CompanionStateTests.py`, `checks/ModRecipeCheck.ps1`, `src/Metadata/story_viewer.py`, `src/Metadata/companion_scaffold.py`, `checks/CompanionMigration.ps1`, `src/Metadata/story_atlas_query.py`, `src/Story/ConditionModels.cs`, `src/Metadata/story_viewer.py`, `recipes/lantern/art/make_models.py`, `src/Metadata/checkpoint_decision.cjs`, `src/Metadata/story_atlas_ui/save_overlay.js`, `checks/McpTestClient.ps1`, `checks/StoryAtlasViewerTests.cjs`?**
  _High betweenness centrality (0.021) - this node is a cross-community bridge._
- **What connects `name`, `branches`, `branches` to the rest of the system?**
  _733 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `checks/StoryAtlasIndexTests.py` be split into smaller, more focused modules?**
  _Cohesion score 0.026071620274518825 - nodes in this community are weakly interconnected._
- **Why does `Статусы задач Pathfinder Toolkit` connect `09. Интерактивный браузер блюпринтов` to `02. Изоляция и загрузка`, `00. Среда разработки`, `03. Автономный тест мода`, `05. Генератор сюжетных сохранений`, `11. Доступ агентов к игровой базе`, `13. Рецепты и диагностика модов`, `checks/McpConfig.ps1`, `04. Интерфейс агента`, `08. Конструктор тестовых сценариев`?**
  _High betweenness centrality (0.009) - this node is a cross-community bridge._
- **Should `02. Изоляция и загрузка` be split into smaller, more focused modules?**
  _Cohesion score 0.052830188679245285 - nodes in this community are weakly interconnected._
- **Why does `27.1.1 · Формат проекта и границы генерации` connect `13. Рецепты и диагностика модов` to `09. Интерактивный браузер блюпринтов`?**
  _High betweenness centrality (0.009) - this node is a cross-community bridge._
- **Should `src/Metadata/class_evidence.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05531914893617021 - nodes in this community are weakly interconnected._
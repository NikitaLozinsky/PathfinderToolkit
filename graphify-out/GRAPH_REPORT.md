# Graph Report - PathfinderToolkit  (2026-12-30)

## Навигация по проекту

Откройте [граф проекта](graph.html), найдите номер задачи через поиск и выберите узел для просмотра связей. В [диаграммах по этапам](DEPENDENCIES.md) стрелки ведут от карточки к необходимым условиям. В JSON это рёбра `depends_on`.

[Сводка](../tasks/README.md) · [Дорожная карта](../ROADMAP.md) · [Код Bridge](../src/Bridge/Entry.cs) · [Клиент](../src/Client/Program.cs)

Состояние карточек и зависимости читаются из Markdown. Структура кода получена из AST Graphify. Архитектурные соответствия между этапами и реализацией помечены INFERRED. Файл checks/token.sculta представлен только ссылкой из Model.ps1. Для обновления запустите `./checks/Graph.ps1` в корне проекта после проверки статусов.

## Corpus Check
- Large corpus: 783 files · ~546,968 words. Semantic extraction will be expensive (many Claude tokens). Consider running on a subfolder.

## Summary
- 4483 nodes · 12751 edges · 190 communities (126 shown, 64 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 840 edges (avg confidence: 0.82)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- checks/StoryAtlasIndexTests.py
- src/Metadata/progressions.py
- src/Metadata/companion/Party.cs
- src/Bridge/CameraControl.cs
- 04. Интерфейс агента
- 02. Изоляция и загрузка
- src/TestCompanion/Bond.cs
- src/Wire.cs
- checks/RoomProbe.ps1
- checks/fixtures/TestCompanionV2/Entry.cs
- src/Metadata/combat.py
- 09. Интерактивный браузер блюпринтов
- src/Bridge/BladePoses.cs
- src/Metadata/companion/Story.cs
- src/Metadata/story_atlas_ui/inspector.js
- src/Mcp/RecipeCatalog.cs
- src/Metadata/story_atlas_ui/app.js
- src/Metadata/companion_scaffold.py
- 03. Автономный тест мода
- src/Metadata/game_compare.py
- recipes/courier/authored/CustomHooks.cs
- src/Mcp/ToolkitEngine.cs
- checks/BlueprintMcpTests.py
- src/Mcp/SceneSnapshot.cs
- src/Metadata/patch_map.py
- src/Metadata/companion_story.py
- src/Wire.cs
- src/Metadata/modcheck.py
- src/Mcp/SceneSnapshot.cs
- src/Bridge/Bridge.csproj
- src/Bridge/RomanceLab.cs
- checks/BladeCompare.py
- checks/CompanionRun.ps1
- checks/CombatMod/CombatMod.csproj
- 11. Доступ агентов к игровой базе
- src/Bridge/CombatTrace.cs
- 19. Диалоги, квесты и отношения
- 23. Лаборатория классов и геймдизайна
- 00. Среда разработки
- checks/DialogAuthoringLive.ps1
- src/Metadata/dialog_builder.py
- src/Metadata/story_atlas.py
- src/Mcp/SceneSnapshot.cs
- src/Metadata/companion_project.py
- src/Bridge/StoryTimeline.cs
- src/Metadata/companion_studio.py
- recipes/request.schema.json
- src/Metadata/story_atlas_ui/graph.js
- src/Story/SaveRanker.cs
- src/Metadata/class_evidence.py
- src/Mcp/Models.cs
- recipes/request-v2.schema.json
- src/Bridge/CombatLab.cs
- recipes/lantern/authored/Prism.cs
- src/Bridge/AssetProbe.cs
- src/Metadata/refresh.py
- src/Bridge/SaveProfile.cs
- .serena/project.yml
- src/Story/RecipeValidator.cs
- checks/StoryAtlasWebTests.py
- src/Story/BranchTracer.cs
- src/Metadata/tk_ui.py
- src/Metadata/update_impact.py
- src/Metadata/companion.py
- src/Metadata/dialog_editor.py
- src/Story/ConditionModels.cs
- checks/KingmakerWalk.ps1
- src/Metadata/story_viewer.py
- checks/Witness/PfPlayerWitness.csproj
- src/Kingmaker/Kingmaker.csproj
- src/Story/RecipeValidator.cs
- 07. Поддержка Kingmaker
- src/Wire.cs
- 05. Генератор сюжетных сохранений
- .github/workflows/offline.yml
- recipes/recipe.schema.json
- src/Story/SaveRanker.cs
- checks/CompanionStoryTests.py
- src/Metadata/story_atlas_query.py
- src/Story/ConditionModels.cs
- src/Bridge/BlueprintProbe.cs
- checks/unity/CompanionAssets.cs
- checks/CompanionRoute.ps1
- src/Metadata/story_atlas_save.py
- checks/ModCheckTests.py
- src/Metadata/companion/Road.cs
- src/Bridge/BlueprintProbe.cs
- src/Story/SaveComparer.cs
- src/Wire.cs
- checks/CombatTests.py
- checks/RomanceLab.cjs
- src/Story/SaveRanker.cs
- src/Metadata/checkpoint_decision.cjs
- src/Metadata/companion_state.py
- src/Wire.cs
- checks/DialogBuilderTests.py
- src/Metadata/story_atlas.py
- src/Metadata/ui_language.py
- src/Mcp/McpServer.cs
- checks/ClassCombatTests.py
- checks/RomanceTests.cjs
- 08. Конструктор тестовых сценариев
- src/Bridge/TokenProbe.cs
- src/Client/SessionTrace.cs
- src/Metadata/progress.js
- src/Story/SaveRanker.cs
- checks/CompanionSimulationTests.py
- checks/unity/PfKitAssetBuild.cs
- src/Story/Story.csproj
- src/Mcp/PathGuard.cs
- src/Metadata/story_atlas_ui/save_overlay.js
- src/Story/ConditionModels.cs
- src/Story/ConditionModels.cs
- src/Story/SaveRanker.cs
- checks/CompanionStateTests.py
- checks/CompanionUpgrade.py
- checks/DossierUiTests.cjs
- checks/McpTestClient.ps1
- checks/MechanicsTests.py
- checks/StoryAtlasViewerTests.cjs
- checks/ViewerTests.cjs
- src/Bridge/PartyProbe.cs
- src/Wire.cs
- src/Metadata/tk_ui.py
- src/Story/BlueprintIndex.cs
- src/Wire.cs
- checks/PatchMapTests.py
- checks/UpdateImpactTests.py
- src/Bridge/Entry.cs
- src/Mcp/CombatCheck.cs
- src/Metadata/companion_routes.py
- src/Wire.cs
- checks/BondTests.cjs
- checks/TimelineTests.cjs
- src/Metadata/Metadata.csproj
- src/Wire.cs
- checks/CompanionRouteTests.py
- src/Mcp/ToolkitEngine.cs
- src/Metadata/dialog_editor.py
- src/Story/ConditionModels.cs
- checks/BlueprintIndexTests.py
- checks/CompanionBuildTests.py
- checks/SaveStory.cjs
- src/Mcp/DetachedProcess.cs
- checks/ClassRegistryTests.py
- src/Kingmaker/KmStory.cs
- src/Metadata/story_viewer.py
- src/Wire.cs
- src/Metadata/companion/Talk.cs
- src/Bridge/UiProbe.cs
- checks/ClassEvidenceTests.py
- checks/ControlCheck.ps1
- checks/SceneSnapshotLive.ps1
- src/Metadata/companion_studio.py
- checks/CombatTests.py
- checks/DialogEditorTests.py
- checks/ResourceTests.py
- src/Wire.cs
- tasks/graph/DEPENDENCIES.md

## God Nodes (most connected - your core abstractions)
1. `Журнал проверок` - 398 edges
2. `Pathfinder Toolkit · Память проекта` - 192 edges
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

## Communities (190 total, 64 thin omitted)

### Community 0 - "checks/StoryAtlasIndexTests.py"
Cohesion: 0.03
Nodes (9): changes(), audit(), page(), write(), StoryAtlasCliTests, materialize_fixture(), StoryAtlasIndexTests, main() (+1 more)

### Community 1 - "src/Metadata/progressions.py"
Cohesion: 0.04
Nodes (70): ClassLabTests, main(), search(), _load_dump_entry(), build(), decode(), linked(), neighbors() (+62 more)

### Community 2 - "src/Metadata/companion/Party.cs"
Cohesion: 0.05
Nodes (15): Entry, Entry, Ambush, AmbushDeaths, Bandit, Battle, ChooseAmbush, AtAnchor (+7 more)

### Community 3 - "src/Bridge/CameraControl.cs"
Cohesion: 0.05
Nodes (8): Control, View, ActionState, StoryProbe, BookObserver, Arrival, RestObserver, RoadObserver

### Community 4 - "04. Интерфейс агента"
Cohesion: 0.04
Nodes (38): BuffTests, net48, Microsoft.NET.Sdk, Send-Rpc(), Test-McpEntry(), PathfinderToolkit.Mcp, Pathfinder Toolkit · Память проекта, Замысел класса · защитник за счёт парирований (+30 more)

### Community 5 - "02. Изоляция и загрузка"
Cohesion: 0.05
Nodes (46): Send-Bridge(), Wait-BridgeState(), Restore-CleanPlayerDirectory(), Restore-PlayerFile(), Set-CleanPlayerDirectory(), Other-Entries(), Restore-CombatPortraitCache(), Read-CombatOrders() (+38 more)

### Community 6 - "src/TestCompanion/Bond.cs"
Cohesion: 0.05
Nodes (19): Entry, BondAvailable, BondRules, Lines, Stages, Stage, History, Name (+11 more)

### Community 7 - "src/Wire.cs"
Cohesion: 0.03
Nodes (75): Wire, adapter, answerLists, answers, area, arg, assetBounds, assetDetail (+67 more)

### Community 8 - "checks/RoomProbe.ps1"
Cohesion: 0.05
Nodes (59): Read-Units(), Test-AreaUnits(), Invoke-CombatCast(), Invoke-CombatPlan(), Read-CombatReply(), Receive-CombatTrace(), Send-V2(), Test-BondChoice() (+51 more)

### Community 9 - "checks/fixtures/TestCompanionV2/Entry.cs"
Cohesion: 0.05
Nodes (8): Entry, Entry, JoinParty, Entry, Entry, Edits, Label, Entry

### Community 10 - "src/Metadata/combat.py"
Cohesion: 0.06
Nodes (54): add_light(), dist_to_seg(), render_view(), bow(), lantern(), mantle(), merge(), reset() (+46 more)

### Community 11 - "09. Интерактивный браузер блюпринтов"
Cohesion: 0.09
Nodes (54): Pathfinder Toolkit, Дорожная карта, Форматы блюпринтов WotR и Kingmaker, Как вести задачи, НОМЕР · Название, 09. Интерактивный браузер блюпринтов, 14. Наблюдение за объектами WotR, 15. Управление персонажем и камерой (+46 more)

### Community 12 - "src/Bridge/BladePoses.cs"
Cohesion: 0.06
Nodes (6): BladePoses, FindUiObjects(), GetHierarchyPath(), WeaponProbe, Wear, RoomEffect

### Community 13 - "src/Metadata/companion/Story.cs"
Cohesion: 0.08
Nodes (5): AtCamp, HasEnding, RosterChoice, EventCondition, RequestTalk

### Community 14 - "src/Metadata/story_atlas_ui/inspector.js"
Cohesion: 0.06
Nodes (35): clearSave, commitSave(), drawLanguage(), drawSave(), englishNames, localeBox, message, panel (+27 more)

### Community 15 - "src/Mcp/RecipeCatalog.cs"
Cohesion: 0.10
Nodes (15): RecipeCatalog, FieldRef, Recipe, FieldKind, Bool, Guid, Int, Number (+7 more)

### Community 16 - "src/Metadata/story_atlas_ui/app.js"
Cohesion: 0.12
Nodes (50): api(), applyAccent(), applyDensity(), applyLang(), applySidebar(), applyTheme(), applyZoom(), buildMacroMapSvg() (+42 more)

### Community 17 - "src/Metadata/companion_scaffold.py"
Cohesion: 0.09
Nodes (29): main(), make_agate_dump(), make_runtime_agate_data(), make_test_index(), make_wire(), audit(), build(), generate() (+21 more)

### Community 18 - "03. Автономный тест мода"
Cohesion: 0.08
Nodes (22): Send-Command(), Assert-TokenCount(), Invoke-TokenAction(), Read-Token(), Test-TokenPhase(), Complete-Scenario(), Export-TokenPackage(), Get-LogExceptions() (+14 more)

### Community 19 - "src/Metadata/game_compare.py"
Cohesion: 0.07
Nodes (25): main(), make_save(), main(), sha256_tree(), one(), require(), snapshot(), sha256_file() (+17 more)

### Community 20 - "recipes/courier/authored/CustomHooks.cs"
Cohesion: 0.16
Nodes (3): CompanionMod, RainCourier, PathfinderTestCompanion

### Community 21 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.17
Nodes (6): ToolkitErrorException, Code, Details, ToolkitEngine, KmBridge, RepoRoot

### Community 22 - "checks/BlueprintMcpTests.py"
Cohesion: 0.07
Nodes (32): main(), compare(), rpc(), classes(), compare(), mechanics(), session(), call() (+24 more)

### Community 23 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.12
Nodes (16): SceneSnapshot, BridgeSessionInfo, Hash, Key, Pid, SaveId, StartTicks, FreshnessState (+8 more)

### Community 24 - "src/Metadata/patch_map.py"
Cohesion: 0.08
Nodes (33): files(), apply(), check_folder(), check_update(), read_layout(), unpack(), verify_installed(), analyze_owlcat_patches() (+25 more)

### Community 25 - "src/Metadata/companion_story.py"
Cohesion: 0.10
Nodes (33): blender(), cook(), files(), named(), run_tool(), unity(), validate(), keys() (+25 more)

### Community 26 - "src/Wire.cs"
Cohesion: 0.04
Nodes (45): UiElementInfo, activeInHierarchy, activeSelf, anchoredX, anchoredY, canvasRenderMode, canvasScaleFactor, childCount (+37 more)

### Community 27 - "src/Metadata/modcheck.py"
Cohesion: 0.07
Nodes (22): build(), main(), write_dependencies(), add(), source_type(), collect(), diagnose(), events() (+14 more)

### Community 28 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.05
Nodes (40): SavedEquipmentSlot, guid, occupied, slot, SavedParty, count, heroId, issues (+32 more)

### Community 29 - "src/Bridge/Bridge.csproj"
Cohesion: 0.09
Nodes (5): PathfinderToolkit, net48, Microsoft.NET.Sdk, net8.0-windows, Microsoft.NET.Sdk

### Community 30 - "src/Bridge/RomanceLab.cs"
Cohesion: 0.09
Nodes (3): RomanceLab, KmDialog, RunEvent

### Community 31 - "checks/BladeCompare.py"
Cohesion: 0.08
Nodes (16): check(), inspect(), mesh(), BladeTests, compare(), difference(), equal(), page() (+8 more)

### Community 32 - "checks/CompanionRun.ps1"
Cohesion: 0.15
Nodes (11): Get-PackageFiles(), Import-GameCopy(), Invoke-GameAction(), Read-Game(), Save-GameCopy(), Save-ModelPreview(), Wait-Game(), WotR · 19.4 · 30.12.2026 (+3 more)

### Community 33 - "checks/CombatMod/CombatMod.csproj"
Cohesion: 0.06
Nodes (4): net48, Microsoft.NET.Sdk, LanternWarden, PfKitCinder

### Community 34 - "11. Доступ агентов к игровой базе"
Cohesion: 0.10
Nodes (38): Досье спутника, Поиск из проекта мода, Где искать данные Kingmaker и WotR, Статическая проверка мода до запуска игры, Карта пересечений Harmony и патчей Owlcat, Романы WotR · статическая сверка развилок, Романы WotR — статическая проверка, Рабочее окружение (+30 more)

### Community 36 - "19. Диалоги, квесты и отношения"
Cohesion: 0.13
Nodes (39): 19. Диалоги, квесты и отношения, 20. Контрольные точки и проверка маршрутов, 22. Совместимость сохранений между версиями мода, 27. Pathfinder Companion Studio, 19.1.1 · Описание диалогов и сборка блюпринтов, 19.1.2 · Визуальный редактор диалоговых веток, 19.2.1 · Личный квест с несколькими исходами, 19.2.2 · Реакции в чужом диалоге и на отдыхе (+31 more)

### Community 38 - "23. Лаборатория классов и геймдизайна"
Cohesion: 0.14
Nodes (38): 23. Лаборатория классов и геймдизайна, 12.1.1 · Способности, заклинания и эффекты, 12.1.2 · Прогрессии персонажей и требования, 23.1.1 · Реестр игровых классов и границы охвата, 23.1.2 · Источники и достоверность выводов о классе, 23.1.3 · Паспорт классовой книги заклинаний, 23.1.4 · Структурное досье класса, 23.1.5 · Проверка полноты досье обеих игр (+30 more)

### Community 39 - "00. Среда разработки"
Cohesion: 0.10
Nodes (26): Invoke-BridgeSmoke(), Read-BridgeStatus(), Read-SessionStatus(), Wait-BridgeMenu(), 00.3.1 · Локальные артефакты на 22.12.2026, Ресурсы, модели и иконки WotR · Этап 06, 00. Среда разработки, 01. Связь с WotR (+18 more)

### Community 40 - "checks/DialogAuthoringLive.ps1"
Cohesion: 0.10
Nodes (8): Invoke-DriveAction(), Invoke-McpTool(), StockPatch, PathfinderToken, Авторское описание диалогов и сборка блюпринтов WotR (19.1.1 и 19.1.2), Независимый спутник WotR · минимальный состав, net48, Microsoft.NET.Sdk

### Community 41 - "src/Metadata/dialog_builder.py"
Cohesion: 0.13
Nodes (22): check_vanilla_conflicts(), cs_ident(), cs_str(), _emit_actions_expr(), _emit_conditions_expr(), emit_csharp(), _emit_cue_selection_expr(), JsonLineParser (+14 more)

### Community 42 - "src/Metadata/story_atlas.py"
Cohesion: 0.13
Nodes (32): act_tag_for(), blueprints_revision(), build(), build_analytical_views(), check_conflicts(), _exit_code(), export_markdown(), extract_attrs() (+24 more)

### Community 43 - "src/Mcp/SceneSnapshot.cs"
Cohesion: 0.06
Nodes (34): SavedArea, bridgeSnapshot, issue, items, skipped, total, SavedUnit, active (+26 more)

### Community 44 - "src/Metadata/companion_project.py"
Cohesion: 0.11
Nodes (14): ProjectTests, check_png(), compatibility(), contract(), copy_project(), copy_sources(), create(), freeze() (+6 more)

### Community 46 - "src/Metadata/companion_studio.py"
Cohesion: 0.15
Nodes (11): english(), main(), Studio, poll(), progress(), run(), check(), display_error() (+3 more)

### Community 47 - "recipes/request.schema.json"
Cohesion: 0.06
Nodes (31): additionalProperties, oneOf, const, properties, recipeId, revision, saveId, timeoutSeconds (+23 more)

### Community 48 - "src/Metadata/story_atlas_ui/graph.js"
Cohesion: 0.17
Nodes (29): buildTopology(), computeLayout(), computeRootPaths(), computeVisibility(), el(), formatEdgeBadge(), getNodeBadges(), measureNode() (+21 more)

### Community 49 - "src/Story/SaveRanker.cs"
Cohesion: 0.08
Nodes (25): SaveRanker, EvalOutcome, Mismatched, Satisfied, Unknown, SaveSnapshot, Area, Campaign (+17 more)

### Community 50 - "src/Metadata/class_evidence.py"
Cohesion: 0.11
Nodes (18): inspect(), _emit(), evaluate_property_claims(), evaluate_staleness(), extract_class_claims(), _find_code_symbol(), main(), make_claim() (+10 more)

### Community 51 - "src/Mcp/Models.cs"
Cohesion: 0.09
Nodes (21): RunRecord, cancelRequestedUtc, createdUtc, directory, error, maxAttempts, negative, owner (+13 more)

### Community 52 - "recipes/request-v2.schema.json"
Cohesion: 0.06
Nodes (30): additionalProperties, oneOf, const, properties, recipeId, revision, saveId, timeoutSeconds (+22 more)

### Community 54 - "recipes/lantern/authored/Prism.cs"
Cohesion: 0.10
Nodes (5): Entry, CarriesLens, LostLens, RememberLight, StorySignals

### Community 55 - "src/Bridge/AssetProbe.cs"
Cohesion: 0.16
Nodes (3): TokenCheck, PfKitEval, AssetProbe

### Community 56 - "src/Metadata/refresh.py"
Cohesion: 0.17
Nodes (20): check(), reject(), snapshot(), build(), build_reader(), database(), managed(), read_dll() (+12 more)

### Community 57 - "src/Bridge/SaveProfile.cs"
Cohesion: 0.10
Nodes (3): SaveProfile, InputPath, SaveProfile

### Community 58 - ".serena/project.yml"
Cohesion: 0.07
Nodes (27): activation_command, activation_command_timeout, added_modes, agent_interface, default_modes, encoding, excluded_apis, excluded_tools (+19 more)

### Community 59 - "src/Story/RecipeValidator.cs"
Cohesion: 0.08
Nodes (27): ExpectedChange, guid, kind, state, value, RecipeBaseSave, file, saveId (+19 more)

### Community 60 - "checks/StoryAtlasWebTests.py"
Cohesion: 0.14
Nodes (10): measure(), peak_memory(), bench(), main(), measure_game(), peak_memory(), http_get(), http_post() (+2 more)

### Community 61 - "src/Story/BranchTracer.cs"
Cohesion: 0.16
Nodes (7): BlueprintEntry, FullPath, Guid, Name, RelativePath, TypeName, BranchTracer

### Community 62 - "src/Metadata/tk_ui.py"
Cohesion: 0.15
Nodes (11): play_route(), issue_text(), main(), problem_text(), dark_window(), MessageBox, _prompt(), report_view() (+3 more)

### Community 63 - "src/Metadata/update_impact.py"
Cohesion: 0.14
Nodes (19): check_missing(), graph_shape(), sources(), sqlite_shape(), survey(), api_track_key(), capture_snapshot(), compare_snapshots() (+11 more)

### Community 64 - "src/Metadata/companion.py"
Cohesion: 0.15
Nodes (16): camelia_recruitment(), catalog(), decisions(), dossier(), english_texts(), guides(), normalize(), render() (+8 more)

### Community 65 - "src/Metadata/dialog_editor.py"
Cohesion: 0.23
Nodes (3): Editor, layout(), targets()

### Community 66 - "src/Story/ConditionModels.cs"
Cohesion: 0.08
Nodes (25): BranchMap, alternativeGroups, ancestry, answerGuid, answerName, answerPath, availableExample, blockedExample (+17 more)

### Community 67 - "checks/KingmakerWalk.ps1"
Cohesion: 0.24
Nodes (19): Import-KmSlot(), Read-KmSlot(), Assert-KmActive(), Invoke-KmSession(), Save-KmStoryResult(), Send-Km(), Wait-Km(), Assert-KmChoice() (+11 more)

### Community 68 - "src/Metadata/story_viewer.py"
Cohesion: 0.14
Nodes (13): create_server(), _game_status(), main(), _open_ro(), _pick_title(), query_act_items(), query_dialog_graph(), query_quest_map() (+5 more)

### Community 71 - "src/Story/RecipeValidator.cs"
Cohesion: 0.14
Nodes (16): RecipeIssue, code, guid, message, stepId, RecipeValidationResult, baseCopyUnchanged, baseSaveSha256After (+8 more)

### Community 72 - "07. Поддержка Kingmaker"
Cohesion: 0.18
Nodes (20): Publish-KmSession(), 07. Поддержка Kingmaker, 26. Автономное тестирование сюжетных ветвей, 07.1.1 · Карта различий Kingmaker, 07.1.2 · Отдельный адаптер Kingmaker, 07.2.1 · Независимые сохранения Kingmaker, 07.2.2 · Переключение между играми, 07.2.3 · Изолированная загрузка поздних сохранений Kingmaker (+12 more)

### Community 73 - "src/Wire.cs"
Cohesion: 0.10
Nodes (19): AreaProbe, AreaPage, frame, issue, items, next, skipped, snapshot (+11 more)

### Community 74 - "05. Генератор сюжетных сохранений"
Cohesion: 0.18
Nodes (12): Compare-StoryCopies(), Проектные решения, Pathfinder Toolkit после этапа 07 · управление игрой, разработка и проверка модов, Генератор сюжетных сохранений · Полный контур (05.1–05.2), 05. Генератор сюжетных сохранений, 05.1.1 · Условия одной сцены компаньона, 05.1.2 · Ближайшее сохранение до развилки, 05.1.3 · Проверяемый рецепт прохождения (+4 more)

### Community 75 - ".github/workflows/offline.yml"
Cohesion: 0.10
Nodes (20): jobs, offline, name, runs-on, steps, timeout-minutes, on, pull_request (+12 more)

### Community 76 - "recipes/recipe.schema.json"
Cohesion: 0.10
Nodes (20): const, additionalProperties, not, pattern, type, oneOf, const, properties (+12 more)

### Community 77 - "src/Story/SaveRanker.cs"
Cohesion: 0.10
Nodes (21): ConditionDiff, actual, expected, kind, not, targetGuid, targetName, RankedSaveCandidate (+13 more)

### Community 79 - "src/Metadata/story_atlas_query.py"
Cohesion: 0.34
Nodes (15): check_revision(), clip_text(), export_markdown(), make_cursor_token(), _mermaid_label(), parse_cursor(), pick_texts(), query_catalog() (+7 more)

### Community 80 - "src/Story/ConditionModels.cs"
Cohesion: 0.10
Nodes (20): ConditionNode, children, currentDialog, etudeStates, exceptSpecifiedValues, flagValues, kind, maxValue (+12 more)

### Community 81 - "src/Bridge/BlueprintProbe.cs"
Cohesion: 0.18
Nodes (4): BlueprintProbe, ModOwner, SafeBlueprintContractResolver, SafeGuidClassBinder

### Community 82 - "checks/unity/CompanionAssets.cs"
Cohesion: 0.20
Nodes (6): CompanionAssets, Job, Piece, Room, Source, RoomBuild

### Community 83 - "checks/CompanionRoute.ps1"
Cohesion: 0.23
Nodes (10): Assert-Running(), Confirm-Facts(), Connect-Route(), Invoke-Meeting(), Invoke-Route(), Test-Route(), Invoke-McpTool(), Send-Mcp() (+2 more)

### Community 84 - "src/Metadata/story_atlas_save.py"
Cohesion: 0.19
Nodes (10): check_etude_conflicts(), eval_ast(), eval_atom(), evaluate_dialog_node(), _flip(), _linked(), load_save_state(), read_set() (+2 more)

### Community 87 - "src/Bridge/BlueprintProbe.cs"
Cohesion: 0.18
Nodes (4): SafeSharedStringConverter, CanRead, SafeUnityObjectConverter, CanRead

### Community 88 - "src/Story/SaveComparer.cs"
Cohesion: 0.12
Nodes (17): SaveComparisonReport, diffs, equal, etudeCountA, etudeCountB, excludedVolatileFields, fileA, fileB (+9 more)

### Community 89 - "src/Wire.cs"
Cohesion: 0.12
Nodes (17): BlueprintSnapshot, assembly, components, dataJson, evidence, found, guid, inPack (+9 more)

### Community 90 - "checks/CombatTests.py"
Cohesion: 0.17
Nodes (6): CaptureTests, fixture(), insert(), LevelTests, check(), OrderTests

### Community 91 - "checks/RomanceLab.cjs"
Cohesion: 0.23
Nodes (15): ancestor(), array(), assert, checkCoverage(), dossier(), fs, groups, path (+7 more)

### Community 93 - "src/Metadata/checkpoint_decision.cjs"
Cohesion: 0.18
Nodes (8): fs, main(), path, fs, path, StorySave, fs, path

### Community 94 - "src/Metadata/companion_state.py"
Cohesion: 0.24
Nodes (11): apply(), initial(), advance(), read(), dossier(), flag_value(), match(), match_event() (+3 more)

### Community 95 - "src/Wire.cs"
Cohesion: 0.12
Nodes (16): PartyMember, activatableAbilities, buffs, capital, equipment, guid, handSet, inGame (+8 more)

### Community 97 - "src/Metadata/story_atlas.py"
Cohesion: 0.22
Nodes (14): classify_condition(), condition_target_and_params(), decode_doc(), extract_action_target_and_params(), extract_guid(), extract_node_details(), add_cue_selection(), add_ref_list() (+6 more)

### Community 98 - "src/Metadata/ui_language.py"
Cohesion: 0.21
Nodes (5): get_locale(), _path(), set_locale(), show_launch_error(), Handler

### Community 100 - "checks/ClassCombatTests.py"
Cohesion: 0.20
Nodes (7): blueprint(), capacity(), component(), spend(), _make_bp_db(), ProgressionsTests, _write_bp()

### Community 101 - "checks/RomanceTests.cjs"
Cohesion: 0.21
Nodes (13): assert, browserTest(), {chromium}, file(), flag, fs, labBrowser(), path (+5 more)

### Community 102 - "08. Конструктор тестовых сценариев"
Cohesion: 0.27
Nodes (14): 08. Конструктор тестовых сценариев, 10. Автоматические проверки боевых механик, 08.1.1 · Версия рецепта и два примера, 08.1.2 · Каталог и предварительная проверка рецептов, 08.2.1 · Выполнение рецепта из CLI на изолированной копии, 08.2.2 · Запуск рецептов через существующий MCP, 08.3.1 · Две живые проверки без изменения моста, 10.1.1 · Воспроизводимая сцена и правила проверки (+6 more)

### Community 104 - "src/Client/SessionTrace.cs"
Cohesion: 0.25
Nodes (4): SessionTrace, Confirmed, file, Step

### Community 105 - "src/Metadata/progress.js"
Cohesion: 0.35
Nodes (12): branchDetails(), branchLink(), groupsByKind, hasSave(), recorded(), recordProgress(), refreshProgress(), rollbackSearch() (+4 more)

### Community 106 - "src/Story/SaveRanker.cs"
Cohesion: 0.14
Nodes (14): ExcludedSaveInfo, file, name, reason, reasonCode, sha256, RankReport, campaign (+6 more)

### Community 107 - "checks/CompanionSimulationTests.py"
Cohesion: 0.24
Nodes (3): SimulationTests, simulate(), progress()

### Community 109 - "src/Story/Story.csproj"
Cohesion: 0.24
Nodes (4): PathfinderToolkit.Story, StoryJson, net8.0-windows, Microsoft.NET.Sdk

### Community 111 - "src/Metadata/story_atlas_ui/save_overlay.js"
Cohesion: 0.22
Nodes (6): compareDialogNode(), evalAst(), walk(), evalAtom(), evaluateDialogNode(), flip()

### Community 112 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): EtudeInfo, activationConditions, conflictingGroups, cycleDetected, guid, linkedAreaPartGuid, linkedAreaPartName, linkedAreaPartPath (+5 more)

### Community 113 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): ParentStep, alignmentRequirement, cycleDetected, guid, mythicRequirement, name, nodeConditions, path (+5 more)

### Community 114 - "src/Story/SaveRanker.cs"
Cohesion: 0.15
Nodes (13): BranchTargetSpec, alternativeGroups, campaign, irreversiblePoints, requiredConditions, schemaVersion, targetAnswerGuid, unknownConditions (+5 more)

### Community 116 - "checks/CompanionUpgrade.py"
Cohesion: 0.35
Nodes (8): check_case(), compare(), confirm_load(), evaluate(), local(), main(), observe(), read()

### Community 117 - "checks/DossierUiTests.cjs"
Cohesion: 0.18
Nodes (9): assert, {chromium}, exercise(), check(), fs, path, {pathToFileURL}, root (+1 more)

### Community 118 - "checks/McpTestClient.ps1"
Cohesion: 0.38
Nodes (6): Invoke-KmDialogStep(), Call-Tool(), Close-Mcp(), Open-ConfiguredMcp(), Send-Rpc(), Invoke-StageTool()

### Community 120 - "checks/StoryAtlasViewerTests.cjs"
Cohesion: 0.17
Nodes (10): assert, { chromium }, fs, KM_ZKS, NEG_ZKS, { once }, path, POS_ZKS (+2 more)

### Community 121 - "checks/ViewerTests.cjs"
Cohesion: 0.17
Nodes (7): assert, {chromium}, fs, {once}, path, run(), {spawn}

### Community 123 - "src/Wire.cs"
Cohesion: 0.17
Nodes (11): ModProbe, ModStateInfo, active, assemblyName, assemblyVersion, dllSha256, enabled, found (+3 more)

### Community 125 - "src/Story/BlueprintIndex.cs"
Cohesion: 0.24
Nodes (8): BlueprintIndex, CacheDoc, entries, fullScan, root, schema, Count, RootDir

### Community 126 - "src/Wire.cs"
Cohesion: 0.17
Nodes (12): UnitStateSnapshot, activatableAbilities, buffs, guid, instance, issues, matchedCount, name (+4 more)

### Community 128 - "checks/UpdateImpactTests.py"
Cohesion: 0.51
Nodes (4): make_api_db(), make_bp_db(), make_patch_map(), UpdateImpactTests

### Community 130 - "src/Mcp/CombatCheck.cs"
Cohesion: 0.33
Nodes (3): CombatCheck, QuerySchema, GameControl

### Community 131 - "src/Metadata/companion_routes.py"
Cohesion: 0.29
Nodes (7): bindings(), conflict(), contradiction(), external(), graph(), path(), walk()

### Community 132 - "src/Wire.cs"
Cohesion: 0.18
Nodes (11): UnitPortraitInfo, blueprintGuid, customId, hasSmallSprite, id, isCustom, smallSpriteId, smallSpriteName (+3 more)

### Community 133 - "checks/BondTests.cjs"
Cohesion: 0.22
Nodes (8): assert, {chromium}, fs, path, {pathToFileURL}, rules, visit(), visited

### Community 134 - "checks/TimelineTests.cjs"
Cohesion: 0.33
Nodes (8): assert, interrupted, main(), verify(), readRows(), timeline(), copy(), read()

### Community 135 - "src/Metadata/Metadata.csproj"
Cohesion: 0.20
Nodes (4): net8.0, dnlib (3.1.0), Microsoft.NET.Sdk, PatchTargetSpec

### Community 136 - "src/Wire.cs"
Cohesion: 0.20
Nodes (10): BlueprintComponentInfo, assembly, disabled, index, modId, modVersion, name, type (+2 more)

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

### Community 146 - "checks/ClassRegistryTests.py"
Cohesion: 0.48
Nodes (3): ClassRegistryTests, _make_bp_db(), _write_bp()

### Community 147 - "src/Kingmaker/KmStory.cs"
Cohesion: 0.29
Nodes (3): KmStory, Group, Moving

### Community 149 - "src/Wire.cs"
Cohesion: 0.29
Nodes (7): BlueprintEvidence, assembly, detail, kind, modId, modVersion, typeName

### Community 153 - "checks/ControlCheck.ps1"
Cohesion: 0.53
Nodes (4): Get-HeroPosition(), Invoke-Action(), Invoke-Drive(), Read-Pose()

### Community 154 - "checks/SceneSnapshotLive.ps1"
Cohesion: 0.47
Nodes (3): Invoke-DriveAction(), Invoke-McpTool(), Send-Mcp()

### Community 163 - "src/Wire.cs"
Cohesion: 0.50
Nodes (4): EquipmentSlot, guid, occupied, slot

## Knowledge Gaps
- **734 isolated node(s):** `name`, `branches`, `branches`, `contents`, `runs-on` (+729 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1450 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **64 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Журнал проверок` connect `04. Интерфейс агента` to `checks/StoryAtlasIndexTests.py`, `src/Metadata/progressions.py`, `02. Изоляция и загрузка`, `src/Metadata/Metadata.csproj`, `checks/RoomProbe.ps1`, `src/Metadata/combat.py`, `09. Интерактивный браузер блюпринтов`, `src/Metadata/story_atlas_ui/inspector.js`, `checks/SaveStory.cjs`, `src/Metadata/companion_scaffold.py`, `03. Автономный тест мода`, `src/Metadata/game_compare.py`, `recipes/courier/authored/CustomHooks.cs`, `checks/BlueprintMcpTests.py`, `src/Metadata/patch_map.py`, `checks/ControlCheck.ps1`, `checks/SceneSnapshotLive.ps1`, `src/Metadata/companion_story.py`, `src/Metadata/modcheck.py`, `src/Bridge/Bridge.csproj`, `checks/BladeCompare.py`, `checks/CompanionRun.ps1`, `checks/CombatMod/CombatMod.csproj`, `11. Доступ агентов к игровой базе`, `19. Диалоги, квесты и отношения`, `checks/BuildRoom.ps1`, `23. Лаборатория классов и геймдизайна`, `00. Среда разработки`, `checks/DialogAuthoringLive.ps1`, `src/Metadata/dialog_builder.py`, `src/Metadata/story_atlas.py`, `src/Metadata/companion_project.py`, `src/Metadata/story_atlas_ui/graph.js`, `src/Metadata/class_evidence.py`, `src/Metadata/refresh.py`, `src/Story/RecipeValidator.cs`, `checks/StoryAtlasWebTests.py`, `src/Metadata/tk_ui.py`, `src/Metadata/update_impact.py`, `checks/KingmakerWalk.ps1`, `src/Metadata/story_viewer.py`, `checks/Witness/PfPlayerWitness.csproj`, `src/Kingmaker/Kingmaker.csproj`, `07. Поддержка Kingmaker`, `05. Генератор сюжетных сохранений`, `src/Metadata/story_atlas_query.py`, `checks/CompanionRoute.ps1`, `src/Metadata/story_atlas_save.py`, `src/Metadata/checkpoint_decision.cjs`, `src/Metadata/companion_state.py`, `src/Metadata/ui_language.py`, `checks/ClassCombatTests.py`, `08. Конструктор тестовых сценариев`, `src/Story/Story.csproj`, `src/Metadata/story_atlas_ui/save_overlay.js`, `checks/CompanionUpgrade.py`, `checks/McpTestClient.ps1`, `checks/StoryAtlasViewerTests.cjs`?**
  _High betweenness centrality (0.028) - this node is a cross-community bridge._
- **What connects `name`, `branches`, `branches` to the rest of the system?**
  _734 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `checks/StoryAtlasIndexTests.py` be split into smaller, more focused modules?**
  _Cohesion score 0.03169934640522876 - nodes in this community are weakly interconnected._
- **Why does `07.1.2 · Отдельный адаптер Kingmaker` connect `07. Поддержка Kingmaker` to `src/Bridge/Bridge.csproj`, `04. Интерфейс агента`, `02. Изоляция и загрузка`?**
  _High betweenness centrality (0.026) - this node is a cross-community bridge._
- **Should `src/Metadata/progressions.py` be split into smaller, more focused modules?**
  _Cohesion score 0.04482758620689655 - nodes in this community are weakly interconnected._
- **Why does `Kingmaker · границы адаптера` connect `02. Изоляция и загрузка` to `checks/KingmakerWalk.ps1`, `04. Интерфейс агента`, `07. Поддержка Kingmaker`, `05. Генератор сюжетных сохранений`, `checks/McpTestClient.ps1`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._
- **Should `src/Metadata/companion/Party.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.047973917093619006 - nodes in this community are weakly interconnected._
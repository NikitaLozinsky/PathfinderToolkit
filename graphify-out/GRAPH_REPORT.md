# Graph Report - PathfinderToolkit  (2026-12-15)

## Навигация по проекту

Откройте [граф проекта](graph.html), найдите номер задачи через поиск и выберите узел для просмотра связей. В [диаграммах по этапам](DEPENDENCIES.md) стрелки ведут от карточки к необходимым условиям. В JSON это рёбра `depends_on`.

[Сводка](../tasks/README.md) · [Дорожная карта](../ROADMAP.md) · [Код Bridge](../src/Bridge/Entry.cs) · [Клиент](../src/Client/Program.cs)

Состояние карточек и зависимости читаются из Markdown. Структура кода получена из AST Graphify. Архитектурные соответствия между этапами и реализацией помечены INFERRED. Файл checks/token.sculta представлен только ссылкой из Model.ps1. Для обновления запустите `./checks/Graph.ps1` в корне проекта после проверки статусов.

## Corpus Check
- Corpus is ~47,122 words - fits in a single context window. You may not need a graph.

## Summary
- 720 nodes · 1569 edges · 43 communities (30 shown, 13 thin omitted)
- Extraction: 92% EXTRACTED · 8% INFERRED · 0% AMBIGUOUS · INFERRED: 133 edges (avg confidence: 0.71)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- 00. Среда разработки
- src/Mcp/ToolkitEngine.cs
- checks/TokenCheck.cs
- 03. Автономный тест мода
- src/Wire.cs
- 02. Изоляция и загрузка
- checks/Graph.py
- src/Bridge/SaveProfile.cs
- src/Story/RecipeValidator.cs
- src/Story/ConditionModels.cs
- src/Story/SaveRanker.cs
- src/Story/BlueprintIndex.cs
- src/Story/BranchTracer.cs
- src/Mcp/Mcp.csproj
- src/Mcp/Models.cs
- src/Story/ConditionModels.cs
- src/Story/RecipeValidator.cs
- src/Story/SaveRanker.cs
- src/Story/ConditionModels.cs
- src/Story/ConditionModels.cs
- src/Story/ConditionModels.cs
- src/Mcp/McpServer.cs
- src/Story/ConditionModels.cs
- src/Mcp/DetachedProcess.cs
- src/Token/Entry.cs
- src/Story/SaveRanker.cs
- src/Bridge/TokenProbe.cs
- src/Story/SaveRanker.cs
- src/Story/RecipeValidator.cs
- src/Mcp/ToolkitEngine.cs
- src/Story/SaveRanker.cs
- src/Story/SaveRanker.cs
- src/Story/BlueprintIndex.cs
- src/Bridge/Entry.cs
- src/Story/RecipeValidator.cs
- src/Story/SaveRanker.cs
- src/Story/SaveRanker.cs
- src/Story/BlueprintIndex.cs
- src/Story/SaveRanker.cs
- src/Story/SaveRanker.cs

## God Nodes (most connected - your core abstractions)
1. `Журнал проверок` - 51 edges
2. `Wire` - 43 edges
3. `ToolkitEngine` - 33 edges
4. `ConditionNode` - 33 edges
5. `Pathfinder Toolkit` - 33 edges
6. `Pathfinder Toolkit · Память проекта` - 29 edges
7. `SaveSnapshot` - 28 edges
8. `Дорожная карта` - 28 edges
9. `Статусы задач Pathfinder Toolkit` - 28 edges
10. `BranchMap` - 27 edges

## Surprising Connections (you probably didn't know these)
- `Assert-RejectedRecipe()` --calls--> `dotnet`  [INFERRED]
  checks/StoryTests.ps1 → .mcp.json
- `02. Изоляция и загрузка` --related_to--> `WotR · изолированная загрузка`  [INFERRED]
  stages/02-saves.md → docs/SAVES.md
- `Журнал проверок` --links--> `03.2.1 · Предмет и локализация после загрузки`  [EXTRACTED]
  docs/LOG.md → tasks/03.2.1.md
- `WotR · изолированная загрузка` --links--> `02. Изоляция и загрузка`  [EXTRACTED]
  docs/SAVES.md → stages/02-saves.md
- `НОМЕР · Название` --links--> `Статусы задач Pathfinder Toolkit`  [EXTRACTED]
  docs/TEMPLATE.md → tasks/README.md

## Import Cycles
- None detected.

## Communities (43 total, 13 thin omitted)

### Community 0 - "00. Среда разработки"
Cohesion: 0.07
Nodes (64): Invoke-BridgeSmoke(), Read-BridgeStatus(), Wait-BridgeMenu(), Send-Rpc(), Test-McpEntry(), Invoke-McpTool(), Send-Mcp(), Assert-RejectedRecipe() (+56 more)

### Community 1 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.12
Nodes (10): RunStore, RunStoreDocument, runs, schema, PathGuard, ToolkitErrorException, Code, Details (+2 more)

### Community 2 - "checks/TokenCheck.cs"
Cohesion: 0.06
Nodes (7): TokenCheck, PathfinderToken, PathfinderToolkit, net48, Microsoft.NET.Sdk, net8.0-windows, Microsoft.NET.Sdk

### Community 3 - "03. Автономный тест мода"
Cohesion: 0.14
Nodes (22): Assert-Player(), Invoke-SaveSession(), Send-Command(), Wait-State(), Assert-TokenCount(), Invoke-TokenAction(), Read-Token(), Test-TokenPhase() (+14 more)

### Community 4 - "src/Wire.cs"
Cohesion: 0.06
Nodes (34): Wire, area, build, command, frame, game, gameId, hash (+26 more)

### Community 5 - "02. Изоляция и загрузка"
Cohesion: 0.16
Nodes (19): Call-Tool(), Open-ConfiguredMcp(), Send-Rpc(), Assert-LocalFolder(), Get-CloudEvidence(), Get-OriginalHashes(), Get-SaveIndex(), Get-SlotInfo() (+11 more)

### Community 6 - "checks/Graph.py"
Cohesion: 0.11
Nodes (3): build(), main(), write_dependencies()

### Community 8 - "src/Story/RecipeValidator.cs"
Cohesion: 0.10
Nodes (19): ExpectedChange, guid, kind, state, value, RecipeBaseSave, file, saveId (+11 more)

### Community 9 - "src/Story/ConditionModels.cs"
Cohesion: 0.10
Nodes (20): ConditionNode, children, currentDialog, etudeStates, exceptSpecifiedValues, flagValues, kind, maxValue (+12 more)

### Community 10 - "src/Story/SaveRanker.cs"
Cohesion: 0.10
Nodes (20): SaveSnapshot, Area, Campaign, Chapter, CompatibilityVersion, EtudeFacts, EtudeSavedStates, FileName (+12 more)

### Community 11 - "src/Story/BlueprintIndex.cs"
Cohesion: 0.16
Nodes (9): BlueprintEntry, FullPath, Guid, Name, RelativePath, TypeName, BlueprintIndex, Count (+1 more)

### Community 13 - "src/Mcp/Mcp.csproj"
Cohesion: 0.20
Nodes (3): PathfinderToolkit.Mcp, net8.0-windows, Microsoft.NET.Sdk

### Community 14 - "src/Mcp/Models.cs"
Cohesion: 0.12
Nodes (16): RunRecord, cancelRequestedUtc, createdUtc, directory, error, maxAttempts, negative, owner (+8 more)

### Community 15 - "src/Story/ConditionModels.cs"
Cohesion: 0.12
Nodes (17): BranchMap, alternativeGroups, ancestry, answerGuid, answerName, answerPath, availableExample, blockedExample (+9 more)

### Community 16 - "src/Story/RecipeValidator.cs"
Cohesion: 0.14
Nodes (14): RecipeIssue, code, guid, message, stepId, RecipeValidationResult, baseCopyUnchanged, baseSaveSha256After (+6 more)

### Community 17 - "src/Story/SaveRanker.cs"
Cohesion: 0.14
Nodes (14): RankedSaveCandidate, area, campaign, chapter, diffs, exactMatch, file, gameSaveTime (+6 more)

### Community 18 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): EtudeInfo, activationConditions, conflictingGroups, cycleDetected, guid, linkedAreaPartGuid, linkedAreaPartName, linkedAreaPartPath (+5 more)

### Community 19 - "src/Story/ConditionModels.cs"
Cohesion: 0.15
Nodes (13): ParentStep, alignmentRequirement, cycleDetected, guid, mythicRequirement, name, nodeConditions, path (+5 more)

### Community 20 - "src/Story/ConditionModels.cs"
Cohesion: 0.18
Nodes (9): LocationTriggerInfo, linkedAreaPartGuid, linkedAreaPartName, sourceGuid, sourceName, sourcePath, sourceType, triggerKind (+1 more)

### Community 22 - "src/Story/ConditionModels.cs"
Cohesion: 0.20
Nodes (9): ExampleState, answerAvailable, etudes, flags, label, objectives, quests, selectedAnswers (+1 more)

### Community 23 - "src/Mcp/DetachedProcess.cs"
Cohesion: 0.38
Nodes (3): DetachedProcess, PROCESS_INFORMATION, STARTUPINFO

### Community 29 - "src/Mcp/ToolkitEngine.cs"
Cohesion: 0.22
Nodes (9): ToolError, code, details, message, ToolResult, data, error, ok (+1 more)

### Community 30 - "src/Story/SaveRanker.cs"
Cohesion: 0.25
Nodes (8): BranchTargetSpec, alternativeGroups, campaign, irreversiblePoints, requiredConditions, schemaVersion, targetAnswerGuid, unknownConditions

### Community 31 - "src/Story/SaveRanker.cs"
Cohesion: 0.25
Nodes (8): RankReport, campaign, candidates, excluded, reason, scannedCount, status, targetAnswerGuid

### Community 35 - "src/Story/RecipeValidator.cs"
Cohesion: 0.29
Nodes (7): RecipeStep, dependsOn, description, guid, id, kind, value

### Community 36 - "src/Story/SaveRanker.cs"
Cohesion: 0.29
Nodes (7): ConditionDiff, actual, expected, kind, not, targetGuid, targetName

### Community 38 - "src/Story/SaveRanker.cs"
Cohesion: 0.33
Nodes (6): ExcludedSaveInfo, file, name, reason, reasonCode, sha256

### Community 39 - "src/Story/BlueprintIndex.cs"
Cohesion: 0.40
Nodes (5): CacheDoc, entries, fullScan, root, schema

### Community 40 - "src/Story/SaveRanker.cs"
Cohesion: 0.40
Nodes (5): IrreversibleRule, guid, kind, minChapter, reason

### Community 41 - "src/Story/SaveRanker.cs"
Cohesion: 0.50
Nodes (4): EvalOutcome, Mismatched, Satisfied, Unknown

## Knowledge Gaps
- **257 isolated node(s):** `net48`, `Microsoft.NET.Sdk`, `InputPath`, `Enabled`, `net8.0-windows` (+252 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 351 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **13 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Журнал проверок` connect `00. Среда разработки` to `src/Mcp/Mcp.csproj`, `03. Автономный тест мода`, `02. Изоляция и загрузка`?**
  _High betweenness centrality (0.017) - this node is a cross-community bridge._
- **What connects `net48`, `Microsoft.NET.Sdk`, `InputPath` to the rest of the system?**
  _257 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `00. Среда разработки` be split into smaller, more focused modules?**
  _Cohesion score 0.06764346764346764 - nodes in this community are weakly interconnected._
- **Why does `04.1.1 · Контракт MCP поверх исполнителя` connect `00. Среда разработки` to `03. Автономный тест мода`?**
  _High betweenness centrality (0.007) - this node is a cross-community bridge._
- **Should `src/Mcp/ToolkitEngine.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.12401693889897157 - nodes in this community are weakly interconnected._
- **Should `checks/TokenCheck.cs` be split into smaller, more focused modules?**
  _Cohesion score 0.05957767722473605 - nodes in this community are weakly interconnected._
- **Should `03. Автономный тест мода` be split into smaller, more focused modules?**
  _Cohesion score 0.1411764705882353 - nodes in this community are weakly interconnected._
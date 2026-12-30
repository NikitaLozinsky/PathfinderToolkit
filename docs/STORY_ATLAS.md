[Главная](../README.md) · [Этап 25](../stages/25-story-atlas.md) · [Карточка 25.1.1](../tasks/25.1.1.md) · [Блюпринты](BLUEPRINTS.md) · [Сюжет](STORY.md)

# Спецификация Сюжетного Атласа (`story_atlas` · схема v1)

Документ фиксирует результаты исследования **25.1.1** по локальным дампам и декомпилам **Pathfinder: Wrath of the Righteous** (`WOTR_BLUEPRINTS`, `WOTR_DECOMPILED`) и **Pathfinder: Kingmaker** (`KM_BLUEPRINTS`, `KM_DECOMPILED`) и задаёт единую схему обогащённого индекса `artifacts/story-atlas/{WOTR,KM}.sqlite` для обеих версий Атласа: агентской (CLI / MCP `pfkit_story`) и человеческой (`Pathfinder Story Atlas.pyw`).

---

## 1. Почему существующего `story.sqlite` недостаточно

Локальный индекс `$env:<GAME>_BLUEPRINTS/graphify-out/story/story.sqlite` (106 314 объектов / 278 155 связей в WotR; 46 314 объектов / 116 100 связей в KM) строится скриптом `story/build.py` исключительно поверх таблицы `bp.edges where rel='Blueprint'`. Проверка на реальных дампах выявила 6 системных пробелов:

1. **Полная потеря скалярных параметров узлов:** `ShowOnce`, `ShowOnceCurrentDialog`, `RequireValidCue`, `AddToHistory`, `AlignmentRequirement`, `MythicRequirement`, `AlignmentShift`, `ShowCheck`, `BlueprintCheck.Type`/`DC`/`Hidden`, `Dialog.Type` (`Common`/`Book`/`Interchapter`/`Epilogue`), `Speaker.NoSpeaker`, `BlueprintQuest.m_Group`/`m_LastChapter`.
2. **Невидимые условия без ссылки на блюпринт и потеря булевой логики:** `story.sqlite` не хранит `Operation` (`And` vs `Or`), флаг `Not`, `OrAndLogic` (в выборке 276 в WotR и 147 в KM), `CurrentDialog`, диапазоны флагов (`SpecifiedValues`/`MinValue`/`MaxValue`), целевой статус (`Playing`/`Completed`/`Failed`), а чисто скалярные условия (`PlayerAlignmentIs`, `DayTime`, `CurrentChapter`, `PcMale`, `IsUnitLevelLessThan`, `AutoKingdom`, `False`) полностью исчезают.
3. **Схлопывание ветвящихся действий `Conditional` и `RandomAction`:** по переписи дампов `Conditional` — **самое частое действие в обеих играх** (1 163 в выборке WotR, 653 в выборке KM). В `story.sqlite` ветки `IfTrue` и `IfFalse` сливаются в плоское `rel='action'` с потерей условия ветвления и стороны выполнения; скалярные действия (`GainExp`, `AlignmentShift`) и параметры (`SetObjectiveStatus.Status`, `IncrementFlagValue.Value`) пропадают.
4. **Неявный порядок и отсутствие стратегии выбора веток:** `CueSelection.Strategy` (`First` vs `Random`) не сохраняется, а приоритет внутри массивов `FirstCue.Cues`, `Continue.Cues`, `NextCue.Cues`, `Answers` зашит в строковый `path` вместо целочисленного `order_idx`.
5. **Неполный охват сюжетных типов и точек входа:** `BlueprintRomanceCounter` (KM), `BlueprintArea`/`BlueprintAreaPart`, `BlueprintKingdomEvent`, `BlueprintRandomEncounter.m_BookEvent` не входят в `topics` `story/build.py`; ссылки-условия (`DialogSeen`) не отделены от реальных точек запуска диалога (`DialogOnClick`, `CommandStartDialog`, `StartDialog`, `BlueprintAreaTransition`, `BlueprintEtude.Components[].Dialog`).
6. **Нет разделения по слотам:** в `links` не видно, относится условие к `ShowConditions` (видимость ответа), `SelectConditions` (доступность клика), `Conditions` (показ реплики/списка/диалога) или `ActivationCondition` (активация этюда), а действие — к `OnShow`, `OnStop`, `OnSelect`, `StartActions` или `FinishActions`.

---

## 2. Семантика движка по декомпилу WotR и Kingmaker

Сверено по `$env:WOTR_DECOMPILED` и `$env:KM_DECOMPILED`:

| Компонент C# | WotR (`WOTR_DECOMPILED`) | Kingmaker (`KM_DECOMPILED`) | Правило для `story_atlas` |
|---|---|---|---|
| `CueSelection.Select()` | `Strategy.First` — первый элемент `Cues[]` с `CanShow()==true`; `Strategy.Random` — равномерный выбор среди всех `CanShow()==true`. | Идентично (`Kingmaker.DialogSystem/CueSelection.cs:18-47`). В JSON поле `Strategy` часто опущено при `0` (`First`). | Хранить `order_idx` (`0..N-1`) и `strategy` (`First` по умолчанию, если поле отсутствует). |
| `ConditionsChecker.Check()` | Пустой список → `true`. `Operation.And` (0) — конъюнкция, `Operation.Or` (1) — дизъюнкция. `OrAndLogic` вкладывает `ConditionsChecker`. | Идентично (`ConditionsChecker.cs:30-69`, `OrAndLogic.cs:10-23`). При `0` поле `Operation` в KM может быть опущено. | Хранить дерево AST условий; при отсутствии `Operation` подставлять `And`, при отсутствии `Not` — `false`. |
| `BlueprintCueBase` (`Cue`, `Check`, `CueSequence`, `BookPage`) | `ShowOnce` + `ShowOnceCurrentDialog` (`LocalShownCues` vs `Player.Dialog.ShownCues`) + `Conditions.Check()`. | Идентично (`BlueprintCueBase.cs:13-52`). | Хранить `show_once`, `show_once_current_dialog` и AST слота `Conditions`. |
| `BlueprintAnswerBase` / `BlueprintAnswer` | `MythicRequirement` (`MythicsSettings`), `AlignmentRequirement`, `ShowOnce`, `ShowOnceCurrentDialog`, `ShowConditions`, `SelectConditions`, `RequireValidCue`, `AddToHistory`, `ShowCheck`, `FakeChecks`, `AlignmentShift`, `OnSelect`. | Нет `MythicRequirement`, есть `AlignmentRequirement`, `ShowOnce`, `ShowOnceCurrentDialog`, `ShowConditions`, `SelectConditions`, `RequireValidCue`, `AddToHistory`, `ShowCheck`, `AlignmentShift`, `OnSelect`. | Различать `ShowConditions` (скрыт) и `SelectConditions` (виден, но некликабелен). `RequireValidCue=true` требует хотя бы один валидный `NextCue`. |
| `BlueprintAnswersList` | `ShowOnce`, `Conditions`, `Answers[]` (может содержать вложенные `BlueprintAnswersList` и `BlueprintAnswer`). | Идентично. | Сохранять `order_idx` ответов и допускать вложенность списков. |
| `BlueprintCheck` | Наследует `BlueprintCueBase`. Поля: `Type` (`StatType`), `DC`, `Hidden`, `DCModifiers[]` (у каждого может быть `Conditions`), `m_Success`, `m_Fail`. | Наследует `BlueprintCueBase`. Поля без префикса: `Type`, `DC`, `Hidden`, `DCModifiers[]`, `Success`, `Fail`. | Оба перехода `success` и `fail` (могут вести в один узел — особенно в `BookPage`) фиксировать как `flow=1`. |
| `BlueprintBookPage` | Наследует `BlueprintCueBase`. Живёт внутри `BlueprintDialog` с `Type=Book` или `Interchapter`. Имеет `Cues[]`, `Answers[]`, `OnShow`, `Title`, `ImageLink`. | Идентично (`BlueprintBookPage.cs:10-32`), `WithBaron`. | Обрабатывать `BlueprintBookPage` как полноценный узел потока (`cue` + `answer`). |
| `BlueprintCueSequence` / `BlueprintSequenceExit` | `Cues[]` исполняются последовательно (вставки спутников), затем переход через `m_Exit` (`Exit` в KM) к `Answers[]` или `Continue`. | Идентично (`Exit` без `m_`). | Оба типа входят в граф потока (`cue`, `exit`, `answer`, `continue`). |
| `Conditional` (`ActionList`) | `ConditionsChecker` → `IfTrue` / `IfFalse` (`ActionList`), допускает произвольную вложенность. | Идентично (`Conditional.cs:10-36`). | Хранить дерево действий с явными ветками `if_true` / `if_false` и условием ветвления. |
| `BlueprintEtude` | Только WotR: `m_Parent`, `m_StartsWith`, `m_StartsOnComplete`, `m_ConflictingGroups`, `m_LinkedAreaPart`, `ActivationCondition`, `CompletionCondition`, `Components` (`EtudePlayTrigger`, `EtudeInvokeActionsDelayed`, др.). | Отсутствует (`BlueprintEtude` нет в KM; вместо них `BlueprintUnlockableFlag`, `BlueprintRomanceCounter`, `BlueprintCompanionStory`, `BlueprintKingdomEvent`). | Раздельные адаптеры `WOTR` и `KM`; единая схема без принудительных этюдов в KM. |
| Точки входа диалога | `DialogOnClick` (`BlueprintUnit`), `CommandStartDialog` (`m_Dialog`), `StartDialog` (`m_Dialogue` в `CommandAction`, `BlueprintScriptZone`, `ActionsHolder`, `BlueprintEtude`, `BlueprintAreaTransition`, `BlueprintCue`/`Answer`), `BlueprintEtude.Components[].Dialog`, `BlueprintRandomEncounter.m_BookEvent`. | `DialogOnClick` (`Dialog`), `CommandStartDialog` (`Gate` / `Cutscene`), `StartDialog` (`Dialogue` в `BlueprintArea`, `BlueprintScriptZone`, `BlueprintAreaTransition`, `BlueprintCampingEncounter`, `BlueprintUnit`, `Cutscene`, `BlueprintDialog`/`Cue`), `BlueprintKingdomEvent` (`EventAISolution`), `BlueprintComponentList`. | Вынести в отдельную таблицу `dialog_entries`, строго отделив от условий `DialogSeen`. |

### Матрица различий форматов WotR и Kingmaker

| Признак | WotR (`.jbp`) | Kingmaker (`.json`) |
|---|---|---|
| Корень данных | `raw["Data"]`, GUID в `raw["AssetId"]` | Сам документ `raw`, GUID из суффикса имени файла + сверка с `m_AssetGuid` |
| Формат `$type` | `"<32hex>, TypeName"` → брать часть после запятой | `"Namespace.TypeName, Assembly"` → брать последний сегмент до запятой |
| Формат ссылки на блюпринт | `"!bp_<32hex>"` | `"Blueprint:<32hex>:<HintName>"` |
| Префикс полей | Часто с `m_` (`m_Etude`, `m_Quest`, `m_Success`, `m_Fail`, `m_Exit`, `m_Dialog`, `m_Dialogue`, `m_Answer`, `m_Cue`, `m_Flag`, `m_Blueprint`) | Обычно без `m_` (`Quest`, `Success`, `Fail`, `Exit`, `Dialog`, `Dialogue`, `Answer`, `Cue`, `ConditionFlag`/`Flag`, `Blueprint`) |
| Локализация | `Text.m_Key`, fallback на `Text.Shared.stringkey` → поиск RU/EN в `localization.sqlite` | `"LocalizedString:<key>:<embedded>"` → поиск RU/EN в `localization.sqlite`, fallback на `<embedded>` |
| Удалённые / аномальные файлы | `Meta.ShadowDeleted: true` в `.jbp` (хранить с `deleted=1`) | Встречаются 8 файлов без GUID (`..json`) и 1 дубль GUID — фиксировать в `issues`, не теряя определения |
| Дефолтные значения | Сериализуются явно | Опускаются (`Strategy` → `First`, `Operation` → `And`, `Not` → `false`, `Type` → `Common`) |

---

## 3. Схема SQLite `story_atlas` (версия схемы `user_version = 2`)

Снимки хранятся раздельно по играм:
- `artifacts/story-atlas/WOTR.sqlite`
- `artifacts/story-atlas/KM.sqlite`

Базы собираются атомарно (временный файл + `PRAGMA integrity_check` + `os.replace`) и открываются читателями строго в режиме `?mode=ro`. Игры никогда не смешиваются в одном файле.

### Таблицы ядра (25.1.2)

```sql
PRAGMA user_version = 1;

-- Метаданные снимка, ревизия входов и полнота
CREATE TABLE meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
-- Обязательные ключи: game ('WOTR'|'KM'), format ('1'), revision (SHA-256 входов),
-- built_utc, blueprints_revision (связь с artifacts/blueprints/<GAME>.sqlite при наличии),
-- localization_present ('0'|'1'), partial ('0'|'1'), counts_json

-- Диагностика пропусков, повреждённых файлов, дублей GUID
CREATE TABLE issues (
    id       INTEGER PRIMARY KEY,
    severity TEXT NOT NULL, -- 'warning' | 'error'
    code     TEXT NOT NULL, -- 'damaged_json' | 'missing_guid' | 'ambiguous_guid' | 'broken_ref' | 'unknown_type'
    path     TEXT,
    guid     TEXT,
    detail   TEXT NOT NULL
);

-- Все сюжетные и контекстные узлы (GUID уникален в пределах ревизии; дубли KM различаются по object_id)
CREATE TABLE nodes (
    object_id   INTEGER PRIMARY KEY,
    guid        TEXT NOT NULL,              -- 32 lowercase hex (или '' при missing_guid)
    name        TEXT NOT NULL COLLATE NOCASE,
    kind        TEXT NOT NULL,              -- BlueprintDialog, BlueprintCue, BlueprintAnswer, BlueprintAnswersList,
                                            -- BlueprintCheck, BlueprintCueSequence, BlueprintSequenceExit,
                                            -- BlueprintBookPage, BlueprintBarkBanter, BlueprintQuest,
                                            -- BlueprintQuestObjective, BlueprintEtude, BlueprintUnlockableFlag,
                                            -- BlueprintRomanceCounter, BlueprintCompanionStory, BlueprintArea,
                                            -- BlueprintAreaPart, BlueprintUnit, Cutscene, CommandStartDialog,
                                            -- BlueprintKingdomEvent, BlueprintRandomEncounter, ActionsHolder, ...
    topic       TEXT NOT NULL,              -- 'dialog' | 'quest' | 'etude' | 'flag' | 'context'
    file        TEXT NOT NULL UNIQUE,       -- относительный путь внутри дампа
    deleted     INTEGER NOT NULL DEFAULT 0, -- 1 для ShadowDeleted в WotR
    parent_guid TEXT,                       -- ParentAsset (для быстрой привязки к владельцу)
    dialog_guid TEXT,                       -- вычисленный корневой BlueprintDialog (если узел принадлежит диалогу)
    act_tag     TEXT,                       -- нормализованный акт/раздел ('c0'..'c6', 'companions', 'dlc1'..'dlc6', 'epilogues', 'other')
    attrs_json  TEXT NOT NULL DEFAULT '{}'  -- нормализованные скалярные свойства узла:
                                            -- Dialog: {dialogType, turnPlayer, turnFirstSpeaker}
                                            -- Cue/BookPage: {showOnce, showOnceCurrentDialog, speakerGuid, noSpeaker, listenerGuid, alignmentShift}
                                            -- Answer: {showOnce, showOnceCurrentDialog, requireValidCue, addToHistory, alignmentReq, mythicReq, alignmentShift, showCheck}
                                            -- AnswersList: {showOnce}
                                            -- Check: {statType, dc, hidden, dcModifiersCount}
                                            -- Quest: {questGroup, questType, lastChapter}
                                            -- Etude: {linkedAreaPart, priority, synchronized}
);

-- Локализованные тексты (RU/EN + ключ) и FTS5-индекс
CREATE TABLE texts (
    object_id INTEGER NOT NULL REFERENCES nodes(object_id),
    field     TEXT NOT NULL,    -- 'Text' | 'Title' | 'Description' | 'CompletionText' | 'Name'
    loc_key   TEXT NOT NULL,
    ru        TEXT,
    en        TEXT,
    embedded  TEXT,
    PRIMARY KEY (object_id, field, loc_key)
);

CREATE VIRTUAL TABLE texts_fts USING fts5(
    object_id UNINDEXED,
    guid UNINDEXED,
    kind UNINDEXED,
    name,
    ru,
    en,
    tokenize = 'unicode61 remove_diacritics 2'
);

-- Упорядоченные переходы потока диалога (flow = 1) и структурные связи (квесты, этюды)
CREATE TABLE flow_edges (
    edge_id     INTEGER PRIMARY KEY,
    src_id      INTEGER NOT NULL REFERENCES nodes(object_id),
    dst_guid    TEXT NOT NULL,              -- целевой GUID (может отсутствовать в nodes -> status='missing')
    dst_id      INTEGER REFERENCES nodes(object_id),
    edge_kind   TEXT NOT NULL,              -- 'first' | 'answer' | 'next' | 'continue' | 'cue' | 'exit' | 'success' | 'fail'
    order_idx   INTEGER NOT NULL,           -- точный 0-based порядок в массиве
    strategy    TEXT,                       -- 'First' | 'Random' (для CueSelection) | NULL
    field_path  TEXT NOT NULL,              -- точный путь поля ($.Data.Continue.Cues[0])
    status      TEXT NOT NULL DEFAULT 'resolved' -- 'resolved' | 'missing' | 'ambiguous'
);

-- Структурная иерархия квестов, целей, этюдов и групп конфликтов
CREATE TABLE struct_edges (
    edge_id     INTEGER PRIMARY KEY,
    src_id      INTEGER NOT NULL REFERENCES nodes(object_id),
    dst_guid    TEXT NOT NULL,
    dst_id      INTEGER REFERENCES nodes(object_id),
    rel         TEXT NOT NULL,              -- 'objective' | 'next_objective' | 'addendum' | 'quest'
                                            -- | 'etude_parent' | 'starts_with' | 'starts_on_complete'
                                            -- | 'conflict_group' | 'linked_area_part' | 'speaker' | 'listener'
    order_idx   INTEGER NOT NULL DEFAULT 0,
    field_path  TEXT NOT NULL
);

-- Нормализованные AST-деревья условий по слотам
CREATE TABLE condition_trees (
    tree_id     INTEGER PRIMARY KEY,
    owner_id    INTEGER NOT NULL REFERENCES nodes(object_id),
    slot        TEXT NOT NULL,              -- 'Conditions' | 'ShowConditions' | 'SelectConditions'
                                            -- | 'ActivationCondition' | 'CompletionCondition'
                                            -- | 'DCModifier[i]' | 'Component[i].Conditions'
    operation   TEXT NOT NULL,              -- 'And' | 'Or'
    ast_json    TEXT NOT NULL,              -- рекурсивное дерево узлов (And/Or/Not/Leaf с params и known/unknown)
    formula     TEXT NOT NULL,              -- компактная человекочитаемая/агентская формула
    has_unknown INTEGER NOT NULL DEFAULT 0  -- 1 если в дереве есть хотя бы один кодовый/неподдерживаемый лист
);

-- Развёрнутые атомарные ссылки условий (для быстрого обратного поиска и витрин 25.1.3)
CREATE TABLE condition_atoms (
    atom_id     INTEGER PRIMARY KEY,
    tree_id     INTEGER NOT NULL REFERENCES condition_trees(tree_id),
    owner_id    INTEGER NOT NULL REFERENCES nodes(object_id),
    slot        TEXT NOT NULL,
    cond_type   TEXT NOT NULL,              -- 'EtudeStatus', 'FlagUnlocked', 'AnswerSelected', 'PcRace', ...
    negated     INTEGER NOT NULL DEFAULT 0, -- эффективный Not (0/1)
    target_guid TEXT,                       -- целевой GUID блюпринта (NULL для скалярных условий)
    params_json TEXT NOT NULL DEFAULT '{}', -- статус, диапазон, CurrentDialog, StatType, Alignment и т.д.
    eval_support TEXT NOT NULL,             -- 'zks' (вычисляемо по .zks) | 'runtime_only' | 'unknown'
    reactivity  TEXT                        -- NULL | 'alignment' | 'mythic' | 'skill' | 'race' | 'class'
                                            -- | 'fact_deity_bg' | 'companion' | 'item' | 'kingdom' | 'gender'
);

-- Нормализованные деревья действий (сохраняют Conditional IfTrue/IfFalse и RandomAction)
CREATE TABLE action_trees (
    tree_id     INTEGER PRIMARY KEY,
    owner_id    INTEGER NOT NULL REFERENCES nodes(object_id),
    slot        TEXT NOT NULL,              -- 'OnShow' | 'OnStop' | 'OnSelect' | 'StartActions' | 'FinishActions'
                                            -- | 'ReplaceActions' | 'Component[i].Actions'
    ast_json    TEXT NOT NULL,              -- дерево действий с Conditional(cond, if_true, if_false) и RandomAction
    summary     TEXT NOT NULL               -- компактная сводка эффектов для агента
);

-- Развёрнутые атомарные эффекты действий (для витрины blast radius / impact в 25.1.3)
CREATE TABLE action_atoms (
    atom_id     INTEGER PRIMARY KEY,
    tree_id     INTEGER NOT NULL REFERENCES action_trees(tree_id),
    owner_id    INTEGER NOT NULL REFERENCES nodes(object_id),
    slot        TEXT NOT NULL,
    action_type TEXT NOT NULL,              -- 'StartEtude', 'CompleteEtude', 'UnlockFlag', 'SetObjectiveStatus', ...
    branch_kind TEXT NOT NULL DEFAULT 'always', -- 'always' | 'if_true' | 'if_false' | 'random'
    target_guid TEXT,
    params_json TEXT NOT NULL DEFAULT '{}', -- Status, Value, UnlockIfNot, Direction, CR и т.д.
    field_path  TEXT NOT NULL
);

-- Точки входа в диалоги (отделены от условий DialogSeen)
CREATE TABLE dialog_entries (
    entry_id    INTEGER PRIMARY KEY,
    dialog_guid TEXT NOT NULL,
    source_id   INTEGER NOT NULL REFERENCES nodes(object_id),
    entry_kind  TEXT NOT NULL,              -- 'dialog_on_click' | 'command_start_dialog' | 'start_dialog_action'
                                            -- | 'etude_dialog' | 'book_event' | 'area_transition'
                                            -- | 'kingdom_event' | 'script_zone' | 'camping_encounter'
    conditional INTEGER NOT NULL DEFAULT 0, -- 1 если запуск лежит внутри Conditional/условного компонента
    field_path  TEXT NOT NULL
);
```

### Аналитические витрины (реализованы в 25.1.3, формат `user_version = 2`)

- `state_impact(impact_id, state_guid, state_kind, actor_id, actor_guid, actor_name, actor_kind, dialog_guid, act_tag, role, op_type, slot, conditional, negated, detail_json, is_epilogue)` — обратный индекс писателей (`writer`, с флагом `conditional=1` для веток `Conditional`/`RandomAction`), читателей (`reader` с эффективным `negated`), связей жизненного цикла (`lifecycle`: `starts_with`/`starts_on_complete`/`etude_parent`/`objective`) и записей групп конфликтов (`conflict_group`, при запросе `impact` соседние конфликтующие этюды вычисляются живым join по `struct_edges` без `O(N^2)` раздувания таблицы). Для `BlueprintQuest` дополнительно подтягиваются `objective_impacts` его целей.
- `reactivity_index(react_id, owner_id, owner_guid, owner_name, owner_kind, dialog_guid, act_tag, category, subtype, target_guid, target_name, dc, detail_json)` — обратный индекс механической RPG-реактивности по 10 категориям (`alignment`, `mythic` включая `PlayerIs*`/`Mythic*` этюды, `skill` включая `BlueprintCheck` и `ShowCheck`, `race`, `class`, `fact_deity_bg`, `companion` включая вставки `CueSequence`, `item`, `kingdom`, `gender`). Текстовые упоминания исключены.
- `injection_hooks(hook_id, node_id, node_guid, node_name, node_kind, dialog_guid, act_tag, hook_kind, existing_count, show_once, strategy, incoming_refs, dependent_checks, risk_level, notes)` — каталог точек врезки для модов (`answers_list`, `cue_sequence`, `cue_selection`, `etude_trigger`) с детерминированной оценкой риска (`low`/`medium`/`high`).

### Совместимость с `artifacts/blueprints/*.sqlite` и ревизия

- `story_atlas.py` **не изменяет** `artifacts/blueprints/*.sqlite`, `story.sqlite` и `src/Story`.
- Ревизия `revision` вычисляется как SHA-256 от `(game, schema_version=1, localization_fingerprint, sorted((rel_path, content_sha256)))` — по тому же принципу, что в [BLUEPRINTS.md](BLUEPRINTS.md).
- При наличии `artifacts/blueprints/<GAME>.sqlite` в `meta.blueprints_revision` записывается его ревизия для перекрёстных ссылок между браузером блюпринтов и Сюжетным Атласом.
- Любой курсор пагинации CLI и MCP `pfkit_story` жёстко привязан к `(game, revision, query_hash)`.

---

## 4. Таблица поддерживаемых условий, действий, точек входа и границ `unknown`

### 4.1 Условия (`eval_support` и категория реактивности)

| Тип условия | Игры | Ключевые поля | `eval_support` (по `.zks`) | Реактивность |
|---|---|---|---|---|
| `OrAndLogic` | WotR, KM | `ConditionsChecker` (`Operation`, `Conditions`), `Not` | `zks` (рекурсивно, 3-значная логика) | — |
| `EtudeStatus` | WotR | `m_Etude`, `Not`, `NotStarted`, `Started`, `Playing`, `CompletionInProgress`, `Completed` | `zks` | — |
| `AnotherEtudeOfGroupIsPlaying` | WotR | `m_Group`, `Not` | `zks` | — |
| `FlagUnlocked` | WotR, KM | `m_ConditionFlag` / `ConditionFlag`, `Not`, `SpecifiedValues`, `ExceptSpecifiedValues` | `zks` | — |
| `FlagInRange` / `FlagValue` | WotR, KM | `m_Flag` / `Flag`, `Not`, `MinValue`, `MaxValue` | `zks` | — |
| `QuestStatus` | WotR, KM | `m_Quest` / `Quest`, `Not`, `State` (`Started`/`Completed`/`Failed`) | `zks` | — |
| `ObjectiveStatus` | WotR, KM | `m_QuestObjective` / `QuestObjective`, `Not`, `State` | `zks` | — |
| `AnswerSelected` | WotR, KM | `m_Answer` / `Answer`, `Not`, `CurrentDialog` | `zks` при `CurrentDialog=false`; `unknown` при `CurrentDialog=true` | — |
| `CueSeen` | WotR, KM | `m_Cue` / `Cue`, `Not`, `CurrentDialog` | `zks` при `CurrentDialog=false`; `unknown` при `CurrentDialog=true` | — |
| `DialogSeen` | WotR, KM | `m_Dialog` / `Dialog`, `Not` | `zks` | — |
| `AnswerListShown` | WotR, KM | `m_AnswersList` / `AnswersList`, `Not`, `CurrentDialog` | `zks` при `CurrentDialog=false`; `unknown` при `CurrentDialog=true` | — |
| `CheckPassed` / `CheckFailed` | WotR, KM | `m_Check` / `Check`, `Not` | `zks` (по `m_Dialog.PassedChecks`/`FailedChecks` при наличии, иначе `unknown`) | `skill` |
| `CurrentAreaIs` / `AreaVisited` | WotR, KM | `m_Area` / `Area`, `Not` | `zks` | — |
| `CurrentChapter` / `IsCampaign` | WotR, KM | `Chapter` / `m_Campaign`, `Not` | `zks` | — |
| `BlueprintAnswer.AlignmentRequirement` | WotR, KM | скалярное поле `AlignmentRequirement` | `runtime_only` (`unknown` в `.zks` до разбора `party.json`) | `alignment` |
| `BlueprintAnswer.MythicRequirement` | WotR | скалярное поле `MythicRequirement` | `runtime_only` (`unknown` в `.zks`, пока не выведена связь с мифическим этюдом) | `mythic` |
| `PlayerAlignmentIs` | WotR, KM | `Alignment`, `Not` | `runtime_only` (`unknown`) | `alignment` |
| `PcRace` | WotR, KM | `Race`, `Not` | `runtime_only` (`unknown`) | `race` |
| `PcMale` | KM | `Not` | `runtime_only` (`unknown`) | `gender` |
| `UnitClass` / `PlayerSignificantClassIs` / `PlayerTopClassIs` | WotR, KM | `m_Class`, `MinLevel`, `Unit` | `runtime_only` (`unknown`) | `class` |
| `HasFact` / `HasBuff` | WotR, KM | `m_Fact` / `m_Buff`, `Unit` (проверяет божество, предысторию, черты, особенности) | `runtime_only` (`unknown`) | `fact_deity_bg` |
| `CompanionInParty` / `CompanionIsDead` | WotR, KM | `m_companion` / `companion`, `MatchWhenActive`, `MatchWhenDetached`, `MatchWhenRemote` | `runtime_only` (`unknown` в чистом `player.json`) | `companion` |
| `ItemsEnough` / `ItemBlueprint` | WotR, KM | `m_ItemToCheck`, `Quantity` | `runtime_only` (`unknown`) | `item` |
| `KingdomStatCheck` / `KingdomLeaderIs` / `KingdomEventIsActive` / `KingdomBuffIsActive` / `KingdomRegionIsConquered` | KM, WotR | параметры королевства/крестового похода | `runtime_only` (`unknown`) | `kingdom` |
| `UnitInScriptZone`, `IsLootEmpty`, `DayTime`, `UnitIsDead`, `LessThan`/`GreaterThan` с произвольным `IntEvaluator`, `False`, кодовые/модовые условия | WotR, KM | сохраняются в `ast_json` как сырой лист с `eval_support='unknown'` | `unknown` | — |

**Правило трёхзначной логики (`25.2.3` и `25.3.4`):**
- `AND(false, unknown) = false`, `AND(true, unknown) = unknown`
- `OR(true, unknown) = true`, `OR(false, unknown) = unknown`
- `NOT(unknown) = unknown`
- Неизвестное условие **никогда** не засчитывается как выполненное и всегда сопровождается `unknownReason`.

### 4.2 Действия (извлекаемые эффекты и контейнеры)

| Категория | Типы действий (WotR / KM) | Извлекаемые поля |
|---|---|---|
| Контейнеры ветвления | `Conditional` (`ConditionsChecker`, `IfTrue`, `IfFalse`), `RandomAction` (`Actions[]`), `RunActionHolder` (`Holder`) | Сохраняют полную вложенность и `branch_kind` (`always`/`if_true`/`if_false`/`random`) |
| Этюды (WotR) | `StartEtude`, `CompleteEtude`, `UnstartEtude` | `Etude` (GUID), `Evaluate` (если `true` → цель динамическая, `unknown`) |
| Флаги и романы | `UnlockFlag`, `LockFlag`, `IncrementFlagValue`, `RomanceIncrease`, `RomanceSetMinimum`, `RomanceSetMaximum`, `RomanceLock`, `UnlockCompanionStory` | целевой GUID, `Value`, `UnlockIfNot` |
| Квесты и цели | `GiveObjective`, `SetObjectiveStatus`, `CompleteQuest` | целевой GUID, `Status` (`Complete`/`Fail`/`None`) |
| Запуск диалогов и катсцен | `StartDialog`, `PlayCutscene`, `StopCutscene`, `StartCombat` | целевой GUID (`m_Dialogue`/`Dialogue`, `Cutscene`), динамический `DialogEvaluator` помечается `unknown` |
| Спутники и партия | `Recruit`, `Unrecruit`, `SwitchFaction`, `SwitchToEnemy`, `TeleportParty`, `UnlockLocation` | `Recruited[].m_CompanionBlueprint`, `AddToParty`, целевая локация/область |
| Предметы и награды | `AddItemToPlayer`/`RemoveItemFromPlayer` (WotR), `ItemGive`/`ItemRemove` (KM), `GainExp`, `AlignmentShift` (поле узла) | GUID предмета, количество, `CR`/`Encounter`, `Direction`/`Value` |
| События королевства (KM) | `KingdomActionStartEvent`, `KingdomActionResolveEvent`, `KingdomActionRemoveEvent`, `KingdomActionModifyStats` | GUID события, исход, статы |
| Сценовые/аудиовизуальные | `HideUnit`, `HideMapObject`, `Spawn`, `AttachBuff`/`DetachBuff`, `ShowBark`, музыка/FX | Сохраняются в `action_trees`/`action_atoms` для полноты, но не засоряют режим `skeleton` |

### 4.3 Границы `unknown` (что нельзя доказать статически по дампу)

1. **Динамические `Evaluator`-ссылки:** `DialogEvaluator`, `EtudeEvaluator`, `UnitFromSpawner` (`SceneAssetGuid` + `_entity_id` живут в Unity-сценах, не в `.jbp`), вычисляемые `IntEvaluator` в `LessThan`/`GreaterThan`.
2. **Внутридиалоговая история (`CurrentDialog=true`):** `AnswerSelected`, `CueSeen`, `AnswerListShown` и `ShowOnceCurrentDialog` не хранятся в `.zks` вне активного диалога.
3. **Кодовые и модовые изменения в памяти:** C#-подписчики событий, отложенные триггеры (`EtudeInvokeActionsDelayed`), динамические Harmony/OMM-патчи, добавляющие ответы и условия в рантайме.
4. **Фактическая достижимость сцены:** наличие ребра `flow_edges` или записи `dialog_entries` показывает структурную связь в данных, но не гарантирует физическую достижимость локации/NPC в конкретном прохождении.

---

## 5. Проверенные контрольные сцены (WotR и Kingmaker)

Все GUID, пути, формулы условий, приоритеты и точки входа ниже сверены напрямую с локальными дампами `$env:WOTR_BLUEPRINTS` и `$env:KM_BLUEPRINTS`.

### 5.1 WotR · Сцена 1: `MeetCamelia` (петля, приоритет `Continue`, скалярный `GainExp`, `Recruit` в `OnStop`)

- **Диалог:** `MeetCamelia` (`e92a8b79aa9c02f4d9641eb9ef22495d`, `blueprints/World/Dialogs/c0/CavesUnderKenabres/MeetCamelia/MeetCamelia.jbp`), `Type: Common`, `FirstCue.Strategy: First`.
- **Точка входа:** `CommandStartDialog` (`43aaf539b18898c4ba781f5dab138e24`, `$.Data.m_Dialog`).
- **Ключевые узлы и что терял `story.sqlite`:**
  - `AnswersList_0009` (`1ca6cf08fceeac141a0df689cecc784a`): 5 упорядоченных ответов (`order_idx 0..4`), включая `Answer_0020` (`ff96f56ed6e58e143a269269c115e9bb`, вопрос о найме, петля назад в `AnswersList_0009`) и `Answer_0022` (`691061ff298ee00459d486d5784d3d7f`, выход из цикла).
  - `Cue_0023` (`6c60c319a85446f4dbfe60aeffb65080`): `Continue.Strategy = First`, `order_idx=0` → `Cue_0024` (`31565eead6f5d5545b922930b5c1d0cc`), `order_idx=1` → `Cue_0026` (`561ba3fede3103a4f8230807ae3cbf0c`).
  - `Cue_0024`: `Conditions = AND(NOT AnswerSelected(Answer_0020, CurrentDialog=false))` — в `story.sqlite` флаг `Not=true` и `CurrentDialog=false` были потеряны.
  - `Cue_0026` (спикер `AneviaTirabade` `ea562adea1736874c9c5616d140fe773`): `OnShow` содержит скалярный `GainExp(QuestNormal, CR=1)` (невидим в `story.sqlite`), `OnStop` содержит `Recruit(Camelia_Companion` `397b090721c41044ea3220445300e1b8`, `NPCUnit = UnitFromSpawner`).

### 5.2 WotR · Сцена 2: `Dialogue_Arueshalae_Main / Answer_0218` (вложенный AST `AND`/`OR`/`NOT`, этюды и `unknown`)

- **Диалог:** `Dialogue_Arueshalae_Main` (`a718e45e4ea8f8a45acde516d72b6584`, `blueprints/World/Dialogs/Companions/CompanionDialogues/Arueshalae/Dialogue_Arueshalae_Main.jbp`).
- **Целевой узел:** `Answer_0218` (`668da1b9a4aa62d40841b44ddc78c8fc`) внутри `AnswersList_0003` (`03ebad9587cbea0438d901a0f8df44f1`, `order_idx=34`).
- **Формула `ShowConditions` (полное AST):**
  `AND(EtudeStatus(PlayerIsAeon=Playing), NOT QuestStatus(ArueshalaeQ3_WhatYouDreamOf_Quest=Completed), OR(AnswerSelected(Answer_0293, CurrentDialog=false), AnswerSelected(Answer_0100_ArushaAeon, CurrentDialog=false)))`.
- **Формула `Dialogue_Arueshalae_Main.Conditions`:**
  `AND(NOT OR(EtudeStatus(ArueshalaeCapitalInJailPosition_RomanceBark=Playing), EtudeStatus(ArueshalaeNexus_RomanceBark=Playing)), NOT FlagUnlocked(ArueshalaeRomance_BarksAfterSex_flag))`.
- **Поток и границы:** `NextCue.Strategy = First` с 3 ветками (`order_idx 0..2`); `PlayerIsAeon.ActivationCondition` содержит `UnitClass` (`eval_support='unknown'`, `reactivity='class'`), а `ArueshalaeInParty` — `CompanionInParty` (`unknown`).

### 5.3 WotR · Сцена 3: `DLC1Travel_BookEvent` (книжный эпизод `Type=Book`, `BlueprintBookPage`, `BlueprintCheck`, условный запуск)

- **Диалог:** `DLC1Travel_BookEvent` (`f377175fe85d4a9da2aaa516d039b5a1`, `blueprints/World/Dialogs/DLC1_Megaepic/DLC1Travel_bookevent/DLC1Travel_BookEvent.jbp`), `Type: Book`.
- **Точки входа:** `BlueprintAreaTransition` (например, `DLC1_ShamiraAmbush_BETransition` `d4f22a0640e74e028efad0f90916fecc`), где `StartDialog` лежит внутри вложенного `Conditional` (`IfFalse` / `IfTrue`, `conditional=1`).
- **Узлы:** `BookPage_0001` (`ee4a767d74dc40569387a07cc5677902`, 12 `Cues[]` + 12 `Answers[]`) → `Answer_0012` (`0a4578bdd2a841d89c1593010e5cdb1e`, `ShowOnce=true`, `ShowConditions = AND(NOT CueSeen(f68a06efb9a644a0b71509b21f9ca2c4, CurrentDialog=false))`) → `Check_0013` (`15ccdd29490f421dab0885b02ee25b45`, `SkillPerception`, `DC=46`, `Hidden=false`), где и `m_Success`, и `m_Fail` возвращаются в `BookPage_0001` (типовой цикл книжных эпизодов, где реплики страницы затем проверяют `CheckPassed`/`CheckFailed`).

### 5.4 Kingmaker · Сцена 4: `OlegSvetlana_AfterBattleDialog` (`DialogOnClick`, `AlignmentShift`, `Conditional` с `FlagUnlocked`)

- **Диалог:** `OlegSvetlana_AfterBattleDialog` (`0b5dd89c4d0b7e143bcbb64986f036be`, `Kingmaker.DialogSystem.Blueprints.BlueprintDialog/OlegSvetlana_AfterBattleDialog.0b5dd89c4d0b7e143bcbb64986f036be.json`). `Type` и `FirstCue.Strategy` опущены в JSON → нормализуются в `Common` и `First`.
- **Точки входа (`dialog_on_click`):** два юнита — `OTP_Oleg_FirstVisit` (`67db4b8bacc69e643880f0a4ed6dff6f`, `$.Components[0].Dialog`) и `OTP_Svetlana_FirstVisit` (`29bdff9351b9c634d94dfc9760b7db04`, `$.Components[1].Dialog`).
- **Реактивность и условные действия (невидимые/схлопнутые в `story.sqlite`):**
  - `Answer_0016` (`06bd66947d7368a408f67e36492334b2`): `AlignmentShift = LawfulEvil +1`; `Answer_0066` (`6b9bdb893c8a5414fa7eea29ba2b414b`): `AlignmentShift = ChaoticNeutral +1`.
  - `Cue_0017` (`ef283e6214d78e844b00e9a83336d6ec`).`OnShow` содержит `Conditional` (`Comment: "Traps reset"`): проверяет `FlagUnlocked(TrapsAmbush` `dc78dbc5b48fa874da5ac9680c259d92`, `SpecifiedValues=[1])` с отдельными ветками `IfTrue` и `IfFalse`.

### 5.5 Kingmaker · Сцена 5: `BookEvent_Boasting` (`Gate / CommandStartDialog`, `BlueprintBookPage`, `BlueprintCheck` без префикса `m_`)

- **Диалог:** `BookEvent_Boasting` (`3cfa3691817038d42b9663d9b439a59a`, `Kingmaker.DialogSystem.Blueprints.BlueprintDialog/BookEvent_Boasting.3cfa3691817038d42b9663d9b439a59a.json`), `Type: Book`.
- **Точка входа (`command_start_dialog`):** `Gate` (`6e8ae61553087ed4a8fa9c5402396add`, `$.m_Tracks[0].m_Commands[0].Dialog`).
- **Поток:** `FirstCue[0]` → `BookPage_0001` (`1e041d2f7be0c504db2e09a6693c7a02`, `Cue_0002` + 4 `Answers[]`) → `Answer_0004` (`d5ddc345110d41e4cade259ad8edb645`) → `Check_0005` (`d2d89a16cca309747b86774cee9fe0bf`, `CheckDiplomacy`, `DC=40`, `Success`/`Fail` → `BookPage_0010` `6c5cdbb6e502e034fa5c7e34a53d2158`).

---

## 6. Синтетические фикстуры для автотестов

Обезличенный набор фикстур для офлайн-проверок сборщика, витрин, CLI, MCP и браузера (задачи `25.1.2`–`25.4.1`) расположен в [checks/fixtures/story_atlas.json](../checks/fixtures/story_atlas.json). Он покрывает обе игры (`WOTR` и `KM`), вложенный `OrAndLogic`, `Not=true`, `Conditional` (`IfTrue`/`IfFalse`), `BlueprintCheck` с `DCModifiers`, `BlueprintCueSequence`/`BlueprintSequenceExit`, `BlueprintBookPage`, `m_ConflictingGroups`, `Meta.ShadowDeleted`, `DialogOnClick`/`CommandStartDialog`, опущенные дефолты KM, дубль GUID и повреждённый JSON.

---

## 7. Сборка и проверка снимков (`25.1.2`)

Сборщик [src/Metadata/story_atlas.py](../src/Metadata/story_atlas.py) и офлайн-тесты [checks/StoryAtlasIndexTests.py](../checks/StoryAtlasIndexTests.py) работают под Windows с Python 3.13 без запуска игр.

```powershell
# Сборка отдельных снимков WotR и Kingmaker в artifacts/story-atlas/
py -3.13 -B src/Metadata/story_atlas.py WOTR build
py -3.13 -B src/Metadata/story_atlas.py KM build

# Быстрое чтение метаданных (без обхода дампа) и полная сверка SHA-256
py -3.13 -B src/Metadata/story_atlas.py WOTR status
py -3.13 -B src/Metadata/story_atlas.py WOTR verify
py -3.13 -B src/Metadata/story_atlas.py KM verify

# Офлайн-тесты на синтетических фикстурах (индекс, витрины 25.1.3, 8 CLI-команд 25.2.1 и оценка .zks 25.2.3)
py -3.13 -B checks/StoryAtlasIndexTests.py
py -3.13 -B checks/StoryAtlasCliTests.py
py -3.13 -B checks/StoryAtlasSaveTests.py

# Агентские CLI-запросы (формат 2, 25.2.1 + 25.2.3)
py -3.13 -B src/Metadata/story_atlas.py WOTR catalog --kind dialog --reactivity mythic --limit 10
py -3.13 -B src/Metadata/story_atlas.py WOTR dialog MeetCamelia --detail skeleton --limit 60
py -3.13 -B src/Metadata/story_atlas.py WOTR dialog Dialogue_Arueshalae_Main --root-node 03ebad9587cbea0438d901a0f8df44f1 --depth 2 --save-id <64-hex>
py -3.13 -B src/Metadata/story_atlas.py WOTR quest ArueshalaeQ3_WhatYouDreamOf_Quest --detail standard --lang ru --save-id <64-hex>
py -3.13 -B src/Metadata/story_atlas.py WOTR check-conflicts AneviaAndIrabeth_Position Coronation_AneviaPosition --save-id <64-hex>
py -3.13 -B src/Metadata/story_atlas.py WOTR search "Камелия" --kind Cue --limit 10
py -3.13 -B src/Metadata/story_atlas.py WOTR impact ArueshalaeQ3_WhatYouDreamOf_Quest --limit 10
py -3.13 -B src/Metadata/story_atlas.py WOTR reactivity --category mythic --subtype PlayerIsAeon --limit 10
py -3.13 -B src/Metadata/story_atlas.py WOTR hooks --dialog MeetCamelia --limit 20
py -3.13 -B src/Metadata/story_atlas.py WOTR export-md MeetCamelia --lang ru --raw
```

### Коды выхода, пагинация и оценка `.zks` (`25.2.1` + `25.2.3`)

- Все 8 read-only команд (`catalog`, `dialog`, `quest`, `search`, `impact`, `reactivity`, `hooks`, `export-md`) реализованы в [src/Metadata/story_atlas_query.py](../src/Metadata/story_atlas_query.py), оценка `.zks` и `check-conflicts` — в [src/Metadata/story_atlas_save.py](../src/Metadata/story_atlas_save.py), общий вход — [src/Metadata/story_atlas.py](../src/Metadata/story_atlas.py).
- Уровни детализации графа `dialog` / `quest`: `skeleton` (структура, короткие алиасы `D1`/`C1`/`A1`/`AL1`/`CHK1`, формулы условий и сводка действий без текстов — на `MeetCamelia` в 6,3× компактнее сырых `.jbp`), `standard` (сниппеты RU/EN до 140 символов и спикеры), `full` (полные тексты, AST условий/действий, атрибуты и пути файлов).
- Опциональный `--save-id <64-hex>` (строго внутри `artifacts/saves` для WotR и `artifacts/kingmaker/saves` для KM, проверка SHA-256 и запрет symlink/junction) добавляет `saveState` к узлам диалога (`available`, `seen` для исчерпанных `ShowOnce`, `blocked` + `blockedBy`, `unselectable` + `unselectableBy`, `unknown` + `unknownReasons`) и `saveStatus` к квесту, целям и состояниям. Повторяемые ответы (`ShowOnce=false`), уже выбираемые ранее, сохраняют `status="available"` и `seen=true`.
- Команда `check-conflicts` проверяет переданный список этюдов (`1..32`) на парные конфликты по `m_ConflictingGroups` и на конфликты с активными этюдами выбранного сохранения (`activeSaveConflicts`).
- Курсор `--cursor` привязан к `(game, revision, action, params)`; при расхождении выдаются коды выхода: `0` (успех), `1` (неверные аргументы), `2` (`not_found`), `3` (`index_unavailable` / несовместимый формат), `4` (`stale_revision`), `5` (`stale or invalid cursor`), `6` (`path_violation`), `7` (`invalid_save`).

- Сборка выполняется во временный файл с отдельной блокировкой записи (`<GAME>.lock`), проверкой `PRAGMA main.integrity_check`, повторной сверкой SHA-256 входов и атомарной заменой `os.replace`.
- При прерывании (`Ctrl+C`) или изменении дампа во время сборки предыдущий опубликованный снимок сохраняется без изменений.
- Состояния `status`/`verify`: `current`, `stale`, `unchecked`, `incompatible`, `missing`.


---

## 8. Локальный веб-Атлас для человека (`25.3.1`)

- **Запуск:** двойной щелчок по `Pathfinder Story Atlas.pyw` в Windows (без окна консоли) или из терминала `py -3.13 -B src/Metadata/story_viewer.py` (`--no-open` для запуска без автооткрытия браузера).
- **Безопасность и офлайн-режим:** [src/Metadata/story_viewer.py](../src/Metadata/story_viewer.py) слушает только `127.0.0.1` на случайном порту с одноразовым токеном маршрута, проверяет `Host` и `Origin`, раздаёт статику из `src/Metadata/story_atlas_ui/` (`index.html`, `app.css`, `app.js`) по строгому белому списку с CSP `default-src 'none'; connect-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; frame-ancestors 'none'` без внешних CDN и inline-стилей, и автоматически завершается после закрытия вкладки (`leave` → 4 с, `ping` → 90 с) или кнопки «Завершить» (`quit`).
- **Возможности (`25.3.1`):**
  - Переключение игр `WOTR` / `KM` с понятной подсказкой и командой сборки при отсутствии одного из снимков.
  - `RU` / `EN` переключает интерфейс и тексты игры. Выбор языка общий с Blueprints и редакторами. При каждом запуске тема тёмная. В настройках можно включить светлую тему на текущий сеанс и выбрать акцент (`green`, `gold`, `purple`). В cookie остаётся акцент `pfkit_accent`. Горячие клавиши `/` (поиск), `Esc` (сброс), `Alt+←` / `Alt+→` (история).
  - Левая панель: дерево актов/глав → `Квесты`, `Книжные`, `Диалоги`, `Этюды` (для Kingmaker квесты сгруппированы по `questGroup`) и быстрый полнотекстовый поиск с фильтром типов и пагинацией.
  - Интерактивная SVG-макрокарта квеста (4 колонки: `Источники и диалоги` → `Квест и цели` → `Этюды и флаги` → `Дальше и эпилоги`), упорядоченный список целей и дополнений, предпросмотр диалога и карточка влияния `Impact` с переходами.
- **Проверка:** `py -3.13 -B checks/StoryAtlasWebTests.py -v`.
- **Интерактивный граф диалога (`25.3.2`):** модуль [src/Metadata/story_atlas_ui/graph.js](../src/Metadata/story_atlas_ui/graph.js) поверх `action="dialog_graph"` строит LR-граф ветвления (до 1000 узлов) с гарантией `0` перекрытий, отдельными карточками для `Dialog`, `Cue`, `BookPage`, `AnswersList`, `Answer`, `Check`, `CueSequence`, `SequenceExit`, дугами обратных петель (`↺ петля`), подписями `#0/#1 First/Random` и `✓ Успех`/`✕ Провал`, зумом/панорамированием, миникартой, подсветкой всех путей от корня, автосворачиванием глубоких веток (`> 70` узлов) с режимом «Фокус на поддереве», поиском по холсту (`F3`/`Shift+F3`) и режимом «Линейный скрипт».
- **Инспектор условий, последствий, реактивности и точек врезки (`25.3.3`):** модуль [src/Metadata/story_atlas_ui/inspector.js](../src/Metadata/story_atlas_ui/inspector.js) добавляет правую 3-вкладочную панель («Узел и условия» с визуальным деревом `AND`/`OR`/`NOT`, явным `? unknown` и ТЗ-сниппетом точки врезки; «Последствия» с деревом `Conditional`/`RandomAction` и встроенным `Impact` с конфликтами и эпилогами; «Сырой JSON» с read-only чтением исходного `.jbp`/`.json`), подсветку реактивности и точек врезки прямо на графе, а также обзорный экран «Реактивность RPG» по актам и 10 категориям.
- **Наложение сохранений `.zks` и сравнение веток (`25.3.4`):** браузерный парсер [src/Metadata/save.js](../src/Metadata/save.js) и модуль [src/Metadata/story_atlas_ui/save_overlay.js](../src/Metadata/story_atlas_ui/save_overlay.js) разбирают до 2 файлов `.zks` локально в памяти вкладки (без отправки на сервер и без изменения файлов), раскрашивают узлы графа диалога и макро-карты квеста (`available`, `seen`, `blocked`, `unselectable`, `unknown`), подсвечивают каждый лист `AND`/`OR`/`NOT` в инспекторе, показывают diff-бейджи (`+ открылось`, `− закрылось`, `✓ пройдено`) и сводку отличий `A → B`.


---

## 9. Сквозная приёмка, замеры и ограничения (`25.4.1`)

### Результаты замеров (26.12.2026)

| Метрика | Wrath of the Righteous (`WOTR`) | Kingmaker (`KM`) |
|---|---|---|
| Ревизия снимка (`format=2`) | `e45d1359…` | `28c258ec…` |
| Размер SQLite (`artifacts/story-atlas/`) | `279,5 МБ` (`293 113 856` Б) | `130,4 МБ` (`136 732 672` Б) |
| Узлов / ошибок индексации | `133 137` / `0` | `54 317` / `0` |
| Полная сборка (из `25.1.3`) | `~146,5 с` | `~47,5 с` |
| `status` / `catalog` (среднее) | `0,9 мс` / `7,0 мс` | `0,9 мс` / `3,2 мс` |
| `dialog` (хаб, страница) / `dialog_graph` (весь граф) | `33,6 мс` / `60,1 мс` | `8,0 мс` / `16,7 мс` |
| `quest` / `quest_map` (веб-макрокарта) | `48,8 мс` / `59,0 мс` | `17,1 мс` / `42,6 мс` |
| `impact` / `reactivity` / `hooks` | `49,6 мс` / `3,0 мс` / `10,3 мс` | `24,9 мс` / `2,5 мс` / `2,6 мс` |
| `search` (FTS5 RU/EN) | `244,1 мс` | `88,9 мс` |
| Пиковая память процесса запросов | `33,8 МБ` | `33,8 МБ` |

### Команды повторения полной приёмки

```powershell
# 1. Модульные и серверные тесты
py -3.13 -B checks/StoryAtlasIndexTests.py -v
py -3.13 -B checks/StoryAtlasCliTests.py -v
py -3.13 -B checks/StoryAtlasSaveTests.py -v
py -3.13 -B checks/StoryAtlasWebTests.py -v

# 2. MCP и сквозная сверка сырого дампа ↔ CLI ↔ MCP ↔ Web (задать $env:PFKIT_MCP_DLL при занятой Release DLL)
dotnet src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll test
py -3.13 -B checks/StoryAtlasMcpTests.py
py -3.13 -B checks/StoryAtlasAcceptance.py
py -3.13 -B checks/StoryAtlasBenchmark.py

# 3. Автоматическая проверка веб-Атласа в Chrome через Playwright (снимки в artifacts/story-atlas/viewer/)
node checks/StoryAtlasViewerTests.cjs
```

### Ограничения

1. **Только статический дамп (`sourceNote: "static_dump_only"`):** версия дампа не доказывает версию установленной игры и не отражает динамические Harmony/OMM-патчи, меняющие диалоги в памяти. Эта пометка возвращается во всех ответах CLI/MCP `pfkit_story` и отображается в шапке веб-Атласа (`стат. дамп`).
2. **Границы `.zks`-оценки:** проверки внутри текущего диалога (`CurrentDialog=true`, `ShowOnceCurrentDialog`), кодовые и runtime-only условия (`UnitClass`, `CompanionInParty`, `HasFact`, `MythicRequirement`, `AlignmentRequirement`) всегда сохраняют статус `unknown` (`?`) и никогда не подменяются ложным `true`/`false`.
3. **Изоляция артефактов:** локальные базы `artifacts/story-atlas/*.sqlite`, JSON-отчёты и скриншоты `artifacts/story-atlas/viewer/` исключены из Git через `.gitignore`.

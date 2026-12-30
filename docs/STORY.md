[Главная](../README.md) · [Этап 05](../stages/05-story.md) · [05.1.1](../tasks/05.1.1.md) · [05.1.2](../tasks/05.1.2.md) · [05.1.3](../tasks/05.1.3.md) · [05.2.1](../tasks/05.2.1.md) · [05.2.2](../tasks/05.2.2.md) · [05.2.3](../tasks/05.2.3.md)

# Генератор сюжетных сохранений · Полный контур (05.1–05.2)

Модуль `src/Story` (`PathfinderStory`, .NET 8) анализирует дамп `$env:WOTR_BLUEPRINTS`, сопоставляет условия с фактическими данными `.zks` (`header.json` + `player.json`) по семантике `$env:WOTR_DECOMPILED`, проверяет сюжетные рецепты и сравнивает значимые поля сохранений. Живое выполнение выборов и парная генерация копий в WotR выполняются через `StoryProbe` (`src/Bridge/StoryProbe.cs`, флаг `-pfstory`) и оркестратор `checks/StoryRun.ps1`.

## Воспроизведение проверок · PowerShell 7

```powershell
dotnet build PathfinderToolkit.slnx -c Release
dotnet src/Story/bin/Release/net8.0-windows/PathfinderStory.dll test
./checks/StoryTests.ps1
# Живая приёмка 05.2.1–05.2.3 в WotR (укажите SHA256 проверенной ручной копии из artifacts/saves):
./checks/StoryRun.ps1 -SaveId $saveId
```

---

## Проверка результата

В `$saveId` передай SHA256 ручной копии с активным романом Арушалай. Для проверки перед запуском указывай `validate` одновременно с `--saves` и `--game-version`. Без этих параметров пропускается соответствующая проверка файла или версии. Подбор базы требует GUID кампании. Автосохранения и неполные архивы исключаются.

`compare` возвращает код 0 при совпадении сюжетных полей, 1 при различиях и 2 при ошибке. Различия квестов и целей отдельно перечислены в `questAndObjectiveDiffs`. Не указывай входной файл в качестве `--out` или `--cache`.

[StoryRun](../checks/StoryRun.ps1) проверяет три пары через [StoryComparison](../checks/StoryComparison.ps1). Сначала сверяет базу с положительной веткой, затем положительную с отрицательной, затем две независимые отрицательные копии. Для этой сцены квесты и цели должны оставаться одинаковыми во всех трёх парах. Ветки должны различаться, повтор должен совпадать по всем сравниваемым полям. Отчёты сравнения лежат в папке прогона `artifacts/story/live-<id>`. При отказе проверь последний отчёт до повторного запуска.

## 05.1.1 · Карта реальной ветки компаньона (`Arueshalae / Answer_0218`)

Выбранная сцена: реплика Эона в основном диалоге Арушалай до завершения её 3-го личного квеста (`MainCampaign`, GUID `fd2e11ebb8a14d6599450fc27f03486a`).

### Цепочка родительских узлов (от ответа до диалога)

| Уровень | Тип | Имя | GUID | Путь в `$env:WOTR_BLUEPRINTS` |
|---|---|---|---|---|
| 1 | `BlueprintAnswer` | `Answer_0218` | `668da1b9a4aa62d40841b44ddc78c8fc` | `blueprints/World/Dialogs/Companions/CompanionDialogues/Arueshalae/Answer_0218.jbp` |
| 2 | `BlueprintAnswersList` | `AnswersList_0003` | `03ebad9587cbea0438d901a0f8df44f1` | `blueprints/World/Dialogs/Companions/CompanionDialogues/Arueshalae/AnswersList_0003.jbp` |
| 3 | `BlueprintCue` (`ShowOnce=true`) | `Cue_0004` | `e82df4a20d21613489f13faacc018058` | `blueprints/World/Dialogs/Companions/CompanionDialogues/Arueshalae/Cue_0004.jbp` |
| 4 | `BlueprintDialog` | `Dialogue_Arueshalae_Main` | `a718e45e4ea8f8a45acde516d72b6584` | `blueprints/World/Dialogs/Companions/CompanionDialogues/Arueshalae/Dialogue_Arueshalae_Main.jbp` |

### Обязательные условия (`And`), отрицания и альтернативы (`Or`)

| Группа | Узел-источник | Условие | `Not` | Цель (GUID) | Путь к данным |
|---|---|---|---|---|---|
| Обязательное | `Answer_0218.ShowConditions` | `EtudeStatus` (`Playing`) | `false` | `PlayerIsAeon` (`3a040afde22f4b742a2f607354ab17e7`) | `blueprints/World/Etudes/Common/WrathOfTheRighteous/MythicAeon/PlayerIsAeon.jbp` |
| Обязательное | `Answer_0218.ShowConditions` | `QuestStatus` (`Completed`) | **`true`** | `ArueshalaeQ3_WhatYouDreamOf_Quest` (`a836a86056d777b418cf421aebbc6030`) | `blueprints/World/Quests/Companions/Arueshalae/Q3_WhatYouDreamOf/ArueshalaeQ3_WhatYouDreamOf_Quest.jbp` |
| Обязательное (`NOT (Or)`) | `Dialogue_Arueshalae_Main.Conditions` | `EtudeStatus` (`Playing`) двух барков романа | **`true`** | `ArueshalaeCapitalInJailPosition_RomanceBark` (`d2718d286d0ee1e43835ef7abe66823f`) ∨ `ArueshalaeNexus_RomanceBark` (`d731152b6ea020d4cbddfe70ce2261f5`) | `.../ArueshalaeInParty/ArueshalaeCapitalInJailPosition_RomanceBark.jbp`, `.../ArueshalaeNexus_RomanceBark.jbp` |
| Обязательное | `Dialogue_Arueshalae_Main.Conditions` | `FlagUnlocked` | **`true`** | `ArueshalaeRomance_BarksAfterSex_flag` (`9dac70e5ac8de9f4f923d5ac73fb5ca7`) | `.../ArueshalaeRomance/ArueshalaeRomance_BarksAfterSex_flag.jbp` |
| Альтернативы (`Or`) | `Answer_0218.ShowConditions` | `AnswerSelected` (`CurrentDialog=false`) | `false` | `Answer_0293` (`af13fd266b4060b4ca7ddacc4559f9e6`) **ИЛИ** `Answer_0100_ArushaAeon` (`bb3fd5290709c814182da326b29aa5c2`) | `.../Arueshalae/Answer_0293.jbp` или `.../c3/ArueshalaeRedoubt/Fortress_Arusha_Start/Answer_0100_ArushaAeon.jbp` |

### Связанные этюды, локации, триггеры и неизвестные условия

- **Цепочки этюдов (DAG без циклов):**
  - `PlayerIsAeon` → `MythicAeon` (`c96c9112fa1b61d428c8cc8f57dfa439`) → `WrathOfTheRighteous` (`f0e6f6b732c40284ab3c103cad2455cc`).
  - `ArueshalaeCapitalInJailPosition_RomanceBark` (`m_LinkedAreaPart`: `DrezenCapital_Prison` `771053f7fc63a954ca1c244eb1fcb974`) и `ArueshalaeNexus_RomanceBark` (`m_LinkedAreaPart`: `Nexus` `7847c3e3537104f4694167af0b9fcd0e`) → `ArueshalaeInParty` (`c3ddb9898f4aaa34486d4d0b12e14ab8`) → `ArueshalaeCompanion` → `Companions` → `WrathOfTheRighteous`.
  - Вход в диалог из локации: `StartDialogueInTavern` (`a00b92feffd5d734ea937385d76f4905`, `m_LinkedAreaPart`: `DrezenCapital_Tavern` `4f75776848385ba47bd95bb938f4677b`).
- **Неизвестные / кодовые и отложенные условия (помечаются `kind: "unknown"` и не засчитываются как совпадение):**
  - `UnitClass` в `PlayerIsAeon.ActivationCondition` (2 проверки класса персонажа);
  - `CompanionInParty` в `ArueshalaeInParty.ActivationCondition`;
  - `EtudeInvokeActionsDelayed` на `ArueshalaeCapitalInJailPosition_RomanceBark` и `ArueshalaeNexus_RomanceBark`.

### Пример двух состояний, различающих доступность ответа

| Поле состояния | Состояние A (`Answer_0218` **доступен**) | Состояние B (`Answer_0218` **скрыт**) |
|---|---|---|
| `PlayerIsAeon` (`EtudesSystem`) | `Playing` (`IsActive=true`) | `NotStarted` *(нарушено обязательное условие)* |
| `ArueshalaeQ3_WhatYouDreamOf_Quest` (`m_QuestBook`) | `Started` *(≠ `Completed`, `Not=true` выполнено)* | `Started` |
| `ArueshalaeCapitalInJailPosition_RomanceBark` / `ArueshalaeNexus_RomanceBark` | `NotStarted` / `NotStarted` | `NotStarted` / `NotStarted` |
| `ArueshalaeRomance_BarksAfterSex_flag` (`m_UnlockableFlags`) | не разблокирован | не разблокирован |
| `m_Dialog.SelectedAnswers` | содержит `Answer_0293` (`af13fd266b4060b4ca7ddacc4559f9e6`) | содержит `Answer_0293` |

---

## 05.1.2 · Подбор ближайшего сохранения до развилки (`rank`)

Команда `PathfinderStory.dll rank <targetSpec.json> --saves <dir>` читает `header.json` и `player.json` каждого `.zks` (проверяя `CompatibilityVersion == 2` и запрещая ссылки/junction):

1. **Исключает** слоты другой кампании (`campaign_mismatch`) и слоты, уже прошедшие необратимую точку (`past_irreversible_point`, например завершённый/проваленный квест `ArueshalaeQ3_WhatYouDreamOf_Quest` или уже выбранный `ShowOnce`-ответ — даже если этот слот самый поздний по времени).
2. **Вычисляет** поддерживаемые условия по семантике `WOTR_DECOMPILED` (`EtudeStatus`, `FlagUnlocked`, `FlagInRange`, `QuestStatus`, `ObjectiveStatus`, `AnswerSelected`, `DialogSeen`, `CueSeen`, `CurrentAreaIs`, `AreaVisited`).
3. **Ранжирует** подходящие слоты по возрастанию `mismatchCount`, затем по `unknownCount`, затем по `GameSaveTime`. Неизвестные условия вынесены в `unknownConditions` и **никогда не дают `exactMatch = true`**.
4. При отсутствии подходящей базы возвращает `status: "no_base_found"`, код выхода `1` и агрегированную причину по всем отклонённым слотам.

---

## 05.1.3 · Схема и предварительная проверка рецепта (`validate`)

Команда `PathfinderStory.dll validate <recipe.json> --saves <dir>` проверяет рецепт (`schemaVersion: 1`) до запуска записи, **не изменяя копию `.zks`** (контроль SHA256 до и после):

- Обязательные поля: `schemaVersion`, `id`, `gameVersion`, `campaign`, `baseSave` (`saveId`, `file`), `targetAnswer`, `expectedAvailable`, `preconditions`, `steps` (`id`, `kind`, `guid`, `dependsOn`), `expectedChanges`.
- Проверки противоречий (возвращают конкретный `code`, `stepId` и `guid`):
  - `base_save_missing` / `base_save_hash_mismatch` / `base_save_campaign_mismatch` / `precondition_failed`;
  - `unresolved_guid` — любой GUID отсутствует в `$env:WOTR_BLUEPRINTS`;
  - `conflicting_etudes` — одновременный запуск этюдов с общей `m_ConflictingGroups` из `BlueprintEtude.jbp` (например, `AneviaAndIrabeth_Position` `fb85f6b621d246b08a79765efe246d3e` и `Coronation_AneviaPosition` `7076d6e6f8e984749829211b04119a80`, группа `27d10af5650a01b4d803da81799cbc86`);
  - `conflicting_objective_outcome` / `conflicting_quest_outcome` — одновременный успех и провал одной цели или квеста;
  - `dependency_cycle` / `order_violation` / `missing_dependency` / `duplicate_step_id`;
  - `game_version_mismatch` (при передаче `--game-version <ver>`) — останавливает выполнение до первой записи при несовпадении версии игры.

---

## 05.2.1 · Выбор ответа через `DialogController` (`StoryProbe`)

В [src/Bridge/StoryProbe.cs](../src/Bridge/StoryProbe.cs) добавлены 4 команды, доступные только в тестовой сессии с аргументом `-pfstory` (`Bridge.ps1 start -SaveId <id> -Story`, при этом `SaveProfile` не добавляет тестовую `+1` монету):

- `dialog_open <dialogGuid>|<companionBlueprintGuid>` — открывает диалог с компаньоном из текущей группы через `DialogController.StartDialogWithUnit`.
- `dialog_state <etude1,etude2>|<ans1,ans2>` — возвращает в главном потоке Unity `dialogActive`, `dialogGuid`, `cueGuid`, `answerLists` (GUID списков `BlueprintAnswersList` у `CurrentCue.Answers`), видимые `answers` (`CanShow()`), `selectedHistory`, `etudeStates` (`EtudesSystem`) и `questStates` (`QuestBook`).
- `dialog_select <answerGuid>` — проверяет наличие ответа в `dc.Answers`, `CanShow()` и `CanSelect()`. Недоступный ответ отклоняется (`state="blocked"`, `reason="answer_unavailable"`). Допустимый ответ передаётся в штатный `DialogController.SelectAnswer(answer)` ровно один раз (без повторного вызова `OnSelect` и без синтетических правок).
- `dialog_close` — закрывает диалог через `DialogController.StopDialog()`.

---

## 05.2.2 · Парные сохранения (`positive` / `negative`) и холодная проверка

Сценарий [checks/StoryRun.ps1](../checks/StoryRun.ps1) от одной базовой копии создаёт в изолированных сессиях WotR два сохранения на нативной ветке `Dialogue_Arueshalae_Main` (`a718e45e4ea8f8a45acde516d72b6584`):
- **Положительная копия:** `Answer_0237` → `Answer_0240` (роман сохранён).
- **Отрицательная копия:** `Answer_0237` → `Answer_0241` (`OnSelect: CompleteEtude(ArueshalaeRomance)`).

После холодных перезапусков обеих копий проверяется:
1. Открыт тот же диалог и тот же корневой узел `AnswersList_0003` (`03ebad9587cbea0438d901a0f8df44f1` в `answerLists`) — диалог не скрыт целиком.
2. В положительной копии `Answer_0237` виден (`9` ответов) и открывает следующее событие `Cue_0238` (`da57f021a3e1e34408f263d141cdb073`); в отрицательной копии видны ровно остальные `8` ответов без `Answer_0237`, а выбор `Answer_0237` отклонён (`blocked / answer_unavailable`).
3. Соседние квесты (`122`) и цели квестов (`673`) не имеют неожиданных изменений; отличия `pos-vs-neg-compare.json` ограничены романтическими этюдами, флагом романа, выбранным ответом и показанной репликой.

---

## 05.2.3 · Повторяемость рецепта и сравнение значимых полей (`compare`)

Команда `PathfinderStory.dll compare <saveA.zks> <saveB.zks> [--out <file>]` ([src/Story/SaveComparer.cs](../src/Story/SaveComparer.cs)) сравнивает все значимые поля `header.json` и `player.json` (`Campaign`, `Area`, `Chapter`, `CompatibilityVersion`, `EtudeSavedStates`, `EtudeFacts`, `UnlockedFlags`, `Quests`, `Objectives`, `SelectedAnswers`, `ShownDialogs`, `ShownCues`, `VisitedAreas`) без требования побайтового совпадения ZIP-архивов.

**Явно исключённые служебные поля времени и ID (`excludedVolatileFields`):**
`header.Name`, `header.SystemSaveTime`, `header.GameSaveTime`, `player.RealTime`, `player.GameTime`, `Etude.AttachTime`, `QuestObjective.m_ObjectiveStartTime`, `Json.$id`, `Entity.UniqueId`, `Zip.EntryTimestamps`.

Повторное применение рецепта `arueshalae-break-romance` на независимой копии базового сейва подтвердило `equal: true` (`0` расхождений из `4753` этюдов, `122` квестов, `673` целей и `3592` ответов). Смена `--game-version` и подмена `baseSave.saveId` останавливают выполнение на префлайте до первой записи.

---

## 20.1.1 · Каталог сюжетных контрольных точек (`checkpoints.py`)

Версионированный каталог [recipes/checkpoints/wotr.json](../recipes/checkpoints/wotr.json) описывает контрольные точки WotR для стадий найма (`before-sentry-recruitment`), порога романа (`before-arueshalae-romance-threshold`) и финала (`before-threshold-finale`): главу, требования к моду, квест, этюд романа, область, источник ожиданий (`expectationSource`), режим прохождения (`driveMode`) и `targetSpec` для `PathfinderStory.dll rank`.

```powershell
py -3.13 -B src/Metadata/checkpoints.py list
py -3.13 -B src/Metadata/checkpoints.py rank --all --limit 3
py -3.13 -B src/Metadata/checkpoints.py rank before-arueshalae-romance-threshold --saves artifacts/saves
py -3.13 -B checks/CheckpointTests.py
```

Инструмент [src/Metadata/checkpoints.py](../src/Metadata/checkpoints.py) переиспользует `PathfinderStory.dll rank` без изменения `.zks`-архивов, выводит причины исключения слотов (`past_irreversible_point`, `campaign_mismatch`, `incompatible_version`, `not_manual`, `invalid_save`), помечает непроверяемые по сохранению условия (`ModRuntimeState`, `CompanionInParty`) как частичные (`partial`) и перечисляет недостающие обязательные условия при `no_base_found` или несовпадениях в `gaps`.

## 26.2.2 · Как найти копию перед отказом

В досье загрузите текущее сохранение с отказом. Раскройте «Найти копию до выбора» и выберите несколько архивов. Чтобы пересчитать список, уберите одну копию или сбросьте всё. При возврате фокуса браузер проверяет доступность выбранных кандидатов. Для командной строки сначала соберите досье через [companion.py](COMPANIONS.md). Подставьте в переменные SHA-256 текущих копий с уже записанным решением.

```powershell
py -3.13 -B -X utf8 src/Metadata/checkpoints.py decision KM Kanerah 884e35b725dcce947abf0874b6489cbe $kmId
py -3.13 -B -X utf8 src/Metadata/checkpoints.py decision WOTR Arueshalae 7cdc65d66f8eea045a6021406739f10d $wrathId
```

По умолчанию проверяются `artifacts/kingmaker/saves` и `artifacts/saves`. Параметр `--saves` указывает каталог проверенных копий с именами `<SHA-256>.zks`. Каталог читается заново при каждом вызове. Код выхода 0 означает наличие кандидатов, 1 означает пустую выборку, 2 означает ошибку.

`nearest` содержит все лучшие совпадения, `candidates` отсортированы по убыванию игрового времени, `excluded` объясняет отказы. Проверяются игра, кампания, версии, `GameId`, глава, время, история общих списков и ответов, условия входа и известные блокировки. Равное с текущей копией время, неизвестная история и уже показанный список исключают кандидата. Учитывается точность `GameSaveTime` до 100 нс. Время файла не участвует.

`gap` измеряет разницу с текущим сохранением. С момента решения до этого сохранения могло пройти время. `lineage=unknown` сохраняется даже при совпавшем `GameId`. Перед повторным прохождением проверьте область, участников, фактическую доступность сцены и реплик в игре. Для Канеры особенно важны оба говорящих.

## 26.2.1 · Порядок событий в игре

На изолированной копии после команды загрузки Bridge пишет локальный журнал. Для чтения во время игры и после восстановления нужен ключ сеанса. По умолчанию возвращаются все законченные строки.

```powershell
node src/Metadata/timeline.cjs WOTR $session
node src/Metadata/timeline.cjs WOTR $session $lastSeq $resultId
node src/Metadata/timeline.cjs KM $session 0 $comparisonId
```

- Сохраните `last` и передайте его при следующем чтении как `$lastSeq`. Данные в `observations` идут строго после него. В пределах сеанса наблюдатель один, переподключение клиентов не создаёт подписок.
- В `attempt` записан контекст перед выбором. Только `choice` подтверждает выбор. Поля `dialog`, `cue`, `lists`, `answer`, `area`, `gameTime`, `seq` и `frame` позволяют отличить повторно использованный ответ. Действия игры могут изменить флаг ещё до уведомления о выборе. `during` связывает события в одном вызове, причинность по близости событий не устанавливается.
- Загрузки, разрывы и технические постановки отмечены как `load_start`, `load_end`, `gap` и `lab`. Читайте также `gaps` для повреждений и оборванного конца архивного журнала. Последняя незавершённая строка в активном файле ждёт следующего чтения.
- Необязательный четвёртый аргумент сопоставляет итог с архивом из библиотеки той же игры. Сверяются SHA-256, кампания и прохождение. `comparison.checks` строится по последним значениям всего сеанса. Архив может быть из другой ветки. При отсутствии сохранённой истории восстановить последовательность по `SelectedAnswers` нельзя.

Локальные файлы находятся в `artifacts/bridge/<session>` или `artifacts/kingmaker/bridge/<session>` после `restore`. Для диагностики зависшего действия см. [MCP](MCP.md). На поздних сохранениях Kingmaker сверяйте результат с заранее проверенным архивом. Запись таких сохранений не требуется.

## 20.1.2 · Лабораторная подготовка одной сцены

`StoryLab.ps1` проверяет романтическую развилку Арушалай на более ранней копии. Входом служат SHA-256 двух ручных копий одной основной кампании в `artifacts/saves`. Версия для этой проверки — WotR 2.7.0x. До запуска соберите решение в Release. Понадобятся рабочие переменные из [TOOLS.md](TOOLS.md), Steam и разрешённые [изолированные профили](SAVES.md).

1. Для `$controlId` возьмите копию с активным романом после разговора в тюрьме. Для `$earlyId` нужна копия с Арушалай в отряде, тем же `GameId` и активным романом до разговора. На обеих должна открываться ветка личного диалога с общим списком `AnswersList_0003`. Если при загрузке сюжет закрепляет другого спутника и меняется отряд, проверка `party` остановится до подготовки. Для диагностики найдите `EtudeBracketPinCompanionInParty.UpdateParty` в `GameLogFull.txt` и возьмите копию со стабильным составом.
2. Запустите контроль или используйте завершённый прогон из `artifacts/story/live-<id>`. Скрипт проверяет обе ветки и повторяет отказ. Целевой диалог открывается контроллером игры. Это контроль на состоянии из кампании с настоящими действиями ответов.
3. Передайте идентификатор прогона без префикса `live-`. Сохраните каталог контрольного сеанса Bridge со всеми наблюдениями.

```powershell
$referencePath = ./checks/StoryRun.ps1 -SaveId $controlId | Select-Object -Last 1
$reference = (Get-Content -LiteralPath $referencePath -Raw | ConvertFrom-Json).runId
./checks/StoryLab.ps1 -SaveId $earlyId -Reference $reference
```

**Что именно меняется.** Story читает `ShowConditions` ответа `110f4150cd4aeba469b20663a386d581` из локального Blueprint. Нужны активный этюд `ArueshalaeRomance_Active` и `DialogSeen` для `236c03b731a071d4da064274f04c1260`. В лабораторном сеансе Bridge сверяет область, реплику, список, все условия и исходный хеш. Только при единственной недостающей положительной проверке `DialogSeen` шаг `mark_dialog_seen` добавляет GUID в `Player.Dialog.ShownDialogs`. Остальные действия пропущенного диалога не выполняются. Само открытие личного разговора также оставляет штатные отметки. Пресеты области меняют больше состояния, а полное воспроизведение тюремного диалога запускает дополнительные сюжетные действия.

**Что проверяется.** Нужны отсутствие ответа до подготовки, отдельное сохранение, новый процесс без права подготовки, появление ответа и совпадение следующей реплики, обоих вариантов и этюдов с холодным контролем. Сверяются изменения квестов, история выбора и хеши. Если при загрузке и записи меняются дополнительные сюжетные данные, скрипт повторяет открытие и закрытие разговора на исходной копии в отдельном процессе `source_control` без права подготовки. В `isolated-change.json` среди сравниваемых полей должна остаться только добавленная отметка `ShownDialog`. Изменения целей, квестов, выбранных ответов или этюдов романа прерывают проверку сразу. Глава, область и соседние ответы относительно эталона из `StoryRun` могут отличаться. Результат `verified_lab` всегда имеет `eligibleForNaturalAcceptance=false`. Он не подтверждает естественную достижимость сцены.

**Как восстановить ход проверки.** В `artifacts/story/lab-<id>` находятся `trace.json`, `recipe.json`, `sessions.jsonl`, `change.json`, `report.json` и производные копии в `copies/`. Подготовленное сохранение и дополнительный контроль остаются в рамках одного прогона, вне обычного каталога. По ключу каждого сеанса проверяйте `steps.jsonl`, `timeline.jsonl` и `events.jsonl`. Если прерывание пришлось на запись, сначала прочтите `./checks/Bridge.ps1 status`. Не повторяйте действие с неясным исходом. Выясните, завершилась ли запись, и дождитесь восстановления профиля. Для отмены до следующего действия создайте файл, указанный при запуске в `-CancelFile`.

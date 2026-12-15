[Главная](../README.md) · [Этап 05](../stages/05-story.md) · [05.1.1](../tasks/05.1.1.md) · [05.1.2](../tasks/05.1.2.md) · [05.1.3](../tasks/05.1.3.md)

# Генератор сюжетных сохранений · Разбор ветки, подбор базы и рецепт (05.1)

Модуль `src/Story` (`PathfinderStory`, .NET 8) анализирует дамп `$env:WOTR_BLUEPRINTS`, сопоставляет условия с фактическими данными `.zks` (`header.json` + `player.json`) по семантике `$env:WOTR_DECOMPILED` и проверяет сюжетные рецепты без изменения копий сохранений.

## Воспроизведение проверок · PowerShell 7

```powershell
dotnet build PathfinderToolkit.slnx -c Release
dotnet src/Story/bin/Release/net8.0-windows/PathfinderStory.dll test
./checks/StoryTests.ps1
```

---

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
  - `dependency_cycle` / `order_violation` / `missing_dependency` / `duplicate_step_id`.

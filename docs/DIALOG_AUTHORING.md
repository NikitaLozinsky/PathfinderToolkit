# Авторское описание диалогов и сборка блюпринтов WotR (19.1.1 и 19.1.2)

[Карточка 19.1.1](../tasks/19.1.1.md) · [Спутник Дозорный](TEST_COMPANION.md) · [Реестр GUID](BLUEPRINT_IDS.md)

Диалог найма тестового спутника описан в версионированном JSON-файле [recruitment.dialog.json](../src/TestCompanion/dialogs/recruitment.dialog.json) (`schema: 1`) и компилируется в C#-регистрацию на этапе MSBuild инструментом [dialog_builder.py](../src/Metadata/dialog_builder.py) без ручного дублирования реплик и переходов в `Entry.cs`.

## Визуальный редактор WotR

Кнопки **RU / EN** в шапке меняют язык окна. Переключатель над графом выбирает язык реплик независимо. Для перехода к узлу используйте список вверху, для обратного перехода по связям — список в правой панели. При смене языка сохраняются выбранный узел, несохранённые правки и история отмены.

Откройте `Pathfinder Dialog Editor.pyw` в корне проекта или выполните `py -3.13 -B "Pathfinder Dialog Editor.pyw"`. Нужен Tkinter. По умолчанию загружается диалог Дозорного. Кнопка «Открыть» принимает копии и другие диалоги схемы 1 с тем же реестром GUID.

1. Выберите узел на графе или по ID в верхнем списке. RU и EN переключают текст графа. Справа видны условия и действия.
2. Измените реплику, сложность проверки или ожидаемый эффект. В строке перехода выберите цель. Пустая строка внизу добавляет переход, очистка существующей цели удаляет его. При изменении решения обновите ожидаемый эффект.
3. «Применить к графу» проверяет правку в памяти. Выбор другого узла также применяет её. «Отменить» (Ctrl+Z) сбрасывает текущую правку или возвращает предыдущую версию узла.
4. «Сохранить» (Ctrl+S) обновляет открытый JSON после проверки. Для эксперимента сначала откройте копию. При изменении файла извне редактор остановит запись. DLL пересобирается отдельно обычной сборкой проекта TestCompanion.

Метка «Цикл» допускает возврат в ранее посещённый узел. «Нет пути» означает отсутствие пути по переходам от начала. Флаги вынесены отдельно. Условия и действия доступны для чтения, их логику и новые ID задают в исходной схеме. Реальная доступность ответа в конкретном сохранении требует [проверки маршрута](../tasks/20.2.1.md).

## Формат описания (`schema: 1`)

Заголовок файла фиксирует версию схемы (`schema: 1`), целевую игру (`game: "WOTR"`), владельца (`owner`), версию диалога (`version`), префикс ключей локализации (`prefix`) и корневой ключ диалога (`dialog`).

Каждый объект в `nodes` обязан ссылаться по полю `key` на активную (`retired: false`) запись в `blueprint-ids.json` того же владельца. Поддерживаемые типы узлов (`kind`):

| Тип `kind` | Блюпринт WotR | Основные поля |
|---|---|---|
| `dialog` | `BlueprintDialog` | `firstCues` (`strategy`: `First`/`Random`, `cues`), `conditions`, `startActions`, `finishActions`, `turnPlayer`, `turnFirstSpeaker` |
| `cue` | `BlueprintCue` | `locKey`, `text` (`ru`, `en`), `showOnce`, `showOnceCurrentDialog`, `conditions`, `onShow`, `onStop`, `answers` **или** `continue` |
| `answer` | `BlueprintAnswer` | `locKey`, `text` (`ru`, `en`), `showOnce`, `showOnceCurrentDialog`, `requireValidCue`, `addToHistory`, `showConditions`, `selectConditions`, `onSelect`, `nextCues`, обязательный `expectedEffect` |
| `answers_list` | `BlueprintAnswersList` | `showOnce`, `conditions`, `answers` (общий переиспользуемый список ответов) |
| `check` | `BlueprintCheck` | `stat` (белый список `StatType`, без `SkillPersuasion`), `dc` (`>= 0`), `hidden`, `success`, `fail`, `conditions` |
| `flag` | `BlueprintUnlockableFlag` | Собственный флаг состояния диалога |

### Белый список условий и действий

- **Условия (`conditions`, `showConditions`, `selectConditions`):**
  - `answer_selected` (`target`: ключ `answer`, `currentDialog`, `not`) → `AnswerSelected`
  - `flag_unlocked` (`target`: ключ `flag`, `values`: `[int]`, `exceptValues`, `not`) → `FlagUnlocked`
- **Действия (`onSelect`, `onShow`, `onStop`, `startActions`, `finishActions`):**
  - `recruit_companion` (`companion`: активный ключ юнита в `blueprint-ids.json`, `matchPlayerXpExactly`) → фабрика `JoinParty`
  - `unlock_flag` (`target`: ключ `flag`, `value`: `int`) → `UnlockFlag`
  - `increment_flag` (`target`: ключ `flag`, `value`: `int`, `unlockIfNot`) → `IncrementFlagValue`

## Трассировка строк и остановка при ошибках

Парсер `JsonLineParser` в [dialog_builder.py](../src/Metadata/dialog_builder.py) фиксирует 1-based номер строки исходного JSON для каждого узла, перехода, условия, действия и локализации:

- В сгенерированном `obj/<Config>/net48/DialogBlueprints.g.cs` каждый узел и строка локализации помечены комментарием `<sourceFile>:L<line>`, а таблица `GeneratedDialogs.NodeSources` сопоставляет GUID с исходной строкой.
- Манифест `obj/<Config>/net48/recruitment.manifest.json` сохраняет `sourceSha256`, `registrySha256`, узлы, таблицу переходов `transitions` (`fromKey`, `toKey`, `kind`, `order`, `sourceFile`, `sourceLine`), `localization` и `effects` (для визуального редактора `19.1.2` и анализа достижимости `20.2.1`).
- Любая оборванная ссылка (`BROKEN_REF`), неверный тип цели (`INVALID_TARGET_KIND`), удалённый или неизвестный ключ реестра (`RETIRED_REGISTRY_KEY`, `UNKNOWN_REGISTRY_KEY`), конфликт ключа локализации (`CONFLICT_LOC_KEY`), одновременные `answers` и `continue` на одном `cue` (`CONFLICT_CUE_CONTINUATION`), запрещённый `SkillPersuasion` или конфликт с ванильным индексом (`CONFLICT_VANILLA_GUID` при `--verify-index`) немедленно останавливают генерацию с кодом выхода `1` и точным `file:line`, не перезаписывая предыдущий `.g.cs`.

## Беседа найма Дозорного (`recruitment.dialog.json`)

- `Dialog` → `Greeting` → общий список `SharedRecruitmentAnswers` (`AskDuty`, `InspectPass`, `Join`, `Decline`).
- `AskDuty` (`showOnce: true`) → `DutyReply` → общий переход `continue` (`ReturnCueScouted`, `ReturnCue`) → `SharedRecruitmentAnswers` (вопрос больше не показывается).
- `InspectPass` (`showOnce: true`) → `PassPerceptionCheck` (`SkillPerception`, `dc: 0`) → `PassCheckSuccess` (`onShow: unlock_flag ScoutedPass = 1`) / `PassCheckFail` → общий переход `continue` (`ReturnCueScouted` с условием `flag_unlocked(ScoutedPass, [1])`, иначе `ReturnCue`) → `SharedRecruitmentAnswers`.
- `Join` (`onSelect: recruit_companion`) нанимает Дозорного в отряд или резерв; `Decline` закрывает диалог без найма, оставляя NPC в сцене.

## Команды проверки

```powershell
# 1. Валидация описания с проверкой коллизий по локальному индексу WotR
py -3.13 -B src/Metadata/dialog_builder.py validate src/TestCompanion/dialogs/recruitment.dialog.json `
  --registry src/TestCompanion/blueprint-ids.json --base-dir src/TestCompanion `
  --verify-index artifacts/blueprints/WOTR.sqlite

# 2. Сборка TestCompanion (выполняет ValidateBlueprintIds и BuildDialogs) и офлайн-проверки
dotnet build src/TestCompanion/TestCompanion.csproj -c Release -p:PwshExe="$env:LOCALAPPDATA\Microsoft\WindowsApps\pwsh.exe"
py -3.13 -B checks/DialogBuilderTests.py
py -3.13 -B src/Metadata/modcheck.py WOTR src/TestCompanion src/TestCompanion/bin/Release/net48

# 3. Живая приёмка в WotR (закрыть обычную игру перед запуском)
./checks/DialogAuthoringLive.ps1
```

## Ограничения

- Целевая игра — только WotR; Kingmaker не поддерживается.
- `dialog_builder.py` проверяет структуру, ссылки, типы и локальные конфликты, но не выполняет анализ достижимости веток (задача `20.2.1`) и не заменяет живую проверку прохождения.
- `PassPerceptionCheck` в тестовой беседе использует `dc: 0` для детерминированного прохождения ветки `PassCheckSuccess` в автоматическом прогоне; ветка `PassCheckFail` проверяется статической валидацией и регистрацией в памяти, но не выпадает при `dc: 0`.

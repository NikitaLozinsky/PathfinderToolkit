[Главная](../README.md) · [Карта](../ROADMAP.md)

# Журнал проверок

Локальные идентификаторы запусков и сохранений в релизной версии заменены обозначениями local-run и local-save. Отчёты и соответствия хранятся только в локальном каталоге artifacts.

## 2026-12-13 · 00.1.1–00.2.2 · Среда подтверждена

Проверены файлы игровых сборок и инструменты из [инвентаризации](TOOLS.md). Sculta в строгом режиме создала жетон с отверстием, 72 вершины и 144 грани. Blender сообщил Imported meshes=1 faces=144. В обоих редакторах C#-метод загрузил префаб OBJ через AssetDatabase и подсчитал треугольники в MeshFilter.

```text
TOKEN_OK 2019.4.26f1 triangles=144
TOKEN_OK 2020.3.48f1 triangles=144
```

Оба процесса завершились с кодом 0. Локальные журналы лежат в artifacts/Unity-<версия>/check.log. Игра не запускалась, изоляция профиля пока не проверена. Следующим идёт 01.1.1.

## Формат следующей записи

Дата и ID шага · результат. Что изменилось. Как воспроизвести. Ожидание и наблюдение. Путь к доказательствам. Ограничения или причина остановки. Следующий шаг.

## 2026-12-13 · Карточки и проверка зависимостей

Все 41 шага получили [карточки](../tasks/README.md). Запуск ./checks/Progress.ps1 подтвердил четыре закрытых шага и пять доступных по зависимостям. На изолированной копии проверены цикл, преждевременное закрытие, неизвестный ID и битая ссылка. Все четыре ошибки обнаружены. Игровые проверки не запускались. Приоритет сохраняется за [01.1.1](../tasks/01.1.1.md).

## 2026-12-13 · 01.1.1

[Контракт v1](../docs/BRIDGE.md) сопоставлен с GameStarter, MainMenu и MVVM-панелью. Готовность требует подтверждения на живом процессе.

## 2026-12-13 · 01.1.2

Release-сборки net48 и net8.0-windows созданы отдельно от установки. Имена файлов Mods до и после сборки совпали. Команда Client.dll test проверила совместимый ответ, неверные версию, ID и хеш.

## 2026-12-13 · 01.1.3

WotR PID 33784. Во время тяжёлой загрузки получен timeout/frame, второй одновременный клиент получил busy, неверный ID сеанса не установил связь. В меню чтение выполнено на потоке 1, кадры 450 и 458. Одновременно допускается один запрос, результат отделён от следующего собственным ID и объектом завершения.

## 2026-12-13 · 01.2.1

Запуск Steam 1184370 с одноразовым аргументом, PID 33784, WotR 2.7.0x, Bridge 0.1.0.0, SHA256 44D3A0D8…. Проверены PID, время старта и версия. В отдельном запуске PID 29028 повторный старт отклонён сообщением Wrath already running.

## 2026-12-13 · 01.2.2

Три отмены и три повторных подключения дали свежие кадры. Контрольный PID 37628 дошёл до меню без аргумента, в Player.log и UMM записано Inactive: no test session. Канал не открылся. Во время ожидания клиент получил offline при выходе игры. После этого исправлена причина события с deadline на exit, проверены сборка и offline/missing без нового запуска игры.

## 2026-12-13 · 01.2.3

[Три последовательных запуска и номера кадров](../docs/BRIDGE.md). BridgeReport для 33784, 26416, 6244 и контрольного 37628 проверил 12 журналов и четыре манифеста. DLL и Info.json исходных модов совпали. Служебная установка и добавленная запись UMM убраны. На временной копии изменение DLL вызвало отказ отката с сохранением файла. Обычные запуски обновили кэши, логи, локализацию и вывод других модов, появился SingingBlade/Settings.xml. Полного побайтового совпадения Mods нет.

## 2026-12-13 · Статусы карточек

Статусы всех 41 задач перенесены в карточки. [Сводка](../tasks/README.md) группирует их по восьми этапам. На отдельной копии проверены смена статусов, открытие зависимости 02.1.2 после завершения 02.1.1, обратный переход и отказ при неизвестном статусе. Для сверки запустить ./checks/Progress.ps1.

## 2026-12-13 · 02.1.3

Get-SaveIndex прочитал заголовки 294 из 295 локальных .zks. Auto_1.zks не открылся как ZIP и отмечен отдельно. Четыре записи с повторяющимися именами. SaveTests.ps1 проверяет разные SHA256 при одинаковых названиях, неизвестные и недостающие DLC, повторную индексацию, подмену и битый архив. Локальный индекс хранится в artifacts/saves/index.json.

## 2026-12-13 · 02.1.1

Пустой профиль PID 40348. Меню сообщило isolated=true, slots=0, команда load отклонена. После выхода совпали SHA256 исходных файлов и локального манифеста Steam, ChangeNumber 333, 295 слотов. Каналы записи описаны в [границах профиля](../docs/SAVES.md).

## 2026-12-13 · 02.1.2

Повторный старт при активной WotR отклонён. На пустом профиле допуск выдаётся после проверки корня и фактических слотов. SaveTests.ps1 проверил junction, относительный путь, неверный ID, аварийное восстановление временной установки и повторный restore.

## 2026-12-13 · 02.2.1

PID 40724, кадр 1093. SHA256 входной копии повторно проверен перед MainMenu.LoadGame. Подтверждены m_MainCharacter, GameId, область, шесть ID группы по порядку и 2 506 608 монет. Локальный events.jsonl хранит фактические значения. Название персонажа из заголовка содержит класс и путь, поэтому сравнение использует ID.

## 2026-12-13 · 02.2.2

WotR 2.7.0x и Bridge 0.2.0.0. Процесс 40724 записал новый слот (+1 монета), процесс 2280 загрузил его по новому SHA256. Проверены 2 506 608 → 2 506 609, герой, область, кампания и шесть ID группы. SaveReport.ps1 -First 40724 -Second 2280 прошёл, исходная копия сохранила прежний хеш.

## 2026-12-13 · 02.2.3

Повторный restore не изменил состояние. На временных копиях SaveTests.ps1 проверил отказ доступа, конфликт публикации, прерванную индексацию, повреждённый архив и возврат после частичной установки. Во всех запусках сверены оригиналы. Повторная сверка с первым снимком совпала по SHA256, включая локальный манифест Steam Cloud. Остались только изменения служебных файлов сторонних модов, DLL и Info.json совпали. Активной установки Bridge нет. Физический сбой диска при записи Unity не воспроизводился.

## 2026-12-14 · 03.1.1 · Codex по SSH

Сверены Agate.jbp, BlueprintItem, Player.Inventory и ItemsCollection.Count/Add. [Эталон](TOKEN.md) задан до реализации. Проверка в игре относится к 03.2.1.

## 2026-12-14 · 03.1.2 · Codex по SSH

Release всего решения прошёл без предупреждений, Client.dll test подтвердил протокол. Token.ps1 verify принял попытку local-run-001 (0.1.0, MVID 43163875-ec3a-4c61-9372-559ad325d130). Снимок содержит эталон до добавления инструкции сборки.

TokenTests.ps1 на временных копиях проверил запрет повторного ID, лишнего файла, сломанного исходника при старой DLL в bin, неверного Info.json при упаковке, подмены DLL при той же версии и изменения байтов DLL и Info.json. У неудачных попыток нет допуска через verify. Повторить по [инструкции](TOKEN.md). Установку, регистрацию, локализацию и откат в игре не проверяли. Следующий шаг требует тестового запуска WotR.

## 2026-12-14 · 03.1.3 и начало 03.2.1

В WotR 2.7.0x использована та же ручная копия, что на этапе 02. Отчёты лежат локально в artifacts/bridge/<сессия>/build-check.json, запросы в events.jsonl. Порядок повторения в [TOKEN.md](TOKEN.md).

| Сессия | PID | Результат |
|---|---:|---|
| local-run-002 | 10192 | После закрытия UMM обнаружен modal. Не подтверждали. Доказательств версии от Bridge нет. Проверку перенесли перед обработкой окон. |
| local-run-003 | 31760 | Подставлена попытка local-run-001 по SSH. Версия 0.1.0 совпадает, MVID 43163875-ec3a-4c61-9372-559ad325d130 отличается. Отказ token_mvid при status и load. |
| local-run-004 | 12872 | Попытка local-run-005, версия 0.1.0, MVID 36d4d68b-004e-4254-86c3-65c4a80a7c14 совпал в меню и области. Проверены герой, группа из шести, область, кампания, деньги. [Наблюдения ruRU](../tasks/03.2.1.md). |

После всех трёх выходов хеши исходных файлов и remotecache.vdf совпали, ChangeNumber 336, слотов Steam 295. Params.xml вернулся к исходному SHA256. Временные каталоги убраны, изменения сторонних файлов отражены в delta.csv, отличий DLL нет. Режим ReadOnly не выдавал предмет и не создавал новый слот. Зафиксированы фоновые сообщения при выходе Unity, сравнение с контролем ещё предстоит.

## 2026-12-14 · Пауза по просьбе пользователя · 03.2.1–03.2.3

Этап 03 закрыт на 3/6. Изменения исполнителя в рабочем дереве. Возобновлять только по запросу пользователя. Сценарий и команды в [TOKEN.md](TOKEN.md).

- В пробном прогоне artifacts/scenario/trial-1797261162257 контроль без мода прошёл. PID 36196 выдал один жетон, одна стопка. ruRU и enGB дали правильные названия и описания. В ItemEntity.Name добавлена цветная метка [Trash], из-за неё тест остановился и выполнил откат. Теперь допускается только этот точный суффикс либо чистое имя. Проверить исправление в игре.
- Отрицательная проверка на полученном наблюдении вернула expected=2 actual=1. ScenarioTests.ps1 проверил отмену, лимит двух попыток, сохранение обеих ошибок и остановку при расхождении на имитации. ZIP из двух файлов проверен отдельно.
- Единый прогон local-run-006 прошёл контроль PID 9388 и прерван по просьбе пользователя при запуске второго процесса PID 7976 до выдачи. Не продолжать этот каталог с CANCEL.
- При возобновлении запустить ./checks/RunToken.ps1 -SaveId local-save-007… из корня. Проверить повторную выдачу, запись нового слота, холодную загрузку, снимок с фильтром, новые исключения, ссылки в отчёте и ZIP. Завершить отрицательную проверку, сверить откат. Не отмечать карточки выполненными до приёмки.
Отмена подтверждена в report.json. Игра закрылась, Bridge и PathfinderToken убраны, исходные хеши и манифест Steam совпали (336, 295 слотов).

## 2026-12-14 · 03.2.1–03.2.3 · Этап 03 завершён

Возобновлён и доведён до приёмки полный цикл `PathfinderToken` в WotR 2.7.0x на исходной ручной копии `local-save-007…`.

- Первый прогон `artifacts/scenario/local-run-008` остановился по `Steam launch timeout` (55 с), `Wrath.exe` PID 36440 стартовал с задержкой ~23 с; процесс закрыт штатно и откачен. В `checks/Bridge.ps1` таймаут ожидания старта Steam увеличен до 120 с, позже добавлено ожидание флагов `Running`/`Updating` у `HKCU:\Software\Valve\Steam\Apps\1184370` перед `-applaunch` (после аналогичного запоздалого старта PID 27932 в `local-run-009`).
- Второй прогон `artifacts/scenario/local-run-010` прошёл все три сессии (PID 9920, 24640, 9452), но остановился на двух исключениях `DerivativeStatBonus.OnTurnOff()` во время `SaveManager.SaveRoutine`. По логам этапа 02 (`local-run-011/GameLogFull.txt`, строки 21744 и 21768) подтверждено, что это фоновые исключения сохранения на данной партии без `PathfinderToken`. Контрольная сессия `-Control` в `checks/SaveCycle.ps1` дополнена контрольным `save` в изолированный профиль (без импорта и холодной загрузки), а `Get-LogExceptions` в `checks/TokenReport.ps1` разворачивает обёртку `Owlcat.Runtime.Core.Logging.Logger.Log` до первого реального фрейма стека.
- Чистый полный прогон `artifacts/scenario/local-run-012` (`./checks/RunToken.ps1 -SaveId local-save-007…`, сборка `local-run-013`, MVID `745d8f9b-4056-4980-8ff8-be03eda5ba08`) завершился со статусом `passed` за 734 с. Сессии: `control` PID 24696 (5 фоновых исключений), `grant` PID 30916 (5 исключений, новый слот `local-save-014…`), `reload` PID 31328 (3 исключения). Новых исключений — 0. Все 6 шагов (`control`, `initial`, `granted`, `repeated`, `reload`, `persisted`) прошли для `ruRU` и `enGB`, `localeRestored=true`, `icon=true`, 1 предмет / 1 стопка, деньги `2506608` без изменений. В `inventory.png` после холодной перезагрузки отображён 1 «Жетон исследователя» в отфильтрованном общем инвентаре. Все 29 относительных ссылок `report.md` открываются. В `PathfinderToken.zip` (SHA256 `975EBFB3…`) ровно 2 файла (`PathfinderToken/Info.json`, `PathfinderToken/PathfinderToken.dll`).
- Отдельный живой красный прогон `artifacts/scenario/local-run-015` (`./checks/RunToken.ps1 -SaveId local-save-007… -Negative -MaxAttempts 2`, сборка `local-run-016`, 419 с, `control` PID 18228, `grant` PID 41412) остановился после выдачи с `assertion_failed ASSERT count expected=2 actual=1`, не повторил ошибку утверждения (1 попытка при лимите 2) и чисто откатил установку (`cleanup=true`).
- После всех запусков `Wrath.exe` закрыт, `run.json`, `Mods/PathfinderBridge`, `Mods/PathfinderToken` и их записи в `Params.xml` отсутствуют; оригинальные сейвы и Steam Cloud не изменены (ChangeNumber 336, 295 слотов). Пройдены `dotnet build -c Release`, `Client.dll test`, `ScenarioTests.ps1`, `TokenTests.ps1`, `SaveTests.ps1`. Ограничения: отображаемое `ItemEntity.Name` на текущей сборке модов содержит суффикс `[Trash]`, оба языка проверяются подстановкой `LocalizationPack` без отдельной проверки вёрстки английского UI. Следующий шаг — [04.1.1](../tasks/04.1.1.md).

## 2026-12-15 · 04.1.1–04.1.2 · Контракт MCP и защита конкурентных запросов

Реализован локальный MCP stdio-сервер и эквивалентный CLI-интерфейс [src/Mcp](../src/Mcp/Mcp.csproj) (`PathfinderMcp`, .NET 8) с контрактом в [MCP.md](MCP.md) поверх существующего исполнителя [RunToken.ps1](../checks/RunToken.ps1) (добавлен опциональный `-ScenarioId`).

- Инструменты: `pfkit_status`, `pfkit_list`, `pfkit_run`, `pfkit_wait`, `pfkit_cancel`, `pfkit_report` (строгое `additionalProperties: false`, аннотации MCP, компактные ответы без инлайнинга полных логов и сейвов).
- Запуск `RunToken.ps1` выполняется через Win32 `CreateProcessW` с `bInheritHandles = false` и `CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP` (`src/Mcp/DetachedProcess.cs`), чтобы дочерний процесс не наследовал `stdout` MCP/CLI и работал независимо от подключения клиента.
- Реестр `artifacts/mcp/runs.json` защищён межпроцессным мьютексом `Local\pfkit-mcp-*` и атомарной заменой. Реализованы идемпотентный повтор по `requestKey` (`reused=true`), отказ `conflict` при расхождении параметров, единственное владение (`busy` при активном прогоне, `artifacts/bridge/run.json` или `Wrath.exe`), защита отмены по `owner` (`forbidden`), сверка живости процесса по PID + `StartTime` (смерть исполнителя переводит прогон в `infrastructure_failed`) и проверка границ каталога/junction (`PathGuard`).
- Проверки воспроизводятся командами `dotnet build PathfinderToolkit.slnx -c Release`, `dotnet src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll test`, `./checks/McpTests.ps1`, `./checks/ScenarioTests.ps1`, `./checks/TokenTests.ps1`, `./checks/SaveTests.ps1`. Все проверки завершились с кодом 0: подтверждены паритет CLI и MCP для `passed`, `assertion_failed` (2 vs 1) и `cancelled` на изолированной фикстуре с реальным `RunToken.ps1` и на реальных отчётах этапа 03 (`local-run-012`, `local-run-015`, `local-run-006`, < 8 КБ), повтор, конфликт, `busy` второго MCP-клиента, запрет чужой отмены, тайм-аут `wait` без отмены, обнаружение смерти исполнителя и отклонение `../`/абсолютных путей/junction без запуска.
- Ограничения: подключение к внешнему MCP-клиенту и живой прогон в WotR с обрывом связи относятся к [04.2.1](../tasks/04.2.1.md) и [04.2.2](../tasks/04.2.2.md). Следующий шаг — [04.2.1](../tasks/04.2.1.md).

## 2026-12-15 · 04.2.1–04.2.2 · Этап 04 завершён (живая приёмка MCP в WotR)

Подключён локальный MCP-сервер `pathfinder-toolkit` в `~/.gemini/config/mcp_config.json` через [McpConfig.ps1](../checks/McpConfig.ps1) (исходный конфиг сохранён в `artifacts/mcp/config-backups/mcp_config.before.json`, сохранение прочих серверов и побайтовый откат по SHA256 проверены в [McpTests.ps1](../checks/McpTests.ps1)) и в проектный [.mcp.json](../.mcp.json).

- **Обнаружение в свежей сессии клиента (`04.2.1`):** новая независимая сессия `agy` без ручного старта сервера автоматически обнаружила все 6 инструментов `pathfinder-toolkit` (`pfkit_status`, `pfkit_list`, `pfkit_run`, `pfkit_wait`, `pfkit_cancel`, `pfkit_report`) и выполнила `pfkit_status` с остановленной игрой (`gameRunning=false`, `bridgeActive=false`).
- **Живой прогон сценария 03 с обрывом связи и отменой второго запуска (`04.2.1`–`04.2.2`):** выполнен `./checks/McpLiveAccept.ps1` (доказательства в `artifacts/mcp/live-accept-20261215-153448.json`) строго по записи `pathfinder-toolkit` из `~/.gemini/config/mcp_config.json` на копии `local-save-007…`:
  - Свежий клиент #1 (`mcpPid=20860`) проверил `tools/list`, `pfkit_status`, `pfkit_list`, запустил сценарий 03 (`run1=local-run-017`, `runnerPid=16960`) и был жёстко убит (`HardKill`) во время загрузки WotR (`phase=control`, `wrathPid=9612`).
  - Свежий клиент #2 (`mcpPid=17440`) переподключился по `run1`, подтвердил `owner=accept-client`, `pid=16960`, `runnerAlive=true`, идемпотентный повтор `requestKey` (`reused=true` без второго запуска), 23 ожидания `pfkit_wait` с `timedOut=true` без отмены и получил `status=passed` за 617 с (`attemptCount=1`, `newExceptionsCount=0`, `cleanup=true`, новый слот `local-save-018…`, `PathfinderToken.zip` SHA256 `03F28A13…`, `inventory.png` визуально подтверждён).
  - Второй запуск через MCP (`run2=local-run-019`, `runnerPid=22560`) отклонил отмену чужим клиентом `other-client` (`forbidden`), корректно отменился своим владельцем `accept-client` (`status=cancelled`, 65 с, `cleanup=true`). Свежий клиент #3 подтвердил отсутствие автовозобновления (`run1=passed`, `run2=cancelled`, `activeRun=null`, `gameRunning=false`, `bridgeActive=false`).
- После завершения `Wrath.exe` закрыт, `run.json`, `Mods/PathfinderBridge`, `Mods/PathfinderToken` и их записи в `Params.xml` отсутствуют; Steam Cloud не изменён (ChangeNumber 336, 295 слотов).
- Ограничения: `pathfinder-toolkit` подключён в локальный глобальный конфиг Antigravity и в проектный `.mcp.json` (для других клиентов, например Codex, можно применить `McpConfig.ps1` с их путём конфига). Следующие открытые шаги — [05.1.1](../tasks/05.1.1.md), [06.1.1](../tasks/06.1.1.md), [07.1.1](../tasks/07.1.1.md).

## 2026-12-15 · 05.1.1–05.1.3 · Первая половина этапа 05 (разбор ветки, подбор сейва, валидация рецепта)

Добавлен модуль [src/Story](../src/Story/Story.csproj) (`PathfinderStory`, .NET 8) в `PathfinderToolkit.slnx` и документация [STORY.md](STORY.md). Семантика условий (`EtudeStatus`, `FlagUnlocked`, `FlagInRange`, `QuestStatus`, `ObjectiveStatus`, `ConditionsChecker`, `EtudesSystem`, `Etude`) сверена с `$env:WOTR_DECOMPILED` и реальным `player.json`.

- **05.1.1 (`trace`):** по реальному `$env:WOTR_BLUEPRINTS` прослежена ветка `Arueshalae / Answer_0218` (`668da1b9a4aa62d40841b44ddc78c8fc` → `AnswersList_0003` → `Cue_0004` → `Dialogue_Arueshalae_Main`) с 4 обязательными условиями (включая `Not=true` на `QuestStatus`, `FlagUnlocked` и `OrAndLogic`), альтернативной `Or`-группой (`Answer_0293` / `Answer_0100_ArushaAeon`), цепочками этюдов, привязками к локациям (`DrezenCapital_Prison`, `Nexus`, `DrezenCapital_Tavern`), пометкой кодовых/отложенных проверок (`UnitClass`, `CompanionInParty`, `EtudeInvokeActionsDelayed`) как `unknown`, детекцией циклов без ложного срабатывания на общий корень DAG и двумя контрастными состояниями.
- **05.1.2 (`rank`):** на контрольных `.zks` подтверждено ранжирование точного совпадения (`01_exact.zks`, 0 расхождений) выше частичного (`02_partial.zks`, 2 расхождения), исключение самого позднего слота за необратимой развилкой (`03_late_past_fork.zks`, `past_irreversible_point`) и слота чужой кампании (`04_wrong_campaign.zks`, `campaign_mismatch`), незачёт `unknown` как совпадения (`exactMatch=false`), явная причина при отсутствии подходящей базы (`status=no_base_found`) и ранжирование реальной копии `local-save-007...zks` из `artifacts/saves`.
- **05.1.3 (`validate`):** подтверждены валидный рецепт v1 (реальные GUID из `WOTR_BLUEPRINTS`, SHA256 и кампания базового сейва) и 6 отклонённых вариантов с указанием конкретного `stepId` (`conflicting_etudes` на реальной паре `AneviaAndIrabeth_Position` / `Coronation_AneviaPosition` из общей `m_ConflictingGroups` `27d10af5650a01b4d803da81799cbc86`, `conflicting_objective_outcome`, `unresolved_guid`, `dependency_cycle`, `order_violation`, `base_save_hash_mismatch`). Неизменность копии `.zks` проверена по SHA256 до и после.
- Воспроизведение: `dotnet build PathfinderToolkit.slnx -c Release`, `dotnet src/Story/bin/Release/net8.0-windows/PathfinderStory.dll test`, `./checks/StoryTests.ps1` (все с кодом 0). Ограничения: применение рецепта и проверка реплик/последствий `OnSelect` внутри запущенной WotR относятся к блоку `05.2` ([05.2.1](../tasks/05.2.1.md)–[05.2.3](../tasks/05.2.3.md)). Следующий шаг — [05.2.1](../tasks/05.2.1.md).

## 2026-12-15 · 05.2.1–05.2.3 · Этап 05 завершён (живые сюжетные сохранения в WotR)

Реализованы внутриигровой сюжетный контур [StoryProbe.cs](../src/Bridge/StoryProbe.cs) (под флагом `-pfstory`, команды `dialog_open`, `dialog_state`, `dialog_select`, `dialog_close`, проброс `answerLists`), сравнитель значимых полей [SaveComparer.cs](../src/Story/SaveComparer.cs) (`PathfinderStory.dll compare`), проверка версии игры `--game-version` в [RecipeValidator.cs](../src/Story/RecipeValidator.cs) и живой оркестратор [StoryRun.ps1](../checks/StoryRun.ps1). В [Directory.Build.props](../Directory.Build.props) отключён `EnableSourceControlManagerQueries` для совместимости MSBuild/.NET 10 SDK с SHA-256 репозиторием Git.

- **Сквозной живой прогон в WotR 2.7.0x (`artifacts/story/live-local-run-020/report.json`, 5 изолированных сессий, `exit 0`):**
  - **Префлайт (`05.2.3`):** валидный рецепт принят; версия `2.6.0-incompatible` отклонена с `game_version_mismatch`, подменённый хеш отклонён с `base_save_hash_mismatch` до первой записи; базовая копия не изменена.
  - **`positive_create` (PID `9408`, локальный сеанс):** в `Dialogue_Arueshalae_Main` выбран маршрут `Answer_0237` → `Answer_0240`, сохранена положительная копия `local-save-021…` (`0` синтетических правок, деньги `2506608` не изменены).
  - **`negative_create_1` (`05.2.1`, PID `9164`, локальный сеанс):** через `DialogController.SelectAnswer` выбран маршрут `Answer_0237` → `Answer_0241` (`OnSelect: CompleteEtude(ArueshalaeRomance)`). После стабилизации: `Answer_0241` в `SelectedAnswers`, `ArueshalaeRomance` и `ArueshalaeRomance_Active` перешли `Playing → Completed`, активна `Cue_0243`, `Answer_0237` исчез, повторный `dialog_select Answer_0237` вернул `blocked / answer_unavailable`, сохранена отрицательная копия `local-save-022…`.
  - **Холодные проверки (`05.2.2`):** `positive_cold_verify` (PID `23172`, локальный сеанс) и `negative_cold_verify` (PID `18308`, локальный сеанс) подтвердили одинаковый узел `AnswersList_0003` (`03ebad9587cbea0438d901a0f8df44f1`), `9` vs `8` ответов (разница строго `Answer_0237`), переход к следующему событию `Cue_0238` в положительной копии, `blocked / answer_unavailable` в отрицательной, `0` расхождений в соседних квестах (`122`) и целях (`673`), и точный список отличий `pos-vs-neg-compare.json` (5 романтических этюдов, флаг романа `5db9ec615236f044083a5c6bd3292432`, выбранный ответ и показанная реплика).
  - **Повторяемость (`05.2.3`, `negative_create_2_repeat`, PID `12328`, локальный сеанс):** независимый повтор на той же базе дал копию `local-save-023…`; `PathfinderStory.dll compare` подтвердил `equal=true`, `diffs=[]` по всем `4753` этюдам, `122` квестам, `673` целям и `3592` выбранным ответам при явно исключённых `10` служебных полях времени/ID.
- После всех 5 сессий `Wrath.exe` закрыт, `run.json`, `Mods/PathfinderBridge` и запись в `Params.xml` убраны; Steam Cloud не затронут (`ChangeNumber 336`, `295` слотов, SHA256 `55847DC4...`). Все 5 офлайн-наборов (`StoryTests.ps1`, `SaveTests.ps1`, `TokenTests.ps1`, `ScenarioTests.ps1`, `McpTests.ps1`) пройдены с кодом `0`.
- Воспроизведение: `./checks/StoryTests.ps1` и `./checks/StoryRun.ps1 -SaveId <64-hex-SHA256>`. Ограничения: сценарий использует базовое сохранение с активным романом Арушалай; физический даунгрейд/обновление игры в Steam не выполнялись (версия проверяется флагом `--game-version` и `menu.game`). Следующие открытые шаги — [06.1.1](../tasks/06.1.1.md) и [07.1.1](../tasks/07.1.1.md).

## 2026-12-15 · 06.1.1–06.1.3 · Первая половина этапа 06 (выбор Unity, асимметричный жетон и OMM-связь)

Добавлены зонд ресурсов [AssetProbe.cs](../src/Bridge/AssetProbe.cs) (`-pfassets`), поддержка временного OMM-мода с побайтовым откатом `OwlcatModificationManagerSettings.json` в [Bridge.ps1](../checks/Bridge.ps1), скрипты оценки Unity ([UnityEval.ps1](../checks/UnityEval.ps1), [UnityEvalInGame.ps1](../checks/UnityEvalInGame.ps1)), воспроизводимый генератор Blender ([token_asset_gen.py](../checks/token_asset_gen.py), [BuildTokenAssets.ps1](../checks/BuildTokenAssets.ps1)), OMM-сборщик ([PfKitAssetBuild.cs](../checks/unity/PfKitAssetBuild.cs), [BuildOmmPackage.ps1](../checks/BuildOmmPackage.ps1)), живая проверка связи ([TokenAssetsInGame.ps1](../checks/TokenAssetsInGame.ps1)) и документация [ASSETS.md](ASSETS.md).

- **06.1.1 (выбор Unity и сравнение с `SingingBlade`):** на независимых копиях `$env:WOTR_REFS/github/WrathModificationTemplate` (`065f139`) против WotR `2.7.0x` (`UnityPlayer 2020.3.48f1`) выбран **Unity `2019.4.26f1`**: `0` ошибок компиляции, `Owlcat/Lit supported=True`, валидный `OwlcatModificationSettings.json` (`PfKitProbe_content`, `21 771` байт) и успешное разрешение через `ResourcesLibrary.TryGetResource<GameObject>` в главном меню WotR (`PID 26900`, `144` треуг., `0.400×0.050×0.200`, `Owlcat/Lit supported=True`, `magenta=0`, снимок `artifacts/unity-eval/snapshots/omm-resource-2019.png`). В `2020.3.48f1` штатный `ProjectSetup` падает (`MemoryStream is corrupted`), а после фильтрации системных DLL (`98` сборок) записывает пустой `{}` в `OwlcatModificationSettings.json`. Параллельно проверен рантайм-путь `.obj` без Unity (`SingingBlade`-подход, `144` треуг., `runtime-obj.png`); исходный проект `SingingBlade` не изменялся.
- **06.1.2 (асимметричный жетон, UV, материал и иконка):** Blender `5.3.1` сгенерировал `ExplorerToken.obj` без `.mtl` (`130` треуг., `194` вершин/UV в `[0.02, 0.98] × [0.04, 0.96]`), текстуры `ExplorerToken_Albedo.png` и `ExplorerToken_Mask.png` (`512×512`), превью с обеих сторон (`preview-front.png`, `preview-back.png` — без зеркальности), иконку `ExplorerToken_Icon.png` (`128×128` RGBA, `7311` прозрачных / `8806` непрозрачных пикселей) и контрольный лист `icon-check-sheet.png` на светлом и тёмном фоне (`128×128` и `64×64`). В Unity `2019.4.26f1` создан отдельный `ExplorerToken.mat` (`Owlcat/Lit`) и `ExplorerToken.prefab` (`0.2400 × 0.0300 × 0.1800` м).
- **06.1.3 (постоянные GUID и связь с `PathfinderToken`):** две независимые OMM-сборки (`build-1` `219 730` Б, `build-2` `219 748` Б, `artifacts/token-omm/omm-build-report.json`) сохранили постоянные GUID (`c4e8a1b2f3d44a5e8b9c0d1e2f3a4b01` префаб, `...02` материал, `...03` префаб иконки). В `src/Token/Entry.cs` добавлен `TokenVisualComponent` с `PrefabLink` и привязка `m_Icon` из OMM-пакета (с откатом на `Agate.Icon` без OMM). В живой WotR `2.7.0x` (`PID 3488`, попытка `local-run-024`, MVID `6118504d-25a6-4d8d-b87c-b324aea26d84`, `artifacts/token-omm/ingame-link-report.json`) `ResourcesLibrary.TryGetResource<GameObject>` разрешил `TokenVisualComponent.Prefab.AssetId` из `PathfinderTokenAssets_content` (`130` треуг., `0.240×0.030×0.180`, `Owlcat/Lit supported=True`, `baseMap=ExplorerToken_Albedo:512x512`, `magenta=0`, снимок `explorer-token-ingame.png`), `PathfinderToken` получил иконку `ExplorerToken_Icon:128x128`, а ванильный `Agate` не изменён (`Agate:4096x4096`, `sameIcon=False`).
- После всех запусков `Wrath.exe` закрыт, `OwlcatModificationManagerSettings.json` восстановлен побайтово по SHA256, `Mods`/`Params.xml`/Steam Cloud (`Change 336`, `295` слотов) не изменены. Все регрессионные офлайн-тесты (`TokenTests`, `SaveTests`, `ScenarioTests`, `McpTests`, `StoryTests`, `Client.dll test`) пройдены с кодом `0`.
- Ограничения: у базового `BlueprintItem` нет штатного 3D-префаба на земле (`DroppedLoot` использует `DroppedLootBag`), поэтому в сцене (`06.2.1`) жетон инстанцируется отдельным объектом из `TokenVisualComponent.Prefab`. Визуальная проверка инвентаря и сцены в партии с контрольной поломкой текстуры/бандла относится к [06.2.1](../tasks/06.2.1.md) и [06.2.2](../tasks/06.2.2.md). Следующий шаг — [06.2.1](../tasks/06.2.1.md).

## 2026-12-16 · 06.2 · Жетон в области и инвентаре

[Повторение в PowerShell 7](ASSETS.md) · [Снимки](../tasks/06.2.1.md) · [Перезапуск и удаление](../tasks/06.2.2.md)

Два самостоятельных запуска WotR 2.7.0x через Steam с одной сборкой PathfinderToken (MVID d08f707c-d55c-48c3-b509-34467ad48bc0) и двумя изолированными копиями результата сценария 03. В обоих запусках до grant уже был один жетон. Проверены состав партии, область, деньги, обе локализации, неизменность количества после повторной команды и фильтр по названию. Сохранение не записывалось.

| Процесс | Кадр сцены / команда снимка инвентаря | Каталог под artifacts/token-omm |
| --- | --- | --- |
| 35136 | 1248 / 1487 | visual-local-run-025 |
| 25528 | 1303 / 1546 | visual-local-run-026 |

- **Инвентарь** — inventory.png и inventory-detail.png. В первом слоте видна иконка с синим полем и красным флагом. ExplorerToken_Icon 128×128, ванильный Agate остался отдельным спрайтом. TokenFrames.ps1 отклонил старый снимок с агатом и повторную подачу одного PID.
- **Сцена** — scene.png и scene-detail.png. Ориентация флага, отверстия и выреза, три штриха на обороте совпадают с превью Blender. Учитывается цвет освещения области. 130 треугольников, 0,240 × 0,030 × 0,180 м, Owlcat/Lit, ExplorerToken_Albedo 512×512, magenta=0 оба раза. Отдельные экземпляры префаба живут один кадр. Мешок выпавшей добычи не изменён.
- **Контроль текстуры** — на отдельной копии материала в обоих процессах получен blocked / missing_base_map. Затем исходный материал загружен успешно. Проверка цветов привязана к контрольному расположению интерфейса и камеры.

### Контроль неполной установки

При первой попытке (PID 31480) копирование только файлов потеряло пустой каталог Assemblies. По журналу OMM применение мода прервалось до LoadBundles. Попытка получить иконку отсутствующего бандла также выбрасывала исключение до регистрации PathfinderToken. Этот запуск отклонён. В исправленном сценарии сохраняются Assemblies, Blueprints, Localization и Bundles, исключён только файл PathfinderTokenAssets_content. При отсутствии файла Token проверяет список бандлов владельца, сохраняет регистрацию предмета с Agate.Icon и пишет диагностику. Исключение при загрузке иконки также обрабатывается в TryLoadCustomIcon.

Повтор в новом процессе (PID 27948, MVID 87218a4c-f416-46af-8a44-9b4ffa0b8794) прошёл. В меню получен blocked / bundle_missing с путём PathfinderTokenAssets/Bundles/PathfinderTokenAssets_content и GUID префаба. В Player.log есть регистрация с fallback:Agate. Команды load не было. Временный пакет удалён по списку файлов после проверки SHA256. Отчёт в artifacts/token-omm/missing-bundle.json.

### Приёмка итоговой DLL

С тем же MVID 87218a4c-f416-46af-8a44-9b4ffa0b8794 после отрицательного теста выполнены два холодных запуска полного пакета. Снимки сверены визуально и через TokenFrames.ps1. Оба раза в копии один предмет, правильная иконка, обе стороны видны, 130 треугольников, Owlcat/Lit, 512×512, magenta=0, контроль missing_base_map пройден.

| PID | Сцена / инвентарь | Каталог под artifacts/token-omm |
| --- | --- | --- |
| 10468 | 1184 / 1424 | visual-local-run-027 |
| 23680 | 1338 / 1584 | visual-local-run-028 |

Оригиналы сохранений и Steam Cloud (Change 336, 295 слотов) без изменений во всех шести сессиях. Wrath закрыт, run.json отсутствует, PathfinderBridge и PathfinderToken убраны из Mods. Настройки OMM и Params.xml совпали с исходными по SHA256. В Params.xml после автоматического отката осталось только изменение LastUpdateCheck. После проверки разницы восстановлена исходная копия, версия с обновлённой датой сохранена в последнем журнале.

Итог по сравнению before.csv первого и after.csv последнего сеанса — изменились 15 файлов сторонних модов. Это четыре кэша ManyModsPerformanceFix, журналы BardBouzouki и SingingBlade, шесть файлов ToolOutput EbonsContentMod и два LocalizationPack.json (ExpandedContent, TabletopTweaks-Core). Их не откатывали. DLL и манифесты модов совпали. Пройдены TokenTests, SaveTests, ScenarioTests, McpTests (после закрытия игры), StoryTests и Client.dll test. Этап 06 закрыт. Следующий шаг — [07.1.1](../tasks/07.1.1.md).

## 2026-12-16 · [04.3.1](../tasks/04.3.1.md) · Аудит MCP

До исправления изолированный RunToken с maxAttempts=2 и первым тайм-аутом вернул через pfkit_wait статус infrastructure_failed, timedOut=false и runnerAlive=false при уже начавшейся сборке второй попытки. Исправлена публикация индекса между попытками. После повторного подключения тот же процесс дошёл до passed. В отчёте первой попытки сохранилась ошибка. Проверены также гибель процесса при наличии CANCEL, запрет запуска при сбое записи реестра, повтор после удаления копии, конфликт конфигураций и неверный SHA256.

Живая приёмка через локальную запись pathfinder-toolkit в Steam и WotR. Доказательства хранятся локально в artifacts/mcp/live-accept-20261216-181609.json.

- Сценарий local-run-029 завершился за 612 с. При жёстком обрыве stdio во время control новый клиент получил прежний PID и reused=true. Зафиксировано 22 тайм-аута ожидания без отмены. Одна попытка, passed, cleanup=true, новых исключений 0. Шесть фактических значений 0, 0, 1, 1, 1, 1 совпали с ожиданиями. Получены inventory.png и ZIP, хеш ZIP сверён с отчётом.
- Сценарий local-run-030 отклонил отмену другим владельцем (forbidden). После отмены владельцем получены cancelled и cleanup=true за 65 с. После теста нет Wrath, активного прогона, bridge/run.json и временных папок модов. Контроль оригиналов пройден, SHA256 манифеста Steam Cloud совпал, ChangeNumber 336, слотов 295.
- Полный игровой цикл начался до последних правок валидации JSON-RPC и сборки. Второй запуск собрал только Bridge и Client перед отдельной сборкой Token. Итоговая DLL прочитала оба игровых результата через status, wait и report. Повтор после ошибки и аварийное завершение исполнителя проверялись только на изолированном стенде. Конфигурация пользователя проверялась без изменения, установка и откат — на временных файлах.
- Воспроизведение из корня в PowerShell 7 — dotnet build PathfinderToolkit.slnx -c Release (0 ошибок и предупреждений), dotnet src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll test, ./checks/McpTests.ps1 (включая три отчёта этапа 03), ScenarioTests, TokenTests и SaveTests. McpConfig.ps1 verify подтвердил шесть инструментов в проектном и локальном конфигах. Для живого повтора при открытом Steam и закрытой игре запусти ./checks/McpLiveAccept.ps1 -SaveId $saveId с проверенной исходной копией по [инструкции](MCP.md). Следующий шаг — [07.1.1](../tasks/07.1.1.md).

## 2026-12-16 · [05.3.1](../tasks/05.3.1.md) · Аудит сюжетных копий

В StoryRun код выхода сравнения двух веток игнорировался. И ошибка чтения, и штатные различия давали код 1. В выдаче StoryProbe есть состояния квестов, но нет состояний всех целей. Теперь compare различает ошибку и расхождение. Сценарий сверяет хеши, квесты и цели с базой и между ветками до следующих игровых сеансов. Повтор должен совпасть по всем сравниваемым полям. При загрузке также сверяются GameId и состав группы.

Сверены Answer_0237 и Answer_0241 в локальном дампе и методы DialogController.SelectAnswer и EtudeStatus.CheckCondition в декомпиле WotR. На данных live-local-run-020 повторно проверены рецепт, исходная копия, три результата и события пяти сеансов. Герой, группа, деньги, область и ID прохождения совпали с входами. После холодной загрузки в журналах 9 и 8 ответов, целевой ответ присутствует только в положительной ветке. На 122 квестах и 673 целях во всех трёх сравнениях 0 изменений. Все 15 отличий между ветками совпали с исходным отчётом. Повтор отрицательной ветки дал 0 отличий. Новые отчёты локально в artifacts/story-tests/audit-c6816ed395b646769d3b27cc8373f59d.

Сборка dotnet build PathfinderToolkit.slnx -c Release прошла без ошибок и предупреждений. ./checks/StoryTests.ps1 прошёл, включая изменение одной цели, одинаковые ветки, отказ при повреждении архива, запрет автосохранения и записи поверх входа. Скрипты разобраны парсером PowerShell. Пять новых игровых сеансов не запускались. Для полной живой проверки см. [STORY.md](STORY.md). Следующий шаг — [07.1.1](../tasks/07.1.1.md).

## 16 декабря 2026 · 07 · Kingmaker

[Сопоставление API и инструкция](KINGMAKER.md). Сборки Bridge разделены по играм, общий Client.dll идентифицирует процесс, проверяет ответ и набор команд. В Kingmaker встроенный DefaultJsonSettings задаёт OptInContractResolver. Первые запросы теряли поля даже при смене транспорта. Оставлен исходный именованный канал с отдельным JsonSerializer. Для SavesStorageAccess.Upload указана точная сигнатура. При LoadRoutine блокируется техническая перезапись заголовка с LoadedTimes, изначально прерывавшая загрузку. Идентификаторы участников извлекаются из m_UniqueId. Неудачные прогоны в приёмку не включены.

- Пустой профиль Kingmaker 2.1.7b, PID 24296. Ноль слотов, load → empty_or_missing_dlc, grant → unsupported_command, cancel → cancelled, следующий status → menu_ready. Сейв WotR был отклонён до импорта. Повторяемый тест в SaveTests.ps1.
- PID 34568, шаблон основной кампании и область проверены до загрузки. Запрос с неверной целью заблокирован. В отдельном SaveManager при заполненном лимите выбран старейший автослот своего прохождения. Запись через SaveRoutine заблокирована. Проверка использует метаданные в памяти и не перезаписывает реальные автосейвы.
- На копии ручного сохранения квест Quest_FirstSteps остался Started. Цель Obj_1-GoOut прошла Started → Completed через QuestBook.CompleteObjective. Игра записала Manual_2_PFKITRESULT.zks. После холодной загрузки PID 33020 цель Completed, герой, партия, область, деньги и идентификатор прохождения совпали. Отчёт artifacts/kingmaker/bridge/quest-local-run-031.json.
- Хеши оригиналов обеих игр и файлов Steam Kingmaker по двум локальным аккаунтам совпали. Тестовые профили и кэш Areas перенесены в локальные журналы. При сохранении Bag of Tricks создал Manual_2_PFKITRESULT.xml в Mods. Файл перенесён в отчёт после проверки манифеста, повторная очистка безопасна. В SaveTests.ps1 проверен отказ при изменении XML. Исходный Params.xml Kingmaker восстановлен по хешу после сверки автоматического изменения даты и четырёх новых стандартных записей UMM. Сторонние журналы, кэши и настройки DataViewer не откатывались. KingmakerLastAzlantiPreserver требует UMM 0.33.0 и на установленной 0.32.4 не активировался. Сценарий использует обычную ручную копию.

### Возврат в WotR и закрытие 07

Без смены Client.dll (SHA256 E4D870C9…E562F75) выполнен ReadOnly-контроль WotR 2.7.0x, PID 35636. Предыдущий процесс Kingmaker 33020 вернул offline / missing, его адаптер — offline / no_session. В WotR выбран один тестовый слот, проверены герой, шесть участников, область, прохождение и деньги, получен area_ready и отказ unsupported_command на quest_complete. Отчёт artifacts/bridge/local-run-032/wotr.json, рядом previous-client.json.

Итоговая сверка с началом этапа — 408 файлов с теми же путями и SHA256 (сохранения обеих игр и локальные данные Steam Kingmaker). Манифест WotR Change 336, 295 слотов, без изменения хеша. Обе игры закрыты, тестовые DLL убраны, рабочие профили архивированы, оба Params.xml совпадают с исходными. Изменения вне сохранений оставлены как есть. У Kingmaker это девять путей сторонних модов, включая настройки Bag of Tricks, DataViewer и KingmakerCPUFix, у WotR — 19 файлов кэшей, журналов, локализаций, ToolOutput и UserSettings. В логе Kingmaker также присутствует NullReferenceException в BugReportCanvas.OnEnable. Эти сторонние проблемы не входили в этап.

Сборки Client, Kingmaker и Bridge успешны. Пройдены Client.dll test, SaveTests, ScenarioTests, McpTests и TokenTests. Этапы 00–07 завершены. Новых задач в текущем плане нет.

## 17 декабря 2026 · Планирование этапов 08–10

В [план](../ROADMAP.md) добавлены 18 карточек по трём направлениям. В основе конструктора лежат проверенные сценарии WotR и действующий протокол MCP. Для браузера сверены примеры форматов локальных дампов обеих игр. Для боевой проверки выделены отдельные шаги наблюдения, исполнения и сверки эффекта.

Первая карточка — [08.1.1](../tasks/08.1.1.md). Подготовку данных можно начать с [09.1.1](../tasks/09.1.1.md) и [10.1.1](../tasks/10.1.1.md). Новые функции не реализовывались, игровые прогоны не выполнялись.

## 2026-12-17 · План базы знаний для агентов

В [дорожную карту](../ROADMAP.md) добавлены 25 карточек. [Доступ к данным](../stages/11-discovery.md) охватывает API, единый поиск, MCP, навыки и обновление. [Предметные запросы](../stages/12-knowledge.md) охватывают механики, персонажей, ресурсы и сравнение игр. [Диагностика](../stages/13-quality.md) включает рецепты, проверки, анализ профиля и прогон модификации.

После обновления реестра проверка Progress подтвердила 86 карточек, 43 завершены. Старт отдельной очереди — [11.1.1](../tasks/11.1.1.md). На этом шаге выполнено планирование. Игровые проверки не запускались.

## 2026-12-17 · 11.1.1 · Карта индексов

[Исследование](../tasks/11.1.1.md) завершено. [Две карты и команды CLI](INDEXES.md) фиксируют снимок 17 декабря, Graphify 0.9.130, схему графов 1 и отпечатки SQLite при user_version 0. Выполнено «py -3.13 checks/IndexSurvey.py --check-missing». В artifacts/indexes получены KM.json и WOTR.json, а также два отчёта с суффиксом -offline. Из 7 и 8 доступных источников исключена только временная копия story в каждой игре. Остальные 6 и 7 записей совпали.

Fireball имеет один GUID и разные пути к списку заклинаний. Два поиска RuleAttackRoll совпали с исходниками каждой игры. Локализация и сюжетный поиск вернули один GUID для каждой контрольной реплики. Связь Answer_0218 с PlayerIsAeon подтверждена как условие. Версия базы не удостоверяет версию игровой DLL. Игра не запускалась. Следующая карточка этой очереди — [11.1.2](../tasks/11.1.2.md).

## 2026-12-18 · 11.1.2 и 11.1.3 · Метаданные и поиск API

Выполнено `py -3.13 checks/MetadataSurvey.py`. На четырёх изолированных DLL совпали списки типов PEReader и dnlib 3.1.0 и числа методов. [Версии, SHA-256, контрольные примеры и команды](INDEXES.md). Повреждённый PE отклонён с BadImageFormatException.

Построены базы версии 1 через api.build для обеих игр. Повторить через `py -3.13 src/Metadata/api.py KM build` и аналогично для WOTR. Kingmaker — 109 DLL, 29 725 типов, 398 582 члена. WotR — 204 DLL, 48 689 типов, 668 020 членов. integrity_check успешен.

`py -3.13 checks/ApiCheck.py` — KM PASS, WOTR PASS. Проверены уникальность ID, два конструктора RuleAttackRoll, точный поиск и вымышленная сигнатура, закрытый метод, объявления GetRuleTarget в базовых классах, расхождение версии исходников, отсутствие и изменение DLL. Временные базы из Assembly-CSharp после сбоя пересборки сохранили хеш и результаты поиска. Хеш базы другой игры не изменился. Игры не запускались. Ссылки только на проверенные объявления типов, соответствие тел методов не установлено. Следующий шаг — [11.2.1](../tasks/11.2.1.md).

## 2026-12-18 · 11.2.1–11.3.1 · Единый поиск и обновление

[Команды и зависимости](DISCOVERY.md) · [Контракт MCP](MCP.md). Локальные схемы из [карты 11.1.1](INDEXES.md), API SQLite 1, ответ discovery 1, Python 3.13. Release собран без ошибок и предупреждений. Игры не запускались.

- 11.2.1. После `dotnet build PathfinderToolkit.slnx -c Release` выполнены `py -3.13 checks/ApiCheck.py` и `py -3.13 checks/DiscoveryCheck.py --cli`. В обеих играх «Огненный шар» ведёт к 2d81362af43aeac4387a3d4fced489c3 с разными файлами. Контроль RuleAttackRoll вернул сигнатуру. Проверены входящие ссылки, страницы, пустой результат и недоступная сюжетная база.
- 11.2.2. `py -3.13 checks/DiscoveryCheck.py` сравнил полные ответы CLI и MCP для трёх параллельных запросов в каждой игре. Исправлено наследование stdin при запуске Python. Проверены отказ для путей и неверных параметров, отмена и последующий запрос, 10-секундный тайм-аут на медленном тестовом обработчике, отключение и переподключение. `dotnet src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll test` и `./checks/McpTests.ps1` прошли, включая три прежних отчёта, установку и восстановление временной конфигурации.
- 11.2.3. По инструкции из родительского AGENTS.md выполнены команды из памятки в AbilityPanelResize и SingingBlade. Оба проекта ориентированы на WOTR. Получены 14 результатов по тексту и 9 по классу в каждом каталоге. Контроль KM с --source libs вернул partial и missing. Проверен запуск CLI, отдельные сессии ИИ не создавались. Ссылки добавлены в общие AGENTS.md и CODEX.md, семь навыков и исходную памятку owlcat-modding. Исходные копии в artifacts/discovery-instructions.
- 11.3.1. Для KM и WOTR выполнено `py -3.13 -B src/Metadata/refresh.py ИГРА --apply`. Снимки KM 59481c5e и WOTR e5a2429f, 64 009 и 110 401 ключ перевода, 46 314 и 106 314 сюжетных объектов. Повтор обеих сборок вернул пустой план. `py -3.13 -B checks/RefreshCheck.py` на временной копии KM проверил замену реальной реплики, пересборку двух зависимых баз и графов, чтение прежнего текста после имитации отмены, отказ при изменении входов, блокировку, повтор и восстановление предыдущей ревизии. Порядок сборки исправлен после проверки с переставленными зависимостями. Для больших деревьев отслеживаются путь, размер и время. Если внешние базы отстают от дампа или исходников, обновить соответствующий экспорт по карте и повторить --apply.

Этап 11 завершён. Далее в очереди базы знаний — [12.1.1](../tasks/12.1.1.md).

## 2026-12-18 · 12.2.1 · Досье спутников

[Инструкция](COMPANIONS.md) · [Автопроверка](../checks/CompanionCheck.py). Вне очереди по запросу пользователя. Локальные снимки KM 59481c5e и WOTR e5a2429f, schema discovery 1. Выполнены `dotnet build src/Client -c Release`, `py -3.13 -X utf8 checks/CompanionCheck.py`, `dotnet src/Client/bin/Release/net8.0-windows/Client.dll companion KM Амири`. Для пакетной сборки повторить с --all отдельно для обеих игр. Доступны 17 досье KM и 24 WOTR, включая DLC и временных участников.

- KM. Основной юнит Амири b3f29faef0a82b941af04f08ceb47fa2. Четыре задания, включая «Покажи, чего стоишь», 317 явных реплик с учётом вариантов. Conf_AmiriRefusal содержит Speaker.Blueprint. ArmagBreaksSword меняет AmiriPartFinished через UnlockFlag. Проверено открытие «Логова Потрошилы».
- WOTR. Основной юнит Камелии 397b090721c41044ea3220445300e1b8. Пять заданий с поручениями и DLC, 433 явные реплики. Две цели открывают особняк Гвермов. В CamelliaRedHanded ответы 0070 и 0072 запускают PreStart. В CompanionDialogues/Camelia проверены ShowConditions ответов 0052 и 0060, включая противоположное Not для HadSex, PcMale, Chapter03 и PreStart. Cue_0062 запускает CamelliaRomance_Start. Использование NoSpeaker и Not сверено с DialogSpeaker.cs и Condition.cs обеих игр.
- В локальном Chrome через Playwright открыты все 41 ссылки оглавления, проверены разделы реплик и романа. У 15 есть группы активации или изменений отношений. На Камелии и Амири дополнительно проверены переход к корню, условия, поиск, форма обращения, история, локации и ширина 390 пикселей. Содержательная приёмка ограничена двумя контрольными персонажами. Сохранения и игры не открывались. Общая очередь этапа продолжается с [12.1.1](../tasks/12.1.1.md).

## 2026-12-18 · 12.2.4–12.2.5 · Досье и пути романов

- Снимки Kingmaker 59481c5e697a45079cf6bd6158039831 и WotR e5a2429f3b12424a9f62b7a6f69a8a2f. Сборка Client Release без ошибок и предупреждений. CompanionCheck.py прошёл для Амири и Камелии. После обновления шагов повторена сверка CompanionAudit.py по [инструкции](COMPANIONS.md). У 19 досье KM и 28 WotR проверены юниты, явные говорящие, сцены, тексты, связи, цели, открытия и финальные записи. 16 маршрутов и пять встреч, суммарно 138 шагов и 479 привязок к записям с удалением повторов внутри досье. Итоги в локальном artifacts/companions/audit.json.
- Проверка Chrome через Playwright по file URL. Из оглавления открыть все 47 ссылок, поменять форму обращения, проверить число записей каждого шага, перейти по первой ссылке каждого шага и вернуться. Проверены фильтр по 16 романам, поиск Камелии, меню и квесты при ширине 390, загрузка без PNG. Локально есть 44 портрета, три встречи используют орнамент.
- Проверка статическая. Игры и сохранения не открывались. Выборка по именам и каталогам может пропустить косвенные привязки. Проверка GUID и условий не доказывает достижимость, порядок событий и все сочетания концовок. В общей очереди этапа остаётся [12.1.1](../tasks/12.1.1.md).

## 2026-12-18 · 13.3.1 и 12.2.6 · Сравнение сохранений и романы

- [Как повторить](COMPANIONS.md). Client Release собран чисто. Node.js 24.19.0, Python 3.13, форматы CompatibilityVersion 1 для KM и 2 для WotR. Снимки базы те же, что в 12.2.4. Сверены BlueprintRomanceCounter, EtudesSystem, Etude.IsPlaying, EtudeStatus и условия диалога по локальному коду игр.
- Client save-diff WOTR на копиях local-save-021 и local-save-022 показал 10 различий, включая RomanceCount 1 → 0 и три привязки к FlagInRange, в том числе KTC_Jealousy. Этюд ArueshalaeRomance_Active изменился с Playing на Completed. Проверка ShowConditions для 110f4150cd4aeba469b20663a386d581 в [SaveStory.cjs](../checks/SaveStory.cjs) совпала с наличием и отсутствием ответа в positiveColdAnswers и negativeColdAnswers ранее записанного прогона Bridge local-run-020, WotR 2.7.0x. Воспроизведены выбранный ответ о дружбе и альтернативный вариант в копии с активным романом.
- Сравнены две копии KM. На контрольных данных отклонены архив с повреждённым player.json, неверный хеш, чужая игра и разные версии. Повторный контроль SHA256 при подмене результата хеширования прерывает сравнение. До и после проверки совпали хеши 11 копий WotR и 2 KM.
- В локальном Chrome через Playwright проверены 16 веток с загруженными копиями, перестановка двух файлов, сброс, переход по портрету, узкое окно 390 px, отказ при ошибочном выборе игры и повреждении архива. Проверены 47 страниц и навигация по 138 шагам, CompanionAudit.py прошёл.
- Новых запусков игр не было. В KM доступные копии относятся к прологу. Для поздних романов KM нет проверки в игре. Советы о пропусках основаны на привязанных ответах, сценах и главе. Подтверждённый заменяющий ответ есть для контрольной развилки Арушалай. Остальные варианты требуют проверки по условиям сцены. Сохранения не редактируются. Далее по общей очереди 08.1.1, по базе знаний 12.1.1.

## 2026-12-18 · 08.1.1 и 08.1.2 · Рецепты и предварительная проверка

- [Команды и схема](RECIPES.md). Обе схемы и пары файлов проверены Draft 2020-12. При 5 вместо 6 участников первое расхождение ожидается на check-count. В проверке героя и области оба условия читают один и тот же снимок.
- Сборки Release для Mcp, Client и Bridge прошли без предупреждений. [RecipeTests.ps1](../checks/RecipeTests.ps1) собрал и повторно проверил два плана, отклонил 21 ошибочный вход, включая подмену архива и ревизии, повтор поля, ссылку вперёд, занятую запись token, конфликт ID и выход через junction. На отказах тестовый исполнитель не запускался. Планы и коды в artifacts/recipes/preflight/4e4b09b2dfc841f98fa321982cb5e912.
- Оба примера прошли preview и verify на ручной копии WotR local-save-021, совпадение SHA256 проверено после чтения. Ожидания в примерах вымышлены. McpTests.ps1, SaveTests.ps1 и ScenarioTests.ps1 прошли. Игру не запускали. Сравнение с ответом работающего моста и восстановление сеанса — [08.2.1](../tasks/08.2.1.md).

## 2026-12-18 · 08.2.1 и 08.2.2 · Рецепты WotR через CLI и MCP

- [Исполнитель](../checks/RunRecipe.ps1) проверяет отпечаток до открытия игры. В первом прогоне local-run-033 сравнение партии прошло, но изменения логов, кэшей и локализаций модов помешали подтвердить очистку. После сверки с правилами BridgeReport отдельно проверяются DLL, Info.json, тестовые моды, слоты и манифест Steam. Полный список различий сохранён локально. Повтор local-run-034 дал 6 из 6, один исходный слот и cleanup=true.
- CLI и stdio MCP на WotR 2.7.0x дали одинаковые проверки партии (local-run-034 и local-run-035) и героя с областью (local-run-036 и local-run-037). После принудительного отключения stdio повтор вернул прежние runId и PID. Другой запуск получил busy. В local-run-038 шаг check-count показал ожидаемые 7 и фактические 6, статус assertion_failed. Отмена при загрузке local-run-039 завершилась cancelled. Все шесть отчётов подтвердили очистку.
- На итоговой сборке повторно проверены совпадение обоих preview с четырьмя игровыми отпечатками и полные ответы pfkit_report двух клиентов по восьми запускам. Старый token local-run-029 читается как passed с cleanup=true. Локальная сводка без имён и содержимого сохранений лежит в artifacts/recipes/live-local-run-040/08.2.2-reports.json.
- Отдельный новый token local-run-041 завершился infrastructure_failed на контрольном запуске. При первой попытке восстановления игра ещё работала, cleanup=false. После выхода процесса проверена принадлежность сеанса local-run-042 и выполнен Bridge.ps1 restore. 295 слотов и облачный манифест сохранены. В delta.csv только JSON, LOG и TXT, защищённых изменений нет. Исходный отчёт сохранён без правок. Для [08.3.1](../tasks/08.3.1.md) остаётся проверить живой token повторно через RecipeLive.ps1 с -Cases token. После возобновления 08.2.2 игру заново не запускали.
- Повторить без игры из корня проекта в PowerShell 7. Сборка `dotnet build src/Mcp -c Release` без предупреждений. Встроенный `dotnet src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll test`, [McpTests](../checks/McpTests.ps1), [RecipeTests](../checks/RecipeTests.ps1) и [RecipeStepTests](../checks/RecipeStepTests.ps1) пройдены. Проверены типы и ограничения каталога, preview без резервирования, повтор ключа при удалении рецепта из каталога, конфликты аргументов, конкурент, отмена и старый протокол. В каталоге отклонён 21 некорректный запрос без запуска игры.

## 2026-12-18 · 08.3.1 · Полная игровая приёмка

- Повтор token local-run-043 дошёл до записи контрольного слота и выявил commit_failed. Копия local-save-021 уже имела имя PFKITRESULT. Декомпиль WotR SaveManager.CreateNewSave вызывает MakeNameUnique, который возвращает PFKITRESULT 1 при совпадении имени. Старый OnlyNewSlot отклонял такой SaveInfo. SaveProfile теперь допускает ровно ожидаемое имя разрешённого объекта и соответствующий суффикс нового файла. SaveCycle и StoryRun распознают Manual_*_PFKITRESULT_1.zks. Исходный слот не меняется. Сбой local-run-041 произошёл ещё до готовности меню, причина выхода процесса не установлена. Пробный запуск на прежней копии local-run-044 отменён с cleanup=true перед повтором на исправленной сборке.
- Финальная серия на проблемной копии local-save-021 прошла полностью. WotR 2.7.0x, Bridge 0.2.0.0, SHA256 300D765323C5CC5ACD9E8FD6F9F2AD0F6196AD4EA5A094589F1E1D41EC77E97C. Сборка неизменна во всех девяти процессах.

| Случай | runId | Результат |
|---|---|---|
| token | local-run-045 | passed, 0 → 1 → 1 после холодной загрузки |
| party-cli | local-run-046 | passed, 6 из 6 |
| hero-cli | local-run-047 | passed, герой и область |
| negative | local-run-048 | assertion_failed, check-count, 7 против 6 |
| party-mcp | local-run-049 | passed, переподключение с тем же runId и PID |
| hero-mcp | local-run-050 | passed, совпадение с CLI |
| cancel | local-run-051 | cancelled при загрузке, cleanup=true |

- token использовал три сеанса local-run-052, local-run-053 и local-run-054. Контроль и выдача записали Manual_2_PFKITRESULT_1.zks. Проверены повтор выдачи, русская и английская локализации, иконка, скриншот и пакет. Новых исключений относительно контроля нет. Два рецепта не выполняли запись.
- Для всех девяти журналов не найдено различий защищённых файлов DLL, Info.json и каталогов временных модов. Облачные манифесты совпали. После серии повторно вычислены хеши всех 303 оригинальных слотов и сверены с начальным состоянием. Процесс игры завершён, активного run.json и временных модов нет. Полные ответы pfkit_report совпали через CLI и stdio для всех семи runId. Локальный протокол без имён сохранён в artifacts/recipes/live-local-run-055/acceptance.json.
- Release Bridge и Kingmaker собраны без предупреждений. SaveTests, ScenarioTests, McpTests, RecipeTests, RecipeStepTests, StoryTests и встроенные тесты MCP пройдены. Повторить игровую серию командой `./checks/RecipeLive.ps1 -SaveId $saveId -Cases token,party-cli,hero-cli,negative,party-mcp,hero-mcp,cancel` с проверенной ручной копией WotR. Kingmaker собран, живая проверка его сохранений в рамках этапа 08 не проводилась.

## 2026-12-18 · План инструментов для разработки спутника WotR

Добавлены 43 задачи, включая реестр и анализ проекта в этапе 13. Первая игровая цель — [найм и холодная загрузка](../tasks/18.2.1.md). Этапы 14–22 описывают запланированные эксперименты и разработку. Статус исполнения смотреть в [реестре](../tasks/README.md).

## Пересмотр объёма Toolkit и прототипа WotR

В [плане](../ROADMAP.md) выделены семь задач ядра и четыре задачи прототипа. Остальные 62 открытые задачи необязательны. Для 18.2.1 снята зависимость от 15.1.3, допускается ручной выбор реплик. Статусы выполнения не менялись. Проверка структуры — ./checks/Progress.ps1. Игровых изменений нет.

## Реестр и оценка пользы

Добавлены отметки обязательности, группы и тира. Оценены все 62 необязательные карточки для сценария с одним спутником. Рейтинг не влияет на зависимости. Проверка и повторная генерация описаны в [правилах](CARDS.md).

## 2026-12-19 · 09.1.1 · Карта форматов

[Методика и поля](BLUEPRINTS.md). Заголовки WotR — 236 661 за 33,51 с, KM — 85 308 за 33,92 с. В KM подтверждены восемь пустых идентификаторов и два определения одного GUID. Вручную сверены Bless → BlessBuff, FighterClass, ответы, цепочка Answer_0218 и Recruit Ульбрига до границы с кодом. Проверены шесть синтетических документов и две ожидаемые ссылки. Локальные отчёты и скрипт в artifacts/blueprints. Это выборочная проверка содержимого и полный обход заголовков, без запуска игр.

## 13.1.3 · Реестр идентификаторов WotR

[Инструкция и версия входов](BLUEPRINT_IDS.md). У PathfinderToken 0.1.0 использован прежний GUID. В сборку добавлены реестр, базовая версия и генерация констант, входы копируются в снимок Token.ps1. BlueprintIdTests — 13 успешных проверок сборок, включая ожидаемые ошибки, и проверка констант в DLL. TokenTests — PASS, включая контроль неудачных сборок, упаковку и MVID. Исходники тестовых изменений изолированы в artifacts/blueprint-id-tests. Игру не запускали. Для повторения запустить ./checks/BlueprintIdTests.ps1 и ./checks/TokenTests.ps1.

## 13.1.1 · Каталог рецептов

[Каталог](MOD_RECIPES.md) связывает бафф, вставку ответа и Harmony с источниками и уровнем подтверждения. ./checks/ModRecipeCheck.ps1 прошёл. Версия игрового примера PathfinderToken 0.1.0, WotR 2.7.0x. Новые игровые испытания не проводились.

## 09.1.2 · Снимки блюпринтов формата 1

[Воспроизведение](BLUEPRINTS.md). Python 3.13 под Windows, обе сборки запущены параллельно. Время включает повторное хеширование, пик рабочего набора процесса измерен через PeakWorkingSet64 с опросом каждые 250 мс. Версии игр по экспорту неизвестны.

| Игра | Ревизия, начало SHA-256 | Разобрано / найдено | Время | Пик, МиБ |
|---|---|---:|---:|---:|
| WOTR | bb9f6214c007 | 236 661 / 236 661 | 131,04 с | 54,2 |
| KM | d092aa838143 | 85 300 / 85 308 | 42,07 с | 50,7 |

У KM восемь файлов без GUID, оба BoonTest с общим GUID сохранены. В двух базах проверены путь и русский и английский тексты Bless. Читаются локализованные поля верхнего уровня. При первом запуске исправлено открытие SQLite URI с пробелами. Повторные сборки вернули current. Локальные результаты в artifacts/blueprints. BlueprintIndexTests.py прошёл, включая отмену с побайтовой сверкой предыдущей базы, повтор, удаление, изменение источника, повреждённый JSON, junction, смену схемы и исчезновение перевода. Все пять групп StoryTests прошли. При отмене актуальность предыдущего снимка до verify помечается unchecked.

## 09.1.3 · Поиск и переходы через CLI

Python 3.13, [команды](BLUEPRINTS.md). Снимки формата 2 построены заново. WOTR 2861742a340c — 236 661 определение, KM 6e8003d4ad00 — 85 300 определений и 8 пропусков. Ответы сохранены локально в artifacts/blueprints/WOTR-cli.json и KM-cli.json.

Проверены search по GUID, Bless и БЛАГОСЛОВЕНИЕ, get по GUID баффа, refs в обе стороны с --limit 100. В WOTR 16 исходящих ссылок способности и 48 входящих у баффа, в KM соответственно 9 и 19. Путь действия совпал с 09.1.1. Визуальный ресурс исключён. Проверена ссылка ответа о найме на Ульбрига. Медиана шести повторных запросов refs после первой пары — 6,3 мс WOTR и 5,9 мс KM по времени CLI без старта Python. В KM одно имя Bless соответствует в том числе реплике, поэтому проверялся GUID среди одноимённых результатов.

checks/BlueprintIndexTests.py — обе группы прошли. Контрольный граф проверяет цикл, общий дочерний узел, неизвестный GUID, неподтверждённое совпадение, страницы и отклонение старого курсора. Поиск по тексту читает SQLite, время обхода связей на него не распространяется.

## 09.2.2 · Чтение снимков через MCP

Сборка dotnet build src/Mcp/Mcp.csproj -c Release, затем dotnet src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll test, py -3.13 checks/BlueprintIndexTests.py, py -3.13 checks/BlueprintMcpTests.py и ./checks/McpTests.ps1 прошли. Снимки формата 2 из 09.1.3. Локальные файлы artifacts/blueprints/mcp-protocol.json и mcp-tests.log.

74 вызова pfkit_blueprints через свежие stdio-сеансы. Сверены результаты CLI без времени выполнения, неоднозначный GUID KM, неполнота и пустая выдача, лимит, неизвестные параметры, адаптер, ревизия, курсор другой игры, отсутствие базы. Входящие ссылки Ульбрига просмотрены до ответа 632bdcec2fea4adf93a8d95365ca06ef, обратный переход подтверждён по полю Data.OnSelect.Actions[0].Recruited[0].m_CompanionBlueprint. Список процессов Wrath и метаданные runs.json, bridge/run.json и снимков совпали до и после. Игровой прогон не требовался.

## 14.1.1 · Снимок юнитов области

WotR 2.7.0x, Bridge 0.2.0.0. Собрать src/Bridge и src/Client в Release. Для повтора на ручной копии с несколькими NPC одного типа выполнить ./checks/SaveCycle.ps1 -ReadOnly -AreaUnits -SaveId $id по [инструкции](BRIDGE.md). Сверены AreaPersistentState.AllEntityData, EntityDataBase.UniqueId и IsInGame, UnitEntityData.Blueprint, Position, Orientation и IsPlayerFaction. Клиентский тест протокола и сборка Kingmaker прошли.

Первая попытка прервалась при второй загрузке с offline/disconnect. Причина завершения процесса не установлена. После штатного restore повторный цикл прошёл полностью. В обоих процессах по шесть страниц, 185 разных экземпляров, 125 активных, пропусков нет. На главном потоке снимок одного кадра, пять активных NPC с одним GUID. Выбранная запись совпала по всем полям. Для старой ссылки получен stale_snapshot, для неверных запросов instance_missing и invalid_area_request. Локальные доказательства в artifacts/area-retry.log и events.jsonl двух сеансов в artifacts/bridge.

После обоих запусков сверены хеши 303 исходных сохранений и манифест Steam Cloud. Тестовый Bridge снят, активного журнала нет. В каждом повторном запуске сравнение каталога модов дало 26 строк различий в логах, кэше, текстовых файлах и LocalizationPack.json сторонних модов. Эти файлы оставлены в состоянии после запуска. Охват ограничен юнитами загруженной области.

## 14.1.2 · Группа и резерв

WotR 2.7.0x, Bridge 0.2.0.0, протокол v1. Сверены Player.PartyCharacters, Party, RemoteCompanions и AddCharacterToLists, UnitBody.CollectAllSlots, ItemSlot.MaybeItem, PartyCharacterPCView.HasUnit и UnitEntityData. Повторить на ручной копии вне столицы по [инструкции](BRIDGE.md) командой `./checks/SaveCycle.ps1 -ReadOnly -PartyState -SaveId $id`. Сборки Release Bridge, Client, Kingmaker и Mcp прошли. Проверены отказ без ReadOnly и при несовместимых режимах, клиентское различение неизвестного и пустого слотов и наличие команды только в WotR.

Два холодных запуска одной копии. В первом проверены состав и слоты, во втором активная группа читается из Player.Party, питомцы исключены из резерва и слоты подписаны по CollectAllSlots. В обоих случаях ID героя и пяти спутников совпали с сохранением и активными портретами ПК. Восемь спутников в резерве, пропусков нет. У Сиилы в группе 20 занятых слотов, у Ланна в резерве 8. По gameId и instance сопоставлены все 14 персонажей. Совпали GUID, роли, выбранные наборы оружия, занятость и GUID предметов по индексам всех 350 слотов, занято 174. Отчёты хранятся локально в artifacts/bridge/<сеанс>/party-state.json, логи в artifacts/party-live.log и artifacts/party-final.log.

После каждого запуска подтверждена неизменность 303 исходных сохранений и манифеста Steam Cloud. Bridge снят, активного журнала нет. По 30 строк различий в логах, кэшах, текстовых файлах и LocalizationPack.json сторонних модов оставлены как есть. Столица и панель геймпада в игре не проверялись. Ядро принято, 7/7.

## 13.1.2 · Расширение каталога рецептов

2026-12-21. В [каталоге](MOD_RECIPES.md) 11 рецептов. Прошли ./checks/ModRecipeCheck.ps1 и ./checks/ModRecipeCheck.ps1 -LocalSources. WotR 2.7.0x, PathfinderToken 0.1.0. Для внешних примеров зафиксированы префиксы SHA-256 файлов ClutchThief.cs (C459A22BF46F) и AbilityPanelBuildPatch.cs (B695680E2074).

Для каждой игры подставить WOTR или KM в $game и выполнить `py -3.13 -B src/Metadata/blueprints.py $game refs 90e59f4a4ada87243b7b3535a06d0638 --limit 20`. В снимках WOTR 2861742a340c и KM 6e8003d4ad00 ссылка IfFalse на BlessBuff подтверждена, поле m_Buff и Buff соответственно.

./checks/BlueprintIdTests.ps1 подтвердил переименование, отказ при подмене GUID и восстановление на временных копиях. node checks/SaveStory.cjs сопоставил ShowConditions с ответами из архива Bridge на двух копиях сохранений. Нового запуска игры не было. Визуальный результат, повышение уровня и переход между сборками на сохранении требуют отдельной игровой проверки. Исходники WotR не подтверждают совместимость с Kingmaker.

## 18.1.1 · Технический паспорт Камелии

2026-12-21. WotR 2.7.0x, ревизия досье e5a2429f, индекс 2861742a340c. Вручную сверены девять файлов и цепочка обработчиков из [разбора](COMPANIONS.md). На входе Cue_0026 сходятся пути с вопросом о присоединении и без него. В декомпиле прямых вхождений GUID девяти узлов не найдено.

Повторить через `py -3.13 -B -X utf8 checks/CompanionCheck.py`. Прошли проверки Амири и Камелии, в том числе переходы и ссылка Recruit. В Chrome на локальной копии досье проверены открытие раздела по #recruitment, переходы на все девять записей, GUID, пояснения и поиск SwitchToCompanion. Изменение AddToParty на временной копии отклонено при сверке контрольной суммы. Игру не запускали. Наличие объекта сцены, префаб и фактическая смена состава при найме не проверены.

## 18.1.2 · Минимальный состав независимого спутника

2026-12-21. WotR 2.7.0x, Bridge 0.2.0.0, протокол 1, формат сохранений 2, индекс WOTR 2861742a340c. [Выводы, ссылки и команды повторения](TEST_COMPANION.md). Пройдены сборки Release Bridge, Client, Kingmaker, MCP, самотест клиента, проверки отказа без ReadOnly и при несовместимых режимах. Реестр шести GUID прошёл генерацию констант на временной копии. Сверены ссылки на общие ресурсы. Это проект будущей сборки.

Первый просмотр до найма показал GUID спутника у NPC вне отряда. В Camelia_NPC_Level1 найден PretendUnit. После добавления originalGuid повторно загружена первая копия, затем в новом процессе вторая. Подтверждены 20 → 18 юнитов области и 1 → 3 портрета. Обе спутницы появились в составе. У Камелии новый экземпляр в party.json со статусом InParty. Проверка RecruitmentCheck.py прошла, обратный порядок отклонён. Отчёты в artifacts/bridge/<сеанс>/area-state.json и party-state.json, логи artifacts/recruit-initial.log, recruit-0.log и recruit-1.log. Прямой ввод реплик не выполнялся.

После всех трёх запусков сверены хеши 303 исходных файлов и манифест Steam Cloud. Bridge удалён, активного журнала нет. В delta.csv соответственно 34, 30 и 26 строк различий сторонних модов. Логи, кэши, текстовые файлы, Blueprints.json и LocalizationPack.json оставлены в состоянии после запуска. Игровые проверки собственных блюпринтов остаются в 18.1.3 и 18.2.1.

## 2026-12-21 · 18.1.3 · Дозорный в пещере

WotR 2.7.0x, Bridge 0.2.0.0, PathfinderTestCompanion 0.1.0, Release. [Повторение на изолированной копии](TEST_COMPANION.md). Контроль из 18.1.2 на том же ручном сохранении до найма Камелии содержал 20 юнитов. Все 20 совпали по instance, originalGuid, guid, active и playerFaction. Единственное добавление — активный Дозорный первого уровня вне фракции игрока. В копии обнаружены его меч и кольчуга. MakeNpc создаёт новый BlueprintUnit и UnitViewLink, у исходного крестоносца заимствован только AssetId префаба. Неизменность донора проверена по коду создания, без побайтового сравнения в памяти.

Первый холодный запуск завершился LoadGameException в BlueprintUnit.PreloadResources. По декомпилю заполнены четыре пустые ссылки PrefabLink в UnitVisualParams. Повторный цикл прошёл полностью. Player.log показал Spawned и затем Restored с одним instance, именем Дозорный и ссылкой на Greeting. После перезапуска совпали те же пять полей для всех 21 юнитов. В тестовой копии 822 → 823 монеты, в группе один герой. Открытие диалога, английский текст и внешний вид глазами не проверялись.

В каждом из четырёх запусков сверены 303 исходных файла и манифест Steam Cloud. Оба тестовых мода сняты, активного журнала нет. В последней паре delta.csv содержали 33 и 26 отличий, включая логи, файлы сторонних модов, кэши и LocalizationPack.json. Накопившуюся стандартную запись UMM удалил отдельно проверенный блок очистки Bridge с флагом CompanionTest. Хеш Params.xml совпал с исходным. Полный цикл с новым флагом очистки повторно не запускался.

## 2026-12-21 · 18.2.1 · Найм, отказ и полная группа

WotR 2.7.0x, Bridge 0.2.0, PathfinderTestCompanion 0.1.0, Release. [Как повторить](TEST_COMPANION.md). Шесть отдельных запусков. Вызов DialogOnClick.Interact и однократный DialogController.SelectAnswer через Bridge проверяют действие OnSelect. Поход к NPC и физический щелчок мышью не проверены.

| Исходная копия и выбор | Сразу и после запуска нового процесса | Длительность двух сеансов |
|---|---|---|
| Prologue_Caves_1, один герой, «Вступай в отряд» | Два портрета, один Дозорный в группе, InParty в party.json | 166 и 141 с |
| Та же копия, «Нет» | Только герой. В party.json нет Дозорного. Исходный NPC восстановлен в пещере. Обе реплики доступны снова, второй разговор закрыт без выбора | 149 и 141 с |
| AlushinyrraHigherCity, шесть бойцов, «Вступай в отряд» | Шесть исходных портретов сохранены. В резерве было восемь, стало девять. Один Дозорный в состоянии Remote | 183 и 169 с |

В обоих вариантах найма после преобразования NPC получил новый instance. После холодной загрузки его instance совпал с записанным в party.json. Сверены gameId, оба GUID, instance, роль, набор оружия и все слоты по party_state для всего состава. У Дозорного меч и кольчуга. Прежний MeetingNpc отсутствует. На изменённых копиях снимков проверка отбрасывает дубликат, потерю персонажа, подмену instance и потерю экипировки в группе и резерве.

При каждом найме один раз зафиксировано UnitPlaceOnGroundController: data.View is null у удаляемого MeetingNpc. EntityCreationController.ChangeUnitBlueprint передаёт View спутнику до уничтожения исходной сущности. В обоих журналах затем подтверждено уничтожение NPC. После загрузки ошибка не повторилась. Глобальные контроллеры игры не изменялись. При закрытии игры есть исключение CameraRig.OnDisable также в контроле без мода.

После каждого запуска сверены 303 исходных файла и манифест Steam Cloud. Журнал run.json закрыт, обе временные установки сняты, итоговый хеш Params.xml совпал с исходным. В delta.csv по порядку Join, Full, Decline осталось 35/26, 27/26, 27/26 записей изменений во время испытаний, включая логи и кэши модов. Локальные копии и отчёты оставлены в artifacts.

## 2026-12-22 · 18.2.1 · Исправление data.View is null

WotR 2.7.0x, Bridge 0.2.0, PathfinderTestCompanion 0.1.0 Release. В исходных журналах Join и Full после передачи модели и до уничтожения MeetingNpc контроллер размещения обрабатывал прежнюю сущность без View. После Recruit.RunAction мод снимает IsInGame у прежнего NPC, только если он помечен для удаления и уже отдал модель. [Причина и команды повторения](TEST_COMPANION.md). Проверка Assert-CompanionLog выявила дефект в обоих старых журналах найма и приняла четыре старых журнала без него.

На тех же копиях Join (149 и 141 с) и Full (183 и 168 с) подтверждено удаление NPC, во всех четырёх запусках нет ошибки data.View is null. После холодной загрузки совпали состав, экземпляры и экипировка. В party.json подтверждены InParty при двух участниках и Remote при шести участниках и девяти в резерве. Отказ повторно не запускался, этот ответ не вызывает Recruit.

В каждом запуске сверены 303 исходных файла и Steam Cloud. Моды сняты, активного журнала нет. В Params.xml изменилось только время автоматической проверки обновлений UMM LastUpdateCheck. Оставлено актуальное значение. В delta.csv 33/26 и 27/26 записей. Независимое исключение CameraRig.OnDisable при выходе сохраняется.

## 2026-12-22 · 15.1.1 → 15.2.1 → 15.1.2 · Управление WotR

WotR 2.7.0x, Bridge 0.2.0 Release, Wire v1 с полезной нагрузкой control v2. [Запуск и повторение](MCP.md). Пять сеансов на импортированных ручных копиях. Время от снимка файлов до восстановления составило соответственно 176, 180, 182, 192 и 183 секунды.

1. В пещере проверены обрывы канала до отправки и после обработки cancel. При повторе вернулся прежний результат с единственной парой записей журнала. Конфликт параметров, неверные профиль, режим и область отклонены. При первом запуске отдельно снята оставшаяся стандартная запись UMM. Для следующих запусков добавлен признак владения WithSentry.
2. В двух сериях по три PNG положение и ракурс совпали. Визуально проверены кадры 0°, 120° и 240°. Серия из 12 ракурсов отменена с проверкой возврата. Исходное значение distance на этой установке −1,441 восстановлено без ограничения стандартным диапазоном входа.
3. В Prologue_Caves_1 проверены UnitMoveTo и UnitInteractWithUnit. До координат (119, 39.8, 149) осталось 0,153 м, при отмене координаты стабильны две секунды. До Дозорного осталось 0,785 м. Непроходимая по высоте точка вернула unreachable после частичного движения. После команды interact открылся диалог Дозорного. Во время диалога поворот отклонён.
4. В AlushinyrraHigherCity режим route сообщил две закрытые двери. Для каждой цель вычислена как позиция двери плюс 2% вектора от героя к двери. Оба запроса отклонены с closed_door и верным ID, координаты героя не изменились. Двери дальше 40 м, проверка двери идёт до проверки дальности. Обход препятствий и подход вплотную к двери не проверялись.
5. Итоговая проверка TestCompanion -Drive и ControlCheck.ps1 -Cave прошла через MCP stdio, включая русское имя, снимки, отмену, подход и диалог. Бой, пауза и катсцена проверены на общем условии допуска встроенным тестом Client. В эти режимы игру специально не переводили. Встроенный тест MCP и McpTests.ps1 прошли после закрытия WotR.

После каждого сеанса подтверждены 303 исходных файла и Steam Cloud. В delta.csv соответственно 31, 31, 31, 32 и 33 записи изменений модов и кэшей. Исходный хеш Params.xml восстановлен, активного run.json и обеих тестовых установок нет. Журналы и кадры остались локально.

## 2026-12-22 · 22.1.1 · Эталон спутника

[Инструкция](COMPANION_BASELINE.md). Архив A содержит сборки Bridge 0.2.0 и PathfinderTestCompanion 0.1.0, реестр GUID и две копии WotR 2.7.0x. SHA-256 всех файлов сверены. При повторном открытии с текущим Bridge возникло исключение ActionBarSlotVM.SetMechanicSlot в ReloadUIScene. Игра остановлена, исходные файлы и облачный манифест сохранены. Повтор с архивным Bridge успешно загрузил область и группу из двух участников. Окружение восстановлено. Причина различия пока не установлена.

## 22.12.2026 · [00.3.1](../tasks/00.3.1.md) · планирование

Замер artifacts дал 14,7 ГиБ. Назначение и воспроизводимость отдельных групп предстоит проверить. Очистка не проводилась.

## 22.12.2026 · [00.3.1](../tasks/00.3.1.md) · инвентаризация завершена

[Сводка по каталогам](ARTIFACTS.md). Два обхода совпали по метаданным всех 29 373 файлов, сумма групп 15 812 742 007 байт. 38 тестовых ссылок пропущены, ошибок доступа нет. Условно возвращаемые 7,09 ГиБ приходятся на четыре Library. Пакеты и восстановление в редакторах не проверялись. Очистка не проводилась.

## 22.12.2026 · [13.2.1](../tasks/13.2.1.md) · Статическая проверка

[Инструкция и границы](MODCHECK.md). Повторить из корня после dotnet build src/Metadata и сборки Token Release.

```powershell
py -B checks/ModCheckTests.py
py -B checks/BlueprintIndexTests.py
py -B checks/ApiCheck.py
py -B src/Metadata/modcheck.py WOTR src/Token src/Token/bin/Release/net48 --verify
```

11 проверок мода и 2 проверки индекса прошли. По одной ошибке GUID, цели, перевода, сигнатуры и версии зависимости обнаружено с точным полем. Отдельно проверены смена выпущенного GUID, отсутствующий файл, KM, подмена DLL, режим изменения и сомнительные цели. Неполный индекс даёт review. ApiCheck прошёл на KM и WOTR, в том числе с ожидаемым отказом на повреждённой DLL.

PathfinderToken 0.1.0, WOTR, Assembly-CSharp SHA-256 2CB7160B7154D4FFACC77B9C51B1EB26199E1294300F04FDFC073367B2EF8953. Снимок формата 2, ревизия 2861742a340cbf487bf039e61029b05d985fbf8702e0ee1ccdeb39f7b1a8d276, 236661 из 236661, current. Проверено 39 ссылок DLL, pass. После уточнения проверок реестра повторён быстрый запуск. Реальный пакет KM и загрузка в игре не проверялись.

В [инвентаризации](ARTIFACTS.md) отдельно помечены четыре Library, всего 7,09 ГиБ. Очистка не выполнялась.

## 22.12.2026 · [15.1.3](../tasks/15.1.3.md) · Две ветки разговора

WotR 2.7.0x, Bridge 0.2.0 Release SHA-256 F1FAB570F1745325F32403EAAD4F6529E615EDFAE2CF7869A67114DC9B56AF7F, control v2. [Повторение через CLI и MCP](MCP.md) на двух независимых профилях с одной исходной ручной копией сценария 05.2.1. GUID и проверки в [DialogCheck.ps1](../checks/DialogCheck.ps1). Сверены DialogController.StartDialogWithUnit, FirstSpeaker, CurrentCue, Answers, SelectAnswer и StopDialog в локальном декомпиле.

- Обе копии показали девять доступных ответов в Dialogue_Arueshalae_Main. После выбора Answer_0237 и разрыва канала опрос того же actionId вернул Cue_0238 с двумя ответами. В каждом журнале одна пара accepted и ok. Новый запрос со старой cue получил cue_changed.
- Ветка keep через Answer_0240 вернула девять ответов, ветка break через Answer_0241 оставила восемь. Повторное чтение подтвердило разные cue. Во второй ветке проверены dialog_changed и answer_unavailable для скрытого Answer_0237. В обоих случаях StopDialog завершил разговор.
- Обе сессии завершены. Для каждой сверены 303 исходных файла, Steam Cloud change 336 и 295 слотов, хеши входных копий. Временный Bridge снят. При первом запуске UMM убрал стандартную запись PathfinderTestCompanion. После сравнения единственного отличия и проверки хешей восстановлен исходный Params.xml. В delta.csv осталось 32 и 26 записей сторонних модов, их данные не откатывались. Копии профилей сохранены согласно SAVES.md.

Проверка ограничена lab. Штатное открытие через interact в этих двух прогонах не проверяли. Истечение 45 секунд и естественный конец без StopDialog отдельно не воспроизводили. При неизменной cue возможен timeout. Защита от повторов ограничена сеансом.

## 22.12.2026 · [15.2.2](../tasks/15.2.2.md) · Этап 15 закрыт, 5/5

WotR 2.7.0x, Bridge 0.2.0 Release SHA-256 883886C58D26C78D458305128E0D1861C036305C5BED556147306F868ACD9CA6, control v2. Две независимые копии одного ручного сохранения совместимости 2, шесть персонажей, DrezenCitadel_Level2. [Воспроизведение](MCP.md) · [Тест CLI и MCP](../checks/TravelCheck.ps1). Сверены AreaTransitionGroupCommand, UnitAreaTransition, LootVM.LeaveZone, RestHelper, RestController и IRestFinishedHandler в декомпиле. Данные входа и действия хранятся локально в run.json и actions.jsonl.

1. В пробном сеансе отмена лагеря вернула interrupted, полноценный отдых дал Success и 9 часов. Ближайший выход привёл в DrezenBannerAndFatefulNight. Окно трофеев и паузу сняли через интерфейс. Обратный путь прервал MythicPathChosen_dialogue. Переход назад не засчитан.
2. На итоговой сборке несуществующий выход отклонён с exit_unavailable. Группа прошла из DrezenCitadel_Level2 в DrezenCitadel_Level1 через точку 38c0d124cbb456740ac54b75e67fbb33 и обратно через 06550a5c84df3204fa16cb7f168ed1bf. В обоих окнах трофеев выполнено LeaveZone. Сверены GUID областей в ответах и повторном снимке. После возврата лагерь отменён до сна, rested=false. Второй лагерь завершился Success, 9 игровых часов. Повторный запрос с тем же ID вернул результат, в журнале ровно одна пара accepted и ok. Случайное ночное нападение не воспроизводили. Глобальная карта не входит в маршрут.
3. В обоих случаях проверены хеши 303 исходных файлов и входных копий, манифест Steam Cloud без изменений, 295 слотов. Временная установка Bridge снята, игра закрыта, журнал восстановления завершён. UMM убрал стандартную запись PathfinderTestCompanion. После проверки хешей исходный Params.xml восстановлен. В каждом delta.csv по 30 записей сторонних модов. Локальные копии оставлены по правилам SAVES.md.

Сборки Bridge и MCP без ошибок, встроенный тест MCP и checks/McpTests.ps1 прошли. Вместе с предыдущими проверками движения, взаимодействия, диалога, камеры и защиты от повторов закрыты все пять карточек этапа.

## 22.12.2026 · Управление через MCP

В пробном сеансе 15.2.2 через Computer Use выбраны «Уйти» и снятие паузы пробелом. Обработка трофеев подтверждена повторным прогоном через MCP. Для паузы открыта [20.3.2](../tasks/20.3.2.md).

## 22.12.2026 · [09.2.1](../tasks/09.2.1.md) · Браузер блюпринтов

Python 3.13, индексы WOTR и KM формата 2. [Запуск](BLUEPRINTS.md). В браузере пошагово с клавиатуры пройден путь BlindVictim → BlindVictimBuff → Data.Components[0].Actions.Actions[0].m_Buff и назад. В Chrome проверены быстрый ввод, фильтр BlueprintAbility, история, подтверждение копирования, переключение на KM и Haste, отсутствие дампа, повторное открытие. Для конфликта определений, одинаковых имён, неполного индекса и длинной строки с HTML использованы подставные ответы. Запрос с чужим Origin получил 403, посторонний путь 404. Проверены завершение кнопкой, при закрытии вкладки и по истечении срока после принудительного закрытия браузера. Снимки сохранены локально в artifacts/blueprints/viewer.

Повторить py -B checks/BlueprintIndexTests.py, py -B checks/BlueprintMcpTests.py и node checks/ViewerTests.cjs с доступным модулем playwright и Chrome. Все проверки прошли. Сверка полных цепочек на обеих играх выделена в 09.3.1.

## 09.2.1 · Оформление и запуск из Проводника

Pathfinder Blueprints.pyw запущен через ассоциацию Windows из другого рабочего каталога. Подтверждены pythonw 3.13, локальный порт и окно Firefox. В Chrome проверены обе темы с обоими акцентами, сохранение настроек при смене порта, предпросмотр перевода «Слепая жертва», подсветка в карточке, F3, возврат к выдаче, сброс фильтров и ширина 390 px. Повторение через node checks/ViewerTests.cjs. Снимки purple.png и light-purple.png в artifacts/blueprints/viewer.

## 22.12.2026 · 09.3.1 · Этап 09 закрыт

Свежие индексы построены во временных каталогах, рабочие снимки сохранены. Версия схемы 2. Отпечатки совпали с рабочими снимками.

| Данные | WotR | Kingmaker |
|---|---:|---:|
| Ревизия | 2861742a340cbf487bf039e61029b05d985fbf8702e0ee1ccdeb39f7b1a8d276 | 6e8003d4ad004cda32dda651006f17bbe599cf02f9dbb09853db641c8d6b1654 |
| Файлы / распознано | 236661 / 236661 | 85308 / 85300 |
| Дамп, байт | 568810281 | 268693660 |
| Переводы, байт | 132214784 | 91480064 |
| Построение, с | 243,49 | 79,65 |
| Пиковая рабочая память, МиБ | 55,7 | 52,0 |
| Открытие метаданных, мс | 0,87 | 0,75 |
| Средний get / refs, мс | 0,97 / 1,13 | 0,91 / 1,04 |
| Средний поиск, мс | 1463 | 624 |

Windows, отдельный процесс Python на игру, последовательное построение с проверкой содержимого. По 30 get и refs и по 5 поисков AidBuff на рабочем снимке после построения. Кэш ОС не сбрасывался. В KM восемь файлов без пригодного GUID и один конфликт GUID. Версии игровых сборок по отпечаткам не установлены.

В обеих играх Aid (03a9630394d10164a9410882d31572f0) → AidBuff (319b4679f25779e4e9d04360381254e1). Поля WotR Data.Components[2].Actions.Actions[0].m_Buff и KM Components[2].Actions.Actions[0].Buff проверены по исходным JSON. Проверены прямые и обратные переходы, поиск, типы и выдача трёх клиентов. Для WotR Story подтвердил Answer_0218 Арушалай (668da1b9a4aa62d40841b44ddc78c8fc). Одноимённые ответы сохранены в поиске.

На временном источнике удалена цель ссылки. После прерывания перед заменой базы прежняя ревизия и resolved сохранены, после сборки получен missing. Исходные дампы проверены повторным хешированием, игры не запускались. Пройдены BlueprintIndexTests, BlueprintAcceptance, ViewerTests, StoryTests и McpTests. Команды в [руководстве](BLUEPRINTS.md). Локальные отчёты acceptance-benchmark.json, acceptance-parity.json и снимки viewer лежат в artifacts/blueprints.

## 22.12.2026 · 13.2.3 · Исключения UMM и Unity

Входные данные — архивы Bridge WotR и KM, локальные индексы API обеих игр. В архиве KM заголовок Unity 2018.4.10f1. В WotR кадр Kingmaker.View.CameraRig.ApplyBindAction найден в индексе Assembly-CSharp 0.0.0.0, объявление типа в Kingmaker.View/CameraRig.cs на строке 30. Версия принадлежит индексу. Совпадение DLL с историческим запуском по стеку не доказано.

Из корня проекта задайте $session и $control как каталоги архивов выбранной игры. Для KM замените WOTR на KM.

```powershell
py -B src/Metadata/logcheck.py WOTR $session --baseline $control
. ./checks/TokenReport.ps1
Get-TokenDiagnostics (Get-Content $reportPath -Raw | ConvertFrom-Json) -Session 1
py -B checks/LogCheckTests.py
pwsh -NoProfile -File checks/TokenTests.ps1
```

Проверены две архивные сессии WotR через функцию TokenReport и одна KM через CLI. Оба теста прошли. В примерах две записи дали одну группу с одним фоновым и одним новым случаем. После маркера запуска старый сбой отброшен. Читаются только штатные имена файлов в выбранном каталоге. Для склеенных журналов без маркера граница неизвестна, используйте раздельные архивы. Без контрольного файла new равен null. До восьми кадров, без исходных сообщений и абсолютных путей. Метка мода предполагает источник сообщения. Перегрузка метода и строка сбоя не определяются. Игры не запускались.

## 22.12.2026 · 13.3.3 · Единая проверка WotR

[Команды и границы](MODCHECK.md). Повторить через pfkit_run с scenario=modcheck и новым requestKey на ручной копии. Профиль WOTR/PathfinderToken v1, Token 0.1.0, индекс блюпринтов формата 2, ревизия 2861742a340c… . Локальные отчёты в artifacts/scenario/<runId>/attempt-1. Сборка привязана к dllSha256 и MVID в build. Обычный token сохранён.

Отмена через pfkit_cancel при запуске контроля завершилась cancelled и cleanup=true. Совпали SHA-256 исходной копии, Params.xml и снимков Cloud. На повторе при холодном старте Steam процесс отклонён до записи PID. После сверки пути, родителя, ключа, копии и MVID процесс закрыт штатно, выполнен Bridge restore. Теперь Bridge ждёт доступного пути в пределах тайм-аута, SaveCycle записывает фазу до старта.

Следующий запуск на той же копии подтвердил идентичность модуля и количество жетонов 0/0/1/1/1/1. В отчёте assertion_failed на reload, 58 дополнительных записей GameLogFull.txt, включая AddClassLevels. Причина не установлена. Временная установка снята. Пройдены ModRunTests, ScenarioTests, ModCheckTests, LogCheckTests, McpTests и встроенный тест MCP. Проверка GUID и привязка сбоя grant проводились в отдельной копии исполнителя с имитацией игрового шага.

Дополнительные Story и Companion подключены по выбору, совместный живой запуск с ними не проверялся. Этап 10 пока без готовых сценариев. Для KM доступны статический анализ и диагностика журналов.
Контроль на отдельной ручной копии пролога WotR завершён passed, cleanup=true, validation.step=complete. В обоих запусках с модом MVID совпал. Количество жетонов 0/0/1/1/1/1. Хеши исходной копии и Params.xml сохранены. Расширенная диагностика выделила по две дополнительные группы сообщений на grant и reload. Проверка исключений TokenReport прошла.

## 23.12.2026 · [14.1.3](../tasks/14.1.3.md) · Различия дампа и загруженного блюпринта

Добавлена команда Bridge `blueprint_state` ([BlueprintProbe.cs](../src/Bridge/BlueprintProbe.cs), [Wire.cs](../src/Wire.cs), [Client](../src/Client/Program.cs), [Bridge.ps1](../checks/Bridge.ps1)) и инструмент сравнения [blueprint_diff.py](../src/Metadata/blueprint_diff.py). Сверены `BlueprintsCache`, `ResourcesLibrary`, `Json`, `FieldsContractResolver`, `GuidClassBinder`, `ReflectionBasedSerializer`, `LocalizedString` и `OwlcatModification` в `$env:WOTR_DECOMPILED`.

- **Сборка и офлайн-проверки:** `dotnet build src/Bridge -c Release`, `dotnet build src/Kingmaker -c Release`, `dotnet build src/Client -c Release` (0 предупреждений, 0 ошибок), `dotnet src/Client/bin/Release/net8.0-windows/Client.dll test` и `py -3.13 -B checks/BlueprintDiffTests.py` прошли.
- **Живая проверка в WotR 2.7.0x:** `./checks/BlueprintDiffLive.ps1 -SaveId <manual-prologue-copy> -TokenAttempt <verified-attempt>` (Bridge `0.2.0.0`, SHA-256 `DEF4A70E…`, индекс блюпринтов формата 2, ревизия `2861742a340c…`, `PID=43720`, кадры `1042–1121`, `area=bad465e5404604346bdf71ef50b3299a`):
  - `not-a-guid` отклонён с `blocked/invalid_blueprint_request`.
  - Контроль `Citrine` (`a51ba2a93e7d49247a2e03d069d8d9cf`): `status=unchanged`, 0 отличий после нормализации бинарного разворота `LocalizedString.Shared.stringkey → m_Key`, `inPack=true`, `attribution=vanilla`.
  - Намеренный временный OMM-патч `PathfinderBlueprintDiffProbe` на `Bloodstone` (`5f5ae4248e3d2bb479007ac219a8e3c2`): `status=modified`, ровно 1 отличие `Data.m_Cost: 60 → 777`, `attribution=proven_omm_patch` (`PathfinderBlueprintDiffProbe`, `Bloodstone.patch.json`); выборка `--fields Data.m_Cost` вернула ту же запись.
  - Новый объект в памяти `PathfinderToken` (`94c78aad3d124516bd300efd60b86fb2`): `status=runtime_only`, `inPack=false`, компонент `TokenVisualComponent`, `attribution=proven` по `component_type_assembly` (`PathfinderToken@0.1.0`).
  - Живые правки без OMM-доказательств: `Bless` (`90e59f4a4ada87243b7b3535a06d0638`, 5 отличий, включая `AvailableMetamagic` и поля версии) и `WeaponFocus` (`1e1f627d26ad36f43bbd26cc2bf8ac7e`, 552 отличия полей, 1 добавленный компонент `$RecommendationNoFeatFromGroup`, 163 ссылки) получили `attribution=unknown` и пустой `attributedMods` при 43 активных UMM-модах в `sessionContext`.
  - Несуществующий GUID (`00000000000000000000000000000001`): `found=false`, `status=missing_both`.
  - Контрольный конфликт версии (`--expected-game-version 0.0.0-mismatch` на живом снимке `Citrine`): код выхода `2`, `status=conflict` (`game_version_mismatch`), поля/компоненты/ссылки остановлены.
- **Изоляция и очистка:** оригиналы сохранений и манифест Steam Cloud не изменены (`change 336`, `295` слотов), `PathfinderBridge`, `PathfinderToken`, `Params.xml` и `OwlcatModificationManagerSettings.json` восстановлены, в `delta.csv` — 32 записи кэшей/настроек сторонних модов. Локальные снимки и отчёты сохранены в `artifacts/blueprint-diff/`.
- **Ограничения:** только WotR; сериализация `Data` ограничена 2 МиБ; поля, отсутствующие в старом `.jbp`-дампе относительно сборки WotR 2.7.0x (например `IsDomainAbility`, `IgnoreCaster`, `null → []`), отображаются как отличия дампа и игры; UMM-изменения ванильных полей без модового типа/компонента или OMM-патча принципиально остаются `unknown`. Сборка `Mcp.csproj` при активной сессии `pathfinder-toolkit` не выполнялась, так как MCP не изменялся.

## 23.12.2026 · [14.2.1](../tasks/14.2.1.md) · Этап 14 завершён (4/4)

Добавлен read-only инструмент `pfkit_snapshot` ([SceneSnapshot.cs](../src/Mcp/SceneSnapshot.cs), [McpServer.cs](../src/Mcp/McpServer.cs), [ToolkitEngine.cs](../src/Mcp/ToolkitEngine.cs), [Program.cs](../src/Mcp/Program.cs)) с операциями `capture`, `get` и `compare`, общим контрактом для CLI и MCP (29 инструментов) и ограничением размера ответа `65 536` байт.

- **Офлайн-проверки:** сборка `dotnet build src/Mcp/Mcp.csproj -c Release -o artifacts/mcp/staging` (0 предупреждений), `dotnet artifacts/mcp/staging/PathfinderMcp.dll test` (схема 29 инструментов, `path_violation`, паритет CLI/MCP, дифф найма/экипировки/частичного снимка и `stale`) и `./checks/McpTests.ps1 -McpDll artifacts/mcp/staging/PathfinderMcp.dll` прошли полностью.
- **Живая приёмка в WotR 2.7.0x:** `./checks/SceneSnapshotLive.ps1 -SaveId <manual-prologue-copy> -McpDll artifacts/mcp/staging/PathfinderMcp.dll` поверх `TestCompanion.ps1 -Drive` (`PID=31568`, `area=bad465e5404604346bdf71ef50b3299a`):
  - `Snap1` (MCP, кадры `1315/1330`, `party=1`, `units=21`) и `Snap2` (CLI) дали `partyDiff.changed=false` и `unitsDiff.changed=false` при побайтовом совпадении ответов CLI и MCP (команда чтения ничего не меняет).
  - Выборочное чтение по `guids=[MeetingNpc]` вернуло ровно 1 запись (`7AA3`, `active=True`); живой `get` вернул `stale=false`, `areaMatches=true`, `currentFrame=1443`.
  - После найма Дозорного через MCP (`move_to_unit` → `interact` → `dialog_state` → `dialog_select` Join) сравнение `Snap1 → Snap3` (CLI == MCP) зафиксировало `joined=Дозорный (7AF8)`, `portraitsAdded=1` и `despawned=1` (`7AA3`).
  - После завершения через `STOP` и восстановления профиля `get` и `compare` через CLI и MCP совпали и пометили устаревшие данные (`live.stale=true`, `session_ended`, `before_stale`, `after_stale`).
- **Изоляция и очистка:** оригиналы сохранений и Steam Cloud (`change 336`, `295` слотов) не изменены; `PathfinderBridge`, `PathfinderTestCompanion` и `Params.xml` восстановлены, в `delta.csv` — 29 записей сторонних модов.
- **Ограничения:** только WotR; `src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll` во время сессии удерживалась запущенным MCP-сервером клиента, поэтому проверки выполнялись на сборке в `artifacts/mcp/staging/PathfinderMcp.dll` — после перезапуска MCP-клиента выполнить `dotnet build src/Mcp -c Release`. В живом прогоне проверен выход (`session_ended`), а ветки `bridge_disconnected` и `area_unloaded`/`area_changed` реализованы по контракту `status` Bridge и покрыты кодом оценки актуальности.

## 23.12.2026 · [20.1.1](../tasks/20.1.1.md) · Каталог сюжетных контрольных точек

Создан каталог [recipes/checkpoints/wotr.json](../recipes/checkpoints/wotr.json) (`schemaVersion=1`, 3 точки: `before-sentry-recruitment`, `before-arueshalae-romance-threshold`, `before-threshold-finale`) и CLI [src/Metadata/checkpoints.py](../src/Metadata/checkpoints.py) поверх `PathfinderStory.dll rank`.

- **Автотесты:** `py -3.13 -B checks/CheckpointTests.py` прошёл на синтетических `.zks` (подбор до найма и до порога романа, исключение `past_irreversible_point`, `campaign_mismatch`, `incompatible_version`, отчёт о недостающих условиях при `no_base_found` и частичных `unknownConditions`).
- **Проверка на реальных копиях (`artifacts/saves`, 25 файлов `.zks`, индекс блюпринтов формата 2):**
  - `before-sentry-recruitment`: `6/25` кандидатов, 19 исключены (`past_irreversible_point`), `sat=2, mis=0, unk=1` (`ModRuntimeState` помечен как `partial`).
  - `before-arueshalae-romance-threshold`: `15/25` кандидатов, 10 исключены (`past_irreversible_point`), `sat=3, mis=0, unk=1` (`CompanionInParty` помечен как `partial`).
  - `before-threshold-finale`: `25/25` кандидатов, `sat=0, mis=2` — явно указано отсутствие этюда `Threshold` (`NotStarted`) и области `ThresholdOutdoor` (`8217b05e37078414981d994151f0ffb1` вместо `10c4b0e2af186ba46ab4d238d00a40a8`).
- **Ограничения:** только WotR; наличие мода `PathfinderTestCompanion` в памяти и нахождение Арушалай в активной группе не проверяются по `.zks` до загрузки (`unknownConditions`); при `all`-ранжировании с множеством несовместимых копий финал возвращает частичных кандидатов с `gaps`, а `no_base_found` срабатывает при полном отсеве несовместимых слотов.

## 23.12.2026 · [22.1.2](../tasks/22.1.2.md) · Пауза во время живой приёмки

Подготовлен пакет B (`0.2.0`) в `checks/fixtures/TestCompanionV2`, пройдены офлайн-проверки `./checks/CompanionMigrationTests.ps1` (`PASS`: целостность эталона `22.1.1`, сборка `0.2.0`, `modcheck.py` 0 проблем, блокировка `Released identity changed: Companion` в MSBuild, сверка `RELEASED_CHANGED` и `RELEASED_MISSING`) и выполнены шаги 1–3 живого сценария `./checks/CompanionMigration.ps1` в WotR 2.7.0x (поимка сломанного GUID `4000eeee…`, миграция `0.1.0 → 0.2.0` с однократной записью `StateVersion=2`, экипировкой `RingOfProtection1` и очисткой удалённого `MeetingNpc`, а также первая холодная загрузка мигрированной копии с `Migration skipped`). По запросу пользователя проверка остановлена перед шагом 4 (вторая загрузка на `B` и откат к `A`); процесс игры остановлен, профиль и `Mods` восстановлены (`Originals unchanged. Cloud change 336, slots 295`), эталон проверен (`PASS baseline integrity`). Продолжено 24.12.2026.

## 24.12.2026 · 13.1.4 · Связи исходников

[Повторение](BLUEPRINT_IDS.md). WOTR, индекс 2, ревизия 2861742a340c…, PathfinderTestCompanion 0.1.0. CLI и MCP stdio совпали для MeetingNpc, включая Entry.cs и CompanionChoice.ps1. Поле Data.OnSelect.Actions[1].m_flag проверено в индексе WotR. На временных .jbp подтверждены связь ответа с флагом, broken после удаления, runtime_candidate по реестру, конфликт и неполные данные. Пройдены py -B checks/ProjectLinksTests.py, py -B checks/BlueprintMcpTests.py (78 вызовов), Release MCP, встроенный test и McpTests.ps1. Исправлен устаревший счётчик теста после добавления pfkit_snapshot. Поиск в коде текстовый, игру не запускали.

## 24.12.2026 · 16.1.1 · Ресурсы SingingBlade

Запустить из корня при заданном WOTR_PATH на Python 3.10+.

~~~powershell
py -B checks/BladeAssets.py
py -B checks/BladeAssetsTests.py
~~~

SingingBlade 0.0.1, UMM 0.32.4 по Info.json. Установленная DLL совпала с локальной Release. [Эталон SHA-256](../checks/fixtures/SingingBlade.json) охватывает Info.json, DLL, четыре OBJ и девять PNG. Проверено наличие девяти прямых зависимостей DLL в Managed. Сверка строгая, любое изменение файла требует разбора.

| OBJ | Размер X × Y × Z в единицах модели | Вершины | Треугольники |
|---|---|---:|---:|
| WeaponA | 0,29561 × 1 × 0,05318 | 1810 | 3448 |
| WeaponB | 0,29561 × 1 × 0,05318 | 1330 | 2488 |
| BeltHilt | 0,29561 × 0,36364 × 0,05318 | 1378 | 2620 |
| Sheath | 0,24737 × 0,71985 × 0,04329 | 708 | 1388 |

Продольная ось Y. Проверены конечность координат, диапазон UV, индексы треугольников и нормалей. Центр кольца хвата обеих версий и поясной рукояти (−0,007112, −0,021027, 0). По ModModels.cs (SHA-256 E5683B05829916345A50252A2A6DA626B3EF0E2E190A876B410F2591A192D902) смещение MainHand (0, −0,008, 0,004), IKLeft (0,018, −0,078, 0). Материал наследует шейдер шаблона FaithBearer. Отдельного .mat в комплекте нет, рецепт закреплён хешем DLL. Albedo (sRGB), Normal и Mask (linear) имеют размер 2048 × 1024, BeltHilt использует набор WeaponA.

Обе команды прошли. На копиях распознаны удаление Mask, масштаб ×2, сдвиг зоны хвата по X на 0,01 при неизменных габаритах, неверный индекс UV и отсутствие зависимостей. Временный каталог удалён, повторная проверка оригиналов идентична. Проверка PNG ограничена заголовком и SHA-256. Игру не запускали. Загрузку шейдера и посадку на скелете предстоит проверить в игре.

## 24.12.2026 · 12.2.2 · Источники Unity

[Карта](UNITY_RESOURCES.md). py -B checks/UnityResourceSurvey.py успешно прочитал локальные данные обеих игр. Fireball в Kingmaker связан с UnityFS и внутренним путём через resource GUID. Найдены одноимённые префабы в разных пакетах. WotR GUID и fileID извлечены из .jbp, точное соответствие объекту пакета не установлено. Звук проверен на уровне наличия банков, привязка событий не подтверждена. Игра и распаковка не запускались.

## 24.12.2026 · План этапа 23

Добавлены [35 карточек](../stages/23-classes.md) лаборатории классов. Существующие задачи по прогрессиям, эффектам, боевым тестам и рецептам сохранены как зависимости. Реализация и игровые прогоны не начинались.

## 24.12.2026 · [22.1.2](../tasks/22.1.2.md) · Переход между версиями и миграции

Добавлены пакет B (`0.2.0`) фикстуры спутника в `checks/fixtures/TestCompanionV2`, офлайн-тесты `./checks/CompanionMigrationTests.ps1` и сквозной живой сценарий `./checks/CompanionMigration.ps1` ([инструкция](COMPANION_BASELINE.md)). До запуска закреплены версии (`WotR 2.7.0x`, `UMM 0.32.4`), SHA-256 архивного `PathfinderBridge.dll` (`301BB367…`), пакета A (`0.1.0`, MVID `0ece1b5d-c2ec-4c11-85ef-a1e05e234b86`), пакета B (`0.2.0`, MVID `94d57719-267f-4b1a-9878-c956bd7846e7`), негативной сборки со сломанным GUID (`f6c88015-d3f0-4eed-843d-f127192a8499`) и исходной копии `after` из `artifacts/baseline-22.1.1`.

- **Офлайн-проверки (`./checks/CompanionMigrationTests.ps1`):** `PASS baseline integrity` и отказ на повреждённой копии эталона; чистая сборка `0.2.0` и `modcheck.py` (0 ошибок по 146 API-членам); блокировка подмены опубликованного `Companion` на этапе MSBuild (`Released identity changed: Companion`); обнаружение `RELEASED_CHANGED` и `RELEASED_MISSING` (`MeetingNpc`, `Decline`) через `modcheck.py --previous`.
- **Живой сквозной прогон в WotR 2.7.0x (`./checks/CompanionMigration.ps1`, `local-run`):**
  1. `01-broken-guid` (`PID=1240`): при загрузке копии `after` со сломанным GUID спутника пойман `Failed to load blueprint by guid 4000eeeec53b4122aa8e8b893e3ca048`, профиль восстановлен.
  2. `02-upgrade-write` (`PID=23116`): копия `after` (`0.1.0`) обновлена на пакете B (`0.2.0`); Дозорный (`instance=7AF8`, `PathfinderTestCompanion_SentryV2`) остался в группе с мечом и доспехом `0.1.0`, получил `Ring1=RingOfProtection1` (`f333bf86cd122974792162cbcd27c9ed`), миграция сработала ровно один раз (`Migration applied: stateVersion 0 -> 2 ... ringEquipped=True, cleanedInspect=1`); записан новый слот `local-save`, в его `player.json` подтверждены `StateVersion=2` (`e8b14c2a7d934f06b5c1a9e2d4f80202`) и удаление устаревшей ссылки на `MeetingNpc` (`9d0e8767d8ae4536b0667a9cb71644bc`).
  3. `03-reload-B-1` и `04-reload-B-2`: две независимые холодные загрузки нового слота на пакете B дали идентичный отпечаток состава и экипировки группы и по одной записи `Migration skipped: stateVersion=2 already current` без повторной выдачи и без ошибок `data.View is null`.
  4. `05a-interrupted-B` и `05b-rollback-A` (`PID=17824`, `PID=19168`): при маркере отмены `CANCEL_B` сеанс прерван на `menu_ready` до загрузки/записи без автоповтора и с полным откатом профиля; последующая загрузка исходной копии `after` на эталонном пакете A (`0.1.0`) подтвердила `instance=7AF8`, пустой `Ring1` и сохранное снаряжение `0.1.0`.
- **Изоляция и очистка:** во всех 6 запусках оригиналы сохранений и манифест Steam Cloud не изменены (`Cloud change 336, slots 295`), `PathfinderBridge` и `PathfinderTestCompanion` удалены из `Mods`, финальная сверка `VerifyCompanionBaseline.ps1` и SHA-256 исходной копии в `artifacts/saves` подтвердили `PASS baseline integrity`. Также пересобрана штатная `src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll`.
- **Ограничения:** только WotR; обратная загрузка нового слота `0.2.0` на старом пакете `0.1.0` не поддерживается (откат выполняется строго к исходной копии сохранения до обновления); исторические ответы диалога, на которые уже ссылается `m_Dialog` в `player.json`, требуют сохранения десериализационной заглушки GUID в памяти. Следующий шаг этапа 22 — [22.2.1](../tasks/22.2.1.md).

## 24.12.2026 · [19.1.1](../tasks/19.1.1.md) · Описание диалогов и сборка блюпринтов

Беседа найма Дозорного перенесена из захардкоженного C# в версионированное описание [recruitment.dialog.json](../src/TestCompanion/dialogs/recruitment.dialog.json) (`schema: 1`, `version: 1.0`, SHA-256 `65ED14C9…`, 14 узлов, 18 переходов, 10 пар RU/EN) с реестром [blueprint-ids.json](../src/TestCompanion/blueprint-ids.json) (16 постоянных GUID). Созданы генератор с привязкой к строкам [dialog_builder.py](../src/Metadata/dialog_builder.py) (интегрирован в `TestCompanion.csproj` как цель `BuildDialogs`), [документация](DIALOG_AUTHORING.md), офлайн-тесты [DialogBuilderTests.py](../checks/DialogBuilderTests.py) и живой сценарий [DialogAuthoringLive.ps1](../checks/DialogAuthoringLive.ps1).

- **Офлайн-проверки:** сборка `src/TestCompanion` (`Release`, 0 предупреждений), `dialog_builder.py validate --verify-index artifacts/blueprints/WOTR.sqlite` (ревизия `2861742a340c…`, 0 коллизий), `py -3.13 -B checks/DialogBuilderTests.py` (6/6: трассировка строк `sourceLine`, детерминированность, остановка генерации с сохранением прежнего `.g.cs` при `BROKEN_REF`, неверном типе цели, `RETIRED_REGISTRY_KEY`, `SkillPersuasion`, неподдерживаемом действии, `CONFLICT_LOC_KEY` и `CONFLICT_VANILLA_GUID`), `modcheck.py` (170 API-членов, `issues=[]`, `status=pass`), `ProjectLinksTests.py` и `BlueprintMcpTests.py` (78 вызовов).
- **Живая приёмка в WotR 2.7.0x (`./checks/DialogAuthoringLive.ps1`, `local-run` на копии `local-save` в `Prologue_Caves_1`):**
  1. Сеанс `Drive` через MCP (`PathfinderMcp.dll`): `Greeting` предложил `SharedRecruitmentAnswers` `[AskDuty, InspectPass, Join, Decline]`; выбор одноразового `AskDuty` перешёл в `DutyReply`, затем через `Continue` в общий `ReturnCue` (где `AskDuty` скрыт); выбор `InspectPass` выполнил `PassPerceptionCheck` (`SkillPerception`, `dc=0`) → `PassCheckSuccess` (`onShow: unlock_flag ScoutedPass=1`) → через `Continue` в условный общий `ReturnCueScouted` (`flag_unlocked`, остались `[Join, Decline]`); после `Decline` повторный `interact` на `Greeting` сохранил скрытие обоих одноразовых ответов (`[Join, Decline]`).
  2. `TestCompanion.ps1 -Choice Join`: найм Дозорного (`instance=7AF8`, меч и кольчуга), сохранение и холодная загрузка (`PASS save cycle`, `party=2`, `MeetingNpc` удалён).
  3. `TestCompanion.ps1 -Choice Decline`: отказ, сохранение и холодная загрузка (`PASS save cycle`, `party=1`, `MeetingNpc` на месте и повторно предлагает все 4 ответа).
- **Изоляция и очистка:** во всех 5 запусках игры оригиналы сохранений и Steam Cloud не изменены (`Cloud change 336, slots 295`), `PathfinderBridge` и `PathfinderTestCompanion` удалены из `Mods`, локальные доказательства сохранены в `artifacts/dialog-authoring/`.
- **Ограничения:** только WotR; анализ достижимости веток вынесен в [20.2.1](../tasks/20.2.1.md); тестовая проверка `PassPerceptionCheck` использует `dc=0` для детерминированного прохождения ветки успеха (ветка `PassCheckFail` проверена валидатором и регистрацией в памяти). Следующие шаги по цепочке к `22.2.1` — [19.2.1](../tasks/19.2.1.md) и [19.2.2](../tasks/19.2.2.md).

## 24.12.2026 · Этап 24 (24.1.1–24.2.2) · Универсальная проверка внешних модов (Recipe v2) и пилот KitsunePortrait

Реализован универсальный контур проверки произвольных внешних UMM-модификаций WotR поверх `RecipeCatalog` (формат v2), `RunRecipe.ps1`, `RecipeSteps.ps1`, `Bridge` (`unit_state`, `mod_state`, `ability_toggle`, `-pfrecipe`), `Client` и `PathfinderMcp` (30 инструментов). Обезличенные шаблоны: [kitsune-portrait.json](../recipes/v2/kitsune-portrait.json), [kitsune-nenio-icons.json](../recipes/v2/kitsune-nenio-icons.json), [документация](RECIPES.md).

- **Офлайн-проверки:** сборка `Release` всех 8 проектов без предупреждений (`Bridge`, `Kingmaker`, `Client`, `Story`, `Token`, `TestCompanion`, `Metadata`, `Mcp` в `artifacts/mcp-build/PathfinderMcp.dll`), `Client.dll test` (PASS), `PathfinderMcp.dll test` (PASS, 30 инструментов, `ability_toggle`, `pfkit_snapshot compare` с `portraitChanged`/`buffsChanged`/`abilitiesChanged`), `Test-Json` всех схем v1/v2 (8/8 OK), `checks/RecipeStepTests.ps1` (PASS), `checks/RecipeTests.ps1` (PASS: 4 плана v1/v2, 28 отказов, 0 запусков), `checks/McpTests.ps1` (PASS, CLI/MCP паритет v1+v2 и `McpConfig.ps1`).
- **Живая приёмка в WotR 2.7.0x на моде `KitsunePortrait` `0.1.7` (`MVID=36aa9beb-a6d3-46d3-b423-1f1fdbfc322e`, `DLL SHA-256=56B4231165441934EF5EBD47573E2CD393D0143359B0C27BDAD60ACBC939E74F`, ручная копия `BD8DB9C813D44B7E4C343B5CC4297926F19A665E41FE9A3554772FF8D18F897C`):**
  1. **Положительный прогон (`runId=f06774fe012e42a1941ea8003f47b7c4`, 397 с):** `status=passed`, `cleanup=true`, 33/33 шагов пройдены. Preflight `modcheck.py` проверил 163 API-члена (`status=review`, 0 ошибок, 3 `API_UNRESOLVED` на дженериках, разрешено `allowReview=true`). В обеих игровых сессиях (`8bc3018fb25b435cb7e0b9a067304d75` и `f1c53a8ef13043949396bccef4c8f754`) подтверждён `mod_state` с точным совпадением `MVID` и версии `0.1.7`. У ГГ-кицунэ зафиксированы раса `fd188bb7bb0002e49863aec93bfb9d99`, исходный лисий портрет (`azata magus kitsune furry`, `uiMatchesUnit=true`), кастомная иконка `ChangeShapeKitsuneToggleAbility` (`4252c9d9a25549146b8683c5ea45e14e`); после `ability_toggle on` появились бафф `ee6c7f5437a57ad48aaf47320129df33` с кастомной иконкой, смена `iconId` способности и портрет человеческой формы (`KitsuneHumanDefault`, `uiMatchesUnit=true`); после `ability_toggle off` бафф снят, лисий портрет и иконка восстановлены; после повторного `ability_toggle on` и `save_and_reload` (холодный перезапуск, `resultSave=C585F54A3DC2FBD126F2A6B1A7133BEBC16BD8FF73B137611F0CC2EE9836BA20`) бафф и человеческий портрет сохранились. Сняты и визуально проверены 4 скриншота (`shot_initial.png`, `shot_human.png`, `shot_fox_restored.png`, `shot_reloaded.png`). `logcheck.py` зафиксировал `modErrorGroups=0`, `newExceptionsCount=0`.
  2. **Отрицательный контроль (`runId=f1d64bf1dcb94a0c9e6b00efd9035f2e`, 183 с, сессия `27eccdc5c1c54832b1f83aa5f74e505f`):** при передаче `expected_fox_portrait="INTENTIONALLY_WRONG_PORTRAIT"` прогон остановился ровно на шаге `check_initial_fox_portrait` со статусом `assertion_failed` (`expected=INTENTIONALLY_WRONG_PORTRAIT`, `actual=azata magus kitsune furry`), не выполняя последующих `act`/`save_and_reload`, с `cleanup=true` и `modErrorGroups=0`.
- **Наблюдения и ограничения:**
  - В изолированном профиле путь слота (`Manual_1_PFKIT.zks`) отличается от исходного пути в `KitsunePortrait/Settings.xml`, поэтому `KitsunePortrait` в человеческой форме использует штатный `FallbackHumanPortraitId` (`KitsuneHumanDefault`), что корректно отражено на скриншотах и сохраняется при холодной перезагрузке.
  - Во время приёмки `src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll` был занят активным MCP-сервером, поэтому прогоны выполнялись через свежую сборку `artifacts/mcp-build/PathfinderMcp.dll` (переданную через `-McpDll`). После перезапуска MCP-клиента выполнить `dotnet build PathfinderToolkit.slnx -c Release` для обновления резидентного бинарника.
  - **Повторение:** скопировать `recipes/v2/kitsune-portrait.json` в `artifacts/recipes/catalog/`, настроить `artifacts/recipes/mods/KitsunePortrait.json` и запустить `pfkit_run` с `scenario="recipe"`, `recipeId="kitsune-portrait"`, `version=2` и проверенным `saveId` с кицунэ.

## 24.12.2026 · [24.3.1](../tasks/24.3.1.md) · UI-моды, инспекция HUD, управление UMM и Harmony-статика

Контур проверки внешних модов расширен на UI/HUD-модификации (пилот — `AbilityPanelResize` `0.1.7`): добавлены статическая проверка строковых целей Harmony/`AccessTools`/`Traverse` (`src/Metadata/Program.cs --harmony-targets` + `src/Metadata/modcheck.py`), read-only инспектор HUD `ui_probe` (`src/Bridge/UiProbe.cs`), безопасная категория UI-команд `Control.UiBlocked` (разрешённая на паузе и в бою для `ui_probe`, `ui_act`, `mod_toggle`, `screenshot`, без ослабления `Control.Blocked` для игровых действий), `ui_act` (`drag`, `scroll`, `actionbar_group`, `select_unit`, `set_resolution` с гарантированным снятием указателя и автооткатом разрешения при выходе) и `mod_toggle` (`src/Bridge/UiControl.cs`, с защитой `PathfinderBridge`), расширение MCP до 33 инструментов (`ui_probe`, `ui_act`, `mod_toggle`) и рецептов v2 (`inspect_ui`, `ui_act`, `mod_toggle`, числовые операторы `greaterThanValue`/`lessThanValue`/`greaterThanRef`/`lessThanRef`). Обезличенный шаблон: [ability-panel-resize.json](../recipes/v2/ability-panel-resize.json), запрос [ability-panel-resize.json](../recipes/v2/requests/ability-panel-resize.json).

- **Офлайн-проверки:** сборка `Release` всех проектов (`Bridge`, `Kingmaker`, `Client`, `Story`, `Token`, `TestCompanion`, `Metadata`, `Mcp` в `artifacts/mcp-build/PathfinderMcp.dll`, 0 предупреждений), `Client.dll test` (PASS), `PathfinderMcp.dll test` (PASS, 33 инструмента, валидация `ui_probe`/`ui_act`/`mod_toggle`), `py -3.13 -B checks/ModCheckTests.py` (12/12 OK, включая обнаружение `HARMONY_TYPE_MISSING`, `HARMONY_TARGET_MISSING`, `REFLECTION_TARGET_MISSING` на синтетической сборке), `modcheck.py` на реальных `AbilityPanelResize.dll` (`checkedMembers=301`, `checkedHarmonyTargets=24`, 0 ошибок) и `KitsunePortrait.dll` (`checkedHarmonyTargets=13`, 0 ошибок), `Test-Json` схем v2, `checks/RecipeStepTests.ps1` (PASS), `checks/RecipeTests.ps1` (PASS: 5 планов v1/v2, 31 отказ, 0 запусков), `checks/McpTests.ps1` (PASS, 33 инструмента и `McpConfig.ps1`).
- **Живая приёмка в WotR 2.7.0x на моде `AbilityPanelResize` `0.1.7` (`MVID=73966cde-381b-4122-b6a1-c52abc3e8cf7`, `DLL SHA-256=67369B48ECB5274F60A46D3CF445A749D9A34A21492D6F3AA3493BDBD26B8BCF`, копия `BD8DB9C813D44B7E4C343B5CC4297926F19A665E41FE9A3554772FF8D18F897C`):**
  1. **Положительный прогон (`runId=5dcb5f79a8f943b089967f93de2a6862`, 204 с, сессия `bea2d87fb100454a8f10ae652ab69dc6`):** `status=passed`, `cleanup=true`, 28/28 шагов пройдены. Preflight `modcheck.py` проверил 301 API-член и 24 цели Harmony/`AccessTools` (`status=review`, 0 ошибок, 7 `API_UNRESOLVED` на дженериках). В сессии подтверждён `mod_state` (точное совпадение `MVID` и `0.1.7`). После одиночного выбора героя (`select_unit` `portrait`, т.к. на старте сейва выбрана вся партия и `ActionBarVM` скрывает панель действий) `actionbar_group Ability visible=true` открыл панель (`activeInHierarchy=true`, `sizeDeltaX=760.75`, `sizeDeltaY=313.75`). `inspect_ui` нашёл 8 активных объектов `AbilityPanelResize_*` (`canvasScaleFactor=1.3333`, `ScreenSpaceCamera`), `AbilityPanelResize_Content` (`maskableTrue=1287`, `maskableFalse=0`), `AbilityPanelResize_Viewport` (`width=742.75`, без перекрытия с `KineticBurnPCView`). После `ui_act drag` на `AbilityPanelResize_ResizeRight` (`deltaX=+80`) ширина viewport увеличилась ровно до `802.75` (`+60` canvas units при `scaleFactor=1.3333`), `cursorResize=false` (курсор освобождён). Обратный `drag -80`, `scroll -120`, `select_unit` компаньона через `world` (`selectedUnitId == firstSelectedUnitId == 49D1`, проверка `SelectionSyncPatch`), возврат героя и `mod_toggle AbilityPanelResize off -> on` (`active: true -> false -> true`) прошли штатно. Визуально проверены 3 скриншота (`shot_initial.png`, `shot_resized.png`, `shot_final.png`, расширение сетки способностей с 11 до 12 столбцов и возврат к 11). `logcheck.py` зафиксировал `modErrorGroups=0`, `newExceptionsCount=0`.
  2. **Отрицательный контроль (`runId=cd635ddaf9654287b185b4d1337d8a2a`, 186 с, сессия `6a03ade132e94e6bad504abfadbf5cd1`):** при `values.expected_unmasked_graphics=999` прогон остановился ровно на шаге `check_content_maskable` со статусом `assertion_failed` (`expected=999`, `actual=0`), не выполняя последующих `drag`/`scroll`/`mod_toggle`, с `cleanup=true` и `modErrorGroups=0`.
- **Наблюдения и ограничения:**
  - В WotR `ActionBarVM.UpdateSelection` скрывает ActionBar (`ActionBarIsVisible=false`), если в сейве выбрано больше одного персонажа (`IsSingleSelected == false`); поэтому UI-рецептам, проверяющим ActionBar, следует начинать с `ui_act select_unit` (`role="hero"`).
  - При `drag` по `PanelResizeHandle` мод `AbilityPanelResize` сохраняет размер в собственный `Mods/AbilityPanelResize/Settings.xml` (что отражается в `delta.csv` как изменение не-защищённого файла настроек стороннего мода; симметричный `drag -80` возвращает размер панели, но порядок/float-значения XML могут обновиться).
  - Как и в `24.2.2`, живой прогон выполнялся через `artifacts/mcp-build/PathfinderMcp.dll`, так как `src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll` был занят активным процессом MCP-сервера; после перезапуска MCP-клиента выполнить `dotnet build PathfinderToolkit.slnx -c Release`.
  - **Повторение:** скопировать `recipes/v2/ability-panel-resize.json` в `artifacts/recipes/catalog/`, настроить `artifacts/recipes/mods/AbilityPanelResize.json` и запустить `pfkit_run` с `scenario="recipe"`, `recipeId="ability-panel-resize"`, `version=2` и проверенным `saveId`.

## 24.12.2026 · [13.2.2](../tasks/13.2.2.md) · Карта пересечений Harmony и патчей Owlcat

Реализован офлайн-анализатор пересечений патчей [patch_map.py](../src/Metadata/patch_map.py) с пакетным извлечением метаданных `Metadata.dll --harmony-map` / `--harmony-map-batch` ([Program.cs](../src/Metadata/Program.cs)), [документацией](PATCH_MAP.md) и автономным набором тестов [PatchMapTests.py](../checks/PatchMapTests.py). Игра не запускалась.

```powershell
dotnet build src/Metadata
py -3.13 -B checks/PatchMapTests.py
py -3.13 -B src/Metadata/patch_map.py WOTR --only-overlaps --output artifacts/patches/wotr-map.json
py -3.13 -B src/Metadata/patch_map.py KM --only-overlaps --output artifacts/patches/km-map.json
```

- **Версии входных данных:**
  - **WotR (`2.7.0x`):** `WOTR-api.sqlite` (`status=current`, `Assembly-CSharp.dll` SHA-256 `2CB7160B7154D4FFACC77B9C51B1EB26199E1294300F04FDFC073367B2EF8953`), декомпиль `status=current`, `WOTR.sqlite` ревизия `2861742a340cbf487bf039e61029b05d985fbf8702e0ee1ccdeb39f7b1a8d276`.
  - **Kingmaker (`2.1.7b`):** `KM-api.sqlite` (`status=current`, `Assembly-CSharp.dll` SHA-256 `3B6450FFEC440E296E586F71C711B195AED144B28D53E1CBB29406D18FEF5AFB`), декомпиль `status=current`, `KM.sqlite` ревизия `6e8003d4ad004cda32dda651006f17bbe599cf02f9dbb09853db641c8d6b1654`.
- **Результаты на фикстурах (`checks/PatchMapTests.py`, 5/5 OK, + регрессия `ModCheckTests.py`, 12/12 OK):**
  - Разные перегрузки одного метода (`DamageRule::Compute(int)` vs `DamageRule::Compute(string)`) разделены по типам параметров и `ArgumentType` и не образуют ложного пересечения.
  - Два патча одной перегрузки `Compute(int)` (включая слияние атрибутов класса и метода) сгруппированы вместе и упорядочены по `HarmonyPriority` + `HarmonyAfter("com.test.alpha")` с привязкой к файлу декомпиля `Kingmaker.RuleSystem/DamageRule.cs`.
  - Динамический патч `[HarmonyTargetMethods]` оставлен со статусом `targetStatus="unknown"` без догадок; потерянные аргументы (`nonExistentArg`, `___m_GhostField`) обнаружены в `lostArguments`, а унаследованные приватные поля (`___m_BaseBonus`), pass-through `Postfix` и инжектируемые по типу параметры (`IEnumerable<CodeInstruction>`, `ILGenerator`, `MethodBase`, `Exception`) обработаны без ложных срабатываний.
  - Разделены состояния модов `enabled`, `disabled` (`inactive_overlap`) и `unknown` (пакет без записи в `Params.xml` выставляет `liveBridge.needed=true` без автозапуска игры).
  - В патчах Owlcat (`BlueprintPatches`, толерантный разбор комментариев и висящих запятых `Newtonsoft.Json`) два непересекающихся поля одного GUID (`Data.m_DisplayName.m_Key` vs `Data.m_Icon`) классифицированы как `shared_guid_distinct_fields` (`isProvenConflict=false`), совпадение поля `Data.m_Icon` — как `field_conflict` (`isProvenConflict=true`), а совместное дополнение `Data.Components` в режиме `Concat` — как `potential_overlap`.
- **Наблюдения на локальных профилях:**
  - **WotR (`artifacts/patches/wotr-map.json`):** 62 мода (`44 enabled`, `18 disabled`, `0 unknown`), 1780 разрешённых Harmony-патчей на 1285 перегрузках, 0 потерянных аргументов, 81 динамический патч, 9 неразрешённых (8 на неиндексированную `UnityModManager.dll` и 1 устаревший конструктор `SettingsVM::.ctor` в выключенном `WOTRMultiplayer`), 205 общих целей (`0 provenConflicts`, `48 highInterference`, `21 potentialOverlaps`, `72 inactiveOverlaps`), 5134 затронутых GUID Owlcat (`0` межмодовых конфликтов GUID; в `HomebrewArchetypes/OwlcatModificationSettings.json` отмечены 15 пустых записей `Guid=""`). У `AbilityPanelResize` активных пересечений нет (только `inactive_overlap` с выключенным `WOTRMultiplayer` на `SelectionManagerPC::MultiSelect`); у `KitsunePortrait` — 5 совместимых `potential_overlap`.
  - **Kingmaker (`artifacts/patches/km-map.json`):** 19 модов (`8 enabled`, `7 disabled`, `4 unknown` вне `Params.xml`), 51 разрешённый патч на 47 перегрузках, 2 динамических патча, 1 активный `potential_overlap`.
- **Ограничения:** статический анализ не вычисляет тела `TargetMethod`/`TargetMethods`, `Prepare()` и императивных `Harmony.Patch(...)`, не проверяет семантику IL-мутаций внутри одного `Transpiler` и прямые изменения блюпринтов из C#-кода UMM в обход OMM `.patch`/`.jbp` (для их атрибуции в рантайме использовать `blueprint_state` и `blueprint_diff.py` в изолированном сеансе Bridge). Декомпилированные сборки обеих игр имеют `AssemblyVersion("0.0.0.0")`, поэтому актуальность игровых DLL дополнительно подтверждается SHA-256 всех файлов `Managed` в `apiIndex`. Следующая зависимая карточка этапа 13 — [13.3.2](../tasks/13.3.2.md) (также ожидает `11.3.1`).


## 25.12.2026 · [25.1.1](../tasks/25.1.1.md) · Исследование и схема сюжетного графа (`story_atlas` v1)

Проведено исследование локальных дампов, `story.sqlite` и декомпилов WotR (`WOTR_BLUEPRINTS`, `WOTR_DECOMPILED`) и Kingmaker (`KM_BLUEPRINTS`, `KM_DECOMPILED`). Оформлены спецификация [STORY_ATLAS.md](STORY_ATLAS.md) и синтетические фикстуры [story_atlas.json](../checks/fixtures/story_atlas.json). Игры не запускались.

- **Проверены исходники и объёмы:**
  - `story/build.py` и `story.sqlite` обеих игр (WotR: 106 314 объектов / 278 155 связей; KM: 46 314 объектов / 116 100 связей): выявлены 6 системных пробелов (`story.sqlite` строится только по `bp.edges where rel='Blueprint'`, теряет скаляры, `And`/`Or`/`Not`/`OrAndLogic`, ветки `Conditional` `IfTrue`/`IfFalse`, `CueSelection.Strategy`, целочисленный `order_idx`, слоты условий/действий, `BlueprintRomanceCounter` и разделение точек входа от `DialogSeen`).
  - Декомпил обеих игр: `DialogController.cs`, `CueSelection.cs`, `ConditionsChecker.cs`, `ActionList.cs`, `BlueprintDialog.cs`, `BlueprintCueBase.cs`, `BlueprintCue.cs`, `BlueprintAnswerBase.cs`, `BlueprintAnswer.cs`, `BlueprintAnswersList.cs`, `BlueprintCheck.cs`, `BlueprintCueSequence.cs`, `BlueprintSequenceExit.cs`, `BlueprintBookPage.cs`, `BlueprintQuest.cs`, `BlueprintQuestObjective.cs`, `BlueprintEtude.cs` (WotR), `Conditional.cs`, `OrAndLogic.cs`, `DialogOnClick.cs`, `CommandStartDialog.cs`, `StartDialog.cs`.
  - Перепись выборки дампов (27 019 из 84 744 сюжетных объектов WotR: 65 типов условий, 164 типа действий; 13 334 из 37 715 объектов KM: 49 типов условий, 127 типов действий): подтверждено, что `Conditional` — самое частое действие в обеих играх (1 163 / 653), а в JSON Kingmaker дефолтные значения (`Strategy=First`, `Operation=And`, `Not=false`, `Type=Common`) опускаются.
- **Проверенные контрольные сцены (5 сцен, все GUID и пути сверены по сырым файлам):**
  1. WotR `MeetCamelia` (`e92a8b79aa9c02f4d9641eb9ef22495d`): `CommandStartDialog`, петля `AnswersList_0009`, `Continue.Strategy=First`, `NOT AnswerSelected(Answer_0020)`, скалярный `GainExp` в `OnShow`, `Recruit` в `OnStop`.
  2. WotR `Dialogue_Arueshalae_Main / Answer_0218` (`a718e45e4ea8f8a45acde516d72b6584` / `668da1b9a4aa62d40841b44ddc78c8fc`): вложенный AST `AND`/`OR`/`NOT`, этюды и границы `unknown` (`UnitClass`, `CompanionInParty`).
  3. WotR `DLC1Travel_BookEvent` (`f377175fe85d4a9da2aaa516d039b5a1`, `Type=Book`): условный запуск из `BlueprintAreaTransition`, `BookPage_0001`, `Answer_0012` (`ShowOnce`, `NOT CueSeen`) → `Check_0013` (`SkillPerception`, `DC=46`, цикл возврата на страницу).
  4. KM `OlegSvetlana_AfterBattleDialog` (`0b5dd89c4d0b7e143bcbb64986f036be`): два `DialogOnClick`, опущенный `Strategy`, `AlignmentShift` (`LawfulEvil +1`, `ChaoticNeutral +1`), `Conditional` (`FlagUnlocked(TrapsAmbush)` → `IfTrue`/`IfFalse`).
  5. KM `BookEvent_Boasting` (`3cfa3691817038d42b9663d9b439a59a`, `Type=Book`): запуск из `Gate` (`CommandStartDialog`), `BookPage_0001` → `Answer_0004` → `Check_0005` (`CheckDiplomacy`, `DC=40`, поля `Success`/`Fail` без `m_`).
- **Проверка артефактов:** SQL DDL из `docs/STORY_ATLAS.md` успешно выполнен в `sqlite3 :memory:` (`user_version=1`, 11 основных таблиц + `texts_fts`), `checks/fixtures/story_atlas.json` провалидирован (17 файлов WotR + 8 файлов KM).
- **Ограничения:** только статическое исследование дампов и декомпила; динамические `Evaluator`-ссылки, проверки `CurrentDialog=true` и рантайм-патчи модов зафиксированы в границах `unknown`. Следующий шаг этапа 25 — [25.1.2](../tasks/25.1.2.md).


## 25.12.2026 · [25.1.2](../tasks/25.1.2.md) · Сборщик обогащённого индекса диалогов и квестов (`story_atlas.py`)

Реализован офлайн-сборщик [src/Metadata/story_atlas.py](../src/Metadata/story_atlas.py) (`build`, `status`, `verify`, схема `user_version = 1`) и автономные тесты [checks/StoryAtlasIndexTests.py](../checks/StoryAtlasIndexTests.py). Инструкция обновлена в [STORY_ATLAS.md](STORY_ATLAS.md). Игры не запускались.

```powershell
py -3.13 -B checks/StoryAtlasIndexTests.py -v
py -3.13 -B src/Metadata/story_atlas.py KM build
py -3.13 -B src/Metadata/story_atlas.py KM verify
py -3.13 -B src/Metadata/story_atlas.py WOTR build
py -3.13 -B src/Metadata/story_atlas.py WOTR verify
```

- **Офлайн-тесты (`checks/StoryAtlasIndexTests.py`, 3/3 OK, 0,21 с):** проверены фикстуры WotR и KM (`OrAndLogic`, эффективное отрицание, `MythicRequirement`/`AlignmentRequirement`, `Conditional` `IfTrue`/`IfFalse`, `DCModifiers` → `PcRace`, `m_ConflictingGroups`, `Meta.ShadowDeleted`, `DialogOnClick`/`CommandStartDialog`, опущенные дефолты KM, `ambiguous_guid`, `damaged_json`, FTS5 RU/EN), отмена сборки с побайтовой сохранностью прежнего снимка, `stale`/`incompatible`, пропуск junction (`skipped_links`) и циклы диалогов.
- **Реальные снимки (Windows, Python 3.13):**

| Параметр | WotR (`artifacts/story-atlas/WOTR.sqlite`) | Kingmaker (`artifacts/story-atlas/KM.sqlite`) |
|---|---|---|
| Ревизия (`story_atlas`) | `dac84a2774bd25db9f2e20b98fd1405541b651f4a830c326c2e60ae603292553` | `3739e52ccb16d1c51f52a4a92005521a28e31894653dbad031755345924009cf` |
| Связанный `blueprints_revision` | `2861742a340cbf487bf039e61029b05d985fbf8702e0ee1ccdeb39f7b1a8d276` | `6e8003d4ad004cda32dda651006f17bbe599cf02f9dbb09853db641c8d6b1654` |
| Найдено / разобрано / пропущено не-сюжетных | `236 661` / `133 137` / `103 524` | `54 323` / `54 317` / `6` |
| `Meta.ShadowDeleted` / ошибки (`damaged`, `issues`) | `555` / `0`, `0` | `0` / `0`, `0` |
| `flow_edges` / `struct_edges` | `94 530` / `40 526` | `44 880` / `13 799` |
| `condition_trees` / `condition_atoms` | `24 173` / `40 658` | `10 096` / `18 932` |
| `action_trees` / `action_atoms` | `38 527` / `85 495` | `11 187` / `26 408` |
| `dialog_entries` | `1 513` | `1 075` |
| Время `build` / `status` / `verify` | `146,5 с` / `5,5 мс` / `52,7 с` (`current`) | `47,5 с` / `5,6 мс` / `10,4 с` (`current`) |

- **Сверка 5 контрольных сцен в собранных БД:**
  - WotR `MeetCamelia`: `Cue_0023` (`continue #0 First -> Cue_0024`, `#1 First -> Cue_0026`), `Cue_0024` (`NOT AnswerSelected(Answer_0020)`), `Cue_0026` (`OnShow: GainExp`, `OnStop: Recruit(Camelia_Companion)`), вход `command_start_dialog`.
  - WotR `Dialogue_Arueshalae_Main / Answer_0218`: точные AST-формулы `AND`/`NOT`/`OR` для диалога и ответа, 3 упорядоченных `next` с `Strategy=First`.
  - WotR `DLC1Travel_BookEvent`: условные входы `area_transition` (`conditional=1`), `Check_0013` (`SkillPerception`, `DC=46`, оба исхода `resolved`).
  - KM `OlegSvetlana_AfterBattleDialog`: два `dialog_on_click`, `Answer_0016` (`AlignmentShift LawfulEvil +1`), `Cue_0017` (`[if_true] LockFlag(TrapsAmbush)` + `OnShow.Conditional` `FlagUnlocked`).
  - KM `BookEvent_Boasting`: вход `command_start_dialog` (`Gate`), `Check_0005` (`CheckDiplomacy`, `DC=40`, `success`/`fail` `resolved`).
- **Ограничения:** аналитические витрины `state_impact`, `reactivity_index` и `injection_hooks` добавляются следующим шагом ([25.1.3](../tasks/25.1.3.md)); локальные SQLite-файлы `artifacts/story-atlas/*.sqlite` исключены из Git.


## 25.12.2026 · [25.1.3](../tasks/25.1.3.md) · Витрины `state_impact`, `reactivity_index` и `injection_hooks` (формат 2)

В [src/Metadata/story_atlas.py](../src/Metadata/story_atlas.py) добавлены три аналитические витрины (`state_impact`, `reactivity_index`, `injection_hooks`, формат `user_version = 2`) и CLI/Python-запросы `impact`, `reactivity` и `hooks`. Документация обновлена в [STORY_ATLAS.md](STORY_ATLAS.md). Игры не запускались.

```powershell
py -3.13 -B checks/StoryAtlasIndexTests.py -v
py -3.13 -B src/Metadata/story_atlas.py KM build
py -3.13 -B src/Metadata/story_atlas.py WOTR build
py -3.13 -B src/Metadata/story_atlas.py WOTR impact ArueshalaeQ3_WhatYouDreamOf_Quest --limit 5
py -3.13 -B src/Metadata/story_atlas.py WOTR reactivity --category mythic --subtype PlayerIsAeon --limit 5
py -3.13 -B src/Metadata/story_atlas.py WOTR hooks --node 1ca6cf08fceeac141a0df689cecc784a
```

- **Офлайн-тесты (`checks/StoryAtlasIndexTests.py`, 3/3 OK, 0,25 с):** проверены условные писатели (`Conditional` `IfFalse` → `conditional=1`), читатели, конфликтующие этюды (`TestAeonEtude` ↔ `TestClosedGateEtude`), все категории реактивности WotR/KM, отсутствие ложных текстовых упоминаний в `reactivity_index`, и разметка точек врезки (`answers_list`, `cue_sequence`, `cue_selection`, `etude_trigger`) с оценкой риска.
- **Реальные снимки формата 2:**
  - **WotR (`e45d13594d30…`, `build` 153,1 с, `0` ошибок):** `state_impact = 70 695`, `reactivity_index = 14 224` (`companion` 4 876, `item` 2 624, `mythic` 2 247, `alignment` 1 735, `skill` 1 559, `fact_deity_bg` 479, `race` 366, `class` 225, `kingdom` 93, `gender` 20), `injection_hooks = 33 669`.
  - **Kingmaker (`28c258ec3108…`, `build` 39,8 с, `0` ошибок):** `state_impact = 26 346`, `reactivity_index = 7 954` (`kingdom` 2 492, `companion` 1 940, `alignment` 1 626, `skill` 938, `item` 702, `fact_deity_bg` 153, `race` 64, `gender` 39), `injection_hooks = 13 019`.
- **Приёмочные запросы на реальных базах:**
  - `impact ArueshalaeRomance`: `24` писателя (`12` условных), `4` читателя, `12` связей жизненного цикла; `impact ArueshalaeRomance_Finished`: `2` писателя, `22` читателя, `4` эпилоговые реплики (54 мс).
  - `impact ArueshalaeQ3_WhatYouDreamOf_Quest`: `18` прямых читателей, `47` связей по дочерним целям, `4` эпилоговые реплики (`Cue_0452`, `Cue_0458`, `Cue_0462`, `Cue_0576`).
  - `impact AneviaAndIrabeth_Position`: `46` конфликтующих этюдов по `m_ConflictingGroups` (живой join без `O(N^2)` раздувания таблицы).
  - `reactivity`: `SkillPerception` = `193` проверки; `PlayerIsAeon` = `323` проверки.
  - `hooks`: `AnswersList_0003` (`37 answers; 53 incoming; 0 checks`, `risk=medium`), `AnswersList_0009` в `MeetCamelia` (`5 answers; 5 incoming; 0 checks`, `risk=medium`, 5,8 мс), `Cue_0023` (`Continue First, 2 cues`, `risk=low`).
- **Ограничения:** риск `injection_hooks` отражает статическую структуру дампа (входящие рёбра, `ShowOnce`, конфликты этюдов, зависимые проверки) и не учитывает динамические Harmony-патчи сторонних модов. Следующий шаг этапа 25 — [25.2.1](../tasks/25.2.1.md).


## 25.12.2026 · [25.2.1](../tasks/25.2.1.md) · Компактный графовый формат и 8 CLI-команд (`story_atlas_query.py`)

Реализован модуль запросов [src/Metadata/story_atlas_query.py](../src/Metadata/story_atlas_query.py), подключены все 8 агентских CLI-команд (`catalog`, `dialog`, `quest`, `search`, `impact`, `reactivity`, `hooks`, `export-md`) в [src/Metadata/story_atlas.py](../src/Metadata/story_atlas.py) и добавлены тесты [checks/StoryAtlasCliTests.py](../checks/StoryAtlasCliTests.py). Документация обновлена в [STORY_ATLAS.md](STORY_ATLAS.md). Игры не запускались.

```powershell
py -3.13 -B checks/StoryAtlasIndexTests.py -v
py -3.13 -B checks/StoryAtlasCliTests.py -v
py -3.13 -B src/Metadata/story_atlas.py WOTR dialog MeetCamelia --detail skeleton
py -3.13 -B src/Metadata/story_atlas.py WOTR export-md MeetCamelia --lang ru --raw
```

- **Офлайн-тесты (`StoryAtlasIndexTests.py` 3/3 OK, `StoryAtlasCliTests.py` 1/1 OK):** подтверждены все 8 команд на фикстурах WotR и KM, пагинация с полным восстановлением графа без дублей, отказ при `stale revision` (код 4), неверном `cursor` (код 5) и отсутствующей цели (код 2), Mermaid-экспорт для диалогов (`flowchart TD`) и квестов (`flowchart LR`).
- **Замеры и проверки на реальных снимках WotR и Kingmaker:**
  - `MeetCamelia`: сырые `.jbp` = `38 805` Б → `skeleton` = `6 123` Б (**в 6,3× компактнее**), `standard` RU = `9 298` Б, `full` = `18 460` Б, `export-md` = `2 977` Б (60 строк, `22/22` узла, `26` рёбер, `1` вход).
  - `Dialogue_Arueshalae_Main`: `280` узлов, 1-я страница (`limit=50`, `skeleton`) = `25 088` Б (`remaining=230`), 2-я страница по `cursor` + `revision` не пересекается с 1-й (`remaining=180`).
  - `catalog`: `62` книжных/межглавных диалога WotR, мифическая реактивность по актам (`c5: 92`, `c3: 64`, `c4: 42`, `companions: 41`, `dlc1: 32`), `161` квест KM.
  - `quest`: WotR `ArueshalaeQ3_WhatYouDreamOf_Quest` (`7` целей, `8` диалогов, `40` состояний, `4` эпилога, `65` касаний), KM `SeedsOfLife` (`4` цели, `5` диалогов, `11` состояний, `18` касаний).
  - `search`: WotR `'Камелия'` (`Cue`: `334`), KM `'Oleg'` (`Dialog`: `6`).
- **Ограничения:** обход больших диалогов ограничен параметрами `depth` (`1..25`) и `limit` (`1..500`); узлы за границей текущей страницы помечаются `outsidePage=true` с сохранением валидного алиаса в `aliases`. Следующие разблокированные шаги — [25.2.2](../tasks/25.2.2.md) (MCP `pfkit_story`) и [25.3.1](../tasks/25.3.1.md) (веб-Атлас для человека).


## 25.12.2026 · [25.2.2](../tasks/25.2.2.md) · Инструмент MCP `pfkit_story` (34 инструмента)

В `src/Mcp` ([McpServer.cs](../src/Mcp/McpServer.cs), [ToolkitEngine.cs](../src/Mcp/ToolkitEngine.cs), [Program.cs](../src/Mcp/Program.cs)) добавлен read-only, идемпотентный инструмент `pfkit_story` поверх [story_atlas.py](../src/Metadata/story_atlas.py) (`catalog`, `search`, `dialog`, `quest`, `impact`, `reactivity`, `hooks`, до 8 параллельных запросов, отмена по `notifications/cancelled`, таймаут 10 с, потолок 65 536 символов). Добавлен тест [checks/StoryAtlasMcpTests.py](../checks/StoryAtlasMcpTests.py), обновлены [checks/McpTests.ps1](../checks/McpTests.ps1) и [docs/MCP.md](MCP.md). Игры не запускались.

```powershell
dotnet build src/Mcp/Mcp.csproj -c Release -o artifacts/mcp/staging-2522
dotnet artifacts/mcp/staging-2522/PathfinderMcp.dll test
$env:PFKIT_MCP_DLL = (Resolve-Path artifacts/mcp/staging-2522/PathfinderMcp.dll).Path
py -3.13 -B checks/StoryAtlasMcpTests.py
./checks/McpTests.ps1 -McpDll artifacts/mcp/staging-2522/PathfinderMcp.dll
```

- **Результаты проверок:**
  - `Mcp.csproj` Release: 0 предупреждений, 0 ошибок (1,47 с).
  - `PathfinderMcp.dll test`: PASS (34 инструмента, строгие схемы `pfkit_story`, отклонение неизвестных полей, неверного `detail`/`cursor`/`revision`).
  - `checks/StoryAtlasMcpTests.py`: PASS (22 вызова через stdio JSON-RPC + сверка паритета `cli pfkit_story` на WotR и Kingmaker, все 7 действий, пагинация `Dialogue_Arueshalae_Main` без дублей, отказы `stale_revision`, `invalid_cursor`, `not_found`, `invalid_arguments`, срабатывание потолка `result_too_large` на `Dialogue_Arueshalae_Main` с `detail="full"`, `index_unavailable` на пустом кэше без создания `artifacts/story-atlas`).
  - `checks/McpTests.ps1`: PASS (включая `McpConfig.ps1 install/verify/restore` с 34 инструментами).
- **Ограничения:** во время сессии `src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll` удерживалась активным процессом MCP-сервера клиента (`PID 9376`), поэтому сборка и тесты выполнялись на `artifacts/mcp/staging-2522/PathfinderMcp.dll` — после перезапуска MCP-клиента выполнить `dotnet build src/Mcp/Mcp.csproj -c Release`. Следующий шаг агентской ветки — [25.2.3](../tasks/25.2.3.md).


## 25.12.2026 · [25.2.3](../tasks/25.2.3.md) · Оценка сохранений `.zks` и проверка конфликтов в `story_atlas.py` и `pfkit_story`

Добавлен модуль read-only оценки `.zks` и проверки конфликтов этюдов [src/Metadata/story_atlas_save.py](../src/Metadata/story_atlas_save.py), подключён `--save-id` в `dialog`/`quest` и подкоманда `check-conflicts` в [src/Metadata/story_atlas.py](../src/Metadata/story_atlas.py) и [src/Metadata/story_atlas_query.py](../src/Metadata/story_atlas_query.py), а также `saveId` и `action="check_conflicts"` в MCP `pfkit_story` ([McpServer.cs](../src/Mcp/McpServer.cs), [ToolkitEngine.cs](../src/Mcp/ToolkitEngine.cs), [Program.cs](../src/Mcp/Program.cs)). Добавлены тесты [checks/StoryAtlasSaveTests.py](../checks/StoryAtlasSaveTests.py), расширены [checks/StoryAtlasMcpTests.py](../checks/StoryAtlasMcpTests.py), обновлены [docs/STORY_ATLAS.md](STORY_ATLAS.md) и [docs/MCP.md](MCP.md). Игры не запускались.

```powershell
dotnet build src/Mcp/Mcp.csproj -c Release -o artifacts/mcp/staging-2523
dotnet artifacts/mcp/staging-2523/PathfinderMcp.dll test
py -3.13 -B checks/StoryAtlasIndexTests.py -v
py -3.13 -B checks/StoryAtlasCliTests.py -v
py -3.13 -B checks/StoryAtlasSaveTests.py -v
$env:PFKIT_MCP_DLL = (Resolve-Path artifacts/mcp/staging-2523/PathfinderMcp.dll).Path
py -3.13 -B checks/StoryAtlasMcpTests.py
pwsh -NoProfile -File checks/McpTests.ps1 -McpDll artifacts/mcp/staging-2523/PathfinderMcp.dll
```

- **Результаты проверок:**
  - `Mcp.csproj` Release: 0 предупреждений, 0 ошибок (`2,44` с). `PathfinderMcp.dll test`: PASS (включая `saveId:"../escape"` → `path_violation` и `check_conflicts` с пустым `guids` → `invalid_arguments`).
  - `StoryAtlasIndexTests.py`: `3/3 OK`; `StoryAtlasCliTests.py`: `1/1 OK`; `StoryAtlasSaveTests.py`: `3/3 OK` (трёхзначная логика `AND`/`OR`/`NOT`, `CurrentDialog=true` → `unknown`, `ShowOnce` vs повторяемый узел, `ShowOnceCurrentDialog`, `MythicRequirement`, `SelectConditions`, синтетические `.zks` WotR и KM, `path_violation`, `invalid_save`, неизменность SHA-256).
  - `StoryAtlasMcpTests.py`: PASS (`31` вызов через stdio MCP + паритет `cli pfkit_story` на `catalog` и `check_conflicts`). На реальных парных сохранениях этапа 05 (`29AD2F392CD77793697AAEE8A69BBB693DB59F79EBEB885A61260A4D53F42C3B` vs `482EE5F09A48D53259EF7BCC1BFEEFB8E3D6FD6A72FEC5EB6E53B134BE4AE0A4`):
    - `Dialogue_Arueshalae_Main / Answer_0237` (`110f4150cd4aeba469b20663a386d581`): на положительной копии `status="available"` (`seen=true`, повторяемый ответ `ShowOnce=false`), на отрицательной — `status="blocked"` с причиной `EtudeStatus(ArueshalaeRomance_Active): actual=Completed, expected=Playing`.
    - `Leadership_2_Dialogue / Cue_0003`: сохраняет `status="unknown"` с причиной `CompanionInParty(Seelah_Companion): not evaluable from .zks alone`.
    - `quest` с `saveId`: проверен на WotR (`ArueshalaeQ3_WhatYouDreamOf_Quest` → `NotStarted`) и KM (`05D03225...`, `Quest_FirstSteps` → `Started`, `Obj_1-GoOut` → `Completed`).
    - `check_conflicts` (`AneviaAndIrabeth_Position`, `Coronation_AneviaPosition` + POS `saveId`): `hasConflicts=true`, `1` парный конфликт и `21` конфликт с активными этюдами сохранения.
    - SHA-256 всех использованных `.zks` архивов идентичны до и после проверок.
  - `checks/McpTests.ps1`: PASS (все проверки MCP, рецептов, паритета и `McpConfig`).
- **Ограничения:** резидентный процесс MCP-клиента удерживает `src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll`, поэтому проверка выполнялась на `artifacts/mcp/staging-2523/PathfinderMcp.dll`; после перезапуска MCP-клиента выполнить `dotnet build src/Mcp/Mcp.csproj -c Release`. Ветка агентского API (`25.2.1`–`25.2.3`) полностью закрыта; следующий шаг этапа 25 — [25.3.1](../tasks/25.3.1.md) (веб-Атлас для человека).


## 25.12.2026 · [25.3.1](../tasks/25.3.1.md) · Оболочка веб-Атласа, каталог актов и макро-карта квестов

Создана локальная веб-оболочка Сюжетного Атласа для человека: точка запуска `Pathfinder Story Atlas.pyw`, read-only HTTP-сервер [src/Metadata/story_viewer.py](../src/Metadata/story_viewer.py) на `127.0.0.1` и 100% офлайн-интерфейс в `src/Metadata/story_atlas_ui/` (`index.html`, `app.css`, `app.js`). Добавлены автотесты [checks/StoryAtlasWebTests.py](../checks/StoryAtlasWebTests.py), обновлена документация [STORY_ATLAS.md](STORY_ATLAS.md). Игры не запускались.

```powershell
py -3.13 -B checks/StoryAtlasWebTests.py -v
py -3.13 -B src/Metadata/story_viewer.py --no-open
```

- **Офлайн-тесты (`StoryAtlasWebTests.py`, `4/4 OK`):** проверено отсутствие внешних URL и inline-стилей (`style-src 'self'`), безопасная деградация при отсутствующем снимке игры, защита маршрута (`404`) и `Origin` (`403`), полный набор read-only API (`status`, `tree`, `act_items`, `search` RU/EN, `quest_map`, `dialog`, `impact`) на реальных снимках WotR и Kingmaker, автозавершение сервера по `leave` (~4 с) и немедленная остановка по `quit`.
- **Сквозная проверка в браузере (`1440×900`):** после устранения inline-стилей и доработки ширины SVG получено `0` консольных/CSP-ошибок и `0` сетевых ошибок (`13/13` запросов `200 OK`); подтверждены стартовый обзор и дерево актов WotR/KM, макро-карты `ArueshalaeQ3_WhatYouDreamOf_Quest` («О чем ты грезишь?») и `SeedsOfLife` («Семя беды») без наложения текста и обрезки 4-й колонки, переход из макро-карты в `Dialogue_Arueshalae_Main` с очисткой разметки Owlcat (`{n}`/`{g}`/`{d}`), возврат `←`, поиск на русском (`Камелия`, `382`) и английском (`Oleg`, `200`), сброс поиска при смене игры, переключение тёмной/светлой тем и штатное завершение сервера кнопкой «Завершить» (`exit code 0`).
- **Ограничения:** экран диалога в `25.3.1` показывает структурированное дерево реплик и условий; полноценный интерактивный граф ветвления с панорамированием, зумом, петлями и миникартой реализуется в [25.3.2](../tasks/25.3.2.md).

- **Доработка UX и масштаба макро-карты (25.12.2026):** убрано авто-растягивание SVG по `width: 100%` (раздувавшее плитки на ультрашироких экранах); заданы физические размеры с переключением плотности (`Компактно` `186×34`, `Стандарт` `214×42`, `Крупно` `248×50`), масштабом `−`/`100%`/`+`/`Вместить` (`45%–180%`), `Ctrl + колесо`, панорамированием мышью, кнопкой `Показать все`, живой инфо-строкой при наведении, сворачиванием каталога (`◧ Каталог` / `[`), очисткой `{mf|м|ж}`, переводом групп Kingmaker (`Пролог`, `Глава 7 · Финал`, `Прочие квесты`), подсветкой поиска `<mark>` и сохранением открытых актов при фильтрации. Повторно подтверждено `StoryAtlasWebTests.py` (`4/4 OK`) и живой проверкой в браузере на `BitterRival` («Злейший соперник») с `0` консольных/CSP-ошибок.


## 26.12.2026 · [25.3.2](../tasks/25.3.2.md) · Интерактивный визуальный граф ветвления диалога

Добавлен эндпоинт `action="dialog_graph"` в [src/Metadata/story_viewer.py](../src/Metadata/story_viewer.py) и 100% офлайн графовый движок [src/Metadata/story_atlas_ui/graph.js](../src/Metadata/story_atlas_ui/graph.js) (подключён в `index.html`, `app.css`, `app.js`). Расширены автотесты [checks/StoryAtlasWebTests.py](../checks/StoryAtlasWebTests.py) и документация [STORY_ATLAS.md](STORY_ATLAS.md). Игры не запускались.

```powershell
py -3.13 -B checks/StoryAtlasWebTests.py -v
py -3.13 -B src/Metadata/story_viewer.py --no-open
```

- **Офлайн-тесты (`StoryAtlasWebTests.py`, `4/4 OK`):** проверены отсутствие внешних URL и inline-стилей (`style-src 'self'`) в `graph.js`, раздача `/assets/graph.js` и ответы `dialog_graph` на `MeetCamelia` (`22` узла, `Cue_0023` `Continue[0..1]` `First`), `Dialogue_Arueshalae_Main` (полный граф и фокус `AnswersList_0003`), `DLC1Travel_BookEvent` (`BookPage`, `Check`, `success`/`fail`) и `OlegSvetlana_AfterBattleDialog` (KM).
- **Живая сквозная проверка в браузере (`1440×900`):**
  - `MeetCamelia`: `22/22` узла, **`0` перекрытий карточек**, `4` петли возврата (`↺ петля` к `AnswersList_0009`), метки `#0 First`/`#1 First`, миникарта, подсветка путей от корня, поиск `Answer_0020` (`1/2`), переключение «Линейный скрипт» (`5` ссылок `↺ Переход к`) ↔ «Граф», копирование GUID/имени/пути.
  - `Dialogue_Arueshalae_Main`: автосворачивание глубоких подветвей (`77/291`, `55` кнопок `+N`), фокус `AnswersList_0003` (`90/232`, `23` петли) и полный граф (`291/291`, `82` петли) — **`0` перекрытий карточек и меток веера** во всех режимах; поиск `Answer_0218` (`1/1`) с авторазворачиванием и центровкой.
  - `DLC1Travel_BookEvent`: `49/49` узлов (`0` перекрытий), свёрнутые точки входа (`4 + ещё 15`), `6` `BookPage`, `2` `Check`, зелёные `✓ Успех` и красные `✕ Провал`.
  - **`0` консольных/CSP-ошибок**, **`0` посторонних `null` в DOM**, штатное завершение сервера (`exit code 0`).
- **Ограничения:** правая панель инспектора с деревом `AND`/`OR`/`NOT`, вкладкой `Impact`, фильтром RPG-реактивности и режимом точек врезки реализуется в [25.3.3](../tasks/25.3.3.md).


## 26.12.2026 · [25.3.3](../tasks/25.3.3.md) · Инспектор условий, последствий, реактивности и точек врезки

Расширен [src/Metadata/story_viewer.py](../src/Metadata/story_viewer.py) (AST условий/действий, `refNames`, `reactivity`, `hooks` в `dialog_graph`, `action="raw_node"` и `action="reactivity_overview"`), создан 100% офлайн модуль [src/Metadata/story_atlas_ui/inspector.js](../src/Metadata/story_atlas_ui/inspector.js) и интегрирован в `graph.js`, `app.js`, `app.css`, `index.html`. Расширены [checks/StoryAtlasWebTests.py](../checks/StoryAtlasWebTests.py) и [docs/STORY_ATLAS.md](STORY_ATLAS.md). Игры не запускались.

```powershell
py -3.13 -B checks/StoryAtlasWebTests.py -v
py -3.13 -B src/Metadata/story_viewer.py --no-open
```

- **Офлайн-тесты (`StoryAtlasWebTests.py`, `4/4 OK`):** проверены отсутствие внешних URL и inline-стилей (`style-src 'self'`) в `inspector.js`, выдача `/assets/inspector.js`, поля `refNames`/`reactivity`/`hooks`/`ast` в `dialog_graph`, чтение `.jbp` через `raw_node` и `reactivity_overview` для WotR и Kingmaker.
- **Живая сквозная проверка в браузере (`1440×900`):**
  - `Dialogue_Arueshalae_Main / Answer_0218`: в правой панели инспектора отображено полное визуальное дерево `ShowConditions → AND(EtudeStatus PlayerIsAeon, NOT QuestStatus ArueshalaeQ3_WhatYouDreamOf_Quest, OR(AnswerSelected Answer_0293, AnswerSelected Answer_0100_ArushaAeon))`; по клику на `PlayerIsAeon` загружен встроенный Impact (`4` писателя, `266` читателей, `2` эпилога); вкладка «Сырой JSON» показала исходный `.jbp` (`3455` символов).
  - Режим «Точки врезки (64)» разметил `AnswersList_0003` (`HOOK · medium`) с карточкой риска и кнопкой «Копировать ТЗ для агента»; фильтр реактивности `Мифик (5)` подсветил `5` узлов `.is-react-hit` прямо на графе.
  - Экран «Реактивность RPG»: `10` категорий и `18` актов, фильтр `Мифик (2247)` → переход в `Wardstone_BookEvent` → возврат `← Назад` по истории; глобальный поиск `ArueshalaeRomance_Active` открыл Impact (`5` писателей, `89` читателей).
  - **`0` консольных/CSP-ошибок**, **`0` посторонних `null`**, штатное завершение сервера (`exit code 0`).
- **Ограничения:** наложение `.zks` сохранений и визуальное сравнение двух сохранений на графе реализуются в [25.3.4](../tasks/25.3.4.md).


## 26.12.2026 · [25.3.4](../tasks/25.3.4.md) · Наложение сохранений `.zks` и сравнение веток в веб-Атласе

Подключён браузерный парсер [src/Metadata/save.js](../src/Metadata/save.js) через `assets/save.js` в [src/Metadata/story_viewer.py](../src/Metadata/story_viewer.py), создан модуль [src/Metadata/story_atlas_ui/save_overlay.js](../src/Metadata/story_atlas_ui/save_overlay.js) и интегрирован в `index.html`, `app.js`, `graph.js`, `inspector.js`, `app.css`. Обновлены [checks/StoryAtlasWebTests.py](../checks/StoryAtlasWebTests.py) и [docs/STORY_ATLAS.md](STORY_ATLAS.md). Игры не запускались.

```powershell
py -3.13 -B checks/StoryAtlasWebTests.py -v
py -3.13 -B src/Metadata/story_viewer.py --no-open
```

- **Офлайн-тесты (`StoryAtlasWebTests.py`, `4/4 OK`):** проверены отсутствие внешних URL и inline-стилей (`style-src 'self'`) в `save_overlay.js` и выдача `assets/save.js` и `assets/save_overlay.js`.
- **Живая сквозная проверка в браузере (`1440×900`) на реальных `.zks` этапа 05 (`pos.zks` = `29AD2F39...`, `neg.zks` = `482EE5F0...`) и `km.zks` (`05D03225...`):**
  - Одиночный оверлей (`pos.zks`): `Dialogue_Arueshalae_Main / Answer_0237` — статус `Доступно сейчас` (`sv-available`), ветка `ArueshalaeRomance_Active` подсвечена `✓` (`факт=Playing, нужно=Playing`).
  - Сравнение двух сохранений (`pos.zks → neg.zks`): `Answer_0237` — статус `Заблокировано` (`sv-blocked`), diff-бейдж `Изменение: − закрылось` (`diff-closed`), ветка `ArueshalaeRomance_Active` подсвечена `✕` (`факт=Completed, нужно=Playing`).
  - `⇄ Поменять` (`neg.zks → pos.zks`): `Answer_0237` переключился на `Доступно сейчас` + `Изменение: + открылось` (`diff-opened`); «Сводка отличий» показала `10` изменений (`Флаги (1)`, `Этюды (5)`, `Выбранные ответы (2)`, `Показанные реплики (2)`).
  - Кросс-игровая защита (`km.zks` в WotR): выведено предупреждение `Не удалось загрузить km.zks: Сохранение другой игры. Откройте соответствующее досье.`, интерфейс не упал.
  - **`0` консольных/CSP-ошибок**, **`0` неудачных сетевых запросов**, штатная остановка сервера (`exit code 0`).
- **Ограничения:** финальная сквозная приёмка всех контуров этапа 25 (WotR + Kingmaker, CLI + MCP + веб-Атлас + документация) выполняется в завершающей карточке [25.4.1](../tasks/25.4.1.md).


## 26.12.2026 · [25.4.1](../tasks/25.4.1.md) · Сквозная приёмка этапа 25 (WotR + Kingmaker) — Этап 25 завершён (11/11)

Созданы сквозная сверка [checks/StoryAtlasAcceptance.py](../checks/StoryAtlasAcceptance.py), бенчмарк [checks/StoryAtlasBenchmark.py](../checks/StoryAtlasBenchmark.py) и автоматический Playwright UI-тест [checks/StoryAtlasViewerTests.cjs](../checks/StoryAtlasViewerTests.cjs). Добавлена явная маркировка статического дампа (`"sourceNote": "static_dump_only"` в CLI/MCP `pfkit_story` и `стат. дамп` в веб-Атласе), устранён race condition рендеринга при быстрой смене экранов (`renderSeq`) и 404 `/favicon.ico` в `index.html`. Игры не запускались.

```powershell
dotnet build src/Mcp/Mcp.csproj -c Release -o artifacts/mcp/staging-2541
$env:PFKIT_MCP_DLL = (Resolve-Path artifacts/mcp/staging-2541/PathfinderMcp.dll).Path
dotnet $env:PFKIT_MCP_DLL test
py -3.13 -B checks/StoryAtlasIndexTests.py -v
py -3.13 -B checks/StoryAtlasCliTests.py -v
py -3.13 -B checks/StoryAtlasSaveTests.py -v
py -3.13 -B checks/StoryAtlasWebTests.py -v
py -3.13 -B checks/StoryAtlasMcpTests.py
py -3.13 -B checks/StoryAtlasAcceptance.py
py -3.13 -B checks/StoryAtlasBenchmark.py
node checks/StoryAtlasViewerTests.cjs
```

- **Результаты всех проверок:**
  - `PathfinderMcp.dll test`: PASS; `StoryAtlasIndexTests.py`: `3/3 OK`; `StoryAtlasCliTests.py`: `1/1 OK`; `StoryAtlasSaveTests.py`: `3/3 OK`; `StoryAtlasWebTests.py`: `4/4 OK`; `StoryAtlasMcpTests.py`: PASS (`31` вызов).
  - `StoryAtlasAcceptance.py`: PASS (подтверждён паритет сырых `.jbp`/`.json` ↔ CLI ↔ MCP ↔ Web для WotR `MeetCamelia`, `Dialogue_Arueshalae_Main / Answer_0218`, `DLC1Travel_BookEvent`, парных `.zks` этапа 05 с неизменностью SHA-256 и `check_conflicts`, а также Kingmaker `OlegSvetlana_AfterBattleDialog`, `SeedsOfLife`, `BookEvent_Boasting` и всех отрицательных контрактов; отчёт в `artifacts/story-atlas/acceptance-report.json`).
  - `StoryAtlasBenchmark.py`: WotR (`279,5 МБ`, `rev e45d1359`, `dialog_hub=33,6 мс`, `dialog_graph=60,1 мс`, `quest_map=59,0 мс`, `impact=49,6 мс`, `search=244,1 мс`), KM (`130,4 МБ`, `rev 28c258ec`, `dialog_hub=8,0 мс`, `dialog_graph=16,7 мс`, `quest_map=42,6 мс`, `impact=24,9 мс`, `search=88,9 мс`), пиковая память `33,8 МБ` (отчёт в `artifacts/story-atlas/acceptance-benchmark.json`).
  - `StoryAtlasViewerTests.cjs` (Playwright Chrome `1440×900`): PASS (`0` pageerror, `0` console error, `0` перекрытий карточек на `MeetCamelia`, подтверждены макро-карта квеста, граф диалога, инспектор AST/Impact/Raw JSON, точки врезки `AnswersList_0003`, парные `.zks` `pos.zks`/`neg.zks` с `⇄ Поменять` и кросс-игровым предупреждением `km.zks`, обзор «Реактивность RPG», Kingmaker `SeedsOfLife` + поиск `Oleg`, `6` снимков в `artifacts/story-atlas/viewer/`).
- **Ограничения:** резидентный процесс MCP-клиента удерживает `src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll`, поэтому проверка выполнялась на `artifacts/mcp/staging-2541/PathfinderMcp.dll`; после перезапуска MCP-клиента пересобрать `src/Mcp/Mcp.csproj -c Release`. Этап 25 закрыт полностью (`11/11`).


## 26.12.2026 · [13.3.2](../tasks/13.3.2.md) · Отчёт о последствиях обновления для модов — Этап 13 завершён (10/10)

Создан анализатор [src/Metadata/update_impact.py](../src/Metadata/update_impact.py) (`snapshot`, `compare`), автономные приёмочные тесты [checks/UpdateImpactTests.py](../checks/UpdateImpactTests.py) и раздел в [docs/MODCHECK.md](MODCHECK.md). Игры не запускались, пользовательский профиль модов не изменялся (`profileMutated: false`).

```powershell
py -3.13 -B checks/UpdateImpactTests.py -v
py -3.13 -B src/Metadata/update_impact.py snapshot WOTR --out artifacts/update-impact/WOTR/baseline.json
py -3.13 -B src/Metadata/update_impact.py compare WOTR --before artifacts/update-impact/WOTR/baseline.json --output artifacts/update-impact/WOTR/self-compare.json
```

- **Офлайн-тесты (`UpdateImpactTests.py`, `7/7 OK` за `1,04 с`):** подтверждены классификация `api_signature_changed` с указанием на конкретный Harmony-патч (`CombatOverhaul.DamagePatch.Prefix`), `blueprint_removed` с указанием на OMM-мод (`ItemTweaks`), приоритетный `recheckOrder` (сначала активные API-поломки, затем блюпринты, затем локализация и выключенные моды), неразрушающее поведение правок локализации (`localization_changed`, `breaksApi=false`, `apiStatus="ok"`), пустая разница на том же снимке (`status="clean"`), корректная обработка смены `AssemblyVersion` без поломки сигнатур, защита от ложного массового удаления при пустом/отсутствующем входе (`status="incomplete_input"`, код `2`, `0` ложных удалений), статус `no_baseline` при первом запуске без базы и запрет кросс-игрового сравнения (`WOTR` vs `KM`).
- **Проверка на реальном локальном профиле WotR (`Assembly-CSharp.dll` SHA-256 `2CB7160B7154D4FFACC77B9C51B1EB26199E1294300F04FDFC073367B2EF8953`, ревизия блюпринтов `2861742a340cbf487bf039e61029b05d985fbf8702e0ee1ccdeb39f7b1a8d276`):** `snapshot` зафиксировал `1266` отслеживаемых целей API и `5134` отслеживаемых блюпринтов в `artifacts/update-impact/WOTR/baseline.json`; повторный `compare` на том же снимке вернул `status="clean"`, `totalChanges=0`, `affectedMods=0`, `exit code 0` (артефакт в `artifacts/update-impact/WOTR/self-compare.json`).
- **Ограничения:** анализ опирается на статические индексы API/блюпринтов и карту патчей (`patch_map.py`); динамически вычисляемые в рантайме цели (`HarmonyTargetMethod`, рефлексия из строковых выражений) и поведение сторонних DLL вне `Managed` требуют подтверждения отдельным изолированным прогоном. Этап 13 закрыт полностью (`10/10`).


## 26.12.2026 · [23.1.1](../tasks/23.1.1.md) · Реестр игровых классов и границы охвата (WotR + Kingmaker)

Создан построитель и инспектор реестров классов и архетипов [src/Metadata/class_registry.py](../src/Metadata/class_registry.py) (`build`, `summary`, `inspect`) и регрессионные тесты [checks/ClassRegistryTests.py](../checks/ClassRegistryTests.py). Игры не запускались.

```powershell
py -3.13 -B checks/ClassRegistryTests.py -v
py -3.13 -B src/Metadata/class_registry.py build ALL
py -3.13 -B src/Metadata/class_registry.py inspect WOTR DivineHunterArchetype
```

- **Офлайн-тесты (`ClassRegistryTests.py`, `3/3 OK` за `0,33 с`):** подтверждены разделение категорий (`base`/`prestige`/`mythic`/`service`/`uncertain`), сохранение одинаковых имён под разными GUID без объединения (`DivineHunterArchetype` у `HunterClass` и `PaladinClass`), явная пометка непривязанного архетипа (`unlinked_archetype`), безопасная деградация в `uncertain` (`missing_blueprint_root`) при отсутствии `BlueprintRoot` и формат Kingmaker (`Blueprint:<guid>:<name>`).
- **Реальные снимки обеих игр (сохранены в `artifacts/classes/{WOTR,KM}-registry.json`):**
  - **WotR** (ревизия блюпринтов `2861742a340cbf487bf039e61029b05d985fbf8702e0ee1ccdeb39f7b1a8d276`, `Assembly-CSharp.dll` SHA-256 `2CB7160B7154D4FFACC77B9C51B1EB26199E1294300F04FDFC073367B2EF8953`): `74` класса (`27` base, `13` prestige, `14` mythic, `20` service, `0` uncertain) и `213` архетипов (`197` base, `12` service, `4` uncertain — `unlinked_archetype`: `BodyguardArchetype`, `CauldronWitchArchetype`, `ElementalMasterArchetype`, `FighterSwordAndBoard`). Коллизии имён сохранены отдельно: `DivineHunterArchetype` (`f996f0a1...` Hunter vs `fec08c1a...` Paladin), `SeekerArchetype` (`c539d65b...` Oracle vs `7229db6f...` Sorcerer), `5` локализованных дубликатов классов (в т.ч. `LegendClass`/`FakeLegendClass`).
  - **Kingmaker** (ревизия блюпринтов `6e8003d4ad004cda32dda651006f17bbe599cf02f9dbb09853db641c8d6b1654`, `Assembly-CSharp.dll` SHA-256 `3B6450FFEC440E296E586F71C711B195AED144B28D53E1CBB29406D18FEF5AFB`): `41` класс (`17` base, `7` prestige, `0` mythic, `17` service, `0` uncertain) и `51` архетип (`48` base, `2` service, `1` uncertain — `FighterSwordAndBoard`).
- **Ручная сверка эталонов с исходными полями:** WotR — `FighterClass` (`base`, `D10`), `DuelistClass` (`prestige`, `PrestigeClass=true`), `AngelMythicClass` (`mythic`, `m_CharacterMythics`), служебные `MonsterMythicClass` (`service/monster_mythic`, `IsMythic=true` вне `m_CharacterMythics`) и `AnimalClass` (`service/pet`); Kingmaker — `FighterClass` (`base`, `D10`), `SwordlordClass` (`prestige`, «Владыка мечей Алдори»), служебные `AnimalClass` (`service/pet`) и `AberrationClass` (`service/npc_or_monster`). У 100% кандидатов обеих игр указана категория либо `uncertaintyReason`.
- **Ограничения:** реестр отражает статические дампы ванильных игр без рантайм-патчей модов, проверок владения DLC и живого UI генерации персонажа. Следующий шаг этапа 23 — [23.1.2](../tasks/23.1.2.md).


## 26.12.2026 · [23.1.2](../tasks/23.1.2.md) · Источники и достоверность выводов о классе (WotR + Kingmaker)

Создан движок модели свидетельств [src/Metadata/class_evidence.py](../src/Metadata/class_evidence.py) (`extract`, `evaluate`), приёмочные тесты [checks/ClassEvidenceTests.py](../checks/ClassEvidenceTests.py) и документация этапа 23 [docs/CLASS_LAB.md](CLASS_LAB.md). Игры не запускались.

```powershell
py -3.13 -B checks/ClassEvidenceTests.py -v
py -3.13 -B src/Metadata/class_evidence.py extract WOTR FighterClass
py -3.13 -B src/Metadata/class_evidence.py extract KM SwordlordClass
```

- **Офлайн-тесты (`ClassEvidenceTests.py`, `5/5 OK` за `0,13 с`):** подтверждены все 6 видов свидетельств (`data`, `code`, `observation`, `calculation`, `interpretation`, `hypothesis`), отклонение неизвестного вида, выявление конфликта `observation_vs_interpretation` на одном свойстве с сохранением обеих версий и их ссылок `sourceRef`, пометка устаревания (`freshness="stale"`) при смене `blueprintRevision`, `gameAssemblySha256`, `apiAssemblyVersion` или `modProfile`, а также правило `observationStatus="not_observed"` (`absenceOfObservationDoesNotDisprove=true`: отсутствие наблюдения не доказывает отсутствие механики).
- **Сверка на реальных данных обеих игр** (WotR rev `2861742a...`, `Assembly-CSharp` SHA-256 `2CB7160B...`; Kingmaker rev `6e8003d4...`, `Assembly-CSharp` SHA-256 `3B6450FF...`): для `WOTR` (`FighterClass`, `AngelMythicClass`) и `KM` (`FighterClass`, `SwordlordClass`) извлечены по `7` проверяемых утверждений видов `data`, `code` (с подтверждённым `type_declaration` в декомпиле C# для `BlueprintCharacterClass::HitDie` и `PrestigeClass`) и `interpretation` (`LocalizedDescription`), `stale=0`, все свойства без живого прогона явно помечены `not_observed`.
- **Ограничения:** извлечение `extract` покрывает базовые статические свойства класса/архетипа (`vanilla_static`); живые наблюдения (`observation`) и расчёты прогрессии (`calculation`) подключаются на следующих шагах этапа 23 ([23.1.3](../tasks/23.1.3.md), [23.2.1](../tasks/23.2.1.md), [23.6.2](../tasks/23.6.2.md)).


## 26.12.2026 · [12.1.2](../tasks/12.1.2.md) · Прогрессии персонажей и требования (WotR + Kingmaker)

Создан анализатор прогрессий, замен архетипов и обратного поиска способностей [src/Metadata/progressions.py](../src/Metadata/progressions.py) (`build`, `diff-archetype`, `who-grants`, `mythic-paths`), тесты [checks/ProgressionsTests.py](../checks/ProgressionsTests.py) и раздел в [docs/CLASS_LAB.md](CLASS_LAB.md). Игры не запускались.

```powershell
py -3.13 -B checks/ProgressionsTests.py -v
py -3.13 -B src/Metadata/progressions.py build ALL
py -3.13 -B src/Metadata/progressions.py diff-archetype WOTR FighterClass TwoHandedFighterArchetype --level 3
py -3.13 -B src/Metadata/progressions.py diff-archetype KM FighterClass TwoHandedFighterArchetype --level 3
py -3.13 -B src/Metadata/progressions.py who-grants WOTR PowerAttackFeature
py -3.13 -B src/Metadata/progressions.py mythic-paths KM
```

- **Офлайн-тесты (`ProgressionsTests.py`, `2/2 OK` за `0,06 с`):** подтверждены сопоставление базового класса и архетипа на одном уровне с `fieldPath`, разделение `guaranteed: true` vs `optional_selection` (`guaranteed: false`), разбор `Prerequisites` на `allOf`/`anyOf` и явное `supported: false` (`mythic_paths_not_supported_in_KM`) для Kingmaker.
- **Проверка на реальных данных обеих игр** (`artifacts/classes/{WOTR,KM}-progressions.json`):
  - **WotR** (rev `2861742a340cbf487bf039e61029b05d985fbf8702e0ee1ccdeb39f7b1a8d276`): `74` класса, `213` архетипов, `633` прогрессии, `460` выборов, `35` рас, `5263` фичи, `15` мифических классов (`mythicPaths.supported=true`). На уровне 3 `FighterClass` vs `TwoHandedFighterArchetype` подтверждено исключение `ArmorTraining` (`Data.RemoveFeatures[5].m_Features[0]`) и добавление `TwoHandedFighterOverhandChop` (`Data.AddFeatures[9].m_Features[0]`); `PowerAttackFeature` найден в `34` опциональных выборах (`guaranteed=false`) и `1` прямой выдаче; `ArmorTraining` — `11` прямых выдач и `20` исключений архетипами.
  - **Kingmaker** (rev `6e8003d4ad004cda32dda651006f17bbe599cf02f9dbb09853db641c8d6b1654`): `41` класс, `51` архетип, `217` прогрессий, `157` выборов, `13` рас, `1804` фичи, `mythicPaths.supported=false` (`mythic_paths_not_supported_in_KM`). На уровне 3 `FighterClass` vs `TwoHandedFighterArchetype` подтверждено исключение `ArmorTraining` (`RemoveFeatures[5].Features[0]`) и добавление `TwoHandedFighterOverhandChop` (`AddFeatures[9].Features[0]`); `PowerAttackFeature` — `0` прямых выдач и `15` опциональных выборов (`guaranteed=false`).
- **Ограничения:** статический разбор дампов не учитывает динамические выдачи через C# (`AddFacts` в рантайме, квестовые награды) и модовые патчи прогрессий; открывает [23.1.3](../tasks/23.1.3.md) и [18.2.3](../tasks/18.2.3.md).

<a id="books-2313"></a>
## 27.12.2026 · [23.1.3](../tasks/23.1.3.md) · Книги заклинаний

Здесь и для 12.1.1 использованы индексы формата 2, WotR `2861742a340cbf487bf039e61029b05d985fbf8702e0ee1ccdeb39f7b1a8d276`, KM `6e8003d4ad004cda32dda651006f17bbe599cf02f9dbb09853db641c8d6b1654`. После сборки прогрессий выполнить `py -3.13 -B checks/MechanicsTests.py`. Пример для каждой игры — `py -3.13 -B src/Metadata/mechanics.py spellbook WOTR WizardClass --level 3` (заменить WOTR на KM).

Обе игры, WizardClass (Intelligence, подготовка) 2→3 — в Levels[3].Count[2] одна ячейка, SorcererClass (Charisma, спонтанное) 3→4 — три ячейки и одно известное заклинание второго круга. До перехода индекса 2 нет. FighterClass без собственной книги, EldritchScionArchetype заменяет книгу MagusClass. PaladinClass на 4-м уровне имеет уровень заклинателя 1 и ноль базовых ячеек первого круга. Прочитаны все 74 и 41 записи классов без ошибок. Сверено с Spellbook и BlueprintSpellsTable. Модель одного класса без бонусов, объединения книг, особой прогрессии и состояния персонажа.

<a id="effects-1211"></a>
## 27.12.2026 · [12.1.1](../tasks/12.1.1.md) · Способности и эффекты

Индексы обеих игр указаны в [23.1.3](#books-2313). Повторить из корня после индексации блюпринтов и C#.

```powershell
$client = 'src/Client/bin/Release/net8.0-windows/Client.dll'
foreach ($game in 'WOTR','KM') {
    dotnet $client search $game Fireball --source effects
    dotnet $client search $game HoldPerson --source effects
}
py -3.13 -B checks/MechanicsTests.py
py -3.13 -B checks/DiscoveryCheck.py --cli
py -3.13 -B checks/ProgressionsTests.py
```

Обе игры прошли CLI и регрессию (3 теста механик, 2 прогрессий). Пути ниже для KM, в WotR добавляется префикс Data.

- Fireball входит в WizardSpellList на круге 3 (SpellsByLevel[3].Spells[5] в KM, Data.SpellsByLevel[3].m_Spells[7] в WotR). Components[3].Actions.Actions[0] — огонь, D6 по рангу из Components[5], уровень заклинателя с пределом 10, Reflex уменьшает урон вдвое. Опущенные нулевые значения KM сверены с DamageEnergyType, ContextRankBaseValueType и ContextRankProgression. Проверены файлы C# и тексты RU/EN.
- HoldPerson — Will, Components[3].Actions.Actions[0].Failed.Actions[0] накладывает HoldPersonBuff (11cb2fe4fe9c44b448cfe1788ae1ab59), ветка Succeed пуста. ChannelEnergy указывает расход единицы ресурса. На копии ResistEnergy в памяти подменены два варианта — отсутствующий GUID и ссылка на себя. Ветка ResistFireBuff осталась доступна.
- Сопоставление с [10.2.2](../tasks/10.2.2.md) — если после броска и спасброска наблюдается 12 огненного урона, сопротивление 5 оставляет 7, временные HP поглощают 3, обычные HP падают с 40 до 36. Из описания Fireball доступны тип и формула, но нет наблюдений защиты, броска и списания. Для [10.2.3](../tasks/10.2.3.md) известны условие и GUID баффа, факт наложения и снятия требует игрового события. Этап 10 открыт, живой трассы нет.
- Обход ссылок на способности и баффы ограничен глубиной 5 и 32 узлами. Обратные ссылки не гарантируют выдачу. Неизвестные компоненты сохраняются по полям, фактический урон не вычисляется.

## 27.12.2026 · 23.1.4 · Досье

Для 23.1.4 и 23.2.1 индексы формата 2, WotR `2861742a340cbf487bf039e61029b05d985fbf8702e0ee1ccdeb39f7b1a8d276`, KM `6e8003d4ad004cda32dda651006f17bbe599cf02f9dbb09853db641c8d6b1654`. После сборки прогрессий выполнить `py -3.13 -B src/Metadata/class_lab.py dossier WOTR MagusClass`, повторить с FighterClass и для KM. Регрессия — `py -3.13 -B checks/ClassLabTests.py`.

Обе игры, по 20 уровней. MagusProgression LevelEntries[0].Features[0] → ArcanePoolFeature Components[0].Facts[0] → ArcaneWeaponSwitchAbility Components[0].Actions.Actions[0].IfTrue.Actions[0] → ContextActionWeaponEnchantPool. В WotR пути начинаются с Data, ссылки m_Features и m_Facts. FighterFeatSelection содержит 155 уникальных вариантов WotR и 108 KM до фильтрации требований. В памяти дублирована ссылка и добавлен цикл, сохранены оба пути и независимая MagusArcanaSelection. Базовый класс без архетипов. Раскрываются AddFacts и действия способностей, выборы перечислены без применения. Неполные ветви магуса (включая переключаемые способности) указаны в unresolved.

## 27.12.2026 · 23.2.1 · Обратный поиск

Ревизии указаны в 23.1.4 выше. Выполнены `py -3.13 -B checks/ClassLabTests.py` и `py -3.13 -B checks/MechanicsTests.py` (3 + 3 теста). Повторение CLI для каждой игры

```powershell
foreach ($game in 'WOTR','KM') {
    py -3.13 -B src/Metadata/class_lab.py find $game 'контратаки'
    py -3.13 -B src/Metadata/class_lab.py find $game 'расход ресурса'
}
```

В обеих играх найдены две реализации. DuelistClass 5 → DuelistRiposte → Components[0].m_Feature. FighterClass, только SwordlordArchetype 10 → AddFeatures[8] → SwordlordCounterattack → Components[0].ActionsOnAttacker.Actions[0].IfTrue.Actions[0]. Вторая требует попадания в ближнем бою и проверки DuelingSword у владельца. В WotR поля начинаются с Data. Расход — 233 пути WotR и 88 KM, включая MagusClass 1 → ArcanePoolFeature → ArcaneWeaponSwitchAbility → Components[1].m_IsSpendResource (KM IsSpendResource), базовая цена 1 с возможными модификаторами. Подмена значения флага при сохранённом имени DuelistRiposte и отключение списания исключили совпадения.

Ссылки на C# с путями и строками находятся в code отчёта. Сверенные места относительно WOTR_DECOMPILED и KM_DECOMPILED соответственно

- Kingmaker.UnitLogic.FactLogic/AddMechanicsFeature.cs 227/144 → DuelistParry.cs 91–93/74–76.
- Kingmaker.UnitLogic.Mechanics.Components/AddTargetAttackRollTrigger.cs 57–78/50–72 → Kingmaker.UnitLogic.Mechanics.Conditions/ContextConditionIsWeaponEquipped.cs 104–173/30–58 → Kingmaker.UnitLogic.Mechanics.Actions/ContextActionProvokeAttackFromCaster.cs 21/19.
- Kingmaker.UnitLogic.FactLogic/AddFacts.cs 143/30 → Kingmaker.UnitLogic.Abilities.Components/AbilityResourceLogic.cs 98/85.

Охват — прямые записи прогрессий и добавления архетипов через AddFacts. Учитываются две формы контратаки и включённый AbilityResourceLogic со ссылкой на ресурс. Нет разворачивания опциональных выборов, симуляции боя или расчёта фактического списания.

## 27.12.2026 · 19.1.2 · Визуальный редактор WotR

Вход PathfinderTestCompanion 0.1.0, диалог 1.0 schema 1, SHA-256 `02E49448131FDB1701B6C60032DDE954624A38F327AF6B403AD268938A7F1334`, реестр `CD62C196080AA5011BCE44E6680AF6155FE45FF114B62AF03DE52BDEB27DF1EF`. Повторить из корня с настроенным WOTR_PATH

```powershell
py -3.13 -B checks/DialogBuilderTests.py
py -3.13 -B checks/DialogEditorTests.py --build
py -3.13 -B "Pathfinder Dialog Editor.pyw"
```

Тесты 6/6 и 2/2. Проверены запуск окна, выбор InspectPass на графе и предпросмотр. На копии изменены RU/EN и ожидаемый эффект AskDuty, переход DutyReply заменён на ReturnCue. DutyReply отмечен как недостижимый, отмена восстановила ветку. После повторного изменения, сохранения и открытия совпали все 14 пар ключ/GUID и порядок 18 переходов, изменилась только выбранная цель. Missing подсвечен как BROKEN_REF в nextCues[0] до записи, файл и повторно сгенерированный C# остались прежними. Внешнее изменение защищено от перезаписи. Изолированная сборка Release/net48 с изменённым JSON — DLL и C# с новым текстом, 0 ошибок, 0 предупреждений. Временная копия удалена. Игра не запускалась, сохранения и Mods не затрагивались. Достижимость структурная, без вычисления игрового состояния.

## 27.12.2026 · 10.1.1 · Исследование боевой сцены

Установлен Psionics 1.2.1. Хеш DLL и исходников сохранён в локальном artifacts/combat/fixtures/10.1.1-research.json. Соответствие установленной DLL исходникам и загрузка в игре ещё не подтверждены.

Кандидаты CrystalShard и EnergyRay из PsionicsCode/Powers/Level1. Проверить наличие обоих у персонажа перед выбором сцены. CrystalShard без усиления и расходования фокуса описан как 1d6 колющего урона, базовая цена 1. При усилении ожидается (1 + число дополнительных очков) d6. Вариант с расходом фокуса требует отдельной проверки. EnergyRay.ConfigureDamage рассчитывает число кубиков и поправку по типу фокуса. Нужны наблюдения фактического фокуса и усиления.

В декомпиле ContextActionDealDamage создаёт RuleDealDamage и вызывает TriggerRule. Сопоставить бросок, сопротивление, временные и обычные HP с ресурсом. Заведомо неверный пример — ожидать потерю 7 обычных HP при 12 огня, сопротивлении 5 и 3 временных HP. При отсутствии прочих эффектов ожидается потеря 4.

Индекс прочитан, 134 ручных слота, один некорректный слот среди всех типов. Боевые условия, временный бонус и пару до/после штатной выдачи не установил. Холодные запуски не проводились. Для приёмки нужны изолированные копии, версии и SHA256, режим боя, сложность, участники, дистанция, эффекты и контрольные наблюдения двух запусков. Статус оставлен «Есть проблемы».

## 27.12.2026 · 10.1.1 · Уточнение Kitchen Sink

По уточнению владельца проверен WrathMods.KitchenSink 0.9.0 из Modifications. DLL SHA256 525BFC535163402B2E478D2A834BFEB882CD17CCCA9A0CFF9DC44CA1874CC040. Локальная запись artifacts/combat/fixtures/10.1.1-kitchensink.json. Мод не отключался. Psionics не используется как целевой мод.

ILSpy подтвердил классы Gunslinger, Psychic, Mesmerist, Summoner и связанные компоненты. Кандидаты для дальнейшей проверки — Gunslinger, Focused Aim и Deadeye. FocusedAimEffect.Bonus вычисляет max(1, бонус Харизмы) с множителем числа попаданий Dead Shot при уровне от 7 и числе попаданий больше 1. Grit.Cost учитывает True Grit, Grit.Spend списывает фактическую цену. ContextActionGunShot выполняет действия выстрела. Эти кандидаты пока не образуют подтверждённую пару сопоставимых способностей. Требуются игровые GUID, выдачи, проверка загрузки, копии сохранений и два холодных запуска. Приёмка остаётся открытой.

## 27.12.2026 · 10.1.1 · Поиск сохранений Gunslinger

GUID GunslingerClass 75d6cb49e4824f56a812be2c5fd0252a и двух баффов взяты из установленной KitchenSink.dll, KitchenSink.Gunslinger.Ids. В режиме только чтения просмотрены party.json в 31 копии artifacts/saves и 296 файлах обычного Saved Games. Совпадений по этим трём GUID нет. Это подтверждает отсутствие выбранного набора Gunslinger в сохранённых партиях, но не исключает другие классы Kitchen Sink. Исходные сохранения не менялись. Для закрытия карточки требуется игровое состояние, где модовая боевая способность получена штатно, и второй снимок до её выдачи.

## 27.12.2026 · 10.1.1 · Исключение Kitchen Sink

По решению владельца WrathMods.KitchenSink исключён из разработки Toolkit. Из OwlcatModificationManagerSettings.json удалён только элемент EnabledModifications, каталог мода оставлен. Перед изменением сделана копия OwlcatModificationManagerSettings.json.pfkit-backup-20261227. Повторное чтение показывает три прежних включённых мода и отсутствие Kitchen Sink. Эффект настройки в запущенной игре ещё не проверен.

Для 10.1.1 выбраны базовые Fireball (2d81362af43aeac4387a3d4fced489c3) и ControlledFireball. Оба имеют ContextActionDealDamage с огненным D6 по рангу в индексе WotR. Формулу, ячейки, эффект и исходные сохранения ещё нужно сопоставить в игре. Модовая боевая проверка этапа 10 остаётся для 10.3.1 и будущего собственного мода.

## 27.12.2026 · 10.1.1 · Подтверждение отключения Kitchen Sink

Владелец запустил игру после изменения OwlcatModificationManagerSettings.json и подтвердил, что WrathMods.KitchenSink выключен, игра работает нормально. Проверка боевой сцены 10.1.1 остаётся открытой.
## 27.12.2026 · 12.1.5 · [Стратегические режимы](STRATEGY.md)

Сверены CapitalCity и Aeon2FireElementals по дампам и локальному C#. Ревизии индекса KM 6e8003d4ad004cda32dda651006f17bbe599cf02f9dbb09853db641c8d6b1654 и WOTR 2861742a340cbf487bf039e61029b05d985fbf8702e0ee1ccdeb39f7b1a8d276. Повторить по GUID и командам в разборе, затем выполнить `rg -n 'TriggerCondition.Check|Actions.Run|MatchesMargin' $env:KM_DECOMPILED $env:WOTR_DECOMPILED -g BlueprintKingdomEventBase.cs -g KingdomEvent.cs`. Фактическое списание и состояние кампании не проверялись.

## 27.12.2026 · 12.1.6 · Поиск стратегических событий

На ревизиях из 12.1.5 выполнено `py -3.13 -B checks/MechanicsTests.py` (4 теста). Для [обеих трасс](STRATEGY.md) совпали поля прямых и обратных ссылок. Проверены неизвестная цена AbadarPriest и отсутствие пресета WOTR в KM. Вывод статический, без расчёта скрытых модификаторов.

## 27.12.2026 · 12.1.3 и 12.1.4 · Снаряжение и ИИ

Ревизии KM и WOTR те же, что в записи 12.1.5. Повторить `py -3.13 -B checks/MechanicsTests.py` и [пять запросов CLI](DISCOVERY.md). Прошли 7 тестов и все 5 запросов. Для 12.1.3 в обеих играх сверены AWayOutItem и BreastPlateofConstitution, активация, эффекты и обратные ссылки. В WOTR проверены GUID иконок, ArmyKnightWeapon без зачарований и триггер укуса BloodlineSerpentineSerpentsFangBite1d4Poison1. Для 12.1.4 сопоставлены два мага Бревоя, подготовка AcidArrow и общий обработчик в C#. На синтетической ссылке проверены цикл шаблона и пропавший мозг. Живой выбор цели, списание зарядов и применение бонусов не проверялись.

## 27.12.2026 · 23.1.5 и 23.2.2 · [Охват классов и обработчики движка](CLASS_LAB.md)

Индексы блюпринтов формата 2, ревизии из записи 12.1.5. SHA-256 сборок по реестрам KM 3B6450FFEC440E296E586F71C711B195AED144B28D53E1CBB29406D18FEF5AFB и WOTR 2CB7160B7154D4FFACC77B9C51B1EB26199E1294300F04FDFC073367B2EF8953. Повторить команды из разбора и `py -3.13 -B checks/ClassLabTests.py` (4 теста), `py -3.13 -B checks/MechanicsTests.py` (7 тестов). Все прошли.

23.1.5. В KM 22 ok и 19 partial, в WOTR 28 ok и 46 partial. Нет gap и расхождений полей прогрессии. Снимок прогрессий пересобран из тех же дампов в памяти, повторный обход дал идентичные отчёты. Для обеих игр сверены поля первого уровня FighterFeatSelection, SpecialistSchoolSelection, RageFeature, ArcanePoolFeature, BurnFeature и DruidSpontaneousSummon. В тестовой копии изменение уровня первой выдачи DruidClass попало в changed, удалённый из индекса класс получил gap. Наличие DLC и недоступные в дампе классы установить нельзя.

23.2.2. Вручную сверены обе цепочки с локальным C# и полями обеих игр. Четыре вызова find подтвердили выдачу границ engine. Для DuelistRiposte доказана постановка в очередь при выполнении условий, для ArcaneWeaponSwitchAbility описана штатная ветвь вплоть до изменения Amount. Динамический выбор реализации и порядок исполнения не наблюдались. Игры не запускались.

## 27.12.2026 · 23.2.4 и 23.3.1 · [Перенос механик и раунд магуса](CLASS_LAB.md)

Индексы формата 2 и SHA-256 сборок KM и WotR из записи 23.1.5 и 23.2.2. Повторить `py -3.13 -B checks/ClassLabTests.py` и сверить указанные в разборе ветви C# с локальным декомпилем. Прошли 4 теста. Сверены ClassLevel, GUID магуса, потеря ссылки на ресурс, два Standard из списка магуса и Swift с заменой на Free в памяти.

23.2.4. Расход настраивается ссылкой, выбор книги WotR привязан к системному классу. В KM проверена запись класса при активации SpellCombat. 23.3.1. В обоих режимах Swift и Standard совместимы, второй Standard блокируется. Различия движения приведены отдельно. Проверка статическая, игры не запускались. Реальные тайминги и подмены обработчиков не проверены. Далее 23.2.3.

## 27.12.2026 · 23.2.3 · [Class Lab](CLASS_LAB.md)

WotR rev 2861742a…, SHA-256 сборки по реестру 2CB7160B7154D4FFACC77B9C51B1EB26199E1294300F04FDFC073367B2EF8953. Повторить `py -3.13 -B checks/ClassCombatTests.py` и сверить с указанными в разборе исходниками. Сверены сериализация, отдых, удаление, два удержания и перенос при переобучении. Тест исходников и дампа прошёл. Повторный старт режима и объединение фактов не подтверждены. Игра не запускалась.

## 27.12.2026 · 23.3.2 · [Class Lab](CLASS_LAB.md)

WotR rev 2861742a…, SHA-256 сборки по реестру 2CB7160B7154D4FFACC77B9C51B1EB26199E1294300F04FDFC073367B2EF8953. Повторить `py -3.13 -B checks/ClassCombatTests.py` и сверить с указанными в разборе исходниками. Ручная сверка и расчёт по дампу совпали. Остатки магуса 4, 3, 2, 1, 0, 0 и паладина 2, 1, 1, 0, 0, 0. После отдыха 5 и 4. Без внешних модификаторов. Игра не запускалась.

## 27.12.2026 · 23.3.3 · [Class Lab](CLASS_LAB.md)

WotR rev 2861742a…, SHA-256 сборки по реестру 2CB7160B7154D4FFACC77B9C51B1EB26199E1294300F04FDFC073367B2EF8953. Повторить `py -3.13 -B checks/ClassCombatTests.py` и сверить с указанными в разборе исходниками. Проверены четыре плана на три раунда, смены цели и режима, вариант без резерва. Условия выбывания целей заданы, боевые результаты не измерялись. Игра не запускалась.

## 27.12.2026 · 23.3.4 · [Class Lab](CLASS_LAB.md)

WotR rev 2861742a…, SHA-256 сборки по реестру 2CB7160B7154D4FFACC77B9C51B1EB26199E1294300F04FDFC073367B2EF8953. Повторить `py -3.13 -B checks/ClassBuildTests.py` и сверить с указанными в разборе исходниками. Две разницы прогрессий проверены на уровнях 2, 3 и 7, сохранены 11 боевых выборов. Условия первой и последующих атак сверены с C#. Игра не запускалась.

## 27.12.2026 · 23.3.5 · [Class Lab](CLASS_LAB.md)

WotR rev 2861742a…, SHA-256 сборки по реестру 2CB7160B7154D4FFACC77B9C51B1EB26199E1294300F04FDFC073367B2EF8953. Повторить `py -3.13 -B checks/ClassBuildTests.py` и сверить с указанными в разборе исходниками. Сверены общая таблица атаки, NewRound ярости и общий ресурс трёх мутагенов. Интерпретация ролей отделена от фактов. Игра не запускалась.

## 27.12.2026 · 23.4.1 · [Class Lab](CLASS_LAB.md)

WotR rev 2861742a…, SHA-256 сборки по реестру 2CB7160B7154D4FFACC77B9C51B1EB26199E1294300F04FDFC073367B2EF8953. Повторить `py -3.13 -B checks/ClassBuildTests.py` и сверить с указанными в разборе исходниками. Два рецепта пройдены до 20. CriticalFocus отклонён на 6, замена IronWill изменила Волю на −2 только с 11-го. Проверка ограничена боевыми выборами двух чистых классов. Игра не запускалась.

## 27.12.2026 · 23.4.2 · [Class Lab](CLASS_LAB.md)

WotR rev 2861742a…, SHA-256 сборки по реестру 2CB7160B7154D4FFACC77B9C51B1EB26199E1294300F04FDFC073367B2EF8953. Повторить `py -3.13 -B checks/ClassBuildTests.py` и сверить с указанными в разборе исходниками. Проверены два профиля воина и варвара. В смешанной паре изменяется только оружие 50 → 400. Проверены предупреждения о сложности и бюджете, отказ для KM. Урон не моделировался. Игра не запускалась.

## 27.12.2026 · 23.4.3 · [Class Lab](CLASS_LAB.md)

WotR rev 2861742a…, SHA-256 сборки по реестру 2CB7160B7154D4FFACC77B9C51B1EB26199E1294300F04FDFC073367B2EF8953. Повторить `py -3.13 -B checks/ClassBuildTests.py` и сверить с указанными в разборе исходниками. Проверены уровни 1–20 обеих сборок. При КБ 20 на уровнях 5 и 6 ручной расчёт воина совпал с 8,47 и 14,63 за раунд. Проверены крайние броски, здоровье и СЛ. Только стационарные атаки без активных усилений. Игра не запускалась.

## 27.12.2026 · 23.4.4 · [Class Lab](CLASS_LAB.md)

WotR rev 2861742a…, SHA-256 сборки по реестру 2CB7160B7154D4FFACC77B9C51B1EB26199E1294300F04FDFC073367B2EF8953. Повторить `py -3.13 -B checks/ClassBuildTests.py` и сверить с указанными в разборе исходниками. Сравнены воин 5 и 6 с веткой через варвара. Проверены Стойкость, задержка тренировки, синтетический цикл, повтор и схождение путей. На исходных связях предупреждений нет. Обход ограничен указанными в рецепте связями. Игра не запускалась.

## 27.12.2026 · 23.7.1 · [Замысел защитника](CLASS_CONCEPT.md)

WotR rev 2861742a…, сборка 2CB7160B…. Повторить `py -3.13 -B src/Metadata/class_lab.py find WOTR counterattack`. DuelistRiposte найден у DuelistClass на 5-м уровне. Сверены проверки DuelistParry.cs:82–94. Ручной расчёт после двух оплат дал 1 и 0. Без входящих ударов на втором ходу 0 и 1. Альтернатива проверена для дуэлянта. Числа предложены для обсуждения. Мод не создавался, игра не запускалась.

## 27.12.2026 · 23.5.5 · [Выгрузка досье](CLASS_LAB.md)

WotR rev 2861742a…, KM rev 6e8003d4…, формат индекса 2. Повторить `py -3.13 -B checks/ClassExportTests.py`. Три профиля, шесть относительных ссылок. Обратный порядок запросов дал идентичные байты. Воин имеет одинаковый GUID в обеих играх, имена страниц различаются. Проверены защита от перезаписи, пустая выдача и отказ источника без утечки текста ошибки. Пример локально в artifacts/class-lab/portable-20261227. Игры не запускались. Описания боевого цикла ограничены четырьмя классами.


## 27.12.2026 · Живая сверка Class Lab в Kingmaker и WotR

Выполнены и завершены оба тестовых сеанса (по очереди). Сеанс WotR после обрыва прошлой сессии чисто восстановлен через `pwsh -NoProfile -Command "& ./checks/Bridge.ps1 restore"`.

- **Kingmaker 2.1.7b** (`artifacts/kingmaker/bridge/86a952050ef44c8095ae71b73ff70f1b`, `class-lab-live.json`): PID 3468, изолированная копия, герой «Сказка» (`735c2f4b-1e8a-43bf-9da2-2a2a0086e5a1`), `gameId=733862c8-59ae-47e9-933a-97bbbf9db6bb`, область `0a89ba823d7eab045949d98cf22dcd2c`, деньги `411`, цель `319ba8947403b03429e749f07aeb0af4` (`Started`). В `delta.csv` только `KingmakerCPUFix.log`.
- **WotR 2.7.0x** (`artifacts/bridge/3485d8829a1145fda2b72a4034e28301`): PID 31104, изолированная копия `BD8DB9C813D44B7E4C343B5CC4297926F19A665E41FE9A3554772FF8D18F897C` (SHA-256 после выхода совпал), герой «Луна» (`77b413a5-aa31-410e-bf81-64b89cbaaa7a`), `gameId=577603bed8294a5dbe61c2efd966400f`, область `8217b05e37078414981d994151f0ffb1`, деньги `2506608`, группа из 6 + 8 в резерве.
  - **Переключение способности `SpellCombatAbility` (`8898a573e8a8a184b8186dbc3a26da74`):** выключение (`spell-off.json`, `party-off.json`) дало `changed=true`, `isOn=false`, `isStarted=false`, `hasBuff=false` (баффы `31 → 30`); включение (`spell-on.json`, `party-on.json`) вернуло `changed=true`, `isOn=true`, `isStarted=true`, `hasBuff=true` (баффы `30 → 31`).
  - **Снимки сцены:** сохранены 2 снимка (`993c7582f29b4de28c7107306bef8615`, `7d88b4fade234c579326d1a79515e7be`, `partial=false`, `issues=[]`).
  - **Сверка 24 живых блюпринтов Class Lab (`blueprint_diff.py` против дампа `2861742a…`):**
    - Без отличий (1/24): `PowerAttackToggleAbility`.
    - Подтверждённые OMM-патчи `HomebrewArchetypes 1.1Zwt` (4/24): `MagusClass` (+2 архетипа), `FighterClass` (+3 архетипа), `BarbarianClass`, `MutagenStrength` (131 отличие, замена `ContextActionRemoveBuff` на `Conditional`).
    - Неатрибутированные отличия (`unknown`, 19/24): в основном служебные/дефолтные поля сериализатора (`IsDomainAbility`, `m_IsOneHanded`, `PropertyName`, `m_Flags`), а также содержательные изменения в профиле модов — `FighterProgression` (правки `LevelEntries[2]`/`[6]`, `ArmorTraining`), `BarbarianProgression` (`LevelEntries[19]`, `UIGroups[0]`), `WeaponTrainingHeavyBlades` (`Descriptor: WeaponTraining → 3127`), `SpellCombatAbility` (`ThisIsSpellCombat=true`), `ArmorTraining` (28 полей, 7 компонентов).
- **Восстановление:** `Bridge.ps1 restore` для WotR завершился успешно (`Originals unchanged. Cloud change 337, slots 296`), `artifacts/bridge/run.json` и `Mods/PathfinderBridge` удалены, `artifacts/kingmaker/bridge/run.json` отсутствует. В `delta.csv` WotR — только файлы сторонних модов (`!ManyModsPerformanceFix`, `BardBouzouki`, `EbonsContentMod`, `ExpandedContent`, `SingingBlade`).
- **Ограничение:** в группе нет точных эталонных сборок из `recipes/class-builds.json` (чистый воин/варвар). Следующий шаг по статусу карточек — завершить [10.1.1](../tasks/10.1.1.md) (🔵 Выполняется) либо перейти к [23.4.5](../tasks/23.4.5.md) / [23.5.1](../tasks/23.5.1.md) / [23.6.1](../tasks/23.6.1.md).


## 27.12.2026 · 10.1.1 · Воспроизводимая сцена и правила проверки (Выполнена)

Завершена фиксация исходных условий и двух холодных изолированных запусков для базовой WotR `2.7.0x` (без Kitchen Sink и Psionics).

- **Ранняя диагностика зависимости от жетона:** выяснено, что сбой прежней копии был вызван отсутствием `PathfinderToken` (`94c78aad3d124516bd300efd60b86fb2`). В `checks/Saves.ps1` и `checks/SaveCycle.ps1` добавлена проверка `Assert-TokenDependency`, покрытая `checks/SaveTests.ps1` (`6/6` проверок пройдены через `pwsh`).
- **Локальные фикстуры (`artifacts/combat/fixtures/`):**
  - `midnight.json` — базовая копия `CF364864505E52B7BE4C8B5EC54D236999E8D1834060BD161DE4A7B0587B35FE.zks` (SHA-256 проверен), сложность `Core`, режим `RTwP per general_settings`, область `8c78892604c58f443a8fa522ca99fcfc`, кастер Уголек (`19AA2`, `16355|4500|-10619`), цель `345210` (`a1b06220efb4f0545a870ce52fadd678`, дистанция `22.3514` м), слоты `[0,12,12,12,7,7,7,5,0,0,0]`.
  - `witch.json` — пара до/после выдачи способности для Уголька (`19AA2`): `685E5E054282FAC2B667DBC322421D68D7AE2C9B9DF4FC1F3CB26357C619E1F3.zks` (ведьма 9 ур.) и `4D87CEF508416B110062D89C362B222E7E1C9E5BC31AB20AD3EB9761FFFA8C3D.zks` (ведьма 10 ур., все прежние выборы совпадают, SHA-256 обеих копий проверены).
- **Проверяемые эффекты, формулы и источники (`WOTR` rev `2861742a…`):**
  - `Fireball` (`2d81362af43aeac4387a3d4fced489c3`, с метамагией `Selective` в копии): `ContextActionDealDamage` — `D6` × `Rank` (`CasterLevel`, `cap: 10`), `Fire`, `halfIfSaved=true`.
  - `ControlledFireball` (`f72f8f03bf0136c4180cd1d70eb773a5`, с метамагией `Selective` в копии): `IfTrue` — `D6` × `Rank` (`CasterLevel`, `cap: 10`), `IfFalse` — `1` × `Rank`, `Fire`, `halfIfSaved=true`.
  - Короткий эффект: `EldritchArcaneAccuracyAbility` (`98a5a678a1b69b248b672d106553ad9a`, расход `1` ресурса `17b6158d363e4844fa073483eb2655f8`) → `ContextActionApplyBuff` `ArcaneAccuracyBuff` (`dd2d0de63be31854794c006dc1077294`) на `1` раунд (`Descriptor: Insight`, `Stat: AdditionalAttackBonus`, `Value.Property: StatBonusIntelligence`, при этом `Components[1].Stat=Intelligence` — численный бонус требует живого замера).
- **Два холодных изолированных запуска:** `a81ebe755efc46c78894e7a899cf2a51` (PID `7360`) и `b3d46539c92a4dba86ca2963b8e43098` (PID `34208`). Оба дошли до `area_ready` с одинаковым составом партии (6+7), областью, целью и координатами; хеши `PathfinderBridge.dll` и `Info.json` совпали; Steam Cloud без изменений (`Change 337`, `Count 296`, `95A8EBE9…`). В `delta.csv` обоих прогонов — только служебные файлы сторонних модов (`!ManyModsPerformanceFix`, `BardBouzouki`, `EbonsContentMod`, `ExpandedContent`, `SingingBlade`, `TabletopTweaks-Base`, `TabletopTweaks-Core`).
- **Примеры заведомо неверного результата (`badExamples`):** `11` кубов урона на немодифицированном CL15; списание `2` ячеек за один обычный каст; сохранение бонуса `ArcaneAccuracyBuff` после истечения 1 раунда; наличие `Hoarfrost` на 9-м уровне ведьмы.
- **Ограничение:** оба запуска фиксируют стартовое состояние до каста (`start only; no cast`), фактический каст и трасса `Rulebook` относятся к `10.1.2`–`10.2.3`. Следующий открытый шаг этапа 10 — [10.1.2](../tasks/10.1.2.md).

## 28.12.2026 · 12.2.3 · Индекс ресурсов

[Команды сборки и поиска](UNITY_RESOURCES.md). Входы WotR 2.7.0x, ревизия 2861742a340cbf487bf039e61029b05d985fbf8702e0ee1ccdeb39f7b1a8d276, и KM, ревизия 6e8003d4ad004cda32dda651006f17bbe599cf02f9dbb09853db641c8d6b1654. Локально проиндексированы 84 318 ссылок WotR и 112 649 KM. Проверены заголовки 17 655 пакетов WotR и 8 127 пакетов KM с отдельными манифестами. Общий Bundles.manifest исключён из списка индивидуальных манифестов. Обе итоговые базы без ошибок.

- `py -3.13 -B checks/ResourceLive.py` — пять проверок объекта, поля и обратной ссылки. WotR BlizzardServantSpike1d6 (2 ссылки оружия), LeaderArmyGlabrezuStandard (43 ссылки юнитов). KM AWayOutItem (2 ссылки по имени), 12-headHydraCR18 (10 ссылок), Fireball (8 ссылок с учётом повторений). Для 001_Goblin_Male.prefab сохранены два разных пути и пакета.
- `py -3.13 -B checks/ResourceTests.py` — 2/2. Прерывание после первой записи, продолжение без дублей, повреждённый заголовок, отсутствующий пакет, побайтовое совпадение предыдущей рабочей базы и сохранение доступной части. Различаются fileID, AssetId и повторные поля.
- WotR возвращает ссылки до GUID без доказательства конкретного пакета. Для KM имя модели без манифеста остаётся неподтверждённым. Содержимое UnityFS не извлекалось.

## 28.12.2026 · 16.1.2 · Крепление оружия в WotR

WotR 2.7.0x, индекс 12.2.3 ревизии 2861742a340cbf487bf039e61029b05d985fbf8702e0ee1ccdeb39f7b1a8d276, SingingBlade 0.0.1 CustomB. [Команды](UNITY_RESOURCES.md). BladeAssets.py подтвердил [SHA256 файлов модели и карт материалов](../checks/fixtures/SingingBlade.json). Для BeltHilt.obj получен f2b6a033f21d4108e25c62c6456502b83c2aa4a83993ecb32386649f1aa95d9f.

SaveCycle -ReadOnly -WeaponModels, изолированная копия Manual_104, кадр 1044. Пути родителей VisualModel в покое получены через Bridge.

- SingingBlade (23 узла) `CharGen_Doll_Female(Clone)[0]/CharGen_Doll_Female(Clone).animator[1]/UMA_Male_Rig[2]/Global[0]/Position[0]/Pelvis[0]/L_front_w____scale_05[2]/L_front_weapon_slot_05[0]/L_front_weapon_slot_05_ADJ[0]`. Модель SingingBlade_BeltHilt_CustomB(Clone), материал SMC_SingingBlade_SingingBladeBeltHilt_Mat0, карта SingingBlade_SingingBladeWeaponA_Albedo.
- Yaniel_Longsword4HolyAvenger (26 узлов) `Companion_Paladin_Seelah(Clone)[0]/Companion_Paladin_Seelah(Clone).animator[3]/UMA_Male_Rig[2]/Global[0]/Position[0]/Pelvis[0]/L_front_w____scale_05[2]/L_front_weapon_slot_05[0]/L_front_weapon_slot_05_ADJ[0]`. Data.m_VisualParameters.m_WeaponModel.AssetId = 7ffd2599aa5b3c34c8b34d1028eaa39a. Материал SMC_OHW_LongswordHolyIomedaeRadiance. У обоих Owlcat/Lit.
- Сравнение полное. Сводка группы частичная из-за лимита 32 узлов у HuntersAssuranceItem. BladeHierarchyTests.py на снимке подтвердил missing_material у дочернего OHW_ScimitarHolySarenrae_Blade[0] при подстановке null и пустого массива, missing_shader при удалении шейдера в памяти. У реальной пары пропусков нет. Клинок в руке и движение остаются для 16.2.1.
- PASS save cycle, Bridge восстановлен, оригиналы и Steam Cloud без изменений (337, 296 слотов). В delta.csv 30 строк по 15 файлам сторонних модов, включая кэши, логи, текстовые файлы и LocalizationPack.json. Локальные отчёты и копии сохранений не публикуются.

## 28.12.2026 · 23.5.1 и 23.5.3 · Контекст класса

Снимки WotR 2861742a… и KM 6e8003d4…, формат 2, прогрессии 1. После `dotnet build src/Mcp -c Release` запустить `py -3.13 -B checks/BlueprintMcpTests.py` (96 записей протокола, поиск Воин/Fighter, страницы уровня, чужой курсор, исходный GUID) и `py -3.13 -B checks/ProgressionsTests.py` (3 теста, включая отсутствие, неполноту и устаревание профиля). `node checks/ViewerTests.cjs` с Playwright и Chrome прошёл после исправления ожидания скрытого option. Проверены архетип воина, уровень 1, выделенное поле, возврат, переход в KM. Неполный профиль проверен на фикстуре Python. Игры не запускались.

## 28.12.2026 · 23.5.2 и 23.5.4 · Сравнение и реализация

WotR 2861742a…, сборка 2CB7160B…, KM 6e8003d4…, формат блюпринтов 2, прогрессии 1. После `dotnet build src/Mcp -c Release` запуск `py -3.13 -B checks/BlueprintMcpTests.py` дал 102 записи протокола. В одной stdio-сессии тест сравнил две сборки, нашёл обработчик RuleAttackRoll и пересчитал урон по всем целям. На 20-м уровне против КБ 20 ожидаемый урон за полную атаку составил 89 и 59,12. В WeaponMasteryParametrized.cs:15–32 сверены условие по категории оружия, подтверждение и множитель. В расчёте действуют ограничения эталонного рецепта, включая отсутствие ярости. `py -3.13 -B checks/ClassLabTests.py ClassLabTests.test_mechanics_without_code_index` подтвердил сохранение данных при отказе поиска кода.

`node checks/ViewerTests.cjs` (Playwright, Chrome) прошёл. На первом уровне DragonheirScionArchetype видны потеря FighterFeatSelection и добавление ArcaneStrikeFeature. Проверены связь через AddFacts, координаты типа, открытие поля и возврат к прежнему сравнению. Цикл воспроизведён на подставном ответе. Граф отражает статические ссылки. Игры не запускались.

## 28.12.2026 · 12.2.7 · Диагностика романов

**Статическая сверка.** Индексы WotR 2861742a… и Kingmaker 6e8003d4…, локальные дампы. Три субагента gpt-6-luna medium работали по группам персонажей. Для Kingmaker после частичного результата перепроверены альтернативы и действия по исходным JSON и декомпилю. Собраны все 16 досье с 27 новыми парами. В таблицах даны поля, контрольные наблюдения и оставшиеся пробелы.

| Игра | Маршруты | Результат по новым парам |
|---|---|---|
| [Kingmaker](ROMANCE_KM.md) | Валери, Тристиан, Октавия, Регонгар | 1, 1, 3 и 2 пары. У Валери в выборке нет обоих ответов. У Тристиана и пары есть прощение без объятия в 46 историях. У Октавии также 76 выборов шутки. |
| [Kingmaker](ROMANCE_KM.md) | Каликке, Канера, Нирисса, Маэгар Варн | 2, 3, 2 и 2 пары. У Каликке нет отметок по парам. У Канеры отказ и отрицательный счётчик совпали в 68 историях. У Нириссы по 15 выборов передачи Тёрна и признания. У Варна 13 обещаний остаться. |
| [WotR](ROMANCE_WOTR1.md) | Арушалай, Дейран, Голфри, Ульбриг | 1, 1, 2 и 1 пара. 61 признание в кошмаре, 80 выборов дружбы с Ульбригом. У Дейрана и Голфри нет отметок по парам. |
| [WotR](ROMANCE_WOTR2.md) | Камелия, Ланн, Зосиэль, Вендуаг | 1, 2, 2 и 1 пара. 111 и 47 записей второго ответа у Камелии и Вендуаг. У Ланна и Зосиэля нет отметок по парам. |

**Реальные данные.** SHA-256 до и после проверки совпали у 390 исходных файлов. Из 296 WotR исключены два дубликата и один нечитаемый архив. Все 94 Kingmaker прочитаны, включая 15 с Chapter 71. Через StorySave.read отдельно проверены копии в памяти по главам (19 KM и 14 WotR). Вторая выборка в artifacts содержит 35 WotR и 2 KM, хеши также совпали. Это не число независимых прохождений.

**Повторение.** [Сборка и команды](COMPANIONS.md). Для полного подсчёта запустить `py -3.13 -B checks/RomanceCoverage.py GAME FOLDER` отдельно для каждой игры, подставив KM или WOTR и соответствующий каталог .zks. `node checks/SaveStory.cjs` прошёл по ранее принятому наблюдению Bridge WotR 2.7.0x в Дрезене. `node checks/RomanceTests.cjs` с аргументом поздней копии KM прошёл в Chrome. Проверены переходы и возврат, перестановка копий, смена персонажа и сброс. Для новых пар проверены синтетические состояния интерфейса, включая неполную историю. Они не воспроизводят выполнение OnSelect в игре.

**Блокер.** Ни для одной из новых пар в основной выборке не найдены независимые примеры обоих вариантов. Новых запусков игр не было. Нужны контрольные копии до каждого выбора, после продолжения и после отказа. Сверить показанные ответы, фактические действия, следующую сцену и финал после загрузки. Начать с Канеры, процедура в [карточке](../tasks/12.2.7.md). Статус остаётся открытым.

## 28.12.2026 · 16.2.1 · Меч в руках и в движении

WotR 2.7.0x, SingingBlade 0.0.1 CustomB, копия Manual_104. [Команды и параметры студии](UNITY_RESOURCES.md). BladeAssets.py сверил SHA256 модели, DLL и карт материалов с [эталоном](../checks/fixtures/SingingBlade.json). Хеши записаны в blade-inputs.json и pose-report.json рядом с локальной серией.

- Обычная камера допускала перекрытия, отдельный слой оставлял фрагменты уровня, перенос к (0, 1000, 0) дал пустые изображения. Финальная серия использует копии геометрии на 18 единиц выше каждого персонажа. Все 10 PNG 1920×1440 просмотрены, посторонних персонажей, интерфейса и пола нет. FOV 42°, направленный свет 2,5, ambientIntensity 1, масштаб оружия ≈1. Запасной подъём на 6 не потребовался.
- Кадры героини 1311, 1330, 1370, 1409, 1449 и Зосиэля 1156, 1175, 1213, 1250, 1292. Common_Idle с BeltHilt на L_front_weapon_slot_05_ADJ, стойка и три фазы атаки с WeaponB на R_WeaponBone. Клип героини 1H_Slashing_MainHand_Attack_01, доли 0,23 / 0,45 / 0,68. У Зосиэля 2H_Slashing_Attack_01, доли 0,23 / 0,46 / 0,68. Разница с контрольным рендером без оружия от 835 до 25 456 пикселей. Левая основная рука, попадания и другие локации не проверялись.
- PASS save cycle. Bridge восстановлен, оригиналы сохранений и локальный манифест Steam Cloud неизменны (337, 296 слотов). В delta.csv 30 строк различий сторонних модов. При завершении карточки без нового старта WotR повторно прошёл BladePoseTests.py на копии серии. Обнаружены сдвиг хвата на 0,15, пропущенная поза, подмена клипа, нулевая видимость оружия, отсутствие студии и повреждение PNG.

## 28.12.2026 · 16.2.2 · Сравнение визуальных сборок

WotR 2.7.0x, SingingBlade 0.0.1 CustomB, копия Manual_104. [Команды и ограничения](UNITY_RESOURCES.md). Bridge Release без предупреждений. Два цикла SaveCycle -ReadOnly -BladeAlbedo на студийных копиях поз, в каждом 10 пар 1920×1440. Замена только в материалах оружия студии. Исходные SHA256 модели и карт сверены с [эталоном](../checks/fixtures/SingingBlade.json), фактические записаны в comparison.json.

- Первая замена WeaponB_Albedo на WeaponA_Albedo показала слабую разницу. В контрольном прогоне подставили WeaponB_Mask вместо цвета. SHA256 цвета 8653c3f67a841aed2a87c0766aa290b01629517eabea9f9914e5e1ebb3403ee2, контрольной карты a7f5b35113bfde546db644e2b829e60d28116fc61aa823b390bb5c591870b428. На 8 кадрах с мечом в руке изменилось от 13 776 до 50 741 пикселя выше порога 12. Два кадра пояса используют исходный BeltHilt, совпали точно. Исключённых пар нет. HTML проверен в Chrome.
- BladeCompareTests.py на финальной серии подтвердил 10 точных совпадений при самосравнении. На копии исключены 5 пар с изменёнными фазой, углом обзора, освещением, отсутствующим PNG и повреждённым JSON. Для них нет оценки и карты отличий. Проверены относительные ссылки, отказ от перезаписи, хеши оригиналов и регрессия BladePoseTests.py.
- Оба цикла PASS, Bridge восстановлен, исходные сохранения и локальный манифест Steam Cloud не менялись (337, 296 слотов). В delta.csv 30 и 26 строк различий. Проверена замена карты цвета. Разницу между независимыми запусками нельзя целиком приписывать материалу.

## 28.12.2026 · 18.2.2 · Резерв и уход Дозорного

WotR 2.7.0x, Release Bridge 0.2.0 (SHA-256 C0B4E7C69359DA94CB1989BE58F324DB88E7A9ACE866C8E8192AB11395CD0566), TestCompanion 0.1.0 (9DAD1903317D99677997F9A2BA03AC36181A727CE8A609C23C745F62CC39BB7D). [Повторение и источники переходов](TEST_COMPANION.md) через `./checks/TestCompanion.ps1 -RosterCycle -SaveId $joinedId` на копии Join в пещерах.

- После первого ухода в party.json сохранились Remote и координаты поста 11869|3963|15357. Контрольное чтение с ожиданием InParty отклонено.
- Первая попытка перехода вернула игру в меню. На сцене отсутствовала точка Prologue_Neathholm_Prologue_Neathholm_Enter. После замены на выход штатного перехода ecc903da7e2d71b4e96a31a4f155d20d повторили вторую часть с холодного запуска через `./checks/TestCompanion.ps1 -RosterCycle -ReadOnly -SaveId $reserveId`.
- Один экземпляр на посту после загрузки (кадр 1254), CampCue в разговоре (1396), возврат (1545), временная недоступность с отказом обычного возврата (1577), восстановление (1592), резерв и второй возврат (1606–1634). После нового ухода и перехода в Нитхолм спутник остался Remote вне сцены (2029). Unrecruit дал ExCompanion (2045), повторный набор заблокирован (2061), дублей нет (2077).
- Исходные 296 слотов и счётчик Cloud 337 без изменений во всех трёх запусках. Тестовые моды и run.json убраны. Окончательный уход проверен в памяти без сохранения. Сюжетные лагеря вне прототипа не проверялись.


## 28.12.2026 · 18.2.3 · Прогрессия, экипировка, выживание и переход на «Дозорную» (Выполнена)

Тестовый спутник `PathfinderTestCompanion` переведён на женский пол (`Gender.Female`), имя «Дозорная» (`Sentry` в EN), портрет `PlayerFemaleHalfElfWarrior_Portrait` (`fffa210b164ce9549bf8ecc7f6a3fa34`) и женский префаб `1088cee2dc6a9144fbc95e84efa273b2` (`RuinsRaid_Crusader_Human_PaladinMelee_CutsceneFemale`). Реализован изолированный цикл `-pfprogression` ([Progression.cs](../src/TestCompanion/Progression.cs), [CompanionProgression.ps1](../checks/CompanionProgression.ps1), `SaveProfile.cs`, `Bridge.ps1`, `SaveCycle.ps1`, `TestCompanion.ps1`). Сборка `TestCompanion`, `Bridge`, `Client` в `Release` — `0` ошибок, `0` предупреждений; `Client.dll test` пройден.

- **Найм обновлённой Дозорной (`TestCompanion.ps1 -SaveId 19E96DBCCD9F… -Choice Join`):**
  - Сессия найма `5f166d7200424e10a43603c71e58a3b6` (PID `39700`) → холодная перезагрузка `9c99b422e5454b67bf6a7d3ae6659d2f` (PID `31112`), новый слот `C2B6EAD7ED343F9EC9F0282687D18F63E2F4D641DE02C03B5C4820FBBBF171CE`. Экземпляр `7AF8`, `Verified 2 portraits`, `PASS save cycle`, `Originals unchanged. Cloud change 337, slots 296`.
- **Прогрессия, экипировка и выживание (`TestCompanion.ps1 -SaveId C2B6EAD7… -ProgressionCycle`):**
  - **Сессия 1 (Write, PID `36972`):** `inspect` подтвердил 1-й уровень, `Female`, «Дозорная», портрет `fffa210b…`, префаб `1088cee2…`, `StandardLongsword` + `ChainshirtStandard`, `Conscious`, `canRaiseDead=false`, `unitCount=1`. Штатный `LevelUpController` повысил уровень 1→2 Воин с выбором `CleaveFeature` (`d809b6c4ff2aaff4fa70d712a70f7d7b`, т.к. `Dodge` был честно отклонён из-за Ловкости 12 < 13) и полным распределением очков навыков. `ItemSlot.InsertItem` заменил оружие на `StandardGreatsword` (`2fff2921…`) и броню на `BreastplateStandard` (`9809987c…`). `RaiseDead` (`AbilityTargetIsDeadCompanion`) отклонил воскрешение живой (`blocked_alive`), разрешил после смерти (`GameHelper.KillUnit` + `UnitLifeController.ForceTickOnUnit`, `life=Dead`, `canRaiseDead=true`), после `ResurrectAndFullRestore` Дозорная вернулась в `Conscious` с полным HP (`unitCount=1`). Сохранён слот `5F40966DACA149B244B86190F90945B0EBCD87A4A172F62F061A443298B1395C`.
  - **Сессия 2 (Cold reload, PID `36836`):** `party.json` и живой `inspect` подтвердили сохранение `7AF8`, 2-го уровня, `CleaveFeature`, `StandardGreatsword`, `BreastplateStandard`, `Conscious`, `Female`, «Дозорная», портрета `fffa210b…`, префаба `1088cee2…` и `unitCount=1` (без дубликата). В конце read-only сессии подтверждён второй запрет `AbilityTargetIsDeadCompanion`: смерть + `UnitCondition.Petrified` → `blocked_petrified` (`canRaiseDead=false`).
- **Очистка:** `Originals unchanged. Cloud change 337, slots 296`, `PathfinderBridge` и `PathfinderTestCompanion` удалены, `run.json` отсутствует. Ограничение: каст свитка/заклинания `RaiseDead` через UI не эмулировался — проверялись штатный компонент ограничений `AbilityTargetIsDeadCompanion` и `UnitDescriptor.ResurrectAndFullRestore`.


## 28.12.2026 · 18.3.1 · Генератор каркаса второго спутника · Этап 18 завершён (7/7)

Реализован генератор каркаса спутника [companion_scaffold.py](../src/Metadata/companion_scaffold.py) (`schema: 1`, `WOTR`) с разделением на генерируемые (`generated/CompanionSpec.g.cs`, `blueprint-ids.json`, `blueprint-ids.released.json`, `<Id>.csproj`, `Info.json`) и авторские (`authored/CustomHooks.cs`, `dialogs/recruitment.dialog.json`) файлы, проверкой ссылок по `WOTR.sqlite` и проверкой коллизий GUID по `WOTR.sqlite` и `src/*/blueprint-ids.json`. Подготовлена спецификация второго спутника [companion-scout.spec.json](../recipes/companion-scout.spec.json) (`PathfinderScoutCompanion`, «Разведчик» / `Scout`, лучник с `StandardLongbow` и `StuddedStandard`, `Companion=1e9f949793935e9a82f74c416efeb990`, `MeetingNpc=dcc84badaa3d58b180ff67e00190a80b`). В [StoryProbe.cs](../src/Bridge/StoryProbe.cs) `dialog_open` расширен поиском активных NPC области для найма нескольких модовых спутников в одном сеансе.

- **Офлайн (`py -3.13 -B checks/CompanionScaffoldTests.py --build`, 4/4):** подтверждены детерминированная генерация и побайтовая идемпотентность повторного запуска; сохранение ручной реплики в `dialogs/recruitment.dialog.json` и авторского маркера в `authored/CustomHooks.cs` при перегенерации; отказ `guid_conflict` без изменения файлов при коллизии с `PathfinderTestCompanion`; чистая сборка `dotnet build -c Release` (`ValidateBlueprintIds` + `BuildDialogs`, `0` ошибок, `0` предупреждений).
- **Живая проверка двух спутников в WotR `2.7.0x` (`checks/DualCompanion.ps1`):**
  - **Сессия 1 (PID `27164`, база `19E96DBCCD9F…`):** оба мода (`PathfinderTestCompanion` + `PathfinderScoutCompanion`) загружены одновременно; в `Prologue_Caves_1` заспавнились оба NPC (`Sentry=7AD2`, `Scout=7AA3`); оба наняты в одной игре (`Sentry=7B29` Дозорная, `Scout=7B5A` Разведчик); Дозорная переведена в резерв (`control reserve`), подтверждены независимые состояния `Sentry=reserve, Scout=party`; сохранён слот `E40A2B2F4A8EE23A4CA0EEBF236D966C5377EE7335DCAB5FD81B5BA8BBF78C94`.
  - **Сессия 2 (Холодная перезагрузка, PID `37540`, слот `E40A2B2F…`):** подтверждены `Sentry=7B29 (reserve, Дозорная)`, `Scout=7B5A (party, Разведчик)`, `extraNpc=0` (ни одного лишнего `MeetingNpc` и ни одного дубликата).
- **Очистка:** `Originals unchanged. Cloud change 337, slots 296`, `PathfinderBridge`, `PathfinderTestCompanion` и `PathfinderScoutCompanion` удалены из `Mods`, `run.json` отсутствует. Этап 18 закрыт полностью (**7/7**).

## 28.12.2026 · 12.2.7 · Повторная проверка Канеры

Два субагента gpt-6-luna medium разделили Канеру и остальные маршруты. Новых пар игровых прохождений не найдено. Для Канеры проверены 94 исходных архива Kingmaker, SHA256 до и после чтения совпали. Пять кандидатов до отказа, 68 с отказом, 21 без трёх значений. [Команды и результаты](ROMANCE_KM.md). Chrome прошёл сравнение реальных копий главы 21, синтетические проверки 27 пар, переходы, сброс и архивный контроль Арушалай.

Игра не запускалась. Read-KmSlot в checks/KingmakerSaves.ps1 принимает только пролог в особняке Джаманди. Для повтора нужен изолированный сценарий Kingmaker с поддержкой поздней копии и сохранениями обеих ветвей. Проверки пролога не отключать. Остальные пробелы из предыдущей записи сохраняются.

## 28.12.2026 · 07.2.3 · Поздняя копия Kingmaker

- PASS ./checks/SaveTests.ps1 и Release-сборки src/Kingmaker и src/Bridge. Проверены импорт позднего ручного слота только для чтения, отказ для Auto и WotR, чтение двух прежних копий пролога (Started и Completed). Полный цикл изменения квеста повторно не запускался.
- Первый запуск остановился на UMM после тайм-аута dismiss. Профиль архивирован, контрольные хеши совпали. Исправлено подтверждение dismiss, в AtMenu проверка области пролога оставлена для обычного режима.
- PASS [KingmakerCycle -ReadOnly](KINGMAKER.md) на Kingmaker 2.1.7b, ручная копия главы 21 до отказа Канере, игровое время 59.08:02:40. После menu_ready и selected_copy получен area_ready. Совпали GameId, область, герой, шесть участников отряда и деньги. quest_complete и save вернули blocked / read_only.
- Игра завершена, Bridge убран, профиль архивирован. 409 файлов в originals.csv без изменений, включая сохранения и контрольные файлы Steam. В delta.csv четыре строки по двум файлам сторонних модов — BagOfTricks/Settings.xml и KingmakerCPUFix/KingmakerCPUFix.log. Их не откатывали. Для [12.2.7](../tasks/12.2.7.md) остаются диалог и запись отдельных ветвей.

## 28.12.2026 · 26.1.1 · Сеансы Kingmaker через MCP

- PASS Release для Mcp. Сначала использован отдельный выход из-за блокировки DLL запущенным клиентом. После замены DLL в каталоге Release выполнена обычная сборка. Чтобы увидеть новый контракт в уже запущенном сервере, перезапустите подключение.
- PASS ./checks/McpTests.ps1 -McpDll artifacts/mcp-26/PathfinderMcp.dll. Проверены отдельные библиотеки, запрет чужого архива, обязательный ключ, блокировка параллельного запуска, сбои и восстановление на фикстурах.
- PASS два запуска ./checks/KingmakerMcpLive.ps1 -SaveId $slot.id по [инструкции](MCP.md). Ручная копия главы 21 до отказа Канере. После остановки первого MCP-клиента новый клиент получил тот же runId и PID исполнителя. Совпали GameId, область, герой, отряд и деньги. grant отклонена как unsupported_command, quest_complete и save как read_only. Во втором запуске проверены запрет отмены другим owner, конфликт ключа при изменении владельца и итоговый pfkit_report.
- Оба раза после pfkit_cancel получены cancelled и cleanup=true. Процесс закрыт, профиль архивирован, 409 контрольных файлов совпали. В обоих delta.csv изменён только KingmakerCPUFix.log.
- Между запусками PASS ./checks/SaveCycle.ps1 -SaveId $wotr -ReadOnly с ручной копией WotR. Отряд из шести персонажей, quest_complete отклонена, оригиналы сохранений неизменны. В delta.csv 32 строки изменений файлов модов, включая логи, кеши и локализацию. Активных профилей после проверок нет.
- Не проверялось автоматическое завершение после пяти минут наблюдения. Выбор реплик и запись результата остаются в [26.1.2](../tasks/26.1.2.md) и [26.1.3](../tasks/26.1.3.md).

## 28.12.2026 · 26.1.2 · Чтение и выбор ответов Kingmaker

- PASS Release для Client, Kingmaker, Bridge и Mcp. Самопроверки Client.dll test и PathfinderMcp.dll test, ./checks/McpTests.ps1 прошли. В проверках схем обновлено число инструментов с 34 до 36. Проверены отсутствие профиля и неверный GUID.
- Первые два запуска выявили конфликт имён переключателя и GUID в PowerShell, затем потерю полей в глобальном сериализаторе игры. Разделены области видимости, введён отдельный JsonSerializer.
- PASS ./checks/KingmakerMcpLive.ps1 -SaveId $slot.id -Dialog на ручной копии главы 21 в DungeonStartHub. [GUID и команды](KINGMAKER.md). Контрольный диалог открыт напрямую через CLI. Через MCP прочитаны обе реплики, выбраны DefaultContinue и Answer_0004. Подтверждены событие выбора, переход и закрытие. Скрытый ответ отклонён, устаревшая реплика и конфликты actionId не изменили размер истории. Повтор вернул исходный результат.
- Во всех трёх сеансах профиль восстановлен, 409 контрольных файлов без изменений. В delta.csv менялся только KingmakerCPUFix.log. Сохранение результата, штатный запуск сцены и история событий выделены в 26.1.3, 26.1.4 и 26.2.1. Ответы с ручным выбором участника блокируются, такой вариант в игре отдельно не проходили.

## 28.12.2026 · 19.2.1 · Оттиск на воске

WotR, Release TestCompanion 0.1.0 (SHA-256 78AE7B7CE6F777226AC6FEF84C8A7940C496D6CA70F0E875F96A3753093598E0), Bridge 0.2.0 (EB1A8D25EB89B0E8007FD5661CD1DD28320E68A1B56448CC015C585FDD48E7EE). [Узлы, источники и повторение](TEST_COMPANION.md) через TestCompanion.ps1 -QuestCycle на копии Remote из 18.2.2.

Первый запуск выявил отсутствие выхода без принятия задания. Добавлен SealLater. После принятия сохранена копия с FindSeal в Started и 822 монетами. Первоначальная проверка выплаты остановилась на 854 вместо 847. В ToyBox установлен moneyMultiplier 1,3. Настройки сохранены, для повторения использованы -ReadOnly -ExpectedQuestReward 32 на контрольной копии.

Три холодных запуска прошли (PASS quest cycle). Каждый раз после загрузки доступны осмотр и выход. После осмотра FindSeal завершена, ReportSeal начата, доступны три решения и выход. WarnGate и HoldPost по отдельности дали Completed и баланс 854. BreakSeal дал Failed и 822. В каждом случае остальные две развязки в None. Две повторные беседы на маршрут показали только выход, одну запись QuestBook и неизменный баланс. Исходные 296 слотов и Cloud 337 без изменений. Bridge, TestCompanion и run.json убраны.

Проверены QuestBook и ответы DialogController через Bridge. Вёрстка окна журнала и загрузка после финалов не проверялись. Печать осматривается в диалоге.

## 28.12.2026 · 19.2.2 · Книга Клэйма

WotR, Release TestCompanion 0.1.0 (SHA-256 7E22EC371F2E343D3D85AD37D605899E7F01F751E140FC882A5EC91A922DAE0F), Bridge 0.2.0 (EB1A8D25EB89B0E8007FD5661CD1DD28320E68A1B56448CC015C585FDD48E7EE). [Повторение и источники](TEST_COMPANION.md) через checks/TestCompanion.ps1 -ReactionCycle на изолированной копии Join.

- В резерве Answer_0015 сразу открыл Cue_0016 (f401774b6096b2047b1764dcbd778e78). В группе при временной конкурирующей вставке выбран CampCue, BookReaction осталась непросмотренной. После снятия вставки прозвучала BookReaction от Дозорной, затем та же Cue_0016 с теми же ответами.
- Холодная загрузка после разговора сохранила отметку реакции. Повторный вопрос сразу вернул Cue_0016. Через 9 игровых часов успешного отдыха появилась BookRest от Дозорной.
- Холодная загрузка после сцены сохранила обе отметки. Повторный вопрос и второй успешный отдых (15 часов) прошли без повторов. PASS reaction cycle. Во всех трёх сеансах исходные 296 слотов и Cloud 337 без изменений. Временные моды и run.json убраны.

Проверка использовала оригинальный диалог через DialogController на копии из пещер и сценарный отдых через RestController. Вход в таверну по сюжету, разговор кликом по Клэйму и ручная расстановка лагеря не проверялись. Конфликт воспроизведён контролируемой вставкой.

## 28.12.2026 · 19.2.3 · Отношения Дозорной

WotR 2.7.0x, Release TestCompanion 0.1.0 (SHA-256 34ECD8A716E1CF62BB06AF9B51E1D527EEF8C0E37FDF80669EA1CE788ABA5BEF), Bridge 0.2.0 (EB1A8D25EB89B0E8007FD5661CD1DD28320E68A1B56448CC015C585FDD48E7EE). [Правила и повторение](TEST_COMPANION.md) через checks/TestCompanion.ps1 -BondCycle -ExpectedQuestReward 32 на копии после BookRest из 19.2.2.

- Исходное состояние — группа, знакомство, доверие 1, квест не начат, 822 монеты. После перевода в резерв и флирта прямое начало романа скрыто. После WarnGate доверие 2, баланс 854 с ToyBox 1,3. До сохранения доступны BondFriends, BondCourt и BondPromise.
- Две холодные загрузки пороговой копии показали те же ответы. Дружба закрыла роман. На второй копии обещание другому человеку оставило дружбу и выбор Дозорной. BondChoose начал роман, BondBreak открыл примирение и окончательный разрыв.
- Холодная загрузка после разрыва сохранила оба варианта. После примирения остался BondGoodbye, затем только выход. Доверие 2 и баланс 854 сохранились на всех этапах после квеста. PASS bond cycle. Во всех четырёх сеансах исходные 296 слотов и Cloud 337 без изменений. Bridge, TestCompanion и run.json убраны.
- [Проверка досье](COMPANIONS.md) в Chrome по трём копиям подтвердила знакомство, флирт и разрыв. BondTests.cjs проверил достижимость 16 наборов ответов. RomanceTests.cjs прошёл 27 сопоставлений. Прямой BondCourt проверен на доступность и в графе, в игре роман начат через BondChoose. Обещание — ветка тестового спутника без вмешательства в этюды романов кампании.

## 28.12.2026 · 19.3.1 · Финальные слайды Дозорной

WotR 2.7.0x, TestCompanion 0.1.0 Release SHA-256 3A7AE28B04C9473D46E330DD74955337CF29EC403603E7C7B0BDBE9698ABA364. [Повторение и источники](TEST_COMPANION.md) через -FinaleCycle на изолированной ручной копии главы 6. Среди исходных слотов найдено пять ручных копий этой главы без Дозорной, один архив не читался как ZIP. Первая проверка преждевременно запросила состав в кадре создания. После разделения подготовки и показа PASS chapter 6 slides, PASS save cycle.

IBookPageHandler получил ровно одну строку на каждый показ. FinalFriend начиналась «Дозорная учила новобранцев», FinalLove — «Первое письмо командору», FinalLeft — «После ухода Дозорной». Последний вариант перекрыл активный роман. Без спутницы и до выполнения задания страница недоступна. В обеих сессиях исходные 296 слотов и Cloud 337 без изменений. Временные моды и run.json убраны.

Ограничения. Исходы подготовлены в памяти, страница открывалась напрямую после проверки штатной последовательности. Полный сюжетный переход, визуальная вёрстка и отдельный финал Эона не проверялись. При прямом запуске DialogLogThread пишет ошибку invalid type Epilogue для начала разговора. В его switch нет обработки этого типа при Start, при этом события страницы и текст подтверждены.

## 28.12.2026 · План Pathfinder Companion Studio

Добавлен [этап 27](../stages/27-companion-studio.md) из 16 задач. [Формат проекта](../tasks/27.1.1.md) открывает работу над редактором и самостоятельным модом. Анализ веток и игровые прогоны опираются на этап 20, обновления на этап 22. Реализация в этот проход не входила.

## 29.12.2026 · Перенос проектов спутников

[27.1.1](../tasks/27.1.1.md) · Прогон `py -3.13 -B checks/CompanionProjectTests.py` сравнил ответы для Разведчика (8 GUID) и Дозорной (46 GUID и граф диалога) до и после переноса в разные каталоги с кириллицей. На ошибках версии, игры, путей и повторного GUID содержимое файлов совпало побайтно. `py -3.13 -B checks/CompanionScaffoldTests.py --build` прошёл 4/4, включая сохранение ручных правок, отказ при конфликте и сборку Release. [Манифест v1](TEST_COMPANION.md) не запускает расширения и не проверяет их поведение в игре.

## 29.12.2026 · Отдельная сцена WotR

[21.1.1](../tasks/21.1.1.md) · [Повторение через RoomProbe](ASSETS.md). WotR 2.7.0x, Unity 2020.3.48f1 b805b124c6b7, Bridge 0.2.0.0, TestCompanion Release, Windows x64. Ранние пакеты Unity 2019.4.26f1 и 2020.3.48f1 отклонялись до загрузчика. Вариант с модулем assetbundle и ChunkBasedCompression открылся. Вклад каждого изменения по отдельности не измерялся. Предварительная загрузка из Mods оказалась недостаточной. BundlesLoadService повторно искал файл в Bundles игры, после ошибки вернулся в меню. Исходные слоты и Cloud не изменились.

После подключения пакета через TryLoadBundle редактор подтвердил единственный путь Assets/PfKitRoom21.unity, в игре прошли PASS room cycle 1 и 2, PASS save cycle. По events.jsonl во время обеих загрузок area_ready, один корень PfKitRoom21, пол, Entry x=−3 и Exit x=3. После каждой выгрузки count=0, bundle=false. GameLogFull подтвердил две пары Requested/Unload за ~4 с, в Player.log нет ошибки чтения пакета. Профиль восстановлен, 296 исходных слотов и Cloud 337 без изменений. Игра закрыта, временные моды и run.json убраны. В delta.csv 33 строки сравнения до снятия тестового мода, включая его кэш, кэши и журналы сторонних модов, ToolOutput и три LocalizationPack.json. Чужие файлы автоматически не откатывались.

Продолжить с [21.1.2](../tasks/21.1.2.md). В этом опыте группа оставалась в исходной области. Видимость пола с игровой камеры, навигация, переходы и загрузка сохранения внутри комнаты не проверялись.

## 29.12.2026 · Караульная, вход и холодная загрузка

[21.1.2](../tasks/21.1.2.md) · WotR 2.7.0x, Unity 2020.3.48f1, TestCompanion Release, Bridge 0.2.0.0. [Повторение](ASSETS.md) через RoomCycle на изолированной копии Join в первой пещере. Два новых GUID в реестре Дозорной относятся к области и точке входа. Манифест Дозорной теперь читает 48 GUID.

Первая попытка дошла до NavMeshManager.SetNavMesh и вернула игру в меню. У сцены не было собственного AstarPath и NavMeshManager. Вторая попытка с их созданием, сканированием и сериализацией не прошла проверку пути между маркерами. Оба сеанса остановлены через Bridge после подтверждения возврата в меню, запись не начиналась. В рабочей версии пересоздаём два графа на каждом входе. Первый получает два треугольника по верхней грани BoxCollider с отступом 0,4 м, второй — сетку 11 × 7. Проверяются ближайшие узлы обоих маркеров и их связность.

Game.LoadArea перенёс двух персонажей в Караульную. В events.jsonl подтверждены оба объекта группы внутри границ, активная камера и включённый источник света. После UnitMoveTo расстояние героя до выхода изменилось с 6,05 до 1,41 и 0,02 м. PASS room walk, saved. Заголовок нового ручного архива содержит GUID комнаты и двух участников. В отдельном процессе та же группа загрузилась в 0,03 м от выхода по позиции героя. Пакет выгружен при переходе в Prologue_Caves_1. В пещерах штатный этюд WakeUp открыл c0_before_interchapter, поэтому первое финальное чтение получило busy. После разрешения только room_travel_read во время диалога повторили холодную часть из той же копии. PASS cold room return и PASS save cycle, оба участника на месте, сцена выгружена. Ответ не выбирали, после возврата не сохранялись.

Ограничения. Свободное движение проверено для героя, вся группа проверена на переходах. Вход и выход запускаются из тестового контроллера, художественная часть и пошаговый бой не оценивались. На выходе из WotR в Player.log встречается CameraRig.OnDisable с NullReferenceException. Такая же запись есть в восьми из десяти проверенных прежних журналов до работы над комнатой. На каждом прогоне 296 исходных слотов и Steam Cloud 337 без изменений. Сторонние кэши, журналы и локализации за пределами тестового пакета не откатывали.

В контрольном запуске DualCompanion -ReloadOnly без pfkitroom21.scenes команда room_travel_enter вернула blocked / room_travel_blocked. Следующий status подтвердил прежнюю область и состав группы. PASS missing room refused.

## 29.12.2026 · Разведчик в обычном режиме UMM

[27.1.3](../tasks/27.1.3.md) · [Сборка с --standalone](TEST_COMPANION.md). WotR 2.7.0x, Release, PathfinderScoutCompanion 0.1.0. Тест без PathfinderBridge.dll, -pfkit и -pfprofile прошёл в новом пустом профиле. Отдельный локальный мод PfEmptyMenu перенаправил каталог слотов, запретил запись и удаление и на обновлении сверил путь, нулевое число слотов, GUID спутника и локализацию. В Player.log ровно одна запись Registered PathfinderScoutCompanion_Companion (4 dialog blueprints) и EMPTY_OK PathfinderScoutCompanion_Companion Разведчик. В пакете только Info.json и DLL Разведчика. PfEmptyMenu в него не входит.

Для повторения на этой машине после сборки обоих режимов с закрытой игрой выполнить локальный artifacts/ordinary-check.ps1 из корня. Диагностический мод и скрипт хранятся только в artifacts. Проверка вне этой машины требует отдельного пустого профиля. Не использовать основное прохождение. Обычная сборка проверялась до меню, найм в ней не выполнялся.

Команда py -3.13 -B checks/CompanionScaffoldTests.py --build прошла 4/4. При возврате к генерации без флага исходники тестового режима совпали побайтно, в standalone отсутствуют проверки аргументов и тестовые команды. CompanionProjectTests.py подтвердил перенос 8 и 48 GUID. В DualCompanion.ps1 -ReloadOnly использовали прежнюю изолированную копию с двумя нанятыми спутниками и ожидаемыми идентификаторами. Разведчик в группе, Дозорная в резерве, лишних NPC нет. После обоих запусков временные моды убраны, 296 оригиналов и Steam Cloud 337 без изменений.

## 29.12.2026 · Декорация в существующей области

[17.1.1](../tasks/17.1.1.md) · [Команды DecorCycle](ASSETS.md). WotR 2.7.0x, Unity 2020.3.48f1, Bridge и TestCompanion Release. На трёх изолированных запусках одной ручной копии до найма Дозорной получены PASS beacon visit, restart, removed. В events.jsonl и локальном artifacts/decor17.log число объектов PfKit17.Caves1.Beacon составило 1 в Prologue_Caves_1_Static, 0 в Караульной, 1 при возврате, 1 после перезапуска и 0 в исходной пещере без TestCompanion. Пакет загружен только при наличии объекта. Отклонение от (117.20, 39.81, 153.57) равно 0, поворот Y 30°, масштаб (1,1,1). Активны четыре рендерера с поддерживаемым шейдером и точечный источник Ember радиусом 4 м, интенсивность 2.

На каждом запуске исходные 296 слотов и Steam Cloud 337 неизменны. Сторонние изменения каталога Mods (35, 26 и 28 строк сравнения) автоматически не откатывались. Временные установки сняты. CompanionProjectTests.py прошёл для обоих манифестов. Проверка структурная, внешний вид, видимость с камеры и конкретная текстура не оценивались.

## 29.12.2026 · Редактор размещения

[17.1.2](../tasks/17.1.2.md) · [Инструкция](ASSETS.md). WotR 2.7.0x, TestCompanion Release, DecorEditor на копии пещер до найма. В одном процессе дважды выполнен checks/BeaconEditorTests.ps1. Свободная поза (119, 39.81, 156, 45°, 0.8) экспортирована, отменена и повторно импортирована с допуском 0,001. Для X=117 при прочих равных reachable=false. В позиции героя overlap и blocksApproach истинны. Нулевой масштаб отклонён, прежняя поза сохранена. Отмена вернула исходный объект. Подтверждение из events.jsonl, без визуальной оценки. PASS beacon editor, PASS save cycle. Штатный stop, профиль восстановлен, 296 слотов и Cloud 337 не изменились. В сравнении Mods 35 строк, сторонние изменения не откатывались. Автоматический выход по истечении 12 минут отдельно не проверялся.

## 29.12.2026 · Установка и офлайн-проверки Metadata

Проверены чистые распаковки HEAD master и dev с локальными правками установки, без старых bin и obj. Release-сборка обоих решений прошла без предупреждений. На каждой ветке api.py build и find RuleAttackRoll проверены для WotR (204 сборки) и KM (109). MetadataSurvey прошёл на обеих играх, включая отказ на повреждённом файле. В рабочем dev modcheck WOTR для PathfinderToken с --verify вернул 0.

Локально прошли команды offline.yml после checkout и настройки SDK, включая JSON-схемы, Client, MCP и восемь тестов диалогов. MetadataOffline дополнительно проверяет --references и извлечение карты Harmony без игры. Отрицательный контроль на временных копиях обеих веток дал AssertionError. GitHub Actions на сервере не запускались. См. [быстрый старт](../README.md) и [руководство](../GUIDE.md).

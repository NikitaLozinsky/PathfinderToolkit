[Главная](../README.md) · [Карта](../ROADMAP.md)

# Журнал проверок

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

Release всего решения прошёл без предупреждений, Client.dll test подтвердил протокол. Token.ps1 verify принял попытку 79c7d1c553454c8db1fef4f151bb8383 (0.1.0, MVID 43163875-ec3a-4c61-9372-559ad325d130). Снимок содержит эталон до добавления инструкции сборки.

TokenTests.ps1 на временных копиях проверил запрет повторного ID, лишнего файла, сломанного исходника при старой DLL в bin, неверного Info.json при упаковке, подмены DLL при той же версии и изменения байтов DLL и Info.json. У неудачных попыток нет допуска через verify. Повторить по [инструкции](TOKEN.md). Установку, регистрацию, локализацию и откат в игре не проверяли. Следующий шаг требует тестового запуска WotR.

## 2026-12-14 · 03.1.3 и начало 03.2.1

В WotR 2.7.0x использована та же ручная копия, что на этапе 02. Отчёты лежат локально в artifacts/bridge/<сессия>/build-check.json, запросы в events.jsonl. Порядок повторения в [TOKEN.md](TOKEN.md).

| Сессия | PID | Результат |
|---|---:|---|
| 706f110e5f0d4f768bbc3baccf1c672c | 10192 | После закрытия UMM обнаружен modal. Не подтверждали. Доказательств версии от Bridge нет. Проверку перенесли перед обработкой окон. |
| d14d22642f5142fa993d8faa5d596c20 | 31760 | Подставлена попытка 79c7d1c553454c8db1fef4f151bb8383 по SSH. Версия 0.1.0 совпадает, MVID 43163875-ec3a-4c61-9372-559ad325d130 отличается. Отказ token_mvid при status и load. |
| 54b358c864704d3faf6ff0ec30cef09c | 12872 | Попытка 858d85411a264d9791e1461f00ccb1a6, версия 0.1.0, MVID 36d4d68b-004e-4254-86c3-65c4a80a7c14 совпал в меню и области. Проверены герой, группа из шести, область, кампания, деньги. [Наблюдения ruRU](../tasks/03.2.1.md). |

После всех трёх выходов хеши исходных файлов и remotecache.vdf совпали, ChangeNumber 336, слотов Steam 295. Params.xml вернулся к исходному SHA256. Временные каталоги убраны, изменения сторонних файлов отражены в delta.csv, отличий DLL нет. Режим ReadOnly не выдавал предмет и не создавал новый слот. Зафиксированы фоновые сообщения при выходе Unity, сравнение с контролем ещё предстоит.

## 2026-12-14 · Пауза по просьбе пользователя · 03.2.1–03.2.3

Этап 03 закрыт на 3/6. Изменения исполнителя в рабочем дереве. Возобновлять только по запросу пользователя. Сценарий и команды в [TOKEN.md](TOKEN.md).

- В пробном прогоне artifacts/scenario/trial-1797261162257 контроль без мода прошёл. PID 36196 выдал один жетон, одна стопка. ruRU и enGB дали правильные названия и описания. В ItemEntity.Name добавлена цветная метка [Trash], из-за неё тест остановился и выполнил откат. Теперь допускается только этот точный суффикс либо чистое имя. Проверить исправление в игре.
- Отрицательная проверка на полученном наблюдении вернула expected=2 actual=1. ScenarioTests.ps1 проверил отмену, лимит двух попыток, сохранение обеих ошибок и остановку при расхождении на имитации. ZIP из двух файлов проверен отдельно.
- Единый прогон 65da9a2fdf05444d8bf24d46ca4e5df0 прошёл контроль PID 9388 и прерван по просьбе пользователя при запуске второго процесса PID 7976 до выдачи. Не продолжать этот каталог с CANCEL.
- При возобновлении запустить ./checks/RunToken.ps1 -SaveId BD8DB9C8… из корня. Проверить повторную выдачу, запись нового слота, холодную загрузку, снимок с фильтром, новые исключения, ссылки в отчёте и ZIP. Завершить отрицательную проверку, сверить откат. Не отмечать карточки выполненными до приёмки.
Отмена подтверждена в report.json. Игра закрылась, Bridge и PathfinderToken убраны, исходные хеши и манифест Steam совпали (336, 295 слотов).

## 2026-12-14 · 03.2.1–03.2.3 · Этап 03 завершён

Возобновлён и доведён до приёмки полный цикл `PathfinderToken` в WotR 2.7.0x на исходной ручной копии `BD8DB9C8…`.

- Первый прогон `artifacts/scenario/550f2acd6bf942db83bfdef7618401fd` остановился по `Steam launch timeout` (55 с), `Wrath.exe` PID 36440 стартовал с задержкой ~23 с; процесс закрыт штатно и откачен. В `checks/Bridge.ps1` таймаут ожидания старта Steam увеличен до 120 с, позже добавлено ожидание флагов `Running`/`Updating` у `HKCU:\Software\Valve\Steam\Apps\1184370` перед `-applaunch` (после аналогичного запоздалого старта PID 27932 в `ea8e337590fc40c5a8a0c38f2d756e97`).
- Второй прогон `artifacts/scenario/4113be0402bf40d4933e9ea5b4f888a2` прошёл все три сессии (PID 9920, 24640, 9452), но остановился на двух исключениях `DerivativeStatBonus.OnTurnOff()` во время `SaveManager.SaveRoutine`. По логам этапа 02 (`36991ecd1deb41818bb8ad353fc26460/GameLogFull.txt`, строки 21744 и 21768) подтверждено, что это фоновые исключения сохранения на данной партии без `PathfinderToken`. Контрольная сессия `-Control` в `checks/SaveCycle.ps1` дополнена контрольным `save` в изолированный профиль (без импорта и холодной загрузки), а `Get-LogExceptions` в `checks/TokenReport.ps1` разворачивает обёртку `Owlcat.Runtime.Core.Logging.Logger.Log` до первого реального фрейма стека.
- Чистый полный прогон `artifacts/scenario/fad98e14850c420a9bed6ae418c29288` (`./checks/RunToken.ps1 -SaveId BD8DB9C8…`, сборка `f16d927014eb4a4eb31ae6cdbad4aeac`, MVID `745d8f9b-4056-4980-8ff8-be03eda5ba08`) завершился со статусом `passed` за 734 с. Сессии: `control` PID 24696 (5 фоновых исключений), `grant` PID 30916 (5 исключений, новый слот `07242249…`), `reload` PID 31328 (3 исключения). Новых исключений — 0. Все 6 шагов (`control`, `initial`, `granted`, `repeated`, `reload`, `persisted`) прошли для `ruRU` и `enGB`, `localeRestored=true`, `icon=true`, 1 предмет / 1 стопка, деньги `2506608` без изменений. В `inventory.png` после холодной перезагрузки отображён 1 «Жетон исследователя» в отфильтрованном общем инвентаре. Все 29 относительных ссылок `report.md` открываются. В `PathfinderToken.zip` (SHA256 `975EBFB3…`) ровно 2 файла (`PathfinderToken/Info.json`, `PathfinderToken/PathfinderToken.dll`).
- Отдельный живой красный прогон `artifacts/scenario/e4dad693da1c46a8aaa7f063f8c81691` (`./checks/RunToken.ps1 -SaveId BD8DB9C8… -Negative -MaxAttempts 2`, сборка `d0f31441d19046b6817c600785a1b0e1`, 419 с, `control` PID 18228, `grant` PID 41412) остановился после выдачи с `assertion_failed ASSERT count expected=2 actual=1`, не повторил ошибку утверждения (1 попытка при лимите 2) и чисто откатил установку (`cleanup=true`).
- После всех запусков `Wrath.exe` закрыт, `run.json`, `Mods/PathfinderBridge`, `Mods/PathfinderToken` и их записи в `Params.xml` отсутствуют; оригинальные сейвы и Steam Cloud не изменены (ChangeNumber 336, 295 слотов). Пройдены `dotnet build -c Release`, `Client.dll test`, `ScenarioTests.ps1`, `TokenTests.ps1`, `SaveTests.ps1`. Ограничения: отображаемое `ItemEntity.Name` на текущей сборке модов содержит суффикс `[Trash]`, оба языка проверяются подстановкой `LocalizationPack` без отдельной проверки вёрстки английского UI. Следующий шаг — [04.1.1](../tasks/04.1.1.md).

## 2026-12-15 · 04.1.1–04.1.2 · Контракт MCP и защита конкурентных запросов

Реализован локальный MCP stdio-сервер и эквивалентный CLI-интерфейс [src/Mcp](../src/Mcp/Mcp.csproj) (`PathfinderMcp`, .NET 8) с контрактом в [MCP.md](MCP.md) поверх существующего исполнителя [RunToken.ps1](../checks/RunToken.ps1) (добавлен опциональный `-ScenarioId`).

- Инструменты: `pfkit_status`, `pfkit_list`, `pfkit_run`, `pfkit_wait`, `pfkit_cancel`, `pfkit_report` (строгое `additionalProperties: false`, аннотации MCP, компактные ответы без инлайнинга полных логов и сейвов).
- Запуск `RunToken.ps1` выполняется через Win32 `CreateProcessW` с `bInheritHandles = false` и `CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP` (`src/Mcp/DetachedProcess.cs`), чтобы дочерний процесс не наследовал `stdout` MCP/CLI и работал независимо от подключения клиента.
- Реестр `artifacts/mcp/runs.json` защищён межпроцессным мьютексом `Local\pfkit-mcp-*` и атомарной заменой. Реализованы идемпотентный повтор по `requestKey` (`reused=true`), отказ `conflict` при расхождении параметров, единственное владение (`busy` при активном прогоне, `artifacts/bridge/run.json` или `Wrath.exe`), защита отмены по `owner` (`forbidden`), сверка живости процесса по PID + `StartTime` (смерть исполнителя переводит прогон в `infrastructure_failed`) и проверка границ каталога/junction (`PathGuard`).
- Проверки воспроизводятся командами `dotnet build PathfinderToolkit.slnx -c Release`, `dotnet src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll test`, `./checks/McpTests.ps1`, `./checks/ScenarioTests.ps1`, `./checks/TokenTests.ps1`, `./checks/SaveTests.ps1`. Все проверки завершились с кодом 0: подтверждены паритет CLI и MCP для `passed`, `assertion_failed` (2 vs 1) и `cancelled` на изолированной фикстуре с реальным `RunToken.ps1` и на реальных отчётах этапа 03 (`fad98e14850c420a9bed6ae418c29288`, `e4dad693da1c46a8aaa7f063f8c81691`, `65da9a2fdf05444d8bf24d46ca4e5df0`, < 8 КБ), повтор, конфликт, `busy` второго MCP-клиента, запрет чужой отмены, тайм-аут `wait` без отмены, обнаружение смерти исполнителя и отклонение `../`/абсолютных путей/junction без запуска.
- Ограничения: подключение к внешнему MCP-клиенту и живой прогон в WotR с обрывом связи относятся к [04.2.1](../tasks/04.2.1.md) и [04.2.2](../tasks/04.2.2.md). Следующий шаг — [04.2.1](../tasks/04.2.1.md).

## 2026-12-15 · 04.2.1–04.2.2 · Этап 04 завершён (живая приёмка MCP в WotR)

Подключён локальный MCP-сервер `pathfinder-toolkit` в `~/.gemini/config/mcp_config.json` через [McpConfig.ps1](../checks/McpConfig.ps1) (исходный конфиг сохранён в `artifacts/mcp/config-backups/mcp_config.before.json`, сохранение прочих серверов и побайтовый откат по SHA256 проверены в [McpTests.ps1](../checks/McpTests.ps1)) и в проектный [.mcp.json](../.mcp.json).

- **Обнаружение в свежей сессии клиента (`04.2.1`):** новая независимая сессия `agy` без ручного старта сервера автоматически обнаружила все 6 инструментов `pathfinder-toolkit` (`pfkit_status`, `pfkit_list`, `pfkit_run`, `pfkit_wait`, `pfkit_cancel`, `pfkit_report`) и выполнила `pfkit_status` с остановленной игрой (`gameRunning=false`, `bridgeActive=false`).
- **Живой прогон сценария 03 с обрывом связи и отменой второго запуска (`04.2.1`–`04.2.2`):** выполнен `./checks/McpLiveAccept.ps1` (доказательства в `artifacts/mcp/live-accept-20261215-153448.json`) строго по записи `pathfinder-toolkit` из `~/.gemini/config/mcp_config.json` на копии `BD8DB9C8…`:
  - Свежий клиент #1 (`mcpPid=20860`) проверил `tools/list`, `pfkit_status`, `pfkit_list`, запустил сценарий 03 (`run1=0e01bdddca904c7bb362d618e0bcd7f1`, `runnerPid=16960`) и был жёстко убит (`HardKill`) во время загрузки WotR (`phase=control`, `wrathPid=9612`).
  - Свежий клиент #2 (`mcpPid=17440`) переподключился по `run1`, подтвердил `owner=accept-client`, `pid=16960`, `runnerAlive=true`, идемпотентный повтор `requestKey` (`reused=true` без второго запуска), 23 ожидания `pfkit_wait` с `timedOut=true` без отмены и получил `status=passed` за 617 с (`attemptCount=1`, `newExceptionsCount=0`, `cleanup=true`, новый слот `8FD52DDF…`, `PathfinderToken.zip` SHA256 `03F28A13…`, `inventory.png` визуально подтверждён).
  - Второй запуск через MCP (`run2=33106159e06942629e65fd25160f7411`, `runnerPid=22560`) отклонил отмену чужим клиентом `other-client` (`forbidden`), корректно отменился своим владельцем `accept-client` (`status=cancelled`, 65 с, `cleanup=true`). Свежий клиент #3 подтвердил отсутствие автовозобновления (`run1=passed`, `run2=cancelled`, `activeRun=null`, `gameRunning=false`, `bridgeActive=false`).
- После завершения `Wrath.exe` закрыт, `run.json`, `Mods/PathfinderBridge`, `Mods/PathfinderToken` и их записи в `Params.xml` отсутствуют; Steam Cloud не изменён (ChangeNumber 336, 295 слотов).
- Ограничения: `pathfinder-toolkit` подключён в локальный глобальный конфиг Antigravity и в проектный `.mcp.json` (для других клиентов, например Codex/Claude Desktop, можно применить `McpConfig.ps1` с их путём конфига). Следующие открытые шаги — [05.1.1](../tasks/05.1.1.md), [06.1.1](../tasks/06.1.1.md), [07.1.1](../tasks/07.1.1.md).

## 2026-12-15 · 05.1.1–05.1.3 · Первая половина этапа 05 (разбор ветки, подбор сейва, валидация рецепта)

Добавлен модуль [src/Story](../src/Story/Story.csproj) (`PathfinderStory`, .NET 8) в `PathfinderToolkit.slnx` и документация [STORY.md](STORY.md). Семантика условий (`EtudeStatus`, `FlagUnlocked`, `FlagInRange`, `QuestStatus`, `ObjectiveStatus`, `ConditionsChecker`, `EtudesSystem`, `Etude`) сверена с `$env:WOTR_DECOMPILED` и реальным `player.json`.

- **05.1.1 (`trace`):** по реальному `$env:WOTR_BLUEPRINTS` прослежена ветка `Arueshalae / Answer_0218` (`668da1b9a4aa62d40841b44ddc78c8fc` → `AnswersList_0003` → `Cue_0004` → `Dialogue_Arueshalae_Main`) с 4 обязательными условиями (включая `Not=true` на `QuestStatus`, `FlagUnlocked` и `OrAndLogic`), альтернативной `Or`-группой (`Answer_0293` / `Answer_0100_ArushaAeon`), цепочками этюдов, привязками к локациям (`DrezenCapital_Prison`, `Nexus`, `DrezenCapital_Tavern`), пометкой кодовых/отложенных проверок (`UnitClass`, `CompanionInParty`, `EtudeInvokeActionsDelayed`) как `unknown`, детекцией циклов без ложного срабатывания на общий корень DAG и двумя контрастными состояниями.
- **05.1.2 (`rank`):** на контрольных `.zks` подтверждено ранжирование точного совпадения (`01_exact.zks`, 0 расхождений) выше частичного (`02_partial.zks`, 2 расхождения), исключение самого позднего слота за необратимой развилкой (`03_late_past_fork.zks`, `past_irreversible_point`) и слота чужой кампании (`04_wrong_campaign.zks`, `campaign_mismatch`), незачёт `unknown` как совпадения (`exactMatch=false`), явная причина при отсутствии подходящей базы (`status=no_base_found`) и ранжирование реальной копии `BD8DB9C8...zks` из `artifacts/saves`.
- **05.1.3 (`validate`):** подтверждены валидный рецепт v1 (реальные GUID из `WOTR_BLUEPRINTS`, SHA256 и кампания базового сейва) и 6 отклонённых вариантов с указанием конкретного `stepId` (`conflicting_etudes` на реальной паре `AneviaAndIrabeth_Position` / `Coronation_AneviaPosition` из общей `m_ConflictingGroups` `27d10af5650a01b4d803da81799cbc86`, `conflicting_objective_outcome`, `unresolved_guid`, `dependency_cycle`, `order_violation`, `base_save_hash_mismatch`). Неизменность копии `.zks` проверена по SHA256 до и после.
- Воспроизведение: `dotnet build PathfinderToolkit.slnx -c Release`, `dotnet src/Story/bin/Release/net8.0-windows/PathfinderStory.dll test`, `./checks/StoryTests.ps1` (все с кодом 0). Ограничения: применение рецепта и проверка реплик/последствий `OnSelect` внутри запущенной WotR относятся к блоку `05.2` ([05.2.1](../tasks/05.2.1.md)–[05.2.3](../tasks/05.2.3.md)). Следующий шаг — [05.2.1](../tasks/05.2.1.md).

## 2026-12-15 · 05.2.1–05.2.3 · Этап 05 завершён (живые сюжетные сохранения в WotR)

Реализованы внутриигровой сюжетный контур [StoryProbe.cs](../src/Bridge/StoryProbe.cs) (под флагом `-pfstory`, команды `dialog_open`, `dialog_state`, `dialog_select`, `dialog_close`, проброс `answerLists`), сравнитель значимых полей [SaveComparer.cs](../src/Story/SaveComparer.cs) (`PathfinderStory.dll compare`), проверка версии игры `--game-version` в [RecipeValidator.cs](../src/Story/RecipeValidator.cs) и живой оркестратор [StoryRun.ps1](../checks/StoryRun.ps1). В [Directory.Build.props](../Directory.Build.props) отключён `EnableSourceControlManagerQueries` для совместимости MSBuild/.NET 10 SDK с SHA-256 репозиторием Git.

- **Сквозной живой прогон в WotR 2.7.0x (`artifacts/story/live-507d3b3fad25496a92538573686ac714/report.json`, 5 изолированных сессий, `exit 0`):**
  - **Префлайт (`05.2.3`):** валидный рецепт принят; версия `2.6.0-incompatible` отклонена с `game_version_mismatch`, подменённый хеш отклонён с `base_save_hash_mismatch` до первой записи; базовая копия не изменена.
  - **`positive_create` (PID `9408`, локальный сеанс):** в `Dialogue_Arueshalae_Main` выбран маршрут `Answer_0237` → `Answer_0240`, сохранена положительная копия `29AD2F39…` (`0` синтетических правок, деньги `2506608` не изменены).
  - **`negative_create_1` (`05.2.1`, PID `9164`, локальный сеанс):** через `DialogController.SelectAnswer` выбран маршрут `Answer_0237` → `Answer_0241` (`OnSelect: CompleteEtude(ArueshalaeRomance)`). После стабилизации: `Answer_0241` в `SelectedAnswers`, `ArueshalaeRomance` и `ArueshalaeRomance_Active` перешли `Playing → Completed`, активна `Cue_0243`, `Answer_0237` исчез, повторный `dialog_select Answer_0237` вернул `blocked / answer_unavailable`, сохранена отрицательная копия `482EE5F0…`.
  - **Холодные проверки (`05.2.2`):** `positive_cold_verify` (PID `23172`, локальный сеанс) и `negative_cold_verify` (PID `18308`, локальный сеанс) подтвердили одинаковый узел `AnswersList_0003` (`03ebad9587cbea0438d901a0f8df44f1`), `9` vs `8` ответов (разница строго `Answer_0237`), переход к следующему событию `Cue_0238` в положительной копии, `blocked / answer_unavailable` в отрицательной, `0` расхождений в соседних квестах (`122`) и целях (`673`), и точный список отличий `pos-vs-neg-compare.json` (5 романтических этюдов, флаг романа `5db9ec615236f044083a5c6bd3292432`, выбранный ответ и показанная реплика).
  - **Повторяемость (`05.2.3`, `negative_create_2_repeat`, PID `12328`, локальный сеанс):** независимый повтор на той же базе дал копию `E75BAFCE…`; `PathfinderStory.dll compare` подтвердил `equal=true`, `diffs=[]` по всем `4753` этюдам, `122` квестам, `673` целям и `3592` выбранным ответам при явно исключённых `10` служебных полях времени/ID.
- После всех 5 сессий `Wrath.exe` закрыт, `run.json`, `Mods/PathfinderBridge` и запись в `Params.xml` убраны; Steam Cloud не затронут (`ChangeNumber 336`, `295` слотов, SHA256 `55847DC4...`). Все 5 офлайн-наборов (`StoryTests.ps1`, `SaveTests.ps1`, `TokenTests.ps1`, `ScenarioTests.ps1`, `McpTests.ps1`) пройдены с кодом `0`.
- Воспроизведение: `./checks/StoryTests.ps1` и `./checks/StoryRun.ps1 -SaveId <64-hex-SHA256>`. Ограничения: сценарий использует базовое сохранение с активным романом Арушалай; физический даунгрейд/обновление игры в Steam не выполнялись (версия проверяется флагом `--game-version` и `menu.game`). Следующие открытые шаги — [06.1.1](../tasks/06.1.1.md) и [07.1.1](../tasks/07.1.1.md).

## 2026-12-15 · 06.1.1–06.1.3 · Первая половина этапа 06 (выбор Unity, асимметричный жетон и OMM-связь)

Добавлены зонд ресурсов [AssetProbe.cs](../src/Bridge/AssetProbe.cs) (`-pfassets`), поддержка временного OMM-мода с побайтовым откатом `OwlcatModificationManagerSettings.json` в [Bridge.ps1](../checks/Bridge.ps1), скрипты оценки Unity ([UnityEval.ps1](../checks/UnityEval.ps1), [UnityEvalInGame.ps1](../checks/UnityEvalInGame.ps1)), воспроизводимый генератор Blender ([token_asset_gen.py](../checks/token_asset_gen.py), [BuildTokenAssets.ps1](../checks/BuildTokenAssets.ps1)), OMM-сборщик ([PfKitAssetBuild.cs](../checks/unity/PfKitAssetBuild.cs), [BuildOmmPackage.ps1](../checks/BuildOmmPackage.ps1)), живая проверка связи ([TokenAssetsInGame.ps1](../checks/TokenAssetsInGame.ps1)) и документация [ASSETS.md](ASSETS.md).

- **06.1.1 (выбор Unity и сравнение с `SingingBlade`):** на независимых копиях `$env:WOTR_REFS/github/WrathModificationTemplate` (`065f139`) против WotR `2.7.0x` (`UnityPlayer 2020.3.48f1`) выбран **Unity `2019.4.26f1`**: `0` ошибок компиляции, `Owlcat/Lit supported=True`, валидный `OwlcatModificationSettings.json` (`PfKitProbe_content`, `21 771` байт) и успешное разрешение через `ResourcesLibrary.TryGetResource<GameObject>` в главном меню WotR (`PID 26900`, `144` треуг., `0.400×0.050×0.200`, `Owlcat/Lit supported=True`, `magenta=0`, снимок `artifacts/unity-eval/snapshots/omm-resource-2019.png`). В `2020.3.48f1` штатный `ProjectSetup` падает (`MemoryStream is corrupted`), а после фильтрации системных DLL (`98` сборок) записывает пустой `{}` в `OwlcatModificationSettings.json`. Параллельно проверен рантайм-путь `.obj` без Unity (`SingingBlade`-подход, `144` треуг., `runtime-obj.png`); исходный проект `SingingBlade` не изменялся.
- **06.1.2 (асимметричный жетон, UV, материал и иконка):** Blender `5.3.1` сгенерировал `ExplorerToken.obj` без `.mtl` (`130` треуг., `194` вершин/UV в `[0.02, 0.98] × [0.04, 0.96]`), текстуры `ExplorerToken_Albedo.png` и `ExplorerToken_Mask.png` (`512×512`), превью с обеих сторон (`preview-front.png`, `preview-back.png` — без зеркальности), иконку `ExplorerToken_Icon.png` (`128×128` RGBA, `7311` прозрачных / `8806` непрозрачных пикселей) и контрольный лист `icon-check-sheet.png` на светлом и тёмном фоне (`128×128` и `64×64`). В Unity `2019.4.26f1` создан отдельный `ExplorerToken.mat` (`Owlcat/Lit`) и `ExplorerToken.prefab` (`0.2400 × 0.0300 × 0.1800` м).
- **06.1.3 (постоянные GUID и связь с `PathfinderToken`):** две независимые OMM-сборки (`build-1` `219 730` Б, `build-2` `219 748` Б, `artifacts/token-omm/omm-build-report.json`) сохранили постоянные GUID (`c4e8a1b2f3d44a5e8b9c0d1e2f3a4b01` префаб, `...02` материал, `...03` префаб иконки). В `src/Token/Entry.cs` добавлен `TokenVisualComponent` с `PrefabLink` и привязка `m_Icon` из OMM-пакета (с откатом на `Agate.Icon` без OMM). В живой WotR `2.7.0x` (`PID 3488`, попытка `e88a8b12d0ef400a91dda47023076110`, MVID `6118504d-25a6-4d8d-b87c-b324aea26d84`, `artifacts/token-omm/ingame-link-report.json`) `ResourcesLibrary.TryGetResource<GameObject>` разрешил `TokenVisualComponent.Prefab.AssetId` из `PathfinderTokenAssets_content` (`130` треуг., `0.240×0.030×0.180`, `Owlcat/Lit supported=True`, `baseMap=ExplorerToken_Albedo:512x512`, `magenta=0`, снимок `explorer-token-ingame.png`), `PathfinderToken` получил иконку `ExplorerToken_Icon:128x128`, а ванильный `Agate` не изменён (`Agate:4096x4096`, `sameIcon=False`).
- После всех запусков `Wrath.exe` закрыт, `OwlcatModificationManagerSettings.json` восстановлен побайтово по SHA256, `Mods`/`Params.xml`/Steam Cloud (`Change 336`, `295` слотов) не изменены. Все регрессионные офлайн-тесты (`TokenTests`, `SaveTests`, `ScenarioTests`, `McpTests`, `StoryTests`, `Client.dll test`) пройдены с кодом `0`.
- Ограничения: у базового `BlueprintItem` нет штатного 3D-префаба на земле (`DroppedLoot` использует `DroppedLootBag`), поэтому в сцене (`06.2.1`) жетон инстанцируется отдельным объектом из `TokenVisualComponent.Prefab`. Визуальная проверка инвентаря и сцены в партии с контрольной поломкой текстуры/бандла относится к [06.2.1](../tasks/06.2.1.md) и [06.2.2](../tasks/06.2.2.md). Следующий шаг — [06.2.1](../tasks/06.2.1.md).

## 2026-12-16 · 06.2 · Жетон в области и инвентаре

[Повторение в PowerShell 7](ASSETS.md) · [Снимки](../tasks/06.2.1.md) · [Перезапуск и удаление](../tasks/06.2.2.md)

Два самостоятельных запуска WotR 2.7.0x через Steam с одной сборкой PathfinderToken (MVID d08f707c-d55c-48c3-b509-34467ad48bc0) и двумя изолированными копиями результата сценария 03. В обоих запусках до grant уже был один жетон. Проверены состав партии, область, деньги, обе локализации, неизменность количества после повторной команды и фильтр по названию. Сохранение не записывалось.

| Процесс | Кадр сцены / команда снимка инвентаря | Каталог под artifacts/token-omm |
| --- | --- | --- |
| 35136 | 1248 / 1487 | visual-fd8c7f2c5f8a4201808a5df96f973f60 |
| 25528 | 1303 / 1546 | visual-c5735609cf784257a0de83ca2668111b |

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
| 10468 | 1184 / 1424 | visual-1bd4caa8217d4850a15a8cb79621c6f3 |
| 23680 | 1338 / 1584 | visual-e871f5b741d04a52805c2cf2a70852f0 |

Оригиналы сохранений и Steam Cloud (Change 336, 295 слотов) без изменений во всех шести сессиях. Wrath закрыт, run.json отсутствует, PathfinderBridge и PathfinderToken убраны из Mods. Настройки OMM и Params.xml совпали с исходными по SHA256. В Params.xml после автоматического отката осталось только изменение LastUpdateCheck. После проверки разницы восстановлена исходная копия, версия с обновлённой датой сохранена в последнем журнале.

Итог по сравнению before.csv первого и after.csv последнего сеанса — изменились 15 файлов сторонних модов. Это четыре кэша ManyModsPerformanceFix, журналы BardBouzouki и SingingBlade, шесть файлов ToolOutput EbonsContentMod и два LocalizationPack.json (ExpandedContent, TabletopTweaks-Core). Их не откатывали. DLL и манифесты модов совпали. Пройдены TokenTests, SaveTests, ScenarioTests, McpTests (после закрытия игры), StoryTests и Client.dll test. Этап 06 закрыт. Следующий шаг — [07.1.1](../tasks/07.1.1.md).

## 2026-12-16 · [04.3.1](../tasks/04.3.1.md) · Аудит MCP

До исправления изолированный RunToken с maxAttempts=2 и первым тайм-аутом вернул через pfkit_wait статус infrastructure_failed, timedOut=false и runnerAlive=false при уже начавшейся сборке второй попытки. Исправлена публикация индекса между попытками. После повторного подключения тот же процесс дошёл до passed. В отчёте первой попытки сохранилась ошибка. Проверены также гибель процесса при наличии CANCEL, запрет запуска при сбое записи реестра, повтор после удаления копии, конфликт конфигураций и неверный SHA256.

Живая приёмка через локальную запись pathfinder-toolkit в Steam и WotR. Доказательства хранятся локально в artifacts/mcp/live-accept-20261216-181609.json.

- Сценарий 9015980f3603472095fdfb342db34443 завершился за 612 с. При жёстком обрыве stdio во время control новый клиент получил прежний PID и reused=true. Зафиксировано 22 тайм-аута ожидания без отмены. Одна попытка, passed, cleanup=true, новых исключений 0. Шесть фактических значений 0, 0, 1, 1, 1, 1 совпали с ожиданиями. Получены inventory.png и ZIP, хеш ZIP сверён с отчётом.
- Сценарий c355daca0e3d4032ac63f82e2b049aeb отклонил отмену другим владельцем (forbidden). После отмены владельцем получены cancelled и cleanup=true за 65 с. После теста нет Wrath, активного прогона, bridge/run.json и временных папок модов. Контроль оригиналов пройден, SHA256 манифеста Steam Cloud совпал, ChangeNumber 336, слотов 295.
- Полный игровой цикл начался до последних правок валидации JSON-RPC и сборки. Второй запуск собрал только Bridge и Client перед отдельной сборкой Token. Итоговая DLL прочитала оба игровых результата через status, wait и report. Повтор после ошибки и аварийное завершение исполнителя проверялись только на изолированном стенде. Конфигурация пользователя проверялась без изменения, установка и откат — на временных файлах.
- Воспроизведение из корня в PowerShell 7 — dotnet build PathfinderToolkit.slnx -c Release (0 ошибок и предупреждений), dotnet src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll test, ./checks/McpTests.ps1 (включая три отчёта этапа 03), ScenarioTests, TokenTests и SaveTests. McpConfig.ps1 verify подтвердил шесть инструментов в проектном и локальном конфигах. Для живого повтора при открытом Steam и закрытой игре запусти ./checks/McpLiveAccept.ps1 -SaveId $saveId с проверенной исходной копией по [инструкции](MCP.md). Следующий шаг — [07.1.1](../tasks/07.1.1.md).

## 2026-12-16 · [05.3.1](../tasks/05.3.1.md) · Аудит сюжетных копий

В StoryRun код выхода сравнения двух веток игнорировался. И ошибка чтения, и штатные различия давали код 1. В выдаче StoryProbe есть состояния квестов, но нет состояний всех целей. Теперь compare различает ошибку и расхождение. Сценарий сверяет хеши, квесты и цели с базой и между ветками до следующих игровых сеансов. Повтор должен совпасть по всем сравниваемым полям. При загрузке также сверяются GameId и состав группы.

Сверены Answer_0237 и Answer_0241 в локальном дампе и методы DialogController.SelectAnswer и EtudeStatus.CheckCondition в декомпиле WotR. На данных live-507d3b3fad25496a92538573686ac714 повторно проверены рецепт, исходная копия, три результата и события пяти сеансов. Герой, группа, деньги, область и ID прохождения совпали с входами. После холодной загрузки в журналах 9 и 8 ответов, целевой ответ присутствует только в положительной ветке. На 122 квестах и 673 целях во всех трёх сравнениях 0 изменений. Все 15 отличий между ветками совпали с исходным отчётом. Повтор отрицательной ветки дал 0 отличий. Новые отчёты локально в artifacts/story-tests/audit-c6816ed395b646769d3b27cc8373f59d.

Сборка dotnet build PathfinderToolkit.slnx -c Release прошла без ошибок и предупреждений. ./checks/StoryTests.ps1 прошёл, включая изменение одной цели, одинаковые ветки, отказ при повреждении архива, запрет автосохранения и записи поверх входа. Скрипты разобраны парсером PowerShell. Пять новых игровых сеансов не запускались. Для полной живой проверки см. [STORY.md](STORY.md). Следующий шаг — [07.1.1](../tasks/07.1.1.md).

## 16 декабря 2026 · 07 · Kingmaker

[Сопоставление API и инструкция](KINGMAKER.md). Сборки Bridge разделены по играм, общий Client.dll идентифицирует процесс, проверяет ответ и набор команд. В Kingmaker встроенный DefaultJsonSettings задаёт OptInContractResolver. Первые запросы теряли поля даже при смене транспорта. Оставлен исходный именованный канал с отдельным JsonSerializer. Для SavesStorageAccess.Upload указана точная сигнатура. При LoadRoutine блокируется техническая перезапись заголовка с LoadedTimes, изначально прерывавшая загрузку. Идентификаторы участников извлекаются из m_UniqueId. Неудачные прогоны в приёмку не включены.

- Пустой профиль Kingmaker 2.1.7b, PID 24296. Ноль слотов, load → empty_or_missing_dlc, grant → unsupported_command, cancel → cancelled, следующий status → menu_ready. Сейв WotR был отклонён до импорта. Повторяемый тест в SaveTests.ps1.
- PID 34568, шаблон основной кампании и область проверены до загрузки. Запрос с неверной целью заблокирован. В отдельном SaveManager при заполненном лимите выбран старейший автослот своего прохождения. Запись через SaveRoutine заблокирована. Проверка использует метаданные в памяти и не перезаписывает реальные автосейвы.
- На копии ручного сохранения квест Quest_FirstSteps остался Started. Цель Obj_1-GoOut прошла Started → Completed через QuestBook.CompleteObjective. Игра записала Manual_2_PFKITRESULT.zks. После холодной загрузки PID 33020 цель Completed, герой, партия, область, деньги и идентификатор прохождения совпали. Отчёт artifacts/kingmaker/bridge/quest-85a7c78e302845d39c5c6cb1454bb3d9.json.
- Хеши оригиналов обеих игр и файлов Steam Kingmaker по двум локальным аккаунтам совпали. Тестовые профили и кэш Areas перенесены в локальные журналы. При сохранении Bag of Tricks создал Manual_2_PFKITRESULT.xml в Mods. Файл перенесён в отчёт после проверки манифеста, повторная очистка безопасна. В SaveTests.ps1 проверен отказ при изменении XML. Исходный Params.xml Kingmaker восстановлен по хешу после сверки автоматического изменения даты и четырёх новых стандартных записей UMM. Сторонние журналы, кэши и настройки DataViewer не откатывались. KingmakerLastAzlantiPreserver требует UMM 0.33.0 и на установленной 0.32.4 не активировался. Сценарий использует обычную ручную копию.

### Возврат в WotR и закрытие 07

Без смены Client.dll (SHA256 E4D870C9…E562F75) выполнен ReadOnly-контроль WotR 2.7.0x, PID 35636. Предыдущий процесс Kingmaker 33020 вернул offline / missing, его адаптер — offline / no_session. В WotR выбран один тестовый слот, проверены герой, шесть участников, область, прохождение и деньги, получен area_ready и отказ unsupported_command на quest_complete. Отчёт artifacts/bridge/3566115c43a84e54bb6aec2b926efedb/wotr.json, рядом previous-client.json.

Итоговая сверка с началом этапа — 408 файлов с теми же путями и SHA256 (сохранения обеих игр и локальные данные Steam Kingmaker). Манифест WotR Change 336, 295 слотов, без изменения хеша. Обе игры закрыты, тестовые DLL убраны, рабочие профили архивированы, оба Params.xml совпадают с исходными. Изменения вне сохранений оставлены как есть. У Kingmaker это девять путей сторонних модов, включая настройки Bag of Tricks, DataViewer и KingmakerCPUFix, у WotR — 19 файлов кэшей, журналов, локализаций, ToolOutput и UserSettings. В логе Kingmaker также присутствует NullReferenceException в BugReportCanvas.OnEnable. Эти сторонние проблемы не входили в этап.

Сборки Client, Kingmaker и Bridge успешны. Пройдены Client.dll test, SaveTests, ScenarioTests, McpTests и TokenTests. Этапы 00–07 завершены. Новых задач в текущем плане нет.

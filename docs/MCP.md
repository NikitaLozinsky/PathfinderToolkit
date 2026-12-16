[Главная](../README.md) · [Этап 04](../stages/04-mcp.md) · [Карточка 04.1.1](../tasks/04.1.1.md) · [Карточка 04.1.2](../tasks/04.1.2.md)

# Локальный MCP-интерфейс PathfinderToolkit

Сервер `src/Mcp` (`PathfinderMcp`) предоставляет локальный транспорт **MCP stdio (JSON-RPC 2.0)** и эквивалентный локальный CLI-режим поверх существующего исполнителя [RunToken.ps1](../checks/RunToken.ps1) и каталога [artifacts/saves](../docs/SAVES.md). Диагностика пишется только в `stderr`; `stdout` в режиме `stdio` зарезервирован исключительно под фреймы JSON-RPC 2.0.

## Сборка и запуск · PowerShell 7

```powershell
dotnet build PathfinderToolkit.slnx -c Release
# Локальный MCP-сервер (stdio)
dotnet src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll --repo .
# Тот же контракт через CLI (для сверки ответов и отладки)
dotnet src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll cli pfkit_status '{}'
# Внутренние и интеграционные проверки
dotnet src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll test
./checks/McpTests.ps1
```

## Как агенту провести тест

1. Запусти Steam и закрой обычную WotR. Проверь `pfkit_status`. Если есть `activeRun`, продолжай наблюдение за ним. Если остался журнал моста без игры, сначала проверь [порядок восстановления](BRIDGE.md).
2. Вызови `pfkit_list`. Используй ID согласованной ручной копии со статусом `indexed`. Сервер проверяет SHA256, тип, версию и структуру архива. Состояние персонажа дополнительно проверяет исполнитель перед загрузкой.
3. Передай в `pfkit_run` поля `scenario="token"`, `saveId`, `owner` и новый `requestKey`. Сохрани параметры и полученный `runId`. При потере ответа повтори те же параметры с прежним ключом. Без ключа повтор после завершения запустит новый тест.
4. Вызывай `pfkit_wait` с тем же `runId`, пока статус равен `running`. После `pfkit_cancel` также дождись окончания. Поле `cancelRequested` подтверждает только запрос. Метка `owner` помогает разделять доверенных клиентов на одной машине. Она видна в статусе, а при пропуске у всех клиентов общая метка `default`.
5. Вызови `pfkit_report` без номера попытки. Для успешной проверки нужны `status=passed` и `cleanup=true`. Поле `ok` относится к вызову инструмента. С явным `attempt` поле `status` отражает результат выбранной попытки, а `runStatus` — всего сценария. До начала запрошенной попытки вернётся `not_found`.

## Инструменты и схемы

Все инструменты принимают строго описанные поля (`additionalProperties: false`). Неизвестные параметры, неверные форматы идентификаторов и попытки выйти за каталог `artifacts/` отклоняются до запуска каких-либо процессов.

| Инструмент | Назначение | Аннотации | Обязательные параметры | Необязательные параметры |
|---|---|---|---|---|
| `pfkit_status` | Состояние игры, моста и текущего/указанного прогона | `readOnly`, `idempotent` | — | `runId` (`^[a-f0-9]{32}$`) |
| `pfkit_list` | Известные сценарии и проверенные копии из `artifacts/saves` | `readOnly`, `idempotent` | — | `limit` (`1..100`, по умолч. `20`), `offset` (`>=0`, по умолч. `0`) |
| `pfkit_run` | Запуск известного сценария через внешний исполнитель | `openWorld: false` | `scenario` (`"token"`), `saveId` (`^[A-F0-9]{64}$`) | `maxAttempts` (`1..2`, по умолч. `1`), `negative` (`bool`), `requestKey` (`^[a-zA-Z0-9._-]{1,64}$`), `owner` (`^[a-zA-Z0-9._-]{1,64}$`) |
| `pfkit_wait` | Ограниченное ожидание прогресса или завершения прогона | `readOnly`, `idempotent` | `runId` (`^[a-f0-9]{32}$`) | `timeoutSeconds` (`1..30`, по умолч. `5`) |
| `pfkit_cancel` | Безопасная отмена прогона через маркер `CANCEL` | `idempotent` | `runId` (`^[a-f0-9]{32}$`) | `owner` (`^[a-zA-Z0-9._-]{1,64}$`) |
| `pfkit_report` | Компактный отчёт по завершённому или прерванному прогону | `readOnly`, `idempotent` | `runId` (`^[a-f0-9]{32}$`) | `attempt` (`1..2`, по умолч. последняя) |

### Формат ответа

Каждый вызов инструмента возвращает объект с полем `ok` (`true`/`false`), а также:
- в MCP: `structuredContent` (тот же JSON-объект) и текстовое представление в `content[0].text`; при ошибке дополнительно выставляется `isError: true`;
- в CLI: тот же канонический JSON в `stdout` (код выхода `0` при `ok: true`, `1` при `ok: false`).

Коды ошибок (`error.code`):
- `invalid_arguments` — неизвестное поле, неверный тип, диапазон или формат (`saveId`, `runId`, `requestKey`, `owner`, `timeoutSeconds`, `limit`, `offset`);
- `unknown_scenario` — сценарий вне белого списка (`token`);
- `not_found` — отсутствующий `saveId` в `artifacts/saves` или неизвестный `runId`;
- `invalid_save` — содержимое копии не совпадает с ID или архив не прошёл проверку. Повтори [импорт копии](SAVES.md).
- `invalid_registry` — повреждён реестр `artifacts/mcp/runs.json`. Перед восстановлением проверь активные процессы и журнал моста. Не стирай реестр ради повторного запуска.
- `path_violation` — ссылка/junction, небезопасный путь или выход за разрешённый каталог `artifacts`;
- `conflict` — повторный `requestKey` с отличающимися параметрами (`scenario`, `saveId`, `maxAttempts`, `negative`, `owner`);
- `busy` — уже выполняется другой прогон, активен `artifacts/bridge/run.json` или запущен процесс `Wrath.exe`;
- `forbidden` — попытка отменить чужой прогон с несовпадающим `owner`.

## Правила владения, идемпотентности и длительных операций

1. **Отделение времени жизни:** `pfkit_run` запускает [RunToken.ps1](../checks/RunToken.ps1) в отдельном фоновом процессе PowerShell 7 с явным `-ScenarioId <runId>` и сразу возвращает `runId`, `status: "running"`, `pid`, `owner`, `requestKey` и относительный путь `artifacts/scenario/<runId>`.
2. **Единственное владение:** реестр `artifacts/mcp/runs.json` обновляется атомарно под межпроцессным мьютексом `Local\pfkit-mcp-<hash>`. Одновременно может выполняться только один прогон; конкурентные вызовы получают `busy` без запуска второго процесса.
3. **Идемпотентность `requestKey`:** повторный вызов `pfkit_run` с тем же `requestKey` и идентичными параметрами возвращает прежний `runId` с флагом `reused: true`. Изменение любого параметра при том же `requestKey` возвращает `conflict`.
4. **Тайм-аут ≠ отмена:** `pfkit_wait` ограничен `1..30` секундами. При истечении времени возвращается `ok: true`, `timedOut: true` и текущее состояние прогона; сам процесс продолжает работу. Если процесс исполнителя завершился аварийно без финализации `index.json`, сервер фиксирует `status: "infrastructure_failed"` (`runner_exited_unexpectedly`), не оставляя прогон в вечном `running`.
5. **Безопасная отмена:** `pfkit_cancel` проверяет совпадение `owner` и создаёт маркер `artifacts/scenario/<runId>/CANCEL`. Существующий исполнитель дожидается завершения активной записи, закрывает игру и откатывает установку.
6. **Компактность отчётов:** `pfkit_report` возвращает краткую сводку (`status`, `source`, `expected`, `actual`, `error`, `seconds`, `cleanup`, `build`, `resultSave`, `packageHash`, `checks`, `negative`, `newExceptionsCount`, относительные пути к `report.md`, `inventory.png`, `PathfinderToken.zip` и каталогам журналов), не вставляя полные логи и сейвы в ответ.

## Подключение к локальному клиенту и живая приёмка

```powershell
# Добавить pathfinder-toolkit в ~/.gemini/config/mcp_config.json с резервной копией и проверкой протокола
./checks/McpConfig.ps1 install
./checks/McpConfig.ps1 verify
# Откат исходного конфига по SHA256
./checks/McpConfig.ps1 restore
# Проектный конфиг для клиентов, читающих .mcp.json в корне репозитория
./checks/McpConfig.ps1 verify -ConfigPath ./.mcp.json
# Живая приёмка в WotR (сценарий 03 через MCP, обрыв связи при загрузке, переподключение по runId и отмена второго запуска)
./checks/McpLiveAccept.ps1 -SaveId $saveId
```

Для живой приёмки задай `$saveId` по проверенной копии из `pfkit_list`. Клиенты с проектным `.mcp.json` должны запускать сервер из корня проекта. Перед обновлением DLL закрой запущенные серверы MCP и повтори сборку Release. Сам сценарий собирает только Bridge, Client и отдельный снимок Token.

`McpConfig.ps1 install` проверяет подключение до замены файла. Резервная копия привязана к пути конфига. Если после установки настройки изменились, скрипт сохранит их и сообщит о конфликте. Для новой установки укажи отдельный каталог `-BackupDir` и используй его же при откате.

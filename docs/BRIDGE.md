[Задача](../tasks/01.1.1.md) · [План](../ROADMAP.md)

# WotR · протокол наблюдения v1

Windows, настольное меню. Клиент создаёт для одного запроса локальный канал с доступом текущего пользователя, сверяет PID подключившегося процесса. Bridge подключается только при наличии одноразового имени из аргумента -pfkit тестового запуска. Команда status только читает. Закрытие окна UMM допускается отдельно для тестового запуска, без записи настроек. В обычном сеансе команды load и save отклоняются. С версии 0.2.0 для них предусмотрен [отдельный тестовый профиль](SAVES.md).

## Где искать признаки

- UMM 0.32.4, ModEntry.Load, OnUpdate, OnUnload. Вход Load регистрирует обработчик кадра. Состояние Unity читается только в нём.
- WOTR_DECOMPILED, Kingmaker/MainMenu.cs, строки 49–205. Awake присваивает Game.Instance.UI.MainMenu, Initialize подписывается на события, Start может пропустить меню, OnDestroy снимает ссылку. В EnterGameCoroutine (318) начинается переход и включается экран загрузки. Ссылка на объект сама по себе ничего не гарантирует.
- Kingmaker/GameStarter.cs, 415–496. После MainMenuView следуют UI_MainMenu_Scene, инициализация UI, клавиатуры и SavesStorageAccess, проверка гаммы и выгрузка стартовой сцены.
- Kingmaker.UI.MVVM._PCView.MainMenu/MainMenuPCView.cs, BindViewImplementation связывает боковую панель. MainMenuSideBarPCView.cs связывает LoadVm. У ViewBase свойство IsBinded отражает наличие модели. Проверять активность обеих частей и отсутствие известных перекрытий. Состояние меню не даёт разрешения писать профиль или загружать сохранение.

## Решение для каждого опроса

| Состояние | Кто и почему | Действие | Контроль |
|---|---|---|---|
| offline | Клиент, PID исчез | Сбросить готовность | Нет процесса |
| connecting | Клиент ждёт подключения | Повторить в пределах срока | Процесс есть, мод ещё не ответил |
| loading | Кадр, идёт старт или привязка | Ждать | Одна активная сцена недостаточна |
| blocked | Кадр, окно UMM или игры | Сообщить причину | При открытом окне не выдавать ready |
| menu_ready | Кадр, привязанное меню без известных препятствий | Проверить ещё раз | Потеря панели отменяет готовность |
| busy | Клиент уже обрабатывает запрос | Дождаться завершения | Не ставить второй запрос в очередь |
| timeout | Клиент или Bridge, срок истёк | Отбросить ответ | Просроченный ID не использовать |
| unknown | Ошибка чтения или иной контекст | Остановить автоматизацию | Исключение не равно готовности |

## Выбор игры

Клиент выбирает adapter по процессу Wrath или Kingmaker и сверяет ответ с PID, одноразовым ID запроса и SHA256 DLL. Поле game содержит версию, gameId обозначает прохождение, capabilities перечисляет команды адаптера. Для выполнения отдельных команд нужны соответствующие флаги запуска и состояние игры. Клиент и Bridge собираются вместе. См. [адаптер Kingmaker](KINGMAKER.md).

## Примеры JSON (значения сокращены)

```json
{"version":1,"adapter":"WotR","id":"a1","command":"status"}
{"version":1,"adapter":"WotR","id":"a1","state":"loading","reason":"start"}
{"version":1,"adapter":"WotR","id":"a2","state":"menu_ready","reason":"bound"}
{"state":"offline"}
```

Недоверенный ответ с другой версией, ID, PID или хешем не должен попадать в результаты. Каждая команда живёт в отдельном соединении. В работе может быть один запрос. При обрыве не переиспользовать предыдущий результат.


## Сборка и запуск

Windows, Steam с открытым клиентом, PowerShell 7. Нужны SDK .NET, целевая платформа net48, среда .NET 8 и переменная WOTR_PATH. Из корня репозитория выполнить последовательно, при ошибке остановиться.

```powershell
dotnet build src/Bridge -c Release
dotnet build src/Client -c Release
dotnet src/Client/bin/Release/net8.0-windows/Client.dll test
./checks/BridgeSmoke.ps1 -Runs 3 -IncludeOrdinary
```

Один цикл занимает порядка двух минут на этой конфигурации. Скрипт запускает реальную WotR через Steam и проверяет настольное меню. Управлять игрой во время проверки не следует. Контрольный старт ordinary устанавливает ту же DLL, пропускает аргумент сеанса и ждёт запись об отсутствии активации. Проверка заканчивается выходом из игры, а не загрузкой партии.

### Отдельные действия

- `./checks/Bridge.ps1 start` создаёт каталог для одного теста, ставит Info.json и DLL в новый каталог Mods/PathfinderBridge. Существующий каталог и открытая WotR останавливают процедуру. Сборка сама ничего не устанавливает.
- `./checks/Bridge.ps1 status` возвращает одну строку JSON. При загрузке тяжёлых модов возможны connecting и timeout/frame. Эти ответы не доказывают зависание. Подтвердить menu_ready двумя свежими кадрами.
- `./checks/Bridge.ps1 dismiss` однократно закрывает стартовое окно UMM после появления меню. Настройка ShowOnStart сохраняется. Остальные окна требуют отдельного разбора.
- `./checks/Bridge.ps1 cancel` имитирует отсоединение после отправки чтения. Ответ не переходит в следующий запрос.
- `./checks/Bridge.ps1 stop` отправляет запрос закрытия окна только проверенному процессу. Принудительного завершения нет.
- `./checks/Bridge.ps1 restore` при закрытой игре переносит тестовую установку в локальный архив и сверяет манифесты. После прерывания проверить artifacts/bridge/run.json, затем выполнить stop и restore. При конфликте сохранить изменённый файл отдельно и выяснить причину. Не удалять весь Mods.

### Что сохраняется

В artifacts/bridge каждый сеанс имеет отдельную папку. В ней находятся events.jsonl, снимки before.csv и after.csv, разница delta.csv, архив установленного Bridge и доступные логи UMM, Unity и игры. Идентификаторы сеанса и полные журналы остаются локально. Отчёт о различиях учитывает две строки при смене хеша одного пути. Сторонние моды могут обновить настройки, кэши и локализацию уже при входе в меню. Тест не откатывает их вслепую.

### Границы проверки

Клиент .NET 8 владеет серверной стороной канала для одного запроса. Mono подключается как клиент и передаёт один объект в OnUpdate. Ожидание кадра ограничено 3500 мс. При штатном отсутствии слушателя Mono может выдавать Win32Exception 2 или 231. Ответчик обрабатывает их повторной попыткой. На уровне ОС клиент сверяет PID подключившейся стороны. Хеш вычисляется по файлу DLL в каталоге мода при Load. Это не аттестация памяти процесса.

Определение menu_ready ограничено стартовым PC-меню и известными окнами. Оно не проверяет все сторонние оверлеи, состояние облака, готовность произвольного сейва или геймпадный интерфейс. Условия допуска к работе с копиями описаны в [инструкции по сохранениям](SAVES.md).

## Приёмка на установленной WotR

Проверенная версия игры 2.7.0x, UMM 0.32.4, Bridge 0.1.0.0. Решение для Rider — [PathfinderToolkit.slnx](../PathfinderToolkit.slnx). В SDK 10 оба проекта собираются одной командой `dotnet build PathfinderToolkit.slnx -c Release`.

| PID | Два подтверждения меню, кадры | Кадр после отмены | Поток Unity | После выхода |
|---|---|---|---|---|
| 33784 | 450, 458 | 676 | 1 | offline |
| 26416 | 325, 356 | 398 | 1 | offline |
| 6244 | 323, 354 | 395 | 1 | offline |

Во всех трёх случаях начальное окно UMM давало blocked/umm. Команда dismiss закрыла только его. Сборка имела SHA256 `44D3A0D8…`. Для проверки локальных журналов этих трёх запусков используется `./checks/BridgeReport.ps1 -ProcessIds 33784,26416,6244 | Format-Table`. Поле Errors считает совпадения с ошибками Bridge, а не все предупреждения других модов. После нового теста передайте его PID. Без фильтра отчёт включает и ранние неудачные эксперименты.

## Снимок юнитов области WotR

Команда `area_units` доступна через [Bridge.ps1](../checks/Bridge.ps1) при загруженной изолированной копии в состоянии area_ready. Наличие команды проверяйте в capabilities. [AreaProbe](../src/Bridge/AreaProbe.cs) читает данные в главном потоке из Game.LoadedAreaState.AllEntityData, выбирая UnitEntityData основной и дополнительных сцен области. Внешний клиент получает значения одного кадра. Персонажи из других хранилищ, декорации и объекты карты вне этой выборки.

```powershell
$first = ./checks/Bridge.ps1 area_units | ConvertFrom-Json
$first.units.items | Format-Table guid, instance, active, x, y, z, orientation
if ($first.units.next) {
    $next = ./checks/Bridge.ps1 area_units -Arg $first.units.next | ConvertFrom-Json
}
if ($first.units.items.Count) {
    $id = $first.units.items[0].instance
    ./checks/Bridge.ps1 area_units -Arg "get|$($first.units.snapshot)|$id"
}
```

- area — GUID загруженной области. units.frame — кадр снимка, frame — кадр обработки запроса. units.total показывает количество собранных строк. До 32 строк на странице и до 2048 в снимке. units.next передаётся без изменения.
- guid — Blueprint.AssetGuid, instance — UniqueId, x/y/z — Position, orientation — угол Orientation в градусах, active — IsInGame, playerFaction — IsPlayerFaction. Активность не гарантирует видимость или возможность разговора.
- При units.issue проверка частичная. skipped учитывает пропуски из-за отсутствия идентичности или ошибки чтения. snapshot_limit означает обрезку выборки. В issue передаётся последняя причина.
- Запрос без аргументов создаёт новый снимок и заменяет предыдущий. Обращение по экземпляру читает зафиксированную строку. Для повторного измерения запросите новый снимок. После замены снимка, смены объекта области или игрока, перезапуска игры старая ссылка отклоняется с blocked/stale_snapshot. Отдельно обрабатываются invalid_area_request, instance_missing и ambiguous_instance.

Для приёмки соберите Bridge и Client в Release, выберите SHA-256 ручной копии WotR с двумя активными NPC одного типа и выполните `./checks/SaveCycle.ps1 -SaveId $id -ReadOnly -AreaUnits`. Сценарий дважды запускает игру, читает страницы, проверяет точечный запрос и отказ по старой ссылке, сверяет исходные сохранения и облачный профиль. Локальные ответы записываются в events.jsonl каждой сессии.

## Группа и резерв WotR

В изолированной сессии после area_ready выполните в PowerShell

```powershell
$state = ./checks/Bridge.ps1 party_state | ConvertFrom-Json
$state.partyIssues
$state.roster | Format-Table role, name, guid, instance, handSet
$member = $state.roster | Where-Object role -eq party | Select-Object -First 1
$member.equipment | Format-Table slot, occupied, guid
```

- `party` хранит состав походного отряда из PartyCharacters. В `roster` указаны фактическая группа Player.Party (hero, party) и резерв RemoteCompanions (reserve) без питомцев. В столице составы могут различаться. `portraits` содержит идентификаторы персонажей с активных портретов панели ПК без питомцев.
- `guid` обозначает тип блюпринта. Для сопоставления сохранённого персонажа используйте пару `gameId` и `instance` (UniqueId), при пересоздании экземпляра ID может измениться. По instance можно найти юнита в снимке area_units, если он есть в области. Ссылка с units.snapshot действует только для конкретного снимка. PID, кадр и id запроса для сравнения персонажей не подходят.
- `handSet` и номера наборов оружия и быстрых слотов начинаются с нуля. В equipment отражены слоты UnitBody.EquipmentSlots, включая запасное оружие. occupied=false означает пустой слот, null означает неизвестное состояние. У занятого слота guid указывает на блюпринт вещи. Общий инвентарь сюда не входит.
- Непустой `partyIssues` означает частичный результат. При недоступной панели portraits остаётся null. При ошибке чтения резерва нельзя заключать, что он пуст.

Для приёмки соберите Bridge и Client в Release. Выберите ручную копию вне столицы с активным и резервным спутниками. Команда `./checks/SaveCycle.ps1 -SaveId $id -ReadOnly -PartyState` сверяет сохранение, группу и портреты, проверяет экипировку и пишет локальный отчёт в `artifacts/bridge/<сеанс>/party-state.json`. Частичный результат сохраняется и не проходит приёмку.

## Снимки найма

У area_units.items и party_state.roster поле `originalGuid` соответствует UnitEntityData.OriginalBlueprint. Поле `guid` остаётся текущим Blueprint. При PretendUnit они могут различаться. Отсутствующий originalGuid в старом отчёте означает неизвестное значение. Для определения членства нужны роль и идентификатор экземпляра.

Параметр `-RecruitmentSnapshot` у SaveCycle требует `-ReadOnly`. Он допускает одиночного героя и пустой резерв, сверяет состав и портреты по сохранению, затем читает все страницы area_units. В отличие от теста -AreaUnits здесь не нужны два одинаковых NPC. Файлы party-state.json и area-state.json фиксируют последовательные кадры одной сессии, а не один атомарный снимок. При переходе в другую область или неполном ответе остановите сравнение. [Пример найма и команды](TEST_COMPANION.md).

## Снимок загруженного блюпринта WotR

Команда `blueprint_state` доступна в изолированном сеансе WotR (`menu_ready` или `area_ready`). Аргумент — нормализованный 32-символьный шестнадцатеричный GUID; некорректный аргумент отклоняется с `blocked/invalid_blueprint_request`, неизолированный сеанс — с `blocked/isolation_required`. [BlueprintProbe](../src/Bridge/BlueprintProbe.cs) в главном потоке читает запись `BlueprintsCache.m_LoadedBlueprints` (`inPack`, `wasLoaded`), вызывает `ResourcesLibrary.TryGetBlueprint`, собирает проверяемые доказательства происхождения (`pack_offset`, `in_memory_cache_entry`, `omm_blueprint`, `omm_patch`, нестандартные сборки типа/компонентов/элементов) и сериализует объект безопасным сериализатором, совместимым с `.jbp`.

```powershell
$snap = ./checks/Bridge.ps1 blueprint_state -Arg '5f5ae4248e3d2bb479007ac219a8e3c2'
$snap | Set-Content artifacts/blueprint-diff/sample.snapshot.json -Encoding utf8
py -3.13 -B src/Metadata/blueprint_diff.py artifacts/blueprint-diff/sample.snapshot.json --expected-game-version 2.7.0x
```

- [blueprint_diff.py](../src/Metadata/blueprint_diff.py) сопоставляет поля (`--fields` для выборки), компоненты и ссылки `!bp_` с локальным дампом через индекс формата 2 ([BLUEPRINTS.md](BLUEPRINTS.md)). При конфликте (несовпадение версии, неполный снимок, неоднозначный GUID или устаревший индекс при `--verify-index`) вывод останавливается с `status=conflict` и кодом выхода `2`.
- Встроенная нормализация учитывает только подтверждённые отличия сборки `blueprints-pack.bbp`: служебные поля редактора (`m_OwnerString`, `m_OwnerPropertyPath`, `m_JsonPath`, `Shared.assetguid`, `PrototypeLink` компонентов, `m_Overrides`, `ResourceAssetIds`) и разворот `LocalizedString.Shared.stringkey` в `m_Key`. Список нормализованных путей сохраняется в `normalizedEditorFields`.
- Атрибуция строится только по доказательствам среды выполнения (`omm_blueprint`, `omm_patch`, сборка модового типа/компонента/элемента). Изменения ванильных полей без доказательств получают `attribution=unknown`; поля `loadedUmmMods` и `loadedOmmMods` выводятся отдельно в `sessionContext` и не используются для предположений.
- Офлайн-проверка: `py -3.13 -B checks/BlueprintDiffTests.py`. Живая приёмка на изолированной копии: `./checks/BlueprintDiffLive.ps1 -SaveId $saveId -TokenAttempt $attempt` (контроль `Citrine`, временный OMM-патч `Bloodstone`, новый объект `PathfinderToken`, неатрибутированные правки `Bless`/`WeaponFocus`, отсутствующий GUID и отказ по конфликту версии).

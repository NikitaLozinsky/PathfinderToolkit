[Этап 8](../stages/08-scenarios.md) · [Копии](SAVES.md) · [Мост](BRIDGE.md)

# Проверки состояния WotR

[Рецепт v1](../recipes/recipe.schema.json) описывает шаги, [запрос](../recipes/request.schema.json) привязывает ревизию, копию, ожидания и тайм-аут. В репозитории все примеры вымышлены. Локальные данные держи в artifacts. Сценарий token и формат сюжетных рецептов не меняются.

## Контракт

- Один файл JSON UTF-8 размером до 64 КиБ на рецепт или запрос. ID состоит из 1–64 строчных латинских букв, цифр, дефисов и подчёркиваний, начинается с буквы. Регистр канонический. ID token занят. У каждого шага уникальный ID в рамках рецепта. Имена полей и значения чувствительны к регистру. Повторы и лишние поля запрещены.
- От 2 до 32 шагов выполняются по порядку. inspect создаёт снимок с ID шага. assert читает поле снимка from и сравнивает с параметром values по имени из equals. Ссылка допустима только на более ранний inspect. Нужна хотя бы одна проверка. Набор параметров точный. Ожидания выбирает автор до чтения снимка. Выражений, вызова кода и подстановки фактического ответа нет.
- revision и saveId — SHA256 исходных байтов рецепта и копии в верхнем регистре. version равна 1 в обоих файлах. timeoutSeconds от 1 до 600 секунд на прогон. В v1 доступны только чтение и равенство. Боевые действия потребуют отдельно разрешённых операций и проверок адаптера.

| Поле | Тип и источник |
|---|---|
| party.count | Целое от 0 до 2147483647. Длина массива party без вычитания героя |
| money | Целое от 0 до 9223372036854775807. Значение money |
| heroId | Непустая строка до 128 символов. Идентификатор героя |
| area | Непустая строка до 128 символов. Идентификатор области |

Сравнивай числа без преобразования в строки, идентификаторы посимвольно. Отсутствие поля означает ошибку чтения. Ноль допустим.

## Контрольные примеры

1. [Размер партии](../recipes/examples/party-size.json) и [запрос](../recipes/requests/party-size.json). Ответ inspect с party равным ["a","b","c","d","e","f"] даёт успех. Если в массиве пять участников, snapshot получен, check-count останавливает прогон с expected 6 и actual 5.
2. [Герой и область](../recipes/examples/hero-area.json) и [запрос](../recipes/requests/hero-area.json). При heroId равном hero-example и area из 32 букв a проходят check-hero и check-location. Другая область при верном герое даёт первое расхождение в check-location. Оба шага используют один снимок.

Отрицательные входы проверяют [версию](../recipes/invalid/version.json), [повтор ID](../recipes/invalid/duplicate.json), [тип](../recipes/invalid/type.json) и [ссылку вперёд](../recipes/invalid/forward.json). Уникальность ID, порядок ссылок, привязку типов и состояние копии дополнительно проверяет код.

## Предварительная проверка без запуска игры

Из корня проекта собери PathfinderMcp и положи рецепты в каталог. Команды ниже сохраняют уже существующие файлы. Запросы и ошибочные примеры держи вне каталога.

~~~powershell
dotnet build src/Mcp -c Release
$dll = 'src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll'
$dir = 'artifacts/recipes/catalog'
New-Item -ItemType Directory -Force -Path $dir | Out-Null
foreach ($file in Get-ChildItem recipes/examples/*.json) {
    if (!(Test-Path "$dir/$($file.Name)")) { Copy-Item -LiteralPath $file.FullName -Destination $dir }
}
dotnet $dll recipes list
dotnet $dll cli pfkit_list '{}'
~~~

Выбери SHA256 ранее подготовленной ручной копии основной кампании WotR из artifacts/saves. Ниже для примера используется переменная $saveId с этим хешем. Рецепт и запрос должны совпадать по ревизии. После осознанного изменения рецепта возьми его новую revision из recipes list.

~~~powershell
$request = Get-Content recipes/requests/party-size.json -Raw | ConvertFrom-Json
$request.saveId = $saveId
$request.values.count = 6
$json = $request | ConvertTo-Json -Compress
$result = dotnet $dll recipes preview $json | ConvertFrom-Json
if ($LASTEXITCODE) { throw $result.message }
$result.plan.recipe.steps | Format-Table
dotnet $dll recipes verify $json $result.fingerprint
~~~

preview возвращает связанный план и его fingerprint. verify заново проверяет каталог, копию, значения и отпечаток. Изменившиеся входы требуют нового просмотра. Проверка каталога целиком останавливается на некорректном JSON или повторе ID. Из запроса нельзя выбрать путь к файлу. Поддерживается профиль WotR основной кампании с CompatibilityVersion 2. Проверки реального процесса, возможностей адаптера и готовности области перечислены в verifyAtRuntime и выполняются только при подключении к игре.

Для автономной проверки после сборки запусти [RecipeTests.ps1](../checks/RecipeTests.ps1). Два плана и сводка отказов останутся в отдельной папке artifacts/recipes/preflight. Эти команды не создают runId, не запускают игру и не подтверждают совпадение значений в игре.

## Запуск через CLI и MCP

Нужны PowerShell 7.5 или новее, .NET 8, запущенный Steam и свободная WotR. Используй проверенную ручную копию. Перед первым запуском выполни предварительную проверку выше и собери Bridge и Client. Оба рецепта используют одну сборку. Запуск может занять несколько минут, особенно с модами. Не запускай вторую игру и не управляй окном во время теста.

~~~powershell
dotnet build src/Bridge -c Release
dotnet build src/Client -c Release
$runArgs = Get-Content recipes/requests/party-size.json -Raw | ConvertFrom-Json -AsHashtable
$runArgs.saveId = $saveId
$runArgs.scenario = 'recipe'
$runArgs.requestKey = [guid]::NewGuid().ToString('N')
$runArgs.owner = 'local'
$runArgs.timeoutSeconds = 600
$runArgs.values['count'] = 6
$runArgs.preview = $true
$preview = dotnet $dll cli pfkit_run ($runArgs | ConvertTo-Json -Compress) | ConvertFrom-Json
if (!$preview.ok) { throw $preview.error.message }
$preview.data.plan.recipe.steps | Format-Table
~~~

Сверь ожидаемое число с целью теста. Для самостоятельного запуска после просмотра используй тот же объект.

~~~powershell
$runArgs.Remove('preview')
$start = dotnet $dll cli pfkit_run ($runArgs | ConvertTo-Json -Compress) | ConvertFrom-Json
if (!$start.ok) { throw $start.error.message }
$id = $start.data.runId
do {
    $wait = dotnet $dll cli pfkit_wait (@{runId=$id;timeoutSeconds=15} | ConvertTo-Json -Compress) | ConvertFrom-Json
    if (!$wait.ok) { throw $wait.error.message }
} while ($wait.data.status -eq 'running')
$report = dotnet $dll cli pfkit_report (@{runId=$id} | ConvertTo-Json -Compress) | ConvertFrom-Json -Depth 16
if (!$report.ok) { throw $report.error.message }
$report.data | Select-Object status,cleanup,error
$report.data.checks | Format-Table id,field,expected,actual,status
~~~

В MCP передавай те же поля через [инструменты pfkit](MCP.md). Если клиент потерял ответ, повтори исходный запрос с тем же ключом. Для другого ожидания или независимого повтора нужен новый ключ. Для отмены передай runId и тот же owner в pfkit_cancel и дождись итогового отчёта. Время безопасного завершения и сверки хешей добавляется к тайм-ауту. Папка artifacts/scenario/<runId> содержит запрос, план, атомарный index.json и отдельные отчёты по попыткам.

### Следующая проверка

Скопируй party-size.json под новым именем и смени id. Для проверки денег замени поле на money и имя параметра equals на coins. В запросе укажи новый recipeId, соответствующую revision из recipes list и целое values.coins. Для проверки второго значения добавь следующий assert со своим id. Чтобы получить новый снимок, добавь inspect и ссылайся на него через from. Дополнительные поля, которых ещё нет в Wire, и новые действия требуют изменения моста, списка разрешённых операций и отдельной проверки безопасности.

### Воспроизведение приёмки

- [Проверки шагов](../checks/RecipeStepTests.ps1) выполняются без игры. [Проверки каталога](../checks/RecipeTests.ps1) используют временный каталог.
- [Живая серия](../checks/RecipeLive.ps1) запускается через `./checks/RecipeLive.ps1 -SaveId $saveId`. Ожидания фиксируются из копии до загрузки. Серия включает два рецепта в обоих клиентах, ошибку, повтор после потери клиента, отмену при загрузке и старый сценарий token. Для отдельного испытания укажи, например, `-Cases party-cli`. Только сценарий token выдаёт предмет и создаёт новый слот в своём изолированном профиле.
- Контролируй итоговый статус и cleanup. Bridge сверяет оригиналы и локальный манифест Steam. Различия файлов модов сохраняются в delta.csv. Изменение DLL, Info.json, каталогов тестовых модов или неожиданный слот в рецепте считается ошибкой. При незавершённом восстановлении сначала изучи журнал и [правила Bridge](BRIDGE.md).

При проверке token на копии с именем PFKITRESULT игра может выбрать имя PFKITRESULT 1. Допустимый выход в таком случае — новый файл Manual_*_PFKITRESULT_1.zks в изолированном профиле. Такой случай проверен в живой серии [08.3.1](../tasks/08.3.1.md).

## Рецепты v2 для внешних модификаций WotR

Отдельный [режим `combat`](COMBAT.md) использует тот же `pfkit_run`, проверку DLL и `pfkit_report`. Для него обязательны `requestKey` и одна попытка. Разрешены только `ability.use` либо `level.read` и следующий `verify`. Смешивать их с обычными шагами, переходами и записью копии нельзя.

[Схема рецепта v2](../recipes/recipe-v2.schema.json) и [схема запроса v2](../recipes/request-v2.schema.json) расширяют `RecipeCatalog`, `RunRecipe.ps1` и MCP для проверки произвольных внешних UMM-модов без переписывания Bridge и без произвольного C#. Рецепты v1 сохраняют полную обратную совместимость.

- **Привязка внешнего мода (`targetMod`):** `modId`, `assemblyName` (по умолчанию `<modId>.dll`), `expectedVersion`, `staticCheck`, `allowReview`, `checkLogs`. Машинно-зависимые пути (например `projectDir`, `projectFile`, `buildBeforeRun`, `packageDir`, `baselineSession`) хранятся локально в `artifacts/recipes/mods/<modId>.json` и не передаются через MCP. Если `buildBeforeRun: true`, сборка/деплой (включая цели вроде `DeployMod`) выполняется до `Bridge.ps1 start`, не нарушая сверку `before.csv` / `after.csv`.
- **Preflight и контроль загрузки:** перед запуском WotR исполнитель читает MVID и SHA-256 DLL через `PEReader` (без загрузки сборки) и запускает `src/Metadata/modcheck.py` (сохраняя `static.json`). При `menu_ready` каждой игровой сессии команда Bridge `mod_state` сверяет `active`, `version` и `mvid` загруженного модуля и записывает `build-check.json`. После завершения каждой сессии запускается `src/Metadata/logcheck.py` и проверяется `cleanup=true`.
- **Композируемые шаги (`steps`, от 2 до 64):**
  - `inspect` — снимок партии/области (как в v1);
  - `inspect_unit` — адресный снимок юнита (`unit_state`) по `selector` (`role`, `instance`, `fromInstance`, `blueprintGuid`, `raceGuid`, `index`): возвращает `raceGuid`, `portrait` (данные юнита и фактический спрайт `PartyCharacterPCView`), активные `buffs` и `activatableAbilities` (`isOn`, `isStarted`, `isAvailable`, `iconName`, `isCustomIcon`, `iconId`);
  - `inspect_ui` — снимок HUD/UI-элементов (`ui_probe`) по `selector` (`name`, `namePrefix`, `path`, `component`, `includeInactive`, `overlapWith`, `limit`): возвращает `matchedCount`, разрешение экрана, `cursorResize`, выделенного юнита, а для первого совпадения (`ui.first.*`) — `RectTransform` (`width`, `height`, `sizeDeltaX/Y`, `anchoredX/Y`, экранные координаты), `siblingIndex`, `canvasScaleFactor`, `canvasRenderMode`, `ScrollRect`/`Scrollbar`, счётчики `MaskableGraphic` (`totalGraphics`, `maskableTrue`, `maskableFalse`), состояние `ActionBarGroupPCView` (`groupType`, `visibleState`, `slotCount`) и площадь перекрытия `overlapsTarget`/`overlapArea`;
  - `act` — разрешённые типизированные игровые операции через `Control` (`ability_toggle`, `camera_focus`, `camera_reset`);
  - `ui_act` — безопасные типизированные UI-операции через `Control` (работают также на паузе и в бою): `drag` (полная цепочка `Enter → Down → BeginDrag → Drag*N → EndDrag → Up → Exit` с `GraphicRaycaster` и гарантированным снятием указателя при отмене/тайм-ауте), `scroll`, `actionbar_group` (`Spell`/`Ability`/`Item`, `SetVisible`), `select_unit` (`world`/`portrait`) и `set_resolution` (с автоматическим откатом при выходе);
  - `mod_toggle` — переключение UMM-мода в рантайме (`ModEntry.Enabled` + `ModEntry.Active` на главном потоке Unity; `PathfinderBridge` защищён от отключения);
  - `screenshot` — снимок экрана в `attempt-N/screenshots/<stepId>.png`;
  - `save_and_reload` — сохранение в изолированный слот (без `+1` монеты за счёт флага `-pfrecipe`), чистый откат первой сессии, холодный перезапуск WotR, повторная проверка `mod_state` и загрузка нового слота (до 2 раз на рецепт);
  - `assert` — строгие типизированные проверки по любому раннему `inspect`/`inspect_unit`/`inspect_ui`/`act`/`ui_act`/`mod_toggle`: `equals`, `equalsValue`, `notEquals`, `notEqualsValue`, `equalsRef`, `notEqualsRef`, `greaterThanValue`, `lessThanValue`, `greaterThanRef`, `lessThanRef`, `nonEmpty`.
- **Эталонные пилоты:**
  - `KitsunePortrait`: обезличенные шаблоны [kitsune-portrait.json](../recipes/v2/kitsune-portrait.json) (ГГ-кицунэ: начальный снимок, смена формы в человека, проверка баффа/портрета/кастомной иконки/UI, возврат в лису, цикл `save_and_reload` в человеческой форме) и [kitsune-nenio-icons.json](../recipes/v2/kitsune-nenio-icons.json) (Ненио), запросы в `recipes/v2/requests/`.
  - `AbilityPanelResize`: обезличенный UI-шаблон [ability-panel-resize.json](../recipes/v2/ability-panel-resize.json) (одиночный выбор героя, открытие панели `Ability`, инспекция 8 UI-объектов мода, масок `maskableFalse`, перекрытия с `KineticBurnPCView`, `drag` ресайз вправо и обратно с проверкой ширины и освобождения курсора, `scroll`, `select_unit` через `world` для проверки `SelectionSyncPatch`, и `mod_toggle off -> on`) и запрос [ability-panel-resize.json](../recipes/v2/requests/ability-panel-resize.json). Для отрицательного контроля передайте неверное значение `values.expected_unmasked_graphics` (или `values.expected_fox_portrait` для `KitsunePortrait`) с новым `requestKey` — прогон остановится на проверяемом шаге со статусом `assertion_failed` и `cleanup=true`.

# Проверка способности и повышения уровня в WotR

[Рецепты](RECIPES.md) · [MCP](MCP.md) · [Профили классов](CLASS_LAB.md) · [Границы изоляции](DESIGN.md)

Для боевого опыта подготовьте одну ручную копию основной кампании WotR, на которой персонаж уже достаёт цель с места. Для выдачи особенности нужны две копии одного прохождения до и после штатного повышения. Команды ниже выполняются из корня проекта в PowerShell 7. Требуются [локальные инструменты](TOOLS.md) и UMM. Закройте обычную игру. Сначала проверьте отсутствие активного запуска и незавершённого восстановления. Не подменяйте каталог сохранений, не копируйте туда исходники теста.

## Выбор исходного состояния

- В `pfkit_list` выберите доступную копию по SHA-256, а не по отображаемому имени. Тестовые файлы лежат в `artifacts/saves/`. Перечень на этой машине включает исходный Midnight `CF364864…`. В исходной позиции требуется подход. Для этой конкретной сцены `./checks/CombatFixture.ps1 -SaveId $sourceId` выполняет отдельную прогулку средствами игры, сверяет отсутствие расхода и сохраняет **новую** копию. Хеш появится в строке PASS. Не запускайте подготовку, если подходящая копия уже есть.
- Готовая копия для трёх опытов ниже — `07678B8BBB86C1D8C32A6FF95EAB65257AAFDA7BC392EB963930109D9CCF6413`. Она проверена на WotR 2.7.0x и не входит в репозиторий. Наличие конкретного NPC, экипировка и число ячеек зависят от копии. На другом прохождении снимите свои данные и измените локальную копию рецепта. При смене области или загрузке обновите ID экземпляров.
- Для осмотра без приказов запустите `./checks/SaveCycle.ps1 -SaveId $sourceId -ReadOnly -Drive lab`. В другом терминале для исходного Midnight вызовите `./checks/CombatRead.ps1 -SaveId $sourceId`. Для своей сцены передайте в MCP `combat_state` ключ `session`, текущую `area`, новый `actionId` и `query` с `actorGuid`, при необходимости с `actor`, `targetGuid`, `target`, `ability`, `book`, `meta`, `variant`. Смотрите внутренние `ok` и `reason`, а также идентичность экземпляра, дальность, источник, ресурс и варианты. Не выбирайте первый результат из нескольких. Пример сверки `expect` есть в [профилях](../recipes/combat/midnight-profiles.json). После чтения создайте пустой файл `artifacts/bridge/<session>/STOP` для своей сессии и дождитесь восстановления до запуска рецепта.

## Быстрый опыт без стороннего мода

Используйте неизменённый [пример временного бонуса](../recipes/combat/v2/combat-accuracy.json). Копируйте только отсутствующие файлы. Если в каталоге уже есть отредактированный рецепт, разберите различия и задайте другой ID для отдельного опыта.

~~~powershell
$ErrorActionPreference = 'Stop'
foreach ($project in 'Bridge','Client','Mcp') {
    dotnet build "src/$project" -c Release
    if ($LASTEXITCODE) { throw "Build failed $project" }
}
$dll = 'src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll'
$catalog = 'artifacts/recipes/catalog'
New-Item -ItemType Directory -Path $catalog -Force | Out-Null
foreach ($template in Get-ChildItem recipes/combat/v2 -Filter '*.json') {
    $target = Join-Path $catalog $template.Name
    if (!(Test-Path -LiteralPath $target)) { [IO.File]::Copy($template.FullName, $target) }
}
~~~

Команду `cli` и инструмент MCP можно менять местами. Ниже используется тот же JSON аргументов. Для второй копии при `level.read` укажите `$values = @{after_save_id=$afterId}` и хеш **до** повышения в `$saveId`.

~~~powershell
$dll = 'src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll'
function Invoke-CombatTool($Name, $Body) {
    $json = $Body | ConvertTo-Json -Depth 12 -Compress
    $answer = dotnet $dll cli $Name $json | ConvertFrom-Json -Depth 32
    if (!$answer.ok) { throw ($answer.error | ConvertTo-Json -Compress) }
    $answer.data
}
$saveId = '07678B8BBB86C1D8C32A6FF95EAB65257AAFDA7BC392EB963930109D9CCF6413'
$recipeId = 'combat-accuracy'
$values = @{}
$spec = (Invoke-CombatTool pfkit_list @{}).recipes | Where-Object id -CEQ $recipeId
if ($spec.mode -cne 'combat' -or $spec.version -ne 2) { throw 'Check recipe catalog' }
$request = @{
    scenario='recipe'
    version=2
    owner='combat_lab'
    requestKey=[guid]::NewGuid().ToString('N')
    recipeId=$recipeId
    revision=$spec.revision
    saveId=$saveId
    values=$values
    timeoutSeconds=900
    maxAttempts=1
}
$preview = Invoke-CombatTool pfkit_run ($request + @{preview=$true})
$preview.plan | ConvertTo-Json -Depth 15
~~~

Сверьте план, сборку и ожидания. Перед запуском сохраните точное тело команды в локальный файл, чтобы не потерять ключ при обрыве.

~~~powershell
$requestPath = "artifacts/recipes/request-$($request.requestKey).json"
$request | ConvertTo-Json -Depth 12 | Out-File -FilePath $requestPath -NoClobber
$run = Invoke-CombatTool pfkit_run $request
$id = $run.runId
$id
do {
    $wait = Invoke-CombatTool pfkit_wait @{runId=$id;timeoutSeconds=15}
} while ($wait.status -eq 'running')
$report = Invoke-CombatTool pfkit_report @{runId=$id}
$report | Select-Object status,cleanup,error
$report.combat | ConvertTo-Json -Depth 8
$report.files
~~~

При обрыве перечитайте файл через `Get-Content -Raw $requestPath | ConvertFrom-Json -AsHashtable` и снова передайте тот же объект в `pfkit_run`. Повтор вернёт уже зарегистрированный `runId`. Новый ключ запускает отдельный опыт. Для отмены используйте `Invoke-CombatTool pfkit_cancel @{runId=$id;owner=$request.owner}`. Дождитесь терминального статуса и `cleanup=true`. У отменённого после начала приказа исход может быть неизвестен. Сначала проверьте журнал, прежде чем делать вывод об эффекте.

## Что менять в локальном рецепте

В [схеме v2](../recipes/recipe-v2.schema.json) режим `combat` допускает ровно два шага. Сначала `ability.use` или `level.read`, затем `verify`. Любое изменение ожиданий меняет SHA-256 всего файла. Обновите `revision` по каталогу и создайте новый ключ. Пересобирать Bridge для смены рецепта не требуется.

| Задача | Образец | Проверка |
|---|---|---|
| Бонус к атаке | [combat-accuracy](../recipes/combat/v2/combat-accuracy.json) | `actorGuid` и `ability` определяют источник. Сверяются один экземпляр, ранг, `descriptor=Insight`, длительность в игровых секундах, расход пула, прирост и снятие. Из однотипных положительных бонусов действует максимальный. |
| Огонь | [combat-fireball](../recipes/combat/v2/combat-fireball.json) | `book` и `meta` различают версии. Прицеливание в землю у выбранной цели. Отдельно сверяются сосед, сопротивление магии, спасбросок, части урона на d6, временные и обычные HP, стоимость ячейки спонтанного заклинателя. `requireDamage=false` допускает доказанное уклонение. |
| Способность мода | [combat-cinder](../recipes/combat/v2/combat-cinder.json) | Тот же проверяющий код. `fromAbility` задаёт исходное заклинание для конверсии. Пример наносит 3d6+2, отдельно проверяется вклад предмета. `requireDamage=true` требует реального урона. |
| Выдача на уровне | [combat-mutation](../recipes/combat/v2/combat-mutation.json) | Заранее поднимите уровень через [class_level](CLASS_LAB.md) за заработанный опыт. Задайте `prior`, `excluded`, `grant`, `progression`, точные класс, архетипы и уровень N. В двух процессах сверяются N−1 и N, происхождение и единственность выдачи, исключается предмет. Сам рецепт уровень не повышает. |

**Привязка DLL.** Укажите в `targetMod` идентификатор UMM и версию. Проверьте статический отчёт. `allowReview` допускает предупреждения к ручному разбору, статус fail блокирует старт. Локальная [привязка](RECIPES.md) задаёт отдельно сборку, с которой сравнивать активную DLL, и необязательный `baselineSession` для сравнения журналов. Не подставляйте случайную контрольную сессию. При `buildBeforeRun=false` исполнитель ничего не устанавливает.

Для воспроизведения примера соберите `dotnet build checks/CombatMod -c Release`. После успешной сборки при закрытой игре поместите копию `Info.json` и `PfKitCinder.dll` из `checks/CombatMod/bin/Release/net48` в **новую** папку `$env:WOTR_PATH/Mods/PfKitCinder`. Если путь занят, остановитесь и сверьте содержимое. Создайте локальный файл `artifacts/recipes/mods/PfKitCinder.json`, сохранив прежнюю привязку, если она была.

~~~json
{
  "modId": "PfKitCinder",
  "projectDir": "checks/CombatMod",
  "packageDir": "checks/CombatMod/bin/Release/net48",
  "buildBeforeRun": false
}
~~~

Выберите `combat-cinder` в примере выше. Образец [PfKitCinder](../checks/CombatMod/Entry.cs) включает конверсию только в изолированном процессе рецепта. До загрузки сохранения сравниваются данные сборки из PE и `mod_state` активного мода. Проверьте `validation.expectedMvid`, SHA-256 и активную сборку в `attempt-1`. После восстановления профиля и выхода игры сверьте файлы с собранным пакетом, уберите только собственную тестовую установку и её привязку, верните прежнюю настройку. Установка и сторонние настройки лежат вне изолированного каталога сохранений.

## Чтение результата

- Проверяйте одновременно `status`, `cleanup`, `combat.status`, `combat.first` и `files`. Пути относительны корню Toolkit. В `artifacts/scenario/<runId>/` есть `plan.json`, а в `attempt-1/` — `report.json`, исходные наблюдения `combat.json` и `verdict.json`, если действие дошло до сравнения. При раннем отказе смотрите `error`, `static.json`, сведения о загруженной сборке и журнал сессии. Не публикуйте эти файлы.
- Для применения `action.json` фиксируется до отправки единственного приказа. Этапы в `orders.jsonl` — `accepted → queued → started → finished`. Результат очереди и фактический эффект проверяются отдельно. При обрыве между постановкой и ответом исполнитель читает состояние прежнего действия. Повторный приказ с новым идентификатором запрещён этим режимом. В режиме рецепта нельзя записать сохранение.
- Офлайн-пересчёт — `py -3.13 -B src/Metadata/combat.py $report.files.combat`. Статус `mismatch` означает измеренное отличие. Например, `damage.part[0].bonus`, expected 3, actual 2, seq 8, eventId 4 указывает на константу первой части, а не на случайный бросок. Для проверки диагностики измените только эту константу в локальной копии Cinder. Статус `insufficient` означает неполное доказательство, например переполнение буфера. Восстановите исходные условия и начните новый прогон.
- Поддержан WotR, одиночное действие до начала активного боя без паузы и автоматического подхода. Нет ведения пошагового боя, перемещения к цели внутри рецепта и универсальной проверки любого типа урона или любого складывания бонусов. Незнакомый источник, неоднозначная цель или разорванная трасса не подтверждают успех. Kingmaker и старый Bridge не поддерживают эти команды.

[Проверенные прогоны и ограничения](LOG.md) · [Сравнение](../src/Metadata/combat.py) · [Проверки контрольных примеров](../checks/CombatTests.py)

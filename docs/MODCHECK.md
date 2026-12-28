# Статическая проверка мода до запуска игры

[Карточка 13.2.1](../tasks/13.2.1.md) · [Карта пересечений патчей](PATCH_MAP.md) · [Индексы](INDEXES.md)

Из корня репозитория в PowerShell с Python 3.13 и .NET 8. Нужны установленные игровые DLL и локальные индексы API и объектов для выбранной игры. Проверка читает данные без запуска мода.

```powershell
dotnet build src/Metadata -c Release
py -B src/Metadata/modcheck.py WOTR src/Token src/Token/bin/Release/net48 --verify
```

Первый аргумент выбирает WOTR или KM, второй указывает каталог проекта, третий — распакованный UMM-пакет с Info.json и DLL. Пример предполагает готовую Release-сборку Token. Версию игры фиксирует SHA-256 Assembly-CSharp.dll, все DLL верхнего уровня Managed сверяются с индексом. Ключ --verify пересчитывает отпечаток исходного дампа и локализации. Без него результат относится к имеющемуся снимку со статусом unchecked.

JSON содержит команду повторения, ревизию, путь, поле или токен MemberRef, значение и критичность. Код выхода 0 означает pass в пределах проверенных данных, 1 — fail, 2 — review. При сочетании ошибок и неопределённости код 1, оба вида замечаний остаются в issues.

| Повторяемый параметр | Назначение |
|---|---|
| `--dependency path/to/Info.json` | Передать манифест каждой обязательной зависимости. Requirements содержит Id или Id-1.2.3 с минимальной числовой версией. |
| `--modify Blueprints/item.jbp` | Пометить файл как изменение существующего объекта. Путь относительно пакета через /, по умолчанию создание. |
| `--runtime GUID` | Указать возможную регистрацию при загрузке. Отсутствующая цель получит RUNTIME_TARGET и потребует проверки в игре. |
| `--locale path/to/strings.json` | Словарь ключ → строка или объект strings с таким словарём. При совпадении ключей используется последний файл. |

Реестр blueprint-ids.json сравнивается с blueprint-ids.released.json или файлом из --previous. Сохраняйте выведенные из обращения записи с retired. Для проверки истории имён Token дополнительно использует ValidateBlueprintIds.ps1 при сборке.

Проверяются совпадение манифестов по Id, Version, AssemblyName и Requirements, копии исходных файлов Blueprints, файлы .jbp WotR и Blueprints/**/*.json KM, явные ссылки !bp_ и Blueprint:, ключи m_Key, stringkey и строки KM. Достаточно одного непустого перевода из переданных словарей или индекса строк. Наличие перевода для каждого языка отдельно не проверяется.

Проверка основной DLL сопоставляет прямые ссылки на члены индексированных сборок по владельцу и сигнатуре, а также извлекает и сверяет по иерархии типов в индексе строковые цели Harmony и рефлексии: атрибуты `[HarmonyPatch(...)]` (тип, метод, `MethodType`), вызовы `AccessTools.*` (`Field`, `DeclaredField`, `FieldRefAccess`, `StaticFieldRefAccess`, `Method`, `DeclaredMethod`, `Property`, `PropertyGetter`, `PropertySetter`, `TypeByName`) и цепочки `Traverse.Create(...).Field/Property/Method`. При несовпадении выставляются ошибки `HARMONY_TYPE_MISSING`, `HARMONY_TARGET_MISSING` или `REFLECTION_TARGET_MISSING` (`severity: error`), а число проверенных целей пишется в `checkedHarmonyTargets`. Возможны расхождения `review` для обобщённых сигнатур (`API_UNRESOLVED`). Сторонние DLL вне Managed, динамически вычисляемые в рантайме имена и локализация из C# требуют отдельной проверки. Сборка UMM и исходный код не доказывают успешную загрузку в игре.

## Единый прогон модификации

Сценарий MCP `modcheck` проверяет WotR PathfinderToken v1 на ручной копии из [библиотеки](SAVES.md). Нужны Release-сборка MCP, Release-сборка Metadata, локальные индексы API и блюпринтов WotR, Python 3.13 и PowerShell 7. Запуск через сервер или его CLI использует один исполнитель.

```powershell
dotnet build src/Metadata -c Release
dotnet build src/Mcp -c Release
$mcp = 'src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll'
$request = @{scenario='modcheck';saveId=$SaveId;owner='quality';requestKey=[guid]::NewGuid().ToString('N')}
$run = dotnet $mcp --repo $PWD cli pfkit_run ($request | ConvertTo-Json -Compress) | ConvertFrom-Json
if (!$run.ok) {throw $run.error.message}
$query = @{runId=$run.data.runId}
dotnet $mcp --repo $PWD cli pfkit_report ($query | ConvertTo-Json -Compress)
```

Подставьте SHA-256 выбранной копии в $SaveId. Сохраните запрос и runId. Для ожидания используйте pfkit_wait, для отмены pfkit_cancel с теми же runId и owner. После отключения повторите запрос с исходным requestKey. Новый ключ создаёт новый запуск. Перед повтором проверьте cleanup и отсутствие незавершённой записи в Bridge.

Порядок проверки — сборка снимка, статический анализ пакета, контроль без мода, выдача жетона и проверка после холодной загрузки. Статусы fail и review останавливают запуск. Проверка использует текущую ревизию индекса. Для проверки свежести заранее выполните verify. Отчёт pfkit_report содержит build.dllSha256, build.mvid и validation с версией профиля, шагом, результатом статики и наблюдениями по сеансам. При ошибке смотрите error и validation.step. В каталоге попытки хранятся static.json и отдельные *.logs.json. Новые группы диагностических сообщений требуют разбора. Результат подтверждают игровые проверки и сверка загруженного модуля.

По явному выбору после Token выполняется отдельный сценарий на той же исходной копии. modcheck-story требует активной ветки романа Арушалай по [этапу 05](STORY.md). modcheck-companion собирает PathfinderTestCompanion и проверяет встречу в подходящей локации. Эти дополнительные запуски выполняются после снятия Token. Боевые сценарии этапа 10 пока недоступны. Для KM доступны отдельная статика и logcheck.py.

## Проверка произвольных внешних UMM-модов (Рецепт v2)

Для сторонних модов WotR (пилоты — `KitsunePortrait` и UI-мод `AbilityPanelResize`) используется декларативный [формат рецептов v2](RECIPES.md) с блоком `targetMod` и локальной привязкой в `artifacts/recipes/mods/<modId>.json`. Исполнитель `RunRecipe.ps1` запускает `modcheck.py` (включая проверку строковых целей Harmony/`AccessTools` и поддержку `allowReview` для дженерик-сигнатур `API_UNRESOLVED`), сверяет загруженный MVID и версию через `mod_state`, прогоняет шаги `inspect_unit`/`inspect_ui`/`act`/`ui_act`/`mod_toggle`/`screenshot`/`save_and_reload`/`assert`, выполняет разбор логов `logcheck.py` и гарантирует `cleanup=true`.

## Отчёт о последствиях обновления игры (`update_impact.py`)

[Карточка 13.3.2](../tasks/13.3.2.md). Инструмент [src/Metadata/update_impact.py](../src/Metadata/update_impact.py) сопоставляет базовый и новый снимки API, блюпринтов (включая локализацию) и карты патчей в пределах одной игры (`WOTR` или `KM`) без изменения пользовательского профиля модов.

```powershell
# 1. Зафиксировать базовый снимок до обновления игры
py -3.13 -B src/Metadata/update_impact.py snapshot WOTR --out artifacts/update-impact/WOTR/baseline.json

# 2. После обновления игры и пересборки индексов сравнить с базой
py -3.13 -B src/Metadata/update_impact.py compare WOTR --before artifacts/update-impact/WOTR/baseline.json --output artifacts/update-impact/WOTR/report.json

# Автономные приёмочные тесты (7 сценариев)
py -3.13 -B checks/UpdateImpactTests.py -v
```

Отчёт различает изменения сигнатур/перегрузок API (`api_signature_changed`, `api_member_removed`, `api_type_removed`, `harmony_patch_unresolved`, `harmony_argument_lost`), удаление или смену типа блюпринтов (`blueprint_removed`, `blueprint_kind_changed`) и правки локализации (`localization_changed`, `breaksApi=false`), привязывает их к подтверждённым модам и формирует приоритетный порядок повторной проверки (`recheckOrder`). При первом запуске без базы возвращается `status="no_baseline"` (код `0`), при отсутствующих/повреждённых/пустых входах — `status="incomplete_input"` (код `2`) без ложного массового удаления, при поломке API/блюпринтов — код `1`, при чистом сравнении — `status="clean"` (код `0`).

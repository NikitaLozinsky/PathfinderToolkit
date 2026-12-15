[README](../README.md)

# WotR · изолированная загрузка

## Границы профиля

Сеанс с аргументом -pfprofile создаётся только через тестовый запуск. Источник выбирается по SHA256. Копия попадает в отдельный каталог %LOCALAPPDATA%/PathfinderToolkit/WotR/<сеанс>. На следующем запуске создаётся новый каталог. Обычная WotR не получает этих аргументов. Исходный Saved Games не переименовывается и не подменяется.

| Канал | Точка записи | Проверка и ограничение |
|---|---|---|
| Список слотов | SaveManager.SavePath и UpdateSaveListAsync | Проверить конечный путь и число слотов. На пустом профиле 0, на входном ровно 1. |
| Ручное сохранение | SaveRoutine → PrepareSave → ZipSaver.Save | Разрешить только новый объект Manual с именем PFKITRESULT. Запретить замену и удаление исходного файла. |
| Quick, Auto, IronMan, импорт, ротация | SaveRoutine и DeleteSave | Не выдавать допуск к сохранению. Исходные слоты отсутствуют в списке. |
| Временные данные областей | AreaDataStashDirectoryManager | Отдельная папка с суффиксом -areas. Отключить поиск и удаление чужих Areas_*. |
| Отправка Owlcat | SavesStorageAccess и SaveStorageAccessNewServer | Блокировать после инициализации настроек, до разрешения загрузки. |
| Steam Auto-Cloud | Приложение 1184370, правило Saved Games | Сравнивать локальный remotecache.vdf по SHA256, ChangeNumber и количеству .zks. Путь теста вынесен за границы правила. |
| Архив и восстановление | artifacts/bridge/<сеанс> | Снимки Mods, originals.csv, cloud-before.json, cloud-after.json, журнал событий и файлы тестовой установки. Повторное restore при отсутствии сеанса ничего не делает. |

В этой сборке методы SteamSavesReplicator пусты. Это не отключает синхронизацию клиента Steam. Проверка локального манифеста не является независимым чтением серверной копии. Профиль ограничивает сохранения. Игра и другие моды по-прежнему могут обновлять собственные кэши, логи и настройки.

## Каталог

Запускать в PowerShell 7 из корня проекта. В индексе есть имена персонажей и кампаний. Не публиковать каталог artifacts.

```powershell
. ./checks/Saves.ps1
$index = Get-SaveIndex
$index | Group-Object status
$index | Where-Object duplicateName | Select-Object file,Name,id
$index | Where-Object status -eq invalid | Select-Object file,error
```

Статус indexed означает, что читается заголовок и найдены записи player и party. Для выбранной копии дополнительно читается player.json. Когда список доступных DLC неизвестен, каталог возвращает unknown. При загрузке вызывается игровая проверка CheckDlcAvailable. Список зависимостей сторонних модов из заголовка не восстанавливается.

## Воспроизвести цикл

Из корня запустить сборку и выбрать по полному SHA256 одну запись Manual из индекса. Команды ниже рассчитывают на уже созданный $index. Проверить нужную строку до старта. Клиент Steam должен работать, игра должна быть закрыта.

```powershell
dotnet build PathfinderToolkit.slnx -c Release
$chosen = $index | Where-Object { $_.id -eq $id -and $_.Type -eq 'Manual' } | Select-Object -First 1
if (!$chosen) { throw 'Выберите существующий ID ручного сохранения' }
$copy = Import-TestCopy (Join-Path $saveRoot $chosen.file) $chosen.id
./checks/SaveCycle.ps1 -SaveId $copy.id
```

Параметр -ReadOnly ограничивает цикл одной загрузкой без команды изменения. По умолчанию сценарий сравнивает GameId, область, m_MainCharacter, упорядоченные PartyCharacters и деньги. Для имени героя поле PlayerCharacterName в заголовке ненадёжно. Моды могут включать в него класс и мифический путь.

После проверки состояния Bridge добавляет одну монету через GainMoney и создаёт отдельный ручной слот. Дождаться окончания записи, проверки архива и загрузки нового хеша в другом процессе. При прерывании посмотреть последний ответ в events.jsonl текущего сеанса. В состоянии saving продолжать опрос через ./checks/Bridge.ps1 status до завершения записи. Затем выполнить ./checks/Bridge.ps1 stop и ./checks/Bridge.ps1 restore. Подробности в [инструкции Bridge](BRIDGE.md).

Архивы копий остаются в artifacts/saves и в профилях %LOCALAPPDATA%/PathfinderToolkit/WotR. Файлы .partial не считаются входными сейвами. Альтернативные методы проверки — [тесты отказов](../checks/SaveTests.ps1) и [проверка двух журналов](../checks/SaveReport.ps1).

Для проверки отказов, дубликатов, запрета ссылок, конфликта публикации и восстановления установки выполните `./checks/SaveTests.ps1` (при закрытой игре).

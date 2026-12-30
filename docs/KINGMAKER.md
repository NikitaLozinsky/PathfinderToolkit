# Kingmaker · границы адаптера

[Этап 07](../stages/07-kingmaker.md) · [Журнал](LOG.md)

Сверено по установленным сборкам, декомпилям KM_DECOMPILED и WOTR_DECOMPILED и архивам обеих игр. Пути в таблице относительны к пространству Kingmaker, имя класса совпадает с файлом.

| Операция | WotR | Kingmaker |
| --- | --- | --- |
| Сборка | Unity 2020.3.48, Wrath_Data/Managed | Unity 2018.4.10, Kingmaker_Data/Managed. Отдельная DLL net48, Harmony 2 из UnityModManager, без BlueprintCore и OMM |
| Вход | MainMenuPCView и привязка боковой панели | MainMenu.LoadGame → Game.LoadGameFromMainMenu после SaveManager.PrecheckSaveCorruption. Проверить AreSavesUpToDate, DlcRequired и один ручной слот |
| Готовность | SaveManager.CurrentState и Game.IsLoadingSave | EntitySystem.Persistence.LoadingProcess.IsLoadingInProcess, CommitInProgress, CurrentlyLoadedArea и игрок. PubSubSystem.IAreaLoadingStagesHandler даёт OnAreaScenesLoaded и OnAreaLoadingComplete |
| Архив | header.json, CompatibilityVersion 2, Campaign, m_DlcRewards | EntitySystem.Persistence.SaveInfo версии совместимости 1, CampaignDLC, DLC, GameId. В player.json проверять StartPreset и m_QuestBook.PersistentQuests |
| Изоляция | SaveFolderName, AreaDataStashDirectoryManager, SavesStorageAccess и новый сервер | SaveManager.UpdateSaveListAsync, SavePath, PrepareSave заново вычисляют путь. AreaDataStash.Folder хранит отдельный кэш Areas. Блокировать SteamSavesReplicator (включая PullUpdates) и SavesStorageAccess.Upload. Steam 640820 |
| Запись | IsSaveAllowed(Manual) | SaveManager.IsSaveAllowed() без аргументов. SaveRoutine, ZipSaver.Save, обратный вызов Game.SaveGame. GetNextAutoslot выбирает старейший Auto своего GameId при заполнении лимита |
| Сюжет | Этюды, ссылки BlueprintReference, сценарии Story | Blueprints.Area.BlueprintAreaPreset.SetupState, DlcCampaign, StartedQuests, FinishedQuests, FailedQuests, UnlockedFlags и состояние королевства. AreaLogic.QuestSystem.QuestBook.GetObjectiveState и CompleteObjective принимают прямой BlueprintQuestObjective |
| Ограничения | Жетон, OMM, диалоги WotR | Основная кампания, ручные слоты. Изменение квеста только в прологе. Этюды WotR, генератор Story, DLC-кампании, IronMan и визуальные команды не поддерживаются |

У обеих игр UMM 0.32.4. Требуются Steam, установленные UMM и моды исходной партии. Сборки используют свои Assembly-CSharp, UnityEngine, Newtonsoft.Json и UMM из соответствующей игры. Не копировать библиотеки игры в Mods. Общие клиент и Wire не ссылаются на игровые типы. Временный каталог Mods/PathfinderBridge устанавливает и убирает Bridge.ps1.

## Воспроизведение в PowerShell 7

Закройте обе игры. Используйте свои совместимые ручные сохранения. Для Kingmaker нужен тронный зал особняка Джаманди до выхода из зала, цель Obj_1-GoOut активна. Для WotR нужен SHA256 уже импортированной ручной копии из библиотеки этапа 02. Запускайте команды из корня репозитория.

```powershell
$ErrorActionPreference='Stop'
foreach ($name in 'Client','Kingmaker','Bridge') {
    dotnet build "src/$name" -c Release
    if ($LASTEXITCODE) {throw "Build failed $name"}
}
./checks/SaveTests.ps1
./checks/KingmakerCycle.ps1 -Empty
. ./checks/Saves.ps1
. ./checks/KingmakerSaves.ps1
$manual=Read-Host 'Абсолютный путь к ручному .zks Kingmaker'
$base=Import-KmSlot $manual
./checks/KingmakerCycle.ps1 -SaveId $base.id
$wotr=Read-Host 'SHA256 копии WotR'
./checks/SaveCycle.ps1 -SaveId $wotr -ReadOnly
```

Сначала проверьте ноль слотов, отказ load и grant и успешный опрос после отмены. При ошибке не переходите к партии. Рабочие профили создаются вне Saved Games в LocalAppData/PathfinderToolkit/Kingmaker по ключу процесса. При завершении сессии их переносят вместе с данными Areas в локальный архив проверки. Хеши сверяются для оригиналов обеих игр, steam-saves-release.json, remotecache.vdf и файлов remote для Kingmaker. Это проверка локального состояния Steam.

Рецепт ограничен пресетом d673702583d8ca14db0cd2f30363b7d3 и областью 0a89ba823d7eab045949d98cf22dcd2c. В Quest_FirstSteps (6c33517bb4678d146b4811a14b09b05e) проверяется цель 319ba8947403b03429e749f07aeb0af4. Завершение через QuestBook запускает штатный триггер GainExp. Полный квест может оставаться Started. Проверка ротации заполняет отдельный SaveManager метаданными Auto двух прохождений и проверяет выбор старейшего слота своего прохождения. Сама запись Auto блокируется. Сохраняется только отдельный Manual с именем PFKITRESULT.

Результаты Kingmaker находятся под artifacts/kingmaker/bridge (quest-*.json и журнал каждой сессии), WotR — под artifacts/bridge в каталоге сессии (wotr.json). Проверяйте adapter, PID, gameId, состояние цели и данные игрока. Не публикуйте содержимое журналов и профилей.

Для ручного контроля используйте `./checks/Bridge.ps1 status -Adapter Kingmaker`. При прерывании проверьте run.json и дождитесь окончания записи. Команды stop и restore с тем же адаптером закрывают только зарегистрированный процесс и возвращают установку. При конфликте хешей сохраните обе версии и проверьте changed.csv. Для WotR адаптер выбирается по умолчанию.

## Проверка поздней копии без записи

После сборки Client и Kingmaker закройте обе игры, оставьте Steam запущенным. В PowerShell 7 из корня проекта выполните

~~~powershell
$ErrorActionPreference='Stop'
. ./checks/Saves.ps1
. ./checks/KingmakerSaves.ps1
$manual=Read-Host 'Абсолютный путь к ручному сохранению основной кампании Kingmaker'
$slot=Import-KmSlot $manual -ReadOnly
./checks/KingmakerCycle.ps1 -SaveId $slot.id -ReadOnly
~~~

Ключ нужен и при импорте, и при запуске. Без него действует сценарий пролога. Для прямого запуска Bridge используйте start -Adapter Kingmaker -SaveId $slot.id -KmReadOnly. Цикл сравнивает GameId, область, деньги, героя и отряд с архивом. Для quest_complete и save ожидается blocked / read_only. После остановки проверяются оригиналы, файлы Steam и входная копия. Журнал events.jsonl и профиль остаются в локальном каталоге сеанса.

Загрузка подтверждает состояние партии. В открытом разговоре доступны [чтение и выбор реплик через MCP](MCP.md). Запись двух ветвей выделена в [26.1.3](../tasks/26.1.3.md).

## Контроль диалога

После сборки Kingmaker, Client и Mcp выполните `./checks/KingmakerMcpLive.ps1 -SaveId $slot.id -Dialog`. Используйте копию с доступным обычным режимом вне боя. Скрипт открывает через CLI только контрольный Dialogue_DevourerCall, затем читает и выбирает ответы через MCP. Прямой запуск в изолированном профиле проверяет работу контроллера. Штатная достижимость встречи проверяется в [26.1.4](../tasks/26.1.4.md).

Сверить в KM_BLUEPRINTS первую реплику 0850de858e913e64ea0bef59c7f3820e, системный DefaultContinue 17cf846dddf09244a93b53eaf26c8539, вторую реплику 95ec0c5b9f0078e44ac1a8e6f81842ae и конечный ответ a4540983dcda50342af64e7d9bf993c8. В KM_DECOMPILED проверить DialogController.AddAnswers, TempOptionUI.OnClick, BlueprintAnswer.CanSelect и событие ISelectAnswerHandler.

## Канера · два контекста одного ответа

Для [поиска подходящей копии и чтения журнала](STORY.md) нужны проверенные архивы. Для воспроизведения задайте `$before` как SHA-256 копии до выбора со счётчиками 21, 1 и 60. `$after` указывает на архив после отказа. Запуски выполняются по очереди из корня репозитория.

```powershell
./checks/KingmakerMcpLive.ps1 -SaveId $before -Farewell First
./checks/KingmakerMcpLive.ps1 -SaveId $before -Farewell Second
node checks/TimelineTests.cjs KM $after $firstSession $secondSession
```

Сохраните ключ каждого сеанса из вывода. На копии из подземелья скрипт в режиме `-KmReadOnly` через Bridge ставит рядом с героем Канеру и торговца, затем открывает штатный диалог `3b3494309e81a3e489767449ed22d2f9`. Это лабораторная проверка. Скрипт ждёт завершения катсцены. В первом случае агент выбирает прощание сразу, во втором сначала принимает приглашение. Ответ `884e35b725dcce947abf0874b6489cbe` общий, различаются исходная реплика и список. Тест сверяет их, смену трёх счётчиков на −1, отсутствие дубля и отметку разрыва. Сравнение с историческим архивом не доказывает родство ветвей. Тест не сохраняет постановку и не проверяет естественную встречу с торговцем.

## Сюжетная копия вне пролога

Соберите Kingmaker и Client. Импортируйте ручной слот с совместимой версией, кампанией и пресетом. Исходное сохранение остаётся на месте. Все результаты остаются локально.

```powershell
. ./checks/Saves.ps1
. ./checks/KingmakerSaves.ps1
$base = Import-KmSlot $manualPath -Story
./checks/KingmakerStory.ps1 -SaveId $base.id -Mode Farewell
./checks/KingmakerStoryTests.ps1
./checks/SaveTests.ps1
```

Для прогулки требуется CapitalSquareVillage, активная зона встречи и ещё не пройденная сцена. До изменения сверяются герой, GameId, группа, деньги, пресет и область. При прямой проверке выберите `./checks/Bridge.ps1 start -Adapter Kingmaker -KmStory -SaveId $base.id`. Режим разрешает один новый ручной слот, блокирует прямое открытие сцены, запись в разговоре, во время движения, паузы и боя. Используется также штатная проверка SaveManager. В режиме `-KmReadOnly` запись остаётся запрещена.

После первого `save` наблюдайте только `status` до `saved`. Если клиент прерван, проверьте last-step.json и запись именно в текущей сессии. Не завершайте игру при неизвестном результате. Проверьте SHA256 входа, содержимое единственного результата и архив профиля до повторной загрузки. В автоматическом прогоне Farewell запрашивается отмена операции клиента при занятой записи. На диске остаётся одна копия результата, повтор записи должен вернуть `write_already_requested`. Выход из теста выполняется через `stop` и затем `restore` с тем же адаптером.

### Штатная встреча на площади

Подходит ручная копия в CapitalSquareVillage до прогулки. В день 45 контрольной кампании сработал AreaDidLoadTrigger в CapitalSquareAreaMechanics (компонент 32 в сборке 2.1.7b). Нужны загруженная механика площади и вариант мировоззрения, живая Канера в составе, резерве или отделённом отряде, завершённая цель 04_GetTheDisk и симпатия 20–100. Реплики 6c435230… и c79a588f… ещё не должны быть показаны. Открытый флаг KanerahRomanceInitialEventInProgress со значением 0 учитывается. День проверки не является сроком события.

При встрече должны одновременно оказаться в одной из двух подходящих зон герой и Канера. В проверяемой области появляется одна активная зона 0e7f32907320d5046931ed0691be7b4e. Через `story_move` герой идёт пешком к ней. ScriptZone вызывает EnterActions, отключает обе зоны и запускает диалог 3b3494309e81a3e489767449ed22d2f9. Проверяются первая реплика, общие списки и доступность каждой альтернативы. Прямой запуск через dialog_open в сюжетном профиле запрещён.

```powershell
./checks/KingmakerStory.ps1 -SaveId $afterRefusal.id -Mode Blocked
./checks/KingmakerStory.ps1 -SaveId $base.id -Mode Pair
```

Агент проверяет текущее состояние и последнюю подтверждённую операцию. При отсутствии данных возвращается unknown. Если порог, ожидаемый флаг, зона или цель ещё не готовы, выводится waiting. Уже состоявшаяся сцена, отрицательная симпатия или исключающая реплика дают blocked для повторного запуска. Тест отказа дополнительно требует точную историю выбора и три значения −1. При смене области или чужом диалоге автомат останавливается. Прервать между командами можно созданием файла, указанного в `-CancelFile`. Запущенная запись наблюдается до определённого результата.

### Повторение пары

Для Pair нужна ручная запись CapitalSquareVillage с доступным входом в прогулку. В проверенном прохождении взята деревенская площадь, день 45, 21 / 1 / 60. В два отдельных результата записываются прощание и согласие. При прерывании можно повторить отдельную ветвь от того же источника с `-Mode Farewell` или `-Mode Flirt`, после восстановления вызвать `Compare-KmWalk` из KingmakerWalk.ps1 с хешем основы и четырьмя ключами в порядке флирт, загрузка, прощание, загрузка. Папки запусков находятся в `artifacts/kingmaker/story`. Проверяются также отсутствие лабораторных событий, доступность вариантов в одном списке до выбора и реальная беседа после загрузки.

На проверенной площади герой проходит через вход в дом и лестницу. Выход на площадь и возврат снимают временный запрет на повторный разговор. Если появилось окно добычи конкретного перехода, автомат выбирает уход без добычи. Условие 60–79 для 513cdc5f… проверяется на меню 32b41d72… после обращения к Канере. При −1 вариант отсутствует, при 60 можно выбрать и получить ответ. Это контроль конкретной ветви и геометрии площади. Для другого города заново проверьте соответствие зон и переходов. В WotR контроль запускается отдельно через `./checks/StoryRun.ps1 -SaveId $drezen`.

### Кампания Варна

```powershell
. ./checks/Saves.ps1
. ./checks/KingmakerSaves.ps1
$varn = Import-KmSlot $manualDlcPath -Story -Campaign Varnhold
./checks/KingmakerStory.ps1 -SaveId $varn.id -Mode Varnhold
./checks/KingmakerStory.ps1 -SaveId $varn.id -Mode MissingDlc
```

Используйте ручную запись после разговора о будущем или верности. Вторая команда проверки создаёт отдельный отрицательный пример с требованием, которое игра не может удовлетворить. Установка и лицензия остаются прежними. Для своего прямого сценария задайте при старте Bridge `-Adapter Kingmaker -KmStory -KmCampaign Varnhold`. Для основной кампании по умолчанию действует None. Проверяются CampaignDLC, версия 1, пресет 3bdba70c… у генерала или d6737025… у барона, обязательные дополнения и Enabled. Проверка поддержки ограничена этими двумя кампаниями.

Чтобы проследить перенос, найдите в BlueprintRoot список DlcSettings.Varnhold.ImportIntoMainCampaign.Flags. В 2.1.7b он содержит 15 флагов. Переносятся DLC2_Ending и VarnRomanceCounterValue, обе границы остаются у генерала. DlcSaveImporter.GetBestSaveForDLC предлагает ForImport соответствующей кампании. При выполнении условия VarnholdVanished вне состояния None и отсутствии прошлой обработки Game передаёт варианты в SaveInjectorInGameViewModel. DlcRoot.DlcImportSettings.DoImport вызывает ImportPlayerState. Запись в ImportedCampaignSaves появляется также при CancelImport. Не принимайте её за доказательство результата. Сравнивайте именно флаги. Не пытайтесь загрузить архив ForImport как Manual.

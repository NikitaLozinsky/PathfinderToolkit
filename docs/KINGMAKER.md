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
| Ограничения | Жетон, OMM, диалоги WotR | Только основная кампания, ручной слот пролога. Этюды WotR, генератор Story, DLC-кампании, IronMan и визуальные команды не поддерживаются |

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

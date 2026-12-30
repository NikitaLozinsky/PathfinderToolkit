# Pathfinder Toolkit · Память проекта

Применяй [правила работы](AGENTS.md) и навык owlcat-modding. Общий план находится в [ROADMAP](ROADMAP.md), текущее состояние на [главной](README.md).

Для работы над новым спутником WotR сначала открой [практическое руководство](docs/COMPANION_GUIDE.md), затем нужные части [Тарена](recipes/courier/RainCourier.companion.json) или [Миры](recipes/lantern/LanternWarden.companion.json). Для другого персонажа используй `companion_project.py --new`. Копия существующего проекта сохраняет его идентичность.

[События на глобальной карте](tasks/19.4.1.md) используют `travel.distance` либо `zone` с `mapGuid` карты, двумя координатами XZ и радиусом. См. `world_routes`, `world_travel` и `checks/CompanionZone.ps1`. Предыдущая позиция относится только к одному маршруту. Для знакомства до найма см. `roadDialog` и `RainAtForkEncounter` в [истории Тарена](recipes/courier/story.json). Для указателей см. `marker` в `RainAtChapelEncounter` и `WhiteStone`, `CompanionMeeting.ps1 -Pins` и `world_routes.entrance` для `world_enter`. Решения и прогресс сохраняют штатные флаги и журнал игры.

[Засада Тарена](tasks/19.4.4.md) — `ForestSmoke` → `ForestWarning` → `StartEncounter` после освобождения карты. Проверяй `story_facts.encounter` вместе с областью. Учитывай, что на первом такте загрузки режим может быть None. Ветка риска переводит только местного свидетеля в TrueNeutrals перед ударом, потому что `IsAttackingGreenNPC` защищает CutsceneNeutrals. Исход фиксируется по фактической гибели. [CompanionAmbush.ps1](checks/CompanionAmbush.ps1) проверяет бой, обход, холодную загрузку и возврат. [Команды и схемы](docs/COMPANION_GUIDE.md) в разделе «Сюжетная засада на дороге».

Для [перепадов высоты](tasks/21.3.1.md) проверь обе сетки в `Room.cs` и совместимость плоских планов. Перепады высоты пока только запланированы.

## Управление игрой через MCP

1. Управляй игрой программно через [MCP](docs/MCP.md) и Bridge. Предпочитай штатные игровые API, затем методы внутриигровых UI-контроллеров и ViewModel. Для локальных проверок допустим CLI с теми же операциями. Проверяй результат по структурированному состоянию игры и событиям.
2. Снимки используй для визуальной проверки и диагностики. Computer Use, мышь и клавиатура допустимы как временная мера для исследования неподдерживаемого действия. Не строй на них регулярный сценарий.
3. Если для игрового действия пришлось использовать Computer Use, в том же ходе работы создай по [правилам](docs/CARDS.md) отдельную карточку на реализацию этого действия через MCP или обнови существующую. Укажи контекст, недостающую операцию, ожидаемый ответ и проверку в игре без Computer Use. Обнови реестр и граф.
4. В [журнале](docs/LOG.md) отметь ручной шаг и ID карточки. Подтверждай автоматизацию только повторным прогоном через MCP без помощи мыши, клавиатуры и распознавания экрана.

## 13 декабря 2026

Проект создан как отдельный локальный репозиторий. Первой поддерживаем WotR. Начать со служебного мода UMM только для чтения и небольшого клиента. Разделить сборку и установку. Не встраивать тестовые команды в релизные моды.

UMM-мод PathfinderBridge находится в src/Bridge, клиент в src/Client. За PathfinderToken закреплён GUID 94c78aad3d124516bd300efd60b86fb2. [Эталон](docs/TOKEN.md), ванильные данные не меняем. При их появлении фиксировать здесь постоянные идентификаторы, изменения ванильных блюпринтов и несовместимости.

Оба редактора прошли проверку геометрии. Выбор версии для выпуска бандлов открыт. [Журнал проверок](docs/LOG.md).

Для каждого шага есть [отдельная карточка](tasks/README.md). Статус и прямые зависимости хранятся в самой карточке. После изменений обновляй сводку и этапы через ./checks/Progress.ps1 -Refresh. [Инструкция](docs/CARDS.md).

## Bridge v1 · решения по результатам запусков

- [Инструкция](docs/BRIDGE.md). Прямой Wrath.exe у этой установки передаёт запуск Steam, процесс меняется. Использовать Steam с одноразовым аргументом и проверкой процесса.
- Привязка интерфейса завершается позже загрузки сцены. Активной остаётся UI_MainMenu_Scene. На этом наборе модов главный поток бывает занят около полутора минут, наблюдение timeout/frame само по себе не означает падение.
- При ожидающем клиенте Mono использует Win32NamedPipeClient. Без сервера Connect может возвращать код 2. Нормальная пауза не должна засорять лог.
- UMM оставляет кэш DLL и стандартный узел Params.xml. Восстановление архивирует установку и убирает только новую стандартную запись. Другие моды меняют свои файлы. Отчёты delta.csv нужно рассматривать отдельно от проверки кода модов.

## Карта проекта

[Graphify](graphify-out/graph.html) показывает связи кода и документов. Для агентов доступен graphify-out/graph.json. Стрелка depends_on идёт от задачи к её предпосылке. Связи INFERRED сверяй с исходниками. После ./checks/Progress.ps1 -Refresh обнови граф через ./checks/Graph.ps1.

## Этап 02 · 13 декабря 2026

[Границы профиля и инструкция](docs/SAVES.md). WotR 2.7.0x, Bridge 0.2.0.0. Клиент и DLL собирать вместе. SaveFolderName в Mono может быть встроено в код. Поэтому в тестовом процессе перенаправляем чтение поля в SavePath, UpdateSaveListAsync и PrepareSave. До инициализации игровых настроек нельзя патчить SavesStorageAccess, иначе падает статический конструктор. Проверять фактический путь, число увиденных слотов и SHA256 до загрузки.

Героя сверять по m_MainCharacter, а не строке заголовка с классом и мифическим путём. На ПК подтверждена одна ручная партия. При работе над графикой учесть вариант загрузки OBJ из SingingBlade, записанный в [06.1.1](tasks/06.1.1.md).

## 14 декабря 2026 · 03.1.2

PathfinderToken 0.1.0 собирается через checks/Token.ps1. Для установки требовать verify с явным ID. Сравнивать MVID загруженного модуля до выдачи. Локализация через LoadPack(Locale) охватывает JSON и бинарный путь. Мод не выдаёт предмет автоматически. [Сценарий](docs/TOKEN.md). В игре пока не проверено.

## 14 декабря 2026 · 03.1.3

Ветка backup/2026-12-14-ssh-runner указывает на конец 02. Результаты работы по SSH уже входят в main. Использовать SaveCycle.ps1 с явным TokenAttempt и проверенной копией. Условия и команды в [TOKEN.md](docs/TOKEN.md). Bridge проверяет MVID записи UMM до обработки окон меню и при load, затем повторно при чтении инвентаря. Совпадение версии не доказывает готовность меню. Окно modal блокирует загрузку, подтверждать автоматически нельзя.

## Этап 03 завершён · 14 декабря 2026

- Полный автономный цикл `RunToken.ps1` и отдельный живой красный прогон `-Negative -MaxAttempts 2` подтверждены в WotR 2.7.0x ([Журнал](docs/LOG.md)).
- Контрольная сессия `-Control` в `checks/SaveCycle.ps1` выполняет `save` в изолированный профиль (без импорта и холодной загрузки), чтобы база фоновых исключений покрывала и `SaveManager.SaveRoutine` (на текущей партии в `SaveRoutine` есть 2 фоновых `DerivativeStatBonus.OnTurnOff`).
- `Get-LogExceptions` в `checks/TokenReport.ps1` разворачивает обёртку `Owlcat.Runtime.Core.Logging.Logger.Log` до первого реального фрейма стека, чтобы разные исключения одного канала не маскировали друг друга.
- `checks/Bridge.ps1` перед `-applaunch 1184370` ждёт сброса флагов `Running`/`Updating` в `HKCU:\Software\Valve\Steam\Apps\1184370` (до 45 с) и ждёт появления `Wrath.exe` до 120 с.
- В `ItemEntity.Name` текущая сборка сторонних модов добавляет ` <b><color=#808080FF>[Trash]</color></b>`; утверждение допускает только чистое имя или этот точный суффикс. Следующий приоритетный шаг — [04.1.1](tasks/04.1.1.md).

## Этап 04 · 04.1.1–04.1.2 · 15 декабря 2026

- Локальный MCP-сервер находится в `src/Mcp` (`PathfinderMcp`, .NET 8, stdio JSON-RPC 2.0 + эквивалентный CLI-режим). Контракт в [MCP.md](docs/MCP.md).
- Исполнитель `checks/RunToken.ps1` принимает опциональный `-ScenarioId` и запускается из `src/Mcp/DetachedProcess.cs` через Win32 `CreateProcessW` с `bInheritHandles = false`, чтобы не удерживать `stdout` MCP/CLI и переживать отключение клиента.
- Реестр `artifacts/mcp/runs.json` защищён мьютексом `Local\pfkit-mcp-*`; проверки `PathGuard.ResolveInside` выполняются на каждом вызове (ловят junction и выход за `artifacts`). Следующий шаг — [04.2.1](tasks/04.2.1.md).

## Этап 04 завершён · 15 декабря 2026

- `pathfinder-toolkit` подключён в `~/.gemini/config/mcp_config.json` через `checks/McpConfig.ps1` (бэкап в `artifacts/mcp/config-backups/mcp_config.before.json`) и в проектный `.mcp.json`.
- Свежая сессия `agy` автоматически обнаруживает 6 инструментов и выполняет `pfkit_status`. Живая приёмка `checks/McpLiveAccept.ps1` подтвердила полный сценарий 03 через MCP с жёстким обрывом связи во время загрузки и переподключением по `runId` без второго запуска, а также отмену второго запуска с защитой владельца и чистым откатом. Следующие открытые шаги — [05.1.1](tasks/05.1.1.md), [06.1.1](tasks/06.1.1.md), [07.1.1](tasks/07.1.1.md).

## Этап 05 · 05.1.1–05.1.3 · 15 декабря 2026

- Анализатор сюжетных веток, ранжировщик `.zks` и префлайт-валидатор рецептов находятся в `src/Story` (`PathfinderStory`, .NET 8). Описание в [STORY.md](docs/STORY.md), проверки в `checks/StoryTests.ps1`.
- В `WOTR_BLUEPRINTS` диалоги, этюды, квесты и флаги лежат в `blueprints/World/`, а кампании (`MainCampaign` `fd2e11ebb8a14d6599450fc27f03486a`, DLC) — в `blueprints/DLC/`. Кеш индекса хранится локально в `artifacts/story/guid-index.json`.
- Семантика `EtudeStatus` из декомпиля: отсутствие в `m_EtudesData` = `NotStarted`, `Completed`/`PreCompleted` = `Completed`, иначе проверяются `IsActive` (`IsPlaying`) и `CompletionInProgress` у факта в `EtudesSystem.Facts.m_Facts`. Общий предок этюдов в DAG (`WrathOfTheRighteous`) не считается циклом; проверяется цикл только по собственной цепочке `m_Parent`. Следующий шаг — [05.2.1](tasks/05.2.1.md).

## Этап 05 завершён · 15 декабря 2026

- В `src/Bridge/StoryProbe.cs` добавлен сюжетный режим `-pfstory` (`dialog_open`, `dialog_state`, `dialog_select`, `dialog_close`, поле `answerLists` из `CurrentCue.Answers`). В сюжетном режиме `SaveProfile` не добавляет `+1` монету; выбор ответа идёт строго через однократный `DialogController.SelectAnswer` с проверкой `CanShow()` и `CanSelect()`.
- Приветственная реплика `CurrentCue` в `Dialogue_Arueshalae_Main` зависит от состояния романа (`Cue_0075` vs `dd6b1ae57b5641ebb6b15a0647dd8b33`), но обе выводят в общий узел `AnswersList_0003` (`03ebad9587cbea0438d901a0f8df44f1`); при проверке парных сохранений сравнивать `dialogGuid`, `answerLists` и разность видимых ответов (`POS - {target} == NEG`).
- `src/Story/SaveComparer.cs` (`PathfinderStory.dll compare`) сравнивает значимые поля `.zks`, явно перечисляя 10 исключённых полей времени/ID; `RecipeValidator` принимает `--game-version` и останавливает запуск до первой записи при `game_version_mismatch` или `base_save_hash_mismatch`.
- `Directory.Build.props` отключает `EnableSourceControlManagerQueries`, чтобы .NET 10 SDK / SourceLink не падал на 64-символьных SHA-256 хешах Git. Следующие открытые шаги — [06.1.1](tasks/06.1.1.md) и [07.1.1](tasks/07.1.1.md).

## Этап 06 · 06.1.1–06.1.3 · 15 декабря 2026

- Подробности и таблица сравнения в [docs/ASSETS.md](docs/ASSETS.md). Для сборки OMM-пакетов через `WrathModificationTemplate` закреплён **Unity `2019.4.26f1`** (несмотря на `UnityPlayer 2020.3.48f1` в WotR `2.7.0x`, т.к. `2020.3.48f1` падает на штатном `ProjectSetup` и пишет пустой `{}` в `OwlcatModificationSettings.json`).
- `DefaultBundleLayoutManager` из шаблона Owlcat индексирует в `BundlesLayout.m_Guids` только `.prefab`, `.mat` и `.asset`; поэтому UI-иконка пакуется в префаб-носитель `ExplorerToken_Icon.prefab` (`SpriteRenderer`). Постоянные GUID пакета `PathfinderTokenAssets`: префаб `c4e8a1b2f3d44a5e8b9c0d1e2f3a4b01`, материал `...02`, префаб иконки `...03` (закрепляются заменой `guid:` в полных `.meta` файлах после `pass1`).
- В `checks/Bridge.ps1` добавлены `-Assets` (`-pfassets`), `-OmmSourceDir` и `-OmmModName`: временный OMM-мод подключается через `SourceDirectories` в `OwlcatModificationManagerSettings.json` без записи в пользовательскую папку `Modifications` с побайтовым восстановлением настроек по SHA256.
- В `src/Token/Entry.cs` к `PathfinderToken` добавлен `TokenVisualComponent` (`PrefabLink` на `c4e8a1b2f3d44a5e8b9c0d1e2f3a4b01`) и подхват OMM-иконки с сохранением отката на `Agate.Icon` при отсутствии OMM-пакета (совместимость с этапами 03–04). У базового `BlueprintItem` нет штатного 3D-визуала на земле (`DroppedLoot` всегда спавнит `DroppedLootBag`). Следующий шаг — [06.2.1](tasks/06.2.1.md).

## 16 декабря 2026 · Проверка ресурсов в области

- [Порядок запуска](docs/ASSETS.md). SaveCycle.ps1 -Visuals -ReadOnly требует сохранённый жетон из result.id этапа 03 и пустой каталог доказательств. TokenFrames.ps1 сверяет два процесса, версию DLL, область и цвета на фиксированных кадрах. В сцене показаны две временные копии одного префаба при одном предмете в инвентаре. Нужна ручная сверка с превью Blender при изменении камеры или масштаба интерфейса.
- В отрицательном тесте сохранять пустые каталоги Assemblies, Blueprints, Localization. По OwlcatModification.ApplyInternal до LoadBundles вызывается LoadAssemblies. Удаление каталога меняет причину сбоя. Проверять наличие бандла по списку Bundles, одной записи в BundlesLayout недостаточно. Не давать сбою загрузки иконки прерывать регистрацию. Диагностика в журнале Token и ответе Bridge, без загрузки партии.
- Перед откатом OMM сверять хеш установленной версии. При посторонней правке оставить конфликт и журнал. Не откатывать кэши, логи и генерируемые файлы соседних модов.
Этап 06 закрыт, все пять карточек приняты. Следующий шаг — [07.1.1](tasks/07.1.1.md).

## 16 декабря 2026 · Аудит интерфейса агента [04.3.1](tasks/04.3.1.md)

- Контракт шести инструментов и способ подключения сохранены. В MCP 0.1.1 итог сценария определяется атомарно опубликованным index.json. При повторе статус остаётся running. В pfkit_report с явным attempt поле status относится к попытке, runStatus ко всему сценарию. Маркер CANCEL означает запрос. При пропаже исполнителя до финализации возвращается infrastructure_failed.
- Исполнитель ждёт маркер registered после сохранения PID и ключа запроса. RunToken собирает Bridge и Client, затем Token из снимка. Активный MCP держит собственную DLL открытой, поэтому обновлять сервер нужно вне прогона. Повтор с тем же requestKey возвращает прежний результат даже после удаления копии.
- Перед установкой проверяется временная конфигурация. Откат допускается только для соответствующего пути и ожидаемого содержимого. owner — видимая метка доверенного клиента. Для повторов и отмены передавать явные requestKey и owner по [инструкции](docs/MCP.md).

## 16 декабря 2026 · [Аудит генератора сюжетных копий](tasks/05.3.1.md)

В StoryRun проверять цепочку база → положительная → отрицательная → повтор через checks/StoryComparison.ps1. Сопоставлять хеши входов и questAndObjectiveDiffs. Для сцены расставания Арушалай изменение любой цели считается ошибкой. Состояние квестов из StoryProbe не заменяет проверки целей в .zks. Код выхода compare равен 0 при совпадении, 1 при расхождениях и 2 при сбое. Проверки выполнены на сохранённых данных пяти сеансов без нового запуска WotR.

## 16 декабря 2026 · Этап 07 завершён

[Kingmaker](docs/KINGMAKER.md) — отдельная сборка net48 под KM_PATH, общий клиент и Wire. Использовать adapter для игры, game для версии, gameId для прохождения. Собирать клиент и обе DLL вместе. Kingmaker включает глобальную JSON-сериализацию OptIn, поэтому обмен использует отдельный JsonSerializer. LoadRoutine пытается переписать LoadedTimes во входном архиве. Эта запись пропускается, разрешён один новый Manual. У Upload есть непубличная перегрузка, патчить по сигнатуре SaveInfo и SaveCreateDTO.

В Kingmaker ограничиваемся целью Obj_1-GoOut в основной кампании. Материализуем ссылки на участников через m_UniqueId. Сверять все локальные аккаунты Steam 640820 и обе игры. Для Bag of Tricks архивировать только XML нового слота из delta.csv после проверки хеша. Проверенные запуски и ограничения — [в журнале](docs/LOG.md). Все 43 карточки закрыты. Дальнейшая работа требует новой цели.

## 17 декабря 2026 · План 08–10

Выбраны только три направления из [предложений](docs/PROPOSALS.md). Продолжать с [14.1.2](tasks/14.1.2.md) по [дорожной карте](ROADMAP.md). JSON-рецепты сначала проверяют состояние WotR без изменения мира. Браузер отдельно читает дампы обеих игр. В боевом тесте WotR разрешить одно штатное применение на копии с заранее заданным ожиданием и контролем повторов. До реализации это проектные решения, не поддерживаемые команды. Состояние смотреть в [реестре](tasks/README.md).

## 17 декабря 2026 · База знаний и инструменты агента

В [плане](ROADMAP.md) этапы 11–13 продолжают существующие интерфейсы Toolkit. В общей очереди первым остаётся [14.1.2](tasks/14.1.2.md). В очереди игровой базы после [поиска и публикации снимков](docs/DISCOVERY.md) продолжить с [12.2.3](tasks/12.2.3.md). CLI и pfkit_search используют discovery.py. Для обновления применять refresh.py, внешние графы и базы не перезаписывать. Не объединять GUID разных игр. Версию схемы SQLite сверять по таблицам, у внешних баз user_version равен нулю, у API равен 1. Внешние индексы лежат вне репозитория. Индекс API собирается в artifacts/indexes отдельно для каждой игры. Чтение DLL через dnlib и PEReader без загрузки игрового кода. Команды в docs/INDEXES.md. Проверять их схемы и версии до использования. Статические связи, настройки загрузчика и живые наблюдения имеют разную доказательную силу.

## 12.2.1 · Досье спутника

Client companion читает текущий снимок discovery и локальный дамп. [Инструкция](docs/COMPANIONS.md). Имя нужно только для выбора, внутри графа использовать GUID и игру. Реплика с неявным говорящим, упоминание и Speaker — разные доказательства. Не считать кратчайший путь гарантией прохождения. Сырой текст и HTML только в artifacts. После смены ревизии пересобрать досье. Следующая карточка этапа по плану — [12.2.3](tasks/12.2.3.md).

## 12.2.4–12.2.5 · Справочник и романы

Хранить в romance_*.json только авторские пояснения и GUID по игре. Текст реплик и поля условий подтягивает companion.py. При изменении маршрутов, шаблонов или портретов повторить сборку страниц и CompanionAudit.py по [инструкции](docs/COMPANIONS.md). Сверка с дампом не заменяет проверку прохождения. UnityPy нужен только при локальном экспорте портретов.

## 13.3.1 и 12.2.6 · Прогресс по сохранению

Для досье и Client save-diff общий разбор в src/Metadata/save.js. Пересобрать обе игры после правки шаблонов. В KM проверять CounterFlag конкретного BlueprintRomanceCounter, в WotR различать Playing, Started и PreCompleted. Отсутствие записи о реплике не доказывает пропуск. В проверках текущего диалога нет локальной истории. Не автоматизировать исправления сохранений по предположениям. [Команды и ограничения](docs/COMPANIONS.md).

## 08 · Проверка и запуск рецептов

[Формат и команды](docs/RECIPES.md). RecipeCatalog в src/Mcp разбирает только рецепты чтения v1 из artifacts/recipes/catalog. CLI и MCP используют общий pfkit_run. Preview не резервирует requestKey. Повтор ключа проверять до чтения каталога по владельцу, настройкам и хешу запроса с упорядоченными параметрами. RunRecipe повторяет Verify перед исполнением. Отдельно проверять статус попытки и cleanup. Этап 08 принят на WotR 2.7.0x. При входном сохранении с именем PFKITRESULT игра выбирает PFKITRESULT 1 через MakeNameUnique. SaveProfile допускает ровно разрешённый объект SaveInfo с таким именем и соответствующий файл в изолированном профиле. Исходник остаётся неизменным. Проверены контрольное сохранение, выдача, холодная загрузка, рецепты через CLI/MCP, намеренная ошибка и отмена. Отпечаток включает значения и SHA256. Не брать ожидания из inspect. Сценарий token и сюжетный RecipeValidator независимы. Ядро принято, включая [14.1.2](tasks/14.1.2.md).

## Цикл разработки спутника WotR

Следовать [дорожной карте](ROADMAP.md). Ядро принято полностью (7/7). [Прототип Дозорного](docs/TEST_COMPANION.md) принят (4/4). [18.2.1](tasks/18.2.1.md) проверена на копиях Join, Decline и Full. При шести участниках Recruit.AddToParty=false сохраняет спутника в резерве. После передачи View выключать IsInGame только у помеченного на удаление MeetingNpc без View. Проверять GameLogFull.txt через Assert-CompanionLog. Дальше выбирать задачи под конкретного авторского спутника по запросу. При холодной загрузке BlueprintUnit.PreloadResources требует четыре ненулевые ссылки Fx в UnitVisualParams даже для пустых эффектов. Сохранить проверку instance в checks/TestCompanion.ps1. Использовать шесть выделенных GUID из src/TestCompanion/blueprint-ids.json. Не считать согласие на Answer_0020 наймом. Recruit находится в Cue_0026.OnStop. Снимки подтвердили смену экземпляра. PretendUnit скрывает исходный GUID. Различать originalGuid и guid, членство подтверждать через party_state. Принимать ручной выбор реплик на копиях. Авторский контент добавлять после проверки прототипа. Не брать необязательные задачи автоматически. Новый спутник является отдельным тестовым модом. Различать наблюдение, лабораторную подготовку и штатный игровой маршрут. Для персональной области сначала проверить техническую возможность в 21.1.1.

## 09.1.1 · Форматы дампов

[Контрольные пары и решение](docs/BLUEPRINTS.md). Для браузера выбран отдельный снимок SQLite. Сохранять все определения по игре, ревизии, GUID и пути. Не менять Story. В WotR использовать только вложенный экспорт. В KM встречаются пустые и повторяющиеся GUID.

## 13.1.3 · Постоянные GUID

[Реестр блюпринтов](docs/BLUEPRINT_IDS.md) принят на сборках PathfinderToken. Для будущего спутника перенести реестр и цель MSBuild, назначить свои ключи и GUID. Переименование дописывает историю, удаление резервирует запись. Базовую версию обновлять после выпуска.

## 13.1.1–13.1.2 · Рецепты разработки

[Каталог](docs/MOD_RECIPES.md) содержит 11 рецептов. Для сверки ExpandedContent, AbilityPanelResize и декомпиля WotR добавьте -LocalSources. Проверять источники через ./checks/ModRecipeCheck.ps1. При расширении указывать версию и фактический уровень проверки.

## 09.1.2 · Снимки блюпринтов

[Команды и схема](docs/BLUEPRINTS.md). Python 3.13, src/Metadata/blueprints.py. Для поиска использовать один открытый снимок конкретной игры, связывать объекты по пути и внутреннему id внутри ревизии. Сохранять неоднозначность GUID и показывать partial. Актуальность проверяет verify, status только читает метаданные. Story использует собственный индекс.

## 09.1.3 · Поиск и связи

Формат 2. Для MCP переиспользовать query из src/Metadata/blueprints.py. [Контракт CLI](docs/BLUEPRINTS.md). Курсор привязан к ревизии и запросу. Не разворачивать неподтверждённые совпадения и не терять источник при неоднозначном GUID.

## 09.2.2 · pfkit_blueprints

[Команды и ограничения](docs/MCP.md). Восемь инструментов MCP. Для блюпринтов использовать search, get, refs по существующему снимку, сверять revision, partial и next_cursor. При смене версии начать заново. Приёмка через checks/BlueprintMcpTests.py.

## 14.1.1 · area_units

[Bridge](docs/BRIDGE.md) хранит последний снимок юнитов сцены, ссылки действуют в пределах снимка. Команда party_state (14.1.2) читает Player.Party и RemoteCompanions без питомцев. Для сопоставления между загрузками использовать gameId и instance. PartyCharacters может отличаться от активной группы в столице. Состояние IsInGame само по себе не подтверждает членство в группе.

## Управление WotR

[Инструкция](docs/MCP.md). Использовать только выделенный сеанс SaveCycle -ReadOnly -Drive route или TestCompanion -Drive (lab). Не запускать во время обычной игры. Для действия нужен уникальный actionId. При неопределённости опрашивать прежний запрос, не повторять новым ID. Для отмены pfkit_control cancel, для штатного завершения файл STOP в каталоге сеанса. Дождаться восстановления. При изменении команд сверять Wire, Client, GameControl, Control, тесты MCP и проверку checks/ControlCheck.ps1 -Cave. Не подменять UnitInteractWithUnit прямым вызовом диалога в испытании подхода.

## 00.3.1 · Локальные данные

[Инвентаризация](docs/ARTIFACTS.md) не разрешает очистку. Для повторной оценки сверить текущие файлы. BuildOmmPackage и UnityEval пересоздают проекты целиком.

## 13.2.1 · Статическая проверка

[modcheck.py](docs/MODCHECK.md) читает UMM-пакет и реестр проекта. Для актуального дампа использовать --verify. Код 2 требует проверки данных или регистрации в игре.

## 15.1.3 · Разговор в WotR

В Drive использовать [команды разговора](docs/MCP.md) через control v2 с исходным instance, GUID диалога и текущей cue. Для повторного опроса сохранить аргументы и actionId. В route вход через interact, прямой запуск спутника только в lab. Старый StoryProbe с -pfstory остаётся для сюжетных сценариев.

## Этап 15 завершён · 15.2.2

[Переходы и отдых](docs/MCP.md) используют локальные выходы и подготовленный лагерь WotR. После подтверждения перехода брать area из результата. Для опроса повторять исходную команду с прежними area и actionId. Состояние Manage означает подготовку. Отдых подтверждать по событию игры, результату и времени.

## 09.2.1 · Локальный браузер

Запуск через py -B src/Metadata/viewer.py. Использует blueprints.query с фильтром типа до пагинации. Только чтение локальных снимков, полный набор полей доступен при наличии дампа. Этап 09 закрыт. Проверка двух дампов, браузера, CLI и MCP описана в [журнале](docs/LOG.md).

Основной запуск браузера 09.2.1 в Windows — двойной щелчок по Pathfinder Blueprints.pyw. Все четыре окна .pyw открываются в тёмной теме, выбор ru/en общий через src/Metadata/ui_language.py. Браузер хранит акцент, светлая тема только на текущий сеанс. Досье работают через file:// и запоминают язык отдельно.

Проверки изолированного боя описаны в [руководстве](docs/COMBAT.md). Перед новой задачей сверяй открытые шаги по [реестру](tasks/README.md).
## 13.2.3 · Диагностика логов
Для архивов Bridge использовать src/Metadata/logcheck.py с выбранной игрой и контрольным каталогом. Get-TokenDiagnostics читает сеансы 1 или 2 относительно контроля 0. Указатель declaration относится к типу в декомпиле. [Проверки](docs/LOG.md).

## 13.3.3 · Проверка модификации

[Профиль Token v1](docs/MODCHECK.md) вызывается через pfkit_run с scenario=modcheck. Для повторного запроса сохранить requestKey. Проверять status, cleanup, validation.step, build и фактический MVID. Сценарии modcheck-story и modcheck-companion добавляют самостоятельный запуск на той же базе. При неподтверждённой идентичности процесса или незавершённой записи сохранять журнал Bridge.

## 14.1.3 · Снимок и сравнение блюпринта WotR

Команда `blueprint_state` ([BlueprintProbe.cs](src/Bridge/BlueprintProbe.cs)) работает в изолированных сеансах WotR (`menu_ready`/`area_ready`) и использует безопасный `SerializationBinder` (фолбэк на `FullName, AssemblyName` для модовых типов без `[TypeId]`) и `SafeUnityObjectConverter` (сохраняет `unityObject`/`unityType`, если ресурс вне `AssetList`). Признак создания в памяти берётся из `BlueprintsCache.m_LoadedBlueprints` (`Offset == 0`). В [blueprint_diff.py](src/Metadata/blueprint_diff.py) нормализуются служебные поля редактора и бинарный разворот `LocalizedString.Shared.stringkey → m_Key`. Атрибуция допускается только по доказательствам среды выполнения (`omm_blueprint`, `omm_patch`, сборка модового типа/компонента/элемента); изменения ванильных полей без доказательств всегда помечаются `unknown`. [Инструкция и повторение](docs/BRIDGE.md).

## Этап 14 завершён · 14.2.1 · `pfkit_snapshot`

[Инструмент `pfkit_snapshot`](docs/MCP.md) ([SceneSnapshot.cs](src/Mcp/SceneSnapshot.cs)) работает одинаково через CLI и MCP (29 инструментов) в режиме только чтения (`capture`, `get`, `compare`) поверх `party_state`, `area_units` и `status`. Хранит снимки в `artifacts/bridge/<session>/snapshots/`, ограничивает ответ 64 КБ, помечает частичные данные (`partial`, `issues`) и устаревание (`live.stale`, `staleReasons`, `before_stale`/`after_stale`). После перезапуска активного MCP-клиента пересобрать `src/Mcp` в `Release`. Этап 14 закрыт полностью (4/4).

## 20.1.1 · Каталог сюжетных контрольных точек

Каталог контрольных точек WotR хранится в [recipes/checkpoints/wotr.json](recipes/checkpoints/wotr.json), а подбор и объяснение пробелов выполняет [src/Metadata/checkpoints.py](src/Metadata/checkpoints.py) поверх `PathfinderStory.dll rank` (только чтение `.zks`, без запуска игры). Непроверяемые по архиву условия (`ModRuntimeState`, `CompanionInParty`) всегда сохраняются в `unknownConditions` и не дают `exactMatch=true`. [Команды и приёмка](docs/STORY.md).

### 13.1.4 · Связи проекта

Для GUID используйте [project_links.py](docs/BLUEPRINT_IDS.md) или pfkit_blueprints с action=project. Строки кода и тесты требуют проверки. Подтверждённое поле .jbp имеет роль consumer.

### 16.1.1 · Эталон SingingBlade

[BladeAssets.py](checks/BladeAssets.py) сверяет установленный комплект с [фиксированным эталоном](checks/fixtures/SingingBlade.json) только для чтения. При смене экспорта повторно проверьте индексы кольца рукояти и ссылки DLL. [16.1.2](docs/UNITY_RESOURCES.md) проверяет VisualModel активного комплекта через -ReadOnly -WeaponModels. В покое CustomB использует BeltHilt с картой WeaponA. [16.2.1](tasks/16.2.1.md) · Для проверки хвата использовать SaveCycle -ReadOnly -BladePoses. В конце кадра копировать геометрию позы над открытым участком карты с сохранением XZ. Одна маска слоёв оставляла фрагменты окружения. [16.2.2](docs/UNITY_RESOURCES.md) · Для сравнения материалов передать -BladeAlbedo в SaveCycle. Сравнивать poses и variant через BladeCompare.py. Использовать одну замороженную позу, повторные запуски не гарантируют ту же фазу.

### 12.2.2 · Источники Unity

[Карта](docs/UNITY_RESOURCES.md) фиксирует границы поиска по GUID, fileID и имени. Для Kingmaker подтверждён путь эффекта через манифест. Для WotR требуется разбор содержимого UnityFS.

### 22.1.2 · Переход между версиями и миграции

Для проверки обновления спутника поверх `artifacts/baseline-22.1.1` использовать пакет B (`0.2.0`, `checks/fixtures/TestCompanionV2`), `./checks/CompanionMigrationTests.ps1` и `./checks/CompanionMigration.ps1` с `$env:PFKIT_BASELINE_BRIDGE` ([инструкция](docs/COMPANION_BASELINE.md)). В WotR `BlueprintConverter.ReadJson` прерывает загрузку `.zks`, если любой GUID из `player.json` или `party.json` отсутствует в `BlueprintsCache`: снятые ответы диалога (`Decline`) оставлять как десериализационные заглушки вне `Answers`, а удалённых из сцены юнитов (`MeetingNpc`) вычищать из `Player.InspectUnitsManager.m_UnitInfos` до сохранения нового слота. Однократность миграции контролировать версионным `BlueprintUnlockableFlag` (`StateVersion`), при прерывании не повторять запись автоматически и откатываться на пакет A с исходной копией `after`.

### 19.1.1 · Авторское описание диалогов

Беседа найма `PathfinderTestCompanion` описывается в [recruitment.dialog.json](src/TestCompanion/dialogs/recruitment.dialog.json) (`schema: 1`) и компилируется в `DialogBlueprints.g.cs` + `recruitment.manifest.json` на этапе MSBuild через [dialog_builder.py](src/Metadata/dialog_builder.py) ([формат и команды](docs/DIALOG_AUTHORING.md)). Все ключи узлов обязаны быть активными в `blueprint-ids.json`, поддерживается белый список условий (`answer_selected`, `flag_unlocked`) и действий (`recruit_companion`, `unlock_flag`, `increment_flag`), а каждая ошибка валидации останавливает генерацию с указанием `file:line` без перезаписи прежнего `.g.cs`. При вызове `PathfinderMcp.dll` из PowerShell передавать `--repo`/`--pwsh` и использовать `UTF8Encoding($false)` без BOM для `StandardInputEncoding`.

## Этап 24 · Универсальная проверка внешних модов (Recipe v2)

- В `src/Wire.cs`, `src/Bridge/PartyProbe.cs`, `src/Bridge/ModProbe.cs`, `src/Bridge/AbilityControl.cs`, `src/Bridge/SaveProfile.cs` и `src/Mcp/GameControl.cs` добавлены строго типизированные операции `unit_state` (раса, портрет + фактический спрайт `PartyCharacterPCView`, баффы, активируемые способности с `isCustomIcon`/`iconId`), `mod_state` (проверка версии и MVID любого установленного UMM-мода) и `ability_toggle` (30-й инструмент MCP; исполнение через `ActivatableAbility.IsOn` в главном потоке Unity с проверкой `ControlBlock` и ожиданием баффа; учтено, что `ChangeShapeKitsuneToggleAbility` имеет `ActivationType=WithUnitCommand` и требует снятой паузы).
- `SaveProfile.cs` поддерживает флаг `-pfrecipe` (`Bridge.ps1 -RecipeMode`), отключающий `+1` монету при сохранении в `save_and_reload`.
- `RecipeCatalog.cs`, `checks/RecipeSteps.ps1` и `checks/RunRecipe.ps1` поддерживают рецепты v2 (`recipes/recipe-v2.schema.json`, `recipes/request-v2.schema.json`) с полной обратной совместимостью v1 (`recipes/examples/`, `recipes/requests/`). Машинные пути внешнего мода (`projectDir`, `projectFile`, `buildBeforeRun`, `packageDir`, `baselineSession`) хранятся только локально в `artifacts/recipes/mods/<modId>.json`; сборка/деплой (вроде `DeployMod` в `KitsunePortrait`) выполняется до `Bridge.ps1 start` (`before.csv`).
- В `KitsunePortrait` кастомные иконки создаются через `Sprite.Create` без имени спрайта, поэтому проверка иконок опирается на `isCustomIcon` (`!ReferenceEquals(icon, blueprint.Icon)`) и сравнение `iconId` между состояниями (`notEqualsRef`/`equalsRef`). Для `modcheck.py` флаг `allowReview: true` позволяет пропускать `API_UNRESOLVED` на дженерик-сигнатурах (`ReactiveProperty<T>`, `UnitFact<T>`, `EntityRef<T>`), продолжая жёстко блокировать любые `error`. Живая приёмка `kitsune-portrait` (`f06774fe012e42a1941ea8003f47b7c4`) и отрицательный контроль (`f1d64bf1dcb94a0c9e6b00efd9035f2e`) подтверждены в WotR 2.7.0x с `cleanup=true`.
- **24.3.1 (UI-моды, инспекция HUD, UMM-тоггл и Harmony-статика):** в `src/Metadata/Program.cs` (`--harmony-targets`) и `modcheck.py` добавлена статическая проверка строковых целей `[HarmonyPatch]`, `AccessTools.*` и `Traverse` по иерархии типов индекса (`HARMONY_TYPE_MISSING`, `HARMONY_TARGET_MISSING`, `REFLECTION_TARGET_MISSING`). В `Bridge` добавлены `UiProbe.cs` (`ui_probe`) и `UiControl.cs` (`ui_act` — `drag` с `GraphicRaycaster` и гарантированным снятием указателя, `scroll`, `actionbar_group`, `select_unit`, `set_resolution` с автооткатом при выходе; `mod_toggle` через `ModEntry.Enabled` + `ModEntry.Active` с защитой `PathfinderBridge`). В `Control.cs` выделена категория `UiBlocked`, разрешающая UI-команды (`ui_probe`, `ui_act`, `mod_toggle`, `screenshot`) на паузе и в бою без ослабления `Control.Blocked` для игровых действий. В `PathfinderMcp` стало 33 инструмента; в Recipe v2 добавлены шаги `inspect_ui`, `ui_act`, `mod_toggle` и числовые операторы `greaterThanValue`/`lessThanValue`/`greaterThanRef`/`lessThanRef`. В WotR `ActionBarVM` скрывает ActionBar при выборе нескольких персонажей (`IsSingleSelected == false`), поэтому UI-рецепты для ActionBar начинают с `select_unit`. Этап 24 закрыт полностью (5/5): живая приёмка `ability-panel-resize` (`5dcb5f79a8f943b089967f93de2a6862`) и отрицательный контроль (`cd635ddaf9654287b185b4d1337d8a2a`) подтверждены в WotR 2.7.0x с `cleanup=true`. После перезапуска активного MCP-клиента пересобрать `src/Mcp` в `Release`.

## 13.2.2 · Карта пересечений Harmony и патчей Owlcat

Для статического сопоставления всех установленных модов профиля использовать [patch_map.py](src/Metadata/patch_map.py) и `Metadata.dll --harmony-map-batch` ([инструкция](docs/PATCH_MAP.md)). Перегрузки разделяются по полному списку параметров и `ArgumentType`, унаследованные цели приводятся к фактическому `declaringType`, динамические `TargetMethod`/`TargetMethods` и ручные `Harmony.Patch(...)` остаются `unknown`, а при проверке инжектируемых аргументов учитываются pass-through `Postfix` (первый параметр возвращаемого типа у не-`void` `Postfix`) и инжектируемые по типу параметры (`MethodBase`, `IEnumerable<CodeInstruction>`, `ILGenerator`, `Exception`). Для патчей Owlcat (`OwlcatModificationSettings.json` + `.patch`/`.jbp`) используется толерантный к комментариям и висящим запятым парсер JSON, а сравнение ведётся по GUID и путям `Data.*` с учётом дефолтного `_#ArrayMergeSettings = Replace` (`shared_guid_distinct_fields` vs `field_conflict` vs `potential_overlap`).


## 25.1.1 · Схема Сюжетного Атласа (`story_atlas` v1)

Спецификация [docs/STORY_ATLAS.md](docs/STORY_ATLAS.md) и синтетические фикстуры [checks/fixtures/story_atlas.json](checks/fixtures/story_atlas.json) задают единую схему SQLite (`user_version = 1`, раздельные снимки `artifacts/story-atlas/WOTR.sqlite` и `KM.sqlite`) для обеих версий Атласа (агентской CLI/MCP `pfkit_story` и человеческого веб-Атласа). Нельзя опираться только на существующий `story.sqlite`, так как он пропускает скаляры (`ShowOnce`, `AlignmentShift`, `MythicRequirement`, `DC`), булеву логику (`Operation`, `Not`, `OrAndLogic`), ветки `Conditional` (`IfTrue`/`IfFalse` — самое частое действие в обеих играх), `CueSelection.Strategy` и отделение точек входа (`DialogOnClick`, `CommandStartDialog`, `StartDialog`, `BookEvent`) от условий `DialogSeen`. В адаптере Kingmaker отсутствующие поля `Strategy`, `Operation`, `Not` и `Type` нормализуются в `First`, `And`, `false` и `Common`, а для оценки по `.zks` применяется трёхзначная логика (`true`/`false`/`unknown`) без подмены `unknown` (`UnitClass`, `CompanionInParty`, `CurrentDialog=true`, динамические `Evaluator`). Следующий шаг этапа 25 — [25.1.2](tasks/25.1.2.md).


## 25.1.2 · Сборщик `story_atlas.py`

Сборщик [src/Metadata/story_atlas.py](src/Metadata/story_atlas.py) (`build`, `status`, `verify`, `checks/StoryAtlasIndexTests.py`) строит отдельные локальные снимки `artifacts/story-atlas/WOTR.sqlite` и `KM.sqlite` (`user_version = 1`, атомарная публикация через временную БД + `integrity_check` + `os.replace`). В WotR `.jbp` признак удаления находится в `Meta.ShadowDeleted` (555 узлов), а перед `DETACH DATABASE loc` обязателен `db.commit()`. Пропуск не-сюжетных боевых типов при сохранении полного SHA-256-хеширования обеспечивает сборку KM за 47,5 с и WotR за 146,5 с с `0` ошибок. Следующий шаг этапа 25 — [25.1.3](tasks/25.1.3.md).


## 25.1.3 · Витрины `state_impact`, `reactivity_index` и `injection_hooks`

Схема `story_atlas.py` повышена до `FORMAT = 2` (`user_version = 2`) с тремя аналитическими витринами: `state_impact` (писатели с явным `conditional=1` для `Conditional`/`RandomAction`, читатели, жизненный цикл и `is_epilogue`; соседние конфликтующие этюды `m_ConflictingGroups` вычисляются живым join по `struct_edges` без `O(N^2)` раздувания, т.к. крупнейшая группа в WotR содержит 254 этюда), `reactivity_index` (10 категорий механической реактивности, включая `PlayerIs*`/`Mythic*` этюды, `BlueprintCheck`, `ShowCheck`, `AlignmentShift` и вставки `CueSequence`, без текстовых упоминаний) и `injection_hooks` (`answers_list`, `cue_sequence`, `cue_selection`, `etude_trigger` с оценкой риска). Для `BlueprintQuest` запрос `impact` сводит также `objective_impacts` дочерних целей. Следующий шаг этапа 25 — [25.2.1](tasks/25.2.1.md).


## 25.2.1 · Агентский формат и 8 CLI-команд (`story_atlas_query.py`)

Логика read-only запросов вынесена в [src/Metadata/story_atlas_query.py](src/Metadata/story_atlas_query.py) и экспортирована через [src/Metadata/story_atlas.py](src/Metadata/story_atlas.py) (`catalog`, `dialog`, `quest`, `search`, `impact`, `reactivity`, `hooks`, `export-md`). Графы диалогов используют детерминированный BFS с короткими алиасами (`D1`/`C1`/`A1`/`AL1`/`CHK1`), уровнями детализации `skeleton`/`standard`/`full` (экономия 6,3× на `MeetCamelia`), курсорной пагинацией по `(game, revision, action, params)` и едиными кодами выхода (`2=not_found`, `3=index_unavailable`, `4=stale_revision`, `5=invalid_cursor`) для прямой обёртки в MCP (`25.2.2`) и веб-Атласе (`25.3.1`).


## 25.2.2 · MCP `pfkit_story` (34 инструмента)

В [src/Mcp/McpServer.cs](src/Mcp/McpServer.cs) и [src/Mcp/ToolkitEngine.cs](src/Mcp/ToolkitEngine.cs) добавлен 34-й инструмент `pfkit_story` (`catalog`, `search`, `dialog`, `quest`, `impact`, `reactivity`, `hooks`) с общим пулом параллельных запросов (до 8), отменой `notifications/cancelled`, таймаутом 10 с, потолком 64 КБ (`result_too_large`) и точным маппингом кодов выхода `story_atlas.py` (`2→not_found`, `3→index_unavailable`, `4→stale_revision`, `5→invalid_cursor`). После перезапуска активного MCP-клиента пересобрать `src/Mcp/Mcp.csproj -c Release` для обновления резидентной DLL. Следующий шаг ветки агента — [25.2.3](tasks/25.2.3.md).


## 25.2.3 · Оценка сохранений `.zks` и проверка конфликтов (`story_atlas_save.py`)

Модуль [src/Metadata/story_atlas_save.py](src/Metadata/story_atlas_save.py) добавляет read-only трёхзначную (`true`/`false`/`unknown`) оценку формул условий по `header.json` + `player.json` (строго внутри `artifacts/saves` для WotR и `artifacts/kingmaker/saves` для KM с проверкой `PathGuard`, запретом symlink/junction и сверкой SHA-256) и действие `check_conflicts` / `check-conflicts` по `m_ConflictingGroups` (парные и активные в сохранении). Повторяемые ответы (`ShowOnce=false`), уже выбираемые ранее, возвращают `status="available"` с `seen=true`; исчерпанные одноразовые (`ShowOnce=true, ShowOnceCurrentDialog=false, seen=true`) — `status="seen"` (`showOnceExhausted=true`); `ShowOnceCurrentDialog`, `CurrentDialog=true`, `MythicRequirement`, `AlignmentRequirement` и кодовые условия — `unknown`. Коды выхода CLI `6→path_violation` и `7→invalid_save` проброшены в `ToolkitEngine.cs`. Ветка `25.2` завершена; после перезапуска MCP-клиента пересобрать `src/Mcp/Mcp.csproj -c Release`. Следующий шаг этапа 25 — [25.3.1](tasks/25.3.1.md).


## 25.3.1 · Веб-оболочка Сюжетного Атласа (`story_viewer.py`)

Точка запуска `Pathfinder Story Atlas.pyw` и сервер [src/Metadata/story_viewer.py](src/Metadata/story_viewer.py) работают только для чтения на `127.0.0.1` (одноразовый токен, строгий CSP `default-src 'none'; script-src 'self'; style-src 'self'` без inline-стилей, проверка `Host`/`Origin`, автозавершение по `leave`/`quit`). Фронтенд разнесён в `src/Metadata/story_atlas_ui/` (`index.html`, `app.css`, `app.js`) как модульный фундамент для `25.3.2`–`25.3.4`; в Kingmaker квесты группируются в дереве по `questGroup`. Следующий шаг этапа 25 — [25.3.2](tasks/25.3.2.md) (интерактивный граф диалога).


## 25.3.2 · Визуальный граф ветвления диалога (`graph.js`)

В [src/Metadata/story_viewer.py](src/Metadata/story_viewer.py) добавлено действие `dialog_graph` (полный BFS-граф до 1000 узлов с опциональным `rootNode`-фокусом и связанными квестами), а в [src/Metadata/story_atlas_ui/graph.js](src/Metadata/story_atlas_ui/graph.js) — 100% офлайн LR-движок раскладки DAG с DFS-выделением обратных петель (`↺ петля`), математической гарантией `0` перекрытий, миникартой, автосворачиванием крупных хабов (`> 70` узлов), подсветкой путей от корня, поиском `F3`/`Shift+F3` и режимом «Линейный скрипт» без нарушения CSP `style-src 'self'`. При прямых вызовах DOM `.append(...)`/`.replaceChildren(...)` обязательно фильтровать `null` (`.filter(Boolean)`), иначе DOM вставляет строку `"null"`. Следующий шаг этапа 25 — [25.3.3](tasks/25.3.3.md).


## 25.3.3 · Инспектор условий, последствий, реактивности и точек врезки (`inspector.js`)

Модуль [src/Metadata/story_atlas_ui/inspector.js](src/Metadata/story_atlas_ui/inspector.js) и расширенный [src/Metadata/story_viewer.py](src/Metadata/story_viewer.py) (`raw_node`, `reactivity_overview`, `refNames`/`reactivity`/`hooks`/AST в `dialog_graph`) добавляют правую 3-вкладочную панель («Узел и условия», «Последствия», «Сырой JSON»), оверлеи «Реактивность RPG» и «Точки врезки» на графе диалога (с копированием ТЗ-сниппета для агента) и обзорный экран реактивности по актам и 10 категориям (с CSP-совместимыми SVG-барами). Следующий шаг этапа 25 — [25.3.4](tasks/25.3.4.md) (наложение `.zks` и сравнение сохранений в веб-Атласе).


## 25.3.4 · Наложение сохранений `.zks` и сравнение веток в веб-Атласе (`save_overlay.js`)

Веб-Атлас переиспользует [src/Metadata/save.js](src/Metadata/save.js) (раздаётся как `assets/save.js`) и модуль [src/Metadata/story_atlas_ui/save_overlay.js](src/Metadata/story_atlas_ui/save_overlay.js) для клиентского разбора до 2 `.zks` файлов строго в памяти браузера (до 256 МБ, без отправки на сервер и без изменения файлов). Оверлей раскрашивает карточки графа диалога и макро-карты квеста (`available`/`seen`/`blocked`/`unselectable`/`unknown`), подсвечивает каждый лист AST в инспекторе (`✓`/`✕`/`?`), показывает diff-бейджи (`+ открылось`/`− закрылось`/`✓ пройдено`) и сводку отличий `A → B`, а несовпадающую игру отклоняет предупреждением. Ветка веб-Атласа (`25.3.1`–`25.3.4`) закрыта; финальный шаг этапа 25 — [25.4.1](tasks/25.4.1.md).


## Этап 25 завершён · Сюжетный Атлас (11/11)

Сквозная приёмка [25.4.1](tasks/25.4.1.md) подтвердила согласованность сырых дампов, CLI (`story_atlas.py`), MCP `pfkit_story` (34 инструмента) и локального веб-Атласа (`Pathfinder Story Atlas.pyw` / `story_viewer.py` + `story_atlas_ui/`) на WotR и Kingmaker (`StoryAtlasAcceptance.py`, `StoryAtlasBenchmark.py`, `StoryAtlasViewerTests.cjs` — все зелёные, `0` ошибок). Во всех ответах `pfkit_story` и в шапке веб-Атласа явно отмечено ограничение статического дампа (`sourceNote: "static_dump_only"` / `стат. дамп`). В `app.js` добавлен токен актуальности `renderSeq`, предотвращающий гонку рендеринга при быстрой смене экранов. Этап 25 полностью закрыт (`11/11`).


## Этап 13 завершён · Отчёт о последствиях обновления для модов (`13.3.2`, 10/10)

Инструмент [src/Metadata/update_impact.py](src/Metadata/update_impact.py) (`snapshot`, `compare`, тесты `checks/UpdateImpactTests.py`, инструкция [docs/MODCHECK.md](docs/MODCHECK.md)) сравнивает базовый и новый снимки API, блюпринтов (с локализацией) и карты патчей в пределах одной игры (`WOTR` или `KM`) строго в режиме чтения (`profileMutated: false`). Ключ отслеживания API использует короткое имя сборки (`assemblyShort|owner|memberName`), чтобы обновление `AssemblyVersion` без смены сигнатур не давало ложных поломок. Отсутствие базы фиксируется как `no_baseline`, а потерянный/пустой вход — как `incomplete_input` (код `2`) без массового удаления. Этап 13 полностью закрыт (`10/10`).


## Этап 23 · Реестр игровых классов (`23.1.1`)

Модуль [src/Metadata/class_registry.py](src/Metadata/class_registry.py) (`build`, `summary`, `inspect`, тесты `checks/ClassRegistryTests.py`) строит раздельные реестры `artifacts/classes/{WOTR,KM}-registry.json` с первичным ключом `(game, guid)` без слияния одинаковых имён (`DivineHunterArchetype`, `SeekerArchetype`, `LegendClass`/`FakeLegendClass`). Категории (`base`/`prestige`/`mythic`/`service`/`uncertain`) определяются по `BlueprintRoot.Progression` (`m_CharacterClasses`, `m_CharacterMythics`, `m_PetClasses`) и полям `BlueprintCharacterClass` (`MonsterMythicClass` вне `m_CharacterMythics` относится к `service/monster_mythic`; базовые архетипы `BardClass`, переиспользуемые служебным `BardClass_Penta`, сохраняют категорию `base` с указанием обоих родителей). Следующий шаг этапа 23 — [23.1.2](tasks/23.1.2.md).


## Этап 23 · Источники и достоверность выводов о классе (`23.1.2`)

Модуль [src/Metadata/class_evidence.py](src/Metadata/class_evidence.py) (`extract`, `evaluate`, тесты `checks/ClassEvidenceTests.py`, инструкция [docs/CLASS_LAB.md](docs/CLASS_LAB.md)) задаёт единую модель утверждений для Лаборатории классов: поле/метод (`sourceRef`), версия (`blueprintRevision`, `gameAssemblySha256`, `apiAssemblyVersion`), профиль модов (`modProfile`) и 6 видов свидетельств (`data`, `code`, `observation`, `calculation`, `interpretation`, `hypothesis`). Конфликты на одном свойстве сохраняют все версии и их ссылки, смена версии/профиля помечает записи как `stale` без удаления, а отсутствие `observation` всегда фиксируется как `not_observed` (`absenceOfObservationDoesNotDisprove=true`). Следующие шаги этапа 23 — [23.1.3](tasks/23.1.3.md) и [23.2.1](tasks/23.2.1.md).


## Этап 12 · Прогрессии персонажей и требования (`12.1.2`)

Модуль [src/Metadata/progressions.py](src/Metadata/progressions.py) (`build`, `diff-archetype`, `who-grants`, `mythic-paths`, тесты `checks/ProgressionsTests.py`) индексирует расы, классы, архетипы, `BlueprintFeatureSelection`, `BlueprintProgression` и мифические пути WotR в `artifacts/classes/{WOTR,KM}-progressions.json`. Опциональные варианты выборов всегда помечаются `optional_selection` (`guaranteed=false`), `Prerequisites` разделяются на `allOf`/`anyOf`, а в Kingmaker мифические пути явно возвращают `supported=false` (`mythic_paths_not_supported_in_KM`). Открыта карточка [23.1.3](tasks/23.1.3.md).

## 27.12.2026 · Книги и эффекты

Для 23.1.4 использовать Reports.spellbook из src/Metadata/mechanics.py с совпадающей ревизией прогрессий. Индекс Count равен кругу, ноль отличается от отсутствия элемента. Бонусы и объединённые книги требуют состояния персонажа. Поиск CLI с --source effects возвращает граф по имени или GUID способности. В nodes смотреть mechanics и исходные fields, в code — переходы к C#. Ссылки и условные действия не доказывают выдачу или срабатывание. Следом доступны 23.1.4 и 23.2.1.

## 27.12.2026 · Досье и обратный поиск

В src/Metadata/class_lab.py dossier выводит базовый класс по уровням. Повторные ссылки на один GUID в пределах уровня хранятся как пути, не как дополнительные выдачи. Для find различать прямую прогрессию и добавление архетипа. Сопоставлять компонент с флагом или действием, имя не является доказательством. [Проверка полноты и обработчики](docs/CLASS_LAB.md) разделяют статические данные и фактическое исполнение. При обновлении снимка повторить coverage для обеих игр. Следующий шаг — 23.3.1.

## 27.12.2026 · Редактор диалогов 19.1.2

Pathfinder Dialog Editor.pyw запускает src/Metadata/dialog_editor.py. Рабочий файл — JSON диалога Дозорного. ID и порядок узлов сохраняются, целевой реестр src/TestCompanion/blueprint-ids.json. Перед заменой файла вызывается dialog_builder.validate_and_compile на временной копии. C# и манифест создаёт штатный MSBuild. Для проверки пересборки использовать checks/DialogEditorTests.py --build. Игровые условия отдельно исследуются в 20.2.1.

## Решение владельца · Kitchen Sink

WrathMods.KitchenSink исключён из разработки и тестовых примеров Pathfinder Toolkit. Для 10.1.1 использовать базовую WotR. Мод отключён в OwlcatModificationManagerSettings.json, установленная папка сохранена для возможного отката. Фактическое состояние загрузки подтвердить при следующем запуске игры.

[Стратегический поиск](docs/STRATEGY.md) использует локальный индекс выбранной игры. Различать решения советников и финальные компоненты, отсутствующую стоимость оставлять неизвестной.

[Снаряжение и ИИ](docs/DISCOVERY.md) используют подтверждённые ссылки внутри игры. GUID спрайта хранить отдельно от блюпринтов. Различать базовый вес действия, подготовку способности и фактическое решение ИИ.

[23.2.4 и 23.3.1](docs/CLASS_LAB.md). Оценивать расход, ранг и выбор книги отдельно. В KM класс Spell Combat задаётся компонентом, в WotR берётся из BlueprintRoot. Free снимает ограничение слота, расход ресурса проверять независимо.

[23.2.3, 23.3.2, 23.3.3](docs/CLASS_LAB.md) · WotR. Разделять удержания ресурса и остаток, IsOn и IsStarted, отказ способности и прямое списание. Проверки ClassCombatTests.py используют локальный дамп и исходники. Сценарные команды и смены цели считать отдельно от наблюдений в игре.

[23.3.4–23.4.2](docs/CLASS_LAB.md) · WotR. class_build.py использует BasicFeatsProgression, слоты класса и требования из дампа. В recipes/class-builds.json выборы перечислены по порядку внутри слота. Проверять версию индекса, не смешивать игры. Для сравнения класса держать профили одинаковыми. Базовые спасброски с бонусами талантов не включают характеристики и экипировку.

[23.4.3 и 23.4.4](docs/CLASS_LAB.md) · WotR. class_build.py curve оценивает полные атаки без баффов. Для подтверждения крита сравнивать сумму с КБ напрямую. dip сравнивает единственную ветвь воин 4 → варвар 1 → воин 5 на уровнях героя 5 и 6. Циклы и повторное масштабирование проверяются только на связях рецепта, observed остаётся false.

[23.7.1](docs/CLASS_CONCEPT.md) и [23.5.5](docs/CLASS_LAB.md). Варианты защитника — проектные предположения. Выбор класса или архетипа зависит также от 23.5.2. Для Markdown сохранять идентичность по игре и GUID, выгружать только разрешённые поля, недоступные данные помечать. Не публиковать локальную выгрузку.

[12.2.3](docs/UNITY_RESOURCES.md) · Индекс ресурсов хранить локально в artifacts/resources по играм. При частичной сборке читать --partial и issues. Для 16.1.2 сохранять составной ключ и путь поля. Совпадение имени и заголовок UnityFS не доказывают идентичность объекта.

## 23.5.1 и 23.5.3 · Классы

Браузер и MCP используют общий запрос `classes` в blueprints.py. Курсор учитывает ревизию блюпринтов и содержимое индекса прогрессий. Базовые выдачи, удаления и добавления показаны отдельно для перехода к исходным полям. [Примеры](docs/CLASS_LAB.md).

## 23.5.2 и 23.5.4 · Сравнение

`pfkit_blueprints` с действием `mechanics` использует reverse, compare, curve и локальный индекс API. Сравнение ограничено эталонной парой WotR. В браузере сравниваем выбранный архетип с базовым классом. Ветка хранит собственный путь GUID, поэтому цикл сворачивается без потери параллельных ветвей. [Примеры](docs/CLASS_LAB.md).

## 12.2.7 · Выборы и восстановление

Досье связывает пары из decisions_*.json с репликами установленной игры. При сборке проверять общий узел, GUID и текст. История выбора не содержит надёжной хронологии. Показывать точку возврата только как кандидат для проверки. В Kingmaker RomanceLock закрывает счётчик и обе границы, в WotR CompleteEtude сам по себе не доказывает разрыв. Покрытие и ограничения — в [справочнике](docs/COMPANIONS.md). Карточка открыта до проверок обеих сторон развилок в игре.

## 18.2.2 · Дозорный в резерве

При подборе сверять AllCrossSceneUnits, включая ExCompanion. В пещерах возвращать на пост тот же экземпляр Remote с отдельной беседой CampDialog. Для перехода в Нитхолм брать m_exitPositon из Caves_To_Neathholm_Transition.jbp. [Проверка и границы](docs/TEST_COMPANION.md).


## 28.12.2026 · 18.2.3 и Дозорная

`PathfinderTestCompanion` переведён на `Gender.Female`, имя «Дозорная» (`Sentry`), портрет `PlayerFemaleHalfElfWarrior_Portrait` (`fffa210b164ce9549bf8ecc7f6a3fa34`) и префаб `1088cee2dc6a9144fbc95e84efa273b2`. В [Progression.cs](src/TestCompanion/Progression.cs) и [CompanionProgression.ps1](checks/CompanionProgression.ps1) реализован изолированный цикл `-pfprogression` (`TestCompanion.ps1 -ProgressionCycle`): штатный `LevelUpController` 1→2 Воин (`CleaveFeature`, `d809b6c4…`), `ItemSlot.InsertItem` (`StandardGreatsword` + `BreastplateStandard`), `GameHelper.KillUnit` + `UnitLifeController.ForceTickOnUnit`, `AbilityTargetIsDeadCompanion` (`blocked_alive` и `blocked_petrified`) и `ResurrectAndFullRestore` с холодной перезагрузкой и контролем `unitCount=1`. Проверено в WotR 2.7.0x (`18.2.3` закрыта).


## 28.12.2026 · Этап 18 завершён · Генератор каркаса спутника (`18.3.1`, 7/7)

Генератор [companion_scaffold.py](src/Metadata/companion_scaffold.py) (`schema: 1`, спецификация [companion-scout.spec.json](recipes/companion-scout.spec.json)) разделяет генерируемые файлы (`generated/CompanionSpec.g.cs`, `blueprint-ids.json`, `<Id>.csproj`, `Info.json`) и авторские (`authored/CustomHooks.cs`, `dialogs/recruitment.dialog.json`), сохраняя ручные реплики и хуки при перегенерации и останавливаясь при конфликте GUID с `WOTR.sqlite` или соседними реестрами. В [StoryProbe.cs](src/Bridge/StoryProbe.cs) `dialog_open` поддерживает поиск активных `MeetingNpc` области. Офлайн-тесты (`CompanionScaffoldTests.py --build`, 4/4) и живой прогон в WotR 2.7.0x (`DualCompanion.ps1`: одновременный найм «Дозорной» и сгенерированного «Разведчика», перевод только Дозорной в резерв, холодная перезагрузка без дубликатов и `extraNpc=0`) пройдены. Этап 18 полностью закрыт (`7/7`).

## 12.2.7 · История списков

В досье ShownAnswerLists подтверждает обработку списка. Проверять доступность вложенных ответов отдельно. При сравнении Kingmaker выводить симпатию и обе границы только для одного GameId с полными значениями. [Контроль Канеры](docs/ROMANCE_KM.md).

## 07.2.3 · Поздние копии Kingmaker

Для загрузки вне пролога явно передавать -ReadOnly при импорте и в KingmakerCycle. Bridge получает -pfkmreadonly при запуске, запрещает изменение цели и запись. Требования пролога остаются в обычном режиме. После тайм-аута dismiss проверять состояние UMM повторно. [Повторение](docs/KINGMAKER.md).

## 26.1.1 · Сеансы Kingmaker в MCP

Сценарий kingmaker использует общий реестр запусков, requestKey и отмену по owner. Отдельная библиотека выбирается через pfkit_list с game=Kingmaker. Не путать PID исполнителя с session.process игры. Состояние area_ready публикуется после сверки копии и запретов записи. После отмены дождаться cleanup. Для следующих действий расширять этот сеанс, не запускать вторую игру. [Контракт и повторение](docs/MCP.md).

## 26.1.2 · Диалоги Kingmaker

В MCP 36 инструментов. Для Kingmaker использовать km_dialog_state и km_dialog_select в подтверждённом сеансе. Брать GUID из DialogController.Answers, перепроверять CanSelect и ручной выбор участника. Системные ответы идут тем же путём. Факт выбора подтверждает ISelectAnswerHandler, переход проверяется после обработки очереди реплик. Для снимков использовать отдельный JsonSerializer из-за OptInContractResolver игры. [Контракт](docs/MCP.md), [контрольный разговор](docs/KINGMAKER.md).

## 19.2.1 · Личный квест Дозорной

[Оттиск на воске](docs/TEST_COMPANION.md) использует CampCue в резерве и штатный QuestBook. Состояние родителя и пяти целей проверяется перед показом и исполнением ответа. Награда через Player.GainMoney(25) только после подтверждения Completed. В сценарии -QuestCycle сверять фактическую прибавку с ожидаемой для текущей сборки модов. Не менять настройки ToyBox. Копию после принятия задания можно повторно использовать с -ReadOnly.

## 19.2.2 · Реакции Дозорной

[Книга Клэйма](docs/TEST_COMPANION.md) использует Answer_0015 → Cue_0016 в SavedCrusader_Tavern_Dialogue. Вставлять BookReaction только при неизменном единственном продолжении First. При конфликте уступать чужой вставке. Источником однократности служит штатная история ShownCues. BookRest требует успешного IRestFinishedHandler после BookReaction и свободного режима игры. Для повторения на копии Join использовать -ReactionCycle.

## 19.2.3 · Состояние отношений Дозорной

[Таблица отношений](src/TestCompanion/bond.json) общая для игры и досье. Стадия определяется точным набором выбранных ответов Дозорной. Доверие вычисляется из BookRest и завершения SealQuest, максимум два балла. Ветка обещания моделирует конфликт без изменения романов кампании. [Повторение](docs/TEST_COMPANION.md) через -BondCycle из копии после 19.2.2. После изменения правил пересобрать TestCompanion и каталог досье.

## 19.3.1 · Эпилог

FinalPage подключена к обычной CueSequence_Companions. Уход приоритетнее прежних отношений. [Поздняя проверка](docs/TEST_COMPANION.md) использует -FinaleCycle на копии шестой главы. EntityCreationController.AddEntity ставит создание в очередь, поэтому проверять состав следует отдельной командой после подготовки.

## 27 · Pathfinder Companion Studio

[План](stages/27-companion-studio.md) рассчитан на WotR. Разделять авторский проект, самостоятельный мод UMM и изолированные проверки Bridge. Первый рубеж — [найм в обычной игре](tasks/27.2.4.md).

## Перенос проектов спутников · 27.1.1

[Манифест v1](docs/TEST_COMPANION.md) ссылается на spec или на авторский реестр с диалогом. При открытии использовать companion_project.py, не запускать генератор, MSBuild или хуки. Смена каталога сохраняет GUID. Продолжение для самостоятельного UMM — [27.1.3](tasks/27.1.3.md), защиту TestCompanion сохранить.

## Сцены WotR · 21.1.1

[Проверка сцены](docs/ASSETS.md) использует Unity 2020.3.48f1 и тестовый UMM. PrepareBundles регистрирует .unity по имени без расширения. BundledSceneLoader запрашивает имя из OMM или lower-case + .scenes. Не копировать пакет в Bundles игры. Для теста возвращаем его из TryLoadBundle по точному имени, выгружает BundlesLoadService.

Для 21.1.2 сверить BlueprintAreaPart, BlueprintAreaEnterPoint и AreaEnterPoint.FindAreaEnterPointOnScene. NavMeshManager.SetNavMeshInternal при отсутствии GraphCache пропускает десериализацию, поэтому наличие графа само по себе не подтверждает навигацию комнаты. AreaEnterPoint проверяет RecastGraph первым в graphs и forcedBounds. В локальной AstarPathfindingProject вызов AstarData.SerializeGraphs() без параметров исключает узлы. При подготовке кэша явно включить nodes и проверить путь между маркерами после повторной десериализации.

## Караульная · 21.1.2

См. [RoomCycle](docs/ASSETS.md). В WotR 2.7.0x SceneLoader.LoadAreaCoroutine требует ровно два графа для области с группой. У плоской комнаты собственные AstarPath и NavMeshManager, RecastGraph и GridGraph строятся заново по месту. GraphCache оставляем пустым. Не использовать этот прямоугольник для геометрии с препятствиями. Целевой Game.LoadArea с AutoSaveMode.None запускается один раз, повторять после сбоя только из проверенной копии. На возврате в первую пещеру может открыться WakeUp. Допустимо только чтение состояния без вмешательства в диалог. Для квестовой зоны следующая зависимость — [17.1.1](tasks/17.1.1.md).

## Разведчик без Bridge · 27.1.3

Только явный --standalone у companion_scaffold.py генерирует [обычный UMM-мод](docs/TEST_COMPANION.md). По умолчанию сохраняется защита тестового режима. Не ставить обе сборки одновременно, совпадают id и GUID. Сам TestCompanion по-прежнему требует тестовый профиль. Проверка обычного мода выполнена в пустом меню, тестового — через DualCompanion -ReloadOnly.

## Декорация · 17.1.1

[DecorCycle](docs/ASSETS.md) использует отдельный префаб и устойчивый ключ PfKit17.Caves1.Beacon в статической сцене пещер. Объект принадлежит сцене, пакет освобождается при её выгрузке. Контроль beacon_read находится в Bridge и работает после снятия TestCompanion. Материал берётся из загруженных Owlcat/Lit и может различаться. Далее [17.1.2](tasks/17.1.2.md) и [17.2.1](tasks/17.2.1.md).

## 17.1.2 · Размещение в одном сеансе

Использовать [DecorEditor](docs/ASSETS.md) и checks/BeaconEditor.ps1 на изолированной копии первой пещеры. Сначала read, затем set, проверка overlap, blocksApproach и reachable, экспорт удачной позы в новый JSON до stop. Предпросмотр временный. Ключ и область проверяются при импорте. Следующая задача — [17.2.1](tasks/17.2.1.md).

## Сборка Metadata

Для API, modcheck и patch_map использовать Release. Путь задаёт api.READER, автоматическую сборку выполняет api.build_reader(). Краткий старт в README.md, подробные команды в GUIDE.md. Проверка без игры — checks/MetadataOffline.py после сборки Metadata.

## Авторские проекты WotR · 27.1.2

Исходники хранятся вместе с манифестом. Новый ID задаётся при создании, копия оставляет GUID. Проверка не исполняет код. Запись Studio проверяет временную копию и заменяет один файл, черновик привязан к исходным байтам. См. [демо](recipes/lantern/LanternWarden.companion.json).

## 29.12.2026 · Персонаж и разговоры

Один граф с несколькими корнями Dialog, CampDialog и авторскими диалогами. Технический ключ неизменен, label для графа. Реестр расширяет --sync, публикацию GUID хранит released. Проверка типизированных полей и --preview используют локальные WotR данные. Пример в recipes/lantern. Игровая часть собственного пакета в src/Metadata/companion, контроль — отдельно в src/Bridge и checks. В повышении уровня Skills предшествуют Features. Команда не подтверждает произвольный билд.

## 29.12.2026 · Лагерь и проверка UMM

В CapitalPartyMode спутник из PartyCharacters может быть в RemoteCompanions. Не полагаться на один role или Player.Party.Count. В party_state читать travelling, capital и inGame. Один созданный NPC до найма и один сохраняемый персонаж после, ExCompanion не возрождается. Для обычного запуска используй проверки в checks/CompanionPlayer.ps1 с отдельным одноразовым PfPlayerWitness. Не включать его, слоты или Bridge в пакет игрока.

## Спутники и сюжетные проверки

Стандартный проект должен собираться без ручного C#. Игроку нужны WotR и UMM. Проверяющий PfPlayerWitness существует только на время испытания, без связи с модом. Для обновлений фиксировать проверенные ID и значения через companion_project.py --freeze, сверять архив с Compatibility.json. Для вставок проверять изначальную и текущую NextCue, при конфликте пропускать вмешательство. Факт выбора разговора на отдыхе отличается от факта показа. Воспроизведение подтверждается через IBarkHandle непосредственно в AnimationsAndBarks. Путь на глобальной карте измеряется отдельно от подготовки карты.

## Условия, роли и проверка текста в WotR

Для правок диалога сохранять ключи существующих узлов. При добавлении сначала --sync, затем --check. Данные story.json сверяются с флагами, штатным журналом, регистрами выборов и ролями. Если нужна диагностика, --explain по Player.log возвращает причину вместе с правилом проекта. Ключи одного владельца нельзя искать по имени в другом моде.

Для активного спутника служит способность разговора. Проверяющий применяет companion_talk, для NPC и размещённого резерва использует interact. Кроме GUID сверять текст на снимке и visible из story_view. В генераторе оставлять ConditionsChecker.Conditions непустой ссылкой даже без условий. Некоторые моды предпросмотра ответов перечисляют этот массив без проверки null.

## 29.12.2026 · История авторского героя

Для постоянных этапов храним численные значения в реестре выпуска. В диалоге и условиях используем имена. Досье сопоставляет копию с текущими правилами и GUID. Отсутствующий числовой флаг остаётся неизвестным, даже если игра по умолчанию выдаёт ноль. Проверять отдельно запись в истории, техническую возможность выбора и видимые подписи ответов. В паре держать одноимённые ключи с разными GUID.

## 29.12.2026 · Вход, привал и путешествие

Вычислять расстояние в пути по сплайнам, вес маршрута показывать отдельно. До и после поездки сверять маркер. Для контроля эпилогов и привала нужны штатные события показа со строками. Старт без инструментов проверяется отдельно от прогона с наблюдателем. При изменении проверки API не принимать неизвестную сигнатуру за совпадение.

## Сюжетный журнал и поздние проверки

Проверять квест по сохранённым состояниям QuestBook, заголовкам и целям story_facts, изменениям золота и независимым загрузкам, как в checks/CompanionStory.ps1. Для финала в тестовой копии последнего этажа требуется спавнер Арилу. finale_prepare готовит только штатную сцену. На страницах эпилогов могут быть чужие кнопки «Продолжить». Выбирать исходный GUID для текущей страницы.

## 29.12.2026 · Эпилоги спутника

Для варианта финала расширять `story.endings`, использовать существующую последовательность и ссылку на исходный фон. В 27.3.5 проверены три исхода и отсутствие. Для повторения сначала получить состояние квеста в шестой главе, затем пройти `checks/CompanionEpilogue.ps1`. Не принимать прямой показ страницы за прохождение финала.

## 29.12.2026 · Маршруты авторских проектов

У `--routes` источники диалога и `story.events` одного автора. Адаптер WotR в `companion_state.py` читает проверенные копии через Story Atlas. Граф не выполняет код и не расширяет неизвестное внешнее условие до истины. Состояние и покрытие проверять отдельно.

## 29.12.2026 · Состояние добычи

Видимость группы объектов определяет правило найма. Применение сюжетной награды не привязано к открытию окна добычи. Для теста объекта проверять инвентарь, доступность и ID после выгрузки и холодного старта. Пример KeeperCache в recipes/lantern/story.json и checks/CompanionChest.ps1.

## 29.12.2026 · Обстановка спутника

Объекты в существующей зоне сохраняют собственные ключи при смене состава партии. Условие найма общее, содержимое и состояние взаимодействия раздельны. Для изменений размещения использовать --copy в изолированной ветви тестирования. Не загружать одну копию поочерёдно с двумя вариантами координат.

## 29.12.2026 · Пределы моделирования

Для проверки личного диалога применять --routes и --simulate по досье. Начальная точка CampDialog после найма. В --simulate new роль InParty задана условно. Переходы между сценами, реакции и броски проверять в игре. Сверять признак разблокировки раздельно от значения. При первом непроверенном действии остановиться, сохранить причину и остаток пути.

## 29.12.2026 · Привал и приоритет вставки

В рецепте Миры BeaconRest требует AcceptWatch или AskLens и присутствие участников. Засчитывать только реплики с фазой AnimationsAndBarks и ID обоих говорящих, сохранять продолжение оригинала. Условия и сопоставление сверять с текущими GUID игры через --anchors и --explain.

## 29.12.2026 · Приёмка маршрута спутника

Отделяем структурный граф, прогноз и подтверждение в WotR. Только пройденный диалог с чтением фактов и повторной загрузкой даёт passed. Сравниваем базовую и фактическую награды с учётом возможных модификаторов игры. После обрыва связи повторяем только идентичный запрос с тем же actionId в том же сеансе. Если исход неизвестен, сохраняем идентификатор и список неподтверждённых действий, останавливаемся до проверки. Выбор внешности начинается с --looks, затем проверяется в игре.

## 29.12.2026 · Маршруты Studio

Принимать управляемый прогон только после проверки сохранённого персонажа, фактов и истории в следующем процессе WotR. В result.json options хранит доступность ответов до выбора, null в expected значит отсутствие прогноза. После потери связи сохранять идентификатор исходной команды и непроверенные шаги. Не повторять выбор с новым идентификатором. Игровые шаблоны C# из src/Metadata не входят в исполняемый анализатор .NET.

## 29.12.2026 · Личная область

Проверять первое и повторное посещение после реальных условий кампании. В пещерах пролога завершить WakeUp штатным диалогом. Сверять весь строй за проёмом и доступный безусловный выход. [Проверка](checks/CompanionRoom.ps1) и [руководство](docs/COMPANION_GUIDE.md). Поддержаны одна область 6–32 м по каждой оси, один этаж и до одной подвижной двери. Диагностировать масштаб карты на чистом профиле. Не менять настройки сторонних модов.

## 29.12.2026 · Сравнение сюжетного прогресса

Для выпуска спутника сохраняй хеши входов, DLL и ZIP до прогонов. [CompanionUpgrade](checks/CompanionUpgrade.py) сверяет одинаковые исходные копии и наблюдения на двух сборках, загрузку архивов в игре и результаты после перезапуска. Утерянное наблюдение остаётся пробелом. Отсутствие версии в чистом сейве само по себе ничего не доказывает, нужна регистрация пакета в Player.log.

## 29.12.2026 · Архив спутника

Перед передачей зафиксируй ID через --freeze. Пакеты сохраняют GUID, типы, номера состояний и префикс локализации. [Установщик](src/Metadata/companion_package.py) проверяет их перед заменой, сохраняет предыдущую папку вне Mods и не заменяет чужие файлы. Откат только с подходящим сохранением. [Проверяющий](checks/Witness/Entry.cs) используется для теста изоляции через Steam отдельно от обоих ZIP.

## 29.12.2026 · Новый авторский спутник WotR

Начни с [руководства](docs/COMPANION_GUIDE.md) и [матрицы](docs/COMPANION_ACCEPTANCE.md). Для другого героя используй --new и новый ID, для продолжения открой существующий манифест. Малый пример [Тарен](recipes/courier/RainCourier.companion.json), полный [Мира](recipes/lantern/LanternWarden.companion.json). Сначала подтверди встречу, найм и перезапуск. Затем проверяй конкретные сцены. Для игрока достаточно ZIP и UMM. При тестировании без Bridge различай обычный запуск без дополнительных модулей и изолированное проигрывание с проверяющим. Приёмка Studio завершена для указанных сценариев. Следующая работа — собственная история автора.

## 29.12.2026 · Копии до решения, лаборатория и наблюдение в игре

Перед поиском сцены открой [Story](docs/STORY.md). В досье и `checkpoints.py decision` один расчёт по игровому времени. Даже при совпадении GameId и истории родство копий остаётся неизвестным. Порядок ответа восстанавливай по `choice` с исходными `cue` и `lists` в `timeline.cjs`, учитывай `gap`. В Kingmaker одно прощание Канеры доступно из двух списков. [Постановка для проверки](docs/KINGMAKER.md) действует в памяти изолированного профиля без записи.

В WotR различай эталон на копии кампании и `StoryLab`. Последний добавляет одну недостающую отметку разговора и сохраняет отдельную копию для перезапуска. При посторонних изменениях нужна сверка с записью той же исходной копии без подготовки. Лабораторное подтверждение не заменяет прохождение.

Если команда задержалась, читай `pfkit_status.bridgeSession` и [правила MCP](docs/MCP.md). Сопоставляй процесс, сеанс, кадр, последнее подтверждение, незавершённую запись или выбор. Не повторяй действие с новым ID до выяснения исхода. Для паузы, вызванной TeleportParty, используй `resume_after_transition` с новой областью и ID перехода. При неизвестной причине паузу сохраняй.

## Сравнение игр и Kingmaker Story

[Сравнение игр](docs/DISCOVERY.md) доступно через Client compare-games. Совпадение GUID не даёт права переносить реализацию. Учитывать revision отдельно для двух игр и фактическую DLL. [Сюжетные копии](docs/KINGMAKER.md) требуют явного -KmStory и ручного архива. Пролог, режим чтения и сюжетный прогон раздельны. После обрыва при записи проверять текущий status до saved и сверять один новый слот, затем stop/restore. В разных процессах подтверждать SHA256 входа и результата, историю и изменения до ответа, включая идентификатор списка.

## 26.1.5 · Прогулка и следующая встреча

[KingmakerStory -Mode Pair](docs/KINGMAKER.md) требует четыре независимых архива Bridge. Отчёт по NextOffer требует меню после реального входа в дом, выбора и реакции. Предикат CanShow сам по себе не подтверждает доступность. У лестницы проверяй видимость, у UnitAreaTransition состояние всей GroupCommand, при LootWindow соответствие перехода. Оставляй добычу на месте. Закрытие обоих счётчиков границ на 60 подтверждается только после согласия. В WotR [StoryRun](docs/STORY.md) проверяет варианты от подготовленного диалога.

## 30.12.2026 · Пауза в проверке романов

[12.2.7](tasks/12.2.7.md) отложена по просьбе пользователя. При новом поручении различай естественную прогулку Канеры, контроль WotR в StoryRun и технические постановки RomanceLab. Признак ArueshalaeRomance_Fail сам по себе означает предупреждение. Не выводи причину из общей реплики без однозначного источника. Зачтены лишь полные группы KM1 и KM2, подробности в [журнале](docs/LOG.md).

## 30.12.2026 · Профиль героя WotR

`combat_state` использует расширение версии 1 с проверкой capabilities через status. Старые клиенты и Kingmaker не отправляют новую команду. В изолированном Drive MCP принимает query с actor или actorGuid, необязательными target, ability, book, meta, modId и mvid. Параметр expect сверяет копию, класс, уровень, архетипы, активные ранги, экипировку и итоговые характеристики до боя. Образцы в [профилях](recipes/combat/midnight-profiles.json). Выбор цели и варианта при неоднозначности оставляй автору. В исходной сцене 10.1.1 цель дальше дальности заклинания.

## 30.12.2026 · Проверка боевой механики WotR

- Для новой способности начинай с [четырёх рецептов](recipes/combat/v2), [руководства](docs/COMBAT.md) и [контролей](checks/CombatTests.py). Установи только нужную тестовую сборку. Сравни MVID активной DLL с локальным пакетом до загрузки копии. При смене сборки или ожиданий новый прогон с новым ключом. Все адреса и сохранения только локально.
- Сначала проверяй `combat_state`. При неоднозначности уточни экземпляр, книгу и модификатор. Для другой дистанции подготовь новую копию отдельно. В режиме `combat` допустимо одно применение, ход времени до активного пошагового боя, без сохранения. После потери связи повтори прежний запрос с тем же ключом. При `insufficient`, `unknown` или незавершённом восстановлении нельзя засчитывать проверку.
- Выдачу проверяй отдельно от эффекта. `class_level` в изолированной лаборатории тратит заработанный опыт. `level.read` сравнивает две холодные загрузки и проверяет источник. В обоих случаях пример с Мирой требует пакета LanternWarden и её копий. Отсутствующее поле нельзя заменять нулём. Результаты и непокрытые ветви см. [журнал](docs/LOG.md).
- Исключение `ToyBox.BlueprintLoader.HandleChunks` встречается и без PathfinderToken. Проверяй стек в контрольной, основной и повторной сессиях. Не исключай его из сравнения. После записи копии сверяй сторонние настройки отдельно от Steam и сохранений. В тестах KitsunePortrait менял порядок записей.

## 30 декабря 2026 · Переносимая Windows-сборка

- Публичный пакет готовить из чистой ветки master с установленными играми и UMM. Команды `py -3.13 -X utf8 -B checks/WindowsPackage.py` и `py -3.13 -X utf8 -B checks/WindowsSmoke.py artifacts/windows/PathfinderToolkit-0.15.0-win-x64.zip`. Не копировать bin или рабочий каталог целиком. Загрузки рантаймов сверяются с SHA-256. Создаётся отдельный каталог MSBuild. Документация внутри архива — [START.html](checks/WindowsStart.html).
- `Pathfinder Toolkit.exe` запускает dark UI, `pfkit.exe <module>` выполняет модули Metadata, `pfkit.exe mcp` использует stdio. Сначала искать установленный SDK для сборки модов, приватный .NET — запасной вариант для вспомогательных процессов. Проверять моды командой `--audit` с ограниченным PATH после создания индекса API. Вложенный Python и CLI не должны подхватывать системную установку Python.
- Дамп из собственного blueprints.zip и локализация хранятся только в artifacts. Папка с автодампом сохраняется относительно установки, внешние каталоги задаются абсолютными путями. Повторить подготовку после патча игры. Не загружать paths.local.json, кеши, дампы, логи, сохранения или комплекты Nexus в репозиторий.
- Перед публикацией изменения GameControl проверять договор `tools/list` в `src/Mcp/Program.cs`, WindowsSmoke и обеих частях README. Текущие 59 инструментов включают world_army (army boolean) и world_enter (destination string). Для релиза дождаться Offline checks на актуальных SHA обеих веток.

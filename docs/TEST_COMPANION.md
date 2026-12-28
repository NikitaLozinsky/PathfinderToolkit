# Независимый спутник WotR · минимальный состав

[Карточка 18.1.2](../tasks/18.1.2.md) · [Паспорт Камелии](COMPANIONS.md) · [Реестр прототипа](../src/TestCompanion/blueprint-ids.json) · [Проверка снимков](../checks/RecruitmentCheck.py)

Цель — один персонаж в существующей области, короткий разговор, принятие в группу и сохранение после перезапуска. Здесь описаны ванильный пример и проверка отдельного тестового мода в WotR 2.7.0x. Номера строк относятся к локальному декомпилю этой версии.

## Собственные объекты

Шесть идентификаторов зарезервированы в отдельном реестре PathfinderTestCompanion. Это минимум выбранной схемы с разными состояниями NPC и спутника. В 18.1.3 регистрировались MeetingNpc, Dialog и Greeting. С 18.2.1 при запуске добавлены Companion, Join и Decline.

| Ключ и тип | Собственный GUID | Связи |
|---|---|---|
| MeetingNpc · BlueprintUnit | `9d0e8767d8ae4536b0667a9cb71644bc` | Нейтральный NPC. DialogOnClick.m_Dialog → Dialog. Без PretendUnit |
| Companion · BlueprintUnit | `4000eeeec53b4122aa8e8b893e3ca048` | Игровая фракция Player, собственный набор характеристик и уровня. Без компонента найма |
| Dialog · BlueprintDialog | `c3aadf871f4642918b3343fc02d4b39c` | FirstCue.Cues[0] → Greeting |
| Greeting · BlueprintCue | `f3439db45d5a40d69823866cfabb5671` | Реплика NPC. Answers[0..1] → Join, Decline. Пустые Continue и OnStop |
| Join · BlueprintAnswer | `d71b314045de4a889dc12d057910f6a9` | «Вступай в отряд». OnSelect.Actions[0] → Recruit, Recruited[0].m_CompanionBlueprint → Companion |
| Decline · BlueprintAnswer | `c990f2d0a96d4c6c887925c895c9c800` | «Нет». Пустой OnSelect. Оба ответа завершаются пустым NextCue |

**Регистрация.** До чтения сохранения зарегистрировать все шесть объектов по образцу [Token](../src/Token/Entry.cs) в BlueprintsCache.Init, при конфликте с чужим GUID остановиться. Не пересоздавать объекты при загрузке области. Вложенные компоненты, действия, условия и вычислители не требуют отдельных GUID блюпринта. Для пустых списков использовать инициализированные ActionList, CueSelection и ConditionsChecker. Не менять выпущенные GUID при переименовании. Для имени и реплик зарезервировать ключи PathfinderTestCompanion.Name, .Greeting, .Join, .Decline с полным префиксом. Имя юнита проходит через BlueprintUnit.LocalizedName → SharedStringAsset.String, текст диалога — через LocalizedString. Сверить обе локали после смены пакета.

### Появление и переход

1. Для первой проверки выбрана Prologue_Caves_1, GUID `bad465e5404604346bdf71ef50b3299a`. В 18.1.3 NPC появился в точке (118.7, 39.81, 153.57). Проходимость от других точек входа не проверялась. После загрузки проверить загруженную область, затем все состояния Companion в Player.AllCharacters и экземпляры MeetingNpc в сцене. При одном NPC использовать его. При уже нанятом, резервном, выбывшем или неоднозначном составе остановить создание. При пустой сцене и подтверждённом отсутствии спутника вызвать EntityCreationController.SpawnUnit с состоянием этой области. Метод требует SceneEntitiesState и корректный префаб (Kingmaker.Controllers/EntityCreationController.cs, 141–188). Не запускать повторно на каждом кадре.
2. Kingmaker.UnitLogic.Interaction/DialogOnClick.cs проверяет доступность и FirstCue, затем передаёт target в StartDialogWithUnit. В Kingmaker.Controllers.Dialog/DialogController.cs:414 FirstSpeaker берётся из scheduled.Unit. AddAnswers (837–869) принимает BlueprintAnswer напрямую. Отдельный BlueprintAnswersList для двух фиксированных ответов не требуется.
3. Для NPC мода задан Recruited[0].NPCUnit = DialogFirstSpeaker. Его GetValueInternal возвращает DialogController.FirstSpeaker. Перед действием проверить живой View и OriginalBlueprint равный MeetingNpc, отсутствие уже созданного Companion и совпадение области. При сомнении остановиться. Не передавать null в ChangeUnitBlueprint. Переход проверен в игре через DialogOnClick.Interact и DialogController.SelectAnswer. Ванильный пример найма на OnSelect — `World/Dialogs/c2_vs/GargoyleAttack/Ulbrig/Answer_0005.jbp`, но там используется UnitFromSpawner.
4. JoinParty наследует Recruit. MustBeInParty=false, MatchPlayerXpExactly=true. OnRecruitImmediate и OnRecruit пусты. Единственный вызов найма идёт через OnSelect. Если Player.Party.Count меньше шести, AddToParty=true. Для полной группы AddToParty=false. Тогда Recruit.SwitchToCompanion вызывает Player.RemoveCompanion, а RemoveCompanionInternal устанавливает CompanionState.Remote до проверки переполнения. Окно перестановки группы не требуется. Отказ оставляет NPC доступным для разговора и не создаёт Companion.
5. На первом найме Recruit.SwitchToCompanion → GameHelper.RecruitNPC → EntityCreationController.RecruitNPC. ChangeUnitBlueprint (284–317) помечает NPC на удаление, переносит View, позицию и ориентацию, получает новый UniqueId и помещает созданную сущность в Player.CrossSceneState. Player.AddCompanion (1009–1022) ставит InParty, добавляет ссылку в PartyCharacters и инвалидирует списки. Не вызывать AddCompanion второй раз.
6. Kingmaker.EntitySystem.Persistence/SaveManager.cs:977–1006 сериализует CrossSceneState в party.json. После загрузки сравнивать gameId и сохранённый instance спутника, проверять его GUID, состояние, портрет и экипировку. До и после преобразования ID NPC и спутника могут различаться. Для отката восстановить тестовый профиль и открыть исходную копию с исходной сборкой. Не удалять мод из единственного сохранения, где уже есть его объекты.

## Общие ресурсы для первой сборки

В таблице указаны **предлагаемые ссылки только для чтения**, сверенные по имени и типу в SQLite WOTR. Не изменять общие блюпринты и не брать их владельцев в качестве базы для клонирования. Оба юнита получают собственные массивы и компоненты. Различие между GUID блюпринта и AssetId префаба существенно.

| Поле | Объект | GUID |
|---|---|---|
| MeetingNpc.m_Faction | CutsceneNeutrals | `d64258e86eeb1d8479f35a9b16f6590a` |
| MeetingNpc.m_Brain | Dumb Monster Brain | `5abc8884c6f15204c8604cb01a2efbab` |
| Companion.m_Faction | Player | `72f240260881111468db610b6c37c099` |
| Companion.m_Brain | Character_Brain | `cf986dd7ba9d4ec46ad8a3a0406d02ae` |
| m_Race | HumanRace | `0a5d473ead98b0646b94495af250fdc4` |
| m_Portrait | HumanMaleTank | `67fd62af4daf4ab587b5ec77e96e9b7e` |
| Body.m_EmptyHandWeapon | WeaponEmptyHand | `20375b5a0c9243d45966bd72c690ab74` |
| Body.m_PrimaryHand | StandardLongsword | `6fd0a849531617844b195f452661b2cd` |
| Body.m_Armor | ChainshirtStandard | `c65f6fc979d5556489b20e478189cbdd` |
| AddClassLevels.m_CharacterClass | FighterClass | `48ac8db94d5de7645906c7d0ad3bcfbd` |
| Selections[0].m_Selection | BasicFeatSelection | `247a4068296e8be42890143f451b4b45` |
| Selections[0].m_Features[0] | Toughness | `d09b20029e9abfe4480b356c92095623` |
| Selections[0].m_Features[1] | Improved Initiative | `797f25d709f559546b29e7bcb181cc74` |
| Selections[1].m_Selection | FighterFeatSelection | `41c8486641f7d6d4283ca9dae4147a9f` |
| Selections[1].m_Features[0] | PowerAttackFeature | `9972f33f977fc724c838e59641b2fca5` |

- **Внешность.** Для обоих юнитов взять только Prefab.AssetId `d7d34a2cbeb4c6841905e87c51d04847` из CR3_Crusader_Human_PaladinMelee_Male_NoLoot (`7547d2bd2ef943539efb8c099571dda8`). Выбор фиксированной модели предполагает пустой m_CustomizationPreset, иначе SpawnUnit может подставить вариант. Одинаковая основа нужна для переноса View. Загрузка именно этого ресурса, портрет и отображение оружия требуют проверки в 18.1.3.
- **Статы.** Предлагаемый тестовый набор — мужчина, Medium, скорость 30 футов, нейтральное мировоззрение, СИЛ 15, ЛОВ 12, ВЫН 14, ИНТ 8, МДР 13, ХАР 10, RaceStat и LevelsStat — Strength. Числа и структура AddClassLevels сверены по CR0.5_Cultist_FighterMelee (`fbd199907bdc8b948a5afc7313ac29f5`). Его фракцию, мировоззрение, предметы и прочие компоненты не переносить.
- **Уровень.** Один AddClassLevels с Levels=1 и DoNotApplyAutomatically=false, без архетипа и заклинаний. Kingmaker.Blueprints.Classes/AddClassLevels.cs:131–136,344–438 применяет уровни и выборы. Значения в таблице входят в m_AllFeatures соответствующих выборов. Это кандидаты, окончательную выдачу и отсутствие незаполненных выборов проверить на экземпляре. Kingmaker.UnitLogic/UnitDescriptor.cs:804–858 задаёт расу, факты и тело. Выдать стартовые вещи через Body, без дополнительного Grant. Сверить количество до и после замены и загрузки.

## Что специфично для Камелии

- До найма `Units/Companions/Camelia/Camelia_NPC_Level1.jbp` содержит Components[3] — PretendUnit. Его m_Unit указывает на Camelia_Companion. Kingmaker.Blueprints/PretendUnit.cs вызывает UnitDescriptor.SetFakeBlueprint. Меняется Blueprint, OriginalBlueprint остаётся прежним. В новом моде это поведение не требуется.
- Не переносить m_AddFacts (Camelia_FeatureList и AttachAeonEyeBuffIfPlayerIsAeon), Components[4].m_Facts (GreenFaithCameliaFeature), Body.m_Neck (CameliaAmuletItem), Camellia_Portrait, CMP_Camelia_Barks и личные этюды. Не копировать спавнер сцены, UnitFromSpawner, проверку AnswerSelected, Аневию и урон в OnRecruit. Эти связи не участвуют в самом Player.AddCompanion.
- **Открытые вопросы.** UnitIsStoryCompanion присутствует у донора и проверяется в Game.cs:1849, SaveImportSettings.cs:187 и UnitHelper.cs:1266. В цепочке первичного AddCompanion проверки этого маркера нет. Не подключать его ради одного найма. Отдельно проверить доступность из резерва, смерть, реакцию на смену главы и поведение без AllowDyingCondition, ClassLevelLimit и MythicLevelLimit. Они не подтверждены как обязательные для исследуемого перехода.
- Наблюдение на ванильных сохранениях не доказывает корректность собственных блюпринтов. Согласие и отказ от одной точки, полный отряд, повторный разговор и перезапуск с модом относятся к [18.2.1](../tasks/18.2.1.md).

## Наблюдение до и после найма

Сравнены две ручные копии одного прохождения в Prologue_Caves_1. Между ними 20,385 секунды игрового времени. Каждая загружена в отдельном процессе WotR 2.7.0x. Это две точки существующего прохождения. Мы не воспроизводили ввод игрока и не подменяли сюжетные флаги.

| Признак | До | После |
|---|---|---|
| player.json → m_Dialog | Answer_0022 и Cue_0026 не встречались | Answer_0022 выбран, показаны Cue_0024, Cue_0025 и Cue_0026. Answer_0020 не выбран |
| Область → m_MainState.m_EntityData | У спавнера из Cue_0026 поле m_SpawnedUnit совпадает с m_Id записи UnitPlaceholderEntityData | Ссылка спавнера остаётся. Прежний NPC отсутствует среди юнитов области |
| area_units | 20 юнитов. У NPC originalGuid = `73775d22a1050a241aaa1ce8d560ba3f`, guid = `397b090721c41044ea3220445300e1b8`, active=true, playerFaction=false | 18 юнитов. Исходного NPC Камелии нет |
| party.json → m_EntityData | Нет экземпляра с Descriptor.Blueprint Камелии | Новый UniqueId, Descriptor.Blueprint и OriginalBlueprint равны GUID спутника, UnitPartCompanion.State = InParty |
| party_state и портреты | Один герой, резерв пуст | Герой, Сиила и Камелия, резерв пуст. ID Камелии совпал с party.json и PartyCharacters |

**Вывод.** Наличие GUID в player.json или видимого Blueprint в области не доказывает найм. Встречу проверяем по originalGuid, спавнеру и экземпляру. После найма ищем новый экземпляр в данных группы. Исчезновение двух юнитов из области согласуется с одновременным вступлением двух спутниц, но само по себе не идентифицирует их.

### Повторение

1. Собрать src/Bridge и src/Client в Release. Через [импорт](SAVES.md) выбрать две ручные копии WotR формата 2 из одной кампании в первой пещере, по обе стороны разговора MeetCamelia. Обычная игра должна быть закрыта. Проверить отсутствие незавершённого сеанса.
2. Выполнить команды по очереди. После каждого запуска дождаться PASS save cycle и подтверждения Originals unchanged. Взять ключ соответствующего каталога из строки Party report. При сбое выполнить [проверку восстановления](BRIDGE.md) до следующего запуска.

```powershell
./checks/SaveCycle.ps1 -ReadOnly -RecruitmentSnapshot -SaveId $beforeId
./checks/SaveCycle.ps1 -ReadOnly -RecruitmentSnapshot -SaveId $afterId
py -3.13 -B checks/RecruitmentCheck.py $beforeKey $afterKey
```

3. Проверка сопоставляет архивы запусков в artifacts/bridge с локальными копиями по SHA-256. Проверяются кампания, герой, область, сборка, ответ и реплика найма, NPC, состав группы, HUD и состояние спутника. При перестановке ключей проверка должна завершаться с ошибкой. Данный проверяющий сценарий относится к Камелии. Для нового спутника использовать его собственные идентификаторы и условия.

### Границы проверки реестра

Шесть GUID и технических имён не пересеклись с определениями WOTR 2861742a340c. GUID также не пересеклись с Token. Проверены все 15 пар имени и GUID общих ссылок и принадлежность трёх особенностей спискам m_AllFeatures. Схема проверена [валидатором](../src/Token/ValidateBlueprintIds.ps1) на временной копии рядом с пустым базовым реестром владельца PathfinderTestCompanion. Версия 0.1.0 используется для локальных испытаний. При регистрации проверяется занятость всех шести GUID. Релиза мода ещё нет.

## Проверка Дозорного · 18.1.3

[Мод UMM](../src/TestCompanion/Entry.cs) работает в тестовом запуске с аргументами `-pfkit` и `-pfprofile`. При инициализации проверяет занятость всех шести GUID. Для внешности создана собственная ссылка UnitViewLink на стандартный префаб. Блюпринт донора не загружается для правки. У Дозорного есть DialogOnClick с одним приветствием на русском и английском. В режиме Meeting проверяется только появление NPC и его сохранение.

Закрыть WotR. Собрать решение в Release. Взять ID ручного сохранения в Prologue_Caves_1 до найма Камелии. Для контроля сначала выполнить первую команду без установленного мода.

```powershell
./checks/SaveCycle.ps1 -SaveId $SaveId -ReadOnly -AreaUnits
./checks/TestCompanion.ps1 -SaveId $SaveId
```

Вторая команда временно устанавливает мод, проверяет NPC, добавляет одну монету в изолированной копии для проверки записи и запускает игру заново. Сравнить area-state.json в каталогах запусков под artifacts/bridge. Ожидается один активный MeetingNpc вне фракции игрока с тем же instance после загрузки. При прерывании сначала восстановить Bridge по журналу run.json. Сверить файлы мода с manifest.json в artifacts/companion-test перед снятием установки. Не загружать тестовую копию без мода.

### Передача модели при найме

`EntityCreationController.ChangeUnitBlueprint` помечает NPC для удаления и передаёт его View спутнику. До конца кадра NPC ещё находится в пуле. `EntityPoolEnumerator.MoveNext` проверяет IsInGame и подавление, но не DestroyMark. Поэтому после успешной передачи JoinParty выключает IsInGame только у прежнего собеседника с DestroyMark и пустым View. Штатный EntityDestructionController обходит AllEntityData и завершает удаление. Спутник остаётся под управлением Recruit.

После остановки игры Assert-CompanionLog проверяет архив GameLogFull.txt. Для найма обязательна запись об удалении MeetingNpc. Ошибка `UnitPlaceOnGroundController: data.View is null` для юнита мода прерывает проверку даже при успешном сохранении.

## Найм, отказ и резерв · 18.2.1

Закрыть WotR, собрать решение в Release. Нужны ID двух импортированных ручных копий без Дозорного. Для `$caveId` взять Prologue_Caves_1 до найма Камелии со свободным местом. Для `$fullId` нужна группа из шести в AlushinyrraHigherCity (`8217b05e37078414981d994151f0ffb1`). Проверки выполняются по очереди. Первые две начинают с одной и той же копии.

```powershell
./checks/TestCompanion.ps1 -SaveId $caveId -Choice Join
./checks/TestCompanion.ps1 -SaveId $caveId -Choice Decline
./checks/TestCompanion.ps1 -SaveId $fullId -Choice Full
```

| Сценарий | Ответ | Что проверяется после перезапуска |
|---|---|---|
| Join | Вступай в отряд | Один Companion в активной группе и на панели портретов. MeetingNpc исчез |
| Decline | Нет | В группе и резерве нет Companion. Тот же MeetingNpc снова предлагает оба ответа. Проверка закрывает разговор без нового выбора |
| Full | Вступай в отряд | Все шесть мест сохранены. Один Companion в резерве, в сцене нет второго NPC для найма |

[Сценарий](../checks/CompanionChoice.ps1) открывает разговор через DialogOnClick.Interact и один раз отправляет выбранный GUID в DialogController.SelectAnswer. Для Full тестовый флаг переносит точку встречи к герою в указанной области. В режиме проверки диалога монеты не добавляются. Ручной подход и щелчок мышью не воспроизводятся.

Для каждого запуска в `artifacts/bridge/<сеанс>` сохраняются снимки. В meeting.json видны доступные реплики, в after-choice.json — выбранный ответ, в area-state.json — юниты области. Сравнить before-choice.json с party-state.json до записи и затем с party-state.json нового процесса. Проверяются кампания, instance, оба GUID, роль, набор оружия и слоты всех персонажей. У Дозорного обязательны меч и кольчуга. При неизвестном результате остановиться, сверить журнал сеанса, выбранную реплику и состояние группы. Не отправлять ответ повторно. После восстановления окружения начинать с исходной копии.

## 18.2.2 · Состояние Дозорного

В тестовом моде лагерь — постоянный пост в Prologue_Caves_1. Это точка встречи (118,70 / 39,81 / 153,57), высоту уточняет поверхность. В других областях резерв не должен идти за группой. Дозорный определяется по Descriptor.OriginalBlueprint из [реестра](../src/TestCompanion/blueprint-ids.json) и UniqueId в party.json. При загрузке проверяются также Descriptor.Blueprint, единственный UnitPartCompanion.State и player.json → PartyCharacters.

| Переход | Источник в WotR 2.7.0x | Ожидаемый результат |
|---|---|---|
| InParty → Remote | Player.RemoveCompanion, RemoveCompanionInternal | Уходит из PartyCharacters, остаётся в RemoteCompanions. На посту виден и доступен для беседы |
| Remote → InParty | Player.AddCompanion | Тот же экземпляр, если в группе меньше шести участников |
| InParty → InPartyDetached | Player.DetachPartyMember | Временно исключён из состава. Обычный возврат из резерва запрещён |
| InPartyDetached → InParty | Player.AttachPartyMember | Возвращается только через завершение временного отделения |
| InParty или Remote → ExCompanion | Unrecruit.RunAction, DoUnrecruit | Исключён из обеих групп. Блокируются обычный возврат и повторный найм |

В [Roster.cs](../src/TestCompanion/Roster.cs) проверяются UnitPartCompanion.State и списки Player. В [Entry.cs](../src/TestCompanion/Entry.cs) AlreadyRecruited ищет существующего Дозорного среди AllCrossSceneUnits, включая ушедшего. Проверка используется перед созданием MeetingNpc и в JoinParty. Игра сама по себе не гарантирует запрет повторного найма через произвольные сценарные действия. На посту CampTalk открывает отдельный CampDialog с репликой CampCue без действия Recruit. При несовпадении состава, дубле или смене экземпляра остановите сценарий и сопоставьте последний control в events.jsonl с party.json.

Для запуска нужен SHA256 изолированной копии после Join из 18.2.1. Вторая сессия открывает результат первой. В режиме -ReadOnly можно отдельно повторить вторую часть по SHA256 копии в резерве. Все действия относятся к тестовой сессии, обычная игра не получает команд управления составом.

~~~powershell
dotnet build src/TestCompanion/TestCompanion.csproj -c Release
dotnet build src/Bridge/Bridge.csproj -c Release
./checks/TestCompanion.ps1 -RosterCycle -SaveId $joinedId
./checks/TestCompanion.ps1 -RosterCycle -ReadOnly -SaveId $reserveId
~~~

[Сценарий](../checks/CompanionRoster.ps1) передаёт действия через Bridge control только в отдельном режиме -pfroster. В каждом ответе control указаны исходное и новое состояние, команда, экземпляр, область, координаты и доступность разговора. Поле party внешнего ответа снято до команды. Для подтверждения нового состояния используйте следующий inspect. Переход проверяется через Game.LoadArea с AutoSaveMode.None, без прохождения сюжета.


## 18.2.3 · Прогрессия, экипировка, выживание и Дозорная

Тестовый спутник использует женский пол (`Gender.Female`), имя «Дозорная» (`Sentry`), портрет `PlayerFemaleHalfElfWarrior_Portrait` (`fffa210b164ce9549bf8ecc7f6a3fa34`) и префаб `1088cee2dc6a9144fbc95e84efa273b2` (`RuinsRaid_Crusader_Human_PaladinMelee_CutsceneFemale`).

В [Progression.cs](../src/TestCompanion/Progression.cs) и [CompanionProgression.ps1](../checks/CompanionProgression.ps1) реализована проверка жизненного цикла в отдельном режиме `-pfprogression`:

~~~powershell
dotnet build src/TestCompanion/TestCompanion.csproj -c Release
dotnet build src/Bridge/Bridge.csproj -c Release
./checks/TestCompanion.ps1 -SaveId $joinedId -ProgressionCycle
~~~

- Повышение уровня 1→2 Воин идёт через штатный `LevelUpController.Start` с выбором `CleaveFeature` (`d809b6c4ff2aaff4fa70d712a70f7d7b`) и распределением всех очков навыков (`SkillPointsRemaining == 0`).
- Смена экипировки идёт через `u.Inventory.Add` + `ItemSlot.InsertItem` (`StandardGreatsword` `2fff2921…` и `BreastplateStandard` `9809987c…`).
- Смерть и воскрешение проверяются через `GameHelper.KillUnit` + `UnitLifeController.ForceTickOnUnit`, компонент ограничений `RaiseDead` (`AbilityTargetIsDeadCompanion`: отказ `blocked_alive` на живой, разрешение на мёртвой, отказ `blocked_petrified` при `UnitCondition.Petrified` в read-only сессии) и `UnitDescriptor.ResurrectAndFullRestore`.
- Холодная перезагрузка сверяет `party.json` и живой `inspect`: совпадение `instance`, 2-й уровень, факт `CleaveFeature`, новую экипировку, состояние `Conscious` с полным HP, женский пол/имя/портрет и отсутствие дубликата (`unitCount == 1`).


## 18.3.1 · Генератор каркаса второго спутника

Генератор [companion_scaffold.py](../src/Metadata/companion_scaffold.py) создаёт воспроизводимый UMM-проект спутника WotR из JSON-спецификации (`schema: 1`, пример — [companion-scout.spec.json](../recipes/companion-scout.spec.json)).

~~~powershell
py -3.13 -B src/Metadata/companion_scaffold.py recipes/companion-scout.spec.json --out artifacts/companion-scaffold/PathfinderScoutCompanion
py -3.13 -B checks/CompanionScaffoldTests.py --build
./checks/DualCompanion.ps1 -SaveId $caveId
~~~

- **Генерируемые файлы** (`generated/CompanionSpec.g.cs`, `blueprint-ids.json`, `blueprint-ids.released.json`, `<Id>.csproj`, `Info.json`) пересобираются детерминированно (побайтово идентично при повторе).
- **Авторские файлы** (`authored/CustomHooks.cs` с partial-хуками `OnLocalizeCustom`, `OnUnitBuilt`, `OnBeforeRegister` и `dialogs/recruitment.dialog.json`) создаются один раз и сохраняются при перегенерации.
- Перед записью проверяются все ванильные ссылки в `WOTR.sqlite` и отсутствие коллизий GUID с `WOTR.sqlite` и всеми `src/*/blueprint-ids.json`.
- `checks/DualCompanion.ps1` проверяет в живой WotR одновременную загрузку «Дозорной» и сгенерированного «Разведчика», найм обоих, независимые состояния (`Sentry=reserve, Scout=party`) и холодную перезагрузку без дубликатов.

[Карта баз и сигнатуры](INDEXES.md) · [MCP](MCP.md) · [Этап 11](../stages/11-discovery.md)

# Поиск из проекта мода

Прочитай локальные AGENTS.md и CODEX.md. Выбери игру по целевой сборке проекта. Kingmaker_Data и KM_PATH означают KM, Wrath_Data и WOTR_PATH означают WOTR. Пространство имён Kingmaker встречается в обеих играх. Если проект поддерживает обе игры, выполняй два отдельных запроса.

В MCP вызови pfkit_search с аргументами `{"game":"WOTR","query":"Огненный шар","source":"all","limit":5}`. При отсутствии инструмента из каталога мода в RiderProjects выполни в PowerShell

~~~powershell
$kit = Join-Path $HOME 'RiderProjects/PathfinderToolkit'
$client = Join-Path $kit 'src/Client/bin/Release/net8.0-windows/Client.dll'
if (!(Test-Path $client)) { dotnet build "$kit/src/Client" -c Release }
$game = 'WOTR' # KM для Kingmaker
dotnet $client search $game RuleAttackRoll --text
dotnet $client search $game 'Огненный шар'
dotnet $client search $game 2d81362af43aeac4387a3d4fced489c3 --source blueprints --limit 5 --page 2
~~~

Требуется Python 3.13 через py. Без --text возвращается JSON версии 1. Точная строка перевода ведёт к ключу, затем к полю блюпринта, GUID и ссылкам. Для перегрузки передай полную сигнатуру. В источнике api ответ по классу показывает пример конструктора. Для всех перегрузок используй [команду find](INDEXES.md). Сверяй игровой API по декомпилу соответствующей игры.

| Источник | Что проверить |
|---|---|
| localization, blueprints, story | Текст RU/EN, ID или имя объекта, входящие ссылки и поля условий |
| code, libs, api | Объявление C#, библиотеки WotR, сигнатура DLL |
| mods, installed | Ссылка из мода или упоминание слова, состояние загрузчика по точному имени |
| all | Все доступные для игры источники |

Лимит 1–20 на источник, страницы CLI 1–100. more перечисляет источники со следующей страницей. Сравнивай revision между страницами. Для навигации используй последний элемент id объекта или target ссылки с той же игрой. Совпадение имени и упоминание слова требуют проверки. Поле enabled описывает конфигурацию загрузчика.

При partial сообщи, какая база missing или invalid. empty означает, что точных совпадений нет. Если dll отличается от current, изменилась версия игры, или ревизия external, сверь исходник через переменные KM_DECOMPILED или WOTR_DECOMPILED и данные в KM_BLUEPRINTS или WOTR_BLUEPRINTS. Для WotR полный дамп лежит во вложенном blueprints. Не подменяй отсутствующую базу другой игрой. Изменение источников проверяй отдельно командой обновления без --apply.

Для полного [досье спутника](COMPANIONS.md) используй Client companion с именем или основным GUID.

## Проверка и обновление

Из корня Toolkit под Windows с Python 3.13, graphify, networkx, json5, PowerShell 7 и .NET 8. Для сборки нужны экспортёры из [локальной карты](INDEXES.md). Поиск работает без игры и ничего не перестраивает.

~~~powershell
py -3.13 -B src/Metadata/refresh.py WOTR
py -3.13 -B src/Metadata/refresh.py WOTR --apply
py -3.13 -B src/Metadata/refresh.py KM
py -3.13 -B src/Metadata/refresh.py KM --apply
~~~

Без флага выводится план без записи. Пустой объект означает отсутствие изменений входов. --apply берёт блокировку одной игры. Сборка проверяет схему и integrity_check SQLite, структуру графов и повторно снимает отпечатки перед публикацией. При ошибке, Ctrl+C или смене входов прежний current.json остаётся доступен. Повтори команду после стабилизации файлов. После успешной замены можно вернуть предыдущий набор командой `py -3.13 -B src/Metadata/refresh.py WOTR --rollback` или аналогично для KM. Откат не меняет игру.

| Представление Toolkit | Входы и порядок обновления |
|---|---|
| api | SHA-256 DLL Managed. Первый запуск проверяет готовый индекс 11.1.3, при расхождении собирает новый |
| localization | ruRU и enGB из StreamingAssets, включая дополнительные пакеты KM |
| blueprints | Дамп и экспортированный bp.sqlite |
| story и графы сюжетов | bp.sqlite и локализация. Переводы меняют также texts в story.sqlite |
| code, libs, mods | Декомпилы, граф основного C# для code и libs, профильные внешние SQLite |
| installed | DLL и манифесты модов, Params.xml, настройки OMM, изменения блюпринтов |

Единица публикации — снимок Toolkit в artifacts/indexes/ИГРА. current.json указывает на неизменяемые каталоги ревизий. Старые поколения сохраняются, так как файлы из них могут использоваться текущим снимком и читателями. При отсутствии первого снимка поиск обращается напрямую к внешним источникам. Самостоятельная команда api.py build обновляет исходный индекс 11.1.3. Для опубликованного набора запускай refresh.py.

Внешние дампы, декомпилы и их первичные SQLite готовит владелец соответствующего экспорта. При изменении дерева без обновления соответствующей SQLite команда останавливается с Re-export external index. Обнови указанный внешний экспорт и повтори --apply. После патча игры проверь, что декомпил и дамп соответствуют DLL. Для больших деревьев .cs и дампов отпечаток учитывает относительный путь, размер и время изменения. Правку с тем же размером и восстановленным временем он пропустит. Для DLL, переводов, настроек, графа C# и SQLite используется SHA-256. Перед запуском локальных экспортёров проверяются их хеши. Если экспортёр изменился, нужно проверить код и схему перед обновлением EXPORTERS.

## Снаряжение и ИИ

После индексации блюпринтов используйте точное имя или GUID. Для ссылок на C# нужен снимок code. Команды выполняются из корня проекта.

```powershell
py -3.13 -B src/Metadata/discovery.py WOTR AWayOutItem --source equipment
py -3.13 -B src/Metadata/discovery.py WOTR BreastPlateofConstitution --source equipment
py -3.13 -B src/Metadata/discovery.py KM BrevoySoldierMage --source ai
py -3.13 -B src/Metadata/discovery.py KM BrevoySoldierSupportMage --source ai
py -3.13 -B src/Metadata/discovery.py WOTR Octavia_Companion_AshGiant --source ai
```

Начните с nodes[root]. Поле links содержит путь исходного поля и GUID цели. В nodes раскрываются связанные объекты выбранных типов, каждый GUID один раз, до 128 узлов. Остальные ссылки можно использовать для отдельного поиска. missing означает отсутствие определения, unreadable — ошибку чтения, limit — предел обхода.

### Оружие и броня

В intrinsic указаны собственные поля предмета и его типа. В activation собраны параметры применения. У AWayOutItem компонент WeaponEnhancementBonus зачарования Enhancement5 даёт значение 5. DeathWardCast ведёт к отдельному эффекту DeathWard. В BreastPlateofConstitution зачарование Constitution4 содержит AddStatBonusEquipment с Value 4 в wear. В items каждого зачарования перечислены ссылающиеся предметы и позиции m_Enchantments. Пустой список не задаёт величину бонуса.

В attackTriggers вынесены компоненты с полями OnlyHit или OnlyOnFirstHit. Проверяйте значения флагов и условия самих действий. Остальные компоненты доступны по исходным путям. Для WOTR iconGuid и iconReferences связывают записи через Data.m_Icon.guid, сам спрайт не извлекается. В KM имя спрайта не преобразуется в GUID.

### Как ИИ выбирает действие

У BrevoySoldierMage и BrevoySoldierSupportMage поле Brain ведёт к BrevoyMageSupportBrain. В Actions есть AcidArrowAiAction с Ability → AcidArrow. Отдельная ветвь AddFacts ведёт к BrevoyMageSupportLevel5 или BrevoyMageSupportLevel7. В обеих есть Components[0].SelectSpells[1] и MemorizeSpells[5–6] с тем же GUID заклинания.

В KM DecisionContext.cs:243 устанавливает начальный балл BaseScore (здесь 1,5). AiAction.cs:69–94 учитывает ActorConsiderations и TargetConsiderations, включая дополнительные проверки. Среди критериев цели есть TrollRegenerationRemoval и AttackTargetsPriority. BlueprintAiCastSpell.cs проверяет способность, книгу и исчерпание через GetAbilityForUse, GetSpellbookForUse и IsExpended. В WOTR начальный балл задаётся в DecisionContext.cs:299, а у AcidArrowAiAction в m_TargetConsiderations только AttackTargetsPriority. Ссылки на исходники типов находятся в code. computedPriority остаётся null до наблюдения боя. Порядок применения шаблонов и фактическая доступность заклинания в конкретном раунде не моделируются.

## Сравнение двух игр

При переносе мода начните с двух независимых записей. Входная игра указывается первой. Нужны локальные индексы blueprints, localization и api обеих игр и их дампы по [переменным окружения](TOOLS.md).

```powershell
$client = 'src/Client/bin/Release/net8.0-windows/Client.dll'
dotnet $client compare-games KM Fireball --text
dotnet $client compare-games WOTR 2d81362af43aeac4387a3d4fced489c3 --type BlueprintAbility
py -3.13 -B -X utf8 src/Metadata/game_compare.py KM PuzzleDoor --text
py -3.13 -B -X utf8 checks/GameCompareTests.py
```

Без `--text` возвращается JSON. При нескольких записях уточните имя коротким типом или GUID. Для явной цели задайте `--target` с GUID либо точным именем во второй игре. Автоматический поиск последовательно проверяет GUID, имя с коротким типом и только имя. Неоднозначная выборка содержит до 20 кандидатов. Если указанная цель отсутствует, поиск не переключается на другой вариант.

`left` и `right` содержат идентификатор [игра, GUID], относительный источник, хеш, ревизию индексов, сведения о сборке, поля и компоненты, переводы, класс и объявленные в нём сигнатуры. Версия установленной сборки берётся из Version.info, совместимость самой DLL проверяется по SHA256. Дамп KM сверяется по идентификатору, имени и типу, так как его индекс не содержит хеша файла. Вложенные значения и длинные строки сравниваются по каноническому JSON и хешу. Изменение формата сериализации тоже попадёт в различия. `diff` разделяет поля только слева, только справа и изменившиеся. В текстовом режиме длинные списки сокращены.

У Fireball совпадает GUID, но различаются поля, переводы и сигнатуры. У PuzzleDoor различаются и типы. При `type_conflict` прямую замену исключите. Даже при `unverified` для переноса проверьте поведение отдельно. `ambiguous` и `not_found` описывают выборку. `partial` и `unavailable` означают нехватку подтверждённых источников и код выхода 1. Мод и индексы остаются без изменений.

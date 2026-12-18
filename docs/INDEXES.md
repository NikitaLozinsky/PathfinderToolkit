[План](../stages/11-discovery.md) · [Карточка](../tasks/11.1.1.md) · [Окружение](TOOLS.md)

[Единый поиск, MCP и обновление снимков](DISCOVERY.md)

# Где искать данные Kingmaker и WotR

Для быстрого запроса выбирай SQLite по таблицам ниже. Чтение больших JSON нужно только для исследования или экспорта. Все пути в двух картах даны от указанной переменной окружения, время изменения файлов — UTC 17 декабря 2026. Разделители тысяч — пробелы. Измерения относятся к локальному снимку.

## Kingmaker

| Источник | Путь | Объём | UTC | Схема |
|---|---|---|---|---|
| Исходники | KM_DECOMPILED/graphify-out/graph.json | 51 827 узлов, 167 087 рёбер | 16:55 | G1 |
| Быстрый поиск C# | KM_DECOMPILED/graphify-out/km.sqlite | 51 827 узлов, 1 063 998 упоминаний | 16:55 | 68f25f9c91 |
| Блюпринты | KM_BLUEPRINTS/graphify-out/bp.sqlite | 85 308 файлов, 93 193 узла | 17:04 | 2ab25982f4 |
| Переводы | KM_BLUEPRINTS/graphify-out/localization.sqlite | 64 009 ключей | 19:45 | 8696df996b |
| Сюжет | KM_BLUEPRINTS/graphify-out/story/story.sqlite | 46 314 объектов, 116 100 ссылок | 20:31 | c87f9718d7 |
| Код модов | KM_REFS/decompiled/graphify-out/mods.sqlite | 11 776 узлов, 450 атрибутов патчей | 19:56 | e09d466bf3 |
| Установка | KM_REFS/installed/graphify-out/graph.json | 67 узлов, 227 рёбер | 20:08 | G1 |

Отдельный индекс src_libs в проверенном окружении Kingmaker не обнаружен. Для сюжетных состояний использовать флаги и истории спутников. Тип BlueprintEtude в дампе отсутствует. Тексты из strings могут отличаться от перевода установленной игры. Для RU и EN используй translations, а для происхождения — sources.

## Wrath of the Righteous

| Источник | Путь | Объём | UTC | Схема |
|---|---|---|---|---|
| Исходники | WOTR_DECOMPILED/graphify-out/graph.json | 82 747 узлов, 273 284 ребра | 16:31 | G1 |
| Библиотеки и основной C# | WOTR_DECOMPILED_LIBS/graphify-out/libs.sqlite | 123 619 узлов, 14 416 файлов | 19:52 | 95fedf7871 |
| Поиск класса из блюпринта | WOTR_BLUEPRINTS/graphify-out/code.sqlite | 82 747 строк symbols | 18:24 | 6e2f8f0a3b |
| Блюпринты | WOTR_BLUEPRINTS/graphify-out/bp.sqlite | 304 358 путей, 274 823 узла | 18:26 | b2075eb769 |
| Переводы | WOTR_BLUEPRINTS/graphify-out/localization.sqlite | 110 401 ключ | 19:40 | 828c6a063d |
| Сюжет | WOTR_BLUEPRINTS/graphify-out/story/story.sqlite | 106 314 объектов, 278 155 ссылок | 20:31 | c87f9718d7 |
| Код модов | WOTR_REFS/decompiled/graphify-out/mods.sqlite | 32 658 узлов, 105 атрибутов патчей | 20:00 | e09d466bf3 |
| Установка | WOTR_REFS/installed/graphify-out/graph.json | 575 узлов, 1 572 ребра | 20:09 | G1 |

В libs.sqlite отделяй scope=src от scope=libs. Повторный подсчёт src через code.sqlite завысит охват. docs содержит XML-описания BlueprintCore. Для перехода к реализации проверяй файл. В WotR есть этюды и группы конфликтов. extras.sqlite служит промежуточным входом сборки bp.sqlite.

## Какие связи переиспользовать

| Запрос | Ключ и переход | Граница достоверности |
|---|---|---|
| Объект и потребители | bp.nodes.id → edges.src или edges.dst, затем второй конец и path. files.id раскрывает пути | Фильтровать rel. Тип компонента, ресурс и объект различаются. В WotR учитывать meta.deleted по file |
| Текст → объект | search.rowid → translations.rowid внутри одной базы, далее translations.key → bp.strings.key → strings.src | Один ключ может иметь несколько владельцев. Пустые ключи исключать. Без совпадения оставить перевод |
| Диалог и задание | objects.id → links.src/dst, texts.src и texts.key | Для маршрута только flow=1. Условие, действие и структурная достижимость не гарантируют доступность в игре |
| Код | nodes.id → edges.src/dst. Для refs в Kingmaker есть file, в libs и mods использовать fileid → files.id | Поиск слова включает комментарии. Проверять namespace, файл и строку. Метаданные DLL исследует [11.1.2](../tasks/11.1.2.md) |
| Пример мода | guids.guid → bp.nodes.id в одной игре, guids.fileid или patches.fileid → files.id | Совпадение GUID может быть константой. Атрибут не доказывает применение патча |
| Установленный профиль | graph.nodes[].id → links[].source/target, смотреть kind, relation и enabled | Различать UMM и OMM. Отсутствие записи даёт unknown. Сверять сборку и версию перед сопоставлением с декомпилом |

### Согласование с 09.1.1

У Kingmaker файл вида имя.GUID.json и ссылки Blueprint:GUID:имя, у WotR основной дамп во вложенном blueprints, в .jbp поля AssetId, Data и ссылки !bp_GUID. Сохранять исходное поле и путь. Имя файла, GUID типа и значения Resource не подменяют AssetId. Для исключений сохранять синтетический ID отдельно. Не считать повторные пути отдельными объектами.

Для [09.1.1](../tasks/09.1.1.md) это карта имеющихся производных данных. Сверка сырых файлов на баффах и классах, стоимость чтения заголовков и синтетические фикстуры остаются в той карточке.

## Повторение наблюдений

Из корня Toolkit выполни в PowerShell с Python 3.13 и SQLite FTS5. Скрипт исследования читает каждый основной граф целиком по очереди. Все исходные SQLite открываются только для чтения.

~~~powershell
py -3.13 checks/IndexSurvey.py --check-missing
foreach ($game in 'KM','WOTR') {
    $b = [Environment]::GetEnvironmentVariable($game+'_BLUEPRINTS') + '/graphify-out'
    $r = [Environment]::GetEnvironmentVariable($game+'_REFS')
    $phrase = if ($game -eq 'KM') { 'Амири это был мой долг' } else { 'Камелия прекрати уже' }
    py -3.13 "$b/bp.py" Fireball out --rel Blueprint --limit 1
    py -3.13 "$b/loc.py" "Огненный шар" --limit 1
    py -3.13 "$b/bp.py" RuleAttackRoll code --limit 1
    py -3.13 "$b/loc.py" $phrase --kind BlueprintCue --limit 1
    py -3.13 "$b/story/story.py" $phrase text --kind BlueprintCue --limit 1
    py -3.13 "$r/decompiled/graphify-out/mods.py" Fireball bp --own --limit 1
    py -3.13 "$r/installed/mods.py" "*" list --limit 1
}
py -3.13 "$env:KM_DECOMPILED/graphify-out/km.py" RuleAttackRoll --limit 1
py -3.13 "$env:WOTR_DECOMPILED_LIBS/graphify-out/libs.py" RuleAttackRoll --scope src --limit 1
py -3.13 "$env:WOTR_DECOMPILED_LIBS/graphify-out/libs.py" VirtualList --scope libs --limit 1
py -3.13 "$env:WOTR_BLUEPRINTS/graphify-out/story/story.py" 668da1b9a4aa62d40841b44ddc78c8fc out --rel EtudeStatus --limit 1
~~~

| Контроль | Kingmaker | WotR |
|---|---|---|
| Fireball | $.Components[1].SpellList → WizardSpellList, пример CallOfTheWild | $.Data.Components[1].m_SpellList → WizardSpellList, пример ExpandedContent |
| RuleAttackRoll | bp.py и km.py указывают на строку 14 | bp.py и libs.py указывают на строку 16 |
| loc.py и story.py | Cue_0001, 7d6053ff4ea84a244a41333029449ad2 | Cue_0018, 16097449d9a41464489d7b992bbceb88 |

У Fireball совпадает GUID 2d81362af43aeac4387a3d4fced489c3, полное имя типа в Kingmaker и короткое в WotR различаются. Строки RuleAttackRoll подтверждены по C#. В WotR VirtualList найден в Owlcat.Runtime.UI на строке 13. В [ветке Арушалай](STORY.md) Answer_0218 ведёт через $.Data.ShowConditions.Conditions[0].m_Etude к PlayerIsAeon. Это проверка условия.

## Версия, свежесть и частичный отказ

G1 означает Graphify 0.9.130, schema_version 1. Во всех SQLite user_version равен нулю. В картах приведены первые десять символов SHA-256 упорядоченных пар имени таблицы и её SQL. Полные отпечатки, столбцы, числа строк, байты и время изменения сохраняются локально в artifacts/indexes/KM.json и WOTR.json. Это отпечатки структуры таблиц, а не версии игры. Файлы отчётов не входят в Git.

Сверять время производных баз с источниками. Для story нужны bp и localization, для code и libs — соответствующий граф src, для installed — манифесты и настройки загрузчиков. Более новый вход требует повторной проверки. Даже согласованные даты не подтверждают совпадение с текущими DLL. Пока нет связанного отпечатка входов, свежесть unknown. Проверка входов реализована в [11.3.1](../tasks/11.3.1.md).

Контроль --check-missing проверяет схему временной копии story.sqlite, переименовывает только её и повторяет обзор. В KM-offline.json и WOTR-offline.json ожидается missing для story, остальные 6 и 7 записей соответственно полностью совпадают с исходным отчётом. Это проверка отчёта, не доступности будущего сервиса.

## Минимальный контракт для 11.2.1

- Вход — обязательная игра KM или WOTR, источник, вид ключа, значение, лимит. Для символа указывать область и сборку при неоднозначности.
- Идентичность — игра, снимок, источник, локальный ID. Связи между источниками оформлять явно с видом доказательства и направлением. Межигровое сравнение запрашивать отдельно.
- Ответ — список результатов с типом, ID, относительным файлом, строкой или полем, версией схемы и признаком свежести. Для каждого источника возвращать статус и причину. Не выводить абсолютные пути.
- Различать успешную пустую выборку, неоднозначность, неизвестную схему, недоступную базу и неполный ответ. При отказе источника сохранять остальные результаты, предупреждать о зависимых переходах и исключать автоматический переход на другую игру.

## Метаданные .NET · 11.1.2

Запуск из корня — `py -3.13 checks/MetadataSurvey.py`. Требуется SDK .NET 8 или новее и runtime 8. Скрипт копирует каждую DLL отдельно во временный каталог без игровых зависимостей. System.Reflection.Metadata через PEReader даёт независимый список токенов и имён TypeDef и число MethodDef. Для расшифровки сигнатур выбран dnlib 3.1.0, он сразу даёт параметры, ограничения и аксессоры без собственного декодера. Читаем байты без Assembly.Load и разрешения внешних типов. При пропуске типа читатель перечисляет недостающие имена и завершается с ошибкой.

| Контроль | KM | WOTR |
|---|---|---|
| Assembly-CSharp 0.0.0.0, начало SHA-256, типы / методы | 3B6450FFEC44, 9300 / 51439 | 2CB7160B7154, 15605 / 82209 |
| Newtonsoft.Json 8.0.0.0, JsonConvert.SerializeObject | 3A23988F473E, 307 / 3001 | 4B3266C9F61E, 313 / 3001 |
| RuleAttackRoll.cs, конструкторы со статистикой и оружием | 168, 181 | 209, 222 |
| ParryData.Roll, закрытый setter | 20, int | 22, RuleRollD20 |
| RuleAttackWithWeapon, CanBeNull | 49 | 102 |
| private TryOvercomeTargetConcealmentAndMissChance | 308 | 378 |
| AkSoundEngine.cs, GetSpeakerAngles с ref uint и out float | 967 | 954 |
| Обобщённый тип | ViewBase.cs 8, ViewBase<TViewModel> | AkBaseArray.cs 4, AkBaseArray<T> |

Номера строк сверены по локальному декомпилу Assembly-CSharp. Для Newtonsoft.Json проверены только метаданные. Идентификатор члена — JSON-массив [игра, полное имя сборки, SHA-256, полное имя типа, вид члена, полная сигнатура dnlib]. Вложенность обозначена /, параметры по ссылке имеют & и отдельный признак режима. Хеш относится к байтам DLL, версия 0.0.0.0 сама по себе совпадения с C# не доказывает.

## Локальный индекс API · 11.1.3

Из корня Toolkit, при закрытой или запущенной игре, в PowerShell

~~~powershell
foreach ($game in 'KM','WOTR') {
    py -3.13 src/Metadata/api.py $game build
    py -3.13 src/Metadata/api.py $game find RuleAttackRoll
    py -3.13 src/Metadata/api.py $game find .ctor --owner RuleAttackRoll
    py -3.13 src/Metadata/api.py $game find GetRuleTarget --owner RuleAttackRoll
}
py -3.13 checks/ApiCheck.py
~~~

Вместо имени передай строку signature целиком в одинарных кавычках. Поиск точный и учитывает регистр. Пустой массив означает отсутствие совпадений. Для ограничения выдачи используй --limit от 1 до 100, по умолчанию 20. С --owner выдаются объявления по цепочке базовых классов, включая переопределённые и закрытые. inherited указывает происхождение из базового класса, доступность проверяй по flags. Конструкторы базовых классов исключены. Аргументы обобщённых типов в объявления базы не подставляются.

Сборка читает DLL непосредственно из Managed, без подкаталогов модов. Базы artifacts/indexes/KM-api.sqlite и WOTR-api.sqlite имеют user_version 1. Каждая собирается отдельно в соседнем временном каталоге, проходит integrity_check и заменяет предыдущую только после успеха. При ошибке закрой программы, удерживающие файл, проверь целостность входных DLL и повтори build для нужной игры.

При выдаче проверяется SHA-256 соответствующей DLL (current, stale, missing). Для верхнеуровневого типа Assembly-CSharp ссылка type_declaration проверяет версию из AssemblyInfo, пространство имён и объявление в C#. Несовпадение версии даёт version_mismatch. Для членов и неподтверждённых файлов остаётся unverified. Ссылка на тип не удостоверяет актуальность тела метода.

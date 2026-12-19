# Форматы блюпринтов WotR и Kingmaker

[09.1.1](../tasks/09.1.1.md) · [Этап 09](../stages/09-blueprints.md) · [Журнал](LOG.md)

## Поиск и связи

[09.1.3](../tasks/09.1.3.md) · [CLI](../src/Metadata/blueprints.py). Командам нужен индекс формата 2. Для перехода с формата 1 повторите build для каждой игры по инструкции ниже.

```powershell
python src/Metadata/blueprints.py WOTR search "Благословение" --limit 10
python src/Metadata/blueprints.py KM search BlueprintBuff --limit 5
python src/Metadata/blueprints.py WOTR get 90e59f4a4ada87243b7b3535a06d0638
python src/Metadata/blueprints.py WOTR refs 90e59f4a4ada87243b7b3535a06d0638
python src/Metadata/blueprints.py WOTR refs 87b8c6270ea85c743afc734dfe99afee --direction in
python src/Metadata/blueprints.py KM refs 90e59f4a4ada87243b7b3535a06d0638 --depth 2
```

В search строка из 32 шестнадцатеричных символов ищет точный GUID. Остальные запросы ищут подстроку в техническом имени, типе и доступных переводах без учёта регистра. get возвращает все определения GUID с путями и строками локализации. Поле definitions показывает число определений. При partial=true пустой результат может означать пропуск при импорте.

refs по умолчанию показывает исходящие ссылки. Для входящих укажите --direction in. В обоих направлениях source и path обозначают источник, field указывает поле с индексами массива, target содержит GUID цели. Возможные состояния — resolved, missing и ambiguous. Для диагностики --candidates выводит только неподтверждённые одиночные GUID (unconfirmed) без дальнейшего обхода. Ссылки Resource и служебные поля исключены. Переход показывает зависимость в данных, исполнение действия требует проверки в игре.

Глубина --depth от 1 до 5, до 500 разворачиваемых GUID. Обход в ширину сохраняет разные рёбра к общему объекту, включая замыкающие цикл. Для неоднозначного GUID учитываются все источники. При truncated=true результат ограничен страницей или глубиной обхода. Для следующей страницы повторите тот же запрос с --cursor и значением next_cursor. Размер --limit от 1 до 100, по умолчанию 20. При смене игры, запроса или ревизии начните с первой страницы. Чтение происходит из одной базы без обращения к исходным дампам.

## Локальный индекс

[09.1.2](../tasks/09.1.2.md) · [Сборщик](../src/Metadata/blueprints.py) · [Проверки](../checks/BlueprintIndexTests.py)

В PowerShell из корня проекта с Python 3.13 под Windows выполните

```powershell
python src/Metadata/blueprints.py WOTR build
python src/Metadata/blueprints.py KM build
python src/Metadata/blueprints.py WOTR status
python src/Metadata/blueprints.py KM verify
python checks/BlueprintIndexTests.py
./checks/StoryTests.ps1
```

Сборщик читает только вложенный экспорт WOTR и отдельный корень KM из переменных окружения ниже. SQLite-файлы лежат в `artifacts/blueprints/WOTR.sqlite` и `artifacts/blueprints/KM.sqlite`. Каждая база содержит один снимок. `status` читает метаданные без обхода дампа. `verify` заново вычисляет SHA-256 по игре, версии схемы, базе переводов и упорядоченным путям с хешами содержимого. Версия игры из файлов не выводится.

| Поле отчёта | Как читать |
|---|---|
| game, format, revision | Игра, версия схемы и отпечаток входов |
| state | current — проверен, stale — входы изменились, unchecked — актуальность не проверялась, incompatible — другая схема или игра, missing — снимка нет |
| counts | found — файлов, parsed — определений, unsupported — неподдерживаемых записей, damaged — ошибок JSON, skipped_links — пропущенных ссылок файловой системы |
| partial | Есть пропуски. Подробности по неподдерживаемым и повреждённым файлам в issues |
| ambiguous_guids | Сколько GUID имеют несколько определений |
| localization | Подключена локальная база переводов. Отдельные строки могут отсутствовать |

Прогресс идёт в stderr каждые 10 000 файлов. Ctrl+C отменяет сборку. Предыдущий снимок остаётся доступным, его состояние выводится отдельно. Для точной сверки после отмены выполните verify. Ошибка чтения, отсутствие пригодных объектов или изменение входов между проходами прерывают публикацию. Для каждой игры действует отдельная блокировка записи. Сборщик проверяет временную базу и заменяет опубликованный файл одним os.replace. Если Windows блокирует замену из-за открытого соединения, закройте читатель и повторите сборку.

Путь в objects уникален внутри снимка. Один GUID может вернуть несколько строк. В strings хранятся ключи локализации верхнего уровня, встроенный текст и найденные переводы ru/en из graphify-out/localization.sqlite. Для проверки всех определений Bless откройте нужный файл SQLite в режиме чтения и выполните

```sql
SELECT o.path, o.name, o.kind, s.field, s.key, s.ru, s.en, s.embedded
FROM objects o LEFT JOIN strings s ON s.object_id = o.id
WHERE o.guid = '90e59f4a4ada87243b7b3535a06d0638'
ORDER BY o.path, s.field;
```

## Что удалось прочитать

19 декабря 2026 года, локальные экспорты. Пути WotR ниже отсчитываются от `$env:WOTR_BLUEPRINTS/blueprints`, Kingmaker от `$env:KM_BLUEPRINTS`. Верхний экспорт WotR исключён.

| Дамп | Файлов | Разных GUID | Без GUID | GUID с повторами | Имен с повторами | Время |
|---|---:|---:|---:|---:|---:|---:|
| WotR | 236 661 | 236 661 | 0 | 0 | 4 868 | 33,51 с |
| Kingmaker | 85 308 | 85 299 | 8 | 1 | 2 494 | 33,92 с |

Повтор — число разных ключей с частотой выше единицы. Для повторения из корня проекта локально запустить Python 3.13 с `artifacts/blueprints/measure.py`. Результаты в том же каталоге в WotR.json и KM.json. Файлы замеров остаются локальными.

Метод для независимой сверки — обойти обычные каталоги без graphify-out, символьных ссылок и junction, открыть каждый .jbp или .json и прочитать первые 12 строк. Проверить наличие пары в $type, для WotR взять AssetId из заголовка, для KM — 32 шестнадцатеричные цифры перед .json после последней точки основы имени. Группировать GUID и имена без учёта регистра внутри одной игры. В обоих обходах 0 ошибок чтения и 0 заголовков без совпадения с шаблоном типа. Замер включает обход и подсчёт. Заголовок не подтверждает валидность всего JSON, тип корня или полноту экспорта игры. Целиком разобраны контрольные примеры.

## Матрица полей

| Признак | WotR | Kingmaker |
|---|---|---|
| Корень объекта | `Data` в .jbp | Сам документ .json |
| GUID | Верхний `AssetId` | Суффикс `имя.GUID.json`, сверять с `m_AssetGuid` при наличии. Несовпадение фиксировать как конфликт |
| Техническое имя | Имя без .jbp | Имя до суффикса, включая точки и пробелы. Сопоставить с `name`, отличать от локализованного `Name` |
| Тип | `Data.$type` содержит GUID типа и имя через запятую | Корневой `$type` содержит полное имя и сборку. Вложенные $type относятся к компонентам |
| Ссылка | Целая строка `!bp_<32 hex>` | `Blueprint:<32 hex>:<имя>`, имя служит подсказкой |
| Исключения | GUID типа, ссылка на перевод, `m_OwnerString`, произвольный текст и голые GUID не образуют обычных рёбер. `ParentAsset` хранить отдельно как метаданные владения | `Resource:…`, `ResourceAssetIds`, `$id` и `m_AssetGuid` не являются переходами между блюпринтами |
| Локализация | У ответа `Data.Text.m_Key`, у Bless и BlessBuff пустой `Data.m_DisplayName.m_Key`, но есть `Shared.stringkey` внутри m_DisplayName. `Shared.assetguid` не является ключом текста | `LocalizedString:ключ:текст`, разделять только по первым двум двоеточиям. Пустой текст и `[unknown key: …]` не считать переводом |

При отсутствии перевода сохранять объект и ключ. WotR требует отдельного поиска текста в локализации выбранного языка. Язык встроенного текста KM не выводить по одному ключу. У Bless обеих игр ключ `0a82c7f7-4287-4bdd-a096-39e9138aab4b`.

## Проверенные связи

Все индексы массивов отсчитываются от нуля. Путь поля ведёт от источника к цели. Обратный поиск возвращает то же поле источника.

### Bless → BlessBuff

В обеих играх источник `90e59f4a4ada87243b7b3535a06d0638`, цель `87b8c6270ea85c743afc734dfe99afee`. В обоих файлах проверено действие ContextActionApplyBuff в ветке IfFalse. Наличие ссылки не гарантирует применение эффекта.

| Игра | Источник → цель | Поле |
|---|---|---|
| WotR | `Spells/Level1/Bless.jbp` → `Spells/Level1/BlessBuff.jbp` | `Data.Components[2].Actions.Actions[0].IfFalse.Actions[0].m_Buff` |
| KM | `Kingmaker.UnitLogic.Abilities.Blueprints.BlueprintAbility/Bless.90e59f4a4ada87243b7b3535a06d0638.json` → `Kingmaker.UnitLogic.Buffs.Blueprints.BlueprintBuff/BlessBuff.87b8c6270ea85c743afc734dfe99afee.json` | `Components[2].Actions.Actions[0].IfFalse.Actions[0].Buff` |

Значения соответственно `!bp_87b8c6270ea85c743afc734dfe99afee` и `Blueprint:87b8c6270ea85c743afc734dfe99afee:BlessBuff`. В том же KM-файле PrefabLink начинается с Resource и указывает на визуальный эффект. В каталоге BlueprintCue есть другой Bless с GUID `1dca1068d168c204491ca084938a798d`.

### Класс и ответ

- `Classes/Fighter/FighterClass.jbp` и `Kingmaker.Blueprints.Classes.BlueprintCharacterClass/FighterClass.48ac8db94d5de7645906c7d0ad3bcfbd.json` имеют GUID `48ac8db94d5de7645906c7d0ad3bcfbd`. В обоих случаях имя для игрока лежит в LocalizedName. Поля `Data.m_Progression` и `Progression` ссылаются на `b50e94b57be32f74892f381ae2a8905a`.
- KM, `Kingmaker.DialogSystem.Blueprints.BlueprintAnswer/Answer_0002 1.ca9ab920e94b94d4287d69c77941b15d.json`. Поле Text содержит ключ `a73d780e-1f71-4653-a031-313cd7d9aeaa` с неизвестным переводом. NextCue.Cues пуст. Вложенный CueSelection не меняет тип ответа.

### WotR · проверка Answer_0218

Каталог `World/Dialogs/Companions/CompanionDialogues/Arueshalae/`. Все четыре GUID и полные пути сверены с [таблицей Story](STORY.md). Реальное направление ссылок для обратного поиска от ответа:

| Файл | Поле в Data | Цель |
|---|---|---|
| Dialogue_Arueshalae_Main.jbp | FirstCue.Cues[11] | Cue_0004 · e82df4a20d21613489f13faacc018058 |
| Cue_0004.jbp | Answers[0] | AnswersList_0003 · 03ebad9587cbea0438d901a0f8df44f1 |
| AnswersList_0003.jbp | Answers[34] | Answer_0218 · 668da1b9a4aa62d40841b44ddc78c8fc |
| Answer_0218.jbp | ShowConditions.Conditions[0].m_Etude | PlayerIsAeon · 3a040afde22f4b742a2f607354ab17e7 |
| Answer_0218.jbp | ShowConditions.Conditions[1].m_Quest | ArueshalaeQ3_WhatYouDreamOf_Quest · a836a86056d777b418cf421aebbc6030 |

### WotR · найм Ульбрига

В `World/Dialogs/c2_vs/GargoyleAttack/Ulbrig/Answer_0005.jbp` (`632bdcec2fea4adf93a8d95365ca06ef`) поле `Data.OnSelect.Actions[0].$type` указывает на Recruit. Это встроенное действие. Его `Recruited[0].m_CompanionBlueprint` равно `!bp_42f0d5ec3dc844feb44b04507a7c1bfc`. У `Units/Companions/DLC4ShifterCompanion/Ulbrig_Companion.jbp` сверены AssetId и тип BlueprintUnit.

На юните заканчивается статический переход. В локальном декомпиле WotR `Kingmaker.Controllers.Dialog/DialogController.cs:674` исполняет answer.OnSelect.Run(). В `Kingmaker.Designers.EventConditionActionSystem.Actions/Recruit.cs:59–74,145–169` RunAction вызывает SwitchToCompanion. Код ищет экземпляр в AllCharacters, учитывает состояние и спавнер, вызывает RecruitNPC или возвращает удалённого из группы спутника, защищается от двойного найма. Переполнение группы обрабатывается отдельно. По одному GUID нельзя установить фактический исход или сохранность персонажа.

## Решение для следующего шага

[BlueprintIndex](../src/Story/BlueprintIndex.cs) ориентирован на Story. Он ищет .jbp сначала в части дерева, при промахе может захватить верхний экспорт, читает до 12 строк регулярными выражениями, оставляет одно определение на GUID и ищет входящие связи по тексту. Это теряет дубли, может принять метаданные за ссылку и не читает KM.

Для [09.1.2](../tasks/09.1.2.md) использовать отдельный снимок SQLite с адаптерами двух форматов, сохранив поведение Story. Логический ключ — игра, ревизия, нормализованный GUID. Каждое определение хранить с относительным путём, исходным именем, типом и локализацией. Ссылки привязать к конкретному определению и пути поля. Ревизию определять по отпечатку упорядоченного набора относительных путей и хешей содержимого. Версию схемы и известную версию игры хранить отдельно. Если версия игры неизвестна, не угадывать.

В KM у восьми файлов с окончанием `..json` отсутствует пригодный m_AssetGuid, например Hugard_BlockImage. Оставлять в диагностике с путём. В Kingmaker.Dungeon.Blueprints.BlueprintDungeonBoon файлы BoonTest03 и BoonTest04 имеют один GUID `aa923e78e9b6d384cac10e10c48ef3b0` и в имени, и внутри. Показывать обе записи как неоднозначные. Неразрешённые ссылки сохранять, неизвестные форматы помечать отдельно.

[Синтетические примеры](../checks/fixtures/blueprints.json) содержат шесть документов. Ожидаются две ссылки, один конфликт внутри KM, один пропуск GUID и два одноимённых объекта WotR. Совпадающие GUID разных игр не конфликтуют. В references указаны только прямые ссылки на блюпринты.

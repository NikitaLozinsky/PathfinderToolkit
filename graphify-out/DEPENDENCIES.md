# Зависимости по этапам

[Все статусы](../tasks/README.md) · [Поиск по проекту](graph.html)

Стрелка ведёт от задачи к необходимому условию. Пунктирная рамка отмечает задачу другого этапа.

## [00. Среда разработки](../stages/00-environment.md)

```mermaid
flowchart TD
    doc_tasks_00_1_1_md["00.1.1 · Инвентаризация игр<br/>Выполнена"]
    doc_tasks_00_1_2_md["00.1.2 · Инструменты разработки<br/>Выполнена"]
    doc_tasks_00_2_1_md["00.2.1 · Жетон из Sculta в Blender<br/>Выполнена"]
    doc_tasks_00_2_2_md["00.2.2 · Проверка геометрии в двух Unity<br/>Выполнена"]
    doc_tasks_00_3_1_md["00.3.1 · Инвентаризация локальных артефактов<br/>Выполнена"]
    doc_tasks_00_2_1_md --> doc_tasks_00_1_2_md
    doc_tasks_00_2_2_md --> doc_tasks_00_2_1_md
```

## [01. Связь с WotR](../stages/01-bridge.md)

```mermaid
flowchart TD
    doc_tasks_00_1_1_md["00.1.1 · Инвентаризация игр<br/>Выполнена"]
    style doc_tasks_00_1_1_md stroke-dasharray: 5 5
    doc_tasks_00_1_2_md["00.1.2 · Инструменты разработки<br/>Выполнена"]
    style doc_tasks_00_1_2_md stroke-dasharray: 5 5
    doc_tasks_01_1_1_md["01.1.1 · Когда меню действительно готово<br/>Выполнена"]
    doc_tasks_01_1_2_md["01.1.2 · Разделить клиент и игровой мод<br/>Выполнена"]
    doc_tasks_01_1_3_md["01.1.3 · Канал связи и главный поток<br/>Выполнена"]
    doc_tasks_01_2_1_md["01.2.1 · Запуск только своей сборки<br/>Выполнена"]
    doc_tasks_01_2_2_md["01.2.2 · Разрыв связи и отмена<br/>Выполнена"]
    doc_tasks_01_2_3_md["01.2.3 · Три чистых старта и откат<br/>Выполнена"]
    doc_tasks_01_1_1_md --> doc_tasks_00_1_1_md
    doc_tasks_01_1_2_md --> doc_tasks_00_1_2_md
    doc_tasks_01_1_2_md --> doc_tasks_01_1_1_md
    doc_tasks_01_1_3_md --> doc_tasks_01_1_2_md
    doc_tasks_01_2_1_md --> doc_tasks_01_1_3_md
    doc_tasks_01_2_2_md --> doc_tasks_01_2_1_md
    doc_tasks_01_2_3_md --> doc_tasks_01_2_2_md
```

## [02. Изоляция и загрузка](../stages/02-saves.md)

```mermaid
flowchart TD
    doc_tasks_00_1_1_md["00.1.1 · Инвентаризация игр<br/>Выполнена"]
    style doc_tasks_00_1_1_md stroke-dasharray: 5 5
    doc_tasks_01_2_3_md["01.2.3 · Три чистых старта и откат<br/>Выполнена"]
    style doc_tasks_01_2_3_md stroke-dasharray: 5 5
    doc_tasks_02_1_1_md["02.1.1 · Границы тестового профиля<br/>Выполнена"]
    doc_tasks_02_1_2_md["02.1.2 · Запрет записи за пределами профиля<br/>Выполнена"]
    doc_tasks_02_1_3_md["02.1.3 · Каталог копий .zks<br/>Выполнена"]
    doc_tasks_02_2_1_md["02.2.1 · Загрузка выбранной копии<br/>Выполнена"]
    doc_tasks_02_2_2_md["02.2.2 · Запись и холодная загрузка<br/>Выполнена"]
    doc_tasks_02_2_3_md["02.2.3 · Сбой записи и возврат профиля<br/>Выполнена"]
    doc_tasks_02_1_1_md --> doc_tasks_01_2_3_md
    doc_tasks_02_1_2_md --> doc_tasks_02_1_1_md
    doc_tasks_02_1_3_md --> doc_tasks_00_1_1_md
    doc_tasks_02_2_1_md --> doc_tasks_02_1_2_md
    doc_tasks_02_2_1_md --> doc_tasks_02_1_3_md
    doc_tasks_02_2_2_md --> doc_tasks_02_2_1_md
    doc_tasks_02_2_3_md --> doc_tasks_02_2_2_md
```

## [03. Автономный тест мода](../stages/03-runner.md)

```mermaid
flowchart TD
    doc_tasks_00_1_1_md["00.1.1 · Инвентаризация игр<br/>Выполнена"]
    style doc_tasks_00_1_1_md stroke-dasharray: 5 5
    doc_tasks_01_1_2_md["01.1.2 · Разделить клиент и игровой мод<br/>Выполнена"]
    style doc_tasks_01_1_2_md stroke-dasharray: 5 5
    doc_tasks_02_2_3_md["02.2.3 · Сбой записи и возврат профиля<br/>Выполнена"]
    style doc_tasks_02_2_3_md stroke-dasharray: 5 5
    doc_tasks_03_1_1_md["03.1.1 · Что должен делать демонстрационный мод<br/>Выполнена"]
    doc_tasks_03_1_2_md["03.1.2 · Сборка без устаревшей DLL<br/>Выполнена"]
    doc_tasks_03_1_3_md["03.1.3 · Подтверждение версии внутри игры<br/>Выполнена"]
    doc_tasks_03_2_1_md["03.2.1 · Предмет и локализация после загрузки<br/>Выполнена"]
    doc_tasks_03_2_2_md["03.2.2 · Доказать, что тест замечает ошибку<br/>Выполнена"]
    doc_tasks_03_2_3_md["03.2.3 · Мод за один запрос<br/>Выполнена"]
    doc_tasks_03_1_1_md --> doc_tasks_00_1_1_md
    doc_tasks_03_1_2_md --> doc_tasks_01_1_2_md
    doc_tasks_03_1_2_md --> doc_tasks_03_1_1_md
    doc_tasks_03_1_3_md --> doc_tasks_02_2_3_md
    doc_tasks_03_1_3_md --> doc_tasks_03_1_2_md
    doc_tasks_03_2_1_md --> doc_tasks_03_1_3_md
    doc_tasks_03_2_2_md --> doc_tasks_03_2_1_md
    doc_tasks_03_2_3_md --> doc_tasks_03_2_2_md
```

## [04. Интерфейс агента](../stages/04-mcp.md)

```mermaid
flowchart TD
    doc_tasks_03_2_3_md["03.2.3 · Мод за один запрос<br/>Выполнена"]
    style doc_tasks_03_2_3_md stroke-dasharray: 5 5
    doc_tasks_04_1_1_md["04.1.1 · Контракт MCP поверх исполнителя<br/>Выполнена"]
    doc_tasks_04_1_2_md["04.1.2 · Повторные и конкурирующие запросы<br/>Выполнена"]
    doc_tasks_04_2_1_md["04.2.1 · Подключение локального MCP<br/>Выполнена"]
    doc_tasks_04_2_2_md["04.2.2 · Продолжение наблюдения после обрыва<br/>Выполнена"]
    doc_tasks_04_3_1_md["04.3.1 · Проверка интерфейса агента при сбоях<br/>Выполнена"]
    doc_tasks_04_1_1_md --> doc_tasks_03_2_3_md
    doc_tasks_04_1_2_md --> doc_tasks_04_1_1_md
    doc_tasks_04_2_1_md --> doc_tasks_04_1_2_md
    doc_tasks_04_2_2_md --> doc_tasks_04_2_1_md
    doc_tasks_04_3_1_md --> doc_tasks_04_2_2_md
```

## [05. Генератор сюжетных сохранений](../stages/05-story.md)

```mermaid
flowchart TD
    doc_tasks_00_1_1_md["00.1.1 · Инвентаризация игр<br/>Выполнена"]
    style doc_tasks_00_1_1_md stroke-dasharray: 5 5
    doc_tasks_02_1_3_md["02.1.3 · Каталог копий .zks<br/>Выполнена"]
    style doc_tasks_02_1_3_md stroke-dasharray: 5 5
    doc_tasks_03_2_3_md["03.2.3 · Мод за один запрос<br/>Выполнена"]
    style doc_tasks_03_2_3_md stroke-dasharray: 5 5
    doc_tasks_05_1_1_md["05.1.1 · Условия одной сцены компаньона<br/>Выполнена"]
    doc_tasks_05_1_2_md["05.1.2 · Ближайшее сохранение до развилки<br/>Выполнена"]
    doc_tasks_05_1_3_md["05.1.3 · Проверяемый рецепт прохождения<br/>Выполнена"]
    doc_tasks_05_2_1_md["05.2.1 · Выбор ответа с последствиями<br/>Выполнена"]
    doc_tasks_05_2_2_md["05.2.2 · Два сейва для одной реплики<br/>Выполнена"]
    doc_tasks_05_2_3_md["05.2.3 · Повторяемость сюжетного рецепта<br/>Выполнена"]
    doc_tasks_05_3_1_md["05.3.1 · Проверка достоверности сюжетных копий<br/>Выполнена"]
    doc_tasks_05_1_1_md --> doc_tasks_00_1_1_md
    doc_tasks_05_1_2_md --> doc_tasks_02_1_3_md
    doc_tasks_05_1_2_md --> doc_tasks_05_1_1_md
    doc_tasks_05_1_3_md --> doc_tasks_05_1_2_md
    doc_tasks_05_2_1_md --> doc_tasks_03_2_3_md
    doc_tasks_05_2_1_md --> doc_tasks_05_1_3_md
    doc_tasks_05_2_2_md --> doc_tasks_05_2_1_md
    doc_tasks_05_2_3_md --> doc_tasks_05_2_2_md
    doc_tasks_05_3_1_md --> doc_tasks_05_2_3_md
```

## [06. Собственные модели и иконки](../stages/06-assets.md)

```mermaid
flowchart TD
    doc_tasks_00_2_2_md["00.2.2 · Проверка геометрии в двух Unity<br/>Выполнена"]
    style doc_tasks_00_2_2_md stroke-dasharray: 5 5
    doc_tasks_01_2_3_md["01.2.3 · Три чистых старта и откат<br/>Выполнена"]
    style doc_tasks_01_2_3_md stroke-dasharray: 5 5
    doc_tasks_03_1_3_md["03.1.3 · Подтверждение версии внутри игры<br/>Выполнена"]
    style doc_tasks_03_1_3_md stroke-dasharray: 5 5
    doc_tasks_03_2_3_md["03.2.3 · Мод за один запрос<br/>Выполнена"]
    style doc_tasks_03_2_3_md stroke-dasharray: 5 5
    doc_tasks_06_1_1_md["06.1.1 · Выбор Unity для игровых ресурсов<br/>Выполнена"]
    doc_tasks_06_1_2_md["06.1.2 · Жетон с материалом и иконкой<br/>Выполнена"]
    doc_tasks_06_1_3_md["06.1.3 · Связь префаба с предметом<br/>Выполнена"]
    doc_tasks_06_2_1_md["06.2.1 · Визуальная проверка в WotR<br/>Выполнена"]
    doc_tasks_06_2_2_md["06.2.2 · Ресурсы после перезапуска и удаления<br/>Выполнена"]
    doc_tasks_06_1_1_md --> doc_tasks_00_2_2_md
    doc_tasks_06_1_1_md --> doc_tasks_01_2_3_md
    doc_tasks_06_1_2_md --> doc_tasks_06_1_1_md
    doc_tasks_06_1_3_md --> doc_tasks_03_1_3_md
    doc_tasks_06_1_3_md --> doc_tasks_06_1_2_md
    doc_tasks_06_2_1_md --> doc_tasks_03_2_3_md
    doc_tasks_06_2_1_md --> doc_tasks_06_1_3_md
    doc_tasks_06_2_2_md --> doc_tasks_06_2_1_md
```

## [07. Поддержка Kingmaker](../stages/07-kingmaker.md)

```mermaid
flowchart TD
    doc_tasks_00_1_1_md["00.1.1 · Инвентаризация игр<br/>Выполнена"]
    style doc_tasks_00_1_1_md stroke-dasharray: 5 5
    doc_tasks_04_2_2_md["04.2.2 · Продолжение наблюдения после обрыва<br/>Выполнена"]
    style doc_tasks_04_2_2_md stroke-dasharray: 5 5
    doc_tasks_07_1_1_md["07.1.1 · Карта различий Kingmaker<br/>Выполнена"]
    doc_tasks_07_1_2_md["07.1.2 · Отдельный адаптер Kingmaker<br/>Выполнена"]
    doc_tasks_07_2_1_md["07.2.1 · Независимые сохранения Kingmaker<br/>Выполнена"]
    doc_tasks_07_2_2_md["07.2.2 · Переключение между играми<br/>Выполнена"]
    doc_tasks_07_2_3_md["07.2.3 · Изолированная загрузка поздних сохранений Kingmaker<br/>Выполнена"]
    doc_tasks_07_1_1_md --> doc_tasks_00_1_1_md
    doc_tasks_07_1_2_md --> doc_tasks_04_2_2_md
    doc_tasks_07_1_2_md --> doc_tasks_07_1_1_md
    doc_tasks_07_2_1_md --> doc_tasks_07_1_2_md
    doc_tasks_07_2_2_md --> doc_tasks_07_2_1_md
    doc_tasks_07_2_3_md --> doc_tasks_07_2_1_md
```

## [08. Конструктор тестовых сценариев](../stages/08-scenarios.md)

```mermaid
flowchart TD
    doc_tasks_04_3_1_md["04.3.1 · Проверка интерфейса агента при сбоях<br/>Выполнена"]
    style doc_tasks_04_3_1_md stroke-dasharray: 5 5
    doc_tasks_05_1_3_md["05.1.3 · Проверяемый рецепт прохождения<br/>Выполнена"]
    style doc_tasks_05_1_3_md stroke-dasharray: 5 5
    doc_tasks_07_1_2_md["07.1.2 · Отдельный адаптер Kingmaker<br/>Выполнена"]
    style doc_tasks_07_1_2_md stroke-dasharray: 5 5
    doc_tasks_08_1_1_md["08.1.1 · Версия рецепта и два примера<br/>Выполнена"]
    doc_tasks_08_1_2_md["08.1.2 · Каталог и предварительная проверка рецептов<br/>Выполнена"]
    doc_tasks_08_2_1_md["08.2.1 · Выполнение рецепта из CLI на изолированной копии<br/>Выполнена"]
    doc_tasks_08_2_2_md["08.2.2 · Запуск рецептов через существующий MCP<br/>Выполнена"]
    doc_tasks_08_3_1_md["08.3.1 · Две живые проверки без изменения моста<br/>Выполнена"]
    doc_tasks_08_1_1_md --> doc_tasks_05_1_3_md
    doc_tasks_08_1_2_md --> doc_tasks_07_1_2_md
    doc_tasks_08_1_2_md --> doc_tasks_08_1_1_md
    doc_tasks_08_2_1_md --> doc_tasks_08_1_2_md
    doc_tasks_08_2_2_md --> doc_tasks_04_3_1_md
    doc_tasks_08_2_2_md --> doc_tasks_08_2_1_md
    doc_tasks_08_3_1_md --> doc_tasks_08_2_2_md
```

## [09. Интерактивный браузер блюпринтов](../stages/09-blueprints.md)

```mermaid
flowchart TD
    doc_tasks_04_3_1_md["04.3.1 · Проверка интерфейса агента при сбоях<br/>Выполнена"]
    style doc_tasks_04_3_1_md stroke-dasharray: 5 5
    doc_tasks_05_1_1_md["05.1.1 · Условия одной сцены компаньона<br/>Выполнена"]
    style doc_tasks_05_1_1_md stroke-dasharray: 5 5
    doc_tasks_09_1_1_md["09.1.1 · Карта форматов двух дампов<br/>Выполнена"]
    doc_tasks_09_1_2_md["09.1.2 · Индекс с указанием источника и полноты<br/>Выполнена"]
    doc_tasks_09_1_3_md["09.1.3 · Поиск и переходы по полям в обе стороны<br/>Выполнена"]
    doc_tasks_09_2_1_md["09.2.1 · Интерактивный просмотр без запуска игры<br/>Выполнена"]
    doc_tasks_09_2_2_md["09.2.2 · Чтение блюпринтов через MCP<br/>Выполнена"]
    doc_tasks_09_3_1_md["09.3.1 · Сверка браузера и агента на двух играх<br/>Выполнена"]
    doc_tasks_09_1_1_md --> doc_tasks_05_1_1_md
    doc_tasks_09_1_2_md --> doc_tasks_09_1_1_md
    doc_tasks_09_1_3_md --> doc_tasks_09_1_2_md
    doc_tasks_09_2_1_md --> doc_tasks_09_1_3_md
    doc_tasks_09_2_2_md --> doc_tasks_04_3_1_md
    doc_tasks_09_2_2_md --> doc_tasks_09_1_3_md
    doc_tasks_09_3_1_md --> doc_tasks_09_2_1_md
    doc_tasks_09_3_1_md --> doc_tasks_09_2_2_md
```

## [10. Автоматические проверки боевых механик](../stages/10-combat.md)

```mermaid
flowchart TD
    doc_tasks_03_1_3_md["03.1.3 · Подтверждение версии внутри игры<br/>Выполнена"]
    style doc_tasks_03_1_3_md stroke-dasharray: 5 5
    doc_tasks_07_1_2_md["07.1.2 · Отдельный адаптер Kingmaker<br/>Выполнена"]
    style doc_tasks_07_1_2_md stroke-dasharray: 5 5
    doc_tasks_08_2_1_md["08.2.1 · Выполнение рецепта из CLI на изолированной копии<br/>Выполнена"]
    style doc_tasks_08_2_1_md stroke-dasharray: 5 5
    doc_tasks_08_3_1_md["08.3.1 · Две живые проверки без изменения моста<br/>Выполнена"]
    style doc_tasks_08_3_1_md stroke-dasharray: 5 5
    doc_tasks_10_1_1_md["10.1.1 · Воспроизводимая сцена и правила проверки<br/>Выполнена"]
    doc_tasks_10_1_2_md["10.1.2 · Снимок участников и доступных способностей<br/>Выполнена"]
    doc_tasks_10_1_3_md["10.1.3 · Пассивная запись цепочки боевых событий<br/>Выполнена"]
    doc_tasks_10_2_1_md["10.2.1 · Одно штатное применение способности по рецепту<br/>Выполнена"]
    doc_tasks_10_2_2_md["10.2.2 · Проверка урона и расхода по независимой формуле<br/>Выполнена"]
    doc_tasks_10_2_3_md["10.2.3 · Бафф, итоговый бонус и граница уровня класса<br/>Выполнена"]
    doc_tasks_10_3_1_md["10.3.1 · Повторяемый боевой тест мода через MCP<br/>Выполнена"]
    doc_tasks_10_1_1_md --> doc_tasks_03_1_3_md
    doc_tasks_10_1_2_md --> doc_tasks_07_1_2_md
    doc_tasks_10_1_2_md --> doc_tasks_10_1_1_md
    doc_tasks_10_1_3_md --> doc_tasks_10_1_2_md
    doc_tasks_10_2_1_md --> doc_tasks_08_2_1_md
    doc_tasks_10_2_1_md --> doc_tasks_10_1_3_md
    doc_tasks_10_2_2_md --> doc_tasks_10_2_1_md
    doc_tasks_10_2_3_md --> doc_tasks_10_2_1_md
    doc_tasks_10_3_1_md --> doc_tasks_08_3_1_md
    doc_tasks_10_3_1_md --> doc_tasks_10_2_2_md
    doc_tasks_10_3_1_md --> doc_tasks_10_2_3_md
```

## [11. Доступ агентов к игровой базе](../stages/11-discovery.md)

```mermaid
flowchart TD
    doc_tasks_04_2_1_md["04.2.1 · Подключение локального MCP<br/>Выполнена"]
    style doc_tasks_04_2_1_md stroke-dasharray: 5 5
    doc_tasks_11_1_1_md["11.1.1 · Карта локальных индексов обеих игр<br/>Выполнена"]
    doc_tasks_11_1_2_md["11.1.2 · Проверка чтения метаданных .NET<br/>Выполнена"]
    doc_tasks_11_1_3_md["11.1.3 · Индекс сигнатур игрового API<br/>Выполнена"]
    doc_tasks_11_2_1_md["11.2.1 · Единый поиск по локальным источникам<br/>Выполнена"]
    doc_tasks_11_2_2_md["11.2.2 · Поиск через действующий MCP Toolkit<br/>Выполнена"]
    doc_tasks_11_2_3_md["11.2.3 · Обнаружение базы из проектов модов<br/>Выполнена"]
    doc_tasks_11_3_1_md["11.3.1 · Обновление индексов после смены версии<br/>Выполнена"]
    doc_tasks_11_1_3_md --> doc_tasks_11_1_2_md
    doc_tasks_11_2_1_md --> doc_tasks_11_1_1_md
    doc_tasks_11_2_1_md --> doc_tasks_11_1_3_md
    doc_tasks_11_2_2_md --> doc_tasks_04_2_1_md
    doc_tasks_11_2_2_md --> doc_tasks_11_2_1_md
    doc_tasks_11_2_3_md --> doc_tasks_11_2_1_md
    doc_tasks_11_3_1_md --> doc_tasks_11_1_1_md
```

## [12. Механики, персонажи и ресурсы](../stages/12-knowledge.md)

```mermaid
flowchart TD
    doc_tasks_11_2_1_md["11.2.1 · Единый поиск по локальным источникам<br/>Выполнена"]
    style doc_tasks_11_2_1_md stroke-dasharray: 5 5
    doc_tasks_12_1_1_md["12.1.1 · Способности, заклинания и эффекты<br/>Выполнена"]
    doc_tasks_12_1_2_md["12.1.2 · Прогрессии персонажей и требования<br/>Выполнена"]
    doc_tasks_12_1_3_md["12.1.3 · Предметы, оружие и зачарования<br/>Выполнена"]
    doc_tasks_12_1_4_md["12.1.4 · Противники и выбор действий ИИ<br/>Выполнена"]
    doc_tasks_12_1_5_md["12.1.5 · Королевство и крестовый поход<br/>Выполнена"]
    doc_tasks_12_1_6_md["12.1.6 · Поиск по стратегическим событиям<br/>Выполнена"]
    doc_tasks_12_2_1_md["12.2.1 · Досье спутника и сюжетные развилки<br/>Выполнена"]
    doc_tasks_12_2_2_md["12.2.2 · Карта источников Unity-ресурсов<br/>Выполнена"]
    doc_tasks_12_2_3_md["12.2.3 · Индекс ресурсов и обратные ссылки<br/>Выполнена"]
    doc_tasks_12_2_4_md["12.2.4 · Проверка досье и путеводитель по романам<br/>Выполнена"]
    doc_tasks_12_2_5_md["12.2.5 · Оформление справочника в стиле Pathfinder<br/>Выполнена"]
    doc_tasks_12_2_6_md["12.2.6 · Прогресс романов по сохранению<br/>Выполнена"]
    doc_tasks_12_2_7_md["12.2.7 · Диагностика ошибок и восстановление романов в обеих играх<br/>Есть проблемы"]
    doc_tasks_12_3_1_md["12.3.1 · Сопоставление Kingmaker и WotR<br/>Выполнена"]
    doc_tasks_13_3_1_md["13.3.1 · Сравнение сюжетного состояния копий сохранений<br/>Выполнена"]
    style doc_tasks_13_3_1_md stroke-dasharray: 5 5
    doc_tasks_26_1_5_md["26.1.5 · Повторное прохождение развилки и сравнение исходов<br/>Выполнена"]
    style doc_tasks_26_1_5_md stroke-dasharray: 5 5
    doc_tasks_26_2_1_md["26.2.1 · Хронология сюжетных событий Bridge<br/>Выполнена"]
    style doc_tasks_26_2_1_md stroke-dasharray: 5 5
    doc_tasks_26_2_2_md["26.2.2 · Поиск ближайшей копии до сюжетного решения<br/>Выполнена"]
    style doc_tasks_26_2_2_md stroke-dasharray: 5 5
    doc_tasks_26_3_2_md["26.3.2 · Сюжетные копии DLC-кампаний Kingmaker<br/>Выполнена"]
    style doc_tasks_26_3_2_md stroke-dasharray: 5 5
    doc_tasks_12_1_1_md --> doc_tasks_11_2_1_md
    doc_tasks_12_1_2_md --> doc_tasks_11_2_1_md
    doc_tasks_12_1_3_md --> doc_tasks_11_2_1_md
    doc_tasks_12_1_4_md --> doc_tasks_11_2_1_md
    doc_tasks_12_1_5_md --> doc_tasks_11_2_1_md
    doc_tasks_12_1_6_md --> doc_tasks_12_1_5_md
    doc_tasks_12_2_1_md --> doc_tasks_11_2_1_md
    doc_tasks_12_2_3_md --> doc_tasks_11_2_1_md
    doc_tasks_12_2_3_md --> doc_tasks_12_2_2_md
    doc_tasks_12_2_4_md --> doc_tasks_12_2_1_md
    doc_tasks_12_2_5_md --> doc_tasks_12_2_1_md
    doc_tasks_12_2_6_md --> doc_tasks_12_2_4_md
    doc_tasks_12_2_6_md --> doc_tasks_12_2_5_md
    doc_tasks_12_2_7_md --> doc_tasks_12_2_6_md
    doc_tasks_12_2_7_md --> doc_tasks_13_3_1_md
    doc_tasks_12_2_7_md --> doc_tasks_26_1_5_md
    doc_tasks_12_2_7_md --> doc_tasks_26_2_1_md
    doc_tasks_12_2_7_md --> doc_tasks_26_2_2_md
    doc_tasks_12_2_7_md --> doc_tasks_26_3_2_md
    doc_tasks_12_3_1_md --> doc_tasks_11_2_1_md
```

## [13. Рецепты и диагностика модов](../stages/13-quality.md)

```mermaid
flowchart TD
    doc_tasks_02_1_3_md["02.1.3 · Каталог копий .zks<br/>Выполнена"]
    style doc_tasks_02_1_3_md stroke-dasharray: 5 5
    doc_tasks_03_2_2_md["03.2.2 · Доказать, что тест замечает ошибку<br/>Выполнена"]
    style doc_tasks_03_2_2_md stroke-dasharray: 5 5
    doc_tasks_03_2_3_md["03.2.3 · Мод за один запрос<br/>Выполнена"]
    style doc_tasks_03_2_3_md stroke-dasharray: 5 5
    doc_tasks_07_2_1_md["07.2.1 · Независимые сохранения Kingmaker<br/>Выполнена"]
    style doc_tasks_07_2_1_md stroke-dasharray: 5 5
    doc_tasks_08_2_2_md["08.2.2 · Запуск рецептов через существующий MCP<br/>Выполнена"]
    style doc_tasks_08_2_2_md stroke-dasharray: 5 5
    doc_tasks_09_1_2_md["09.1.2 · Индекс с указанием источника и полноты<br/>Выполнена"]
    style doc_tasks_09_1_2_md stroke-dasharray: 5 5
    doc_tasks_11_1_1_md["11.1.1 · Карта локальных индексов обеих игр<br/>Выполнена"]
    style doc_tasks_11_1_1_md stroke-dasharray: 5 5
    doc_tasks_11_1_3_md["11.1.3 · Индекс сигнатур игрового API<br/>Выполнена"]
    style doc_tasks_11_1_3_md stroke-dasharray: 5 5
    doc_tasks_11_2_1_md["11.2.1 · Единый поиск по локальным источникам<br/>Выполнена"]
    style doc_tasks_11_2_1_md stroke-dasharray: 5 5
    doc_tasks_11_3_1_md["11.3.1 · Обновление индексов после смены версии<br/>Выполнена"]
    style doc_tasks_11_3_1_md stroke-dasharray: 5 5
    doc_tasks_13_1_1_md["13.1.1 · Каталог проверяемых рецептов моддинга<br/>Выполнена"]
    doc_tasks_13_1_2_md["13.1.2 · Рецепты для классов, UI, ресурсов и сохранений<br/>Выполнена"]
    doc_tasks_13_1_3_md["13.1.3 · Реестр идентификаторов проекта<br/>Выполнена"]
    doc_tasks_13_1_4_md["13.1.4 · Связи исходников мода с игровыми объектами<br/>Выполнена"]
    doc_tasks_13_2_1_md["13.2.1 · Статическая проверка мода и блюпринтов<br/>Выполнена"]
    doc_tasks_13_2_2_md["13.2.2 · Карта пересечений Harmony и патчей Owlcat<br/>Выполнена"]
    doc_tasks_13_2_3_md["13.2.3 · Диагностика исключений по логам<br/>Выполнена"]
    doc_tasks_13_3_1_md["13.3.1 · Сравнение сюжетного состояния копий сохранений<br/>Выполнена"]
    doc_tasks_13_3_2_md["13.3.2 · Отчёт о последствиях обновления для модов<br/>Выполнена"]
    doc_tasks_13_3_3_md["13.3.3 · Единый прогон проверки модификации<br/>Выполнена"]
    doc_tasks_13_1_1_md --> doc_tasks_11_1_1_md
    doc_tasks_13_1_2_md --> doc_tasks_13_1_1_md
    doc_tasks_13_1_3_md --> doc_tasks_11_1_3_md
    doc_tasks_13_1_4_md --> doc_tasks_09_1_2_md
    doc_tasks_13_1_4_md --> doc_tasks_13_1_3_md
    doc_tasks_13_2_1_md --> doc_tasks_09_1_2_md
    doc_tasks_13_2_1_md --> doc_tasks_11_1_3_md
    doc_tasks_13_2_2_md --> doc_tasks_11_1_3_md
    doc_tasks_13_2_3_md --> doc_tasks_03_2_2_md
    doc_tasks_13_2_3_md --> doc_tasks_11_1_3_md
    doc_tasks_13_3_1_md --> doc_tasks_02_1_3_md
    doc_tasks_13_3_1_md --> doc_tasks_07_2_1_md
    doc_tasks_13_3_1_md --> doc_tasks_11_2_1_md
    doc_tasks_13_3_2_md --> doc_tasks_11_3_1_md
    doc_tasks_13_3_2_md --> doc_tasks_13_2_1_md
    doc_tasks_13_3_2_md --> doc_tasks_13_2_2_md
    doc_tasks_13_3_3_md --> doc_tasks_03_2_3_md
    doc_tasks_13_3_3_md --> doc_tasks_08_2_2_md
    doc_tasks_13_3_3_md --> doc_tasks_13_2_1_md
    doc_tasks_13_3_3_md --> doc_tasks_13_2_3_md
```

## [14. Наблюдение за объектами WotR](../stages/14-runtime.md)

```mermaid
flowchart TD
    doc_tasks_08_3_1_md["08.3.1 · Две живые проверки без изменения моста<br/>Выполнена"]
    style doc_tasks_08_3_1_md stroke-dasharray: 5 5
    doc_tasks_09_1_3_md["09.1.3 · Поиск и переходы по полям в обе стороны<br/>Выполнена"]
    style doc_tasks_09_1_3_md stroke-dasharray: 5 5
    doc_tasks_14_1_1_md["14.1.1 · Снимок объектов активной области<br/>Выполнена"]
    doc_tasks_14_1_2_md["14.1.2 · Состояние спутника и группы<br/>Выполнена"]
    doc_tasks_14_1_3_md["14.1.3 · Различия дампа и загруженного блюпринта<br/>Выполнена"]
    doc_tasks_14_2_1_md["14.2.1 · Снимки и сравнение через CLI и MCP<br/>Выполнена"]
    doc_tasks_14_1_1_md --> doc_tasks_08_3_1_md
    doc_tasks_14_1_2_md --> doc_tasks_14_1_1_md
    doc_tasks_14_1_3_md --> doc_tasks_09_1_3_md
    doc_tasks_14_1_3_md --> doc_tasks_14_1_1_md
    doc_tasks_14_2_1_md --> doc_tasks_14_1_2_md
```

## [15. Управление персонажем и камерой](../stages/15-control.md)

```mermaid
flowchart TD
    doc_tasks_05_2_1_md["05.2.1 · Выбор ответа с последствиями<br/>Выполнена"]
    style doc_tasks_05_2_1_md stroke-dasharray: 5 5
    doc_tasks_14_1_1_md["14.1.1 · Снимок объектов активной области<br/>Выполнена"]
    style doc_tasks_14_1_1_md stroke-dasharray: 5 5
    doc_tasks_15_1_1_md["15.1.1 · Режимы управления и защита от повторов<br/>Выполнена"]
    doc_tasks_15_1_2_md["15.1.2 · Подход к NPC и взаимодействие<br/>Выполнена"]
    doc_tasks_15_1_3_md["15.1.3 · Прохождение разговора по доступным ответам<br/>Выполнена"]
    doc_tasks_15_2_1_md["15.2.1 · Камера и повторяемые снимки<br/>Выполнена"]
    doc_tasks_15_2_2_md["15.2.2 · Переход между областями и отдых<br/>Выполнена"]
    doc_tasks_15_1_1_md --> doc_tasks_14_1_1_md
    doc_tasks_15_1_2_md --> doc_tasks_15_1_1_md
    doc_tasks_15_1_3_md --> doc_tasks_05_2_1_md
    doc_tasks_15_1_3_md --> doc_tasks_15_1_2_md
    doc_tasks_15_2_1_md --> doc_tasks_15_1_1_md
    doc_tasks_15_2_2_md --> doc_tasks_15_1_2_md
```

## [16. Лаборатория 3D-моделей](../stages/16-models.md)

```mermaid
flowchart TD
    doc_tasks_06_1_3_md["06.1.3 · Связь префаба с предметом<br/>Выполнена"]
    style doc_tasks_06_1_3_md stroke-dasharray: 5 5
    doc_tasks_12_2_3_md["12.2.3 · Индекс ресурсов и обратные ссылки<br/>Выполнена"]
    style doc_tasks_12_2_3_md stroke-dasharray: 5 5
    doc_tasks_14_1_1_md["14.1.1 · Снимок объектов активной области<br/>Выполнена"]
    style doc_tasks_14_1_1_md stroke-dasharray: 5 5
    doc_tasks_15_2_1_md["15.2.1 · Камера и повторяемые снимки<br/>Выполнена"]
    style doc_tasks_15_2_1_md stroke-dasharray: 5 5
    doc_tasks_16_1_1_md["16.1.1 · Проверка модели и материалов SingingBlade<br/>Выполнена"]
    doc_tasks_16_1_2_md["16.1.2 · Иерархия префаба и точек крепления<br/>Выполнена"]
    doc_tasks_16_2_1_md["16.2.1 · Меч в руках и в движении<br/>Выполнена"]
    doc_tasks_16_2_2_md["16.2.2 · Сравнение визуальных сборок<br/>Выполнена"]
    doc_tasks_16_1_1_md --> doc_tasks_06_1_3_md
    doc_tasks_16_1_2_md --> doc_tasks_12_2_3_md
    doc_tasks_16_1_2_md --> doc_tasks_14_1_1_md
    doc_tasks_16_2_1_md --> doc_tasks_15_2_1_md
    doc_tasks_16_2_1_md --> doc_tasks_16_1_1_md
    doc_tasks_16_2_1_md --> doc_tasks_16_1_2_md
    doc_tasks_16_2_2_md --> doc_tasks_16_2_1_md
```

## [17. Объекты в существующих областях](../stages/17-objects.md)

```mermaid
flowchart TD
    doc_tasks_06_2_2_md["06.2.2 · Ресурсы после перезапуска и удаления<br/>Выполнена"]
    style doc_tasks_06_2_2_md stroke-dasharray: 5 5
    doc_tasks_14_1_1_md["14.1.1 · Снимок объектов активной области<br/>Выполнена"]
    style doc_tasks_14_1_1_md stroke-dasharray: 5 5
    doc_tasks_15_1_2_md["15.1.2 · Подход к NPC и взаимодействие<br/>Выполнена"]
    style doc_tasks_15_1_2_md stroke-dasharray: 5 5
    doc_tasks_15_2_1_md["15.2.1 · Камера и повторяемые снимки<br/>Выполнена"]
    style doc_tasks_15_2_1_md stroke-dasharray: 5 5
    doc_tasks_17_1_1_md["17.1.1 · Декорация в существующей области<br/>Выполнена"]
    doc_tasks_17_1_2_md["17.1.2 · Редактор размещения в игре<br/>Выполнена"]
    doc_tasks_17_2_1_md["17.2.1 · Интерактивный сундук с сохранением<br/>Выполнена"]
    doc_tasks_17_2_2_md["17.2.2 · Личная комната в существующей зоне<br/>Выполнена"]
    doc_tasks_18_2_1_md["18.2.1 · Найм, отказ и холодная загрузка<br/>Выполнена"]
    style doc_tasks_18_2_1_md stroke-dasharray: 5 5
    doc_tasks_17_1_1_md --> doc_tasks_06_2_2_md
    doc_tasks_17_1_1_md --> doc_tasks_14_1_1_md
    doc_tasks_17_1_2_md --> doc_tasks_15_2_1_md
    doc_tasks_17_1_2_md --> doc_tasks_17_1_1_md
    doc_tasks_17_2_1_md --> doc_tasks_15_1_2_md
    doc_tasks_17_2_1_md --> doc_tasks_17_1_1_md
    doc_tasks_17_2_2_md --> doc_tasks_17_1_2_md
    doc_tasks_17_2_2_md --> doc_tasks_17_2_1_md
    doc_tasks_17_2_2_md --> doc_tasks_18_2_1_md
```

## [18. Независимый спутник WotR](../stages/18-companions.md)

```mermaid
flowchart TD
    doc_tasks_02_2_2_md["02.2.2 · Запись и холодная загрузка<br/>Выполнена"]
    style doc_tasks_02_2_2_md stroke-dasharray: 5 5
    doc_tasks_09_1_3_md["09.1.3 · Поиск и переходы по полям в обе стороны<br/>Выполнена"]
    style doc_tasks_09_1_3_md stroke-dasharray: 5 5
    doc_tasks_12_1_2_md["12.1.2 · Прогрессии персонажей и требования<br/>Выполнена"]
    style doc_tasks_12_1_2_md stroke-dasharray: 5 5
    doc_tasks_12_2_1_md["12.2.1 · Досье спутника и сюжетные развилки<br/>Выполнена"]
    style doc_tasks_12_2_1_md stroke-dasharray: 5 5
    doc_tasks_13_1_3_md["13.1.3 · Реестр идентификаторов проекта<br/>Выполнена"]
    style doc_tasks_13_1_3_md stroke-dasharray: 5 5
    doc_tasks_13_1_4_md["13.1.4 · Связи исходников мода с игровыми объектами<br/>Выполнена"]
    style doc_tasks_13_1_4_md stroke-dasharray: 5 5
    doc_tasks_14_1_2_md["14.1.2 · Состояние спутника и группы<br/>Выполнена"]
    style doc_tasks_14_1_2_md stroke-dasharray: 5 5
    doc_tasks_15_2_2_md["15.2.2 · Переход между областями и отдых<br/>Выполнена"]
    style doc_tasks_15_2_2_md stroke-dasharray: 5 5
    doc_tasks_18_1_1_md["18.1.1 · Технический паспорт ванильного спутника<br/>Выполнена"]
    doc_tasks_18_1_2_md["18.1.2 · Минимальный состав независимого спутника<br/>Выполнена"]
    doc_tasks_18_1_3_md["18.1.3 · PathfinderTestCompanion в существующей области<br/>Выполнена"]
    doc_tasks_18_2_1_md["18.2.1 · Найм, отказ и холодная загрузка<br/>Выполнена"]
    doc_tasks_18_2_2_md["18.2.2 · Резерв, возвращение и окончательный уход<br/>Выполнена"]
    doc_tasks_18_2_3_md["18.2.3 · Прогрессия, экипировка и выживание<br/>Выполнена"]
    doc_tasks_18_3_1_md["18.3.1 · Генератор каркаса второго спутника<br/>Выполнена"]
    doc_tasks_18_1_1_md --> doc_tasks_09_1_3_md
    doc_tasks_18_1_1_md --> doc_tasks_12_2_1_md
    doc_tasks_18_1_2_md --> doc_tasks_14_1_2_md
    doc_tasks_18_1_2_md --> doc_tasks_18_1_1_md
    doc_tasks_18_1_3_md --> doc_tasks_13_1_3_md
    doc_tasks_18_1_3_md --> doc_tasks_18_1_2_md
    doc_tasks_18_2_1_md --> doc_tasks_02_2_2_md
    doc_tasks_18_2_1_md --> doc_tasks_18_1_3_md
    doc_tasks_18_2_2_md --> doc_tasks_15_2_2_md
    doc_tasks_18_2_2_md --> doc_tasks_18_2_1_md
    doc_tasks_18_2_3_md --> doc_tasks_12_1_2_md
    doc_tasks_18_2_3_md --> doc_tasks_18_2_1_md
    doc_tasks_18_3_1_md --> doc_tasks_13_1_4_md
    doc_tasks_18_3_1_md --> doc_tasks_18_2_2_md
    doc_tasks_18_3_1_md --> doc_tasks_18_2_3_md
```

## [19. Диалоги, квесты и отношения](../stages/19-narrative.md)

```mermaid
flowchart TD
    doc_tasks_10_3_1_md["10.3.1 · Повторяемый боевой тест мода через MCP<br/>Выполнена"]
    style doc_tasks_10_3_1_md stroke-dasharray: 5 5
    doc_tasks_13_1_3_md["13.1.3 · Реестр идентификаторов проекта<br/>Выполнена"]
    style doc_tasks_13_1_3_md stroke-dasharray: 5 5
    doc_tasks_15_2_2_md["15.2.2 · Переход между областями и отдых<br/>Выполнена"]
    style doc_tasks_15_2_2_md stroke-dasharray: 5 5
    doc_tasks_18_2_1_md["18.2.1 · Найм, отказ и холодная загрузка<br/>Выполнена"]
    style doc_tasks_18_2_1_md stroke-dasharray: 5 5
    doc_tasks_18_2_2_md["18.2.2 · Резерв, возвращение и окончательный уход<br/>Выполнена"]
    style doc_tasks_18_2_2_md stroke-dasharray: 5 5
    doc_tasks_19_1_1_md["19.1.1 · Описание диалогов и сборка блюпринтов<br/>Выполнена"]
    doc_tasks_19_1_2_md["19.1.2 · Визуальный редактор диалоговых веток<br/>Выполнена"]
    doc_tasks_19_2_1_md["19.2.1 · Личный квест с несколькими исходами<br/>Выполнена"]
    doc_tasks_19_2_2_md["19.2.2 · Реакции в чужом диалоге и на отдыхе<br/>Выполнена"]
    doc_tasks_19_2_3_md["19.2.3 · Роман, доверие и конфликт отношений<br/>Выполнена"]
    doc_tasks_19_3_1_md["19.3.1 · Финал личной истории и слайды<br/>Выполнена"]
    doc_tasks_19_4_1_md["19.4.1 · Сюжетная зона на глобальной карте WotR<br/>Выполнена"]
    doc_tasks_19_4_2_md["19.4.2 · Первая встреча со спутником в пути до найма<br/>Выполнена"]
    doc_tasks_19_4_3_md["19.4.3 · Квестовая отметка на глобальной карте<br/>Выполнена"]
    doc_tasks_19_4_4_md["19.4.4 · Сюжетная засада и возвращение на маршрут<br/>Выполнена"]
    doc_tasks_27_2_3_md["27.2.3 · Встреча, найм и лагерь на карте WotR<br/>Выполнена"]
    style doc_tasks_27_2_3_md stroke-dasharray: 5 5
    doc_tasks_27_3_1_md["27.3.1 · Сюжетные условия, действия и журнал изменений состояния<br/>Выполнена"]
    style doc_tasks_27_3_1_md stroke-dasharray: 5 5
    doc_tasks_27_3_2_md["27.3.2 · Редактор личных квестов<br/>Выполнена"]
    style doc_tasks_27_3_2_md stroke-dasharray: 5 5
    doc_tasks_27_3_3_md["27.3.3 · Реакции в существующих разговорах и на привале<br/>Выполнена"]
    style doc_tasks_27_3_3_md stroke-dasharray: 5 5
    doc_tasks_19_1_1_md --> doc_tasks_13_1_3_md
    doc_tasks_19_1_1_md --> doc_tasks_18_2_1_md
    doc_tasks_19_1_2_md --> doc_tasks_19_1_1_md
    doc_tasks_19_2_1_md --> doc_tasks_19_1_1_md
    doc_tasks_19_2_2_md --> doc_tasks_15_2_2_md
    doc_tasks_19_2_2_md --> doc_tasks_19_1_1_md
    doc_tasks_19_2_3_md --> doc_tasks_19_2_1_md
    doc_tasks_19_2_3_md --> doc_tasks_19_2_2_md
    doc_tasks_19_3_1_md --> doc_tasks_18_2_2_md
    doc_tasks_19_3_1_md --> doc_tasks_19_2_3_md
    doc_tasks_19_4_1_md --> doc_tasks_27_3_1_md
    doc_tasks_19_4_1_md --> doc_tasks_27_3_3_md
    doc_tasks_19_4_2_md --> doc_tasks_19_4_1_md
    doc_tasks_19_4_2_md --> doc_tasks_27_2_3_md
    doc_tasks_19_4_3_md --> doc_tasks_19_4_1_md
    doc_tasks_19_4_3_md --> doc_tasks_27_3_2_md
    doc_tasks_19_4_4_md --> doc_tasks_10_3_1_md
    doc_tasks_19_4_4_md --> doc_tasks_19_4_1_md
    doc_tasks_19_4_4_md --> doc_tasks_27_3_2_md
```

## [20. Контрольные точки и проверка маршрутов](../stages/20-routes.md)

```mermaid
flowchart TD
    doc_tasks_05_1_2_md["05.1.2 · Ближайшее сохранение до развилки<br/>Выполнена"]
    style doc_tasks_05_1_2_md stroke-dasharray: 5 5
    doc_tasks_13_2_1_md["13.2.1 · Статическая проверка мода и блюпринтов<br/>Выполнена"]
    style doc_tasks_13_2_1_md stroke-dasharray: 5 5
    doc_tasks_13_3_1_md["13.3.1 · Сравнение сюжетного состояния копий сохранений<br/>Выполнена"]
    style doc_tasks_13_3_1_md stroke-dasharray: 5 5
    doc_tasks_13_3_3_md["13.3.3 · Единый прогон проверки модификации<br/>Выполнена"]
    style doc_tasks_13_3_3_md stroke-dasharray: 5 5
    doc_tasks_14_2_1_md["14.2.1 · Снимки и сравнение через CLI и MCP<br/>Выполнена"]
    style doc_tasks_14_2_1_md stroke-dasharray: 5 5
    doc_tasks_15_1_1_md["15.1.1 · Режимы управления и защита от повторов<br/>Выполнена"]
    style doc_tasks_15_1_1_md stroke-dasharray: 5 5
    doc_tasks_15_2_2_md["15.2.2 · Переход между областями и отдых<br/>Выполнена"]
    style doc_tasks_15_2_2_md stroke-dasharray: 5 5
    doc_tasks_19_1_1_md["19.1.1 · Описание диалогов и сборка блюпринтов<br/>Выполнена"]
    style doc_tasks_19_1_1_md stroke-dasharray: 5 5
    doc_tasks_19_2_3_md["19.2.3 · Роман, доверие и конфликт отношений<br/>Выполнена"]
    style doc_tasks_19_2_3_md stroke-dasharray: 5 5
    doc_tasks_20_1_1_md["20.1.1 · Каталог сюжетных контрольных точек<br/>Выполнена"]
    doc_tasks_20_1_2_md["20.1.2 · Лабораторная подготовка состояния<br/>Выполнена"]
    doc_tasks_20_2_1_md["20.2.1 · Проверка достижимости веток<br/>Выполнена"]
    doc_tasks_20_2_2_md["20.2.2 · Симуляция решений и покрытие маршрутов<br/>Выполнена"]
    doc_tasks_20_3_1_md["20.3.1 · Прогон маршрутов в WotR через MCP<br/>Выполнена"]
    doc_tasks_20_3_2_md["20.3.2 · Снятие паузы после перехода через MCP<br/>Выполнена"]
    doc_tasks_20_1_1_md --> doc_tasks_05_1_2_md
    doc_tasks_20_1_1_md --> doc_tasks_13_3_1_md
    doc_tasks_20_1_2_md --> doc_tasks_15_1_1_md
    doc_tasks_20_1_2_md --> doc_tasks_20_1_1_md
    doc_tasks_20_2_1_md --> doc_tasks_13_2_1_md
    doc_tasks_20_2_1_md --> doc_tasks_19_1_1_md
    doc_tasks_20_2_2_md --> doc_tasks_19_2_3_md
    doc_tasks_20_2_2_md --> doc_tasks_20_2_1_md
    doc_tasks_20_3_1_md --> doc_tasks_13_3_3_md
    doc_tasks_20_3_1_md --> doc_tasks_14_2_1_md
    doc_tasks_20_3_1_md --> doc_tasks_20_1_1_md
    doc_tasks_20_3_1_md --> doc_tasks_20_2_2_md
    doc_tasks_20_3_2_md --> doc_tasks_15_2_2_md
```

## [21. Отдельные игровые области](../stages/21-areas.md)

```mermaid
flowchart TD
    doc_tasks_02_2_2_md["02.2.2 · Запись и холодная загрузка<br/>Выполнена"]
    style doc_tasks_02_2_2_md stroke-dasharray: 5 5
    doc_tasks_06_2_2_md["06.2.2 · Ресурсы после перезапуска и удаления<br/>Выполнена"]
    style doc_tasks_06_2_2_md stroke-dasharray: 5 5
    doc_tasks_10_3_1_md["10.3.1 · Повторяемый боевой тест мода через MCP<br/>Выполнена"]
    style doc_tasks_10_3_1_md stroke-dasharray: 5 5
    doc_tasks_15_2_2_md["15.2.2 · Переход между областями и отдых<br/>Выполнена"]
    style doc_tasks_15_2_2_md stroke-dasharray: 5 5
    doc_tasks_17_2_2_md["17.2.2 · Личная комната в существующей зоне<br/>Выполнена"]
    style doc_tasks_17_2_2_md stroke-dasharray: 5 5
    doc_tasks_19_2_1_md["19.2.1 · Личный квест с несколькими исходами<br/>Выполнена"]
    style doc_tasks_19_2_1_md stroke-dasharray: 5 5
    doc_tasks_21_1_1_md["21.1.1 · Возможность отдельной сцены WotR<br/>Выполнена"]
    doc_tasks_21_1_2_md["21.1.2 · Изолированная комната с обратным переходом<br/>Выполнена"]
    doc_tasks_21_2_1_md["21.2.1 · Личная локация по квесту спутника<br/>Выполнена"]
    doc_tasks_21_3_1_md["21.3.1 · Помосты, пандусы и лестницы в квестовой области<br/>Можно начинать"]
    doc_tasks_21_3_2_md["21.3.2 · Боевая сетка и поиск пути на склоне<br/>Ждёт зависимостей"]
    doc_tasks_21_1_1_md --> doc_tasks_06_2_2_md
    doc_tasks_21_1_2_md --> doc_tasks_02_2_2_md
    doc_tasks_21_1_2_md --> doc_tasks_15_2_2_md
    doc_tasks_21_1_2_md --> doc_tasks_21_1_1_md
    doc_tasks_21_2_1_md --> doc_tasks_17_2_2_md
    doc_tasks_21_2_1_md --> doc_tasks_19_2_1_md
    doc_tasks_21_2_1_md --> doc_tasks_21_1_2_md
    doc_tasks_21_3_1_md --> doc_tasks_21_2_1_md
    doc_tasks_21_3_2_md --> doc_tasks_10_3_1_md
    doc_tasks_21_3_2_md --> doc_tasks_21_3_1_md
```

## [22. Совместимость сохранений между версиями мода](../stages/22-migration.md)

```mermaid
flowchart TD
    doc_tasks_13_1_3_md["13.1.3 · Реестр идентификаторов проекта<br/>Выполнена"]
    style doc_tasks_13_1_3_md stroke-dasharray: 5 5
    doc_tasks_13_3_3_md["13.3.3 · Единый прогон проверки модификации<br/>Выполнена"]
    style doc_tasks_13_3_3_md stroke-dasharray: 5 5
    doc_tasks_18_2_1_md["18.2.1 · Найм, отказ и холодная загрузка<br/>Выполнена"]
    style doc_tasks_18_2_1_md stroke-dasharray: 5 5
    doc_tasks_20_3_1_md["20.3.1 · Прогон маршрутов в WotR через MCP<br/>Выполнена"]
    style doc_tasks_20_3_1_md stroke-dasharray: 5 5
    doc_tasks_22_1_1_md["22.1.1 · Эталон сохранения предыдущей версии<br/>Выполнена"]
    doc_tasks_22_1_2_md["22.1.2 · Переход между версиями и миграции<br/>Выполнена"]
    doc_tasks_22_2_1_md["22.2.1 · Регрессия истории при выпуске мода<br/>Выполнена"]
    doc_tasks_22_1_1_md --> doc_tasks_13_1_3_md
    doc_tasks_22_1_1_md --> doc_tasks_18_2_1_md
    doc_tasks_22_1_2_md --> doc_tasks_13_3_3_md
    doc_tasks_22_1_2_md --> doc_tasks_22_1_1_md
    doc_tasks_22_2_1_md --> doc_tasks_20_3_1_md
    doc_tasks_22_2_1_md --> doc_tasks_22_1_2_md
```

## [23. Лаборатория классов и геймдизайна](../stages/23-classes.md)

```mermaid
flowchart TD
    doc_tasks_09_3_1_md["09.3.1 · Сверка браузера и агента на двух играх<br/>Выполнена"]
    style doc_tasks_09_3_1_md stroke-dasharray: 5 5
    doc_tasks_10_3_1_md["10.3.1 · Повторяемый боевой тест мода через MCP<br/>Выполнена"]
    style doc_tasks_10_3_1_md stroke-dasharray: 5 5
    doc_tasks_11_1_3_md["11.1.3 · Индекс сигнатур игрового API<br/>Выполнена"]
    style doc_tasks_11_1_3_md stroke-dasharray: 5 5
    doc_tasks_11_2_1_md["11.2.1 · Единый поиск по локальным источникам<br/>Выполнена"]
    style doc_tasks_11_2_1_md stroke-dasharray: 5 5
    doc_tasks_11_2_2_md["11.2.2 · Поиск через действующий MCP Toolkit<br/>Выполнена"]
    style doc_tasks_11_2_2_md stroke-dasharray: 5 5
    doc_tasks_11_3_1_md["11.3.1 · Обновление индексов после смены версии<br/>Выполнена"]
    style doc_tasks_11_3_1_md stroke-dasharray: 5 5
    doc_tasks_12_1_1_md["12.1.1 · Способности, заклинания и эффекты<br/>Выполнена"]
    style doc_tasks_12_1_1_md stroke-dasharray: 5 5
    doc_tasks_12_1_2_md["12.1.2 · Прогрессии персонажей и требования<br/>Выполнена"]
    style doc_tasks_12_1_2_md stroke-dasharray: 5 5
    doc_tasks_12_1_3_md["12.1.3 · Предметы, оружие и зачарования<br/>Выполнена"]
    style doc_tasks_12_1_3_md stroke-dasharray: 5 5
    doc_tasks_12_3_1_md["12.3.1 · Сопоставление Kingmaker и WotR<br/>Выполнена"]
    style doc_tasks_12_3_1_md stroke-dasharray: 5 5
    doc_tasks_13_1_2_md["13.1.2 · Рецепты для классов, UI, ресурсов и сохранений<br/>Выполнена"]
    style doc_tasks_13_1_2_md stroke-dasharray: 5 5
    doc_tasks_13_2_2_md["13.2.2 · Карта пересечений Harmony и патчей Owlcat<br/>Выполнена"]
    style doc_tasks_13_2_2_md stroke-dasharray: 5 5
    doc_tasks_14_1_2_md["14.1.2 · Состояние спутника и группы<br/>Выполнена"]
    style doc_tasks_14_1_2_md stroke-dasharray: 5 5
    doc_tasks_14_1_3_md["14.1.3 · Различия дампа и загруженного блюпринта<br/>Выполнена"]
    style doc_tasks_14_1_3_md stroke-dasharray: 5 5
    doc_tasks_23_1_1_md["23.1.1 · Реестр игровых классов и границы охвата<br/>Выполнена"]
    doc_tasks_23_1_2_md["23.1.2 · Источники и достоверность выводов о классе<br/>Выполнена"]
    doc_tasks_23_1_3_md["23.1.3 · Паспорт классовой книги заклинаний<br/>Выполнена"]
    doc_tasks_23_1_4_md["23.1.4 · Структурное досье класса<br/>Выполнена"]
    doc_tasks_23_1_5_md["23.1.5 · Проверка полноты досье обеих игр<br/>Выполнена"]
    doc_tasks_23_2_1_md["23.2.1 · Словарь механик и обратный поиск по классам<br/>Выполнена"]
    doc_tasks_23_2_2_md["23.2.2 · Путь от классовой особенности до события движка<br/>Выполнена"]
    doc_tasks_23_2_3_md["23.2.3 · Жизненный цикл состояния механики<br/>Выполнена"]
    doc_tasks_23_2_4_md["23.2.4 · Пригодность механик для нового класса<br/>Выполнена"]
    doc_tasks_23_2_5_md["23.2.5 · Эволюция одной механики между играми<br/>Можно начинать"]
    doc_tasks_23_3_1_md["23.3.1 · Экономика действий и режимы боя<br/>Выполнена"]
    doc_tasks_23_3_2_md["23.3.2 · Запас и восстановление классовых ресурсов<br/>Выполнена"]
    doc_tasks_23_3_3_md["23.3.3 · Боевой цикл, роли и нагрузка на игрока<br/>Выполнена"]
    doc_tasks_23_3_4_md["23.3.4 · Цена замен архетипа<br/>Выполнена"]
    doc_tasks_23_3_5_md["23.3.5 · Идентичность класса и сходство концепций<br/>Выполнена"]
    doc_tasks_23_4_1_md["23.4.1 · Пошаговая сборка персонажа до 20 уровня<br/>Выполнена"]
    doc_tasks_23_4_2_md["23.4.2 · Эталонные сборки и условия сравнения<br/>Выполнена"]
    doc_tasks_23_4_3_md["23.4.3 · Кривые силы и уровни резкого усиления<br/>Выполнена"]
    doc_tasks_23_4_4_md["23.4.4 · Мультиклассирование и опасные сочетания<br/>Выполнена"]
    doc_tasks_23_4_5_md["23.4.5 · Мифические синергии WotR<br/>Можно начинать"]
    doc_tasks_23_5_1_md["23.5.1 · Контекст класса через MCP по запросу<br/>Выполнена"]
    doc_tasks_23_5_2_md["23.5.2 · Сравнение и объяснение механик через MCP<br/>Выполнена"]
    doc_tasks_23_5_3_md["23.5.3 · Интерактивная шкала развития класса<br/>Выполнена"]
    doc_tasks_23_5_4_md["23.5.4 · Сравнение архетипов и граф механики в браузере<br/>Выполнена"]
    doc_tasks_23_5_5_md["23.5.5 · Выгрузка досье в Markdown<br/>Выполнена"]
    doc_tasks_23_6_1_md["23.6.1 · Подготовка тестового героя по рецепту<br/>Выполнена"]
    doc_tasks_23_6_2_md["23.6.2 · Повышение уровня и проверка выдач в игре<br/>Выполнена"]
    doc_tasks_23_6_3_md["23.6.3 · Серия классовых испытаний через MCP<br/>Можно начинать"]
    doc_tasks_23_6_4_md["23.6.4 · Сверка прогнозов с наблюдениями<br/>Ждёт зависимостей"]
    doc_tasks_23_6_5_md["23.6.5 · Проверка спорных синергий и влияния модов<br/>Ждёт зависимостей"]
    doc_tasks_23_7_1_md["23.7.1 · Описание замысла нового класса<br/>Выполнена"]
    doc_tasks_23_7_2_md["23.7.2 · Выбор между классом и архетипом<br/>Можно начинать"]
    doc_tasks_23_7_3_md["23.7.3 · Черновая прогрессия новой концепции<br/>Ждёт зависимостей"]
    doc_tasks_23_7_4_md["23.7.4 · Разбор баланса проекта и альтернатив<br/>Ждёт зависимостей"]
    doc_tasks_23_7_5_md["23.7.5 · Техническое задание и сквозная приёмка лаборатории<br/>Ждёт зависимостей"]
    doc_tasks_23_1_1_md --> doc_tasks_11_2_1_md
    doc_tasks_23_1_2_md --> doc_tasks_23_1_1_md
    doc_tasks_23_1_3_md --> doc_tasks_12_1_2_md
    doc_tasks_23_1_3_md --> doc_tasks_23_1_2_md
    doc_tasks_23_1_4_md --> doc_tasks_12_1_1_md
    doc_tasks_23_1_4_md --> doc_tasks_23_1_3_md
    doc_tasks_23_1_5_md --> doc_tasks_11_3_1_md
    doc_tasks_23_1_5_md --> doc_tasks_23_1_4_md
    doc_tasks_23_2_1_md --> doc_tasks_12_1_1_md
    doc_tasks_23_2_1_md --> doc_tasks_12_1_2_md
    doc_tasks_23_2_1_md --> doc_tasks_23_1_2_md
    doc_tasks_23_2_2_md --> doc_tasks_11_1_3_md
    doc_tasks_23_2_2_md --> doc_tasks_23_2_1_md
    doc_tasks_23_2_3_md --> doc_tasks_23_2_2_md
    doc_tasks_23_2_4_md --> doc_tasks_13_1_2_md
    doc_tasks_23_2_4_md --> doc_tasks_23_2_2_md
    doc_tasks_23_2_5_md --> doc_tasks_12_3_1_md
    doc_tasks_23_2_5_md --> doc_tasks_23_2_2_md
    doc_tasks_23_3_1_md --> doc_tasks_23_1_4_md
    doc_tasks_23_3_1_md --> doc_tasks_23_2_1_md
    doc_tasks_23_3_2_md --> doc_tasks_23_1_4_md
    doc_tasks_23_3_2_md --> doc_tasks_23_2_3_md
    doc_tasks_23_3_3_md --> doc_tasks_23_3_1_md
    doc_tasks_23_3_3_md --> doc_tasks_23_3_2_md
    doc_tasks_23_3_4_md --> doc_tasks_23_3_3_md
    doc_tasks_23_3_5_md --> doc_tasks_23_3_4_md
    doc_tasks_23_4_1_md --> doc_tasks_23_1_4_md
    doc_tasks_23_4_2_md --> doc_tasks_12_1_3_md
    doc_tasks_23_4_2_md --> doc_tasks_23_4_1_md
    doc_tasks_23_4_3_md --> doc_tasks_23_3_3_md
    doc_tasks_23_4_3_md --> doc_tasks_23_4_2_md
    doc_tasks_23_4_4_md --> doc_tasks_23_2_3_md
    doc_tasks_23_4_4_md --> doc_tasks_23_4_3_md
    doc_tasks_23_4_5_md --> doc_tasks_23_4_3_md
    doc_tasks_23_5_1_md --> doc_tasks_11_2_2_md
    doc_tasks_23_5_1_md --> doc_tasks_23_1_4_md
    doc_tasks_23_5_2_md --> doc_tasks_23_2_4_md
    doc_tasks_23_5_2_md --> doc_tasks_23_3_5_md
    doc_tasks_23_5_2_md --> doc_tasks_23_4_3_md
    doc_tasks_23_5_2_md --> doc_tasks_23_5_1_md
    doc_tasks_23_5_3_md --> doc_tasks_09_3_1_md
    doc_tasks_23_5_3_md --> doc_tasks_23_1_4_md
    doc_tasks_23_5_4_md --> doc_tasks_23_2_2_md
    doc_tasks_23_5_4_md --> doc_tasks_23_3_4_md
    doc_tasks_23_5_4_md --> doc_tasks_23_5_3_md
    doc_tasks_23_5_5_md --> doc_tasks_23_1_5_md
    doc_tasks_23_5_5_md --> doc_tasks_23_3_5_md
    doc_tasks_23_6_1_md --> doc_tasks_14_1_2_md
    doc_tasks_23_6_1_md --> doc_tasks_23_4_2_md
    doc_tasks_23_6_2_md --> doc_tasks_23_6_1_md
    doc_tasks_23_6_3_md --> doc_tasks_10_3_1_md
    doc_tasks_23_6_3_md --> doc_tasks_23_3_3_md
    doc_tasks_23_6_3_md --> doc_tasks_23_6_1_md
    doc_tasks_23_6_4_md --> doc_tasks_14_1_3_md
    doc_tasks_23_6_4_md --> doc_tasks_23_4_3_md
    doc_tasks_23_6_4_md --> doc_tasks_23_6_2_md
    doc_tasks_23_6_4_md --> doc_tasks_23_6_3_md
    doc_tasks_23_6_5_md --> doc_tasks_13_2_2_md
    doc_tasks_23_6_5_md --> doc_tasks_23_4_4_md
    doc_tasks_23_6_5_md --> doc_tasks_23_4_5_md
    doc_tasks_23_6_5_md --> doc_tasks_23_6_4_md
    doc_tasks_23_7_1_md --> doc_tasks_23_3_5_md
    doc_tasks_23_7_2_md --> doc_tasks_23_5_2_md
    doc_tasks_23_7_2_md --> doc_tasks_23_7_1_md
    doc_tasks_23_7_3_md --> doc_tasks_23_4_1_md
    doc_tasks_23_7_3_md --> doc_tasks_23_7_2_md
    doc_tasks_23_7_4_md --> doc_tasks_23_4_4_md
    doc_tasks_23_7_4_md --> doc_tasks_23_7_3_md
    doc_tasks_23_7_5_md --> doc_tasks_23_6_4_md
    doc_tasks_23_7_5_md --> doc_tasks_23_7_4_md
```

## [24. Универсальная проверка внешних модов](../stages/24-external-mods.md)

```mermaid
flowchart TD
    doc_tasks_08_3_1_md["08.3.1 · Две живые проверки без изменения моста<br/>Выполнена"]
    style doc_tasks_08_3_1_md stroke-dasharray: 5 5
    doc_tasks_13_3_3_md["13.3.3 · Единый прогон проверки модификации<br/>Выполнена"]
    style doc_tasks_13_3_3_md stroke-dasharray: 5 5
    doc_tasks_14_2_1_md["14.2.1 · Снимки и сравнение через CLI и MCP<br/>Выполнена"]
    style doc_tasks_14_2_1_md stroke-dasharray: 5 5
    doc_tasks_15_1_1_md["15.1.1 · Режимы управления и защита от повторов<br/>Выполнена"]
    style doc_tasks_15_1_1_md stroke-dasharray: 5 5
    doc_tasks_24_1_1_md["24.1.1 · Наблюдение расы, портрета, баффов и способностей юнита<br/>Выполнена"]
    doc_tasks_24_1_2_md["24.1.2 · Управление активируемой способностью через Control и MCP<br/>Выполнена"]
    doc_tasks_24_2_1_md["24.2.1 · Декларативные рецепты v2 для внешних модификаций WotR<br/>Выполнена"]
    doc_tasks_24_2_2_md["24.2.2 · Эталонный профиль и живая приёмка KitsunePortrait<br/>Выполнена"]
    doc_tasks_24_3_1_md["24.3.1 · Поддержка UI-модов, инспекции HUD, управления UMM и Harmony-статики<br/>Выполнена"]
    doc_tasks_24_1_1_md --> doc_tasks_14_2_1_md
    doc_tasks_24_1_2_md --> doc_tasks_15_1_1_md
    doc_tasks_24_1_2_md --> doc_tasks_24_1_1_md
    doc_tasks_24_2_1_md --> doc_tasks_08_3_1_md
    doc_tasks_24_2_1_md --> doc_tasks_13_3_3_md
    doc_tasks_24_2_1_md --> doc_tasks_24_1_2_md
    doc_tasks_24_2_2_md --> doc_tasks_24_2_1_md
    doc_tasks_24_3_1_md --> doc_tasks_24_2_1_md
```

## [25. Сюжетный атлас диалогов и квестов](../stages/25-story-atlas.md)

```mermaid
flowchart TD
    doc_tasks_09_1_2_md["09.1.2 · Индекс с указанием источника и полноты<br/>Выполнена"]
    style doc_tasks_09_1_2_md stroke-dasharray: 5 5
    doc_tasks_09_2_1_md["09.2.1 · Интерактивный просмотр без запуска игры<br/>Выполнена"]
    style doc_tasks_09_2_1_md stroke-dasharray: 5 5
    doc_tasks_09_2_2_md["09.2.2 · Чтение блюпринтов через MCP<br/>Выполнена"]
    style doc_tasks_09_2_2_md stroke-dasharray: 5 5
    doc_tasks_11_2_1_md["11.2.1 · Единый поиск по локальным источникам<br/>Выполнена"]
    style doc_tasks_11_2_1_md stroke-dasharray: 5 5
    doc_tasks_12_2_6_md["12.2.6 · Прогресс романов по сохранению<br/>Выполнена"]
    style doc_tasks_12_2_6_md stroke-dasharray: 5 5
    doc_tasks_13_3_1_md["13.3.1 · Сравнение сюжетного состояния копий сохранений<br/>Выполнена"]
    style doc_tasks_13_3_1_md stroke-dasharray: 5 5
    doc_tasks_25_1_1_md["25.1.1 · Исследование и схема сюжетного графа WotR и Kingmaker<br/>Выполнена"]
    doc_tasks_25_1_2_md["25.1.2 · Сборщик обогащённого индекса диалогов и квестов<br/>Выполнена"]
    doc_tasks_25_1_3_md["25.1.3 · Индекс последствий состояния, реактивности и точек врезки<br/>Выполнена"]
    doc_tasks_25_2_1_md["25.2.1 · Компактный графовый формат и CLI-запросы для агентов<br/>Выполнена"]
    doc_tasks_25_2_2_md["25.2.2 · Инструмент MCP pfkit_story для навигации по сюжетному графу<br/>Выполнена"]
    doc_tasks_25_2_3_md["25.2.3 · Контекст сохранения .zks и проверка конфликтов в агентском API<br/>Выполнена"]
    doc_tasks_25_3_1_md["25.3.1 · Оболочка веб-Атласа, каталог актов и макро-карта квестов<br/>Выполнена"]
    doc_tasks_25_3_2_md["25.3.2 · Интерактивный визуальный граф ветвления диалога<br/>Выполнена"]
    doc_tasks_25_3_3_md["25.3.3 · Инспектор условий, последствий, реактивности и точек врезки<br/>Выполнена"]
    doc_tasks_25_3_4_md["25.3.4 · Наложение сохранений .zks и сравнение веток в Атласе<br/>Выполнена"]
    doc_tasks_25_4_1_md["25.4.1 · Сквозная сверка агентской и человеческой версий Атласа на обеих играх<br/>Выполнена"]
    doc_tasks_25_1_1_md --> doc_tasks_09_1_2_md
    doc_tasks_25_1_1_md --> doc_tasks_11_2_1_md
    doc_tasks_25_1_2_md --> doc_tasks_25_1_1_md
    doc_tasks_25_1_3_md --> doc_tasks_25_1_2_md
    doc_tasks_25_2_1_md --> doc_tasks_25_1_3_md
    doc_tasks_25_2_2_md --> doc_tasks_09_2_2_md
    doc_tasks_25_2_2_md --> doc_tasks_25_2_1_md
    doc_tasks_25_2_3_md --> doc_tasks_13_3_1_md
    doc_tasks_25_2_3_md --> doc_tasks_25_2_2_md
    doc_tasks_25_3_1_md --> doc_tasks_09_2_1_md
    doc_tasks_25_3_1_md --> doc_tasks_25_2_1_md
    doc_tasks_25_3_2_md --> doc_tasks_25_3_1_md
    doc_tasks_25_3_3_md --> doc_tasks_25_3_2_md
    doc_tasks_25_3_4_md --> doc_tasks_12_2_6_md
    doc_tasks_25_3_4_md --> doc_tasks_25_3_3_md
    doc_tasks_25_4_1_md --> doc_tasks_25_2_3_md
    doc_tasks_25_4_1_md --> doc_tasks_25_3_4_md
```

## [26. Автономное тестирование сюжетных ветвей](../stages/26-story-runs.md)

```mermaid
flowchart TD
    doc_tasks_04_1_2_md["04.1.2 · Повторные и конкурирующие запросы<br/>Выполнена"]
    style doc_tasks_04_1_2_md stroke-dasharray: 5 5
    doc_tasks_04_2_2_md["04.2.2 · Продолжение наблюдения после обрыва<br/>Выполнена"]
    style doc_tasks_04_2_2_md stroke-dasharray: 5 5
    doc_tasks_04_3_1_md["04.3.1 · Проверка интерфейса агента при сбоях<br/>Выполнена"]
    style doc_tasks_04_3_1_md stroke-dasharray: 5 5
    doc_tasks_05_3_1_md["05.3.1 · Проверка достоверности сюжетных копий<br/>Выполнена"]
    style doc_tasks_05_3_1_md stroke-dasharray: 5 5
    doc_tasks_07_2_3_md["07.2.3 · Изолированная загрузка поздних сохранений Kingmaker<br/>Выполнена"]
    style doc_tasks_07_2_3_md stroke-dasharray: 5 5
    doc_tasks_12_2_6_md["12.2.6 · Прогресс романов по сохранению<br/>Выполнена"]
    style doc_tasks_12_2_6_md stroke-dasharray: 5 5
    doc_tasks_13_3_1_md["13.3.1 · Сравнение сюжетного состояния копий сохранений<br/>Выполнена"]
    style doc_tasks_13_3_1_md stroke-dasharray: 5 5
    doc_tasks_20_1_1_md["20.1.1 · Каталог сюжетных контрольных точек<br/>Выполнена"]
    style doc_tasks_20_1_1_md stroke-dasharray: 5 5
    doc_tasks_25_2_3_md["25.2.3 · Контекст сохранения .zks и проверка конфликтов в агентском API<br/>Выполнена"]
    style doc_tasks_25_2_3_md stroke-dasharray: 5 5
    doc_tasks_26_1_1_md["26.1.1 · Сеансы Kingmaker через MCP<br/>Выполнена"]
    doc_tasks_26_1_2_md["26.1.2 · Чтение диалога и выбор ответа в Kingmaker<br/>Выполнена"]
    doc_tasks_26_1_3_md["26.1.3 · Запись и холодная загрузка сюжетной копии Kingmaker<br/>Выполнена"]
    doc_tasks_26_1_4_md["26.1.4 · Штатный запуск и проверка сюжетной сцены Kingmaker<br/>Выполнена"]
    doc_tasks_26_1_5_md["26.1.5 · Повторное прохождение развилки и сравнение исходов<br/>Выполнена"]
    doc_tasks_26_2_1_md["26.2.1 · Хронология сюжетных событий Bridge<br/>Выполнена"]
    doc_tasks_26_2_2_md["26.2.2 · Поиск ближайшей копии до сюжетного решения<br/>Выполнена"]
    doc_tasks_26_3_1_md["26.3.1 · Защита настроек и дополнительных файлов сторонних модов<br/>Можно начинать"]
    doc_tasks_26_3_2_md["26.3.2 · Сюжетные копии DLC-кампаний Kingmaker<br/>Выполнена"]
    doc_tasks_26_3_3_md["26.3.3 · Диагностика зависших сюжетных сеансов<br/>Выполнена"]
    doc_tasks_26_1_1_md --> doc_tasks_04_1_2_md
    doc_tasks_26_1_1_md --> doc_tasks_04_2_2_md
    doc_tasks_26_1_1_md --> doc_tasks_07_2_3_md
    doc_tasks_26_1_2_md --> doc_tasks_26_1_1_md
    doc_tasks_26_1_3_md --> doc_tasks_26_1_1_md
    doc_tasks_26_1_4_md --> doc_tasks_25_2_3_md
    doc_tasks_26_1_4_md --> doc_tasks_26_1_2_md
    doc_tasks_26_1_5_md --> doc_tasks_05_3_1_md
    doc_tasks_26_1_5_md --> doc_tasks_13_3_1_md
    doc_tasks_26_1_5_md --> doc_tasks_26_1_3_md
    doc_tasks_26_1_5_md --> doc_tasks_26_1_4_md
    doc_tasks_26_2_1_md --> doc_tasks_26_1_2_md
    doc_tasks_26_2_2_md --> doc_tasks_12_2_6_md
    doc_tasks_26_2_2_md --> doc_tasks_20_1_1_md
    doc_tasks_26_3_1_md --> doc_tasks_07_2_3_md
    doc_tasks_26_3_2_md --> doc_tasks_26_1_3_md
    doc_tasks_26_3_3_md --> doc_tasks_04_3_1_md
    doc_tasks_26_3_3_md --> doc_tasks_07_2_3_md
```

## [27. Pathfinder Companion Studio](../stages/27-companion-studio.md)

```mermaid
flowchart TD
    doc_tasks_12_2_1_md["12.2.1 · Досье спутника и сюжетные развилки<br/>Выполнена"]
    style doc_tasks_12_2_1_md stroke-dasharray: 5 5
    doc_tasks_13_1_3_md["13.1.3 · Реестр идентификаторов проекта<br/>Выполнена"]
    style doc_tasks_13_1_3_md stroke-dasharray: 5 5
    doc_tasks_13_3_3_md["13.3.3 · Единый прогон проверки модификации<br/>Выполнена"]
    style doc_tasks_13_3_3_md stroke-dasharray: 5 5
    doc_tasks_15_2_2_md["15.2.2 · Переход между областями и отдых<br/>Выполнена"]
    style doc_tasks_15_2_2_md stroke-dasharray: 5 5
    doc_tasks_18_2_1_md["18.2.1 · Найм, отказ и холодная загрузка<br/>Выполнена"]
    style doc_tasks_18_2_1_md stroke-dasharray: 5 5
    doc_tasks_18_2_2_md["18.2.2 · Резерв, возвращение и окончательный уход<br/>Выполнена"]
    style doc_tasks_18_2_2_md stroke-dasharray: 5 5
    doc_tasks_18_2_3_md["18.2.3 · Прогрессия, экипировка и выживание<br/>Выполнена"]
    style doc_tasks_18_2_3_md stroke-dasharray: 5 5
    doc_tasks_18_3_1_md["18.3.1 · Генератор каркаса второго спутника<br/>Выполнена"]
    style doc_tasks_18_3_1_md stroke-dasharray: 5 5
    doc_tasks_19_1_1_md["19.1.1 · Описание диалогов и сборка блюпринтов<br/>Выполнена"]
    style doc_tasks_19_1_1_md stroke-dasharray: 5 5
    doc_tasks_19_1_2_md["19.1.2 · Визуальный редактор диалоговых веток<br/>Выполнена"]
    style doc_tasks_19_1_2_md stroke-dasharray: 5 5
    doc_tasks_19_2_1_md["19.2.1 · Личный квест с несколькими исходами<br/>Выполнена"]
    style doc_tasks_19_2_1_md stroke-dasharray: 5 5
    doc_tasks_19_2_2_md["19.2.2 · Реакции в чужом диалоге и на отдыхе<br/>Выполнена"]
    style doc_tasks_19_2_2_md stroke-dasharray: 5 5
    doc_tasks_19_2_3_md["19.2.3 · Роман, доверие и конфликт отношений<br/>Выполнена"]
    style doc_tasks_19_2_3_md stroke-dasharray: 5 5
    doc_tasks_19_3_1_md["19.3.1 · Финал личной истории и слайды<br/>Выполнена"]
    style doc_tasks_19_3_1_md stroke-dasharray: 5 5
    doc_tasks_20_2_1_md["20.2.1 · Проверка достижимости веток<br/>Выполнена"]
    style doc_tasks_20_2_1_md stroke-dasharray: 5 5
    doc_tasks_20_2_2_md["20.2.2 · Симуляция решений и покрытие маршрутов<br/>Выполнена"]
    style doc_tasks_20_2_2_md stroke-dasharray: 5 5
    doc_tasks_20_3_1_md["20.3.1 · Прогон маршрутов в WotR через MCP<br/>Выполнена"]
    style doc_tasks_20_3_1_md stroke-dasharray: 5 5
    doc_tasks_22_1_2_md["22.1.2 · Переход между версиями и миграции<br/>Выполнена"]
    style doc_tasks_22_1_2_md stroke-dasharray: 5 5
    doc_tasks_22_2_1_md["22.2.1 · Регрессия истории при выпуске мода<br/>Выполнена"]
    style doc_tasks_22_2_1_md stroke-dasharray: 5 5
    doc_tasks_27_1_1_md["27.1.1 · Формат проекта и границы генерации<br/>Выполнена"]
    doc_tasks_27_1_2_md["27.1.2 · Создание и восстановление проекта в Studio<br/>Выполнена"]
    doc_tasks_27_1_3_md["27.1.3 · Самостоятельный мод без тестового профиля<br/>Выполнена"]
    doc_tasks_27_2_1_md["27.2.1 · Карточка персонажа и развитие<br/>Выполнена"]
    doc_tasks_27_2_2_md["27.2.2 · Диалоги и локализация внутри Studio<br/>Выполнена"]
    doc_tasks_27_2_3_md["27.2.3 · Встреча, найм и лагерь на карте WotR<br/>Выполнена"]
    doc_tasks_27_2_4_md["27.2.4 · Сборка из окна Studio и первый игровой запуск<br/>Выполнена"]
    doc_tasks_27_3_1_md["27.3.1 · Сюжетные условия, действия и журнал изменений состояния<br/>Выполнена"]
    doc_tasks_27_3_2_md["27.3.2 · Редактор личных квестов<br/>Выполнена"]
    doc_tasks_27_3_3_md["27.3.3 · Реакции в существующих разговорах и на привале<br/>Выполнена"]
    doc_tasks_27_3_4_md["27.3.4 · Конструктор дружбы, романа и конфликтов<br/>Выполнена"]
    doc_tasks_27_3_5_md["27.3.5 · Редактор финальных сцен и слайдов<br/>Выполнена"]
    doc_tasks_27_4_1_md["27.4.1 · Досье авторского спутника по сохранению<br/>Выполнена"]
    doc_tasks_27_4_2_md["27.4.2 · Проверка веток и запуск игровых сценариев из Studio<br/>Выполнена"]
    doc_tasks_27_4_3_md["27.4.3 · Архив UMM и совместимость обновлений<br/>Выполнена"]
    doc_tasks_27_4_4_md["27.4.4 · Полный авторский проект и приёмка Companion Studio<br/>Выполнена"]
    doc_tasks_27_1_1_md --> doc_tasks_13_1_3_md
    doc_tasks_27_1_1_md --> doc_tasks_18_3_1_md
    doc_tasks_27_1_1_md --> doc_tasks_19_1_1_md
    doc_tasks_27_1_2_md --> doc_tasks_27_1_1_md
    doc_tasks_27_1_3_md --> doc_tasks_27_1_1_md
    doc_tasks_27_2_1_md --> doc_tasks_18_2_3_md
    doc_tasks_27_2_1_md --> doc_tasks_27_1_2_md
    doc_tasks_27_2_2_md --> doc_tasks_19_1_2_md
    doc_tasks_27_2_2_md --> doc_tasks_27_1_2_md
    doc_tasks_27_2_3_md --> doc_tasks_18_2_1_md
    doc_tasks_27_2_3_md --> doc_tasks_18_2_2_md
    doc_tasks_27_2_3_md --> doc_tasks_27_2_1_md
    doc_tasks_27_2_3_md --> doc_tasks_27_2_2_md
    doc_tasks_27_2_4_md --> doc_tasks_27_1_3_md
    doc_tasks_27_2_4_md --> doc_tasks_27_2_3_md
    doc_tasks_27_3_1_md --> doc_tasks_19_2_1_md
    doc_tasks_27_3_1_md --> doc_tasks_19_2_2_md
    doc_tasks_27_3_1_md --> doc_tasks_19_2_3_md
    doc_tasks_27_3_1_md --> doc_tasks_27_2_2_md
    doc_tasks_27_3_2_md --> doc_tasks_27_3_1_md
    doc_tasks_27_3_3_md --> doc_tasks_15_2_2_md
    doc_tasks_27_3_3_md --> doc_tasks_27_3_1_md
    doc_tasks_27_3_4_md --> doc_tasks_27_3_1_md
    doc_tasks_27_3_5_md --> doc_tasks_19_3_1_md
    doc_tasks_27_3_5_md --> doc_tasks_27_3_1_md
    doc_tasks_27_4_1_md --> doc_tasks_12_2_1_md
    doc_tasks_27_4_1_md --> doc_tasks_27_3_1_md
    doc_tasks_27_4_2_md --> doc_tasks_13_3_3_md
    doc_tasks_27_4_2_md --> doc_tasks_20_2_1_md
    doc_tasks_27_4_2_md --> doc_tasks_20_2_2_md
    doc_tasks_27_4_2_md --> doc_tasks_20_3_1_md
    doc_tasks_27_4_2_md --> doc_tasks_27_2_4_md
    doc_tasks_27_4_2_md --> doc_tasks_27_3_1_md
    doc_tasks_27_4_3_md --> doc_tasks_22_1_2_md
    doc_tasks_27_4_3_md --> doc_tasks_22_2_1_md
    doc_tasks_27_4_3_md --> doc_tasks_27_2_4_md
    doc_tasks_27_4_4_md --> doc_tasks_27_3_2_md
    doc_tasks_27_4_4_md --> doc_tasks_27_3_3_md
    doc_tasks_27_4_4_md --> doc_tasks_27_3_4_md
    doc_tasks_27_4_4_md --> doc_tasks_27_3_5_md
    doc_tasks_27_4_4_md --> doc_tasks_27_4_1_md
    doc_tasks_27_4_4_md --> doc_tasks_27_4_2_md
    doc_tasks_27_4_4_md --> doc_tasks_27_4_3_md
```

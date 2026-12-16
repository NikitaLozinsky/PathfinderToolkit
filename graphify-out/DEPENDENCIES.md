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
    doc_tasks_07_1_1_md --> doc_tasks_00_1_1_md
    doc_tasks_07_1_2_md --> doc_tasks_04_2_2_md
    doc_tasks_07_1_2_md --> doc_tasks_07_1_1_md
    doc_tasks_07_2_1_md --> doc_tasks_07_1_2_md
    doc_tasks_07_2_2_md --> doc_tasks_07_2_1_md
```

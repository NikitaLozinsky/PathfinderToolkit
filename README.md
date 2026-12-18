# Pathfinder Toolkit

<p align="center">
  <img src="media/token-icon-preview.png" alt="Explorer's Token — model and icon previews" width="250">
</p>

<p align="center"><b>Моддинг, проверка и исследование Pathfinder на локальных данных</b><br>
<b>Wrath of the Righteous · Kingmaker</b></p>

<p align="center">
  <a href="#русский">Русский</a> · <a href="#english">English</a> ·
  <a href="#архитектура--architecture">Архитектура / Architecture</a> ·
  <a href="https://github.com/NikitaLozinsky/PathfinderToolkit/tree/dev">Development</a>
</p>

---

## Русский

**Pathfinder Toolkit** — набор инструментов для разработчиков модов, игроков и ИИ-агентов, работающих с играми Owlcat. Он объединяет локальный поиск по игровым данным, анализ сохранений и сюжетных условий, визуальные инструменты и воспроизводимые проверки в запущенной игре.

Проект рассчитан на Windows и собственные легально установленные игры. Все игровые данные обрабатываются локально.

### Возможности

| Область | Что уже доступно |
| --- | --- |
| Автоматизация WotR | JSON-рецепты проверки партии, героя, области и денег. Предварительная проверка, сравнение ожидаемого и фактического состояния, отчёт по шагам, отмена и восстановление. |
| Проверка модификаций | Сборка PathfinderToken, сверка MVID, проверка выдачи и отсутствия дублей, локализации RU/EN, иконки и сохранности предмета после холодной загрузки. |
| Локальный MCP | Поиск, просмотр плана, запуск, состояние, ожидание, отмена и отчёт. CLI и MCP используют один исполнитель. Повтор requestKey после переподключения возвращает существующий прогон. |
| Поиск игровых данных | Поиск по локализации, блюпринтам, C# и сигнатурам DLL, сюжетным связям и индексам модов обеих игр. Источники и версии разделены по игре. |
| Справочник спутников | Локальный HTML и JSON, задания, диалоги, условия реплик, сюжетные ветки, 16 романтических маршрутов и отдельные встречи. |
| Анализ сохранений | Чтение .zks, сопоставление двух копий, отображение известных состояний романа и условий. Отсутствующие доказательства отмечаются явно. |
| Сюжетные тесты WotR | Поиск диалоговых условий, подбор копии сохранения, проверка рецепта и сравнение результатов веток. |
| Kingmaker | Отдельный адаптер Bridge. Проверено завершение цели пролога в изолированном профиле с последующей холодной загрузкой. |
| Ассеты WotR | Генерация модели, текстуры и иконки в Blender, сборка OMM-пакета в Unity, проверка материалов и модели в игре. |

### Летопись спутников

![Летопись спутников — экран выбора персонажа с поиском и фильтрами](media/companion-catalog.png)

Справочник формируется из локальных игровых источников. Можно открыть одного спутника, пройти по сюжетным связям или загрузить один либо два архива сохранения. Условия оцениваются по доступным данным; отсутствие записи не доказывает, что игрок пропустил конкретную реплику. Диагностика всех ошибок и способов восстановления романов остаётся отдельной задачей.

### От ассета до проверки в игре

| Модель и материал | Проверка иконки |
| :---: | :---: |
| ![Рендер жетона](media/explorer-token.png) | ![Иконка на двух фонах и в разных размерах](media/token-icon-preview.png) |

Explorer's Token — собственный тестовый предмет проекта. Он позволяет проверить полный цикл от сборки мода до сохранения предмета и его повторной загрузки. Иллюстрации показывают подготовленные ассеты, снимок справочника показывает интерфейс. Портреты на снимке принадлежат соответствующим играм Owlcat Games.

## Архитектура / Architecture

Два основных контура используют общий клиентский интерфейс. Первый исследует данные без запуска игры. Второй управляет изолированным игровым сеансом.

```mermaid
flowchart TB
    U["Player / Mod developer / AI agent"] --> CLI["CLI · .NET"]
    U --> MCP["MCP · JSON-RPC stdio"]
    CLI --> SEARCH["Local search and story analysis"]
    MCP --> SEARCH
    CLI --> ENGINE["Toolkit engine"]
    MCP --> ENGINE
    U --> KM_RUN["Kingmaker scenario script"]
    subgraph DATA["Offline data"]
        SEARCH --> INDEX["Metadata · SQLite indexes"]
        INDEX --> SOURCES["Blueprints · localization · C# · DLLs"]
        SEARCH --> GUIDE["Companion guide · HTML / JSON"]
        GUIDE --> SAVES["Local ZKS save reader"]
    end
    subgraph LIVE["Isolated game automation"]
        ENGINE --> PLAN["Recipe catalog · preflight"]
        PLAN --> RUN["PowerShell scenario runner"]
        RUN --> BRIDGE["Bridge · UMM / Harmony"]
        BRIDGE --> WOTR["Wrath of the Righteous"]
        KM_RUN --> KM_BRIDGE["Kingmaker Bridge · UMM / Harmony"]
        KM_BRIDGE --> KM["Kingmaker"]
        RUN --> REPORT["Checks · reports · cleanup"]
        KM_RUN --> REPORT
    end
    classDef entry fill:#23434c,stroke:#73b1c4,color:#fff
    classDef offline fill:#275343,stroke:#84bf9e,color:#fff
    classDef live fill:#704827,stroke:#deb175,color:#fff
    class U,CLI,MCP entry
    class SEARCH,INDEX,SOURCES,GUIDE,SAVES offline
    class ENGINE,PLAN,RUN,BRIDGE,WOTR,KM_RUN,KM_BRIDGE,KM,REPORT live
```

### Жизненный цикл автоматизированной проверки / Test lifecycle

```mermaid
flowchart LR
    A["Import save copy"] --> B["Validate recipe and SHA-256"]
    B --> C["Start isolated profile"]
    C --> D["Load · inspect"]
    D --> E{"Assertions"}
    E -->|Match| F["Passed"]
    E -->|Mismatch| G["Assertion failed"]
    D -->|Cancel / failure| H["Cancelled / infrastructure failure"]
    F --> I["Stop game · restore"]
    G --> I
    H --> I
    I --> J["Verify original files and report"]
    classDef normal fill:#23434c,stroke:#73b1c4,color:#fff
    classDef pass fill:#275343,stroke:#84bf9e,color:#fff
    classDef fail fill:#773b34,stroke:#e39c91,color:#fff
    class A,B,C,D,E,I,J normal
    class F pass
    class G,H fail
```

Рецепт v1 читает состояние WotR и сравнивает его с заранее заданными ожиданиями. Отдельные сценарии Token и сюжетного теста разрешают строго ограниченные игровые действия на копии. Проверки завершения и очистки фиксируются независимо.

## Быстрый старт / Quick start

### Требования

- Windows, PowerShell 7.5+, .NET SDK 10 (файл .slnx), .NET 8 runtime, .NET Framework 4.8 reference assemblies.
- Steam, Unity Mod Manager и установленная целевая игра для живых проверок.
- Настройте переменные `WOTR_PATH` и `KM_PATH` для полной сборки. Для одной игры можно собрать Client и соответствующий Bridge отдельно.
- Поиск по полным игровым данным требует локальных дампов, декомпиляции и SQLite-индексов. Используются Python 3.13 и локальные экспортеры, для сравнения сохранений нужен Node.js 24. Подробности приведены в [карте источников](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/INDEXES.md).
- Генерация ассетов требует Blender и Owlcat Modification Template с Unity 2019.4.26f1.

```powershell
dotnet build PathfinderToolkit.slnx -c Release
dotnet src/Client/bin/Release/net8.0-windows/Client.dll test
dotnet src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll test
```

### 1. Поиск и справочник / Search and guide

После подготовки локальных индексов:

```powershell
$client = 'src/Client/bin/Release/net8.0-windows/Client.dll'
dotnet $client search WOTR RuleAttackRoll --text
dotnet $client search KM 'Amiri'
dotnet $client companion WOTR --all
dotnet $client companion KM --all
```

Откройте `artifacts/companions/index.html`. Портреты можно извлечь локально из установленных игр вспомогательной командой из [руководства](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/COMPANIONS.md). Обновление индексов выполняется отдельно.

### 2. Локальный MCP / Local MCP

```powershell
$dll = 'src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll'
dotnet $dll --repo . cli pfkit_status '{}'
dotnet $dll --repo . cli pfkit_list '{}'
dotnet $dll --repo .
```

Последняя команда запускает stdio-сервер. Конфигурация для проекта находится в `.mcp.json`. Для проверки рецептов сначала импортируйте ручную копию WotR, затем добавьте JSON из `recipes/examples/` в `artifacts/recipes/catalog/`. Подробные команды предварительного просмотра и запуска доступны в [руководстве рецептов](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/RECIPES.md).

### 3. Полный тест жетона / Live token test

Закройте игру, оставьте Steam запущенным и укажите путь к ручному сохранению WotR без тестового предмета. Сценарий выполняет три отдельных игровых запуска, создаёт новый слот в изолированном профиле и проверяет его после загрузки.

```powershell
. ./checks/Saves.ps1
$copy = Import-TestCopy (Read-Host 'Full path to a manual WotR .zks')
./checks/RunToken.ps1 -SaveId $copy.id
```

Отчёты и пакет находятся в `artifacts/scenario/`. При сбое проверьте статус с помощью `./checks/Bridge.ps1 status`, дождитесь завершения записи и после закрытия тестовой игры выполните `./checks/Bridge.ps1 restore`. Для Kingmaker добавьте `-Adapter Kingmaker`.

## Проверено / Verification

| Область | Статус |
| --- | --- |
| WotR 2.7.0x | Игровая приёмка рецептов через CLI и MCP, намеренная ошибка, переподключение, отмена, Token и холодная загрузка. |
| Kingmaker 2.1.7b | Игровой тест пролога на отдельном адаптере. Рецепты v1 рассчитаны на WotR. |
| Этап 08 (v0.8.0) | 7 успешных контрольных случаев, включая ожидаемые отказ и отмену, в 9 отдельных игровых процессах. |
| Изоляция | Сверка исходных сохранений, облачного манифеста и защищённых файлов. Тестовые моды были удалены после завершения. |

Автоматические боевые действия и формулы, расширенный браузер блюпринтов, полная диагностика романов и системная проверка совместимости модов остаются в плане. Результаты зависят от версии игры и установленного набора модов. Делайте резервные копии. Другие моды могут обновлять свои кэши, настройки и журналы во время игры.

## English

**Pathfinder Toolkit** is a local modding and game-data toolkit for Owlcat's Pathfinder games. It combines searchable metadata, a companion and romance guide, read-only save analysis, and repeatable in-game checks. The CLI and Model Context Protocol (MCP) share the same execution engine.

- **Offline tools:** search indexed blueprints, localization, source symbols, API signatures and mod references. Generate companion dossiers and compare save states.
- **Live WotR automation:** preflight JSON recipes, inspect isolated copies, compare actual results with independent assertions, reconnect to the same run, cancel safely and verify cleanup.
- **Token example:** build and load a UMM mod, verify identity, grant a single item, check language and icon evidence, save and cold-reload.
- **Kingmaker:** separate game adapter with a verified prologue objective scenario.
- **Asset workflow:** Blender-generated test assets, Unity OMM packaging and in-game model/material checks.

The PowerShell commands above are shared across languages. The full metadata workflow depends on locally prepared game exports. The project does not distribute the games, their data dumps or personal saves. The companion-guide screenshot is an illustration of the interface. Playable combat automation and complete romance recovery diagnostics are planned features.

## Документация и ветки / Documentation and branches

| Документ / Guide | Содержание / Contents |
| --- | --- |
| [Recipes](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/RECIPES.md) | JSON recipes and acceptance |
| [MCP](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/MCP.md) | Agent tools, schema, reconnect and cancellation |
| [Discovery](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/DISCOVERY.md) · [Indexes](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/INDEXES.md) | Local game-data lookup and snapshots |
| [Companions](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/COMPANIONS.md) | Dossiers, romance and save comparison |
| [Saves](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/SAVES.md) · [Story](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/STORY.md) | Isolated profiles and story conditions |
| [Token](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/TOKEN.md) · [Assets](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/ASSETS.md) · [Kingmaker](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/KINGMAKER.md) | Game-specific workflows |

- **master** — исполняемый исходный код, конфигурация сборки, рабочие скрипты, примеры рецептов и README с иллюстрациями.
- **dev** — полный набор разработки, включая тесты, [карточки](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/README.md), [дорожную карту](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/ROADMAP.md), [журнал проверок](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/LOG.md) и [граф архитектуры](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/graphify-out/GRAPH_REPORT.md).

Local artifacts, generated game-data indices, dumps and saves are excluded from Git.

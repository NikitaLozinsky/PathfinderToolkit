# Pathfinder Toolkit

[English](#english) · [Русский](#русский)

---

## English

**Pathfinder Toolkit** is an autonomous build, isolation, in-game verification, and MCP integration toolkit for developing mods for Owlcat's *Pathfinder: Wrath of the Righteous* (with planned *Pathfinder: Kingmaker* support).

Given a single request, an AI agent or developer can build a mod, deploy it into a temporary isolated session, launch the game through Steam without manual clicks, verify behavior and localization before and after a cold restart, capture an in-game inventory screenshot, roll back temporary files, and return a clean release ZIP plus a structured report.

### Architecture

```mermaid
flowchart TB
    subgraph agent ["Agent & Client Layer"]
        MCPClient["AI Agent / MCP Client"]
        CLI["Local CLI / PowerShell 7"]
    end

    subgraph control ["Orchestration & Safety Layer"]
        MCP["PathfinderMcp (src/Mcp)\nstdio JSON-RPC 2.0 · Mutex · Idempotency"]
        Runner["Scenario Runner (checks/RunToken.ps1)\nBuild · MVID Gate · 3-Phase Cycle · Rollback"]
        Story["Story Toolkit (src/Story)\nBranch Tracer · Save Ranker · Recipe Preflight"]
        PipeClient["Bridge Client (src/Client)\nNamed Pipe · Session & Hash Validation"]
    end

    subgraph game ["WotR / Unity Runtime (Isolated Session)"]
        Bridge["PathfinderBridge (src/Bridge, UMM)\nMain-Thread Tick · Harmony Save Isolation"]
        Mod["Target Mod (e.g., src/Token)\nMVID Verified · ruRU / enGB Localization"]
        TestProfile["Isolated Save Profile\nLocalAppData/PathfinderToolkit"]
    end

    subgraph protected ["Protected User Data"]
        UserSaves["User Saved Games & Steam Cloud\nSHA256 & remotecache.vdf Verified"]
    end

    subgraph outputs ["Verified Artifacts"]
        Zip["Release Mod ZIP\nInfo.json + DLL"]
        Report["report.json / report.md\ninventory.png · Session Logs"]
    end

    MCPClient -->|"pfkit_* tools"| MCP
    CLI --> Runner
    CLI --> Story
    MCP -->|"Detached process"| Runner
    Runner --> PipeClient
    PipeClient <-->|"Named Pipe (one-shot token)"| Bridge
    Bridge --> Mod
    Bridge -->|"Redirected I/O"| TestProfile
    Bridge -.->|"Uploads Blocked & Verified"| UserSaves
    Runner --> Zip
    Runner --> Report
```

### Key Features

- **Hands-free WotR Bridge ([docs/BRIDGE.md](docs/BRIDGE.md)):** UMM service mod (`src/Bridge`) + CLI client (`src/Client`) communicating over a current-user Named Pipe on the Unity main thread. Stays completely inactive during ordinary game launches.
- **Strict Save & Cloud Isolation ([docs/SAVES.md](docs/SAVES.md)):** Redirects save reads/writes into a single-use profile under `%LOCALAPPDATA%\PathfinderToolkit`, blocks cloud uploads, verifies user saves and Steam `remotecache.vdf` by SHA256 before and after every run, and refuses to attach to an already open user game.
- **Autonomous 3-Phase Mod Verification ([docs/TOKEN.md](docs/TOKEN.md)):** Reproducible snapshot builds with MVID verification inside WotR, baseline control run (`load + save`), grant & save run, cold reload run, `ruRU`/`enGB` localization checks with locale restore, differential exception filtering, automated inventory screenshot (`inventory.png`), negative assertion proof, clean rollback, and a clean release ZIP.
- **Local MCP Server for AI Agents ([docs/MCP.md](docs/MCP.md)):** `src/Mcp` exposes 6 tools (`pfkit_status`, `pfkit_list`, `pfkit_run`, `pfkit_wait`, `pfkit_cancel`, `pfkit_report`) over stdio JSON-RPC 2.0 (`.mcp.json`), with `requestKey` idempotency, conflict/busy guards, owner-protected cancellation, path/junction guards, and detached runner lifetime so agents can reconnect after disconnects by `runId`.
- **Story Branch & Save-Recipe Toolkit ([docs/STORY.md](docs/STORY.md)):** `src/Story` traces companion dialogue conditions across `WOTR_BLUEPRINTS`, ranks `.zks` saves before irreversible story forks using `WOTR_DECOMPILED` semantics, and preflight-validates story recipes (conflicting etudes, contradictory quest/objective outcomes, unresolved GUIDs, dependency cycles) without mutating save copies.

### Quick Start

1. **Prerequisites:** Windows 10/11, .NET 8 SDK, PowerShell 7 (`pwsh`), Steam + *Pathfinder: Wrath of the Righteous* with Unity Mod Manager.
2. **Environment variables** (configure for your local paths; never hardcode user paths in Git):
   - `WOTR_PATH` — WotR installation directory
   - `WOTR_DECOMPILED` — local decompiled game C# sources
   - `WOTR_BLUEPRINTS` — local JSON blueprints dump
   - `WOTR_REFS` — reference libraries / Owlcat mod template
3. **Build and run offline checks (PowerShell 7):**
   ```powershell
   dotnet build PathfinderToolkit.slnx -c Release
   dotnet src/Client/bin/Release/net8.0-windows/Client.dll test
   dotnet src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll test
   dotnet src/Story/bin/Release/net8.0-windows/PathfinderStory.dll test
   ./checks/SaveTests.ps1
   ./checks/TokenTests.ps1
   ./checks/ScenarioTests.ps1
   ./checks/McpTests.ps1
   ./checks/StoryTests.ps1
   ```
4. **Connect local MCP:** use the project [.mcp.json](.mcp.json) or run `./checks/McpConfig.ps1 install`.

### Branch Strategy

- **`master`** — clean product branch containing only source code, runtime scripts, `.mcp.json`, and user-facing documentation for developing mods with Pathfinder Toolkit.
- **`dev`** — toolkit engineering branch containing everything from `master` plus the project roadmap, task cards, verification log, AI agent instructions, and Graphify dependency maps.

### Documentation

| Document | Contents |
|---|---|
| [docs/DESIGN.md](docs/DESIGN.md) | Component boundaries and save-safety invariants |
| [docs/BRIDGE.md](docs/BRIDGE.md) | WotR UMM Bridge protocol and launch rules |
| [docs/SAVES.md](docs/SAVES.md) | Isolated test profile and `.zks` library workflow |
| [docs/TOKEN.md](docs/TOKEN.md) | Autonomous 3-phase `PathfinderToken` verification scenario |
| [docs/MCP.md](docs/MCP.md) | Local MCP server contract, guards, and client setup |
| [docs/STORY.md](docs/STORY.md) | Story condition tracer, save ranker, and recipe preflight |
| [docs/TOOLS.md](docs/TOOLS.md) | Environment setup, environment variables, and 3D checks |

---

## Русский

**Pathfinder Toolkit** — автономный контур сборки, изоляции, внутриигровой проверки и MCP-интеграции для разработки модов к *Pathfinder: Wrath of the Righteous* (с плановой поддержкой *Pathfinder: Kingmaker*).

По одному запросу ИИ-агент или разработчик собирает мод, разворачивает его во временной изолированной сессии, запускает игру через Steam без ручных кликов, проверяет логику и локализации до и после холодной перезагрузки, снимает скриншот инвентаря, откатывает временные файлы и получает чистый релизный ZIP вместе со структурированным отчётом.

### Архитектура

Схема взаимодействия компонентов приведена на [Mermaid-диаграмме выше](#architecture):
- **Уровень агента и клиента:** ИИ-агент (через локальный MCP `stdio` JSON-RPC 2.0) или разработчик через PowerShell 7 CLI.
- **Уровень оркестрации и защиты:** `PathfinderMcp` (`src/Mcp`) управляет межпроцессной блокировкой, идемпотентностью `requestKey` и запускает сценарии в отвязанном процессе; `checks/RunToken.ps1` и `src/Client` ведут 3-фазный цикл, проверку MVID/SHA256 и откат; `src/Story` разбирает условия диалогов, подбирает ближайший `.zks` до развилки и проверяет рецепты.
- **Уровень WotR / Unity:** служебный UMM-мод `PathfinderBridge` (`src/Bridge`) выполняет команды строго в главном потоке Unity, перенаправляет сохранения в одноразовый профиль `%LOCALAPPDATA%\PathfinderToolkit` и блокирует выгрузку в Steam Cloud.
- **Выходные артефакты:** чистый релизный ZIP мода (`Info.json` + DLL), скриншот `inventory.png` и отчёты `report.json` / `report.md`.

### Основные возможности

- **Управление WotR без ручных кликов ([docs/BRIDGE.md](docs/BRIDGE.md)):** UMM-мод `PathfinderBridge` (`src/Bridge`) и клиент `src/Client` поверх Named Pipe в главном потоке Unity. При обычном запуске игры мост полностью неактивен.
- **Жёсткая изоляция сохранений и Steam Cloud ([docs/SAVES.md](docs/SAVES.md)):** перенаправление чтения/записи в одноразовый тестовый профиль, блокировка облачных загрузок, сверка оригинальных сохранений и `remotecache.vdf` по SHA256 до и после прогона, запрет работы поверх уже открытой пользовательской игры.
- **Автономная 3-фазная проверка модов ([docs/TOKEN.md](docs/TOKEN.md)):** воспроизводимая сборка из снимка исходников, проверка MVID внутри работающей WotR, контроль без мода (`load + save`), выдача и сохранение, холодная перезагрузка, проверка `ruRU`/`enGB` с возвратом языка, дифференциальная проверка новых исключений, снимок инвентаря `inventory.png`, отрицательная проверка (красный тест), чистый откат и релизный ZIP.
- **Локальный MCP-сервер для ИИ-агентов ([docs/MCP.md](docs/MCP.md)):** `src/Mcp` предоставляет 6 инструментов (`pfkit_status`, `pfkit_list`, `pfkit_run`, `pfkit_wait`, `pfkit_cancel`, `pfkit_report`) поверх `stdio` JSON-RPC 2.0 (`.mcp.json`) с идемпотентностью по `requestKey`, защитой от конфликтов и конкурентных запусков (`conflict`/`busy`), проверкой владельца при отмене (`owner`), защитой границ каталога/junction и переподключением после обрыва связи по `runId`.
- **Анализатор сюжетных веток и рецептов ([docs/STORY.md](docs/STORY.md)):** `src/Story` строит карту условий от реплики компаньона до этюдов, флагов, целей и триггеров локации по `WOTR_BLUEPRINTS`, ранжирует `.zks` сохранения до необратимых развилок по семантике `WOTR_DECOMPILED` и выполняет префлайт-валидацию сюжетных рецептов (несовместимые этюды, противоречия целей, неразрешённые GUID, циклы) без изменения копий сейвов.

### Быстрый старт

1. **Требования:** Windows 10/11, .NET 8 SDK, PowerShell 7 (`pwsh`), Steam и *Pathfinder: Wrath of the Righteous* с Unity Mod Manager.
2. **Переменные окружения** (задайте локальные пути на своей машине; личные пути не коммитятся в Git):
   - `WOTR_PATH` — каталог установки WotR
   - `WOTR_DECOMPILED` — локальный декомпиль C#-кода игры
   - `WOTR_BLUEPRINTS` — локальный JSON-дамп блюпринтов
   - `WOTR_REFS` — справочные сборки и шаблон модов Owlcat
3. **Сборка и оффлайн-проверки (PowerShell 7):**
   ```powershell
   dotnet build PathfinderToolkit.slnx -c Release
   dotnet src/Client/bin/Release/net8.0-windows/Client.dll test
   dotnet src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll test
   dotnet src/Story/bin/Release/net8.0-windows/PathfinderStory.dll test
   ./checks/SaveTests.ps1
   ./checks/TokenTests.ps1
   ./checks/ScenarioTests.ps1
   ./checks/McpTests.ps1
   ./checks/StoryTests.ps1
   ```
4. **Подключение локального MCP:** используйте проектный [.mcp.json](.mcp.json) или выполните `./checks/McpConfig.ps1 install`.

### Структура веток

- **`master`** — чистая ветка готового продукта для пользователей и авторов модов (только исходный код, рабочие скрипты, `.mcp.json` и пользовательская документация).
- **`dev`** — ветка разработки самого инструмента (включает все файлы `master` плюс дорожную карту, карточки задач, журнал проверок, инструкции ИИ-агента и граф зависимостей Graphify).

### Документация

| Документ | Содержание |
|---|---|
| [docs/DESIGN.md](docs/DESIGN.md) | Архитектурные границы и защита пользовательских прохождений |
| [docs/BRIDGE.md](docs/BRIDGE.md) | Протокол UMM-моста WotR и правила запуска |
| [docs/SAVES.md](docs/SAVES.md) | Изолированный тестовый профиль и библиотека `.zks` |
| [docs/TOKEN.md](docs/TOKEN.md) | Автономный 3-фазный сценарий проверки `PathfinderToken` |
| [docs/MCP.md](docs/MCP.md) | Контракт локального MCP-сервера, защиты и подключение |
| [docs/STORY.md](docs/STORY.md) | Трассировщик сюжетных веток, ранжирование сейвов и префлайт рецептов |
| [docs/TOOLS.md](docs/TOOLS.md) | Окружение, переменные среды и проверки 3D-пайплайна |

---

## Development & Tracking (`dev` branch)

**Current progress:** Stages 00–04 completed, Stage 05 at 3/6 (29 / 41 tasks done). Next step: [05.2.1 · Выбор ответа с последствиями](tasks/05.2.1.md).

| Tracking & AI Dev Files | Purpose |
|---|---|
| [ROADMAP.md](ROADMAP.md) | Stage order, dependencies, and acceptance criteria |
| [tasks/README.md](tasks/README.md) | Live status table for all 41 task cards |
| [docs/LOG.md](docs/LOG.md) | Verification log with run evidence and limitations |
| [graphify-out/GRAPH_REPORT.md](graphify-out/GRAPH_REPORT.md) | Project knowledge graph ([graph.html](graphify-out/graph.html), [DEPENDENCIES.md](graphify-out/DEPENDENCIES.md)) |
| [AGENTS.md](AGENTS.md) / [CLAUDE.md](CLAUDE.md) | Agent operating rules and persistent project memory |

Check progress and rebuild the dependency graph in PowerShell 7:
```powershell
./checks/Progress.ps1
./checks/Graph.ps1
```

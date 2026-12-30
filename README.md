<a name="top"></a>
<h1 align="center">Pathfinder Toolkit</h1>

<p align="center">
  <a href="media/gameplay/watchroom.png"><img src="media/gameplay/watchroom.png" width="590" alt="Mira’s Watchroom · Караульная Миры"></a><br>
  <b>Mira’s Watchroom · Караульная Миры</b><br>
  <i>A custom quest area in Wrath of the Righteous · Собственная квестовая локация в игре</i>
</p>

<p align="center">
  <b>Modding, game data research and automated testing</b><br>
  <b>Моддинг, исследование игровых данных и автоматизация тестирования</b><br>
  <i>Wrath of the Righteous · Kingmaker</i>
</p>

<p align="center">
  <a href="https://github.com/NikitaLozinsky/PathfinderToolkit/actions/workflows/offline.yml"><img src="https://github.com/NikitaLozinsky/PathfinderToolkit/actions/workflows/offline.yml/badge.svg?branch=master" alt="Offline checks"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-3F826B?style=flat-square" alt="MIT"></a>
  <a href="https://github.com/NikitaLozinsky/PathfinderToolkit/releases/tag/v0.15.0"><img src="https://img.shields.io/badge/Release-v0.15.0-C69A54?style=flat-square" alt="Release v0.15.0"></a>
  <a href="https://github.com/NikitaLozinsky/PathfinderToolkit/stargazers"><img src="https://img.shields.io/github/stars/NikitaLozinsky/PathfinderToolkit?style=flat-square&color=C69A54" alt="GitHub stars"></a>
  <a href="https://github.com/NikitaLozinsky/PathfinderToolkit/issues"><img src="https://img.shields.io/github/issues/NikitaLozinsky/PathfinderToolkit?style=flat-square" alt="GitHub issues"></a>
  <a href="https://github.com/NikitaLozinsky/PathfinderToolkit/tree/dev"><img src="https://img.shields.io/badge/Development-dev-3F826B?style=flat-square" alt="Development branch"></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Windows-0078D4?style=flat-square&logo=windows&logoColor=white" alt="Windows">
  <img src="https://img.shields.io/badge/C%23%20%2F%20.NET-512BD4?style=flat-square&logo=dotnet&logoColor=white" alt="C# and .NET">
  <img src="https://img.shields.io/badge/PowerShell-5391FE?style=flat-square&logo=powershell&logoColor=white" alt="PowerShell">
  <img src="https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Node.js-339933?style=flat-square&logo=nodedotjs&logoColor=white" alt="Node.js">
  <img src="https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white" alt="SQLite">
  <img src="https://img.shields.io/badge/Unity-222222?style=flat-square&logo=unity&logoColor=white" alt="Unity">
  <img src="https://img.shields.io/badge/Blender-E87D0D?style=flat-square&logo=blender&logoColor=white" alt="Blender">
  <img src="https://img.shields.io/badge/MCP-6750A4?style=flat-square" alt="Model Context Protocol">
  <img src="https://img.shields.io/badge/UMM%20%2F%20Harmony-704827?style=flat-square" alt="Unity Mod Manager and Harmony">
</p>

<p align="center">
  <a href="#english"><b>English</b></a> ·
  <a href="#русский"><b>Русский</b></a> ·
  <a href="https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/ROADMAP.md">Roadmap / План</a> ·
  <a href="#architecture">Architecture</a> ·
  <a href="#архитектура">Архитектура</a> ·
  <a href="https://github.com/NikitaLozinsky/PathfinderToolkit/tree/dev">Development / Разработка</a>
</p>

---

## English

> To our knowledge, Pathfinder Toolkit is the first publicly available, open-source toolkit for Pathfinder: Wrath of the Righteous that combines custom story companions, personal quests, romance, campaign integration, playable custom areas and automated in-game testing in a single authoring workflow.

**Pathfinder Toolkit** is a set of tools for mod developers, players and AI agents working with Owlcat's games. It combines local game-data search, save and story-condition analysis, visual tools and repeatable checks inside the running game.

The toolkit is designed for Windows and your own legally installed games. All game data is processed locally.

**[Download for Windows x64](https://github.com/NikitaLozinsky/PathfinderToolkit/releases/download/v0.15.0/PathfinderToolkit-0.15.0-win-x64.zip)** · [SHA-256](https://github.com/NikitaLozinsky/PathfinderToolkit/releases/download/v0.15.0/PathfinderToolkit-0.15.0-win-x64.zip.sha256) · [Quick start](#quick-start) · [Source checks](GUIDE.md)

### Mira and the locked gate

Mira needs a lens for her beacon. You can give her your spare glass or lead the party into **Mira’s Watchroom**, a new area built for her quest in Wrath of the Righteous.

The gate blocks the party’s path. Pull the lever by the lamp, cross the threshold and meet Eve on the other side. You can save inside the room, restart the game and return to the campaign.

| Before pulling the lever | All three party members through the gate |
| :--- | :--- |
| ![Before pulling the lever](media/gameplay/gate.png) | ![All three party members through the gate](media/gameplay/crossing.png) |

<details>
<summary>Explore the map and open the chest</summary>

| In-game map | Inside the chest |
| :--- | :--- |
| ![In-game map](media/gameplay/map.png) | ![Inside the chest](media/gameplay/chest.png) |

</details>

**Mira joins the campaign.** She speaks up in a conversation with Seelah, trades lines with Nenio during rest and reacts on the road. Your choices can lead to friendship, romance or a falling-out.

| Mira in the caves | Seelah responds |
| :--- | :--- |
| ![Mira in the caves](media/gameplay/meeting.png) | ![Seelah responds](media/gameplay/seelah.png) |

<details>
<summary>Ending spoiler · one of Mira’s fates</summary>

In this ending, Mira keeps the beacon open for travellers. Her page appears in the game’s ending book. Turn the page to continue to Seelah’s story.

![Mira’s ending](media/gameplay/epilogue.png)

</details>

*Captured in WotR with Russian dialogue. Click any screenshot for the full view.*

[Room layout](recipes/lantern/rooms/watch.json) · [Quest and reactions](recipes/lantern/story.json)

### Create a WotR companion

Open `Pathfinder Companion Studio.pyw` and choose **New project** for a new character. To explore a working mod, open [Mira’s manifest](recipes/lantern/LanternWarden.companion.json). The file list keeps dialogue, story, art and stable blueprint IDs together. **RU / EN** changes the interface language independently of the character’s lines.

![Mira’s project in Companion Studio](media/en/studio.png)

1. See [Taren](recipes/courier/RainCourier.companion.json) for a first meeting on the road, recruitment and a rendezvous marked on the world map. Give your own project a unique ID and keep it across updates.
2. Follow [Mira’s story](recipes/lantern/story.json) for camp banter, travel reactions, romance and endings. Her [watch room](recipes/lantern/rooms/watch.json) connects a quest to interactive objects and custom models.
3. Validate the project, try the dialogue routes, then build the UMM archive. Players need WotR and Unity Mod Manager. The finished companion runs without Toolkit or Bridge.

[Authoring guide](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/COMPANION_GUIDE.md) · [In-game checks and limits](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/COMPANION_ACCEPTANCE.md) · [Combat tests](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/COMBAT.md)

<details>
<summary>Project wizard, dialogue routes and dependencies</summary>

![Open or create a project](media/en/welcome.png)

![Check reachable dialogue nodes](media/en/routes.png)

![WotR references and requirements](media/en/requirements.png)

</details>

### Roadmap

**28 stages · 206 of 219 tasks complete** · [Full roadmap](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/ROADMAP.md) · [Tasks and dependencies](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/README.md)

| Track | Progress | Outcome |
|---|---:|---|
| Existing tools | 60/60 | Bridge, saves, companion guide and automation |
| **Toolkit core** | **7/7** | Blueprint search, GUID registry, party and area snapshots |
| **3D Model Lab (Stage 16)** | **4/4** | Prefab & attachment hierarchy, sword-in-hand & motion pose captures, and automated pixel-diff HTML comparison reports (`BladeCompare.py`) |
| Optional work | 135/148 | [WotR controls](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/MCP.md), scene snapshots (`pfkit_snapshot`), **Story Atlas complete (11/11)**, **Stage 13 Mod Quality complete (10/10)**, **Class Lab (26/35)** (MCP class context & comparison, interactive class progression & archetype diff in browser, build planner, `curve`/`dip`, Markdown export), **Unity resource index** (`resources.py`), **romance diagnostics** (WotR & KM), **Dialog Editor** (`Pathfinder Dialog Editor.pyw`), [WotR combat tests](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/COMBAT.md) (7/7) and v2 external mod recipes. |

**WotR companions.** Stage [18](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/stages/18-companions.md) is complete. The [world map story](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/stages/19-narrative.md) lets the party meet Taren on the road, recruit him now or later, and follow a quest marker. At the ambush, help the scout or ride past. The outcome changes the journal and the reward, and the party can resume its journey from the same spot. Next up are [elevation changes in custom areas](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/stages/21-areas.md). The Sentry has a personal quest, dialogue and rest reactions, friendship, romance and three epilogue outcomes. The slides were tested on a chapter six copy with prepared story states.

A WotR party [entered a custom room](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/ASSETS.md), reloaded a save inside and returned. [Scenery placement](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/17.1.1.md) passed the restart and removal checks. The [placement editor](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/ASSETS.md) previews and exports poses in one session. [Interactive chests](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/17.2.1.md) and [readable objects](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/17.2.2.md) are part of Mira’s quest.

To test a branch, [find a save before the decision and read the event log](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/STORY.md). Check [session diagnostics](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/MCP.md) before retrying a timed-out action. The WotR lab fixture uses its own copies and records synthetic changes.

[Cross-game comparison](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/DISCOVERY.md) is available. Verification of [romance recovery](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/12.2.7.md) is on hold. Other open milestones include [mythic synergies](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/23.4.5.md), [choosing a class or archetype](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/23.7.2.md) or [branch reachability](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/20.2.1.md).

### Features

| Area | Available functionality |
| --- | --- |
| WotR automation | Declarative v1 read-only recipes and v2 external mod recipes (`inspect_unit`, `inspect_ui`, `act`, `ui_act`, `mod_toggle`, `screenshot`, `save_and_reload`, `logcheck.py`). Preflight validation, step-by-step reports, cancellation and restoration. |
| Mod verification | Static UMM package checks (`modcheck.py`, including Harmony/`AccessTools`/`Traverse` target checks), Harmony and Owlcat patch overlap maps (`patch_map.py`), game update impact reports (`update_impact.py`), runtime blueprint diff (`blueprint_diff.py`), and live isolated profiles (`PathfinderToken`, `KitsunePortrait`, `AbilityPanelResize`). |
| Local MCP | 59 tools across search, blueprints, Story Atlas (`pfkit_story` with `.zks` evaluation and conflict checks), scene snapshots (`pfkit_snapshot`), live WotR control, recipe preview/execution, status, wait, cancellation and reporting. CLI and MCP share the same runner; reusing `requestKey` returns the existing run. |
| Game-data search | Search localization, blueprints, C# and DLL signatures, story relationships, project GUID links and mod indexes for both games. Sources and versions are kept separate for each game. |
| Companion guide | Local HTML and JSON, quests, dialogues, dialogue conditions, story branches, 16 romance routes and additional encounters. |
| Save analysis | Read `.zks` archives, compare two copies, rank story checkpoints (`checkpoints.py`) and display known romance states and conditions. Missing evidence is explicitly marked. |
| Story Atlas (Stage 25, 11/11) | Unified WotR & KM SQLite graph (`story_atlas.py`) of dialogs, quests, etudes, flags, full boolean condition trees, actions, and entry points; compact CLI/MCP `pfkit_story` with 3-valued `.zks` evaluation & `check_conflicts`; offline local web Atlas (`Pathfinder Story Atlas.pyw`) with act catalog, RU/EN search, quest macro-maps, interactive dialog branch canvas, AST/Impact/JSON inspector, RPG reactivity explorer, mod hooks and 2-save `.zks` diff overlays. |
| Class Lab & Progressions | Separate WotR & KM class/archetype registries (`class_registry.py`, keeping duplicate names distinct by GUID), 6-kind evidence/provenance/conflict/staleness model (`class_evidence.py`), and character progression analyzer (`progressions.py`) with level-by-level archetype diffs, `Prerequisites` (`allOf`/`anyOf`), reverse feature lookup (`guaranteed` vs `optional_selection`), and explicit WotR-only mythic path reporting. |
| WotR story & dialogs | [Visual editor](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/DIALOG_AUTHORING.md) with RU/EN previews, undo and transition validation (`Pathfinder Dialog Editor.pyw`). Find dialogue conditions, select a suitable save copy, compare branch outcomes and compile declarative JSON dialogs (`dialog_builder.py`) into C# and transition manifests on MSBuild. |
| Kingmaker | The Bridge adapter supports a verified prologue objective and cold reload. [MCP sessions](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/MCP.md) can load late saves, inspect an open dialogue and select answers. Persisting these choices is pending. |
| WotR assets | Generate a model, texture and icon in Blender, build an OMM package in Unity, and check materials and the model in the game. |

### Local blueprint browser

Find a blueprint by its internal name, translated text or GUID in Wrath of the Righteous or Kingmaker. The browser, CLI and MCP read the same local index. You can explore both games with Steam closed.

1. [Build the index for your game](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/BLUEPRINTS.md#локальный-индекс) with Python 3.13 on Windows.
2. Double-click `Pathfinder Blueprints.pyw` in File Explorer. Select **RU** or **EN**. The viewer is read-only.
3. Press `/` to search, filter by type and use `F3` or `Shift + F3` to move between highlighted matches.

![Blueprint browser and search filters](media/en/blueprints.png)

<details>
<summary>Follow a reference back to the field that applies a buff</summary>

Open <code>BlindVictimBuff</code> and select <strong>Incoming</strong>. Select <code>BlindVictim</code> to expand the ability’s action tree at <code>m_Buff</code>. Use Alt + ← or → to navigate the history.

![Search for BlindVictim](media/en/search.png)

![BlindVictim action tree](media/en/field.png)

![Arcane Strike references](media/en/references.png)

</details>

<details>
<summary>Class Lab · compare a fighter with an archetype</summary>

![Fighter progression by level](media/en/class.png)

![Features gained and lost](media/en/archetype.png)

</details>

Blueprints, Story Atlas, Companion Studio and Dialog Editor open in dark mode. They share a language preference. The browser viewers offer a light theme for the current session and remember the accent colour. Close the tab to stop the local server.

### Story Atlas (WotR & Kingmaker)

A unified story, quest, dialogue and flag dependency atlas for both modding and AI-assisted roleplay authoring — working completely offline with no external CDN and without launching the games.

![Story Atlas chapter overview](media/en/atlas.png)

<details>
<summary>Interactive dialog branch graph, mod injection hooks and AST / Impact / .zks inspector</summary>

Open any dialog to explore its full branching DAG with loop indicators, minimap, linear script mode, RPG reactivity highlights, mod injection hooks (`HOOK · medium`), 3-tab inspector (**Node & Conditions AST**, **Consequences / Impact**, **Raw JSON**) and in-memory 2-save `.zks` diff overlays.

![Quest map](media/en/quest.png)

![Dialogue graph](media/en/dialog.png)

![Dialogue node inspector](media/en/inspector.png)

![Reactivity by condition](media/en/reactivity.png)

![Compare saves on the graph](media/en/save.png)

![Changes between two saves](media/en/changes.png)

</details>

- **For people (`Pathfinder Story Atlas.pyw`)**: double-click in Explorer (or run `py -3.13 -B src/Metadata/story_viewer.py`) to browse chapters, companion/DLC quests, book events and dialogues in **RU** or **EN**, search phrases or GUIDs, adjust tile density (`Compact` / `Standard` / `Large`) and zoom (`Fit` / `45%–180%`), explore 4-column quest macro-maps and interactive dialog DAGs with AST/Impact/JSON inspection, RPG reactivity overview, mod injection hook hints and drag-and-drop 2-save `.zks` diff overlays.
- **For AI agents (`pfkit_story` & CLI)**: token-efficient traversal with short aliases (`D1`/`C1`/`A1`), `skeleton` / `standard` / `full` detail modes, cursor pagination, `impact` / `reactivity` / `hooks` analytical views, read-only 3-valued `.zks` condition evaluation (`available` / `seen` / `blocked` / `unselectable` / `unknown`), and `check_conflicts` for `m_ConflictingGroups`. See the [Story Atlas specification](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/STORY_ATLAS.md).

### Check a WotR mod through MCP

Run `pfkit_run` with `scenario="modcheck"` and a verified manual save copy. The [PathfinderToken test profile](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/MODCHECK.md) checks the package, compares the loaded module with the build, grants the item twice and verifies that exactly one survives a cold reload. For arbitrary external UMM mods, use declarative **v2 recipes** (`recipes/v2/`, `scenario="recipe"`, `version=2`) combining `modcheck.py`, MVID verification, unit/UI inspection, ability or UI actions, screenshots, `save_and_reload` and `logcheck.py`. To detect patch collisions across an installed mod profile without launching the game, run [patch_map.py](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/PATCH_MAP.md), and after a game update compare snapshots with `update_impact.py` to pinpoint broken overloads, removed blueprints and prioritized mod re-checks without mutating your profile. Inspect `pfkit_report` for the failing step, log differences and cleanup status. Kingmaker supports offline package checks, patch overlap maps, update impact reports and log analysis.

### Controlling WotR through MCP

**49 control tools** (part of 59 MCP tools total, alongside read-only `pfkit_snapshot` and `pfkit_story`) let an agent drive and inspect an isolated WotR session. The MCP server sends requests through a local named pipe to PathfinderBridge, a Unity Mod Manager mod. Bridge calls the game’s own controllers on Unity’s main thread and returns structured JSON. Routine actions need no screen recognition, mouse or keyboard input.

For the Windows ZIP, set your MCP client's command to the full path of `pfkit.exe` with the single argument `mcp`. The prebuilt server uses stdio. Live scenarios require the matching game, UMM, PowerShell and an isolated test profile.

| Goal | Tools |
| --- | --- |
| Check the game state, list units and closed doors, or cancel the current action | `pfkit_control` |
| Capture and compare read-only party and area snapshots | `pfkit_snapshot` |
| Frame a character and restore the original view | `camera_focus`, `camera_rotate`, `camera_zoom`, `camera_reset` |
| Capture a single PNG or a series from up to 12 angles | `screenshot`, `screenshot_turntable` |
| Walk to a point or character and start a conversation | `move_to`, `move_to_unit`, `interact` |
| List exits, travel between areas and resume a confirmed loading pause | `area_exits`, `area_enter`, `area_return`, `resume_after_transition` |
| Confirm a dialog transition and trace party movement and check the local map | `area_confirm`, `party_move`, `area_map` |
| Prepare a map point, switch between the party and an army, travel and enter an area in lab mode | `world_prepare`, `world_routes`, `world_army`, `world_travel`, `world_enter` |
| Inspect journal, relationship flags, choices, banters and party membership | `story_facts` |
| Observe and advance a live story or book page, including the WotR epilogue | `story_view`, `story_select` |
| Prepare the last campaign scene on a chapter-six lab copy | `finale_prepare` |
| Inspect a dynamic object, interact and collect from its loot window | `object_state`, `object_use`, `object_loot` |
| Move one companion to reserve on a full lab party | `reserve_slot` |
| Use an active companion's Talk action in lab mode | `companion_talk` |
| Prepare a camp, rest or cancel before sleep | `camp`, `rest`, `cancel_camp` |
| Check available answers, choose one and confirm the next cue | `dialog_state`, `dialog_select`, `dialog_close`, `dialog_open` (lab) |
| Toggle an activatable ability with buff confirmation | `ability_toggle` |
| Test a one-feature level-up for an eligible companion in lab mode | `companion_level` |
| Render an isolated humanoid and equipment standing or moving | `model_preview`, `model_walk` |
| Inspect HUD/UI hierarchy and run safe UI actions (also while paused or in combat) | `ui_probe`, `ui_act` |
| Toggle an external UMM mod at runtime without editing `Params.xml` | `mod_toggle` |

After the [build](#quick-start), close WotR and use the SHA-256 ID of an imported manual save. Run this command in a separate PowerShell terminal.

```powershell
./checks/SaveCycle.ps1 -SaveId $saveId -ReadOnly -Drive route
```

Pass the printed `session` and `area` to MCP. Give each action a new `actionId` and reuse it when polling or reconnecting. After a confirmed transition, use the returned `area` for new requests. A single `move_to` or `move_to_unit` command covers up to 40 metres. A closed door on the direct approach can block the request. See the [control guide](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/MCP.md) for arguments, cancellation and shutdown.

**Verified in WotR 2.7.0x.** Two save copies reached different dialogue outcomes with Arueshalae. Reconnecting after a choice did not repeat it. The party also travelled between two floors of Drezen Citadel and back, cancelled a camp and completed nine hours of rest. Global map travel is outside this workflow. For a loading pause attributed to `TeleportParty`, use `resume_after_transition` with the transition ID. Leave any other pause untouched.

The [Sentry prototype](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/TEST_COMPANION.md) is a separate test mod. Earlier live sessions verified camera restoration, movement cancellation, conversations and blocked destinations. The recruitment tests also covered refusal and a full party. After a restart, the Sentry kept his equipment in the party or reserve.

### Independent companion workshop (Stage 18 · 7/7)

Two generated and authored companions were tested together in an isolated WotR profile. The [project manifest](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/recipes/scout.companion.json) supports a standalone UMM build with `--standalone`. Loading at the main menu was verified without Bridge. Recruitment in this mode still needs a live check.

```mermaid
flowchart LR
    S["companion.spec.json"] --> GEN["companion_scaffold.py<br/>GUID & collision checks"]
    GEN --> G["generated/<br/>CompanionSpec.g.cs · .csproj · Info.json"]
    GEN --> A["authored/ & dialogs/<br/>CustomHooks.cs · recruitment.dialog.json"]
    A --> ED["Pathfinder Dialog Editor.pyw<br/>visual graph & RU/EN editor"]
    G --> B["MSBuild Release<br/>ValidateBlueprintIds + BuildDialogs"]
    A --> B
    B --> LIVE["Isolated WotR verification<br/>Join · Roster · LevelUp · Equip · Resurrect · Dual"]
    classDef spec fill:#23434c,stroke:#73b1c4,color:#fff
    classDef code fill:#275343,stroke:#84bf9e,color:#fff
    classDef live fill:#704827,stroke:#deb175,color:#fff
    class S,GEN spec
    class G,A,ED,B code
    class LIVE live
```

| Capability | Tool / Script | What it does |
| --- | --- | --- |
| **Scaffold a new companion** | `src/Metadata/companion_scaffold.py` | Generates a deterministic UMM project from a JSON spec (`recipes/companion-scout.spec.json`), validates vanilla GUIDs against `WOTR.sqlite`, blocks GUID collisions, and preserves authored hooks (`authored/CustomHooks.cs`) & manual dialog edits on regeneration. |
| **Visual dialog editor** | `Pathfinder Dialog Editor.pyw` | Edits `recruitment.dialog.json` with a live node graph, loop detection, RU/EN previews, undo history and pre-save validation through `dialog_builder.py`. |
| **Recruitment & reserve** | `checks/TestCompanion.ps1 -Choice Join/Decline/Full`, `-RosterCycle` | Tests hiring, refusal, full-party overflow into reserve, `InParty ↔ Remote ↔ InPartyDetached → ExCompanion`, camp talk and cold reload on the reference companion (**Sentry / Дозорная**, `Female`, `PlayerFemaleHalfElfWarrior_Portrait`). |
| **Progression, gear & survival** | `checks/TestCompanion.ps1 -ProgressionCycle` | Runs native `LevelUpController` (1→2 Fighter + `CleaveFeature` + skills), swaps weapon/armor via `ItemSlot.InsertItem`, verifies death (`GameHelper.KillUnit`) and allowed/blocked resurrection (`AbilityTargetIsDeadCompanion`: `blocked_alive`, `blocked_petrified`, `ResurrectAndFullRestore`) plus cold reload with `unitCount=1`. |
| **Two companions in one game** | `checks/DualCompanion.ps1` | Loads both `PathfinderTestCompanion` (**Дозорная**) and generated `PathfinderScoutCompanion` (**Разведчик**), recruits both, moves only one to reserve (`Sentry=reserve, Scout=party`) and verifies independent states after cold reload. |
| **Save migration (v0.1.0 → v0.2.0)** | `checks/CompanionMigration.ps1` | Verifies safe blueprint upgrades, stub preservation for retired dialog nodes and zero broken `.zks` loads. |

![Mira’s dialogue and translation fields](media/en/editor.png)

### Visual build comparison & 3D Model Lab (Stage 16 · 4/4)

Compare two visual builds of a weapon or character mod in WotR across synchronized animation phases (idle, 3-stage attack swings, sheathed on belt) with deterministic camera framing, SHA-256 input manifests and per-pixel RGB difference masks (`checks/BladeCompare.py`, `src/Bridge/BladePoses.cs`).

From left to right, the reference build, the modified texture and the highlighted differences.

![Idle](media/idle.png)

![Attack](media/attack.png)

### Companion chronicle

![Companion chronicles](media/en/catalog.png)

<details>
<summary>Dossiers on desktop and mobile</summary>

![Story dialogue index](media/en/dossier.png)

![Sentry’s romance guide](media/en/sentry.png)

| ![Catalog](media/en/mobile-catalog.png) | ![Dossier](media/en/mobile-dossier.png) | ![Sentry](media/en/mobile-sentry.png) |
| --- | --- | --- |

</details>

The guide is generated from local game sources. You can open a companion's dossier, follow story relationships, or load one or two save archives. Conditions are evaluated against the available evidence. The absence of a record does not prove that a player missed a specific dialogue response. Late Kingmaker saves support [read-only loading through Bridge](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/KINGMAKER.md). Use [MCP](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/MCP.md) to run a read-only Kingmaker session, reconnect or cancel. Use km_dialog_state and km_dialog_select in an open dialogue. The [Kingmaker story runner](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/KINGMAKER.md) saves and reloads the two outcomes of Kanerah’s walk.

### From asset creation to in-game verification

| Model and material | Icon verification |
| :---: | :---: |
| ![Token render](media/explorer-token.png) | ![Icon against two backgrounds at different sizes](media/token-icon-preview.png) |

Explorer's Token is the project's own test item. It exercises the entire workflow from building a mod to saving the item and reloading it. The illustrations show the prepared assets, and the guide screenshot shows the interface. The portraits in the screenshot belong to the respective Owlcat Games titles.

### Architecture

The two main workflows share a client interface. One explores data without launching the game. The other manages an isolated game session.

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

### Automated test lifecycle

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

A v1 recipe reads the WotR game state and compares it against predefined expectations. Separate Token and story-test scenarios allow strictly limited game actions on a copy. Completion and cleanup checks are recorded independently.

### Quick start

#### Windows ZIP

1. [Download the Windows x64 ZIP](https://github.com/NikitaLozinsky/PathfinderToolkit/releases/download/v0.15.0/PathfinderToolkit-0.15.0-win-x64.zip). Extract the entire folder outside the game to a short writable path. Run **Pathfinder Toolkit.exe**. The GUI, CLI, embedded Python, Tcl/Tk, .NET runtime and prebuilt Bridges travel together.
2. Open Companion Studio and load `recipes/courier/RainCourier.companion.json`. Choose **New** for an independent companion. Keep your own projects outside the installation folder.
3. Select the WotR folder containing `Wrath.exe` and `blueprints.zip`, then choose **Prepare both indexes from the WotR folder**. For Kingmaker, supply your own JSON dump. Game files stay local.
4. For WotR mod builds, install Unity Mod Manager for the game, .NET SDK 10, .NET Framework 4.8 reference assemblies and PowerShell 7.5+. Only the finished companion ZIP goes into UMM. See `START.html` for CLI examples and updates.

<img src="media/en/launcher.png" width="545" alt="Pathfinder Toolkit on Windows, English launcher with editors and index preparation">

#### Building from source

- Windows, PowerShell 7.5+, .NET SDK 10 (the .slnx file), .NET 8 runtime and .NET Framework 4.8 reference assemblies.
- Steam, Unity Mod Manager and the target game installed for live checks.
- Set the environment variables `WOTR_PATH` and `KM_PATH` for a full build. To target one game, build Client and the corresponding Bridge project separately.
- Searching the full set of game data requires local dumps, decompiled sources and SQLite indexes. The workflow uses Python 3.13 and local exporters, and comparing saves requires Node.js 24. See the [source map](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/INDEXES.md).
- The companion asset pipeline uses Blender and Unity 2020.3.48f1. The separate Owlcat Modification Template workflow uses Unity 2019.4.26f1.

```powershell
dotnet build PathfinderToolkit.slnx -c Release
dotnet src/Client/bin/Release/net8.0-windows/Client.dll test
dotnet src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll test
```

The SDK 10 toolchain builds the .slnx solution. Client and MCP target net8.0-windows and run on .NET 8. WotR 2.7.0x uses Unity 2020.3.48f1, but the template’s ProjectSetup failed in that editor. Unity 2019.4.26f1 built the asset and WotR loaded it with the Owlcat/Lit shader.

#### 1. Search and companion guide

After preparing the local indexes, run the following commands.

```powershell
$client = 'src/Client/bin/Release/net8.0-windows/Client.dll'
dotnet $client search WOTR RuleAttackRoll --text
dotnet $client search KM 'Amiri'
dotnet $client search WOTR Fireball --source effects
dotnet $client search KM HoldPerson --source effects
py -3.13 -B src/Metadata/mechanics.py spellbook WOTR WizardClass --level 3
py -3.13 -B src/Metadata/class_lab.py dossier WOTR MagusClass
py -3.13 -B src/Metadata/class_lab.py dossier KM FighterClass
py -3.13 -B src/Metadata/class_lab.py find WOTR counterattack
py -3.13 -B src/Metadata/class_lab.py find KM resource-spend
py -3.13 -B src/Metadata/mechanics.py spellbook KM MagusClass --archetype EldritchScionArchetype
dotnet $client companion WOTR --all
dotnet $client companion KM --all
```

Open `artifacts/companions/index.html`. Portraits can be extracted locally from the installed games using the helper command in the [guide](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/COMPANIONS.md). Index updates are performed separately.

#### 2. Local MCP

```powershell
$dll = 'src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll'
dotnet $dll --repo . cli pfkit_status '{}'
dotnet $dll --repo . cli pfkit_list '{}'
dotnet $dll --repo .
```

The final command starts the stdio server. The project configuration is in `.mcp.json`. To verify recipes, first import a manual WotR save copy, then add the JSON files from `recipes/examples/` to `artifacts/recipes/catalog/`. The [recipe guide](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/RECIPES.md) provides detailed preview and execution commands.

#### 3. Full live Token test

Close the game, leave Steam running and provide the path to a manual WotR save without the test item. The scenario launches the game three separate times, creates a new slot in an isolated profile and verifies it after loading.

```powershell
. ./checks/Saves.ps1
$copy = Import-TestCopy (Read-Host 'Full path to a manual WotR .zks')
./checks/RunToken.ps1 -SaveId $copy.id
```

Reports and the package are in `artifacts/scenario/`. If a run fails, check the status using `./checks/Bridge.ps1 status`, wait for any pending write to finish and execute `./checks/Bridge.ps1 restore` after closing the test game. For Kingmaker, append `-Adapter Kingmaker`.

### Verification

[Offline checks](.github/workflows/offline.yml) build Metadata, Client and MCP in Release, test the SQLite index, DLL analysis and dialog tools, run both .NET self-tests and validate recipe examples and requests against JSON schemas. Live tests require a separate Windows game installation.

| Area | Status |
| --- | --- |
| WotR 2.7.0x | Live acceptance of v1 and v2 recipes through CLI and MCP, intentional assertion failures, reconnect, cancellation, Token, scene snapshots and cold reload. |
| External mods (Stage 24) | Live acceptance and negative controls for `KitsunePortrait` (shape/portrait/icon toggle + cold reload) and `AbilityPanelResize` (HUD inspection, UI drag/actionbar checks + runtime `mod_toggle`) with `cleanup=true`. |
| Kingmaker 2.1.7b | In-game prologue test with a dedicated adapter. v1/v2 recipes target WotR. |
| WotR companion projects | Mira and Taren together, clean UMM launch, updates and reloads. See the [test matrix](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/COMPANION_ACCEPTANCE.md) for prepared states and limits. |
| Combat and classes | [Combat recipes](recipes/combat) check targeting, damage and character profiles on isolated saves. |
| Stage 08 (v0.8.0) | Seven successful acceptance cases, including the expected refusal and cancellation, across nine separate game processes. |
| Isolation | Verification of original saves, the cloud manifest and protected files. Temporary test mods were removed on completion. |

[Static mod checks](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/MODCHECK.md) check unpacked UMM packages for GUID collisions, missing references, translations, API signatures, Harmony/`AccessTools`/`Traverse` targets and dependency versions. [Patch overlap maps](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/PATCH_MAP.md) analyze Harmony and Owlcat `.patch`/`.jbp` conflicts across installed profiles without loading game DLLs. Incomplete data is flagged for review. Blueprint formats, runtime blueprint diffs (`blueprint_diff.py`) and the stable blueprint identifier registry have been verified. Local SQLite snapshots are available for both games. The CLI and MCP tool `pfkit_blueprints` support blueprint search, project links and reference traversal in both directions. **Toolkit core complete (7/7).** The WotR Bridge captures units, party state and HUD/UI layouts, while `pfkit_snapshot` compares scenes before and after actions. The [companion prototype](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/18.2.1.md) passed [reserve and permanent departure tests](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/18.2.2.md), recruitment, refusal, full-party, [v0.2.0 save migration](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/COMPANION_BASELINE.md) and [declarative dialog authoring](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/DIALOG_AUTHORING.md) checks. Stage 18 is complete (7/7), including [progression/survival](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/18.2.3.md) and the [companion scaffold generator](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/18.3.1.md). Other extensions are optional. Results depend on the game version and installed mod set. Back up your saves. Other mods may update their own caches, settings and logs during play.

### Documentation and branches

[MIT](LICENSE) · NikitaLozinsky · Development assistance by Astra 6.3.

| Guide | Contents |
| --- | --- |
| [Recipes](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/RECIPES.md) · [Mod checks](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/MODCHECK.md) · [Patch map](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/PATCH_MAP.md) | JSON recipes v1/v2, static UMM checks and Harmony/Owlcat overlap maps |
| [MCP](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/MCP.md) | 59 agent tools, schema, Story Atlas (`pfkit_story`), snapshots, UI/HUD controls, reconnect and cancellation |
| [Blueprints](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/BLUEPRINTS.md) · [Story Atlas](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/STORY_ATLAS.md) · [Class Lab](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/CLASS_LAB.md) · [Discovery](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/DISCOVERY.md) · [Indexes](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/INDEXES.md) | Blueprint browser, Story Atlas, Class Lab & Progressions (WotR/KM), local search and SQLite snapshots |
| [Companions](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/COMPANIONS.md) · [Dialog authoring](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/DIALOG_AUTHORING.md) | Dossiers, romance, save comparison and declarative JSON dialogs |
| [Saves](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/SAVES.md) · [Story](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/STORY.md) | Isolated profiles, story conditions and checkpoint ranking |
| [Token](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/TOKEN.md) · [Assets](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/ASSETS.md) · [Kingmaker](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/KINGMAKER.md) | Game-specific workflows |

- **master** — runnable source code, build configuration, operational scripts, recipe examples, and illustrated README.
- **dev** — full development tree, including tests, [task cards](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/README.md), [task dependency graph](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/graph/DEPENDENCIES.md), [roadmap](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/ROADMAP.md), [verification log](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/LOG.md) and [architecture graph](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/graphify-out/GRAPH_REPORT.md).

Local artifacts, generated game-data indices, dumps and saves are excluded from Git.

[Back to top](#top) · [Русский](#русский)

---

## Русский

> Насколько нам известно, Pathfinder Toolkit — первый общедоступный инструментарий с открытым исходным кодом для Pathfinder: Wrath of the Righteous, объединяющий создание собственных сюжетных спутников, персональных квестов, романов, интеграцию в основную кампанию, разработку собственных игровых локаций и автоматизированное тестирование непосредственно в игре.

**Pathfinder Toolkit** — набор инструментов для разработчиков модов, игроков и ИИ-агентов, работающих с играми Owlcat. Он объединяет локальный поиск по игровым данным, анализ сохранений и сюжетных условий, визуальные инструменты и воспроизводимые проверки в запущенной игре.

Проект рассчитан на Windows и собственные легально установленные игры. Все игровые данные обрабатываются локально.

**[Скачать для Windows x64](https://github.com/NikitaLozinsky/PathfinderToolkit/releases/download/v0.15.0/PathfinderToolkit-0.15.0-win-x64.zip)** · [SHA-256](https://github.com/NikitaLozinsky/PathfinderToolkit/releases/download/v0.15.0/PathfinderToolkit-0.15.0-win-x64.zip.sha256) · [Быстрый старт](#быстрый-старт) · [Проверки из исходников](GUIDE.md)

### Мира и запертая решётка

Мире нужна линза для маяка. Можно отдать ей запасное стекло или повести отряд в **Караульную Миры** — новую локацию, созданную для её личного квеста в Wrath of the Righteous.

Решётка преграждает путь отряду. Потяните за рычаг у фонаря, пройдите в дальний зал и поговорите с Ив. Здесь можно сохранить игру, после перезапуска загрузиться прямо в Караульной и вернуться в основную кампанию.

| До поворота рычага | Все трое прошли за решётку |
| :--- | :--- |
| ![До поворота рычага](media/gameplay/gate.png) | ![Все трое прошли за решётку](media/gameplay/crossing.png) |

<details>
<summary>Карта локации и добыча из шкатулки</summary>

| Игровая карта | Содержимое шкатулки |
| :--- | :--- |
| ![Игровая карта](media/gameplay/map.png) | ![Содержимое шкатулки](media/gameplay/chest.png) |

</details>

**Мира становится частью кампании.** Она вступает в разговор с Сиилой, беседует с Нэнио прямо во время привала и реагирует на события в пути. Ваши решения могут привести к дружбе, роману или ссоре.

| Мира в пещерах | Ответ Сиилы |
| :--- | :--- |
| ![Мира в пещерах](media/gameplay/meeting.png) | ![Ответ Сиилы](media/gameplay/seelah.png) |

<details>
<summary>Спойлер к финалу · одна из судеб Миры</summary>

В этом финале Мира оставляет маяк открытым для путников. Её страница появляется в общей книге эпилогов. Перелистните её, и игра продолжит рассказ о Сииле.

![Страница Миры в книге эпилогов](media/gameplay/epilogue.png)

</details>

*Все кадры сняты в WotR. Нажмите на снимок, чтобы рассмотреть его в полном размере.*

[Планировка](recipes/lantern/rooms/watch.json) · [Квест и реакции](recipes/lantern/story.json)

### Создать спутника для WotR

Запустите `Pathfinder Companion Studio.pyw` и выберите **Новый проект** для своего героя. Чтобы изучить готовый пример, откройте [манифест Миры](recipes/lantern/LanternWarden.companion.json). Слева собраны диалоги, сюжет, ресурсы и постоянные идентификаторы блюпринтов. Переключатель **RU / EN** меняет язык интерфейса независимо от языка реплик.

![Проект Миры в Студии спутников](media/ru/studio.png)

1. У [Тарена](recipes/courier/RainCourier.companion.json) можно посмотреть знакомство в пути, найм и новую встречу с отметкой на глобальной карте. Для своего проекта задайте уникальный ID и сохраняйте его при обновлениях.
2. В [истории Миры](recipes/lantern/story.json) есть разговоры на привале, реакции в пути, роман и эпилоги. В [сторожке](recipes/lantern/rooms/watch.json) квест связан с интерактивными объектами и собственными моделями.
3. Проверьте проект и пройдите варианты диалога в симуляторе. Затем соберите архив для UMM. Игроку нужны WotR и Unity Mod Manager. Готовый спутник работает без Toolkit и Bridge.

[Руководство автора](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/COMPANION_GUIDE.md) · [Игровые проверки и ограничения](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/COMPANION_ACCEPTANCE.md) · [Боевые тесты](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/COMBAT.md)

<details>
<summary>Создание проекта, маршруты диалога и зависимости</summary>

![Открытие или создание проекта](media/ru/welcome.png)

![Проверка достижимости реплик](media/ru/routes.png)

![Ссылки и требования WotR](media/ru/requirements.png)

</details>

### План разработки

**28 этапов · 206 из 219 задач выполнены** · [Полная дорожная карта](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/ROADMAP.md) · [Карточки и зависимости](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/README.md)

| Направление | Прогресс | Результат |
|---|---:|---|
| Готовые инструменты | 60/60 | Bridge, сохранения, справочник и автоматизация |
| **Ядро Toolkit** | **7/7** | Поиск блюпринтов, реестр GUID, снимки группы и области |
| **Лаборатория 3D-моделей (Этап 16)** | **4/4** | Иерархия префаба и точек крепления, съёмка меча в руках/движении/на поясе и HTML-отчёт попиксельного сравнения визуальных сборок (`BladeCompare.py`) |
| По мере необходимости | 135/148 | [Управление WotR](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/MCP.md), снимки сцены (`pfkit_snapshot`), **Сюжетный Атлас завершён (11/11)**, **Этап 13 завершён (10/10)**, **Лаборатория классов (26/35)** (контекст и сравнение через MCP, интерактивная шкала развития и архетипы в браузере, калькулятор сборок, `curve`/`dip`, выгрузка в Markdown), **индекс ресурсов Unity** (`resources.py`), **диагностика романов** (WotR и KM), **Редактор диалогов** (`Pathfinder Dialog Editor.pyw`), [боевые проверки WotR](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/COMBAT.md) (7/7) и рецепты v2. |

**Спутники WotR.** Этап [18](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/stages/18-companions.md) завершён. В [сюжете на глобальной карте](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/stages/19-narrative.md) отряд встречает Тарена в пути. Его можно нанять сразу или позже, найдя место встречи по отметке задания. У засады можно помочь дозорной или проехать мимо. От исхода зависят запись в журнале и награда. Путь продолжается с той же точки. Дальше — [перепады высоты в собственных областях](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/stages/21-areas.md). У Дозорной есть личный квест, реакции на сюжет и отдых, дружба, роман и три исхода эпилога. Слайды проверены на копии шестой главы с подготовленной историей.

В WotR группа [вошла в Караульную](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/ASSETS.md), загрузила сохранение внутри и вернулась. [Декорация](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/17.1.1.md) прошла проверку перезапуска и снятия мода. [Редактор размещения](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/ASSETS.md) позволяет примерить и экспортировать позы за один запуск. [Сундук](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/17.2.1.md) и [записка](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/17.2.2.md) работают в квесте Миры.

Для проверки ветки [найдите копию до решения и прочтите журнал событий](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/STORY.md). После тайм-аута сначала проверьте [состояние сеанса](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/MCP.md). Лабораторный сценарий WotR хранит подготовленные копии отдельно и указывает внесённые изменения.

Доступно [сравнение двух игр](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/DISCOVERY.md). [Проверка восстановления романов](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/12.2.7.md) в обеих играх отложена. Среди следующих открытых целей — [мифические синергии](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/23.4.5.md), [выбор между классом и архетипом](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/23.7.2.md) или [проверка достижимости веток](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/20.2.1.md).

### Возможности

| Область | Что уже доступно |
| --- | --- |
| Автоматизация WotR | Декларативные рецепты чтения v1 и рецепты v2 для внешних модов (`inspect_unit`, `inspect_ui`, `act`, `ui_act`, `mod_toggle`, `screenshot`, `save_and_reload`, `logcheck.py`). Предварительная проверка, отчёт по шагам, отмена и восстановление. |
| Проверка модификаций | Статический анализ UMM-пакетов (`modcheck.py`, включая проверку целей Harmony/`AccessTools`/`Traverse`), карта пересечений патчей Harmony и Owlcat (`patch_map.py`), отчёты о последствиях обновлений игры (`update_impact.py`), сравнение блюпринтов в памяти (`blueprint_diff.py`) и живые профили (`PathfinderToken`, `KitsunePortrait`, `AbilityPanelResize`). |
| Локальный MCP | 59 инструментов. Поиск, блюпринты, Сюжетный Атлас (`pfkit_story` с оценкой `.zks` и проверкой конфликтов), снимки сцены (`pfkit_snapshot`), управление WotR, просмотр плана и запуск рецептов, статус, ожидание, отмена и отчёт. CLI и MCP используют один исполнитель; повтор `requestKey` возвращает существующий прогон. |
| Поиск игровых данных | Поиск по локализации, блюпринтам, C# и сигнатурам DLL, сюжетным связям, связям GUID проекта и индексам модов обеих игр. Источники и версии разделены по игре. |
| Справочник спутников | Локальный HTML и JSON, задания, диалоги, условия реплик, сюжетные ветки, 16 романтических маршрутов и отдельные встречи. |
| Анализ сохранений | Чтение `.zks`, сопоставление двух копий, подбор сюжетных контрольных точек (`checkpoints.py`), отображение известных состояний романа и условий. Отсутствующие доказательства отмечаются явно. |
| Сюжетный Атлас (Этап 25, 11/11) | Единый граф WotR и KM (`story_atlas.py`): диалоги, квесты, этюды, флаги, полные AST условий, действия и точки входа; компактный CLI/MCP `pfkit_story` с трёхзначной оценкой `.zks` и `check_conflicts`; офлайн веб-Атлас (`Pathfinder Story Atlas.pyw`) с каталогом актов, поиском RU/EN, макро-картой квестов, графом диалогов, инспектором AST/Impact/JSON, реактивностью RPG, точками врезки и сравнением 2 сохранений `.zks`. |
| Лаборатория классов и прогрессии | Раздельные реестры классов и архетипов WotR и KM (`class_registry.py` без слияния одинаковых имён), 6-видовая модель источников, конфликтов и устаревания (`class_evidence.py`), а также анализатор прогрессий (`progressions.py`) с поуровневым сравнением архетипов, разбором `Prerequisites` (`allOf`/`anyOf`), обратным поиском выдачи способностей (`guaranteed` vs `optional_selection`) и явным разделением мифических путей WotR/KM. |
| Сюжет и диалоги WotR | [Визуальный редактор](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/DIALOG_AUTHORING.md) с предпросмотром RU/EN, отменой и проверкой переходов (`Pathfinder Dialog Editor.pyw`). Поиск диалоговых условий, подбор копии сохранения, сравнение результатов веток и компиляция декларативных JSON-диалогов (`dialog_builder.py`) в C# и манифест переходов при сборке. |
| Kingmaker | Проверены цель пролога и холодная загрузка. Через [MCP](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/MCP.md) можно загрузить позднюю копию, прочитать открытый диалог и выбрать ответ. Запись результата этой развилки ещё в работе. |
| Ассеты WotR | Генерация модели, текстуры и иконки в Blender, сборка OMM-пакета в Unity, проверка материалов и модели в игре. |

### Локальный браузер блюпринтов

Найдите блюпринт по техническому имени, переводу или GUID в Wrath of the Righteous и Kingmaker. Браузер, CLI и MCP читают один и тот же локальный индекс. Игру и Steam можно оставить закрытыми.

1. [Соберите индекс выбранной игры](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/BLUEPRINTS.md#локальный-индекс) под Windows с Python 3.13.
2. В Проводнике дважды щёлкните `Pathfinder Blueprints.pyw` в корне проекта.
3. Нажмите `/` для поиска и при необходимости выберите тип объекта. Клавиши `F3` и `Shift + F3` перемещают между подсвеченными совпадениями.

![Браузер блюпринтов и фильтры поиска](media/ru/blueprints.png)

<details>
<summary>Как найти поле способности, которое накладывает бафф</summary>

Откройте <code>BlindVictimBuff</code> и нажмите <strong>Входящие</strong>. Выберите способность <code>BlindVictim</code>. Браузер раскроет дерево действий и выделит поле <code>m_Buff</code>. Для перехода по истории используйте Alt + ← или →.

![Поиск BlindVictim](media/ru/search.png)

![Дерево действий BlindVictim](media/ru/field.png)

![Связи способности «Волшебный удар»](media/ru/references.png)

</details>

<details>
<summary>Лаборатория классов · сравнение воина с архетипом</summary>

![Развитие воина по уровням](media/ru/class.png)

![Добавленные и потерянные особенности](media/ru/archetype.png)

</details>

Blueprints, Story Atlas, Студия спутников и редактор диалогов открываются в тёмной теме и запоминают общий выбор **RU** или **EN**. В браузерных окнах светлую тему можно включить на текущий сеанс. Акцент сохраняется. Для завершения работы локального сервера закройте вкладку.

### Сюжетный Атлас (WotR и Kingmaker)

Полный офлайн-атлас зависимостей квестов, диалогов, этюдов, флагов и эпилогов в двух форматах — для человека и для ИИ-агентов (работает локально без CDN и без запуска игры).

![Обзор глав в Сюжетном Атласе](media/ru/atlas.png)

<details>
<summary>Интерактивный граф диалога, точки врезки для модов и инспектор AST / последствий / .zks</summary>

Откройте любой диалог, чтобы изучить полный граф ветвления с пометками обратных петель, миникартой, режимом линейного скрипта, подсветкой RPG-реактивности, точками врезки для модов (`HOOK · medium`), 3-вкладочным инспектором (**Узел и условия AST**, **Последствия**, **Сырой JSON**) и сравнением двух сохранений `.zks` прямо в браузере.

![Карта квеста](media/ru/quest.png)

![Граф диалога](media/ru/dialog.png)

![Инспектор узла диалога](media/ru/inspector.png)

![Реакции по условиям](media/ru/reactivity.png)

![Сравнение сохранений на графе](media/ru/save.png)

![Изменения между двумя сохранениями](media/ru/changes.png)

</details>

- **Для человека (`Pathfinder Story Atlas.pyw`)**: двойной щелчок в Проводнике (или `py -3.13 -B src/Metadata/story_viewer.py`) открывает каталог актов и глав в **RU** / **EN**, полнотекстовый поиск по фразам и GUID, настройку плотности плиток (`Компактно` / `Стандарт` / `Крупно`), масштаб (`Вместить` / `45%–180%`), 4-колоночные макро-карты квестов и интерактивные графы диалогов с инспектором AST/последствий/JSON, обзором RPG-реактивности, точками врезки и drag-and-drop сравнением двух `.zks`.
- **Для ИИ-агентов (`pfkit_story` и CLI)**: компактный обход графов с короткими алиасами (`D1`/`C1`/`A1`), режимы `skeleton` / `standard` / `full`, курсорная пагинация, витрины `impact` / `reactivity` / `hooks`, read-only трёхзначная оценка `.zks` (`available` / `seen` / `blocked` / `unselectable` / `unknown`) и `check_conflicts` по `m_ConflictingGroups`. Подробности в [спецификации Сюжетного Атласа](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/STORY_ATLAS.md).

### Проверка мода WotR через MCP

Передайте в `pfkit_run` параметр `scenario="modcheck"` и ID проверенной копии ручного сохранения. [Тестовый профиль PathfinderToken](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/MODCHECK.md) проверяет пакет, сверяет загруженный модуль со сборкой, дважды выдаёт предмет и после перезапуска игры проверяет, что остался ровно один экземпляр. Для произвольных внешних UMM-модов используйте декларативные **рецепты v2** (`recipes/v2/`, `scenario="recipe"`, `version=2`), объединяющие `modcheck.py`, сверку MVID, инспекцию юнита и HUD, переключение способностей или UI-действия, скриншоты, `save_and_reload` и `logcheck.py`. Для поиска конфликтов патчей во всём профиле модов без запуска игры доступен [patch_map.py](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/PATCH_MAP.md), а после обновления игры `update_impact.py` сравнивает снимки и указывает на сломанные перегрузки, удалённые блюпринты и порядок повторной проверки модов без изменения профиля. В `pfkit_report` видны шаг сбоя, отличия в логах и результат очистки. Для Kingmaker доступны статическая проверка пакета, карта пересечений патчей, отчёт последствий обновления и разбор логов.

### Управление WotR через MCP

**49 инструментов управления** (в составе 59 инструментов MCP вместе с read-only `pfkit_snapshot` и `pfkit_story`) позволяют агенту управлять изолированным сеансом WotR и инспектировать его. Сервер MCP передаёт запросы по локальному именованному каналу в PathfinderBridge, мод для Unity Mod Manager. Bridge вызывает игровые контроллеры в главном потоке Unity и возвращает структурированный JSON. Для штатных действий не нужны распознавание экрана, мышь и клавиатура.

В Windows-сборке укажите клиенту MCP полный путь к `pfkit.exe` и единственный аргумент `mcp`. Готовый сервер работает по stdio. Для игровых сценариев нужны соответствующая игра, UMM, PowerShell и изолированный тестовый профиль.

| Задача | Инструменты |
| --- | --- |
| Проверить состояние игры, получить список юнитов и закрытых дверей или отменить действие | `pfkit_control` |
| Снять и сравнить read-only снимки партии и области | `pfkit_snapshot` |
| Навести камеру на персонажа и вернуть исходный ракурс | `camera_focus`, `camera_rotate`, `camera_zoom`, `camera_reset` |
| Получить один PNG или серию снимков с 12 ракурсов максимум | `screenshot`, `screenshot_turntable` |
| Дойти до точки или персонажа и начать разговор | `move_to`, `move_to_unit`, `interact` |
| Найти выход, перейти между областями и снять подтверждённую паузу загрузки | `area_exits`, `area_enter`, `area_return`, `resume_after_transition` |
| Подтвердить переход через диалог, записать путь группы и проверить карту | `area_confirm`, `party_move`, `area_map` |
| Открыть точку на карте, переключиться между отрядом и армией, пройти маршрут и войти в локацию в режиме lab | `world_prepare`, `world_routes`, `world_army`, `world_travel`, `world_enter` |
| Сверить журнал, флаги отношений, выборы, привал и состав группы | `story_facts` |
| Читать реплики и выбирать ответы в сцене или на странице книги, включая эпилог WotR | `story_view`, `story_select` |
| Подготовить финальную сцену на лабораторной копии шестой главы | `finale_prepare` |
| Осмотреть динамический объект, подойти и забрать добычу из его окна | `object_state`, `object_use`, `object_loot` |
| Освободить одно место в полном отряде на копии lab | `reserve_slot` |
| Применить действие «Поговорить» активного спутника в lab | `companion_talk` |
| Разбить лагерь, отдохнуть или отменить привал до сна | `camp`, `rest`, `cancel_camp` |
| Проверить доступные ответы, выбрать один и сверить следующую реплику | `dialog_state`, `dialog_select`, `dialog_close`, `dialog_open` (lab) |
| Переключить активируемую способность с подтверждением баффа | `ability_toggle` |
| Проверить повышение уровня спутника с одним выбором в режиме lab | `companion_level` |
| Снять гуманоида с экипировкой в изолированной сцене, в покое или на ходу | `model_preview`, `model_walk` |
| Проверить иерархию HUD/UI и выполнить безопасные UI-действия (в том числе на паузе и в бою) | `ui_probe`, `ui_act` |
| Включить или выключить внешний UMM-мод в рантайме без изменения `Params.xml` | `mod_toggle` |

После [сборки](#быстрый-старт) закройте WotR и возьмите SHA-256 импортированной копии ручного сохранения. Выполните команду в отдельном терминале PowerShell.

```powershell
./checks/SaveCycle.ps1 -SaveId $saveId -ReadOnly -Drive route
```

Передайте в MCP выведенные `session` и `area`. Каждому действию назначайте новый `actionId`. При опросе или переподключении используйте прежний идентификатор. После подтверждённого перехода берите новую `area` из результата. Команды `move_to` и `move_to_unit` ограничены 40 метрами за шаг. Закрытая дверь на прямом пути может заблокировать запрос. Аргументы, отмена и завершение сеанса описаны в [инструкции](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/MCP.md).

**Проверено в WotR 2.7.0x.** На двух копиях сохранения диалог с Арушалай завершился по-разному. После обрыва связи выбор не повторился. Группа прошла между двумя этажами цитадели Дрезена и вернулась, отменила один привал и отдохнула девять часов на следующем. Переходы по глобальной карте не поддерживаются. Для подтверждённой паузы `TeleportParty` вызовите `resume_after_transition` с идентификатором перехода. Другие паузы оставьте без изменений.

[Прототип Дозорного](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/TEST_COMPANION.md) реализован отдельным тестовым модом. В предыдущих сеансах проверены возврат камеры, отмена движения, начало разговора и отказ для недоступных целей. В испытаниях найма также проверены отказ и полная группа. После перезапуска Дозорный сохранил экипировку в отряде и резерве.

### Мастерская независимого спутника (Этап 18 · 7/7)

В изолированном профиле WotR проверены совместная работа Дозорной и сгенерированного Разведчика, найм и перезапуск. Из [описания проекта](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/recipes/scout.companion.json) можно собрать самостоятельный мод UMM с флагом `--standalone`. Без Bridge подтверждена загрузка в главном меню. Найм в этом режиме ещё предстоит проверить.

```mermaid
flowchart LR
    S["companion.spec.json"] --> GEN["companion_scaffold.py<br/>GUID и проверка коллизий"]
    GEN --> G["generated/<br/>CompanionSpec.g.cs · .csproj · Info.json"]
    GEN --> A["authored/ и dialogs/<br/>CustomHooks.cs · recruitment.dialog.json"]
    A --> ED["Pathfinder Dialog Editor.pyw<br/>граф диалога и RU/EN"]
    G --> B["MSBuild Release<br/>ValidateBlueprintIds + BuildDialogs"]
    A --> B
    B --> LIVE["Живая проверка в WotR<br/>Найм · Резерв · Уровень · Экипировка · Воскрешение · 2 спутника"]
    classDef spec fill:#23434c,stroke:#73b1c4,color:#fff
    classDef code fill:#275343,stroke:#84bf9e,color:#fff
    classDef live fill:#704827,stroke:#deb175,color:#fff
    class S,GEN spec
    class G,A,ED,B code
    class LIVE live
```

| Возможность | Инструмент / Скрипт | Что умеет |
| --- | --- | --- |
| **Генератор каркаса спутника** | `src/Metadata/companion_scaffold.py` | Собирает воспроизводимый UMM-проект из JSON-спецификации (`recipes/companion-scout.spec.json`), сверяет ванильные ссылки с `WOTR.sqlite`, блокирует коллизии GUID и сохраняет авторские хуки (`authored/CustomHooks.cs`) и ручные реплики при перегенерации. |
| **Визуальный редактор диалогов** | `Pathfinder Dialog Editor.pyw` | Редактирует `recruitment.dialog.json` с графом переходов, подсветкой циклов, RU/EN предпросмотром, отменой и проверкой через `dialog_builder.py` до сохранения. |
| **Найм, отказ и резерв** | `checks/TestCompanion.ps1 -Choice Join/Decline/Full`, `-RosterCycle` | Проверяет найм, отказ, уход в резерв при полной группе, переходы `InParty ↔ Remote ↔ InPartyDetached → ExCompanion`, разговор в лагере и холодную загрузку эталонной спутницы (**Дозорная**, `Female`, портрет `PlayerFemaleHalfElfWarrior_Portrait`). |
| **Прогрессия, экипировка и выживание** | `checks/TestCompanion.ps1 -ProgressionCycle` | Штатно повышает уровень через `LevelUpController` (1→2 Воин + `CleaveFeature` + навыки), меняет оружие и броню (`ItemSlot.InsertItem`), проверяет смерть (`GameHelper.KillUnit`) и разрешённое/запрещённое воскрешение (`AbilityTargetIsDeadCompanion`: `blocked_alive`, `blocked_petrified`, `ResurrectAndFullRestore`) с холодной перезагрузкой без дубликата (`unitCount=1`). |
| **Два спутника в одной игре** | `checks/DualCompanion.ps1` | Загружает одновременно `PathfinderTestCompanion` (**Дозорная**) и сгенерированного `PathfinderScoutCompanion` (**Разведчик**), нанимает обоих, переводит только Дозорную в резерв (`Sentry=reserve, Scout=party`) и подтверждает независимость после холодной перезагрузки. |
| **Миграция сохранений (v0.1.0 → v0.2.0)** | `checks/CompanionMigration.ps1` | Проверяет безопасное обновление блюпринтов, сохранение заглушек снятых реплик и загрузку `.zks` без сбоев. |

![Диалог Миры и поля перевода](media/ru/editor.png)

### Сравнение визуальных сборок и лаборатория 3D-моделей (Этап 16 · 4/4)

Автоматическое сравнение двух визуальных сборок оружия или модели в WotR по синхронизированным фазам анимации (стойка, три фазы замаха атаки, ношение на поясе) с фиксированным ракурсом камеры, SHA-256 манифестами входов и оранжевой попиксельной маской отличий (`checks/BladeCompare.py`, `src/Bridge/BladePoses.cs`).

Слева направо — эталонная сборка, изменённая текстура и карта отличий.

![Стойка](media/idle.png)

![Атака](media/attack.png)

### Летопись спутников

![Летопись спутников](media/ru/catalog.png)

<details>
<summary>Досье на компьютере и телефоне</summary>

![Указатель сюжетных диалогов](media/ru/dossier.png)

![Роман с Дозорной](media/ru/sentry.png)

| ![Каталог](media/ru/mobile-catalog.png) | ![Досье](media/ru/mobile-dossier.png) | ![Дозорная](media/ru/mobile-sentry.png) |
| --- | --- | --- |

</details>

Справочник формируется из локальных игровых источников. Можно открыть одного спутника, пройти по сюжетным связям или загрузить один либо два архива сохранения. Условия оцениваются по доступным данным. Отсутствие записи не доказывает, что игрок пропустил конкретную реплику. Для [Канеры](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/ROMANCE_KM.md) можно сравнить симпатию и обе границы до и после отказа. Позднюю копию можно [загрузить через Bridge без записи](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/KINGMAKER.md). [Сеансы Kingmaker через MCP](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/MCP.md) доступны для чтения. В открытом диалоге доступны km_dialog_state и km_dialog_select. [Сценарий Kingmaker](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/KINGMAKER.md) записывает и перезагружает оба исхода прогулки Канеры.

### От ассета до проверки в игре

| Модель и материал | Проверка иконки |
| :---: | :---: |
| ![Рендер жетона](media/explorer-token.png) | ![Иконка на двух фонах и в разных размерах](media/token-icon-preview.png) |

Explorer's Token — собственный тестовый предмет проекта. Он позволяет проверить полный цикл от сборки мода до сохранения предмета и его повторной загрузки. Иллюстрации показывают подготовленные ассеты, снимок справочника показывает интерфейс. Портреты на снимке принадлежат соответствующим играм Owlcat Games.

### Архитектура

Два основных контура используют общий клиентский интерфейс. Первый исследует данные без запуска игры. Второй управляет изолированным игровым сеансом.

```mermaid
flowchart TB
    U["Игрок / разработчик мода / ИИ-агент"] --> CLI["CLI · .NET"]
    U --> MCP["MCP · JSON-RPC stdio"]
    CLI --> SEARCH["Локальный поиск и анализ сюжета"]
    MCP --> SEARCH
    CLI --> ENGINE["Исполнитель Toolkit"]
    MCP --> ENGINE
    U --> KM_RUN["Сценарий Kingmaker"]
    subgraph DATA["Данные без запуска игры"]
        SEARCH --> INDEX["Metadata · индексы SQLite"]
        INDEX --> SOURCES["Блюпринты · локализация · C# · DLL"]
        SEARCH --> GUIDE["Справочник спутников · HTML / JSON"]
        GUIDE --> SAVES["Локальное чтение сохранений ZKS"]
    end
    subgraph LIVE["Изолированная игровая автоматизация"]
        ENGINE --> PLAN["Каталог рецептов · предварительная проверка"]
        PLAN --> RUN["Исполнитель сценариев PowerShell"]
        RUN --> BRIDGE["Bridge · UMM / Harmony"]
        BRIDGE --> WOTR["Wrath of the Righteous"]
        KM_RUN --> KM_BRIDGE["Kingmaker Bridge · UMM / Harmony"]
        KM_BRIDGE --> KM["Kingmaker"]
        RUN --> REPORT["Проверки · отчёты · восстановление"]
        KM_RUN --> REPORT
    end
    classDef entry fill:#23434c,stroke:#73b1c4,color:#fff
    classDef offline fill:#275343,stroke:#84bf9e,color:#fff
    classDef live fill:#704827,stroke:#deb175,color:#fff
    class U,CLI,MCP entry
    class SEARCH,INDEX,SOURCES,GUIDE,SAVES offline
    class ENGINE,PLAN,RUN,BRIDGE,WOTR,KM_RUN,KM_BRIDGE,KM,REPORT live
```

### Жизненный цикл автоматизированной проверки

```mermaid
flowchart LR
    A["Импорт копии сохранения"] --> B["Проверка рецепта и SHA-256"]
    B --> C["Запуск изолированного профиля"]
    C --> D["Загрузка · чтение состояния"]
    D --> E{"Проверки"}
    E -->|Совпало| F["Пройдено"]
    E -->|Расхождение| G["Ошибка сравнения"]
    D -->|Отмена / сбой| H["Отменено / инфраструктурный сбой"]
    F --> I["Выход из игры · восстановление"]
    G --> I
    H --> I
    I --> J["Сверка оригиналов и отчёт"]
    classDef normal fill:#23434c,stroke:#73b1c4,color:#fff
    classDef pass fill:#275343,stroke:#84bf9e,color:#fff
    classDef fail fill:#773b34,stroke:#e39c91,color:#fff
    class A,B,C,D,E,I,J normal
    class F pass
    class G,H fail
```

Рецепт v1 читает состояние WotR и сравнивает его с заранее заданными ожиданиями. Отдельные сценарии Token и сюжетного теста разрешают строго ограниченные игровые действия на копии. Проверки завершения и очистки фиксируются независимо.

### Быстрый старт

#### Архив для Windows

1. [Скачайте ZIP для Windows x64](https://github.com/NikitaLozinsky/PathfinderToolkit/releases/download/v0.15.0/PathfinderToolkit-0.15.0-win-x64.zip). Распакуйте папку целиком в короткий путь с правом записи вне игры. Запустите **Pathfinder Toolkit.exe**. В комплекте есть графические инструменты, CLI, Python, Tcl/Tk, среда .NET и собранные версии Bridge.
2. Откройте в Студии проект `recipes/courier/RainCourier.companion.json`. Для независимого персонажа создайте новый проект. Свои проекты храните отдельно от установки.
3. Выберите папку WotR с `Wrath.exe` и `blueprints.zip`, нажмите **Подготовить оба индекса из папки WotR**. Для Kingmaker укажите свой дамп JSON. Данные игр остаются на компьютере.
4. Для сборки мода WotR нужны Unity Mod Manager в игре, .NET SDK 10, пакет разработки .NET Framework 4.8 и PowerShell 7.5+. В UMM устанавливают только готовый ZIP спутника. Примеры CLI и порядок обновления приведены в `START.html`.

<img src="media/ru/launcher.png" width="545" alt="Главное окно Pathfinder Toolkit с редакторами и подготовкой индексов">

#### Сборка из исходников

- Windows, PowerShell 7.5+, .NET SDK 10 (файл .slnx), .NET 8 runtime, .NET Framework 4.8 reference assemblies.
- Steam, Unity Mod Manager и установленная целевая игра для живых проверок.
- Настройте переменные `WOTR_PATH` и `KM_PATH` для полной сборки. Для одной игры можно собрать Client и соответствующий Bridge отдельно.
- Поиск по полным игровым данным требует локальных дампов, декомпиляции и SQLite-индексов. Используются Python 3.13 и локальные экспортеры, для сравнения сохранений нужен Node.js 24. Подробности приведены в [карте источников](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/INDEXES.md).
- Для ресурсов спутника нужны Blender и Unity 2020.3.48f1. Отдельный процесс с Owlcat Modification Template использует Unity 2019.4.26f1.

```powershell
dotnet build PathfinderToolkit.slnx -c Release
dotnet src/Client/bin/Release/net8.0-windows/Client.dll test
dotnet src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll test
```

SDK 10 используется для сборки решения .slnx. Client и MCP нацелены на net8.0-windows и запускаются на .NET 8. WotR 2.7.0x использует Unity 2020.3.48f1, но в этом редакторе произошла ошибка ProjectSetup шаблона. Unity 2019.4.26f1 собрала ассет, который WotR загрузила с шейдером Owlcat/Lit.

#### 1. Поиск и справочник

После подготовки локальных индексов:

```powershell
$client = 'src/Client/bin/Release/net8.0-windows/Client.dll'
dotnet $client search WOTR RuleAttackRoll --text
dotnet $client search KM 'Amiri'
dotnet $client search WOTR Fireball --source effects
dotnet $client search KM HoldPerson --source effects
py -3.13 -B src/Metadata/mechanics.py spellbook WOTR WizardClass --level 3
py -3.13 -B src/Metadata/class_lab.py dossier WOTR MagusClass
py -3.13 -B src/Metadata/class_lab.py dossier KM FighterClass
py -3.13 -B src/Metadata/class_lab.py find WOTR counterattack
py -3.13 -B src/Metadata/class_lab.py find KM resource-spend
py -3.13 -B src/Metadata/mechanics.py spellbook KM MagusClass --archetype EldritchScionArchetype
dotnet $client companion WOTR --all
dotnet $client companion KM --all
```

Откройте `artifacts/companions/index.html`. Портреты можно извлечь локально из установленных игр вспомогательной командой из [руководства](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/COMPANIONS.md). Обновление индексов выполняется отдельно.

#### 2. Локальный MCP

```powershell
$dll = 'src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll'
dotnet $dll --repo . cli pfkit_status '{}'
dotnet $dll --repo . cli pfkit_list '{}'
dotnet $dll --repo .
```

Последняя команда запускает stdio-сервер. Конфигурация для проекта находится в `.mcp.json`. Для проверки рецептов сначала импортируйте ручную копию WotR, затем добавьте JSON из `recipes/examples/` в `artifacts/recipes/catalog/`. Подробные команды предварительного просмотра и запуска доступны в [руководстве рецептов](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/RECIPES.md).

#### 3. Полный тест жетона

Закройте игру, оставьте Steam запущенным и укажите путь к ручному сохранению WotR без тестового предмета. Сценарий выполняет три отдельных игровых запуска, создаёт новый слот в изолированном профиле и проверяет его после загрузки.

```powershell
. ./checks/Saves.ps1
$copy = Import-TestCopy (Read-Host 'Full path to a manual WotR .zks')
./checks/RunToken.ps1 -SaveId $copy.id
```

Отчёты и пакет находятся в `artifacts/scenario/`. При сбое проверьте статус с помощью `./checks/Bridge.ps1 status`, дождитесь завершения записи и после закрытия тестовой игры выполните `./checks/Bridge.ps1 restore`. Для Kingmaker добавьте `-Adapter Kingmaker`.

### Проверено

[Офлайн-проверки](.github/workflows/offline.yml) собирают Metadata, Client и MCP в Release, проверяют индекс SQLite, анализ DLL и инструменты диалогов, запускают самотесты Client и MCP и сверяют примеры рецептов и запросов с JSON-схемами. Для игровых проверок нужна отдельная установка игры на Windows.

| Область | Статус |
| --- | --- |
| WotR 2.7.0x | Игровая приёмка рецептов v1 и v2 через CLI и MCP, намеренные ошибки, переподключение, отмена, Token, снимки сцены и холодная загрузка. |
| Внешние моды (Этап 24) | Живая приёмка и отрицательный контроль для `KitsunePortrait` (смена формы/портрета/иконки + холодная загрузка) и `AbilityPanelResize` (инспекция HUD, перетаскивание/панель действий + рантайм `mod_toggle`) с `cleanup=true`. |
| Kingmaker 2.1.7b | Игровой тест пролога на отдельном адаптере. Рецепты v1/v2 рассчитаны на WotR. |
| Спутники WotR | Мира и Тарен вместе, запуск через UMM, обновления и повторные загрузки. Подготовленные состояния и ограничения указаны в [матрице проверок](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/COMPANION_ACCEPTANCE.md). |
| Бой и классы | [Боевые сценарии](recipes/combat) проверяют выбор цели, урон и параметры персонажей на изолированных копиях. |
| Этап 08 (v0.8.0) | 7 успешных контрольных случаев, включая ожидаемые отказ и отмену, в 9 отдельных игровых процессах. |
| Изоляция | Сверка исходных сохранений, облачного манифеста и защищённых файлов. Тестовые моды были удалены после завершения. |

[Статическая проверка](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/MODCHECK.md) распакованных UMM-пакетов выявляет конфликты GUID, отсутствующие ссылки и переводы, несовместимые сигнатуры API, цели Harmony/`AccessTools`/`Traverse` и версии зависимостей. [Карта пересечений патчей](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/PATCH_MAP.md) выявляет конфликты Harmony и `.patch`/`.jbp` Owlcat по всему профилю без загрузки игровых DLL. Неполные данные требуют отдельной проверки. Форматы блюпринтов, сравнение рантайм-блюпринтов (`blueprint_diff.py`) и реестр постоянных идентификаторов проверены. Для обеих игр доступны локальные снимки SQLite. В CLI и инструменте MCP `pfkit_blueprints` доступны поиск, связи исходников проекта и переходы по ссылкам в обе стороны. **Ядро Toolkit готово (7/7).** Bridge WotR снимает юнитов, состояние партии и иерархию HUD/UI, а `pfkit_snapshot` сравнивает снимки до и после действий. [Прототип спутника](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/18.2.1.md) прошёл проверки [резерва и окончательного ухода](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/18.2.2.md), найма, отказа, полной группы, [миграции сохранений v0.2.0](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/COMPANION_BASELINE.md) и [авторского описания диалогов](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/DIALOG_AUTHORING.md). Этап 18 закрыт полностью (7/7), включая [прогрессию/выживание](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/18.2.3.md) и [генератор каркаса второго спутника](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/18.3.1.md). Остальные расширения необязательны. Результаты зависят от версии игры и установленного набора модов. Делайте резервные копии. Другие моды могут обновлять свои кэши, настройки и журналы во время игры.

### Документация и ветки

[MIT](LICENSE) · NikitaLozinsky · В разработке участвовала Astra 6.3.

| Руководство | Содержание |
| --- | --- |
| [Рецепты](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/RECIPES.md) · [Проверка модов](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/MODCHECK.md) · [Карта патчей](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/PATCH_MAP.md) | JSON-рецепты v1/v2, статическая проверка UMM и карта пересечений Harmony/Owlcat |
| [MCP](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/MCP.md) | 59 инструментов агента, схема, Сюжетный Атлас (`pfkit_story`), снимки, управление UI/HUD, переподключение и отмена |
| [Блюпринты](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/BLUEPRINTS.md) · [Сюжетный Атлас](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/STORY_ATLAS.md) · [Лаборатория классов](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/CLASS_LAB.md) · [Поиск](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/DISCOVERY.md) · [Индексы](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/INDEXES.md) | Браузер блюпринтов, Сюжетный Атлас, Лаборатория классов и прогрессии (WotR/KM), локальный поиск и снимки SQLite |
| [Спутники](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/COMPANIONS.md) · [Авторские диалоги](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/DIALOG_AUTHORING.md) | Досье, романы, сравнение сохранений и декларативные JSON-диалоги |
| [Сохранения](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/SAVES.md) · [Сюжет](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/STORY.md) | Изолированные профили, сюжетные условия и контрольные точки |
| [Жетон](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/TOKEN.md) · [Ассеты](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/ASSETS.md) · [Kingmaker](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/KINGMAKER.md) | Специализированные игровые сценарии |

- **master** — исполняемый исходный код, конфигурация сборки, рабочие скрипты, примеры рецептов и README с иллюстрациями.
- **dev** — полный набор разработки, включая тесты, [карточки](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/README.md), [граф зависимостей задач](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/graph/DEPENDENCIES.md), [дорожную карту](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/ROADMAP.md), [журнал проверок](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/LOG.md) и [граф архитектуры](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/graphify-out/GRAPH_REPORT.md).

Локальные артефакты, сгенерированные индексы игровых данных, дампы и сохранения исключены из Git.

[К началу](#top) · [English](#english)

[Стратегические события](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/STRATEGY.md), [снаряжение и ИИ](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/DISCOVERY.md) доступны через общий поиск. [Индекс ресурсов](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/UNITY_RESOURCES.md) поддерживает обратный поиск. [Сравнение визуальных сборок (Этап 16 · 4/4)](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/16.2.2.md) и [диагностика романов](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/COMPANIONS.md) (27 пар ответов WotR/KM) доступны офлайн.

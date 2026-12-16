# Pathfinder Toolkit

[Русский](#русский) · [English](#english) · [Development](https://github.com/NikitaLozinsky/PathfinderToolkit/tree/dev)

## Русский

Pathfinder Toolkit помогает проверить мод в запущенной игре. Например, после изменения предмета можно узнать, загрузилась ли новая DLL, появился ли предмет в инвентаре и сохранился ли он после перезапуска.

| Задача | Что проверяет инструмент |
| --- | --- |
| Предметы WotR | Собирает тестовый мод PathfinderToken, сверяет MVID загруженной DLL, выдаёт жетон, проверяет количество, русский и английский текст, снимает инвентарь. |
| Диалоги WotR | Прослеживает условия реплики по блюпринтам, подбирает близкую копию сохранения, проверяет рецепт и сравнивает результаты двух веток. Неизвестные условия помечает отдельно. |
| Модели и иконки WotR | Генерирует жетон в Blender, собирает OMM-пакет в Unity и проверяет иконку, текстуру и материал в игре. Модель показывается временно в сцене. |
| Kingmaker | На копии пролога завершает цель «Покинуть зал», сохраняет результат в новый слот и проверяет его в новом процессе. |
| Работа с ИИ | Локальный MCP позволяет запустить сценарий жетона WotR, проверить состояние, отменить прогон и получить отчёт. |

**Границы.** Готовые сценарии привязаны к конкретным предметам и квестам. Для своего мода задайте действия и ожидаемые результаты. Живая проверка проводилась в WotR 2.7.0x и Kingmaker 2.1.7b с UMM 0.32.4.

### Быстрый старт

Нужны Windows, PowerShell 7, .NET SDK 10 с поддержкой .slnx, среда выполнения .NET 8, сборки .NET Framework 4.8, Steam и Unity Mod Manager. Задайте WOTR_PATH и KM_PATH для установленных игр. Полная сборка требует обе игры. Для одной игры соберите src/Client и соответствующий проект src/Bridge или src/Kingmaker отдельно.

```powershell
dotnet build PathfinderToolkit.slnx -c Release
dotnet src/Client/bin/Release/net8.0-windows/Client.dll test
```

Для проверки жетона закройте игру, оставьте Steam запущенным и выберите ручное сохранение WotR без жетона. Команды ниже запускают игру несколько раз.

```powershell
. ./checks/Saves.ps1
$copy = Import-TestCopy (Read-Host 'Full path to a manual WotR .zks')
./checks/RunToken.ps1 -SaveId $copy.id
```

**Сценарий жетона.** В контрольном прогоне предмет отсутствует. После выдачи в инвентаре ровно один «Жетон исследователя» (Explorer's Token), повторная выдача не создаёт дубликат. После холодной загрузки остаётся один предмет. Проверяются обе локализации и снимок инвентаря. Итоговый отчёт и пакет ищите в `artifacts/scenario/`.

**Сохранения.** Используйте резервные копии. Toolkit проверяет хеши оригиналов, работает с отдельным профилем и убирает свои временные моды. Другие моды могут обновлять настройки, кэши и журналы. Не публикуйте `artifacts/`. После сбоя проверьте `./checks/Bridge.ps1 status`, дождитесь завершения записи и закройте тестовую игру перед `./checks/Bridge.ps1 restore`. Для Kingmaker добавьте `-Adapter Kingmaker` к обеим командам.

## English

Pathfinder Toolkit runs repeatable mod checks inside **Wrath of the Righteous** and **Kingmaker**. The WotR example builds an item mod, verifies the loaded assembly, grants one Explorer's Token, checks both localizations and reloads a new save in a fresh process. The Kingmaker example completes one prologue objective and checks that it persists.

Use the PowerShell commands above from the repository root. Full builds require Windows, PowerShell 7, .NET SDK 10, .NET 8 runtime, .NET Framework 4.8 references, Steam, UMM and both game directories in `WOTR_PATH` and `KM_PATH`. For a single game, build `src/Client` plus `src/Bridge` (WotR) or `src/Kingmaker`. Close the game before starting a run. Back up your saves. Other mods can change their own settings during a run.

The supplied scenarios are examples. Adapt their actions and assertions for your mod. Story analysis requires an unpacked WotR blueprint dump. Asset generation uses Blender and the Owlcat template with Unity 2019.4.26f1. Local MCP automation covers the WotR token scenario.

## Guides / Инструкции

[WotR saves](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/SAVES.md) · [Token](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/TOKEN.md) · [Story](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/STORY.md) · [Assets](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/ASSETS.md) · [Kingmaker](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/KINGMAKER.md) · [MCP](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/MCP.md)

`master` contains the runnable source and build files. [dev](https://github.com/NikitaLozinsky/PathfinderToolkit/tree/dev) adds tests, [43 completed tasks](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/README.md), [verification notes](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/LOG.md) and the [dependency graph](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/graphify-out/GRAPH_REPORT.md).

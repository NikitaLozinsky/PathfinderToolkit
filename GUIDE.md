# Pathfinder Toolkit · Быстрый старт / Quick start

[README](README.md) · [Русский](#русский) · [English](#english)

## Русский

**[Готовая сборка Windows x64](https://github.com/NikitaLozinsky/PathfinderToolkit/releases/download/v0.15.0/PathfinderToolkit-0.15.0-win-x64.zip)**. Распакуйте архив целиком отдельно от игры. Откройте `Pathfinder Toolkit.exe` и выберите папку WotR. Прочтите `START.html`. Команды из исходников ниже для запуска готовой сборки не требуются.

```powershell
.\pfkit.exe --help
.\pfkit.exe companion_project ..\MyCourier --new MyCourier
.\pfkit.exe mcp test
```

### Проверки из исходников

Pathfinder Toolkit помогает авторам модов Wrath of the Righteous и Kingmaker проверять пакеты до запуска игры, искать игровой API и тестировать диалоги. Команды ниже выполняются из корня репозитория в PowerShell 7.5+ на Windows.

### 1. Проверить установку без игры

Нужны Python 3.13 и .NET SDK 8 с runtime 8. Для сборки всего решения .slnx нужен SDK 10 и игровые зависимости из [руководства](README.md).

~~~powershell
dotnet build src/Metadata -c Release
py -3.13 -X utf8 -B checks/MetadataOffline.py
py -3.13 -X utf8 -B checks/DialogBuilderTests.py
py -3.13 -X utf8 -B checks/DialogEditorTests.py
~~~

Ожидаются PASS Metadata → SQLite и два результата OK. Для этих проверок достаточно стандартной библиотеки Python. Только для сравнения изображений и извлечения портретов установите дополнительные пакеты командой `py -3.13 -m pip install -r requirements.txt`.

### 2. Найти метод игрового API

Задайте переменную окружения WOTR_PATH для папки с Wrath.exe. Сборка индекса сама собирает Metadata в Release. Игру запускать не нужно.

~~~powershell
py -3.13 -B src/Metadata/api.py WOTR build
py -3.13 -B src/Metadata/api.py WOTR find RuleAttackRoll
~~~

Для Kingmaker замените WOTR на KM и задайте KM_PATH. После обновления игры перестройте индекс.

### 3. Проверить свой мод

Сначала выполните шаг 2. Задайте WOTR_BLUEPRINTS для папки дампа, внутри которой находится каталог blueprints. Подставьте путь к исходникам и папке собранного UMM-пакета с Info.json и DLL. Первая индексация большого дампа может занять время.

~~~powershell
py -3.13 -B src/Metadata/blueprints.py WOTR build
py -3.13 -B src/Metadata/modcheck.py WOTR ./MyMod ./MyMod/bin/Release/net48 --verify
~~~

Код 0 означает успешную проверку доступных данных, 1 — ошибки, 2 — нужна ручная проверка. [Разбор отчёта](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/MODCHECK.md) · [Диалоги](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/docs/DIALOG_AUTHORING.md) · [План](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/ROADMAP.md)

## English

**[Windows x64 build](https://github.com/NikitaLozinsky/PathfinderToolkit/releases/download/v0.15.0/PathfinderToolkit-0.15.0-win-x64.zip)**. Extract the complete ZIP outside the game, start `Pathfinder Toolkit.exe` and select the WotR folder. See `START.html`. The bundled console supports `pfkit.exe --help`, `pfkit.exe companion_project ..\MyCourier --new MyCourier` and `pfkit.exe mcp test`. The source checks below are optional.

### Source checks

Pathfinder Toolkit helps Wrath of the Righteous and Kingmaker mod authors inspect game APIs, validate UMM packages and test dialogue. Run the three source command blocks above from the repository root in PowerShell 7.5+ on Windows.

1. **Offline setup.** Install Python 3.13 and .NET SDK 8 with runtime 8. The first block checks DLL indexing and dialogue tools without game files. Optional image and portrait tools use requirements.txt.
2. **API lookup.** Set WOTR_PATH to the folder containing Wrath.exe. The second block builds the Release reader, indexes game assemblies and searches for RuleAttackRoll. For Kingmaker use KM and KM_PATH.
3. **Check a mod.** Set WOTR_BLUEPRINTS to the dump directory containing blueprints. In the third block replace the example paths with your project and built UMM package. Exit codes are 0 for pass, 1 for failure and 2 for review.

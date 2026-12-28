<a name="top"></a>
<h1 align="center">Pathfinder Toolkit</h1>

<p align="center">
  <img src="media/token-icon-preview.png" alt="Explorer's Token — model and icon previews" width="250">
</p>

<p align="center">
  <b>Modding, game data research and automated testing</b><br>
  <b>Моддинг, исследование игровых данных и автоматизация тестирования</b><br>
  <i>Wrath of the Righteous · Kingmaker</i>
</p>

<p align="center">
  <a href="https://github.com/NikitaLozinsky/PathfinderToolkit/actions/workflows/offline.yml"><img src="https://github.com/NikitaLozinsky/PathfinderToolkit/actions/workflows/offline.yml/badge.svg?branch=master" alt="Offline checks"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-3F826B?style=flat-square" alt="MIT"></a>
  <a href="https://github.com/NikitaLozinsky/PathfinderToolkit/releases/tag/v0.13.0"><img src="https://img.shields.io/badge/Release-v0.13.0-C69A54?style=flat-square" alt="Release v0.13.0"></a>
  <a href="https://github.com/NikitaLozinsky/PathfinderToolkit/stargazers"><img src="https://img.shields.io/github/stars/NikitaLozinsky/PathfinderToolkit?style=flat-square&color=C69A54" alt="GitHub stars"></a>
  <a href="https://github.com/NikitaLozinsky/PathfinderToolkit/issues"><img src="https://img.shields.io/github/issues/NikitaLozinsky/PathfinderToolkit?style=flat-square" alt="GitHub issues"></a>
  <a href="https://github.com/NikitaLozinsky/PathfinderToolkit/tree/dev"><img src="https://img.shields.io/badge/Development-dev-3F826B?style=flat-square" alt="Development branch"></a>
</p>

[Русский](#русский) · [English](#english) · [Полное руководство / Full guide](GUIDE.md)

## Русский

Pathfinder Toolkit помогает авторам модов Wrath of the Righteous и Kingmaker проверять пакеты до запуска игры, искать игровой API и тестировать диалоги. Команды ниже выполняются из корня репозитория в PowerShell 7.5+ на Windows.

### 1. Проверить установку без игры

Нужны Python 3.13 и .NET SDK 8 с runtime 8. Для сборки всего решения .slnx нужен SDK 10 и игровые зависимости из [руководства](GUIDE.md).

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

Pathfinder Toolkit helps Wrath of the Righteous and Kingmaker mod authors inspect game APIs, validate UMM packages and test dialogue. Run the three command blocks above from the repository root in PowerShell 7.5+ on Windows.

1. **Offline setup.** Install Python 3.13 and .NET SDK 8 with runtime 8. The first block checks DLL indexing and dialogue tools without game files. Optional image and portrait tools use requirements.txt.
2. **API lookup.** Set WOTR_PATH to the folder containing Wrath.exe. The second block builds the Release reader, indexes game assemblies and searches for RuleAttackRoll. For Kingmaker use KM and KM_PATH.
3. **Check a mod.** Set WOTR_BLUEPRINTS to the dump directory containing blueprints. In the third block replace the example paths with your project and built UMM package. Exit codes are 0 for pass, 1 for failure and 2 for review.

[Full guide](GUIDE.md) · [Development documentation](https://github.com/NikitaLozinsky/PathfinderToolkit/tree/dev/docs)

[Current progress / Актуальный прогресс](https://github.com/NikitaLozinsky/PathfinderToolkit/blob/dev/tasks/README.md)

[Главная](../README.md) · [Этап 06](../stages/06-assets.md) · [06.1.1](../tasks/06.1.1.md) · [06.1.2](../tasks/06.1.2.md) · [06.1.3](../tasks/06.1.3.md)

# Ресурсы, модели и иконки WotR · Этап 06

## Воспроизведение проверок · PowerShell 7

```powershell
# 06.1.1 — Проверка шаблона Owlcat в двух редакторах Unity и загрузка в главном меню WotR
./checks/UnityEval.ps1
./checks/UnityEvalInGame.ps1

# 06.1.2 — Воспроизводимая генерация асимметричного жетона, текстур PBR, превью и иконки в Blender
./checks/BuildTokenAssets.ps1

# 06.1.3 — Две независимые OMM-сборки с постоянными GUID в Unity 2019.4.26f1 и проверка связи в WotR
./checks/BuildOmmPackage.ps1
./checks/TokenAssetsInGame.ps1 -SaveId <64-HEX-SHA256>
```

---

## 06.1.1 · Выбор редактора Unity и сравнение с рантайм-подходом (`SingingBlade`)

### Среда и версии
- Установленная WotR `2.7.0x`: `UnityPlayer.dll` = **`2020.3.48f1 (b805b124c6b7)`**.
- Исходный шаблон `$env:WOTR_REFS/github/WrathModificationTemplate` (коммит `065f139`, исходник не модифицировался): `ProjectSettings/ProjectVersion.txt` = `2019.4.0f1 (0af376155913)`, `README.md` предписывает **`2019.4.26f1`**.

### Таблица сравнения двух редакторов Unity на независимых копиях шаблона

| Критерий | Unity `2019.4.26f1` (**Выбран**) | Unity `2020.3.48f1` |
|---|---|---|
| Штатный `ProjectSetup` (все `Managed/*.dll`) | `Pass 1 = 0`, `Pass 2 = 0`, `0` ошибок компиляции | `Pass 1 = 0`; `Pass 2` **падает** (`exit 1073741845`, `Fatal Error! The file 'MemoryStream' is corrupted!` в `MonoManager::ReloadAssembly` из-за дубликатов `UnityEngine.*`/`System.*`) |
| Обходной запуск с фильтрацией системных DLL (`98` сборок + `-disable-assembly-updater`) | Не требуется | `Pass 2 = 0` (`43` с), `Builder.Build = Success`, `PfKitProbe_content` (`26 601` байт) |
| `Owlcat/Lit` + `SetupRenderPipeline` | `supported=True`, `RenderPipelineAsset` OK | `supported=True` (только после фильтрации DLL) |
| Выходной `OwlcatModificationSettings.json` | **Валидный `BundlesLayout.m_Guids`** (`PfKitProbe_content`, `21 771` байт) | **Пустой `{}`** — сломана сериализация `BundlesLayout`, `OwlcatModificationsManager` не видит ассеты (`No bundle data for ...`) |
| Загрузка `AssetBundle` в WotR `2.7.0x` (главное меню, без партии) | `ResourcesLibrary.TryGetResource<GameObject>` → **`ok=True`**, `144` треуг., `0.400×0.050×0.200`, `Owlcat/Lit supported=True`, `magenta=0`, живой снимок `omm-resource-2019.png` | Напрямую `AssetBundle.LoadFromFile` читает `144` треуг., `0.400×0.050×0.200`, но **через штатный OMM-менеджер не резолвится** из-за пустого `OwlcatModificationSettings.json` |

**Обоснование выбора:** для сборки OMM-пакетов и `AssetBundle` в Pathfinder Toolkit закреплён **Unity `2019.4.26f1`**. Это единственный редактор, в котором официальный `WrathModificationTemplate` работает без модификации шаблона и генерирует корректный `OwlcatModificationSettings.json` + `OwlcatModificationMaterialsInBundleAsset`, а Unity гарантирует обратную совместимость загрузки бандлов `2019.4 → 2020.3` в WotR `2.7.0x`.

### Сравнение: OMM `AssetBundle` (`2019.4.26f1`) vs рантайм `.obj`/`.png` (`SingingBlade`)

В референсном проекте `SingingBlade` (`ModModels.cs`, `ObjMeshLoader.cs`, `ModIcons.cs`) применяется путь без редактора Unity: клонирование ванильного префаба (сохраняющее родной `Owlcat/Lit`, локаторы и оффсеты), рантайм-парсинг `.obj` (инверсия оси `X`, пересчёт нормалей/тангентов) и загрузка `.png` через `Texture2D.LoadImage` + `Sprite.Create`.

| Характеристика | OMM `AssetBundle` (Unity `2019.4.26f1`) | Рантайм `.obj` + `.png` (`SingingBlade`, без Unity) |
|---|---|---|
| Запуск редактора Unity | Нужен (`-batchmode`, ~3–4 мин на чистую сборку) | Не нужен (сборка за секунды) |
| Поддержка сцен, префабов с иерархией, анимаций, нативных `PrefabLink` / `ResourcesLibrary` | Полная (штатный `OwlcatModificationsManager` + `PatchMaterialShaders`) | Нет; работает только для моделей, совместимых с готовым ванильным префабом |
| Иконки UI | Префаб-носитель `SpriteRenderer` в бандле (`DefaultBundleLayoutManager` индексирует `.prefab`/`.mat`/`.asset`) | Прямая загрузка `.png` → `Sprite.Create` с `HideFlags.HideAndDontSave` |
| Основные риски | Несовместимость `2020.3` с шаблоном; требуется закрепление GUID в `.meta` и бэкап `OwlcatModificationManagerSettings.json` | Ручная подгонка осей/масштаба/локаторов, зависимость от наличия донорского ванильного префаба |

**Проверки, вынесенные в Toolkit (применимы к обоим подходам):**
1. Геометрия: непустой меш, точное число треугольников (`GetIndexCount` для non-readable бандлов), метрические `Bounds`, отсутствие встроенного `.mtl` при экспорте `.obj`.
2. Ориентация и UV: явные асимметричные ориентиры спереди/сзади для выявления зеркальности, покрытие UV в `[0, 1]`, совпадение числа UV с вершинами.
3. Материалы и шейдеры: `Owlcat/Lit` с `isSupported == true`, непустая `_BaseMap`, отсутствие `Hidden/InternalErrorShader` и magenta-пикселей (`magenta == 0`) на игровом снимке.
4. Иконка PNG: наличие прозрачного фона и непрозрачного силуэта, проверка читаемости на светлом и тёмном фоне в `128×128` и игровом размере `64×64`.

---

## 06.1.2 · Асимметричный «Жетон исследователя» (`ExplorerToken`)

Воспроизводимый исходник: [checks/token_asset_gen.py](../checks/token_asset_gen.py) + [checks/BuildTokenAssets.ps1](../checks/BuildTokenAssets.ps1) (Blender `5.3.1`, Cycles CPU):
- **Геометрия (`ExplorerToken.obj`, без `.mtl`):** `130` треугольников, `194` вершины с `194` UV-координатами в диапазоне `[0.02, 0.98] × [0.04, 0.96]`. Контрольные размеры в Unity: **`0.2400 × 0.0300 × 0.1800` м** (медальон лежит на плоскости `XZ`).
- **Асимметрия (контроль зеркальности и сторон):** сквозное отверстие в правом верхнем углу, угловой вырез в левом нижнем углу, рельефная стрелка только на лицевой стороне, сапфировая эмаль с красным флажком справа сверху и белой точкой слева сверху на лицевой стороне; патинированная медь с бирюзовым кольцом и знаком `II/` на тыльной.
- **Материал (создан отдельно от OBJ в Unity):** `ExplorerToken.mat` с шейдером **`Owlcat/Lit`**, `_BaseMap = ExplorerToken_Albedo.png` (`512×512` sRGB), `_MasksMap = ExplorerToken_Mask.png` (`512×512` linear, R=Roughness, G=AO, B=Metallic).
- **Иконка и превью:** `ExplorerToken_Icon.png` (`128×128` RGBA, `7311` прозрачных и `8806` непрозрачных пикселей), `preview-front.png`, `preview-back.png`, контрольный лист `icon-check-sheet.png` (светлый `#EAE6DC` и тёмный `#1A1D24` фон в `128×128` и `64×64`).

---

## 06.1.3 · Постоянные идентификаторы OMM и связь с `PathfinderToken`

### Постоянные GUID пакета `PathfinderTokenAssets`

| Ассет | Постоянный GUID (`AssetId`) | Роль в `PathfinderTokenAssets_content` |
|---|---|---|
| `ExplorerToken.prefab` | `c4e8a1b2f3d44a5e8b9c0d1e2f3a4b01` | Публичный 3D-префаб (`BundlesLayout.m_Guids`) |
| `ExplorerToken.mat` | `c4e8a1b2f3d44a5e8b9c0d1e2f3a4b02` | Публичный материал `Owlcat/Lit` (`BundlesLayout.m_Guids`) |
| `ExplorerToken_Icon.prefab` | `c4e8a1b2f3d44a5e8b9c0d1e2f3a4b03` | Публичный носитель `SpriteRenderer` иконки (`BundlesLayout.m_Guids`) |
| `ExplorerToken_Albedo.png` | `c4e8a1b2f3d44a5e8b9c0d1e2f3a4b04` | Текстура Albedo `512×512` (зависимость материала) |
| `ExplorerToken_Mask.png` | `c4e8a1b2f3d44a5e8b9c0d1e2f3a4b05` | Текстура PBR-маски `512×512` (зависимость материала) |
| `ExplorerToken.obj` | `c4e8a1b2f3d44a5e8b9c0d1e2f3a4b06` | Сетка жетона (зависимость префаба) |
| `ExplorerToken_Icon.png` | `c4e8a1b2f3d44a5e8b9c0d1e2f3a4b07` | Текстура/Sprite `128×128` (зависимость `ExplorerToken_Icon.prefab`) |

### Путь загрузки визуала и ограничения
- По декомпилю `BlueprintItem.cs` и `DroppedLoot.cs` у неэкипируемого `BlueprintItem` в WotR есть слот иконки инвентаря (`m_Icon`), но **нет собственного 3D-префаба на земле** (выброшенные предметы отображаются общим мешком `BlueprintRoot.Instance.Prefabs.DroppedLootBag`).
- В [src/Token/Entry.cs](../src/Token/Entry.cs) к `PathfinderToken` (`94c78aad3d124516bd300efd60b86fb2`) прикреплён `TokenVisualComponent` с `PrefabLink { AssetId = "c4e8a1b2f3d44a5e8b9c0d1e2f3a4b01" }`. Когда OMM-пакет `PathfinderTokenAssets` активен, `m_Icon` привязывается к `ExplorerToken_Icon` (`128×128`) из `ExplorerToken_Icon.prefab` (`c4e8a1b2f3d44a5e8b9c0d1e2f3a4b03`); при отсутствии OMM-пакета сохраняется обратная совместимость с этапами 03–04 (`Agate.Icon`).
- **Где виден визуал:** в инвентаре отображается собственная иконка `ExplorerToken_Icon`; в 3D-сцене (для визуальной проверки `06.2.1`) префаб инстанцируется отдельным объектом сцены через `TokenVisualComponent.Prefab` (`ResourcesLibrary.TryGetResource<GameObject>`).
- **Безопасность пользовательских OMM-модов:** `checks/Bridge.ps1` поддерживает `-OmmSourceDir` / `-OmmModName` через `SourceDirectories` в `OwlcatModificationManagerSettings.json` без записи в пользовательскую папку `Modifications`, сохраняя и побайтово восстанавливая `OwlcatModificationManagerSettings.json` по SHA256.

## 06.2 · Проверка в загруженной области

Перед запуском закройте WotR. Нужна копия из библиотеки Toolkit, в которой уже есть один жетон. Подходит SHA256 из `result.id` успешного сценария этапа 03. Вставьте его в `$id`. Пакет собирается по инструкции 06.1.3 выше. В тесте не сворачивайте игру.

```powershell
$ErrorActionPreference='Stop'
$id=Read-Host 'SHA256 копии с жетоном'
dotnet build src/Bridge -c Release
if ($LASTEXITCODE) {throw 'Bridge'}
dotnet build src/Client -c Release
if ($LASTEXITCODE) {throw 'Client'}
$attempt=(./checks/Token.ps1 build | Select-Object -Last 1).attempt
$dirs=foreach ($n in 1,2) {
    $dir=New-Item -ItemType Directory "artifacts/token-omm/visual-$attempt-$n"
    ./checks/SaveCycle.ps1 -SaveId $id -ReadOnly -Visuals -TokenAttempt $attempt -Evidence $dir.FullName | Out-Host
    $dir.FullName
}
./checks/TokenFrames.ps1 -First $dirs[0] -Second $dirs[1]
./checks/TokenAssetsInGame.ps1 -SaveId $id -MissingBundle
```

В каждом каталоге откройте **inventory.png** (общий инвентарь), **inventory-detail.png** (поиск и первый слот), **scene.png** (область) и **scene-detail.png** (слева лицевая сторона, справа оборот). Сравните с `artifacts/token-assets/preview-front.png` и `preview-back.png`. Проверка цветов рассчитана на 3440×1440, исходный масштаб интерфейса и эту сцену. При другой компоновке перепроверьте кадры вручную. Пустой кадр не подтверждает результат.

Зонд проверяет число жетонов до повторной идемпотентной команды grant. Визуальный тест не записывает сейв. Временная камера 1024×1024 смотрит на точку в 0,35 м над полом и на 0,75 м по −Z от героя. Смещение камеры (0, 1,05, −0,42) м, FOV 32°, дополнительный белый направленный свет 2,5 под углами (45°, −30°, 0°). Сохраняется освещение области. В scene.json записаны кадр, PID, MVID, GUID, материал и результат подсчёта розовых пикселей. Оба экземпляра и камера удаляются сразу после съёмки.

Контрольная копия материала без _BaseMap должна дать `missing_base_map`. Третий процесс проверяет отдельную копию пакета без PathfinderTokenAssets_content только в меню. Ожидается `bundle_missing` с именем файла и GUID в `artifacts/token-omm/missing-bundle.json`. После выхода проверяются хеши оригиналов, Steam Cloud и OMM. Сверьте Params.before.xml, before.csv и after.csv в соответствующих каталогах artifacts/bridge. При незавершённой сессии проверьте run.json и после выхода игры выполните `./checks/Bridge.ps1 restore`. Изменившиеся посторонние файлы сохраняются.

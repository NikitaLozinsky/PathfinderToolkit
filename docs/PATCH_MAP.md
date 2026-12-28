[Главная](../README.md) · [Этап 13](../stages/13-quality.md) · [Карточка 13.2.2](../tasks/13.2.2.md) · [Статическая проверка](MODCHECK.md)

# Карта пересечений Harmony и патчей Owlcat

Инструмент [patch_map.py](../src/Metadata/patch_map.py) строит статическую карту патчей установленного профиля модификаций (UMM и Owlcat Modification Manager) относительно локальных SQLite-индексов API и блюпринтов и локального декомпиля без загрузки или исполнения игровых и модовых DLL.

## Команды

Из корня репозитория (требуются Python 3.13, .NET 8 и собранный `src/Metadata`):

```powershell
dotnet build src/Metadata -c Release
# Полный профиль WotR с сохранением отчёта в artifacts
py -3.13 -B src/Metadata/patch_map.py WOTR --only-overlaps --output artifacts/patches/wotr-map.json

# Точечная проверка выбранных модов (все цели + пересечения)
py -3.13 -B src/Metadata/patch_map.py WOTR --mod AbilityPanelResize --mod KitsunePortrait --output artifacts/patches/ui-kitsune.json

# Профиль Kingmaker
py -3.13 -B src/Metadata/patch_map.py KM --only-overlaps --output artifacts/patches/km-map.json

# Автономные тесты на синтетических сборках и OMM-фикстурах
py -3.13 -B checks/PatchMapTests.py
```

## Что проверяется и как классифицируется

1. **Соответствие версий окружения (`environment`):**
   - `apiIndex`: сверка SHA-256 всех `Managed/*.dll` с `artifacts/indexes/<GAME>-api.sqlite` (`current`, `stale`, `missing`).
   - `decompiled`: сверка `AssemblyVersion` в `<GAME>_DECOMPILED/Properties/AssemblyInfo.cs` с версией `Assembly-CSharp` в индексе (`current`, `version_mismatch`, `unverified`), плюс привязка разрешённых целей к файлу и строке объявления типа в декомпиле.
   - `blueprints`: ревизия и состояние `artifacts/blueprints/<GAME>.sqlite`.

2. **Состояние модов в профиле (`mods`):**
   - `enabled` — мод явно включён в `Params.xml` (`Enabled="true"`) или в `EnabledModifications` (`OwlcatModificationManagerSettings.json`);
   - `disabled` — мод явно выключен в профиле (пересечения с его участием отделяются в `inactive_overlap`);
   - `unknown` — пакет присутствует на диске, но отсутствует в `Params.xml` либо файл настроек профиля не найден (наличие файла не считается доказательством загрузки).

3. **Harmony-патчи (`harmony`):**
   - Через `Metadata.dll --harmony-map-batch` (на базе `dnlib`) сливаются атрибуты `[HarmonyPatch]`, `[HarmonyPriority]`, `[HarmonyBefore]`, `[HarmonyAfter]`, `[HarmonyPatchCategory]` уровня класса и метода, `MethodType`, списки типов аргументов `Type[]` и `ArgumentType[]` (`ref`/`out`/указатели).
   - Разные перегрузки одного метода (`Compute(int)` vs `Compute(string)` vs `Compute(ref int)`) разрешаются в отдельные сигнатуры по `members` (с подъёмом по иерархии `types` до реального `declaringType`) и не смешиваются.
   - Динамические цели (`[HarmonyTargetMethod]`, `[HarmonyTargetMethods]`, `TargetMethod`/`TargetMethods`, `[HarmonyPatchAll]`, императивные вызовы `Harmony.Patch(...)`) остаются в `dynamicPatches` со статусом `targetStatus: "unknown"` без догадок.
   - Инжектируемые аргументы патч-метода (`paramName`, `[HarmonyArgument]`, позиционные `__0`, приватные поля `___fieldName`) сверяются с сигнатурой целевой перегрузки и полями иерархии типов; отсутствующие попадают в `lostArguments`.
   - Классификация общих целей (`harmony.overlaps`):
     - `conflict` — доказанный цикл порядка `HarmonyBefore` / `HarmonyAfter`;
     - `high_interference` — несколько `Transpiler` на одной перегрузке, неупорядоченный `Prefix` с пропуском оригинала (`bool` с веткой `false` или `ref __runOriginal`), либо конкурирующая запись `ref __result` без явного порядка;
     - `potential_overlap` — совместное присутствие патчей на одной перегрузке без доказанного конфликта (например наблюдающие `Postfix` или явно упорядоченные `HarmonyBefore`/`HarmonyAfter`);
     - `inactive_overlap` — пересечение с выключенным модом.

4. **Патчи блюпринтов Owlcat (`owlcat`):**
   - Читаются `BlueprintPatches` из `OwlcatModificationSettings.json` (включая `_#Entries` и `_#ArrayMergeSettings`, с поддержкой комментариев и висящих запятых `Newtonsoft.Json`) и полные `.jbp` из `Blueprints/`.
   - Сравнение идёт одновременно по **GUID** и по **путям полей JSON** (`Data.*`):
     - `shared_guid_distinct_fields` — два мода патчат один GUID, но непересекающиеся поля (например `Data.m_DisplayName` и `Data.m_Icon`);
     - `field_conflict` — перезапись одного и того же скалярного поля, полное переопределение `.jbp`, либо слияние массива с дефолтным режимом Owlcat `Replace`;
     - `potential_overlap` — оба мода дополняют один массив в режиме `Concat` или `Union`;
     - `inactive_overlap` — второй участник выключен в `OwlcatModificationManagerSettings.json`.

5. **Связь с живым Bridge (`liveBridge`):**
   - Анализатор никогда не запускает игру сам. Если неопределённостей нет, `needed=false` (`not_needed`). При наличии модов со статусом `unknown` или активных динамических патчей блок `suggestedCommands` перечисляет точечные запросы `mod_state` / `blueprint_state`, а ключ `--live-bridge` опрашивает уже запущенный изолированный сеанс `artifacts/bridge/run.json` только при его наличии.

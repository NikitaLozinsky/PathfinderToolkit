[Главная](../README.md) · [Этап 23](../stages/23-classes.md) · [Журнал](LOG.md)

# Лаборатория классов и геймдизайна (WotR и Kingmaker)

Инструменты этапа 23 строят проверяемый каталог классов и архетипов обеих игр на основе локальных SQLite-индексов блюпринтов и API, сырых дампов и декомпиля без запуска игр.

## 1. Реестр классов и границы охвата (`23.1.1`)

Модуль [src/Metadata/class_registry.py](../src/Metadata/class_registry.py) формирует раздельные реестры `artifacts/classes/WOTR-registry.json` и `artifacts/classes/KM-registry.json`.

```powershell
# Собрать реестры для обеих игр
py -3.13 -B src/Metadata/class_registry.py build ALL

# Сводка по категориям и коллизиям имён
py -3.13 -B src/Metadata/class_registry.py summary WOTR

# Поиск без слияния одинаковых имён (вернёт оба GUID для DivineHunterArchetype)
py -3.13 -B src/Metadata/class_registry.py inspect WOTR DivineHunterArchetype

# Регрессионные тесты
py -3.13 -B checks/ClassRegistryTests.py -v
```

- Первичный ключ каждой записи — `(game, guid)`. Одинаковые внутренние и локализованные имена никогда не объединяются.
- Категории: `base`, `prestige`, `mythic`, `service` (`pet`, `monster_mythic`, `npc_or_monster`, `shadow_deleted`) и `uncertain` с явной причиной (`unlinked_archetype`, `missing_blueprint_root` и т.д.).
- Границы охвата (`scope`): статический дамп ванильных игр без рантайм-патчей модов, проверок владения DLC и живого UI генерации персонажа.

## 2. Источники, конфликты и достоверность выводов (`23.1.2`)

Модуль [src/Metadata/class_evidence.py](../src/Metadata/class_evidence.py) привязывает к каждому утверждению о свойстве класса/архетипа источник (`sourceRef`: поле блюпринта, символ API/декомпиля, ключ локализации или ссылка на живой снимок), версию (`blueprintRevision`, `gameAssemblySha256`, `apiAssemblyVersion`), профиль модов (`modProfile`) и один из шести видов свидетельства:

`data` · `code` · `observation` · `calculation` · `interpretation` · `hypothesis`.

```powershell
# Извлечь проверяемые статические утверждения по классу WotR или KM
py -3.13 -B src/Metadata/class_evidence.py extract WOTR FighterClass
py -3.13 -B src/Metadata/class_evidence.py extract KM SwordlordClass

# Оценить набор утверждений на конфликты и устаревание против актуальных версий
py -3.13 -B src/Metadata/class_evidence.py evaluate <claims.json> --current-bp-rev <rev> --current-asm-sha <sha>

# Приёмочные и регрессионные тесты
py -3.13 -B checks/ClassEvidenceTests.py -v
```

- **Конфликты:** при расхождении значений на одном свойстве (например, `interpretation` из описания против `observation` из живого прогона) обе версии сохраняются вместе с проверяемыми ссылками (`sourceRef`).
- **Смена версии или профиля модов:** несоответствие `blueprintRevision`, `gameAssemblySha256`, `apiAssemblyVersion` или `modProfile` помечает утверждение как `freshness: "stale"` с перечнем причин, не стирая исходную запись.
- **Граница доказательности:** отсутствие `observation` помечается как `observationStatus: "not_observed"` (`absenceOfObservationDoesNotDisprove: true`) и никогда не считается доказательством отсутствия механики.

## 3. Прогрессии персонажей, требования и замены архетипов (`12.1.2`)

Модуль [src/Metadata/progressions.py](../src/Metadata/progressions.py) связывает расы, классы, архетипы, выборы (`BlueprintFeatureSelection`), прогрессии (`BlueprintProgression`) и мифические пути WotR в локальных индексах `artifacts/classes/{WOTR,KM}-progressions.json`.

```powershell
# Собрать индексы прогрессий обеих игр
py -3.13 -B src/Metadata/progressions.py build ALL

# Сопоставить базовый класс и архетип на уровне 3 (со ссылками на поля)
py -3.13 -B src/Metadata/progressions.py diff-archetype WOTR FighterClass TwoHandedFighterArchetype --level 3
py -3.13 -B src/Metadata/progressions.py diff-archetype KM FighterClass TwoHandedFighterArchetype --level 3

# Обратный поиск от способности (гарантированные выдачи vs опциональные выборы vs исключения)
py -3.13 -B src/Metadata/progressions.py who-grants WOTR PowerAttackFeature
py -3.13 -B src/Metadata/progressions.py who-grants WOTR ArmorTraining

# Мифические пути (в WotR supported=true, в KM явно supported=false)
py -3.13 -B src/Metadata/progressions.py mythic-paths WOTR
py -3.13 -B src/Metadata/progressions.py mythic-paths KM

# Регрессионные тесты
py -3.13 -B checks/ProgressionsTests.py -v
```

- Прямые выдачи (`LevelEntries`, `AddFeatures`, `Race.Features`) помечаются `grantMode: "guaranteed"` (`guaranteed: true`), а варианты внутри `BlueprintFeatureSelection` — `grantMode: "optional_selection"` (`guaranteed: false`).
- `Prerequisites` разделяются на обязательные (`allOf`, `Group="All"`) и альтернативы (`anyOf`, `Group="Any"`).
- Для Kingmaker отсутствие мифических путей фиксируется явно (`supported: false`, `reason: "mythic_paths_not_supported_in_KM"`).

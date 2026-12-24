# Эталон спутника 22.1.1

Локальный набор `artifacts/baseline-22.1.1` содержит проверенные сборки Bridge и PathfinderTestCompanion, реестр GUID, копии до и после найма, версии и SHA-256 в manifest.json. Сохранения и DLL не публикуются. Точки квеста и романа пока отсутствуют. Их можно добавить в поле points вместе с ID копии, ожидаемыми состояниями и хешем файла в files.

Закрыть WotR. Запустить проверку перед загрузкой.

```powershell
$base = (Resolve-Path artifacts/baseline-22.1.1).Path
./checks/VerifyCompanionBaseline.ps1 -Directory $base
$m = Get-Content "$base/manifest.json" -Raw | ConvertFrom-Json
$env:PFKIT_BASELINE_BRIDGE = $base
try {
    # Импортировать копии из saves в библиотеку artifacts/saves при их отсутствии.
    # Проверить каждую по SHA-256 перед импортом.
    ./checks/TestCompanion.ps1 -SaveId $m.before -ReadOnly
    ./checks/TestCompanion.ps1 -SaveId $m.after -ReadOnly
} finally {
    Remove-Item Env:PFKIT_BASELINE_BRIDGE -ErrorAction SilentlyContinue
}
```

В библиотеке сохранений должны находиться файлы с именами SHA-256.zks. Использовать Import-TestCopy из checks/Saves.ps1. Переменная выбирает Bridge и мод из архива. В журнале сеанса проверять загрузку области и состав группы. При изменённом хеше или отсутствующем файле проверка прекращается до запуска игры.

Архив создан командой `./checks/CompanionBaseline.ps1 -Destination artifacts/baseline-22.1.1` из исходных локальных свидетельств найма. Скрипт привязан к проверенным сеансам 18.2.1 и ожидает соответствующие DLL. Для новой версии нужен новый каталог и новые контрольные значения.

Проверено на WotR 2.7.0x, UMM 0.32.4. Копия после найма загрузилась с архивным Bridge 0.2.0 и модом 0.1.0. Первая попытка с текущей сборкой Bridge зависла в панели действий.

## Переход `0.1.0 → 0.2.0`, миграция состояния и откат (22.1.2)

Пакет B (`0.2.0`, `checks/fixtures/TestCompanionV2`) моделирует обновление поверх эталона A (`0.1.0`) на одноразовых копиях без изменения `artifacts/baseline-22.1.1`:

- **Постоянный GUID спутника:** `Companion` (`4000eeeec53b4122aa8e8b893e3ca048`) сохраняется неизменным; внутреннее имя объекта переименовано в `PathfinderTestCompanion_SentryV2`.
- **Переименование ключей реестра:** `Greeting → GreetingV2`, `Join → JoinV2` с сохранением прежних GUID и записью `history` в `blueprint-ids.json`.
- **Вывод сущностей из релизного реестра и десериализация WotR:** `Kingmaker.EntitySystem.Persistence.JsonUtility.BlueprintConverter.ReadJson` выбрасывает `JsonSerializationException` (`Failed to load blueprint by guid ...`), если любой GUID из `player.json` или `party.json` отсутствует в `BlueprintsCache` при чтении архива. Поэтому:
  - снятый из диалога исторический ответ `Decline` (`c990f2d0a96d4c6c887925c895c9c800`), который может оставаться в `m_Dialog.ShownAnswers`/`SelectedAnswers`, исключается из `Greeting.Answers`, но сохраняет десериализационную заглушку в памяти;
  - удалённый из сцены `MeetingNpc` (`9d0e8767d8ae4536b0667a9cb71644bc`) вычищается миграцией из `Player.InspectUnitsManager.m_UnitInfos` перед записью нового слота `0.2.0`.
- **Версия состояния и однократность:** флаг `StateVersion` (`e8b14c2a7d934f06b5c1a9e2d4f80202`) переводится `0 → 2` один раз в `IModEventHandler.HandleModEnable` / `ISaveManagerPostLoadHandler.HandlePostLoad`, выдавая нанятому Дозорному `RingOfProtection1` (`f333bf86cd122974792162cbcd27c9ed`) в слот `Ring1`. Повторные холодные загрузки слота `0.2.0` фиксируют `Migration skipped: stateVersion=2 already current` и не меняют инвентарь.

### Команды проверки

Закрыть WotR перед запуском:

```powershell
# 1. Офлайн-проверки целостности эталона, сборки 0.2.0, MSBuild-защиты GUID и modcheck --previous
./checks/CompanionMigrationTests.ps1

# 2. Полный живой сценарий в WotR (сломанный GUID, A -> B + сохранение, 2 загрузки B, прерывание и откат к A)
./checks/CompanionMigration.ps1
```

При прерывании сеанса обновления автоматический повтор запрещён: сначала завершить процесс и выполнить `Bridge.ps1 restore` с `$env:PFKIT_BASELINE_BRIDGE`, сверить неизменность исходной копии и `VerifyCompanionBaseline.ps1`, после чего при необходимости загрузить исходную копию `after` на пакете A (`0.1.0`). Локальные доказательства пишутся в `artifacts/companion-migration/live-<runId>/` (`plan.json`, `modcheck-B.json`, `summary.json` и подкаталоги шагов `01`–`05b`).

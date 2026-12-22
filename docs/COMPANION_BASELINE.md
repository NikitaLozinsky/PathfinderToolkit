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

Проверено на WotR 2.7.0x, UMM 0.32.4. Копия после найма загрузилась с архивным Bridge 0.2.0 и модом 0.1.0. Первая попытка с текущей сборкой Bridge зависла в панели действий. Миграция между версиями остаётся задачей 22.1.2.

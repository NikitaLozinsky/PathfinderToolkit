$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$catalog = Get-Content "$root/docs/MOD_RECIPES.md" -Raw
foreach ($link in [regex]::Matches($catalog, '\]\(([^)]+)\)')) {
    $target = $link.Groups[1].Value
    if ($target.StartsWith('#')) { continue }
    if (!(Test-Path -LiteralPath (Join-Path "$root/docs" $target))) { throw "Missing source: $target" }
}
$entry = Get-Content "$root/src/Token/Entry.cs" -Raw
foreach ($symbol in 'BlueprintsCache.Init','LocalizationManager.LoadPack','harmony.PatchAll','harmony.UnpatchAll') {
    if (!$entry.Contains($symbol)) { throw "Source changed, review recipe: $symbol" }
}
foreach ($heading in '## Бафф','## Вставка ответа','## Патч Harmony') {
    if (!$catalog.Contains($heading)) { throw "Missing recipe: $heading" }
}
Write-Host 'PASS: three recipes, source links and Harmony symbols'

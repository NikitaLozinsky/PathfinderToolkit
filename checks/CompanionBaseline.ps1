param([Parameter(Mandatory)][string]$Destination)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$bridge="$root/artifacts/bridge"
$before='19E96DBCCD9F0370CDA3DC0C88331C492C854420014AC568C81E06CF2ACBD63C'
$after='DD46FAD601A3EB55DA5E6A5903D90A4F99113C554E3DDB672922F17E28CC1909'
$run=Get-Content "$bridge/e84f719f238b4cadb3892559f2d86246/run.json" -Raw|ConvertFrom-Json
$cold=Get-Content "$bridge/136331ba5cde419280f5797ce99ae301/run.json" -Raw|ConvertFrom-Json
if ($run.saveId -ne $before -or $cold.saveId -ne $after -or $run.hashes.'PathfinderBridge.dll' -ne $cold.hashes.'PathfinderBridge.dll') {throw 'Evidence mismatch'}
$installed="$bridge/136331ba5cde419280f5797ce99ae301/installed"
$mod="$root/src/TestCompanion/bin/Release/net48"
$modHash='AADEBA146A89E8C419788FA11E676293EFB546C108C1B48D4B2D05A7800F215A'
$files=@{
    'bridge/PathfinderBridge.dll'="$installed/PathfinderBridge.dll"
    'bridge/Info.json'="$installed/Info.json"
    'companion/PathfinderTestCompanion.dll'="$mod/PathfinderTestCompanion.dll"
    'companion/Info.json'="$mod/Info.json"
    'companion/blueprint-ids.json'="$root/src/TestCompanion/blueprint-ids.json"
    "saves/$before.zks"="$root/artifacts/saves/$before.zks"
    "saves/$after.zks"="$root/artifacts/saves/$after.zks"
}
$expected=@{
    'bridge/PathfinderBridge.dll'=$run.hashes.'PathfinderBridge.dll'
    'bridge/Info.json'=$run.hashes.'Info.json'
    'companion/PathfinderTestCompanion.dll'=$modHash
    "saves/$before.zks"=$before
    "saves/$after.zks"=$after
}
if (Test-Path -LiteralPath $Destination) {throw 'Destination exists'}
$manifest=@{}
foreach ($name in $files.Keys) {
    $hash=(Get-FileHash -LiteralPath $files[$name]).Hash
    if ($expected.ContainsKey($name) -and $hash -ne $expected[$name]) {throw "Hash mismatch: $name"}
    $manifest[$name]=$hash
}
New-Item -ItemType Directory -Path $Destination|Out-Null
foreach ($name in $files.Keys) {
    $target=Join-Path $Destination $name
    New-Item -ItemType Directory -Path (Split-Path $target) -Force|Out-Null
    Copy-Item -LiteralPath $files[$name] -Destination $target
    if ((Get-FileHash -LiteralPath $target).Hash -ne $manifest[$name]) {throw "Copy mismatch: $name"}
}
@{schema=1;game='WotR 2.7.0x';umm='0.32.4';companion='0.1.0';bridge='0.2.0';files=$manifest;before=$before;after=$after;points=@()} |
    ConvertTo-Json -Depth 5 | Set-Content "$Destination/manifest.json"
'PASS baseline archive'

param([Parameter(Mandatory)][string]$Directory)
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath $Directory).Path
$m=Get-Content (Join-Path $root 'manifest.json') -Raw | ConvertFrom-Json -AsHashtable
if ($m.schema -ne 1 -or !$m.files -or $m.before -notmatch '^[A-F0-9]{64}$' -or $m.after -notmatch '^[A-F0-9]{64}$') {throw 'Invalid baseline'}
foreach ($name in $m.files.Keys) {
    if ($name -notmatch '^(bridge|companion|saves)/[A-Za-z0-9.-]+$') {throw 'Invalid path'}
    $path=Join-Path $root $name
    if (!(Test-Path -LiteralPath $path -PathType Leaf) -or (Get-FileHash -LiteralPath $path).Hash -cne $m.files[$name]) {throw "Missing or changed: $name"}
}
foreach ($required in 'bridge/Info.json','bridge/PathfinderBridge.dll','companion/Info.json','companion/PathfinderTestCompanion.dll','companion/blueprint-ids.json',"saves/$($m.before).zks","saves/$($m.after).zks") {
    if (!$m.files.ContainsKey($required)) {throw "Missing manifest entry: $required"}
}
'PASS baseline integrity'

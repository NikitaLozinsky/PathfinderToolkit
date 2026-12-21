param(
    [Parameter(Mandatory)][string]$Owner,
    [Parameter(Mandatory)][string]$Output,
    [string]$RegistryDir = $PSScriptRoot
)
$ErrorActionPreference = 'Stop'

function Read-Registry([string]$File) {
    $registry = Get-Content -LiteralPath $File -Raw | ConvertFrom-Json
    if ($registry.schema -cne 1 -or $registry.owner -cne $Owner -or
        $registry.release -isnot [string] -or !$registry.release.Trim() -or
        $registry.objects -isnot [array]) { throw "Invalid registry header: $File" }

    $keys = @{}
    $guids = @{}
    foreach ($item in $registry.objects) {
        if ($item.key -isnot [string] -or $item.key -cnotmatch '^[A-Za-z_][A-Za-z0-9_]*$' -or
            $item.guid -isnot [string] -or $item.guid -cnotmatch '^[0-9a-f]{32}$' -or
            $item.guid -eq ('0' * 32) -or $item.retired -isnot [bool] -or
            $item.names -isnot [array] -or !$item.names.Count) { throw "Invalid object: $File" }
        foreach ($name in $item.names) {
            if ($name -isnot [string] -or $name -cnotmatch '^[A-Za-z_][A-Za-z0-9_.-]*$') {
                throw "Invalid technical name for $($item.key): $File"
            }
        }
        if ($keys.ContainsKey($item.key)) { throw "Duplicate key: $($item.key) in $File" }
        if ($guids.ContainsKey($item.guid)) { throw "Duplicate GUID: $($item.guid) in $File" }
        $keys[$item.key] = $item
        $guids[$item.guid] = $item.key
    }
    return $keys
}

$current = Read-Registry "$RegistryDir/blueprint-ids.json"
$released = Read-Registry "$RegistryDir/blueprint-ids.released.json"
foreach ($key in $released.Keys) {
    if (!$current.ContainsKey($key)) { throw "Released key missing: $key. Keep a retired record." }
    $old = $released[$key]
    $item = $current[$key]
    if ($item.key -cne $old.key -or $item.guid -cne $old.guid) { throw "Released identity changed: $key" }
    if ($old.retired -and !$item.retired) { throw "Retired key reused: $key" }
    $oldNames = @($old.names)
    if ($item.names.Count -lt $oldNames.Count) { throw "Name history removed: $key" }
    for ($i = 0; $i -lt $oldNames.Count; $i++) {
        if ($item.names[$i] -cne $oldNames[$i]) { throw "Name history changed: $key" }
    }
}

$lines = @('// Generated from blueprint-ids.json.', 'namespace PathfinderToolkit.Generated {', 'internal static class BlueprintIds {')
foreach ($key in ($current.Keys | Sort-Object)) {
    $item = $current[$key]
    if ($item.retired) { continue }
    $lines += "    public const string Id_${key} = `"$($item.guid)`";"
    $lines += "    public const string Name_${key} = `"$($item.names[-1])`";"
}
$lines += '}', '}'
$content = ($lines -join "`n") + "`n"
$outputPath = [IO.Path]::GetFullPath($Output)
New-Item -ItemType Directory -Path ([IO.Path]::GetDirectoryName($outputPath)) -Force | Out-Null
if (!(Test-Path -LiteralPath $outputPath) -or [IO.File]::ReadAllText($outputPath) -cne $content) {
    [IO.File]::WriteAllText($outputPath, $content)
}

param(
    [string]$Blender,
    [string]$OutDir
)
$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot
if (!$Blender) {
    $apps = Get-ItemProperty HKLM:/Software/Microsoft/Windows/CurrentVersion/Uninstall/*,HKCU:/Software/Microsoft/Windows/CurrentVersion/Uninstall/*
    $install = $apps | Where-Object DisplayName -eq Blender | Select-Object -First 1
    if (!$install) { throw 'Blender installation not found in registry; pass -Blender' }
    $Blender = Join-Path $install.InstallLocation 'blender.exe'
}
if (!$OutDir) { $OutDir = Join-Path $repo 'artifacts\token-assets' }
New-Item -ItemType Directory -Force $OutDir | Out-Null

& $Blender --background --factory-startup --python-exit-code 1 --python (Join-Path $PSScriptRoot 'token_asset_gen.py') -- $OutDir
if ($LASTEXITCODE -ne 0) { throw "Blender asset generation failed (exit $LASTEXITCODE)" }

$repPath = Join-Path $OutDir 'blender-report.json'
if (!(Test-Path $repPath)) { throw 'Missing blender-report.json' }
$rep = Get-Content $repPath -Raw | ConvertFrom-Json
if ($rep.triangles -lt 20 -or !$rep.objExportedWithoutMaterials) {
    throw "Invalid mesh output: tris=$($rep.triangles) noMtl=$($rep.objExportedWithoutMaterials)"
}
if ($rep.icon.width -ne 128 -or $rep.icon.height -ne 128 -or $rep.icon.transparentPixels -lt 2000 -or $rep.icon.opaquePixels -lt 2000) {
    throw "Invalid icon alpha/size: $($rep.icon | ConvertTo-Json -Compress)"
}
Write-Host "PASS 06.1.2 Blender assets: tris=$($rep.triangles) size=$($rep.sizeMeters.x)x$($rep.sizeMeters.y)x$($rep.sizeMeters.z)m icon=$($rep.icon.width)x$($rep.icon.height) transparent=$($rep.icon.transparentPixels) opaque=$($rep.icon.opaquePixels)"

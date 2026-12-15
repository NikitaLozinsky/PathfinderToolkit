param([string]$Sculta = "$HOME/sculta/target/release/sculta.exe", [string]$Blender)
$ErrorActionPreference = 'Stop'
if (!$Blender) {
    $apps = Get-ItemProperty HKLM:/Software/Microsoft/Windows/CurrentVersion/Uninstall/*,HKCU:/Software/Microsoft/Windows/CurrentVersion/Uninstall/*
    $install = $apps | Where-Object DisplayName -eq Blender | Select-Object -First 1
    $Blender = Join-Path $install.InstallLocation 'blender.exe'
}
$out = Join-Path (Split-Path $PSScriptRoot) artifacts
New-Item -ItemType Directory -Force -Path $out | Out-Null
& $Sculta eval --strict --out "$out/token.glb" "$PSScriptRoot/token.sculta"
if ($LASTEXITCODE -ne 0) { throw 'Sculta failed' }
& $Blender --background --factory-startup --python-exit-code 1 --python "$PSScriptRoot/blender.py"
if ($LASTEXITCODE -ne 0 -or !(Test-Path "$out/token.obj")) { throw 'Blender failed' }

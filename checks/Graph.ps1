param([switch]$Force, [string]$Python)
$ErrorActionPreference = 'Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if (!$Python -and (Get-Command uv -ErrorAction SilentlyContinue)) {
        $candidate = Join-Path (uv tool dir) 'graphifyy/Scripts/python.exe'
        if (Test-Path $candidate) { $Python = $candidate }
    }
    if (!$Python) { $Python = (Get-Command python).Source }
    & $Python -c 'import graphify'
    if ($LASTEXITCODE) { throw 'Install graphifyy or supply -Python with Graphify installed' }
    & ./checks/Progress.ps1 | Out-Host
    New-Item -ItemType Directory -Force graphify-out | Out-Null
    [IO.File]::WriteAllText((Join-Path $PWD 'graphify-out/.graphify_python'), $Python)
    [IO.File]::WriteAllText((Join-Path $PWD 'graphify-out/.graphify_root'), $PWD.Path)
    $options = if ($Force) { '--force' }
    & (Get-Content graphify-out/.graphify_python) -X utf8 ./checks/Graph.py $options
    if ($LASTEXITCODE) { throw 'Graphify build failed' }
} finally {
    Pop-Location
}

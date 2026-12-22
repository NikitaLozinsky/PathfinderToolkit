# Use a disconnected runner and real static checker. No game or Bridge in this fixture.
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
$fixture="$repo/artifacts/quality-tests/$([guid]::NewGuid().ToString('N'))"
New-Item -ItemType Directory "$fixture/checks","$fixture/docs" | Out-Null
Copy-Item "$PSScriptRoot/RunToken.ps1","$PSScriptRoot/TokenReport.ps1","$PSScriptRoot/TokenAssertions.ps1" "$fixture/checks"
Copy-Item "$repo/docs/TOKEN.md" "$fixture/docs"
# Resolve the real checker so it reads the project's local indexes.
$checker="$repo/src/Metadata/modcheck.py"
{
    param($Action,$Attempt)
    $target="$fixture/artifacts/token/$Attempt"
    New-Item -ItemType Directory "$target/src","$target/package" | Out-Null
    Copy-Item "$fixture/docs/TOKEN.md" $target
    Copy-Item "$tokenProject/Info.json","$tokenProject/blueprint-ids*.json" "$target/src"
    Copy-Item "$tokenProject/bin/Release/net48/PathfinderToken.dll","$tokenProject/Info.json" "$target/package"
    if ($broken) {
        $file="$target/src/blueprint-ids.json"
        $reg=Get-Content $file -Raw | ConvertFrom-Json
        $reg.objects[0].guid='invalid'
        $reg | ConvertTo-Json -Depth 6 | Set-Content $file
    }
    @{attempt=$Attempt}
}.ToString() | Set-Content "$fixture/checks/Token.ps1"
{
    param($SaveId,$TokenAttempt,$Evidence,[switch]$Control,$ExpectedCount)
    if ($Control) {return}
    throw 'ASSERT simulated in-game failure'
}.ToString() | Set-Content "$fixture/checks/SaveCycle.ps1"
$tokenProject="$repo/src/Token"
dotnet build "$tokenProject/Token.csproj" -c Release --nologo > "$fixture/build.log"
if ($LASTEXITCODE) {throw 'Build failed'}
& {
    function Get-Process {param($Name,$ErrorAction)}
    function py { & py.exe -B $checker @($args[2..4]); $global:LASTEXITCODE=$LASTEXITCODE }
    function dotnet {$global:LASTEXITCODE=0}
    foreach ($broken in $true,$false) {
        $id=[guid]::NewGuid().ToString('N')
        try {& "$fixture/checks/RunToken.ps1" -ModCheck -SaveId ('A'*64) -ScenarioId $id}
        catch {if ($_.Exception.Message -notlike 'assertion_failed*') {throw}}
        $report=Get-Content "$fixture/artifacts/scenario/$id/attempt-1/report.json" -Raw | ConvertFrom-Json
        if (!$report.cleanup -or $report.status -ne 'assertion_failed') {throw 'Invalid status'}
        if ($broken) {
            if ($report.validation.step -ne 'static' -or 'GUID_INVALID' -notin $report.validation.issues) {throw 'Invalid GUID accepted'}
        } elseif ($report.validation.step -ne 'grant' -or $report.error -notlike '*in-game failure') {throw 'Step lost'}
    }
}
'PASS GUID gate and grant failure attribution'

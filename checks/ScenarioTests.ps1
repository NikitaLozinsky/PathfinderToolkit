$ErrorActionPreference='Stop'
. "$PSScriptRoot/TokenAssertions.ps1"
. "$PSScriptRoot/TokenReport.ps1"
function Assert-Failure([scriptblock]$Block,[string]$Message) {
    try {& $Block|Out-Null}
    catch {if ($_.Exception.Message -notmatch $Message) {throw};return}
    throw "Expected failure $Message"
}
$sample=[pscustomobject]@{tokenCount=1;tokenStacks=@(1)}
Assert-TokenCount $sample 1
$red=Test-NegativeCase $sample
if ($red.status -ne 'assertion_failed' -or $red.actual -ne 1 -or $red.expected -ne 2) {throw 'Expected 2 vs 1'}
Assert-Failure {Assert-TokenCount @{tokenCount=1;tokenStacks=@(1,1)} 1} 'stack sizes'
Assert-Failure {Assert-TokenCount @{tokenCount=1;tokenStacks=@(2)} 1} 'stack sizes'
Assert-Failure {Assert-TokenCount @{tokenCount=0} 0} 'stack sizes'
$test=Join-Path (Split-Path $PSScriptRoot) "artifacts/scenario-tests/$([guid]::NewGuid().ToString('N'))"
New-Item -ItemType Directory "$test/checks","$test/artifacts/bridge","$test/evidence"|Out-Null
Copy-Item "$PSScriptRoot/SaveCycle.ps1","$PSScriptRoot/TokenGate.ps1","$PSScriptRoot/TokenAssertions.ps1" "$test/checks"
# Simulate cancellation inside the session without touching the game.
{
    $library=$PSScriptRoot
    $profileRoot=$PSScriptRoot
    function Get-SlotInfo($Path,[switch]$WithPlayer) {
        @{status='indexed';id=('A'*64);Type='Manual'}
    }
    function Assert-TokenDependency($Path) {
        if ($Path -cne (Join-Path $PSScriptRoot (('A'*64)+'.zks'))) {throw 'Unexpected test copy'}
    }
}.ToString()|Set-Content "$test/checks/Saves.ps1"
{
    param($Action,$SaveId,$TokenAttempt,$StaleAttempt)
    $Action|Add-Content "$PSScriptRoot/actions"
    if ($Action -eq 'start') {
        '{"key":"fixture"}'|Set-Content "$PSScriptRoot/../artifacts/bridge/run.json"
        New-Item -ItemType File "$PSScriptRoot/../CANCEL"|Out-Null
    }
}.ToString()|Set-Content "$test/checks/Bridge.ps1"
Assert-Failure {& "$test/checks/SaveCycle.ps1" -Control -Evidence "$test/evidence" -SaveId ('A'*64)} 'CANCELLED'
if (((Get-Content "$test/checks/actions") -join ',') -ne 'start,stop,restore') {throw 'Cancel cleanup missing'}
Assert-Failure {& "$test/checks/SaveCycle.ps1" -Control -Evidence "$test/evidence" -SaveId ('A'*64)} 'CANCELLED'
if (((Get-Content "$test/checks/actions") -join ',') -ne 'start,stop,restore') {throw 'Pending cancel launched another session'}
Assert-Failure {& "$PSScriptRoot/RunToken.ps1" -SaveId ('A'*64) -MaxAttempts 3} 'MaxAttempts'
'PASS 2 vs 1, stack mismatch, cancel and restore, retry bound'

# Replay failures in a standalone copy with no game launcher or real build command.
$fixture="$test/runner"
New-Item -ItemType Directory "$fixture/checks","$fixture/docs"|Out-Null
Copy-Item "$PSScriptRoot/RunToken.ps1","$PSScriptRoot/TokenReport.ps1","$PSScriptRoot/TokenAssertions.ps1" "$fixture/checks"
'fixed plan'|Set-Content "$fixture/docs/TOKEN.md"
{
    param($Action,$Attempt)
    $target=New-Item -ItemType Directory "$PSScriptRoot/../artifacts/token/$Attempt"
    Copy-Item "$PSScriptRoot/../docs/TOKEN.md" $target
    @{attempt=$Attempt}
}.ToString()|Set-Content "$fixture/checks/Token.ps1"
{
    param($SaveId,[switch]$Control,$Evidence,$TokenAttempt,$ExpectedCount)
    if ($Control) {return}
    $SaveId|Add-Content "$PSScriptRoot/inputs"
    if ($ExpectedCount -eq 2) {Assert-TokenCount @{tokenCount=1;tokenStacks=@(1)} $ExpectedCount}
    throw 'Timeout waiting for area_ready'
}.ToString()|Set-Content "$fixture/checks/SaveCycle.ps1"
& {
    function Get-Process {param($Name,$ErrorAction)}
    function dotnet {$global:LASTEXITCODE=0}
    $source='B'*64
    Assert-Failure {& "$fixture/checks/RunToken.ps1" -SaveId $source -MaxAttempts 2} 'infrastructure_failed'
    Assert-Failure {& "$fixture/checks/RunToken.ps1" -SaveId $source -MaxAttempts 2 -Negative} 'assertion_failed'
    $results=Get-ChildItem "$fixture/artifacts/scenario/*/index.json"|ForEach-Object {Get-Content $_ -Raw|ConvertFrom-Json}
    $fail=$results|Where-Object status -eq 'infrastructure_failed'
    $negative=$results|Where-Object status -eq 'assertion_failed'
    if ($fail.attempts.Count -ne 2 -or $negative.attempts.Count -ne 1 -or
        $negative.attempts[0].expected -ne 2 -or $negative.attempts[0].actual -ne 1 -or
        ((Get-Content "$fixture/checks/inputs") -join '') -cne ($source*3)) {throw 'Failure tracking or retry policy'}
}
'PASS two transient failures retained, same input, assertion stops after one attempt'
# Verify exception fingerprinting unwraps Owlcat Logger.Log_Patch0 so distinct Default exceptions do not collide.
$logDir="$test/log-check"
New-Item -ItemType Directory $logDir|Out-Null
''|Set-Content "$logDir/Player.log"
''|Set-Content "$logDir/Log.txt"
@(
    '[10,0 - Default]: Exception occured!'
    'MonoMod.Utils.DynamicMethodDefinition.Owlcat.Runtime.Core.Logging.Logger.Log_Patch0(x)'
    'Kingmaker.Foo.Bar() (at :0)'
    ''
    '[11,0 - Default]: Exception occured!'
    'MonoMod.Utils.DynamicMethodDefinition.Owlcat.Runtime.Core.Logging.Logger.Log_Patch0(x)'
    'PathfinderToken.Entry.Broken() (at :0)'
)|Set-Content "$logDir/GameLogFull.txt"
$fps=@(Get-LogExceptions $logDir)
if ($fps.Count -ne 2 -or $fps[0] -eq $fps[1] -or $fps[0] -notmatch 'Kingmaker\.Foo\.Bar' -or $fps[1] -notmatch 'PathfinderToken\.Entry\.Broken') {
    throw "Exception fingerprint collision: $($fps -join ' | ')"
}
'PASS distinct wrapped exceptions stay distinguishable'

$ErrorActionPreference='Stop'
. "$PSScriptRoot/RecipeSteps.ps1"
$repo=Split-Path $PSScriptRoot
$RecipeDir="$repo/artifacts/recipes/preflight/$([guid]::NewGuid().ToString('N'))/attempt-1"
New-Item -ItemType Directory $RecipeDir|Out-Null
$RecipeDeadline=[datetime]::UtcNow.AddMinutes(1)
function Test-Reply($Reply,$Field,$Expected,[string]$Failure) {
    $plan=@{recipe=@{steps=@(
        @{id='read';op='inspect'},
        @{id='compare';op='assert';from='read';field=$Field;expected=$Expected},
        @{id='end';op='assert';from='read';field='party.count';expected=2}
    )}}
    $report=@{checks=@()}
    $script:calls=0
    try {Invoke-RecipeSteps $plan $report {$script:calls++; $Reply}}
    catch {
        if (!$Failure -or !$_.Exception.Message.StartsWith($Failure)) {throw}
        if ($report.checks.Count -gt 2) {throw 'Continued after failure'}
        return
    }
    if ($Failure -or $script:calls -ne 1 -or $report.checks.Count -ne 3) {throw "Unexpected result: $Failure"}
}
$ok=@{state='area_ready';money=0;party=@('hero','friend');area='a'}
Test-Reply $ok money 0
Test-Reply $ok area 'b' 'ASSERT compare'
Test-Reply $ok heroId 'hero' 'Missing or invalid field'
Test-Reply $ok party.count 3 'ASSERT compare'
Test-Reply @{state='offline'} money 0 'Expected area_ready, got offline'
$RecipeDeadline=[datetime]::UtcNow.AddSeconds(-1)
Test-Reply $ok money 0 'Recipe timeout'
New-Item -ItemType File "$RecipeDir/../CANCEL"|Out-Null
Test-Reply $ok money 0 'CANCELLED'
'PASS snapshot reuse, zero, missing field, first failed step, loss, timeout, cancellation'

# Exercise the real load loop and finally block against an isolated fake bridge.
foreach ($mode in 'cancel','exit','wrong-adapter') {
    $test="$RecipeDir/$mode"
    New-Item -ItemType Directory "$test/checks","$test/artifacts/bridge","$test/run/attempt-1" | Out-Null
    Copy-Item "$PSScriptRoot/SaveCycle.ps1","$PSScriptRoot/TokenGate.ps1","$PSScriptRoot/RecipeSteps.ps1" "$test/checks"
    {
        $profileRoot=$library=$PSScriptRoot
        function Get-SlotInfo($Path,[switch]$WithPlayer) {
            @{status='indexed';id=('A'*64);Type='Manual'}
        }
    }.ToString()|Set-Content "$test/checks/Saves.ps1"
    {
        param($Action,$SaveId,$TokenAttempt,$StaleAttempt)
        $Action|Add-Content "$PSScriptRoot/actions"
        $journal="$PSScriptRoot/../artifacts/bridge/run.json"
        if($Action -eq 'start'){
            '{"key":"test","process":77,"hashes":{"PathfinderBridge.dll":"test"}}'|Set-Content $journal
        }elseif($Action -eq 'load'){
            if($mode -eq 'cancel'){New-Item -ItemType File "$PSScriptRoot/../run/CANCEL"|Out-Null}
            '{"state":"loading","version":1,"hash":"test","pid":77,"adapter":"WotR"}'
        }elseif($Action -eq 'status'){
            if((Get-Content "$PSScriptRoot/actions") -contains 'load'){'{"state":"offline","reason":"exit"}'}
            else{
                $adapter=if($mode -eq 'wrong-adapter'){'Kingmaker'}else{'WotR'}
                @{state='menu_ready';isolated=$true;adapter=$adapter;build='test';game='test';pid=77;hash='test';version=1;slots=1;capabilities=@('load','inspect')}|ConvertTo-Json -Compress
            }
        }
    }.ToString()|Set-Content "$test/checks/Bridge.ps1"
    $expected=@{cancel='CANCELLED';exit='Expected area_ready, got offline';'wrong-adapter'='Bridge identity mismatch'}[$mode]
    try{
        & "$test/checks/SaveCycle.ps1" -ReadOnly -SaveId ('A'*64) -RecipePlan @{saveId='A'*64} -RecipeReport @{} -RecipeDir "$test/run/attempt-1" -RecipeDeadline ([datetime]::UtcNow.AddMinutes(1))
        throw 'Expected rejection'
    }catch{if(!$_.Exception.Message.StartsWith($expected)){throw}}
    $actions=(Get-Content "$test/checks/actions") -join ','
    if(!$actions.EndsWith('stop,restore') -or $actions -match 'inspect|grant|save' -or ($mode -eq 'wrong-adapter' -and $actions.Contains('load'))){throw "Unsafe sequence $actions"}
}
'PASS cancellation during load, process loss, wrong adapter and cleanup'

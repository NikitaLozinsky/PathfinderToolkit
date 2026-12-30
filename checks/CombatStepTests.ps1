# Offline transport controls. Real acceptance still requires isolated WotR.
$ErrorActionPreference='Stop'
. "$PSScriptRoot/RecipeSteps.ps1"
. "$PSScriptRoot/CombatSteps.ps1"
$repo=Split-Path $PSScriptRoot
$script:v2Run=@{key='abc';process=42}
$script:v2SaveId='save'
$script:v2Area='area'
$script:RecipeDeadline=[datetime]::UtcNow.AddSeconds(30)
$root="$repo/artifacts/combat/transport-$([guid]::NewGuid().ToString('N'))"
$journal="$root/run.json"
$bridge={
    param($Command,$Arg)
    if ($Command -ne 'combat_trace' -or ($Arg|ConvertFrom-Json).op -ne 'close') {throw 'Not a recorder shutdown'}
    $script:stops++
    @{combat='{"closed":"closed"}'}|ConvertTo-Json
}
function Send-V2($Op,$Raw) {
    $q=$Raw|ConvertFrom-Json
    Test-RecipeDeadline
    if ($Op -eq 'ability.use') {
        $script:uses++
        $script:id=$q.actionId
        if ($script:id -cne (Get-Content "$RecipeDir/action.json" -Raw|ConvertFrom-Json).actionId) {throw 'ID not persisted'}
        if ($case -eq 'cancel') {[IO.File]::WriteAllText("$RecipeDir/../CANCEL","cancel")}
        throw 'Broken pipe'
    }
    if ($Op -ne 'combat_trace') {throw "Unexpected $Op"}
    $response=switch ($q.op) {
        open {@{ok=$true;state=@{ok=$true;guard='pre';session='abc';pid=42;save='save';area='area';mode='Default'}}}
        result {
            $receipt=if ($case -ne 'unknown') {@{actionId=$script:id;status='finished';result='Success'}}
            @{trace=$q.trace;action=$receipt;closed='closed';state=@{frame=5}}
        }
        page {@{trace=$q.trace;closed='closed';session='abc';cursor=0;next=0;last=0;events=@()}}
        default {throw 'Bad request'}
    }
    @{isolated=$true;combat=($response|ConvertTo-Json -Depth 7 -Compress)}
}
foreach ($case in 'recover','unknown','cancel') {
    $script:RecipeDir="$root/$case/attempt"
    New-Item -ItemType Directory $RecipeDir -Force|Out-Null
    $v2Run|ConvertTo-Json|Set-Content $journal
    $script:uses=$script:stops=0
    $report=@{}
    $evidence=@{}
    $err=$null
    try {Invoke-CombatCast @{} @{kind='fire'} $evidence $report}
    catch {$err=$_.Exception.Message}
    if ($uses -ne 1 -or $report.actionId -cne $script:id -or $evidence.transport -ne 'Broken pipe') {throw "Unconfirmed single order $case $err"}
    switch ($case) {
        recover {if ($err -or $report.command -ne 'finished' -or $stops -or $evidence.after.frame -ne 5) {throw "Recovery $err"}}
        unknown {if ($err -notlike 'Action outcome unknown*' -or $stops -ne 1) {throw "Uncertain $err"}}
        cancel {if ($err -ne 'CANCELLED' -or $stops -ne 1) {throw "Cancel $err $($evidence.transport)"}}
    }
    "PASS $case orders=$uses forcedStop=$stops"
}

param(
    [Parameter(Mandatory)][ValidatePattern('^[A-F0-9]{64}$')][string]$SaveId,
    [ValidateSet('party-cli','hero-cli','party-mcp','hero-mcp','negative','cancel','token')]
    [string[]]$Cases=@('party-cli','hero-cli','negative','party-mcp','hero-mcp','cancel','token')
)
$ErrorActionPreference='Stop'
. "$PSScriptRoot/Saves.ps1"
. "$PSScriptRoot/McpTestClient.ps1"
$repo=Split-Path $PSScriptRoot
$dll="$repo/src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll"
$entry=@{command='dotnet';args=@($dll,'--repo',$repo)}
$dir="$repo/artifacts/recipes/live-$([guid]::NewGuid().ToString('N'))"
$slot=Get-SlotInfo "$library/$SaveId.zks" -WithPlayer
if ($slot.status -ne 'indexed' -or $slot.id -cne $SaveId -or !$slot.heroId) {throw 'Invalid copy'}
if ((Get-Process Wrath,Kingmaker -ErrorAction SilentlyContinue) -or (Test-Path "$repo/artifacts/bridge/run.json")) {throw 'Game or journal busy'}
New-Item -ItemType Directory $dir |Out-Null
Write-Host "Evidence $dir"
$bridgeHash=(Get-FileHash "$repo/src/Bridge/bin/Release/net48/PathfinderBridge.dll").Hash
$baseline=Get-CloudEvidence
$plans=@{}
foreach($key in 'party-size','hero-area'){
    $req=Get-Content "$repo/recipes/requests/$key.json" -Raw |ConvertFrom-Json -AsHashtable
    $req.saveId=$SaveId
    $req.scenario='recipe'
    $req.owner='stage8'
    $req.timeoutSeconds=600
    if($key -eq 'party-size'){$req.values['count']=$slot.party.Count}
    else{$req.values.hero=$slot.heroId;$req.values.location=$slot.Area}
    $plans[$key]=$req
}
$plans|ConvertTo-Json -Depth 8|Set-Content "$dir/expectations.json"
$observed=@{}
function Invoke-StageTool($Name,$Params) {
    if ($useMcp) {$reply=Call-Tool $client $Name $Params}
    else {$reply=dotnet $dll --repo $repo cli $Name ($Params|ConvertTo-Json -Compress -Depth 10)|ConvertFrom-Json -Depth 20}
    if (!$reply.ok) {throw "$Name $($reply.error.code) $($reply.error.message)"}
    $reply.data
}
foreach($case in $Cases){
    $useMcp=$case -in 'party-mcp','hero-mcp','cancel'
    $client=$null
    $key=if($case.StartsWith('hero')){'hero-area'}else{'party-size'}
    $expected=switch($case){'negative'{'assertion_failed'} 'cancel'{'cancelled'} default{'passed'}}
    $request=$plans[$key]|ConvertTo-Json -Depth 8|ConvertFrom-Json -AsHashtable
    if($case -eq 'negative'){$request.values['count']++}
    if($case -eq 'token'){$request=@{scenario='token';saveId=$SaveId;owner='stage8'}}
    $request.requestKey='accept-'+[guid]::NewGuid().ToString('N')
    try {
        if($useMcp){$client=Open-ConfiguredMcp}
        if($case -ne 'token'){
            $request.preview=$true
            $preview=Invoke-StageTool pfkit_run $request
            if(!$preview.fingerprint -or $preview.runId){throw 'Preview failed'}
            $request.Remove('preview')
        }
        $run=Invoke-StageTool pfkit_run $request
        $id=$run.runId
        if (!$id -or $run.reused){throw 'Expected an independent run'}
        Write-Host "$case $id"
        $run |ConvertTo-Json |Set-Content "$dir/$case.start.json"
        $cut=$false
        $cancel=$false
        $end=[datetime]::UtcNow.AddMinutes(30)
        do {
            if([datetime]::UtcNow -gt $end){throw "Observation timeout $id"}
            $status=Invoke-StageTool pfkit_wait @{runId=$id;timeoutSeconds=5}
            if($status.status -ne 'running'){break}
            if($status.currentPhase -eq 'recipe'){
                if($case -eq 'party-mcp' -and !$cut){
                    Close-Mcp $client -HardKill
                    $client=Open-ConfiguredMcp
                    $again=Invoke-StageTool pfkit_run $request
                    if(!$again.reused -or $again.runId -cne $id -or $again.pid -ne $run.pid){throw 'Replay started a second process'}
                    $cut=$true
                }
                if($case -eq 'cancel' -and !$cancel){
                    $events="$repo/artifacts/bridge/$((Get-Content "$repo/artifacts/scenario/$id/attempt-1/recipe.key" -Raw).Trim())/events.jsonl"
                    if((Test-Path $events) -and (Select-String -LiteralPath $events -SimpleMatch '"command":"load"' -Quiet)){
                        $ack=Invoke-StageTool pfkit_cancel @{runId=$id;owner=$request.owner}
                        $cancel=$ack.cancelRequested
                    }
                }
            }
        }while($true)
        $rep=Invoke-StageTool pfkit_report @{runId=$id}
        $rep|ConvertTo-Json -Depth 16|Set-Content "$dir/$case.report.json"
        if($rep.status -ne $expected -or !$rep.cleanup -or $status.status -ne $expected) {throw "$case $id $($rep.status) $($rep.error)"}
        if($case -eq 'negative' -and ($rep.checks[-1].id -ne 'check-count' -or $rep.checks[-1].actual -ne $slot.party.Count -or $rep.checks[-1].expected -ne $slot.party.Count+1)){throw 'Unexpected assertion'}
        if($case -eq 'party-mcp' -and !$cut){throw 'Disconnect not tested'}
        if($case -eq 'cancel' -and !$cancel){throw 'Cancellation not acknowledged'}
        if($case -ne 'token'){
            if($rep.build.hash -ne $bridgeHash){throw 'Bridge binary changed'}
            if ($expected -eq 'passed'){
                $result=($rep.checks |Select-Object id,op,field,expected,actual,status|ConvertTo-Json -Compress)
                if($observed.ContainsKey($key) -and $observed[$key] -cne $result){throw "Result mismatch $key"}
                $observed[$key]=$result
            }
        }
        if ((Test-Path "$repo/artifacts/bridge/run.json") -or (Test-Path "$env:WOTR_PATH/Mods/PathfinderBridge") -or
            (Test-Path "$env:WOTR_PATH/Mods/PathfinderToken") -or (Get-Process Wrath -ErrorAction SilentlyContinue) -or
            (Get-CloudEvidence).Hash -ne $baseline.Hash -or (Get-FileHash "$library/$SaveId.zks").Hash -ne $SaveId) {throw 'Restoration incomplete'}
        [ordered]@{id=$id;case=$case;status=$rep.status;cleanup=$rep.cleanup;disconnect=$cut;cancel=$cancel;hash=$bridgeHash}|ConvertTo-Json -Compress|Add-Content "$dir/results.jsonl"
        Write-Host "PASS $case $id $($rep.status)"
    } finally {if($client){Close-Mcp $client}}
}

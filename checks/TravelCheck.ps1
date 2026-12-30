# Run from the repository root against an isolated SaveCycle -ReadOnly -Drive route session.
$ErrorActionPreference='Stop'
$run=Get-Content artifacts/bridge/run.json -Raw|ConvertFrom-Json
if ($run.adapter -ne 'WotR' -or $run.drive -ne 'route') {throw 'Expected WotR route'}
$dir="artifacts/bridge/$($run.key)"
$origin=(Get-Content "$dir/ready.json" -Raw|ConvertFrom-Json).area
$mcp='src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll'
function Invoke-TravelCheck($name,$area=$origin,$fields=@{},$expected='ok',[switch]$Cli,
    $id=[guid]::NewGuid().ToString('N'),[switch]$DropFirstReply) {
    $payload=@{session=$run.key;area=$area;actionId=$id}+$fields
    $request=@{jsonrpc='2.0';id=1;method='tools/call';params=@{name=$name;arguments=$payload}}|ConvertTo-Json -Depth 6 -Compress
    $until=[datetime]::UtcNow.AddSeconds(205)
    Write-Host "$name $id"
    if ($DropFirstReply) {
        $request | dotnet $mcp | Out-Null
        if ($LASTEXITCODE) {throw 'First client failed'}
        Start-Sleep -Milliseconds 600
        $log="$env:LOCALAPPDATA/PathfinderToolkit/Control/$($run.key)/actions.jsonl"
        $accepted=Get-Content $log | ConvertFrom-Json | Where-Object {$_.actionId -eq $id -and $_.status -eq 'accepted'}
        if (@($accepted).Count -ne 1) {throw 'First client did not reach the game'}
    }
    do {
        if ($Cli) {$result=dotnet $mcp cli $name ($payload|ConvertTo-Json -Compress)|ConvertFrom-Json}
        else {$result=($request|dotnet $mcp|ConvertFrom-Json).result.structuredContent}
        if (!$result.ok -and $result.error.code -notin 'control_unavailable','unknown') {throw ($result|ConvertTo-Json -Compress)}
        if ($result.ok -and $result.data.status -ne 'running') {
            $v=$result.data
            if ($v.status -ne $expected) {throw ($v|ConvertTo-Json -Depth 6 -Compress)}
            if ($name -eq 'rest') {
                $again=dotnet $mcp cli $name ($payload|ConvertTo-Json -Compress)|ConvertFrom-Json
                $events=Get-Content "$env:LOCALAPPDATA/PathfinderToolkit/Control/$($run.key)/actions.jsonl" | ConvertFrom-Json | Where-Object actionId -eq $id
                if (!$again.data.data.rested -or ($events.status -join ',') -ne 'accepted,ok') {throw 'Rest replay failed'}
            }
            return $v.data
        }
        Start-Sleep -Milliseconds 900
    } while ([datetime]::UtcNow -lt $until)
    throw "Unconfirmed $name $id"
}
function Test-TransitionPause([string]$Destination='e64ea961b32088948a211ebf28eaf3cd') {
    $exits=Invoke-TravelCheck area_exits
    $exit=$exits.exits | Where-Object destination -eq $Destination | Select-Object -First 1
    if (!$exit) {throw 'No exit to requested area'}
    $trip=[guid]::NewGuid().ToString('N')
    $out=Invoke-TravelCheck area_enter $origin @{instance=$exit.instance;destination=$Destination} -id $trip
    $out|ConvertTo-Json -Compress|Write-Host
    if ($out.transitionId -ne $trip -or $out.area -ne $Destination -or !$out.paused -or $out.pauseSource -cne 'TeleportParty') {
        throw 'Missing load pause provenance'
    }
    if ((Invoke-TravelCheck area_exits $Destination @{} blocked) -ne 'paused') {throw 'Expected paused area_exits'}
    $fields=@{transitionId=$trip}
    $wrong=Invoke-TravelCheck resume_after_transition $Destination @{transitionId=[guid]::NewGuid().ToString('N')} blocked
    $stale=Invoke-TravelCheck resume_after_transition $origin $fields blocked
    if ($wrong.reason -ne 'wrong_transition' -or $stale.reason -ne 'scene_changed' -or !$wrong.paused -or !$stale.paused) {
        throw 'Stale context was not refused'
    }
    $id=[guid]::NewGuid().ToString('N')
    $result=Invoke-TravelCheck resume_after_transition $Destination $fields -id $id -DropFirstReply
    if ($result.transitionId -ne $trip -or !$result.before -or $result.after -ne $false) {throw 'Resume not confirmed'}
    $again=Invoke-TravelCheck resume_after_transition $Destination $fields -id $id
    $completed=Invoke-TravelCheck resume_after_transition $Destination $fields blocked
    $list=Invoke-TravelCheck area_exits $Destination
    $log="$env:LOCALAPPDATA/PathfinderToolkit/Control/$($run.key)/actions.jsonl"
    $events=Get-Content $log|ConvertFrom-Json|Where-Object actionId -eq $id
    if ($again.after -ne $false -or $completed.reason -ne 'not_paused' -or ($events.status -join ',') -ne 'accepted,ok' -or
        $list.from -ne $Destination -or $list.returnArea -ne $origin -or !$list.exits.Count) {throw 'Replay or area_exits failed'}
    Write-Host "PASS $trip resume $id $($out.pauseSource), dropped reply, stale context, single resume, exits=$($list.exits.Count)"
}
function Test-Camp {
    $camp=Invoke-TravelCheck camp -Cli
    if ($camp.rested -or !$camp.campId) {throw 'Invalid camp'}
    $stop=Invoke-TravelCheck cancel_camp $origin @{campId=$camp.campId} interrupted
    if ($stop.rested -ne $false) {throw 'Cancelled rest counted'}
    Start-Sleep 2
    $camp=Invoke-TravelCheck camp
    $result=Invoke-TravelCheck rest $origin @{campId=$camp.campId}
    if (!$result.rested -or $result.hours -le 0 -or $result.result -ne 'Success') {throw 'Rest not confirmed'}
    $result
}
function Test-Travel([string]$Destination) {
    $list=Invoke-TravelCheck area_exits -Cli
    $exit=$list.exits|Where-Object destination -eq $Destination|Select-Object -First 1
    if (!$exit) {throw 'Requested exit not found'}
    $bad=Invoke-TravelCheck area_enter $origin @{instance='missing';destination=$Destination} blocked
    if ($bad -ne 'exit_unavailable') {throw 'Missing exit not rejected'}
    $out=Invoke-TravelCheck area_enter $origin @{instance=$exit.instance;destination=$Destination}
    if ($out.from -ne $origin -or $out.area -ne $Destination -or $out.area -eq $origin) {throw 'Wrong arrival'}
    $out
    $status=Invoke-TravelCheck pfkit_control $out.area @{operation='status'}
    if ($status.reason -eq 'paused' -and $out.pauseSource -ceq 'TeleportParty') {
        Invoke-TravelCheck resume_after_transition $out.area @{transitionId=$out.transitionId}
    } elseif ($status.reason) {throw "Arrival blocked: $($status.reason)"}
    $list=Invoke-TravelCheck area_exits $out.area
    $back=$list.exits|Where-Object destination -eq $origin|Select-Object -First 1
    if (!$back -or $list.returnArea -ne $origin) {throw 'No return exit'}
    $return=Invoke-TravelCheck area_return $out.area @{instance=$back.instance;destination=$origin} -Cli
    if ($return.from -ne $Destination -or $return.area -ne $origin) {throw 'Wrong return'}
    $return
}

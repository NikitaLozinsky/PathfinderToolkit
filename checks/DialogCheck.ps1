param([Parameter(Mandatory)][ValidateSet('keep','break')][string]$Branch)
$ErrorActionPreference='Stop'
$r=Get-Content artifacts/bridge/run.json -Raw|ConvertFrom-Json
if ($r.drive -ne 'lab' -or $r.adapter -ne 'WotR') {throw 'Requires WotR lab'}
$dir="artifacts/bridge/$($r.key)"
$area=(Get-Content "$dir/ready.json" -Raw|ConvertFrom-Json).area
$mcp='src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll'
$log="$env:LOCALAPPDATA/PathfinderToolkit/Control/$($r.key)/actions.jsonl"
function Invoke-DialogCheck($name,$fields,[switch]$Cli,[switch]$Drop,[string]$Blocked) {
    $id=[guid]::NewGuid().ToString('N')
    $a=[ordered]@{session=$r.key;area=$area;actionId=$id}
    foreach($k in $fields.Keys){$a[$k]=$fields[$k]}
    $payload=$a|ConvertTo-Json -Compress
    if ($Drop) {
        $pipe=[IO.Pipes.NamedPipeServerStream]::new("pfkit-"+$r.key,[IO.Pipes.PipeDirection]::InOut,1,[IO.Pipes.PipeTransmissionMode]::Byte,([IO.Pipes.PipeOptions]::CurrentUserOnly -bor [IO.Pipes.PipeOptions]::Asynchronous))
        try {
            if (!$pipe.WaitForConnectionAsync().Wait(6000)){throw 'No connection'}
            $line=@{version=1;adapter='WotR';id=[guid]::NewGuid().ToString('N');command='control';arg="2|lab|$($r.saveId)|$name|$payload"}|ConvertTo-Json -Compress
            $pipe.Write([Text.Encoding]::UTF8.GetBytes($line+[char]10))
            Start-Sleep -Milliseconds 800
        } finally {$pipe.Dispose()}
        if (!(Select-String -Path $log -SimpleMatch $id)) {throw 'Request not received before disconnect'}
    }
    $until=[datetime]::UtcNow.AddSeconds(55)
    do {
        if ($Cli) {$result=dotnet $mcp cli $name $payload|ConvertFrom-Json}
        else {
            $req=@{jsonrpc='2.0';id=1;method='tools/call';params=@{name=$name;arguments=$a}}|ConvertTo-Json -Depth 8 -Compress
            $result=($req|dotnet $mcp|ConvertFrom-Json).result.structuredContent
        }
        if(!$result.ok){throw ($result|ConvertTo-Json -Depth 7 -Compress)}
        $v=$result.data
        if ($v.status -ne 'running') {break}
        Start-Sleep -Milliseconds 250
    } while ([datetime]::UtcNow -lt $until)
    Write-Host "$name $id $($v.status) $($v.data.cue) $($v.data.answers.Count)"
    if ($Blocked -and $v.status -eq 'blocked' -and $v.data -eq $Blocked) {return}
    if ($Blocked -or $v.status -ne 'ok') {throw ($v|ConvertTo-Json -Depth 5 -Compress)}
    if ($Drop) {
        $events=Get-Content $log | ConvertFrom-Json | Where-Object actionId -eq $id
        if (($events.status -join ',') -ne 'accepted,ok') {throw 'Choice repeated or unconfirmed'}
    }
    $v.data
}
$units=Invoke-DialogCheck pfkit_control @{operation='units'} -Cli
$npc=@($units.units|Where-Object guid -eq 'a352873d37ec6c54c9fa8f6da3a6b3e1')
if ($npc.Count -ne 1) {throw "Expected Arueshalae, got $($npc.Count)"}
$who=[ordered]@{instance=$npc[0].instance;dialog='a718e45e4ea8f8a45acde516d72b6584'}
$target='110f4150cd4aeba469b20663a386d581'
$keep='b4b37a1b45240cf4c9ac52eade66c35a'
$end='7cdc65d66f8eea045a6021406739f10d'
$open=Invoke-DialogCheck dialog_open $who -Cli
if ($target -notin $open.answers) {throw 'Missing initial answer'}
$wrong=[ordered]@{instance=$who.instance}
$wrong.dialog='00000000000000000000000000000001'
Invoke-DialogCheck dialog_state $wrong -Blocked dialog_changed
$first=$who+[ordered]@{cue=$open.cue;answer=$target}
$mid=Invoke-DialogCheck dialog_select $first -Drop
if ($mid.cue -ne 'da57f021a3e1e34408f263d141cdb073' -or $keep -notin $mid.answers -or $end -notin $mid.answers) {throw 'Unexpected branch'}
Invoke-DialogCheck dialog_select $first -Blocked cue_changed
$choice=if ($Branch -eq 'keep') {$keep} else {$end}
$next=Invoke-DialogCheck dialog_select ($who+[ordered]@{cue=$mid.cue;answer=$choice}) -Cli
$after=Invoke-DialogCheck dialog_state $who
if (!$after.active -or $after.cue -ne $next.cue -or (($target -in $after.answers) -ne ($Branch -eq 'keep'))) {throw 'Unexpected outcome'}
if ($Branch -eq 'break') {
    Invoke-DialogCheck dialog_select ($who+[ordered]@{cue=$after.cue;answer=$target}) -Blocked answer_unavailable
}
$closed=Invoke-DialogCheck dialog_close ($who+[ordered]@{cue=$after.cue})
if ($closed.active) {throw 'Still active'}
"PASS $Branch $($r.key)"

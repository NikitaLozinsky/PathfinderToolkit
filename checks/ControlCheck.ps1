param([switch]$Cave)
$ErrorActionPreference='Stop'
$r=Get-Content artifacts/bridge/run.json -Raw|ConvertFrom-Json
$dir="artifacts/bridge/$($r.key)"
if ($r.drive -ne 'lab') {throw 'Requires a live lab session'}
$area=(Get-Content "$dir/ready.json" -Raw|ConvertFrom-Json).area
function Invoke-Drive($name,$fields=@{},$id=[guid]::NewGuid().ToString("N")) {
 $a=@{session=$r.key;area=$area;actionId=$id}+$fields
 $req=@{jsonrpc="2.0";id=1;method="tools/call";params=@{name=$name;arguments=$a}}|ConvertTo-Json -Depth 8 -Compress
 $reply=$req|dotnet src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll|ConvertFrom-Json
 $result=$reply.result.structuredContent
 if(!$result.ok){throw ($reply|ConvertTo-Json -Depth 7 -Compress)}
 $result.data
}
$id=[guid]::NewGuid().ToString('N')
$payload=[ordered]@{session=$r.key;area=$area;actionId=$id;operation="cancel"}|ConvertTo-Json -Compress
$log="$env:LOCALAPPDATA/PathfinderToolkit/Control/$($r.key)/actions.jsonl"
foreach ($send in $false,$true) {
 $pipe=[IO.Pipes.NamedPipeServerStream]::new("pfkit-"+$r.key,[IO.Pipes.PipeDirection]::InOut,1,[IO.Pipes.PipeTransmissionMode]::Byte,([IO.Pipes.PipeOptions]::CurrentUserOnly -bor [IO.Pipes.PipeOptions]::Asynchronous))
 try {
 if (!$pipe.WaitForConnectionAsync().Wait(6000)){throw "no connection"}
 if($send) {
 $line=@{version=1;adapter='WotR';id=[guid]::NewGuid().ToString('N');command='control';arg="2|lab|$($r.saveId)|pfkit_control|$payload"}|ConvertTo-Json -Compress
 $pipe.Write([Text.Encoding]::UTF8.GetBytes($line+[char]10))
 Start-Sleep -Milliseconds 800
 }
 }finally{$pipe.Dispose()}
 Start-Sleep -Milliseconds 500
 if (!$send -and (Test-Path $log) -and (Select-String -Path $log -SimpleMatch $id)){throw 'Executed before send'}
}
if (@(Select-String -Path $log -SimpleMatch $id).Count -ne 2){throw "missing completion"}
$ok=Invoke-Drive pfkit_control @{operation='cancel'} $id
if ($ok.status -ne 'ok' -or @(Select-String -Path $log -SimpleMatch $id).Count -ne 2){throw 'duplicate'}
if ((Invoke-Drive pfkit_control @{operation='status'} $id).status -ne 'id_conflict'){throw 'conflict'}
foreach($bad in "2|route|$($r.saveId)|pfkit_control|$payload","2|lab|wrong|pfkit_control|$payload","2|lab|$($r.saveId)|pfkit_control|$($payload.Replace($area,'stale'))"){
 $reply=./checks/Bridge.ps1 control -Arg $bad|ConvertFrom-Json
 if (($reply.control|ConvertFrom-Json).status -ne 'blocked'){throw 'missing guard'}
}
"PASS disconnects, replay, conflict, mode, profile, area"
if (!$Cave) {return}
if ($area -ne 'bad465e5404604346bdf71ef50b3299a') {throw 'Requires the cave fixture'}
function Invoke-Action($name,$fields=@{}) {
 $id=[guid]::NewGuid().ToString("N")
 for ($i=0;$i -lt 40;$i++) {
    $v=Invoke-Drive $name $fields $id
    if($v.status -eq 'ok'){return $v.data}
    if($v.status -ne 'running'){throw ($v|ConvertTo-Json -Compress)}
    Start-Sleep -Milliseconds 200
 }
 throw "Unconfirmed $name $id"
}
function Read-Pose { (Invoke-Action pfkit_control @{operation='status'}).camera }
function Assert-Pose($a,$b) {
 foreach($key in 'x','y','z','angle','distance'){
 if($null -eq $a.$key -or $null -eq $b.$key -or [math]::Abs($a.$key-$b.$key) -gt 0.02){throw "Pose mismatch $key $($a.$key) $($b.$key)"}
 }
}
$u=Invoke-Action pfkit_control @{operation='units'}
$instance=($u.units|Where-Object guid -eq '9d0e8767d8ae4536b0667a9cb71644bc').instance
if (($u.units|Where-Object instance -eq $instance).name -notin 'Дозорная','Дозорный','Sentry') {throw 'Unexpected sentry name'}
if (!$instance -or $instance.Count -ne 1) {throw 'Missing or ambiguous sentry'}
$initial=Read-Pose
$initial|ConvertTo-Json -Compress
Invoke-Action camera_focus @{instance=$instance}|ConvertTo-Json -Compress
Invoke-Action camera_rotate @{angle=45}|ConvertTo-Json -Compress
Invoke-Action camera_zoom @{distance=0.1}|ConvertTo-Json -Compress
$start=Read-Pose
$one=Invoke-Action screenshot
if (!(Test-Path -LiteralPath $one.files[0])) {throw 'No screenshot'}
$series=@{instance=$instance;angles=@(0,120,240)}
$a=Invoke-Action screenshot_turntable $series
$b=Invoke-Action screenshot_turntable $series
$a|ConvertTo-Json -Compress -Depth 5
foreach($i in 0..2){Assert-Pose $a.poses[$i] $b.poses[$i]; foreach ($file in $a.files[$i],$b.files[$i]) {if ((Get-Item $file).Length -lt 1000) {throw "Incomplete PNG"}}}
Assert-Pose $start (Read-Pose)
$running=Invoke-Drive screenshot_turntable @{instance=$instance;angles=@(0..11)}
if($running.status -ne 'running'){throw 'Not running'}
Invoke-Action pfkit_control @{operation='cancel'}
Assert-Pose $start (Read-Pose)
Invoke-Action camera_reset|ConvertTo-Json -Compress
Assert-Pose $initial (Read-Pose)
'PASS camera'
function Get-HeroPosition {
    $units=Invoke-Action pfkit_control @{operation='units'}
    $units.units|Where-Object instance -eq $units.hero|Select-Object x,y,z|ConvertTo-Json -Compress
}
$walk=Invoke-Action move_to @{x=119;y=39.8;z=149}
if ($walk.path.Count -lt 2 -or $walk.remaining -gt 0.6) {throw 'No actual movement'}
$id=[guid]::NewGuid().ToString('N')
$point=@{x=111;y=39.3;z=132}
if ((Invoke-Drive move_to $point $id).status -ne 'running') {throw 'Move not started'}
$null=Invoke-Action pfkit_control @{operation='cancel'}
if ((Invoke-Drive move_to $point $id).status -ne 'cancelled') {throw 'Not cancelled'}
$p=Get-HeroPosition
Start-Sleep -Seconds 2
if ($p -ne (Get-HeroPosition)) {throw 'Still moving'}
$near=Invoke-Action move_to_unit @{instance=$instance}
if ($near.path.Count -lt 2 -or $near.remaining -gt 1.9) {throw 'No approach'}
$talk=Invoke-Action interact @{instance=$instance}
if ($talk.dialog -ne 'c3aadf871f4642918b3343fc02d4b39c') {throw 'No greeting'}
if ((Invoke-Drive camera_rotate @{angle=45}).status -ne 'blocked') {throw 'Camera active in dialog'}
'PASS approach, cancel and interact'

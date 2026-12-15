param([Parameter(Mandatory)][int]$First,[Parameter(Mandatory)][int]$Second)
$ErrorActionPreference='Stop'
. "$PSScriptRoot/Saves.ps1"
$root=Join-Path (Split-Path $PSScriptRoot) 'artifacts/bridge'
function Read-Cycle([int]$ProcessId) {
    $files=@(Get-ChildItem "$root/*/run.json" | Where-Object {
        (Get-Content $_ -Raw | ConvertFrom-Json).process -eq $ProcessId
    })
    if ($files.Count -ne 1) {throw 'No unique archived run'}
    $folder=$files[0].DirectoryName
    $run=Get-Content $files[0] -Raw|ConvertFrom-Json
    $events=Get-Content "$folder/events.jsonl"|ForEach-Object {$_|ConvertFrom-Json}
    $area=$events | Where-Object state -eq 'area_ready' | Select-Object -First 1
    if (!$area.isolated -or $area.pid -ne $ProcessId -or !$area.heroId) {throw 'No verified area'}
    $slot=Get-SlotInfo "$library/$($run.saveId).zks" -WithPlayer
    $profile=Join-Path $profileRoot $run.key
    if ($slot.id -ne $run.saveId -or (Get-FileHash "$profile/Manual_1_PFKIT.zks").Hash -ne $slot.id) {throw 'Input changed'}
    foreach ($field in 'heroId','area','gameId','money') {
        if ($area.$field -cne $slot.$field) {throw "Header or player mismatch $field"}
    }
    if (($area.party -join ',') -cne ($slot.party -join ',')) {throw 'Party mismatch'}
    foreach ($log in 'Log.txt','Player.log','GameLogFull.txt') {
        if (Select-String -LiteralPath "$folder/$log" -Pattern 'SAVINGERROR|PathfinderBridge.*(error|exception)|at PathfinderToolkit\.' -Quiet) {
            throw "Inspect $folder/$log"
        }
    }
    $cloud=Get-Content "$folder/cloud-before.json" -Raw |ConvertFrom-Json
    $after=Get-Content "$folder/cloud-after.json" -Raw |ConvertFrom-Json
    if ($cloud.Hash -ne $after.Hash -or (Test-Path "$folder/changed.csv")) {throw 'Originals or cloud differ'}
    if (Import-Csv "$folder/delta.csv" | Where-Object Path -match '(\\PathfinderBridge\\|\.dll$|\\Info\.json$)') {throw 'Unexpected mod change'}
    $saved=$events|Where-Object state -eq 'saved' | Select-Object -Last 1
    [pscustomobject]@{pid=$ProcessId;source=$slot.id;cloud=$cloud.Change;observed=$area;output=$saved.output;profile=$profile}
}
if ($First -eq $Second) {throw 'Cold reload needs distinct process IDs'}
$a=Read-Cycle $First
$b=Read-Cycle $Second
if (!$a.output -or $b.output -or (Get-FileHash (Join-Path $a.profile $a.output)).Hash -ne $b.source -or $b.source -eq $a.source) {throw 'Output mismatch'}
if ($b.observed.money -ne ($a.observed.money+1)) {throw 'Money mismatch'}
foreach ($field in 'heroId','area','gameId','hash') {
    if ($a.observed.$field -cne $b.observed.$field) {throw "Cold reload mismatch $field"}
}
if (($a.observed.party -join ',') -cne ($b.observed.party -join ',')) {throw 'Party changed'}
@($a,$b) | ConvertTo-Json -Depth 5 | Set-Content "$root/cycle-$First-$Second.json"
"PASS $First -> $Second. Money $($a.observed.money) -> $($b.observed.money). Party $($b.observed.party.Count). Cloud $($b.cloud)."

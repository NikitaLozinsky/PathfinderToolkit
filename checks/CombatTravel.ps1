# Attach to SaveCycle -ReadOnly -Drive route on the DrezenCitadel_Level2 fixture.
param([string]$McpDll="$PSScriptRoot/../src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll")
. "$PSScriptRoot/TravelCheck.ps1"
. "$PSScriptRoot/AreaUnits.ps1"
$mcp=(Resolve-Path -LiteralPath $McpDll).Path
$bridge=Join-Path $PSScriptRoot Bridge.ps1
$ready=Get-Content "$dir/ready.json" -Raw|ConvertFrom-Json
$units=Test-AreaUnits $run $ready -SnapshotOnly
$npc=$units.items|Where-Object {!$_.playerFaction -and $_.active}|Select-Object -First 1
if (!$npc) {throw 'No active non-party instance'}
function Read-AreaCombat($Area,$Tag,$Target) {
    $query=@{actor=$ready.heroId}
    if ($Target) {$query.target=$Target}
    $argsJson=@{session=$run.key;area=$Area;actionId=[guid]::NewGuid().ToString('N');query=$query}|ConvertTo-Json -Depth 5 -Compress
    $response=dotnet $mcp cli combat_state $argsJson|ConvertFrom-Json -Depth 16
    if (!$response.ok) {throw ($response|ConvertTo-Json -Depth 4 -Compress)}
    $reply=$response.data
    $reply|ConvertTo-Json -Depth 12|Set-Content "$dir/$Tag.json"
    if ($reply.session -cne $run.key -or $reply.gameId -cne $ready.gameId -or $reply.area -cne $Area -or
        $reply.actor.identity.instance -cne $ready.heroId) {throw 'Invalid actor binding'}
    $reply
}
$initial=Read-AreaCombat $origin 'initial' $npc.instance
if ($initial.target.identity.instance -cne $npc.instance) {throw 'Initial target missing'}
$destination='e64ea961b32088948a211ebf28eaf3cd'
Test-TransitionPause $destination
$stale=Read-AreaCombat $destination 'stale-target' $npc.instance
$valid=Read-AreaCombat $destination 'after-transition' $null
if ($stale.ok -or $stale.reason -cne 'target_missing' -or !$valid.ok -or $valid.generation -le $initial.generation -or
    $valid.generation -ne $stale.generation) {throw "Stale binding or incorrect generation $($stale.reason) $($valid.reason)"}
"PASS $($run.key) generation $($initial.generation) -> $($valid.generation), stale target rejected"

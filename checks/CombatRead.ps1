# Regression for a running isolated Midnight Drive session. This script never sends orders.
param([Parameter(Mandatory)][ValidatePattern('^[A-F0-9]{64}$')][string]$SaveId,
    [string]$McpDll="$PSScriptRoot/../src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll")
$ErrorActionPreference='Stop'
. "$PSScriptRoot/McpClient.ps1"
$repo=Split-Path $PSScriptRoot
$pwsh=(Get-Process -Id $PID).Path
$run=Get-Content "$repo/artifacts/bridge/run.json" -Raw|ConvertFrom-Json
$dir="$repo/artifacts/bridge/$($run.key)"
$ready=Get-Content "$dir/ready.json" -Raw|ConvertFrom-Json
if (!$ready.isolated -or $run.saveId -cne $SaveId -or $ready.area -cne '8c78892604c58f443a8fa522ca99fcfc') {
    throw 'Expected isolated Midnight fixture'
}
function Read-Combat($Query,[string]$Tag) {
    $reply=Invoke-McpTool $client combat_state @{session=$run.key;area=$ready.area;actionId=[guid]::NewGuid().ToString('N');query=$Query}
    if (!$reply.ok) {throw ($reply|ConvertTo-Json -Compress -Depth 5)}
    $reply.data|ConvertTo-Json -Depth 12|Set-Content "$dir/$Tag.json"
    $reply.data
}
$client=Start-McpClient $repo
try {
    $queries=Get-Content "$repo/recipes/combat/midnight-profiles.json" -Raw | ConvertFrom-Json -AsHashtable
    foreach ($q in $queries) {
        $q.expect.save=$SaveId
        $actual=Read-Combat $q "profile-$($q.actorGuid)"
        if (!$actual.ok) {throw ($actual|ConvertTo-Json -Compress -Depth 5)}
    }
    $bad=$queries[0]
    $bad.expect.stats.charisma++
    $bad.expect.equipment.Armor=$null
    $bad.expect.facts.b26dea1fc351b3441a4706b10d250188=0
    $bad.expect.classLevel--
    $wrong=Read-Combat $bad 'mismatch'
    if ($wrong.ok -or $wrong.reason -ne 'profile_mismatch' -or $wrong.mismatch.Count -ne 4) {throw 'Profile mismatch lost'}
    $witch=@{actorGuid=$queries[0].actorGuid}
    $fire=$witch+@{ability='2d81362af43aeac4387a3d4fced489c3';targetGuid='a1b06220efb4f0545a870ce52fadd678'}
    $both=Read-Combat $fire 'variants'
    if ($both.reason -ne 'ability_ambiguous' -or $both.variants.Count -ne 2) {throw 'Expected two sources'}
    $shot=Read-Combat ($fire+@{meta='Selective'}) 'range'
    if ($shot.reason -ne 'movement_required' -or $shot.selected.resource.count -ne 12 -or
        $shot.selected.casterLevel -ne 15 -or [math]::Abs($shot.distance-22.3514) -gt .02 -or
        $shot.unsupported -notcontains 'turn' -or $shot.target.vitals.hp -ne 712) {throw 'Unexpected combat fixture'}
    $duplicate=Read-Combat ($witch+@{targetGuid='0d88d5c310fac90449bfd0714bb9f810'}) 'duplicates'
    if ($duplicate.reason -ne 'target_ambiguous' -or ($duplicate.candidates.instance|Sort-Object -Unique).Count -lt 2) {
        throw 'Ambiguous target selected'
    }
    $wrong=Read-Combat ($witch+@{modId='PathfinderBridge';mvid=[guid]::Empty.ToString()}) 'stale'
    if ($wrong.reason -ne 'mod_mvid_mismatch' -or !$wrong.mod.active) {throw 'Loaded MVID guard missing'}
    $last=Read-Combat ($fire+@{meta='Selective';modId='PathfinderBridge';mvid=$wrong.mod.mvid}) 'reread'
    if ($last.reason -ne $shot.reason -or $last.selected.resource.count -ne $shot.selected.resource.count -or
        $last.frame -le $shot.frame -or $last.generation -ne $shot.generation) {throw 'State changed'}
    "PASS $($run.key) profiles=2 mismatches=4 ambiguous targets and variants, range, unsupported turn, loaded MVID, slots=12"
} finally {Stop-McpClient $client}

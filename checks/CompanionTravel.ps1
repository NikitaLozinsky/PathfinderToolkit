# Start at the headquarters, keep the active group and use an actual exit and map route.
param(
    [Parameter(Mandatory)][string]$SaveId,
    [Parameter(Mandatory)][string]$Package,
    [Parameter(Mandatory)][string]$ExpectedInstance,
    [ValidateSet('road','prepared','absent','reload','stairs')][string]$Step='road',
    [string]$Destination,
    [switch]$CleanLab,
    [string]$Manifest="$PSScriptRoot/../recipes/lantern/LanternWarden.companion.json"
)
$ErrorActionPreference='Stop'
$data=Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json
$registry=Get-Content -LiteralPath (Join-Path (Split-Path $Manifest) $data.registry) -Raw | ConvertFrom-Json
$ids=@{}
foreach ($node in $registry.objects) {$ids[$node.key]=$node.guid}
if ((Get-Content -LiteralPath "$Package/Info.json" -Raw | ConvertFrom-Json).Id -cne $registry.owner) {throw 'Wrong package'}
& "$PSScriptRoot/CompanionRun.ps1" -SaveId $SaveId -Package $Package -CleanLab:$CleanLab -Scenario {
    function Test-StoryMarker($Name,$Expected) {
        $fact=(Invoke-GameAction story_facts @{guids=@($ids["Played_$Name"])}).facts[0]
        if ($fact.state.unlocked -ne $Expected) {throw "$Name expected $Expected"}
    }
    Start-Sleep -Seconds 2
    $actor=(Read-Game party_state).roster | Where-Object originalGuid -ceq $ids.Companion
    if (@($actor).Count -ne 1 -or $actor.instance -cne $ExpectedInstance) {throw 'Wrong actor'}
    $actor.instance | Set-Content "$case/instance.id"
    if ($Step -ne 'stairs') {Test-StoryMarker BeaconRoad ($Step -eq 'reload')}
    if ($Step -eq 'road' -and !$actor.travelling) {
        $talk=Invoke-GameAction interact @{instance=$actor.instance}
        if ($talk.dialog -cne $ids.CampDialog) {throw 'No personal dialogue'}
        $null=Invoke-GameAction dialog_select @{instance=$actor.instance;dialog=$talk.dialog;cue=$ids.CampCue;answer=$ids.Rejoin}
        Start-Sleep -Seconds 2
    }
    if ($Step -ne 'reload') {
        $before=(Read-Game party_state).roster
        $before | ConvertTo-Json -Depth 7 | Set-Content "$case/before.json"
        if (($before | Where-Object instance -ceq $actor.instance).travelling -ne ($Step -ne 'absent')) {throw 'Group mismatch'}
        $list=Invoke-GameAction area_exits
        $list | ConvertTo-Json -Depth 6 | Set-Content "$case/exits.json"
        $exit=if ($Step -eq 'stairs') {
            $list.exits | Where-Object destination -ceq '6369196c9fe31304b8c17bea915d94c9' | Select-Object -First 1
        } else {$list.exits | Where-Object world | Select-Object -First 1}
        $transition=if ($Step -eq 'prepared' -or (!$exit -and $Step -eq 'absent')) {
            Invoke-GameAction world_prepare @{destination='1fa85e9a735d3f146802b93499124723'}
        } elseif ($exit) {
            Invoke-GameAction area_enter @{instance=$exit.instance;destination=$exit.destination}
        } else {throw 'No matching exit'}
        $transition | ConvertTo-Json -Depth 6 | Set-Content "$case/exit.json"
        Start-Sleep -Seconds 2
        if ($Step -eq 'stairs') {
            Test-StoryMarker BeaconStairs $true
            Save-GameCopy
            return
        }
        Test-StoryMarker BeaconRoad $false
    }
    $world=Invoke-GameAction world_routes
    $world | ConvertTo-Json -Depth 6 | Set-Content "$case/routes.json"
    if ($Step -eq 'reload') {return}
    $point=if ($Destination) {$world.routes | Where-Object id -ceq $Destination} elseif (
        $world.from -ceq '70990a0f7010447478e68b8e16ae52b2') {
        # Stop before the first encounter roll, using spline distance rather than weighted travel time.
        $world.routes | Where-Object {$_.distance -gt 10 -and $_.distance -le 20} |
            Sort-Object distance -Descending | Select-Object -First 1
    } else {
        $known=@($world.routes | Where-Object explored)
        if ($known.Count) {$known[[Math]::Min(2,$known.Count-1)]} else {$world.routes | Select-Object -First 1}
    }
    if (!$point) {throw 'No reachable target'}
    Write-Host "Travel to $($point.name), map distance $($point.distance), cost $($point.length)"
    $result=Invoke-GameAction world_travel @{destination=$point.id}
    $result | ConvertTo-Json -Depth 7 | Set-Content "$case/travel.json"
    $mine=@($result.lines | Where-Object instance -ceq $actor.instance)
    $expect=[int]($Step -in 'road','prepared')
    if ($result.miles -le 0 -or $mine.Count -ne $expect) {throw "Observed $($mine.Count) barks, expected $expect"}
    $story=Get-Content -LiteralPath (Join-Path (Split-Path $Manifest) $data.story) -Raw | ConvertFrom-Json
    if ($story.events.BeaconRoad.lines.Count -ne 2) {throw 'Expected a two-line BeaconRoad exchange'}
    $speakers=@{Companion=$actor.instance; Hero=($before | Where-Object role -ceq 'hero').instance}
    $frame=-1
    foreach ($line in $story.events.BeaconRoad.lines) {
        $texts=@($line.text.ru,$line.text.en)
        $heard=@($result.lines | Where-Object { $_.text -cin $texts })
        if ($heard.Count -ne $expect) {throw "Expected $expect road line(s) for $($line.speaker), got $($heard.Count)"}
        if (!$expect) {continue}
        if (!$speakers[$line.speaker] -or $heard[0].instance -cne $speakers[$line.speaker] -or
            $heard[0].frame -le $frame -or $heard[0].distance -le 0) {
            throw "Wrong speaker, order or distance for $($line.speaker) on the road"
        }
        $frame=$heard[0].frame
    }
    Test-StoryMarker BeaconRoad ([bool]$expect)
    if ($ids.ChapelPasses -and $point.id -ceq '5049d14867467bf40be09c3b568a4f1f') {
        Start-Sleep -Seconds 1
        $zone=Invoke-GameAction story_facts @{guids=@($ids.ChapelPasses,$ids.Played_WhiteStone)}
        $zone | ConvertTo-Json -Depth 7 | Set-Content "$case/zone.json"
        if (($zone.facts | Where-Object id -ceq $ids.ChapelPasses).state.value -ne $expect -or
            ($zone.facts | Where-Object id -ceq $ids.Played_WhiteStone).state.unlocked -ne $false) {
            throw 'Unexpected ChapelPass or WhiteStone on outbound trip'
        }
    }
    if ($expect) {Save-GameCopy}
}

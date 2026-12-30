# A recruited courier on the Drezen road. Fork cover/rush from the same cold save in the forest.
param(
    [Parameter(Mandatory)][string]$SaveId,
    [Parameter(Mandatory)][string[]]$Package,
    [Parameter(Mandatory)][ValidateSet('enter','skip','cover','rush','revisit')][string]$Step,
    [string]$ExpectedInstance,
    [ValidateSet(-1,1,2)][int]$ExpectedOutcome,
    [long]$ExpectedMoney,
    [ValidateRange(0,2147483647)][long]$ExpectedReward,
    [string]$Root="$PSScriptRoot/../recipes/courier"
)
$ErrorActionPreference='Stop'
if ($Step -eq 'revisit' -and (!$ExpectedInstance -or !$ExpectedOutcome -or !$PSBoundParameters.ContainsKey('ExpectedMoney'))) {
    throw 'Pass ExpectedInstance, ExpectedOutcome and ExpectedMoney from the previous run'
}
$ids=@{}
foreach ($node in (Get-Content "$Root/blueprint-ids.json" -Raw|ConvertFrom-Json).objects) {$ids[$node.key]=$node.guid}
$story=Get-Content "$Root/story.json" -Raw|ConvertFrom-Json
$ids.Enemy=$story.ambush.enemy
$baseReward=($story.events.($story.ambush.saved).actions|Measure-Object -Property money -Sum).Sum
if (!$PSBoundParameters.ContainsKey('ExpectedReward')) {$ExpectedReward=$baseReward}
$trigger=$story.events.($story.ambush.zone).trigger
$forest='147f91771a79f584492c40eba4cb603f'
$world='1fa85e9a735d3f146802b93499124723'
$west='5049d14867467bf40be09c3b568a4f1f'
$chapel='c69821ae78cf7614b943fd0098fec57f'
& "$PSScriptRoot/CompanionRun.ps1" -SaveId $SaveId -Package $Package -Scenario {
    function Read-Post($Label) {
        $keys='Companion','RoadWitness','Enemy','RoadBattle','PostOutcome','ForestPost','FindRunner',
            'Played_RidePast','Played_RunnerSafe','Played_RunnerLost','Investigate','RidePast','TakeCover','ChargeAhead'
        $facts=Invoke-GameAction story_facts @{guids=@($keys|ForEach-Object {$ids[$_]})}
        $facts|ConvertTo-Json -Depth 9|Set-Content "$case/$Label.json"
        $rows=@{money=$facts.money;encounter=$facts.encounter}
        foreach ($key in $keys) {
            $row=$facts.facts|Where-Object id -ceq $ids[$key]
            if (!$row.kind) {throw "Missing $key"}
            $rows[$key]=$row
        }
        $actor=$rows.Companion.state
        if ($actor.Count -ne 1 -or $actor[0].role -cne 'InParty' -or !$actor[0].alive -or
            ($ExpectedInstance -and $ExpectedInstance -cne $actor[0].instance)) {throw 'Expected one active courier'}
        $actor[0].instance|Set-Content "$case/instance.id"
        Write-Host "$Label quest $($rows.ForestPost.state)/$($rows.FindRunner.state), outcome $($rows.PostOutcome.state.value), battle $($rows.RoadBattle.state.value), gold $($rows.money)"
        $rows
    }
    function Assert-Post($Rows,$State,$Decision,$Gold) {
        if ($Rows.ForestPost.state -cne $State -or $Rows.FindRunner.state -cne $State -or
            $Rows.PostOutcome.state.value -ne $Decision -or $Rows.money -ne $Gold -or
            $Rows.Played_RunnerSafe.state.unlocked -ne ($Decision -eq 1) -or
            $Rows.Played_RunnerLost.state.unlocked -ne ($Decision -eq 2) -or
            $Rows.Played_RidePast.state.unlocked -ne ($Decision -eq -1)) {throw "Expected $State, outcome $Decision and $Gold gold"}
    }
    function Choose-Post($Dialog,$Choice,$CueKey=$Dialog+'Cue') {
        $until=[datetime]::UtcNow.AddSeconds(15)
        do {
            Start-Sleep -Milliseconds 400
            $view=Invoke-GameAction story_view
        } while ((!$view.answers.Count -or !$view.visible.Count) -and [datetime]::UtcNow -lt $until)
        $view|ConvertTo-Json -Depth 7|Set-Content "$case/$Dialog.json"
        if ($view.dialog -cne $ids[$Dialog] -or $view.cue -cne $ids[$CueKey] -or
            $ids[$Choice] -cnotin $view.answers.id -or !$view.visible.Count) {throw "Missing $Dialog/$Choice"}
        if ($ready.area -ceq $world) {
            Copy-Item -LiteralPath (Invoke-GameAction screenshot).files[0] -Destination "$case/$Dialog.png"
        }
        $null=Invoke-GameAction story_select @{dialog=$view.dialog;cue=$view.cue;answer=$ids[$Choice]}
        Write-Host "Selected $Choice"
    }
    function Test-Road($Label) {
        $map=Invoke-GameAction world_routes
        $map|ConvertTo-Json -Depth 8|Set-Content "$case/$Label-roads.json"
        $dist=[math]::Sqrt([math]::Pow($map.xz[0]-$trigger.xz[0],2)+[math]::Pow($map.xz[1]-$trigger.xz[1],2))
        Write-Host "$Label $($map.gameMode) xz $($map.xz) distance $dist"
        if ($map.travelling -or $map.mapGuid -cne $trigger.map -or $dist -gt $trigger.radius+0.2 -or
            ($Label -ne 'interrupted' -and $map.gameMode -cne 'GlobalMap')) {throw 'Wrong return position or map busy'}
    }
    function Cross-Again($State,$Decision,$Money) {
        foreach ($destination in $west,$chapel,$west) {
            $trip=Invoke-GameAction world_travel @{destination=$destination}
            $trip|ConvertTo-Json -Depth 8 -Compress|Add-Content "$case/trips.jsonl"
            if ($trip.distance -le 0 -or $trip.changed -or $trip.combat -or $trip.to -cne $destination) {
                throw "Travel stopped before $destination"
            }
        }
        Assert-Post (Read-Post finish) $State $Decision $Money
    }
    $before=Read-Post before
    if ($Step -eq 'revisit') {
        Test-Road reloaded
        $state=if ($ExpectedOutcome -eq 1) {'Completed'} else {'Failed'}
        Assert-Post $before $state $ExpectedOutcome $ExpectedMoney
        Cross-Again $state $ExpectedOutcome $ExpectedMoney
        return
    }
    if ($Step -in 'enter','skip') {
        $trip=Invoke-GameAction world_travel @{destination=$west} interrupted
        $trip|ConvertTo-Json -Depth 8|Set-Content "$case/approach.json"
        if ($trip.distance -le 0 -or $trip.changed -or $trip.combat) {throw 'Expected movement up to the warning'}
        Test-Road interrupted
        $warning=Read-Post warning
        Assert-Post $warning Started 0 $before.money
        if ($Step -eq 'skip') {
            Choose-Post ForestWarning RidePast
            Start-Sleep -Seconds 2
            Test-Road bypass
            $end=Read-Post bypass
            Assert-Post $end Failed -1 $before.money
            if ($end.RoadBattle.state.unlocked -or $end.Enemy.local.Count -or $end.RoadWitness.local.Count) {throw 'Unexpected battle'}
            Save-GameCopy
            return
        }
        Choose-Post ForestWarning Investigate
        $until=[datetime]::UtcNow.AddSeconds(140)
        do {
            Start-Sleep -Seconds 2
            $status=Read-Game status
            if ($status.state -in 'failed','menu_ready') {throw "Travel stopped in $($status.state), $($status.reason)"}
            if ($status.state -eq 'area_ready' -and $status.area -cne $world) {break}
        } while ([datetime]::UtcNow -lt $until)
        if ($status.area -cne $forest -or $ready.gameId -cne $status.gameId -or $ready.heroId -cne $status.heroId) {
            throw "Unexpected arrival $($status.area)"
        }
        $ready.area=$forest
        Start-Sleep -Seconds 2
        $arrival=Invoke-GameAction area_confirm @{previous=$world}
        $arrival|ConvertTo-Json|Set-Content "$case/arrival.json"
        if ($arrival.reason) {throw "Arrival blocked $($arrival.reason)"}
    }
    if ($ready.area -cne $forest) {throw 'Expected the forest'}
    $exits=Invoke-GameAction area_exits
    $exits|ConvertTo-Json -Depth 6|Set-Content "$case/exits.json"
    Copy-Item -LiteralPath (Invoke-GameAction screenshot).files[0] -Destination "$case/forest.png"
    $camp=Read-Post forest
    Assert-Post $camp Started 0 $before.money
    $npc=$camp.RoadWitness.local
    if ($camp.encounter -cne $ids.RoadEncounter -or $npc.Count -ne 1 -or !$npc[0].alive -or !$npc[0].view -or !$npc[0].inGame -or $npc[0].enemy -or
        $camp.Enemy.local.Count -or $camp.RoadBattle.state.unlocked) {throw 'Missing witness or premature battle'}
    if ($Step -eq 'enter') {
        Save-GameCopy
        return
    }
    $null=Invoke-GameAction interact @{instance=$npc[0].instance}
    $choice=if ($Step -eq 'cover') {'TakeCover'} else {'ChargeAhead'}
    Choose-Post ForestWitness $choice
    $query=@{v=1;session=$run.key;actor=$ready.heroId;targetGuid=$ids.Enemy;neighbor=$npc[0].instance}|ConvertTo-Json -Compress
    $seen=$false
    $until=[datetime]::UtcNow.AddSeconds(65)
    do {
        $wire=Read-Game combat_state $query
        if (!$wire.combat) {throw "Combat unavailable $($wire.state) $($wire.reason)"}
        $snap=$wire.combat|ConvertFrom-Json
        if ($snap.session -cne $run.key -or $snap.area -cne $forest) {throw 'Scene changed during battle'}
        $snap|ConvertTo-Json -Depth 10 -Compress|Add-Content "$case/battle.jsonl"
        if ($snap.inCombat -and $snap.target.identity.enemy -and $snap.target.identity.active) {$seen=$true}
        if ($seen -and !$snap.inCombat) {break}
        Start-Sleep -Milliseconds 350
    } while ([datetime]::UtcNow -lt $until)
    Start-Sleep -Seconds 2
    $end=Read-Post outcome
    if (!$seen -or $snap.inCombat) {throw "Combat not resolved, seen=$seen paused=$($snap.paused) turn=$($snap.turnBased)"}
    $saved=$Step -eq 'cover'
    $decision=if ($saved) {1} else {2}
    $state=if ($saved) {'Completed'} else {'Failed'}
    $money=if ($saved) {$camp.money+$ExpectedReward} else {$camp.money}
    Write-Host "Base reward $baseReward, expected gain $($money-$camp.money), observed $($end.money-$camp.money)"
    Assert-Post $end $state $decision $money
    if ($end.RoadBattle.state.value -ne $(if ($saved) {5} else {7}) -or
        ($end.RoadWitness.local.Count -eq 1 -and $end.RoadWitness.local[0].alive -ne $saved) -or
        ($saved -and $end.RoadWitness.local.Count -ne 1)) {throw 'Unexpected witness or attacker state'}
    Copy-Item -LiteralPath (Invoke-GameAction screenshot).files[0] -Destination "$case/outcome.png"
    if ($saved) {
        $null=Invoke-GameAction interact @{instance=$npc[0].instance}
        Choose-Post ForestWitness BackToRoad ForestThanksCue
        Start-Sleep -Seconds 2
        Assert-Post (Read-Post goodbye) $state $decision $money
    }
    $exit=$exits.exits|Where-Object destination -ceq $world|Select-Object -First 1
    if (!$exit) {throw 'Missing overland exit'}
    $null=Invoke-GameAction area_enter @{instance=$exit.instance;destination=$world}
    Start-Sleep -Seconds 2
    Test-Road returned
    Assert-Post (Read-Post returned) $state $decision $money
    Save-GameCopy
}

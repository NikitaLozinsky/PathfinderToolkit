# First trip from an isolated local save with six characters. Resume from the saved map copy.
param(
    [Parameter(Mandatory)][string]$SaveId,
    [Parameter(Mandatory)][string[]]$Package,
    [ValidateSet('join','full','refuse','defer','delayed','fail','revisit','roundtrip')][string]$Step='join',
    [ValidateSet('InParty','Remote','Absent')][string]$Role='InParty',
    [string]$ExpectedInstance,
    [switch]$Pins,
    [ValidatePattern('^[a-f0-9]{32}$')][string]$RoundTripPoint,
    [string]$Root="$PSScriptRoot/../recipes/courier"
)
$ErrorActionPreference='Stop'
if ($RoundTripPoint -and $Step -ne 'roundtrip') {throw 'RoundTripPoint requires -Step roundtrip'}
$ids=@{}
foreach ($node in (Get-Content "$Root/blueprint-ids.json" -Raw|ConvertFrom-Json).objects) {$ids[$node.key]=$node.guid}
$story=Get-Content "$Root/story.json" -Raw|ConvertFrom-Json
& "$PSScriptRoot/CompanionRun.ps1" -SaveId $SaveId -Package $Package -Scenario {
    $chapel='c69821ae78cf7614b943fd0098fec57f'
    $drezen='70990a0f7010447478e68b8e16ae52b2'
    function Test-Courier($Label,$State,$Decision) {
        $facts=Invoke-GameAction story_facts @{guids=@($ids.Companion,$ids.RoadDecision,$ids.Join,$ids.SendAway,$ids.MeetAtChapel,$ids.MeetingNpc)}
        $facts | ConvertTo-Json -Depth 8|Set-Content "$case/$Label-facts.json"
        $actors=($facts.facts | Where-Object id -ceq $ids.Companion).state
        $npc=$facts.facts | Where-Object id -ceq $ids.MeetingNpc
        if ($null -eq $npc.local -or $npc.local.Count -or $npc.state.Count) {throw "Unexpected meeting NPC after $Label"}
        $flag=($facts.facts | Where-Object id -ceq $ids.RoadDecision).state.value
        if ($actors.Count -ne [int]($State -ne 'Absent') -or $flag -ne $Decision -or
            ($actors.Count -and ($actors[0].role -cne $State -or !$actors[0].alive -or
              ($ExpectedInstance -and $actors[0].instance -cne $ExpectedInstance)))) {
            throw "$Label expected $State/$Decision, got $($actors.Count) $($actors.role)/$flag"
        }
        if ($actors.Count) {$actors[0].instance|Set-Content "$case/instance.id"}
        Write-Host "$Label Taren $State $($actors.instance), decision $flag"
    }
    function Test-MapLabels($Capture,$Label,$State) {
        $pose=$Capture.poses[0]
        $pose|ConvertTo-Json -Depth 5|Set-Content "$case/$Label-layout.json"
        $pins=@($pose.pins|Where-Object id -cin 'LanternWarden.WhiteStone','RainCourier.RainAtChapelEncounter')
        $count=if ($State -eq 'Started') {2} else {1}
        if ($pins.Count -ne $count -or 'LanternWarden.WhiteStone' -cnotin $pins.id) {
            throw "$Label expected $count map labels, got $($pins.id)"
        }
        foreach ($a in $pins) {
            if ($a.xMin -lt 0 -or $a.xMax -gt $pose.width -or $a.yMin -lt 0 -or $a.yMax -gt $pose.height) {
                throw "Clipped label $($a.id)"
            }
            foreach ($b in $pins) {
                if ($a.id -cne $b.id -and $a.xMin -lt $b.xMax -and $a.xMax -gt $b.xMin -and
                    $a.yMin -lt $b.yMax -and $a.yMax -gt $b.yMin) {throw "Overlapping labels at $Label"}
            }
        }
    }
    function Save-MapPins($Label,$State) {
        $lantern=(Get-Content "$PSScriptRoot/../recipes/lantern/blueprint-ids.json" -Raw|ConvertFrom-Json).objects
        $read=($lantern | Where-Object key -ceq ReadMark).guid
        $facts=Invoke-GameAction story_facts @{guids=@($ids.MeetAtTurn,$ids.Rendezvous,$read)}
        $facts|ConvertTo-Json -Depth 7|Set-Content "$case/$Label-goals.json"
        $map=Invoke-GameAction world_routes
        $map|ConvertTo-Json -Depth 8|Set-Content "$case/$Label-roads.json"
        $goal=($facts.facts | Where-Object id -ceq $ids.MeetAtTurn).state
        $quest=($facts.facts | Where-Object id -ceq $ids.Rendezvous).state
        $second=($facts.facts | Where-Object id -ceq $read).state
        Write-Host "$Label Taren goal $goal, quest $quest, Mira goal $second"
        if ($goal -ne $State -or $quest -ne $State -or $second -ne 'Started') {throw "Unexpected objectives at $Label"}
        $null=Invoke-GameAction camera_zoom @{distance=0.9}
        Start-Sleep -Seconds 1
        foreach ($lang in @('ruRU','enGB')) {
            $capture=Invoke-GameAction screenshot @{locale=$lang}
            if (!$capture.restored -or $capture.locale -ne $lang) {throw 'Preview did not restore the locale'}
            Copy-Item -LiteralPath $capture.files[0] -Destination "$case/$Label-$lang.png"
            Test-MapLabels $capture "$Label-$lang" $State
        }
        $far=$capture.poses[0]
        $null=Invoke-GameAction camera_zoom @{distance=0.05}
        Start-Sleep -Seconds 1
        $capture=Invoke-GameAction screenshot
        Copy-Item -LiteralPath $capture.files[0] -Destination "$case/$Label-near.png"
        Test-MapLabels $capture "$Label-near" $State
        $near=$capture.poses[0]
        Write-Host "Map zoom $($far.fov) -> $($near.fov)"
        if ($far.fov -le $near.fov) {throw 'Map camera did not zoom'}
        $null=Invoke-GameAction camera_reset
    }
    function Invoke-MeetingTrip($Label,$To,[bool]$Stop) {
        $expected=if ($Stop) {'interrupted'} else {'ok'}
        $trip=Invoke-GameAction world_travel @{destination=$To} $expected
        $trip|ConvertTo-Json -Depth 8|Set-Content "$case/$Label-trip.json"
        if ($trip.distance -le 0 -or $trip.changed -or $trip.combat -or (!$Stop -and $trip.to -cne $To)) {
            throw "Expected party movement $Label"
        }
        if ($Stop -and @($trip.lines | Where-Object unit -ceq $ids.Companion).Count) {throw 'Unrecruited actor spoke'}
    }
    if ($Step -eq 'roundtrip') {
        Test-Courier before Absent 1
        Save-MapPins loaded Started
        $target=if ($RoundTripPoint) {$RoundTripPoint} else {$drezen}
        Invoke-MeetingTrip home $target $false
        $homeMap=Invoke-GameAction world_routes
        $homeMap|ConvertTo-Json -Depth 7|Set-Content "$case/home-roads.json"
        if ($homeMap.from -cne $target -or !$homeMap.entrance) {throw "Missing unique entrance at $target"}
        $world=$ready.area
        $arrival=Invoke-GameAction world_enter @{destination=$homeMap.entrance}
        if ($arrival.paused -and $arrival.pauseSource -ceq 'TeleportParty') {
            $null=Invoke-GameAction resume_after_transition @{transitionId=$arrival.transitionId}
        }
        Start-Sleep -Seconds 2
        $exits=Invoke-GameAction area_exits
        $exits|ConvertTo-Json -Depth 5|Set-Content "$case/exits.json"
        if ($exits.from -cne $homeMap.entrance) {throw 'Entered the wrong area'}
        $exit=$exits.exits|Where-Object destination -ceq $world|Select-Object -First 1
        if ($exit) {
            $return=Invoke-GameAction area_enter @{destination=$world;instance=$exit.instance}
            if ($return.area -cne $world) {throw 'Failed to return to the map'}
        } elseif ($RoundTripPoint) {
            throw "No overland exit for $target"
        } else {
            Write-Host 'No overland exit at Drezen, preparing a technical return'
            $null=Invoke-GameAction world_prepare @{destination=$world}
        }
        Start-Sleep -Seconds 2
        Test-Courier returned Absent 1
        Save-MapPins returned Started
        return
    }
    if ($Step -eq 'revisit') {
        $decision=if ($Role -eq 'Absent') {-1} elseif ($ExpectedInstance) {
            $value=(Invoke-GameAction story_facts @{guids=@($ids.RoadDecision)}).facts[0].state.value
            if ($value -notin 0,1) {throw 'Unexpected saved decision'}
            $value
        } else {throw 'Pass the instance saved after recruitment'}
        Test-Courier reloaded $Role $decision
        Invoke-MeetingTrip outward $chapel $false
        Invoke-MeetingTrip reverse $drezen $false
        Test-Courier finish $Role $decision
        return
    }
    $dialog='RainAtFork'
    $decision=0
    $selected='Join'
    $expected='InParty'
    if ($Step -in 'delayed','fail') {
        if ($Pins) {
            Save-MapPins loaded Started
            $expected='Remote'
        }
        $dialog='RainAtChapel'
        $decision=1
    } else {
        if (!$Pins -and $Step -ne 'full') {
            $vacancy=(Read-Game party_state).roster | Where-Object originalGuid -ceq 'ae766624c03058440a036de90a7f2009'
            $null=Invoke-GameAction reserve_slot @{unitGuid=$vacancy.originalGuid;instance=$vacancy.instance}
        }
        $null=Invoke-GameAction world_prepare @{destination='1fa85e9a735d3f146802b93499124723'}
        Start-Sleep -Seconds 2
        if ($Pins) {Save-MapPins before None}
    }
    Test-Courier before Absent $decision
    Invoke-MeetingTrip approach $chapel $true
    $trigger=$story.events.($dialog+'Encounter').trigger
    $until=[datetime]::UtcNow.AddSeconds(18)
    do {
        Start-Sleep -Milliseconds 400
        $view=Invoke-GameAction story_view
    } while ((!$view.answers.Count -or !$view.visible.Count) -and [datetime]::UtcNow -lt $until)
    $view|ConvertTo-Json -Depth 7|Set-Content "$case/dialog.json"
    $map=Invoke-GameAction world_routes
    $map|ConvertTo-Json -Depth 7|Set-Content "$case/routes.json"
    $radius=[math]::Sqrt([math]::Pow($map.xz[0]-$trigger.xz[0],2)+[math]::Pow($map.xz[1]-$trigger.xz[1],2))
    if ($map.travelling -or $map.mapGuid -cne $trigger.map -or $radius -gt $trigger.radius+0.2) {
        throw "Did not stop at the expected zone, distance=$radius"
    }
    Copy-Item -LiteralPath (Invoke-GameAction screenshot).files[0] -Destination "$case/dialog.png"
    switch ($Step) {
        full {$expected='Remote'}
        delayed {if ($ids.JoinAtTurn -cin $view.answers.id) {$selected='JoinAtTurn'}}
        fail {$selected='RefuseAtTurn';$decision=-1;$expected='Absent'}
        refuse {$selected='SendAway';$decision=-1;$expected='Absent'}
        defer {$selected='MeetAtChapel';$decision=1;$expected='Absent'}
    }
    if ($view.dialog -cne $ids[$dialog] -or $view.cue -cne $ids[$dialog+'Cue'] -or
        $ids[$selected] -cnotin $view.answers.id -or !$view.visible.Count) {throw "Missing $dialog / $selected"}
    $null=Invoke-GameAction story_select @{dialog=$view.dialog;cue=$view.cue;answer=$ids[$selected]}
    Start-Sleep -Seconds 2
    $free=Invoke-GameAction world_routes
    if ($free.travelling -or $free.gameMode -cne 'GlobalMap' -or ($free.xz -join ',') -ne ($map.xz -join ',')) {
        throw "Map control unavailable after answer $selected, mode $($free.gameMode)"
    }
    Test-Courier chosen $expected $decision
    if ($Pins) {
        $state=switch ($Step) {defer {'Started'} delayed {'Completed'} fail {'Failed'} default {'None'}}
        Save-MapPins after $state
    }
    Copy-Item -LiteralPath (Invoke-GameAction screenshot).files[0] -Destination "$case/after.png"
    Save-GameCopy
}

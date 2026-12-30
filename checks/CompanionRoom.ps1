# From a recruited active guest in the source area with no personal quest. Run enter, inside, then both outcomes from inside.
param(
    [Parameter(Mandatory)][string]$SaveId,
    [Parameter(Mandatory)][string]$Package,
    [Parameter(Mandatory)][ValidateSet('early','intro','meet','enter','inside','guide','failure','return')][string]$Step,
    [string]$ExpectedInstance,
    [switch]$CleanLab,
    [ValidatePattern('^[0-9a-f]{32}$')][string]$SourceArea='bad465e5404604346bdf71ef50b3299a'
)
$ErrorActionPreference='Stop'
if ($Step -notin 'meet','intro' -and !$ExpectedInstance) {throw 'ExpectedInstance is required after recruitment'}
$ids=@{}
$compat=Get-Content -LiteralPath "$Package/Compatibility.json" -Raw | ConvertFrom-Json
foreach ($p in $compat.guids.PSObject.Properties) {$ids[$p.Name]=$p.Value}
if (!$ids.RoomArea -or !$ids.Played_Recovered) {throw 'Missing watchroom in package'}
& "$PSScriptRoot/CompanionRun.ps1" -SaveId $SaveId -Package $Package -CleanLab:$CleanLab -Scenario {
    function Assert-Facts([string]$Label,[hashtable]$Expected) {
        $facts=Invoke-GameAction story_facts @{guids=@($Expected.Keys | ForEach-Object {$ids[$_]})}
        $facts | ConvertTo-Json -Depth 8 | Set-Content "$case/$Label.json"
        foreach ($key in $Expected.Keys) {
            $row=$facts.facts | Where-Object id -ceq $ids[$key]
            $value=if ($row.kind -eq 'BlueprintUnlockableFlag') {$row.state.value} else {$row.state}
            if ($null -eq $value -or $value -cne $Expected[$key]) {throw "$Label $key expected $($Expected[$key]), got $value"}
        }
        Write-Host "Verified $Label"
    }
    function Capture-Room([string]$Label) {
        Start-Sleep -Seconds 1
        Copy-Item -LiteralPath (Invoke-GameAction screenshot).files[0] -Destination "$case/$Label.png"
        Invoke-GameAction pfkit_control @{operation='units'} | ConvertTo-Json -Depth 6 | Set-Content "$case/$Label-units.json"
    }
    function Select-Line([string]$Dialog,[string]$Key,[string[]]$Absent=@()) {
        Start-Sleep -Milliseconds 950
        $view=Invoke-GameAction story_view
        $view | ConvertTo-Json -Compress -Depth 7 | Add-Content "$case/talk.jsonl"
        if ($view.dialog -cne $ids[$Dialog] -or $ids[$Key] -cnotin $view.answers.id) {throw "Missing $Key in $Dialog at $($view.cue)"}
        foreach ($bad in $Absent) {if ($ids[$bad] -cin $view.answers.id) {throw "Unexpected answer $bad"}}
        $null=Invoke-GameAction story_select @{dialog=$view.dialog;cue=$view.cue;answer=$ids[$Key]}
        Write-Host "Selected $Key"
    }
    function Talk-Mira([string[]]$Choices,[string[]]$Absent=@()) {
        $null=Invoke-GameAction companion_talk @{instance=$ExpectedInstance;dialog=$ids.CampDialog;abilityGuid=$ids.TalkAbility}
        foreach ($choice in $Choices) {Select-Line CampDialog $choice $Absent}
        Start-Sleep -Seconds 1
    }
    function Read-Prop([string]$Name) {
        $prop=Invoke-GameAction object_state @{objectGuid=$ids[$Name]}
        $prop | ConvertTo-Json -Compress -Depth 8 | Add-Content "$case/props.jsonl"
        $prop
    }
    function Use-Prop([string]$Name) {
        $prop=Read-Prop $Name
        if (!$prop.available -or !$prop.revealed -or $prop.fog -or !$prop.inGame) {throw "Unavailable $Name"}
        $reply=Invoke-GameAction object_use @{objectGuid=$ids[$Name];instance=$prop.instance}
        Start-Sleep -Seconds 1
        $reply
    }
    function Confirm-Travel([string]$Target) {
        $from=$ready.area
        $until=[datetime]::UtcNow.AddSeconds(145)
        do {
            Start-Sleep -Seconds 2
            $status=Read-Game status
            if ($status.state -in 'failed','menu_ready') {throw "Travel stopped in $($status.state), $($status.reason)"}
            if ($status.state -eq 'area_ready' -and $status.area -ceq $Target) {break}
            if ($status.state -eq 'area_ready' -and $status.area -cne $from) {throw "Unexpected arrival $($status.area)"}
        } while ([datetime]::UtcNow -lt $until)
        if ($status.state -ne 'area_ready' -or $status.area -cne $Target -or
            $ready.gameId -cne $status.gameId -or $ready.heroId -cne $status.heroId) {throw "Travel failed to $Target"}
        $ready.area=$Target
        Start-Sleep -Seconds 2
        $arrived=Invoke-GameAction area_confirm @{previous=$from}
        $arrived | ConvertTo-Json -Compress | Add-Content "$case/travel.jsonl"
        if ($arrived.area -cne $Target -or $arrived.from -cne $from -or $arrived.reason) {
            throw "Unexpected transition $from to $Target $($arrived.reason)"
        }
        $null=Invoke-GameAction area_confirm @{previous=$from} blocked
        $actor=(Read-Game party_state).roster | Where-Object originalGuid -ceq $ids.Companion
        if (!$actor.travelling -or $actor.instance -cne $ExpectedInstance) {throw 'Companion did not travel'}
        Write-Host "Confirmed $Target"
    }
    function Exit-Room {
        $null=Use-Prop BackArch
        Select-Line ArchDialog BackToCave
        Confirm-Travel $SourceArea
        if ((Read-Prop Grille).exists -or (Read-Prop LensBox).exists) {throw 'Room objects leaked into cave'}
    }
    function Assert-Cleared([string]$Label) {
        Assert-Facts $Label @{WatchLeverOn=1;WatchGateOpen=1;RoomSeen=1;NearLens=1;MetKeeper=1;Lens=2;ClearLens=1;FindLens='Completed'}
        $box=Read-Prop LensBox
        if (!$box.inGame -or $box.available -or $box.contents.Count -or
            (Read-Prop Latch).available -or (Read-Prop Grille).available) {throw "Object state mismatch at $Label"}
        $null=Invoke-GameAction object_use @{objectGuid=$ids.LensBox;instance=$box.instance} blocked
    }
    function Meet-Anevia {
        # Reach the native script zone. Only advance MeetSeelahAnevia_Dialogue and verify its actual consequences.
        $ids.WakeUp='cab903611be84934b8ebb21623db4cfa'
        $dialog='2c5241474f3e16d40ab3f48e33921bcd'
        $help='9cd8308b0fc6506459bf1e98456b94bf'
        $name='da002157e3525d646a2fa6c1187c0fbd'
        Assert-Facts asleep @{WakeUp='Started'}
        $movement=@('ok','mode_Dialog','mode_Cutscene','paused')
        $walk=Invoke-GameAction party_move @{x=110.5;y=39.24;z=132.76} $movement
        if ($walk) {
            $walk | ConvertTo-Json -Depth 8 | Set-Content "$case/formation.json"
            # The front slot can belong to Mira. The script zone specifically requires the player or pet.
            $view=Invoke-GameAction story_view
            if (!$view.dialog -and $view.mode -eq 'Default') {
                $near=(Invoke-GameAction pfkit_control @{operation='units'}).units
                $near | ConvertTo-Json -Depth 6 | Set-Content "$case/approach.json"
                $anevia=@($near | Where-Object guid -ceq 'ea562adea1736874c9c5616d140fe773')
                if ($anevia.Count -ne 1) {throw 'Anevia is not present'}
                $null=Invoke-GameAction move_to_unit @{instance=$anevia[0].instance} $movement
            }
        }
        $visited=@{}
        $idle=0
        $until=[datetime]::UtcNow.AddSeconds(90)
        do {
            Start-Sleep -Milliseconds 850
            $view=Invoke-GameAction story_view
            $view | ConvertTo-Json -Depth 7 -Compress | Add-Content "$case/wake.jsonl"
            if (!$view.dialog) {
                if (!$visited.Count -and $view.mode -eq 'Default' -and ++$idle -ge 10) {
                    throw 'Did not enter the prologue trigger'
                }
                if ($visited[$name] -and $view.mode -eq 'Default') {
                    Assert-Facts awake @{WakeUp='Completed'}
                    return
                }
                continue
            }
            if ($view.dialog -cne $dialog) {throw "Unexpected dialogue $($view.dialog)"}
            if (!$view.cue -or !$view.answers.Count -or $visited[$view.cue]) {continue}
            $choice=if ($help -cin $view.answers.id) {$help}
                elseif ($name -cin $view.answers.id) {$name}
                elseif ($view.answers.Count -eq 1) {$view.answers[0].id}
            if (!$choice) {throw "Unrecognized prologue choice at $($view.cue)"}
            $null=Invoke-GameAction story_select @{dialog=$dialog;cue=$view.cue;answer=$choice}
            $visited[$view.cue]=$true
            $visited[$choice]=$true
        } while ([datetime]::UtcNow -lt $until)
        throw 'No confirmed completion of MeetSeelahAnevia_Dialogue'
    }
    Start-Sleep -Seconds 3
    if ($Step -in 'meet','intro') {
        $npc=@((Invoke-GameAction pfkit_control @{operation='units'}).units | Where-Object guid -ceq $ids.MeetingNpc)
        $expectedX=if ($Step -eq 'intro') {118.7} else {72}
        if ($npc.Count -ne 1 -or [math]::Abs($npc[0].x-$expectedX) -gt 1.5) {throw 'Missing meeting'}
        $null=Invoke-GameAction interact @{instance=$npc[0].instance}
        Select-Line Dialog Join
        Start-Sleep -Seconds 3
    }
    $actor=(Read-Game party_state).roster | Where-Object originalGuid -ceq $ids.Companion
    if ($Step -in 'meet','intro') {$ExpectedInstance=$actor.instance}
    if (@($actor).Count -ne 1 -or $actor.instance -cne $ExpectedInstance -or !$actor.travelling) {throw 'Wrong party'}
    $actor.instance | Set-Content "$case/instance.id"
    if ($Step -in 'enter','early','meet','intro') {
        Assert-Facts before @{KeeperQuest='None';RoomSeen=0}
        Talk-Mira Later -Absent VisitRoom
        Talk-Mira AskFire,AcceptWatch
        Talk-Mira Later -Absent VisitRoom
        Talk-Mira AskMap,Later
        Assert-Facts available @{FindLens='Started';RoomSeen=0;ClearLens=0}
        if ($Step -eq 'early') {
            Talk-Mira Later -Absent VisitRoom
            $null=Use-Prop WatchLectern
            Select-Line WatchNote FoldRoute -Absent VisitRoom
            Write-Host 'No return into an unfinished WakeUp'
            return
        }
        if ($Step -eq 'intro') {
            Talk-Mira Later -Absent VisitRoom
            Meet-Anevia
            Start-Sleep -Seconds 3
        }
        if ($Step -in 'meet','intro') {
            Talk-Mira VisitRoom
        } else {
            $null=Use-Prop WatchLectern
            Select-Line WatchNote VisitRoom
        }
        Confirm-Travel $ids.RoomArea
    }
    if ($Step -in 'enter','meet','intro','inside') {
        Capture-Room closed
        Assert-Facts arrival @{FindLens='Started';RoomSeen=1;WatchGateOpen=0;WatchLeverOn=0;MetKeeper=0;ClearLens=0}
        if (!(Read-Prop BackArch).available -or !(Read-Prop Latch).available -or (Read-Prop Grille).available -or
            (Read-Prop LensBox).inGame) {throw 'Initial object state mismatch'}
        # A three-person column can place the last member 7.5 m behind the front.
        $travel=@{x=8.75;y=0;z=0}
        $why=Invoke-GameAction party_move $travel unreachable
        if ($why -cne 'disconnected_path') {throw "Unexpected closed gate response $why"}
        if ($Step -ne 'inside') {
            Save-GameCopy
            return
        }
        # SaveProfile ends control after the first save. Inspect the map on cold entry.
        $map=Invoke-GameAction area_map
        $map | ConvertTo-Json -Depth 6 | Set-Content "$case/map.json"
        Copy-Item -LiteralPath $map.files[0] -Destination "$case/map.png"
        if ($map.files.Count -gt 1) {Copy-Item -LiteralPath $map.files[1] -Destination "$case/floor.png"}
        if (!$map.title -or $map.width -lt 1 -or $map.height -lt 1 -or !$map.lights.Count) {throw 'Local map incomplete'}
        Write-Host "Map $($map.title) $($map.width)x$($map.height), sound $($map.audio) instance $($map.played)"
        $null=Use-Prop Latch
        Assert-Facts released @{WatchLeverOn=1;WatchGateOpen=0}
        if ((Read-Prop Latch).available) {throw 'Lever did not lock'}
        $null=Use-Prop Grille
        Assert-Facts raised @{WatchGateOpen=1}
        Capture-Room opened
        $move=Invoke-GameAction party_move $travel
        $move | ConvertTo-Json -Depth 10 | Set-Content "$case/party.json"
        foreach ($member in @($ready.party)+@($ExpectedInstance,$ready.heroId)) {
            if ($member -cnotin $move.members.instance) {throw "Missing party member $member"}
        }
        foreach ($m in $move.members) {
            if ($m.path[-1][0] -lt 1 -or $m.path[0][0] -gt 0 -or $m.path.Count -lt 3) {throw "Did not cross gate $($m.instance)"}
            foreach ($p in $m.path) {
                if ([math]::Abs($p[0]) -lt .25 -and [math]::Abs($p[2]) -gt 1.5) {throw 'Walk through wall'}
            }
        }
        $null=Invoke-GameAction camera_focus @{instance=$actor.instance}
        Capture-Room across
        Assert-Facts reached @{NearLens=1;MetKeeper=0}
        $null=Use-Prop LogStand
        Select-Line LogDialog CloseLog
        Start-Sleep -Seconds 1
        $keeper=(Invoke-GameAction pfkit_control @{operation='units'}).units | Where-Object guid -ceq $ids.OldKeeper
        if (@($keeper).Count -ne 1) {throw 'Expected exactly one watchwoman'}
        $null=Invoke-GameAction interact @{instance=$keeper.instance}
        Select-Line KeeperDialog ClaimBox
        Select-Line KeeperDialog ThankKeeper
        Start-Sleep -Seconds 2
        $opened=Use-Prop LensBox
        if (!$opened.open -or $opened.contents.Count -ne 1 -or $opened.contents[0].guid -cne $ids.ClearLens) {throw 'Lens missing'}
        Capture-Room reward
        $null=Invoke-GameAction object_loot @{objectGuid=$ids.LensBox;instance=$opened.instance}
        Start-Sleep -Seconds 3
        Assert-Cleared collected
        Assert-Facts choices @{DecideLight='Started';KeeperQuest='Started'}
    } elseif ($Step -in 'guide','failure') {
        Assert-Cleared cold
        $choice=if ($Step -eq 'guide') {'Guide'} else {'Snuff'}
        $end=if ($Step -eq 'guide') {'Completed'} else {'Failed'}
        Talk-Mira Decide,$choice -Absent LendGlass
        Assert-Facts resolved @{KeeperQuest=$end;DecideLight='Completed'}
        Exit-Room
        Assert-Facts outside @{KeeperQuest=$end;ClearLens=1}
        Talk-Mira VisitRoom
        Confirm-Travel $ids.RoomArea
        Assert-Cleared revisited
        Capture-Room revisited
        Exit-Room
        Assert-Facts returned @{KeeperQuest=$end;ClearLens=1}
    } else {
        Talk-Mira VisitRoom
        Confirm-Travel $ids.RoomArea
        Assert-Cleared restored
        Exit-Room
    }
    Save-GameCopy
}

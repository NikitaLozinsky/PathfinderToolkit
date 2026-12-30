param(
    [Parameter(Mandatory)][string]$SaveId,
    [Parameter(Mandatory)][string]$Package,
    [string]$Manifest="$PSScriptRoot/../recipes/lantern/LanternWarden.companion.json",
    [ValidateSet('hire','reserve','return','leave','inspect','full','gone','travel','camp')][string]$Step='hire',
    [string]$ExpectedInstance,
    [int]$ExpectedLevel,
    [string]$Destination,
    [string]$StockPackage,
    [string]$StockSpec,
    [string]$LevelFeature
)
$ErrorActionPreference='Stop'
$data=Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json
$registry=Get-Content -LiteralPath (Join-Path (Split-Path $Manifest) $data.registry) -Raw | ConvertFrom-Json
$ids=@{}
foreach ($node in $registry.objects) {$ids[$node.key]=$node.guid}
if ((Get-Content -LiteralPath "$Package/Info.json" -Raw | ConvertFrom-Json).Id -cne $registry.owner) {throw 'Wrong package'}

$packages=@($Package)
if ($StockPackage) {
    $stock=Get-Content -LiteralPath $StockSpec -Raw | ConvertFrom-Json
    if ((Get-Content -LiteralPath "$StockPackage/Info.json" -Raw | ConvertFrom-Json).Id -cne $stock.id) {throw 'Wrong stock patch'}
    $packages+=$StockPackage
}
& "$PSScriptRoot/CompanionRun.ps1" -SaveId $SaveId -Package $packages -Scenario {
    function Find-Actor($Guid) {
        $units=Invoke-GameAction pfkit_control @{operation='units'}
        $units | ConvertTo-Json -Depth 8 | Set-Content "$case/units.json"
        $actors=@($units.units | Where-Object guid -CEQ $Guid)
        if ($actors.Count -ne 1) {throw "Expected one $Guid, got $($actors.Count)"}
        $actors[0]
    }
    function Read-Roster($Role) {
        $reply=Read-Game party_state
        $reply | ConvertTo-Json -Depth 9 | Set-Content "$case/$Role.json"
        $matchesFound=@($reply.roster | Where-Object originalGuid -CEQ $ids.Companion)
        if ($Role -eq 'absent') {
            if ($matchesFound.Count) {throw 'Unexpected companion'}
            return
        }
        $actual=$matchesFound[0].role
        if ($matchesFound[0].capital -and $matchesFound[0].travelling) {$actual='party'}
        if ($matchesFound.Count -ne 1 -or $actual -cne $Role -or
            ($ExpectedInstance -and $matchesFound[0].instance -cne $ExpectedInstance)) {throw "Roster mismatch $Role"}
        if ($ExpectedLevel -and $matchesFound[0].level -ne $ExpectedLevel) {throw "Expected level $ExpectedLevel"}
        Write-Host "$Role $($matchesFound[0].instance) $($matchesFound[0].name)"
        $matchesFound[0].instance
    }
    function Select-Choice($actor,$dialog,$cue,$key) {
        $talk=Invoke-GameAction interact @{instance=$actor.instance}
        if ($talk.dialog -cne $ids[$dialog]) {throw "Expected $dialog, got $($talk.dialog)"}
        $target=@{instance=$actor.instance;dialog=$ids[$dialog]}
        $state=Invoke-GameAction dialog_state $target
        $state | ConvertTo-Json -Depth 5 | Set-Content "$case/choice-$key.json"
        if ($Step -eq 'full' -and $dialog -eq 'CampDialog' -and $ids.Rejoin -cin $state.answers) {
            throw 'Full party should not offer a seventh place'
        }
        if ($state.cue -cne $ids[$cue] -or $ids[$key] -cnotin $state.answers) {
            throw "Unavailable $key in $($state | ConvertTo-Json -Compress)"
        }
        $reply=Invoke-GameAction dialog_select ($target+@{cue=$state.cue;answer=$ids[$key]})
        if ($reply.active) {throw "$key did not end the dialogue"}
        Write-Host "Selected $key"
        Start-Sleep -Seconds 2
    }
    Start-Sleep -Seconds 2
    if ($StockPackage) {
        $actor=(Read-Game party_state).roster | Where-Object originalGuid -ceq $stock.targetGuid
        $actor | ConvertTo-Json -Depth 7 | Set-Content "$case/stock.json"
        if (@($actor).Count -ne 1 -or $actor.name -cnotin @($stock.changes.name.en,$stock.changes.name.ru) -or
            $actor.portrait.blueprintGuid -cne $stock.changes.portraitGuid) {throw 'Stock change not visible'}
        Write-Host "Patched $($actor.name) $($actor.instance)"
    }
    if ($Step -eq 'gone') {
        Read-Roster absent
        $units=Invoke-GameAction pfkit_control @{operation='units'}
        if (!$units.units.Count -or $ids.Companion -in $units.units.guid -or $ids.MeetingNpc -in $units.units.guid) {
            throw 'Failed to confirm permanent departure'
        }
        $units | ConvertTo-Json -Depth 8 | Set-Content "$case/units.json"
        Save-GameCopy
        return
    }
    if ($Step -eq 'travel') {
        $instance=Read-Roster reserve
        $origin=$ready.area
        foreach ($next in $Destination,$origin) {
            $list=Invoke-GameAction area_exits
            $list | ConvertTo-Json -Depth 6 | Set-Content "$case/exits-$($ready.area).json"
            $exit=$list.exits | Where-Object destination -ceq $next | Select-Object -First 1
            if (!$exit) {throw "No exit to $next"}
            $command=if ($next -ceq $origin) {'area_return'} else {'area_enter'}
            $transition=Invoke-GameAction $command @{instance=$exit.instance;destination=$next}
            $transition | ConvertTo-Json -Depth 6 | Set-Content "$case/travel-$next.json"
            Start-Sleep -Seconds 2
            $null=Read-Roster reserve
            if ((Find-Actor $ids.Companion).instance -cne $instance) {throw 'Different companion after arrival'}
            Write-Host "Arrived at $next with $instance"
        }
    } elseif ($Step -in 'hire','full','camp') {
        Read-Roster absent
        $npc=Find-Actor $ids.MeetingNpc
        $null=Invoke-GameAction move_to_unit @{instance=$npc.instance}
        Save-ModelPreview $npc
        $null=Invoke-GameAction camera_focus @{instance=$npc.instance}
        $null=Invoke-GameAction camera_zoom @{distance=0.05}
        $shot=Invoke-GameAction screenshot
        Copy-Item -LiteralPath $shot.files[0] -Destination "$case/meeting.png"
        $null=Invoke-GameAction camera_reset
        Select-Choice $npc Dialog Greeting Decline
        Read-Roster absent
        if ((Find-Actor $ids.MeetingNpc).instance -cne $npc.instance) {throw 'Meeting NPC changed after decline'}
        Select-Choice $npc Dialog Greeting Join
        $role=if ($Step -eq 'full') {'reserve'} else {'party'}
        $instance=Read-Roster $role
        if ($Step -eq 'full') {
            if ((Read-Game status).party.Count -ne 6) {throw 'Expected full party'}
            $actor=Find-Actor $ids.Companion
            if ($actor.instance -cne $instance) {throw 'Recruited unit is not the one at camp'}
            Select-Choice $actor CampDialog CampCue Later
        } elseif ($Step -eq 'camp') {
            foreach ($key in 'StandDown','Rejoin','StandDown') {
                $actor=Find-Actor $ids.Companion
                if ($actor.instance -cne $instance) {throw 'Camp actor identity changed'}
                Select-Choice $actor CampDialog CampCue $key
                $target=if ($key -eq 'Rejoin') {'party'} else {'reserve'}
                if ((Read-Roster $target) -cne $instance) {throw 'Reserve actor identity changed'}
            }
        }
    } else {
        $role=if ($Step -eq 'return') {'reserve'} else {'party'}
        $instance=Read-Roster $role
        if ($Step -ne 'inspect') {
            $actor=Find-Actor $ids.Companion
            if ($actor.instance -cne $instance) {throw 'Dialogue targets another unit'}
            Save-ModelPreview $actor
            $null=Invoke-GameAction camera_focus @{instance=$actor.instance}
            $null=Invoke-GameAction camera_zoom @{distance=0}
            $shot=Invoke-GameAction screenshot
            Copy-Item -LiteralPath $shot.files[0] -Destination "$case/companion.png"
            $null=Invoke-GameAction camera_reset
            $key=@{reserve='StandDown';return='Rejoin';leave='Farewell'}[$Step]
            Select-Choice $actor CampDialog CampCue $key
            $target=@{reserve='reserve';return='party';leave='absent'}[$Step]
            $null=Read-Roster $target
        }
    }
    $instance | Set-Content "$case/instance.id"
    if ($LevelFeature) {
        $spec=Get-Content -LiteralPath (Join-Path (Split-Path $Manifest) $data.spec) -Raw | ConvertFrom-Json
        $level=Invoke-GameAction companion_level @{instance=$instance;classGuid=$spec.classBuild.classGuid;featureGuid=$LevelFeature}
        if ($level.instance -cne $instance -or $level.level -ne $level.before+1) {throw 'Level did not advance'}
        $level | ConvertTo-Json -Depth 4 | Set-Content "$case/level.json"
    }
    if ($Step -ne 'inspect') {Save-GameCopy}
}

function Invoke-RoomStep($Action) {
    if ($CancelFile -and (Test-Path $CancelFile)) {throw 'CANCELLED'}
    $r=& $bridge control -Arg "room_$Action" -TimeoutMs 20000 | ConvertFrom-Json
    if (!$r.isolated -or $r.pid -ne $run.process -or $r.hash -cne $run.hashes.'PathfinderBridge.dll' -or
        $r.state -ne 'area_ready' -or !$r.control -or $r.gameId -cne $base.GameId -or $r.area -cne $base.area) {
        throw "$Action failed $($r.state) $($r.reason)"
    }
    $s=$r.control | ConvertFrom-Json
    if ($s.action -cne $Action) {throw 'Unexpected room reply'}
    return $s
}
function Wait-RoomOperation {
    $deadline=[datetime]::UtcNow.AddSeconds(60)
    do {
        Start-Sleep -Milliseconds 500
        $s=Invoke-RoomStep read
        if ($s.done) {return $s}
    } while ([datetime]::UtcNow -lt $deadline)
    throw 'Room operation timed out'
}
function Test-RoomBundle {
    $s=Invoke-RoomStep read
    if ($s.loaded -or $s.bundle -or $s.count) {throw 'Room already present'}
    foreach ($pass in 1,2) {
        $null=Invoke-RoomStep load
        $s=Wait-RoomOperation
        Write-Host ($s|ConvertTo-Json -Compress)
        if (!$s.loaded -or !$s.bundle -or $s.count -ne 1 -or !$s.floor -or $s.entry -ne -3 -or $s.exit -ne 3) {
            throw 'Invalid room scene'
        }
        $null=Invoke-RoomStep unload
        $s=Wait-RoomOperation
        if ($s.loaded -or $s.count) {throw 'Scene still present'}
        if ($s.bundle) {throw 'Bundle still present'}
        Write-Host "PASS room cycle $pass"
    }
}

function Switch-RoomArea($action,$destination) {
    $null=Invoke-RoomStep $action
    $base.area=$destination
    Start-Sleep -Seconds 2
    $arrived=Wait-State area_ready
    Assert-Player $base $arrived
}

function Move-ToRoomExit {
    $null=Invoke-RoomStep travel_walk
    $until=[datetime]::UtcNow.AddSeconds(40)
    do {
        Start-Sleep -Milliseconds 500
        $s=Invoke-RoomStep travel_read
    } while (($s.distance -gt .75 -or $s.moving) -and [datetime]::UtcNow -lt $until)
    if ($s.distance -lt 0 -or $s.distance -gt .75 -or $s.moving) {throw 'Exit not reached'}
}

function Test-RoomTravel {
    $roomId='69c26dc75607487a9794b1a028331a74'
    $caves='bad465e5404604346bdf71ef50b3299a'
    $s=Invoke-RoomStep travel_read
    if ($Write) {
        if ($base.area -cne $caves -or !$s.canEnter) {throw 'Expected caves with room installed'}
        Switch-RoomArea travel_enter $roomId
        $s=Invoke-RoomStep travel_read
    }
    Write-Host ($s|ConvertTo-Json -Compress)
    if ($base.area -cne $roomId -or !$s.ready -or !$s.inside -or $s.party -ne $base.party.Count) {throw 'Room not ready'}
    if ($Write) {
        if ($s.distance -lt 3) {throw 'Unexpected starting point'}
        Move-ToRoomExit
    }
    if (!$Write -and ($s.distance -lt 0 -or $s.distance -gt .75 -or $s.moving)) {throw "Exit not reached: $($s.distance)"}
    if ($Write) {Write-Host 'PASS room walk';return}
    Switch-RoomArea travel_exit $caves
    $s=Invoke-RoomStep travel_read
    if ($s.inside -or $s.loaded -or $s.party -ne $base.party.Count) {throw 'Return failed'}
    Write-Host 'PASS cold room return'
}

function Test-BeaconCycle {
    function Assert-Beacon([int]$expected) {
        Start-Sleep -Seconds 2
        $r=& $bridge control -Arg beacon_read -TimeoutMs 20000 | ConvertFrom-Json
        if (!$r.isolated -or $r.pid -ne $run.process -or $r.hash -cne $run.hashes.'PathfinderBridge.dll' -or
            $r.state -ne 'area_ready' -or !$r.control) {throw "Beacon read failed $($r.reason)"}
        Assert-Player $base $r
        $s=$r.control | ConvertFrom-Json
        Write-Host "$DecorPhase $($r.area) $($r.control)"
        if ($s.count -ne $expected -or $s.bundle -ne [bool]$expected) {throw 'Beacon count or bundle mismatch'}
        if ($expected -and (!$s.active -or $s.scene -cne 'Prologue_Caves_1_Static' -or $s.error -gt .01 -or
            [math]::Abs($s.yaw-30) -gt .01 -or !$s.unitScale -or $s.meshes -ne 4 -or !$s.point -or
            $s.range -ne 4 -or $s.intensity -ne 2)) {throw 'Invalid beacon'}
    }
    $caves='bad465e5404604346bdf71ef50b3299a'
    if ($base.area -cne $caves) {throw 'Expected prologue caves'}
    if ($DecorPhase -eq 'removed') {
        if (Test-Path "$env:WOTR_PATH/Mods/PathfinderTestCompanion") {throw 'Mod still installed'}
        Assert-Beacon 0
    } else {
        Assert-Beacon 1
        if ($DecorPhase -eq "editor") {
            $dir=Join-Path (Split-Path $journal) $run.key
            $player | ConvertTo-Json -Depth 6 | Set-Content "$dir/editor.json"
            Write-Host "Editor ready $($run.key)"
            $until=[datetime]::UtcNow.AddMinutes(12)
            try {
                while (!(Test-Path "$dir/STOP") -and [datetime]::UtcNow -lt $until) {
                    if ($CancelFile -and (Test-Path -LiteralPath $CancelFile)) {throw "CANCELLED"}
                    if (!(Get-Process -Id $run.process -ErrorAction Ignore)) {throw "Editor process lost"}
                    Start-Sleep -Seconds 1
                }
            } finally {Remove-Item -LiteralPath "$dir/editor.json" -ErrorAction SilentlyContinue}
        }
        if ($DecorPhase -eq "visit") {
            Switch-RoomArea travel_enter '69c26dc75607487a9794b1a028331a74'
            Assert-Beacon 0
            Move-ToRoomExit
            Switch-RoomArea travel_exit $caves
            Assert-Beacon 1
        }
    }
    Write-Host "PASS beacon $DecorPhase"
}

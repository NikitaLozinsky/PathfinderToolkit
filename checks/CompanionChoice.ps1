# Sourced by SaveCycle inside the isolated WotR scenario.
$ids=@{}
foreach ($item in $registry.objects) {
    if ($item.guid -cnotmatch '^[a-f0-9]{32}$') {throw 'Invalid companion GUID'}
    $ids[$item.key]=$item.guid
}
$declined=$Choice -eq 'Decline'
$answer=if ($declined) {$ids.Decline} else {$ids.Join}

function Assert-CompanionLog([string]$Path,[bool]$Hired) {
    $log=Get-Content -LiteralPath $Path -Raw
    if (!$log -or $log -match 'UnitPlaceOnGroundController: data.View is null[^\r\n]*PathfinderTestCompanion_') {
        throw "Missing log or companion without a view: $Path"
    }
    if ($Hired -and $log -notmatch 'PathfinderTestCompanion_MeetingNpc[^\r\n]*unit destroyed') {
        throw "Meeting NPC destruction not confirmed: $Path"
    }
}

function Read-MeetingDialog {
    $reply=& $bridge dialog_state -Arg "|$($ids.Join),$($ids.Decline)" | ConvertFrom-Json
    if ($reply.state -ne 'area_ready' -or !$reply.isolated -or $reply.pid -ne $run.process -or
        $reply.hash -cne $run.hashes.'PathfinderBridge.dll' -or $reply.gameId -cne $base.gameId) {
        throw "Unexpected dialog session: $($reply.state) $($reply.reason)"
    }
    return $reply
}

function Test-CompanionChoice {
    $dir=Join-Path (Split-Path $journal) $run.key
    if ($Write -or $declined) {
        for ($i=0; $i -lt 15; $i++) {
            Start-Sleep -Seconds 1
            $dialog=Read-MeetingDialog
            if ($dialog.answers.Count) {break}
        }
        $dialog | ConvertTo-Json -Depth 10 | Set-Content "$dir/meeting.json"
        $history=if ($Write) {''} else {$ids.Decline}
        $expectedAnswers=if ($ids.ContainsKey('AskDuty') -and $ids.ContainsKey('InspectPass')) {
            "$($ids.AskDuty),$($ids.InspectPass),$($ids.Join),$($ids.Decline)"
        } else {
            "$($ids.Join),$($ids.Decline)"
        }
        if ($dialog.dialogGuid -cne $ids.Dialog -or $dialog.cueGuid -cne $ids.Greeting -or
            ($dialog.answers -join ',') -cne $expectedAnswers -or ($dialog.selectedHistory -join ',') -cne $history) {
            throw "Unexpected greeting or history in $dir"
        }
    }
    if ($Write) {
        $initial=Send-Command party_state
        if ($initial.state -ne 'area_ready' -or !$initial.isolated -or !$initial.roster.Count -or $initial.partyIssues.Count -or
            $initial.roster.originalGuid -contains $ids.Companion) {throw 'Unexpected initial roster'}
        Assert-Player $base $initial
        $initial | ConvertTo-Json -Depth 12 | Set-Content "$dir/before-choice.json"
        Write-Host "Selecting $Choice once in $($run.key)"
        $result=& $bridge dialog_select -Arg $answer | ConvertFrom-Json
        if ($result.state -ne 'area_ready') {throw "Choice uncertain: $($result.reason). Do not retry."}
    } elseif ($declined) {
        # Both answers must still be offered. Close without changing the saved choice.
        $closed=Send-Command dialog_close
        if ($closed.state -ne 'area_ready') {throw 'Could not close repeat greeting'}
    }
    Start-Sleep -Seconds 3
    $end=Read-MeetingDialog
    $end | ConvertTo-Json -Depth 10 | Set-Content "$dir/after-choice.json"
    if ($end.dialogActive -or ($end.selectedHistory -join ',') -cne $answer) {throw 'Wrong selected history or dialog still open'}
    $scene=Test-AreaUnits $run $player -SnapshotOnly
    $scene | ConvertTo-Json -Depth 8 | Set-Content "$dir/area-state.json"
    $meet=@($scene.items | Where-Object originalGuid -ceq $meetingGuid)
    if ($declined) {
        if ($meet.Count -ne 1 -or !$meet[0].active -or $meet[0].playerFaction) {throw 'Meeting NPC lost'}
        if ($Write) {$script:meetingInstance=$meet[0].instance}
        elseif ($meet[0].instance -cne $script:meetingInstance) {throw 'Meeting NPC recreated'}
    } elseif ($meet.Count) {throw 'Meeting NPC remained after hiring'}
    if ($Write -and $Choice -eq 'Join') {
        if ($end.party.Count -ne $base.party.Count+1 -or
            @($base.party | Where-Object {$_ -cnotin $end.party}).Count) {throw 'Unexpected party change'}
        $base.party=$end.party
    }
    Assert-Player $base $end
}

function Test-CompanionRoster($snapshot) {
    $members=@($snapshot.roster | Where-Object originalGuid -ceq $ids.Companion)
    if ($members.Count -ne [int](!$declined)) {throw 'Missing or duplicate companion'}
    if (!$declined) {
        $member=$members[0]
        $role=if ($full) {'reserve'} else {'party'}
        if ($member.role -cne $role -or $member.guid -cne $ids.Companion -or
            $member.equipment.guid -cnotcontains '6fd0a849531617844b195f452661b2cd' -or
            $member.equipment.guid -cnotcontains 'c65f6fc979d5556489b20e478189cbdd') {throw 'Wrong companion role or gear'}
    }
    $fingerprint=$snapshot.roster | Sort-Object instance |
        Select-Object instance,role,originalGuid,guid,handSet,equipment | ConvertTo-Json -Depth 8 -Compress
    if ($Write) {
        $before=Get-Content (Join-Path (Split-Path $report) 'before-choice.json') -Raw | ConvertFrom-Json
        $others=@($snapshot.roster | Where-Object originalGuid -cne $ids.Companion)
        if (Compare-Object $before.roster $others -Property instance,role,originalGuid,guid) {throw 'Existing roster changed'}
        $script:expectedRoster=$fingerprint
        $script:expectedCampaign=$snapshot.gameId
    } elseif ($fingerprint -cne $script:expectedRoster -or $snapshot.gameId -cne $script:expectedCampaign) {
        throw 'Roster, equipment or campaign changed on reload'
    }
    if (!$declined) {Write-Host "Verified $role $($member.instance) with sword and armor"}
}

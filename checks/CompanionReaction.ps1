function Invoke-BookStep($Action) {
    if ($CancelFile -and (Test-Path $CancelFile)) {throw 'CANCELLED'}
    $r=& $bridge control -Arg "book_$Action" -TimeoutMs 20000 | ConvertFrom-Json
    if (!$r.isolated -or $r.pid -ne $run.process -or $r.hash -cne $run.hashes.'PathfinderBridge.dll' -or
        $r.state -ne 'area_ready' -or !$r.control -or $r.gameId -cne $base.GameId) {throw "$Action failed $($r.state) $($r.reason)"}
    $s=$r.control | ConvertFrom-Json
    if ($s.action -cne $Action -or $s.UniqueId -cne $script:sentryId) {throw "Unexpected reply $($r.control)"}
    return $s
}

function Assert-BookCue($Action,$Cue) {
    $null=Invoke-BookStep $Action
    Start-Sleep -Seconds 2
    $s=Invoke-BookStep read
    Write-Host "$Action $($s.cue) active=$($s.active) reacted=$($s.reacted) rested=$($s.rested) speaker=$($s.speaker)"
    if ($Cue -and $s.cue -cne $Cue -or !$Cue -and $s.dialog) {throw ($s | ConvertTo-Json -Compress)}
    return $s
}

function Test-BookConversation($Branch) {
    $s=Assert-BookCue open 'c4154dc59cc9a464baceee79f2032b76'
    if ($s.active -ne ($Branch -ne 'absent') -or $s.answers -cnotcontains '1fc0fbcb974096f44acad0813bbb2506') {throw 'Wrong opening'}
    $reply='f401774b6096b2047b1764dcbd778e78'
    if ($Branch -eq 'conflict') {
        $s=Assert-BookCue conflict 'f7892b24e57143cba85e1c828f36b9da'
        if ($s.reacted) {throw 'Conflict swallowed'}
    } else {
        if ($Branch -eq 'present') {
            $s=Assert-BookCue ask 'eb016a8fed554fc7b433972cd4aed7cb'
            if (!$s.speaker -or !$s.reacted -or $s.rested) {throw 'Wrong speaker or history'}
            $s=Assert-BookCue next $reply
        } else {
            $s=Assert-BookCue ask $reply
        }
        if ($s.reacted -ne ($Branch -ne 'absent')) {throw 'Invalid reaction history'}
        if ($Branch -eq 'absent') {$script:bookAnswers=$s.answers -join ','}
        elseif ($null -ne $script:bookAnswers -and $script:bookAnswers -cne ($s.answers -join ',')) {throw 'Continuation changed'}
    }
    $null=Assert-BookCue close ''
}

function Test-SentryReaction {
    $savedId=Read-SentrySlot $Id InParty
    if ($script:sentryId -and $script:sentryId -cne $savedId) {throw 'Sentry changed'}
    $script:sentryId=$savedId
    Start-Sleep -Seconds 3
    $s=Invoke-BookStep read
    if (!$s.active -or $s.reacted -ne ($phase -ne 'talk') -or $s.rested -ne ($phase -eq 'replay')) {throw "History mismatch $phase"}
    if ($phase -eq 'talk') {
        $null=Invoke-SentryStep reserve Remote
        Test-BookConversation absent
        $null=Invoke-SentryStep return InParty
        Test-BookConversation conflict
        Test-BookConversation present
        return
    }
    Test-BookConversation repeat
    $before=Invoke-BookStep rest
    $until=[datetime]::UtcNow.AddMinutes(2)
    do {
        Start-Sleep -Seconds 3
        $s=Invoke-BookStep read
        Write-Host "Rest $($s.mode) $($s.Success) $($s.hours) $($s.cue)"
        if ($s.Success -eq 1 -and $s.mode -ne 'Rest') {break}
    } while ([datetime]::UtcNow -lt $until)
    Start-Sleep -Seconds 3
    $s=Invoke-BookStep read
    if ($s.Success -ne 1 -or $s.hours -le $before.hours -or !$s.rested) {throw ($s|ConvertTo-Json -Compress)}
    if ($phase -eq 'rest') {
        if ($s.cue -cne '13c97cbfe4364e3ba4588dc46d48d66a' -or !$s.speaker) {throw 'Missing rest scene'}
        $null=Assert-BookCue close ''
    } elseif ($s.dialog -or $s.mode -ne 'Default') {throw 'Rest scene repeated or interrupted'}
}

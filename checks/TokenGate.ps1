# Run only against a journal created by Bridge.ps1 for this test.
function Assert-TokenBuild($Run,$Reply) {
    $expected=$Run.expected
    $installed=$Run.token
    $report=[ordered]@{
        session=$Run.key
        pid=$Run.process
        attempt=$expected.attempt
        expectedVersion=$expected.version
        actualVersion=$Reply.tokenVersion
        expectedMvid=$expected.mvid
        actualMvid=$Reply.tokenMvid
        active=$Reply.tokenActive
        state=$Reply.state
        reason=$Reply.reason
        match=$false
    }
    $report.match=($Reply.isolated -and $Reply.pid -eq $Run.process -and $Reply.tokenActive -and
        $Reply.tokenVersion -ceq $expected.version -and $Reply.tokenMvid -ceq $expected.mvid -and
        ($Reply.state -eq 'menu_ready' -or $Reply.state -eq 'blocked'))
    $report | ConvertTo-Json | Set-Content "$(Split-Path $PSScriptRoot)/artifacts/bridge/$($Run.key)/build-check.json"
    if ($expected.attempt -ne $installed.attempt) {
        if (!$Reply.isolated -or $Reply.pid -ne $Run.process -or !$Reply.tokenActive -or
            $Reply.state -ne 'blocked' -or $Reply.reason -ne 'token_mvid' -or
            $Reply.tokenVersion -cne $expected.version -or $Reply.tokenMvid -cne $installed.mvid -or
            $Reply.tokenMvid -eq $expected.mvid) {throw 'Stale build test inconclusive'}
        Write-Host "PASS rejected stale $($Reply.tokenMvid) before load"
    } elseif (!$report.match) {
        throw "Runtime build verification failed: $($Reply.state) $($Reply.reason) $($Reply.tokenMvid)"
    } else {
        Write-Host "PASS loaded $($Reply.tokenVersion) $($Reply.tokenMvid)"
    }
}

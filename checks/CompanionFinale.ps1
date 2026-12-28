function Invoke-FinalStep($Action) {
    if ($CancelFile -and (Test-Path $CancelFile)) {throw 'CANCELLED'}
    $r=& $bridge control -Arg "final_$Action" -TimeoutMs 20000 | ConvertFrom-Json
    if (!$r.isolated -or $r.pid -ne $run.process -or $r.hash -cne $run.hashes.'PathfinderBridge.dll' -or
        $r.state -ne 'area_ready' -or !$r.control -or $r.gameId -cne $base.GameId) {throw "$Action failed $($r.state) $($r.reason)"}
    $s=$r.control | ConvertFrom-Json
    if ($s.action -cne $Action -or $s.Chapter -ne 6) {throw 'Unexpected final reply'}
    return $s
}

function Test-SentryFinale {
    $cases=[ordered]@{
        friend=@('576a39685f55468b9229e9714df2a028','Дозорная учила новобранцев|The sentry taught recruits')
        love=@('849acee341ae41baa395de63c2c0bc45','Первое письмо командору|The sentry sealed her first letter')
        left=@('e02f17d63bc74e67bad270a99f25ba0f','После ухода Дозорной|Another guard took')
    }
    Start-Sleep -Seconds 3
    $null=Invoke-FinalStep prepare
    Start-Sleep -Seconds 2
    foreach ($route in $cases.Keys) {
        $null=Invoke-FinalStep $route
        Start-Sleep -Seconds 3
        $s=Invoke-FinalStep read
        Write-Host ($s | ConvertTo-Json -Compress)
        $expected=if ($route -eq 'left') {'ExCompanion'} else {'Remote'}
        if (!$s.active -or !$s.sequence -or $s.state -cne $expected -or $s.Count -ne 1 -or
            $s.Cue -cne $cases[$route][0] -or $s.selected -cne $s.Cue -or $s.Text -notmatch $cases[$route][1]) {
            throw "Unexpected epilogue $route"
        }
        $null=Invoke-FinalStep close
        Start-Sleep -Seconds 2
        if ((Invoke-FinalStep read).active) {throw 'Epilogue still open'}
    }
    Write-Host 'PASS chapter 6 slides'
}

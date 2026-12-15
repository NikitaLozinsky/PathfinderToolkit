# Independent reference values. A negative test changes only a copy of the expected count.
function Assert-TokenCount($Observation,[int]$ExpectedCount) {
    if ($Observation.tokenCount -ne $ExpectedCount) {
        throw "ASSERT count expected=$ExpectedCount actual=$($Observation.tokenCount)"
    }
    if ($null -eq $Observation.tokenStacks -or $Observation.tokenStacks.Count -ne $ExpectedCount -or
        ($ExpectedCount -eq 1 -and $Observation.tokenStacks[0] -ne 1)) {throw 'ASSERT stack sizes'}
}

function Read-Token([string]$Step,[int]$Count) {
    $r=Send-Command inspect
    $r|ConvertTo-Json|Set-Content "$Evidence/$Step.json"
    if ($r.state -ne 'area_ready' -or !$r.isolated -or $null -eq $r.tokenStacks) {throw "Inspect failed $($r.reason)"}
    Assert-TokenCount $r $Count
    if ($Step -eq 'control') {
        if ($r.tokenActive -or $r.tokenRegistered) {throw 'ASSERT control contains token'}
        return
    }
    if (!$r.tokenRegistered -or !$r.tokenIcon -or !$r.localeRestored -or !$r.tokenActive -or
        $r.tokenMvid -cne $run.expected.mvid) {throw "ASSERT identity, icon or language restore at $Step"}
    foreach ($lang in 'tokenRu','tokenEn') {
        $expected=if ($lang -eq 'tokenRu') {
            'Жетон исследователя','Памятный жетон экспедиции.'
        } else {"Explorer's Token",'A souvenir from the expedition.'}
        $actual=$r.$lang
        # This mod set decorates vendor trash. Keep the full rendered name in the report.
        $decorated=$expected[0]+' <b><color=#808080FF>[Trash]</color></b>'
        if ($actual.Count -ne 3 -or $actual[0] -cne $expected[0] -or $actual[1] -cne $expected[1] -or
            ($Count -and $actual[2] -cne $expected[0] -and $actual[2] -cne $decorated)) {throw "ASSERT $Step $lang got $actual"}
    }
}
function Invoke-TokenAction([string]$Action) {
    $r=Send-Command $Action
    if ($r.state -ne 'area_ready' -or !$r.isolated -or $r.tokenMvid -cne $run.expected.mvid) {
        throw "$Action failed: $($r.state) $($r.reason)"
    }
    Assert-TokenCount $r 1
}
function Test-TokenPhase($Phase,$Profile) {
    if ($Phase -eq 'control') {Read-Token control 0;return}
    if ($Phase -eq 'grant') {
        Read-Token initial 0
        Invoke-TokenAction grant
        Read-Token granted $ExpectedCount
        Invoke-TokenAction grant
        Read-Token repeated 1
        return
    }
    Read-Token reload 1
    Invoke-TokenAction grant
    Read-Token persisted 1
    Invoke-TokenAction inventory
    Start-Sleep -Seconds 3
    Invoke-TokenAction filter
    Start-Sleep -Seconds 3
    Invoke-TokenAction capture
    $png="$Profile/inventory.png"
    $until=[datetime]::UtcNow.AddSeconds(30)
    do {
        Start-Sleep -Milliseconds 500
        if ([datetime]::UtcNow -gt $until) {throw 'Screenshot incomplete'}
        if (Test-Path $png) {
            try {$bytes=[IO.File]::ReadAllBytes($png)} catch [IO.IOException] {continue}
            if ($bytes.Length -gt 1024 -and [BitConverter]::ToString($bytes,0,8) -eq '89-50-4E-47-0D-0A-1A-0A' -and
                [BitConverter]::ToString($bytes,$bytes.Length-8) -eq '49-45-4E-44-AE-42-60-82') {
                [IO.File]::WriteAllBytes("$Evidence/inventory.png",$bytes)
                return
            }
        }
    } while ($true)
}

param([Parameter(Mandatory)][string]$SaveId, [switch]$ReadOnly,
    [string]$TokenAttempt, [string]$StaleAttempt, [switch]$BuildOnly,
    [string]$Evidence, [switch]$Control, [ValidateSet(1,2)][int]$ExpectedCount=1)
$ErrorActionPreference='Stop'
. "$PSScriptRoot/Saves.ps1"
. "$PSScriptRoot/TokenGate.ps1"
if (($StaleAttempt -or $BuildOnly) -and !$TokenAttempt) {throw 'TokenAttempt required'}
if ($StaleAttempt -and !$BuildOnly) {throw 'StaleAttempt requires BuildOnly'}
if ($Evidence) {
    . "$PSScriptRoot/TokenAssertions.ps1"
    if ($BuildOnly -or $StaleAttempt -or ($Control -and $TokenAttempt) -or (!$Control -and !$TokenAttempt)) {throw 'Invalid scenario'}
    if ($Control) {$ReadOnly=$true}
} elseif ($Control) {throw 'Missing evidence directory'}
if (!$Evidence -and $TokenAttempt -and !$ReadOnly -and !$BuildOnly) {throw 'Token requires ReadOnly or BuildOnly'}
$bridge=Join-Path $PSScriptRoot 'Bridge.ps1'
$journal=Join-Path (Split-Path $PSScriptRoot) 'artifacts/bridge/run.json'
function Send-Command([string]$Command) {
    if ($Evidence -and !$startedWrite -and ((Test-Path "$Evidence/CANCEL") -or (Test-Path "$(Split-Path $Evidence)/CANCEL"))) {throw 'CANCELLED'}
    $r=& $bridge $Command | ConvertFrom-Json
    if (!$r.state) {throw 'Missing reply'}
    Write-Host "$Command $($r.pid) $($r.state) $($r.reason) frame=$($r.frame)"
    return $r
}
function Wait-State([string]$State) {
    $until=[datetime]::UtcNow.AddMinutes(6)
    $dismissed=$false
    while ([datetime]::UtcNow -lt $until) {
        $r=Send-Command status
        if ($State -eq 'menu_ready' -and $TokenAttempt -and $r.state -eq 'blocked') {
            if ($BuildOnly) {return $r}
            if ($r.reason -ne 'umm') {Assert-TokenBuild $run $r}
        }
        if ($r.state -eq $State -and $r.isolated) {return $r}
        if ($r.state -eq 'blocked' -and $r.reason -eq 'umm' -and !$dismissed -and $State -eq 'menu_ready') {
            $null=Send-Command dismiss
            $dismissed=$true
        } elseif ($r.state -notin 'loading','connecting','timeout','saving','busy') {
            throw "Expected $State, got $($r.state) $($r.reason)"
        }
        Start-Sleep -Seconds 3
    }
    throw "Timeout waiting for $State"
}
function Assert-Player($Expected,$Actual) {
    foreach ($field in 'gameId','area','money') {
        if ($Actual.$field -ne $Expected.$field) {throw "Mismatch $field"}
    }
    if ($null -eq $Expected.heroId -or $Actual.heroId -cne $Expected.heroId -or !$Actual.party.Count -or
        ($Actual.party -join ',') -cne ($Expected.party -join ',')) {throw 'Hero or party mismatch'}
}
function Invoke-SaveSession([string]$Id,[bool]$Write) {
    if ($Id -cnotmatch '^[A-F0-9]{64}$') {throw 'Expected a SHA256 from Import-TestCopy'}
    $base=Get-SlotInfo (Join-Path $library "$Id.zks") -WithPlayer
    if ($base.status -ne 'indexed' -or $base.id -ne $Id -or $base.Type -ne 'Manual') {throw 'Invalid source'}
    & $bridge start -SaveId $Id -TokenAttempt $TokenAttempt -StaleAttempt $StaleAttempt | Out-Host
    $run=Get-Content $journal -Raw|ConvertFrom-Json
    $profile=Join-Path $profileRoot $run.key
    $startedWrite=$false
    try {
        if ($Evidence) {
            $phase=if ($Control) {'control'} elseif ($Write) {'grant'} else {'reload'}
            $run.key | Set-Content "$Evidence/$phase.key"
        }
        $menu=Wait-State menu_ready
        if ($TokenAttempt) {
            Assert-TokenBuild $run $menu
            if ($StaleAttempt) {
                $refused=Send-Command load
                if ($refused.state -ne 'blocked' -or $refused.reason -ne 'token_mvid') {throw 'Stale load gate failed'}
            }
            if ($BuildOnly) {return}
        }
        if ($menu.slots -ne 1) {throw 'Expected exactly one slot'}
        $response=Send-Command load
        if ($response.state -ne 'loading') {throw 'Load refused'}
        $player=Wait-State area_ready
        Assert-Player $base $player
        Write-Host "Verified party=$($player.party.Count) money=$($player.money)"
        if ($Evidence) {Test-TokenPhase $phase $profile}
        if (!$Write -and !$Control) {return}
        $startedWrite=$true
        $response=Send-Command save
        if ($response.state -eq 'blocked') {$startedWrite=$false;throw "Save refused: $($response.reason)"}
        $saved=Wait-State saved
        $startedWrite=$false
        if ($saved.output -notmatch '^Manual_\d+_PFKITRESULT\.zks$') {throw 'Unexpected output'}
        if ((Get-FileHash "$profile/Manual_1_PFKIT.zks").Hash -ne $Id) {throw 'Source changed'}
        if ($Control) {return}
        $new=Import-TestCopy (Join-Path $profile $saved.output)
        if (!$TokenAttempt) {$base.Money=[long]$base.Money+1}
        Assert-Player $base $saved
        if ($new.money -ne $base.Money -or $new.id -eq $Id) {throw 'Invalid persisted state'}
        if ($Evidence) {$new.id | Set-Content "$Evidence/result.id"}
        return $new.id
    } finally {
        if ($startedWrite) {
            # Never close the process during a pending commit.
            $end=[datetime]::UtcNow.AddMinutes(6)
            do {
                $final=Send-Command status
                if ($final.state -in 'saved','failed','offline','area_ready') {break}
                if ([datetime]::UtcNow -gt $end) {throw 'Write state unknown. Inspect run.json before restoring.'}
                Start-Sleep -Seconds 2
            } while ($true)
        }
        & $bridge stop | Out-Host
        & $bridge restore | Where-Object {$_ -is [string]} | Out-Host
    }
}
if ($BuildOnly) {$ReadOnly=$true}
$result=Invoke-SaveSession $SaveId (!$ReadOnly)
if (!$ReadOnly) {
    Write-Host "Cold reload $result"
    Invoke-SaveSession $result $false
}
if ($BuildOnly) {'PASS build gate'} else {'PASS save cycle'}

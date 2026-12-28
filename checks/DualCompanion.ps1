param([Parameter(Mandatory)][ValidatePattern('^[A-F0-9]{64}$')][string]$SaveId, [switch]$ReloadOnly, [string]$ExpectedSentryId='', [string]$ExpectedScoutId='')
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
. "$PSScriptRoot/Saves.ps1"

$scoutDir="$root/artifacts/companion-scaffold/PathfinderScoutCompanion"
$genJson=& py -3.13 -B "$root/src/Metadata/companion_scaffold.py" "$root/recipes/companion-scout.spec.json" --out $scoutDir
if ($LASTEXITCODE -ne 0) {throw "Scaffold generation failed: $genJson"}
$gen=$genJson | ConvertFrom-Json
Write-Host "Generated PathfinderScoutCompanion Companion=$($gen.guids.Companion) MeetingNpc=$($gen.guids.MeetingNpc)"

& dotnet build "$scoutDir/PathfinderScoutCompanion.csproj" -c Release
if ($LASTEXITCODE -ne 0) {throw 'Scout build failed'}

$sentryReg=Get-Content "$root/src/TestCompanion/blueprint-ids.json" -Raw | ConvertFrom-Json
$sentryNpc=($sentryReg.objects | Where-Object key -ceq MeetingNpc).guid
$sentryComp=($sentryReg.objects | Where-Object key -ceq Companion).guid
$sentryDlg=($sentryReg.objects | Where-Object key -ceq Dialog).guid
$sentryJoin=($sentryReg.objects | Where-Object key -ceq Join).guid

$scoutNpc=$gen.guids.MeetingNpc
$scoutComp=$gen.guids.Companion
$scoutDlg=$gen.guids.Dialog
$scoutJoin=$gen.guids.Join

$sentryBin="$root/src/TestCompanion/bin/Release/net48"
$scoutBin="$scoutDir/bin/Release/net48"
$modsRoot=Join-Path $env:WOTR_PATH 'Mods'
$destSentry=Join-Path $modsRoot 'PathfinderTestCompanion'
$destScout=Join-Path $modsRoot 'PathfinderScoutCompanion'

if ((Test-Path $destSentry) -or (Test-Path $destScout) -or (Get-Process Wrath -ErrorAction SilentlyContinue) -or (Test-Path "$root/artifacts/bridge/run.json")) {
    throw 'Close WotR or clean existing test mods first'
}

$backup="$root/artifacts/companion-test/dual-$([guid]::NewGuid().ToString('N'))"
New-Item $backup -ItemType Directory | Out-Null
New-Item $destSentry -ItemType Directory | Out-Null
New-Item $destScout -ItemType Directory | Out-Null

$bridge="$PSScriptRoot/Bridge.ps1"
$journal="$root/artifacts/bridge/run.json"

function Send-Cmd([string]$Cmd, [string]$Arg='', [int]$Timeout=20000) {
    $r=if ($Arg) { (& $bridge $Cmd -Arg $Arg -TimeoutMs $Timeout | ConvertFrom-Json) } else { (& $bridge $Cmd -TimeoutMs $Timeout | ConvertFrom-Json) }
    Write-Host "$Cmd $($r.pid) $($r.state) $($r.reason) frame=$($r.frame)"
    $r
}

function Wait-Until([string[]]$States, [int]$LimitSec=240) {
    $end=[datetime]::UtcNow.AddSeconds($LimitSec)
    while ([datetime]::UtcNow -lt $end) {
        $r=Send-Cmd status
        if ($r.state -eq 'blocked' -and $r.reason -eq 'umm') {$null=Send-Cmd dismiss; Start-Sleep -Seconds 1; continue}
        if ($r.state -in $States) {return $r}
        if ($r.state -eq 'offline') {throw "Game exited unexpectedly: $($r.reason)"}
        Start-Sleep -Seconds 2
    }
    throw "Timeout waiting for $($States -join '/')"
}

function Run-Session([string]$SlotId, [bool]$WriteSession) {
    $base=Get-SlotInfo (Join-Path $library "$SlotId.zks") -WithPlayer
    & $bridge start -SaveId $SlotId -Story -CompanionTest -RosterCycle | Out-Host
    $run=Get-Content $journal -Raw | ConvertFrom-Json
    $profile=Join-Path $profileRoot $run.key
    try {
        $menu=Wait-Until @('menu_ready')
        $null=Send-Cmd load
        $ready=Wait-Until @('area_ready')
        if (!$ready.isolated -or $ready.gameId -cne $base.GameId) {throw 'Wrong profile'}
        Start-Sleep -Seconds 3

        if ($WriteSession) {
            # 1. Verify both MeetingNpc units spawned in the same area
            $units=Send-Cmd area_units
            $uSentry=@($units.units.items | Where-Object {$_.originalGuid -ceq $sentryNpc -and $_.active})
            $uScout=@($units.units.items | Where-Object {$_.originalGuid -ceq $scoutNpc -and $_.active})
            if ($uSentry.Count -ne 1 -or $uScout.Count -ne 1) {
                throw "Expected both NPCs in area: sentry=$($uSentry.Count) scout=$($uScout.Count)"
            }
            Write-Host "Both NPCs present: Sentry=$($uSentry[0].instance) Scout=$($uScout[0].instance)"

            # 2. Recruit Sentry (Дозорная)
            $null=Send-Cmd dialog_open "$sentryDlg|$sentryNpc"
            Start-Sleep -Seconds 2
            $d1=Send-Cmd dialog_state
            if (!$d1.dialogActive -or $d1.dialogGuid -cne $sentryDlg) {throw "Sentry dialog failed: active=$($d1.dialogActive) dlg=$($d1.dialogGuid) $($d1.state) $($d1.reason)"}
            $s1=Send-Cmd dialog_select $sentryJoin
            Start-Sleep -Seconds 2

            # 3. Recruit Scout (Разведчик)
            $null=Send-Cmd dialog_open "$scoutDlg|$scoutNpc"
            Start-Sleep -Seconds 2
            $d2=Send-Cmd dialog_state
            if (!$d2.dialogActive -or $d2.dialogGuid -cne $scoutDlg) {throw "Scout dialog failed: active=$($d2.dialogActive) dlg=$($d2.dialogGuid) $($d2.state) $($d2.reason)"}
            $s2=Send-Cmd dialog_select $scoutJoin
            Start-Sleep -Seconds 2

            # 4. Verify BOTH are in active party (3 members total)
            $pBoth=Send-Cmd party_state
            $rSentry=@($pBoth.roster | Where-Object {$_.originalGuid -ceq $sentryComp})
            $rScout=@($pBoth.roster | Where-Object {$_.originalGuid -ceq $scoutComp})
            if ($rSentry.Count -ne 1 -or $rScout.Count -ne 1 -or $rSentry[0].role -cne 'party' -or $rScout[0].role -cne 'party') {
                throw "Expected both recruited in party: sentry=$($rSentry.Count)/$($rSentry[0].role) scout=$($rScout.Count)/$($rScout[0].role)"
            }
            if ($rSentry[0].instance -ceq $rScout[0].instance) {throw 'Identical instance IDs'}
            $script:dualSentryId=$rSentry[0].instance
            $script:dualScoutId=$rScout[0].instance
            Write-Host "Both recruited in party! Sentry=$($rSentry[0].instance) ($($rSentry[0].name)) Scout=$($rScout[0].instance) ($($rScout[0].name))"

            # 5. Send ONLY Sentry to reserve -> verify independent states (Sentry=reserve, Scout=party)
            $resv=Send-Cmd control 'reserve'
            if ($resv.state -ne 'area_ready' -or !$resv.control) {throw "Sentry reserve failed: $($resv.state) $($resv.reason)"}
            Start-Sleep -Seconds 2
            $pIndep=Send-Cmd party_state
            $rSentry2=@($pIndep.roster | Where-Object {$_.originalGuid -ceq $sentryComp})
            $rScout2=@($pIndep.roster | Where-Object {$_.originalGuid -ceq $scoutComp})
            if ($rSentry2.Count -ne 1 -or $rSentry2[0].role -cne 'reserve' -or $rScout2.Count -ne 1 -or $rScout2[0].role -cne 'party') {
                throw "Independent states failed: sentry=$($rSentry2[0].role) scout=$($rScout2[0].role)"
            }
            Write-Host "Independent states verified before save: Sentry=reserve, Scout=party"

            # 6. Save isolated slot
            $sv=Send-Cmd save
            if ($sv.state -ne 'saving') {throw "Save refused: $($sv.state) $($sv.reason)"}
            $saved=Wait-Until @('saved') 180
            $new=Import-TestCopy (Join-Path $profile $saved.output)
            Write-Host "Saved dual companion copy: $($new.id)"
            return $new.id
        } else {
            # Cold reload verification!
            $pReload=Send-Cmd party_state
            $rSentry=@($pReload.roster | Where-Object {$_.originalGuid -ceq $sentryComp})
            $rScout=@($pReload.roster | Where-Object {$_.originalGuid -ceq $scoutComp})
            if ($rSentry.Count -ne 1 -or $rSentry[0].role -cne 'reserve' -or $rSentry[0].instance -cne $script:dualSentryId) {
                throw "Reloaded Sentry mismatch: count=$($rSentry.Count) role=$($rSentry[0].role) id=$($rSentry[0].instance)"
            }
            if ($rScout.Count -ne 1 -or $rScout[0].role -cne 'party' -or $rScout[0].instance -cne $script:dualScoutId) {
                throw "Reloaded Scout mismatch: count=$($rScout.Count) role=$($rScout[0].role) id=$($rScout[0].instance)"
            }
            $units=Send-Cmd area_units
            $extraNpc=@($units.units.items | Where-Object {($_.originalGuid -ceq $sentryNpc -or $_.originalGuid -ceq $scoutNpc) -and $_.active})
            if ($extraNpc.Count -ne 0) {throw "Unexpected MeetingNpc after recruitment: $($extraNpc.Count)"}
            # No room bundle in this installation. A refused transition must leave both units in place.
            $refused=Send-Cmd control room_travel_enter
            if ($refused.state -ne 'blocked' -or $refused.reason -ne 'room_travel_blocked') {throw 'Missing room accepted'}
            $after=Send-Cmd status
            if (!$after.isolated -or $after.state -ne 'area_ready' -or $after.area -cne $ready.area -or
                ($after.party -join ',') -cne ($ready.party -join ',')) {throw 'Party changed after missing room'}
            Write-Host 'PASS missing room refused'
            Write-Host "Cold reload verified! Sentry=$($rSentry[0].instance) (reserve, $($rSentry[0].name)), Scout=$($rScout[0].instance) (party, $($rScout[0].name)), extraNpc=0"
            return $null
        }
    } finally {
        $proc=Get-Process -Id $run.process -ErrorAction SilentlyContinue
        if ($proc) {& $bridge stop | Out-Host}
        & $bridge restore | Out-Host
    }
}

try {
    foreach ($f in 'Info.json','PathfinderTestCompanion.dll') {Copy-Item "$sentryBin/$f" $destSentry}
    foreach ($f in 'Info.json','PathfinderScoutCompanion.dll') {Copy-Item "$scoutBin/$f" $destScout}

    if ($ReloadOnly) {
        $script:dualSentryId=$ExpectedSentryId
        $script:dualScoutId=$ExpectedScoutId
        $null=Run-Session $SaveId $false
    } else {
        $dualSave=@(Run-Session $SaveId $true)[-1]
        Start-Sleep -Seconds 3
        $null=Run-Session $dualSave $false
    }
    Write-Host "PASS dual companion recruitment and independent states!"
} finally {
    if ((Get-Process Wrath -ErrorAction SilentlyContinue) -or (Test-Path $journal)) {
        throw "Pending Bridge session! Restore before removing test mods. Backup=$backup"
    }
    if (Test-Path $destSentry) {Move-Item $destSentry "$backup/sentry"}
    if (Test-Path $destScout) {Move-Item $destScout "$backup/scout"}
}

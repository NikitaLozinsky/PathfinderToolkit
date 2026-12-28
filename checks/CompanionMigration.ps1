param([string]$BaselineDir = 'artifacts/baseline-22.1.1')
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/Saves.ps1"

$root = Split-Path $PSScriptRoot
$pwsh = (Get-Process -Id $PID).Path
$bridge = Join-Path $PSScriptRoot 'Bridge.ps1'
$journal = Join-Path $root 'artifacts/bridge/run.json'
$base = (Resolve-Path -LiteralPath (Join-Path $root $BaselineDir)).Path
$destMod = Join-Path $env:WOTR_PATH 'Mods/PathfinderTestCompanion'

if ((Test-Path -LiteralPath $destMod) -or (Get-Process Wrath,Kingmaker -ErrorAction SilentlyContinue) -or (Test-Path -LiteralPath $journal)) {
    throw 'Close WotR and clear any pending Bridge/TestCompanion installation first.'
}

# 1. Lock baseline A (versions, hashes, and copies) before any live run
& "$PSScriptRoot/VerifyCompanionBaseline.ps1" -Directory $base | Out-Host
$baseManifest = Get-Content (Join-Path $base 'manifest.json') -Raw | ConvertFrom-Json
$afterId = $baseManifest.after
$afterInLibrary = Join-Path $library "$afterId.zks"
if (!(Test-Path -LiteralPath $afterInLibrary -PathType Leaf)) {
    $imported = Import-TestCopy (Join-Path $base "saves/$afterId.zks") $afterId
    if ($imported.id -cne $afterId) { throw 'Imported baseline after save hash mismatch' }
} elseif ((Get-FileHash -LiteralPath $afterInLibrary).Hash -cne $afterId) {
    throw 'Library copy of baseline after save failed SHA-256 check'
}

$runTag = (Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + ([guid]::NewGuid().ToString('N').Substring(0, 8))
$work = Join-Path $root "artifacts/companion-migration/live-$runTag"
New-Item -ItemType Directory -Path $work -Force | Out-Null

# 2. Build & statically verify package B (0.2.0) and negative runtime-broken package B_broken
$fixture = Join-Path $PSScriptRoot 'fixtures/TestCompanionV2'
$validateScript = Join-Path $root 'src/Token/ValidateBlueprintIds.ps1'

function Build-Variant([string]$SubDir, [string]$Defines = '') {
    $dir = Join-Path $work $SubDir
    New-Item -ItemType Directory -Path $dir | Out-Null
    Copy-Item "$fixture/*" $dir
    Copy-Item "$base/companion/blueprint-ids.json" "$dir/blueprint-ids.released.json"
    $argsList = @('build', "$dir/TestCompanionV2.csproj", '-c', 'Release', '--nologo', "-p:PwshExe=$pwsh", "-p:ValidateScript=$validateScript")
    if ($Defines) { $argsList += "-p:DefineConstants=$Defines" }
    & dotnet @argsList | Out-Host
    if ($LASTEXITCODE) { throw "Build failed for $SubDir" }
    return (Join-Path $dir 'bin/Release/net48')
}

dotnet build "$root/src/Metadata" -c Release --nologo | Out-Host
if ($LASTEXITCODE) { throw 'Metadata build failed' }

$binB = Build-Variant 'build-B'
$mcJson = & py -3.13 -B "$root/src/Metadata/modcheck.py" WOTR (Join-Path $work 'build-B') $binB --previous "$base/companion/blueprint-ids.json"
if ($LASTEXITCODE -ne 0) { throw "Static modcheck failed for package B: $mcJson" }
Set-Content -LiteralPath (Join-Path $work 'modcheck-B.json') -Value $mcJson -Encoding utf8

$binBroken = Build-Variant 'build-B-broken' 'BROKEN_COMPANION_GUID'
$pkgA = Join-Path $base 'companion'

function Get-Mvid([string]$DllPath) {
    $bytes = [IO.File]::ReadAllBytes($DllPath)
    $stream = [IO.MemoryStream]::new($bytes)
    try {
        $pe = [Reflection.PortableExecutable.PEReader]::new($stream)
        try {
            $mr = [Reflection.Metadata.PEReaderExtensions]::GetMetadataReader($pe)
            return $mr.GetGuid($mr.GetModuleDefinition().Mvid).ToString()
        } finally { $pe.Dispose() }
    } finally { $stream.Dispose() }
}

$plan = [ordered]@{
    runId = $runTag
    gameExpected = $baseManifest.game
    ummExpected = $baseManifest.umm
    baselineBridgeSha256 = $baseManifest.files.'bridge/PathfinderBridge.dll'
    sourceAfterSaveId = $afterId
    packageA = [ordered]@{
        version = '0.1.0'
        dllSha256 = (Get-FileHash "$pkgA/PathfinderTestCompanion.dll").Hash
        infoSha256 = (Get-FileHash "$pkgA/Info.json").Hash
        mvid = Get-Mvid "$pkgA/PathfinderTestCompanion.dll"
    }
    packageB = [ordered]@{
        version = '0.2.0'
        dllSha256 = (Get-FileHash "$binB/PathfinderTestCompanion.dll").Hash
        infoSha256 = (Get-FileHash "$binB/Info.json").Hash
        mvid = Get-Mvid "$binB/PathfinderTestCompanion.dll"
    }
    packageBroken = [ordered]@{
        version = '0.2.0'
        dllSha256 = (Get-FileHash "$binBroken/PathfinderTestCompanion.dll").Hash
        infoSha256 = (Get-FileHash "$binBroken/Info.json").Hash
        mvid = Get-Mvid "$binBroken/PathfinderTestCompanion.dll"
    }
}
$plan | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $work 'plan.json') -Encoding utf8

$companionGuid = '4000eeeec53b4122aa8e8b893e3ca048'
$meetingGuid = '9d0e8767d8ae4536b0667a9cb71644bc'
$stateVersionGuid = 'e8b14c2a7d934f06b5c1a9e2d4f80202'
$swordGuid = '6fd0a849531617844b195f452661b2cd'
$armorGuid = 'c65f6fc979d5556489b20e478189cbdd'
$ringGuid = 'f333bf86cd122974792162cbcd27c9ed'

function Invoke-WithModPackage([string]$StepName, [string]$PkgDir, [scriptblock]$Body) {
    if ((Test-Path -LiteralPath $destMod) -or (Get-Process Wrath -ErrorAction SilentlyContinue) -or (Test-Path -LiteralPath $journal)) {
        throw "Dirty state before step $StepName"
    }
    $known = @{
        'Info.json' = (Get-FileHash "$PkgDir/Info.json").Hash
        'PathfinderTestCompanion.dll' = (Get-FileHash "$PkgDir/PathfinderTestCompanion.dll").Hash
    }
    $stepDir = Join-Path $work $StepName
    New-Item -ItemType Directory -Path $stepDir -Force | Out-Null
    $known | ConvertTo-Json | Set-Content "$stepDir/installed-manifest.json" -Encoding utf8
    New-Item -ItemType Directory -Path $destMod | Out-Null
    try {
        foreach ($f in $known.Keys) {
            Copy-Item -LiteralPath "$PkgDir/$f" -Destination $destMod
            if ((Get-FileHash "$destMod/$f").Hash -cne $known[$f]) { throw "Copy mismatch for $f" }
        }
        & $Body $stepDir
    } finally {
        if ((Get-Process Wrath -ErrorAction SilentlyContinue) -or (Test-Path -LiteralPath $journal)) {
            throw "Pending WotR/Bridge session in $StepName. Inspect before removing $destMod."
        }
        if (Test-Path -LiteralPath $destMod) {
            if ((Get-Item -LiteralPath $destMod).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Unexpected link' }
            foreach ($item in Get-ChildItem -LiteralPath $destMod -Force) {
                if ($item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw "Unexpected path $item" }
                if ($item.Name -match '^PathfinderTestCompanion\.dll\.\d+\.cache$') { continue }
                if ((Get-FileHash -LiteralPath $item.FullName).Hash -cne $known[$item.Name]) { throw "Preserved conflict $item" }
            }
            Move-Item -LiteralPath $destMod -Destination (Join-Path $stepDir 'uninstalled-mod')
        }
    }
}

function Wait-BridgeState([string]$Target, [int]$MaxSeconds = 360) {
    $until = [datetime]::UtcNow.AddSeconds($MaxSeconds)
    $dismissed = $false
    while ([datetime]::UtcNow -lt $until) {
        $r = & $bridge status | ConvertFrom-Json
        Write-Host "status $($r.pid) $($r.state) $($r.reason) frame=$($r.frame)"
        if ($r.state -eq $Target -and $r.isolated) { return $r }
        if ($r.state -eq 'blocked' -and $r.reason -eq 'umm' -and !$dismissed -and $Target -eq 'menu_ready') {
            $null = & $bridge dismiss
            $dismissed = $true
        } elseif ($r.state -notin 'loading', 'connecting', 'timeout', 'saving', 'busy') {
            return $r
        }
        Start-Sleep -Seconds 3
    }
    throw "Timeout waiting for $Target"
}

function Read-FullPartyState {
    for ($i = 0; $i -lt 15; $i++) {
        Start-Sleep -Seconds 1
        $s = & $bridge party_state | ConvertFrom-Json
        if ($s.state -eq 'area_ready' -and $s.isolated -and !$s.partyIssues.Count -and $s.portraits.Count -eq $s.party.Count) {
            return $s
        }
    }
    throw 'Failed to obtain clean party_state with portraits'
}

$env:PFKIT_BASELINE_BRIDGE = $base
try {
    # STEP 1: Live broken-GUID detection on copy of A's save
    Write-Host '=== STEP 1: broken-guid live detection ==='
    $brokenSessionKey = $null
    Invoke-WithModPackage '01-broken-guid' $binBroken {
        param($stepDir)
        & $bridge start -SaveId $afterId -CompanionTest | Out-Host
        $run = Get-Content $journal -Raw | ConvertFrom-Json
        $script:brokenSessionKey = $run.key
        try {
            $menu = Wait-BridgeState 'menu_ready'
            if ($menu.state -ne 'menu_ready') { throw "Unexpected menu state: $($menu.state) $($menu.reason)" }
            $liveGameLog = Join-Path $HOME 'AppData/LocalLow/Owlcat Games/Pathfinder Wrath Of The Righteous/GameLogFull.txt'
            $logStartLen = if (Test-Path -LiteralPath $liveGameLog) { (Get-Item -LiteralPath $liveGameLog).Length } else { 0 }
            $load = & $bridge load | ConvertFrom-Json
            if ($load.state -ne 'loading') { throw "Load refused: $($load.state) $($load.reason)" }
            $deadline = [datetime]::UtcNow.AddSeconds(120)
            $postLoad = $null
            while ([datetime]::UtcNow -lt $deadline) {
                Start-Sleep -Seconds 3
                $st = & $bridge status | ConvertFrom-Json
                Write-Host "broken-check $($st.pid) $($st.state) $($st.reason) frame=$($st.frame)"
                if ($st.state -in 'blocked', 'menu_ready', 'area_ready', 'failed', 'unknown') {
                    $postLoad = $st
                    break
                }
                if ($st.state -eq 'loading' -and $st.reason -eq 'None' -and (Test-Path -LiteralPath $liveGameLog)) {
                    $fs = [IO.File]::Open($liveGameLog, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::ReadWrite)
                    try {
                        if ($fs.Length -gt $logStartLen) {
                            $fs.Position = $logStartLen
                            $tail = [IO.StreamReader]::new($fs).ReadToEnd()
                            if ($tail.Contains("Failed to load blueprint by guid $companionGuid")) {
                                $postLoad = $st
                                break
                            }
                        }
                    } finally { $fs.Dispose() }
                }
            }
            $postLoad | ConvertTo-Json -Depth 6 | Set-Content "$stepDir/post-load.json" -Encoding utf8
        } finally {
            if (Get-Process -Id $run.process -ErrorAction SilentlyContinue) { & $bridge stop | Out-Host }
            & $bridge restore | Out-Host
        }
        $bridgeArch = Join-Path $root "artifacts/bridge/$($run.key)"
        $needle = "Failed to load blueprint by guid $companionGuid"
        $hit = Select-String -Path "$bridgeArch/GameLogFull.txt","$bridgeArch/Player.log" -SimpleMatch $needle -ErrorAction SilentlyContinue
        if (!$hit) {
            throw "Expected broken GUID error '$needle' in $bridgeArch logs"
        }
        Write-Host "PASS live broken-GUID caught: $needle (session=$($run.key))"
    }

    # STEP 2: Upgrade A -> B (0.2.0) and save new slot B_saved
    Write-Host '=== STEP 2: upgrade A -> B and write new slot ==='
    $savedIdB = $null
    $upgradeSessionKey = $null
    $expectedFingerprintB = $null
    $companionInstance = $null

    Invoke-WithModPackage '02-upgrade-write' $binB {
        param($stepDir)
        $profileDir = $null
        $startedWrite = $false
        & $bridge start -SaveId $afterId -CompanionTest | Out-Host
        $run = Get-Content $journal -Raw | ConvertFrom-Json
        $script:upgradeSessionKey = $run.key
        $profileDir = Join-Path $profileRoot $run.key
        try {
            $menu = Wait-BridgeState 'menu_ready'
            if ($menu.state -ne 'menu_ready') { throw "Menu failed: $($menu.state) $($menu.reason)" }
            $load = & $bridge load | ConvertFrom-Json
            if ($load.state -ne 'loading') { throw 'Load refused' }
            $area = Wait-BridgeState 'area_ready'
            if ($area.state -ne 'area_ready') { throw "Area failed: $($area.state) $($area.reason)" }

            $ps = Read-FullPartyState
            $ps | ConvertTo-Json -Depth 12 | Set-Content "$stepDir/party-state.json" -Encoding utf8
            $comp = @($ps.roster | Where-Object originalGuid -ceq $companionGuid)
            if ($comp.Count -ne 1 -or $comp[0].role -cne 'party' -or $comp[0].guid -cne $companionGuid) {
                throw 'Missing or invalid migrated companion in party_state'
            }
            $ring1 = @($comp[0].equipment | Where-Object slot -ceq 'Ring1')
            $ring2 = @($comp[0].equipment | Where-Object slot -ceq 'Ring2')
            if ($comp[0].equipment.guid -cnotcontains $swordGuid -or
                $comp[0].equipment.guid -cnotcontains $armorGuid -or
                $ring1.Count -ne 1 -or $ring1[0].occupied -ne $true -or $ring1[0].guid -cne $ringGuid -or
                $ring2.Count -ne 1 -or $ring2[0].occupied -ne $false) {
                throw 'Expected sword, armor, Ring1=RingOfProtection1, Ring2=empty after 0.1.0 -> 0.2.0 migration'
            }
            $script:companionInstance = $comp[0].instance
            $script:expectedFingerprintB = ($ps.roster | Sort-Object instance |
                Select-Object instance, role, originalGuid, guid, handSet, equipment | ConvertTo-Json -Depth 8 -Compress)

            $startedWrite = $true
            $sv = & $bridge save | ConvertFrom-Json
            if ($sv.state -eq 'blocked') { $startedWrite = $false; throw "Save refused: $($sv.reason)" }
            $saved = Wait-BridgeState 'saved'
            $startedWrite = $false
            if ($saved.state -ne 'saved') { throw "Expected saved, got $($saved.state) $($saved.reason)" }
            if ((Get-FileHash "$profileDir/Manual_1_PFKIT.zks").Hash -cne $afterId) { throw 'Source copy mutated' }
            $importedB = Import-TestCopy (Join-Path $profileDir $saved.output)
            $script:savedIdB = $importedB.id
            $importedB.id | Set-Content "$stepDir/result.id" -Encoding utf8
        } finally {
            if ($startedWrite) {
                $end = [datetime]::UtcNow.AddMinutes(3)
                do {
                    $st = & $bridge status | ConvertFrom-Json
                    if ($st.state -in 'saved', 'failed', 'offline', 'area_ready') { break }
                    Start-Sleep -Seconds 2
                } while ([datetime]::UtcNow -lt $end)
            }
            if (Get-Process -Id $run.process -ErrorAction SilentlyContinue) { & $bridge stop | Out-Host }
            & $bridge restore | Out-Host
        }

        $arch = Join-Path $root "artifacts/bridge/$($run.key)"
        $ummLog = Get-Content "$arch/Log.txt" -Raw
        $gameLog = Get-Content "$arch/GameLogFull.txt" -Raw
        if ($gameLog -match 'UnitPlaceOnGroundController: data.View is null[^\r\n]*PathfinderTestCompanion_') {
            throw "View null error in $arch/GameLogFull.txt"
        }
        $appliedMatches = [regex]::Matches($ummLog, 'Migration applied: stateVersion 0 -> 2, hired=True, instance=[^,]+, blueprintName=PathfinderTestCompanion_SentryV2, ringEquipped=True, cleanedInspect=1')
        if ($appliedMatches.Count -ne 1) {
            throw "Expected exactly 1 migration application log entry in $arch/Log.txt, found $($appliedMatches.Count)"
        }

        # Inspect persisted player.json in B_saved.zks: StateVersion flag == 2 and MeetingNpc inspect entry removed
        $zksCheck = & py -3.13 -c "
import json, sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as z:
    raw = z.read('player.json').decode('utf-8')
    p = json.loads(raw)
flags = {kv['Key'].lower(): kv['Value'] for kv in p['m_UnlockableFlags']['m_UnlockedFlags']}
has_meeting = sys.argv[3].lower() in raw.lower()
print(json.dumps({'flagValue': flags.get(sys.argv[2].lower()), 'hasMeetingNpcInPlayer': has_meeting}))
" (Join-Path $library "$savedIdB.zks") $stateVersionGuid $meetingGuid | ConvertFrom-Json
        if ($zksCheck.flagValue -ne 2 -or $zksCheck.hasMeetingNpcInPlayer) {
            throw "Persisted B_saved.zks verification failed: $($zksCheck | ConvertTo-Json -Compress)"
        }
        Write-Host "PASS upgrade A -> B saved $savedIdB (instance=$companionInstance, stateVersion=2, MeetingNpc cleaned)"
    }

    # STEP 3 & STEP 4: Load B_saved TWICE in separate WotR processes, confirming idempotency (migration skipped)
    foreach ($reloadNum in 1, 2) {
        Write-Host "=== STEP $(2 + $reloadNum): cold reload #$reloadNum on package B ==="
        Invoke-WithModPackage "0$(2 + $reloadNum)-reload-B-$reloadNum" $binB {
            param($stepDir)
            & $bridge start -SaveId $savedIdB -CompanionTest | Out-Host
            $run = Get-Content $journal -Raw | ConvertFrom-Json
            try {
                $menu = Wait-BridgeState 'menu_ready'
                if ($menu.state -ne 'menu_ready') { throw "Menu failed: $($menu.state)" }
                $load = & $bridge load | ConvertFrom-Json
                if ($load.state -ne 'loading') { throw 'Load refused' }
                $area = Wait-BridgeState 'area_ready'
                if ($area.state -ne 'area_ready') { throw "Area failed: $($area.state)" }

                $ps = Read-FullPartyState
                $ps | ConvertTo-Json -Depth 12 | Set-Content "$stepDir/party-state.json" -Encoding utf8
                $fp = ($ps.roster | Sort-Object instance |
                    Select-Object instance, role, originalGuid, guid, handSet, equipment | ConvertTo-Json -Depth 8 -Compress)
                if ($fp -cne $expectedFingerprintB) {
                    throw "Roster or equipment changed on B cold reload #$reloadNum"
                }
            } finally {
                if (Get-Process -Id $run.process -ErrorAction SilentlyContinue) { & $bridge stop | Out-Host }
                & $bridge restore | Out-Host
            }
            $arch = Join-Path $root "artifacts/bridge/$($run.key)"
            $ummLog = Get-Content "$arch/Log.txt" -Raw
            $gameLog = Get-Content "$arch/GameLogFull.txt" -Raw
            if ($gameLog -match 'UnitPlaceOnGroundController: data.View is null[^\r\n]*PathfinderTestCompanion_') {
                throw "View null error on reload #$reloadNum"
            }
            if ($ummLog -match 'Migration applied:' -or
                ([regex]::Matches($ummLog, 'Migration skipped: stateVersion=2 already current')).Count -ne 1) {
                throw "Expected single 'Migration skipped: stateVersion=2 already current' on reload #$reloadNum"
            }
            Write-Host "PASS B cold reload #$reloadNum (session=$($run.key), migration skipped, roster identical)"
        }
    }

    # STEP 5: Simulated interruption during B session + rollback to baseline package A (0.1.0) on original copy
    Write-Host '=== STEP 5: interruption during B & rollback to package A (0.1.0) ==='
    $cancelMarker = Join-Path $work 'CANCEL_B'
    New-Item -ItemType File -Path $cancelMarker -Force | Out-Null
    $interruptedCleanly = $false
    Invoke-WithModPackage '05a-interrupted-B' $binB {
        param($stepDir)
        & $bridge start -SaveId $afterId -CompanionTest | Out-Host
        $run = Get-Content $journal -Raw | ConvertFrom-Json
        try {
            $menu = Wait-BridgeState 'menu_ready'
            if (Test-Path -LiteralPath $cancelMarker) {
                Write-Host "Interruption detected at menu_ready (session=$($run.key)); aborting before load/write without retry."
                $script:interruptedCleanly = $true
                return
            }
        } finally {
            if (Get-Process -Id $run.process -ErrorAction SilentlyContinue) { & $bridge stop | Out-Host }
            & $bridge restore | Out-Host
        }
    }
    if (!$interruptedCleanly) { throw 'Interruption simulation did not trigger as expected' }

    # Rollback verification: load original baseline copy on baseline package A (0.1.0)
    $rollbackSessionKey = $null
    Invoke-WithModPackage '05b-rollback-A' $pkgA {
        param($stepDir)
        & $bridge start -SaveId $afterId -CompanionTest | Out-Host
        $run = Get-Content $journal -Raw | ConvertFrom-Json
        $script:rollbackSessionKey = $run.key
        try {
            $menu = Wait-BridgeState 'menu_ready'
            if ($menu.state -ne 'menu_ready') { throw "Rollback A menu failed: $($menu.state)" }
            $load = & $bridge load | ConvertFrom-Json
            if ($load.state -ne 'loading') { throw 'Rollback A load refused' }
            $area = Wait-BridgeState 'area_ready'
            if ($area.state -ne 'area_ready') { throw "Rollback A area failed: $($area.state)" }

            $ps = Read-FullPartyState
            $ps | ConvertTo-Json -Depth 12 | Set-Content "$stepDir/party-state.json" -Encoding utf8
            $compA = @($ps.roster | Where-Object originalGuid -ceq $companionGuid)
            $ring1A = @($compA[0].equipment | Where-Object slot -ceq 'Ring1')
            if ($compA.Count -ne 1 -or $compA[0].instance -cne $companionInstance -or
                $compA[0].role -cne 'party' -or
                $compA[0].equipment.guid -cnotcontains $swordGuid -or
                $compA[0].equipment.guid -cnotcontains $armorGuid -or
                $ring1A.Count -ne 1 -or $ring1A[0].occupied -ne $false) {
                throw 'Rollback A companion state mismatch'
            }
            Write-Host "PASS rollback to package A (0.1.0) verified: companion instance=$companionInstance, Ring1 empty, gear intact (session=$($run.key))"
        } finally {
            if (Get-Process -Id $run.process -ErrorAction SilentlyContinue) { & $bridge stop | Out-Host }
            & $bridge restore | Out-Host
        }
    }
} finally {
    Remove-Item Env:PFKIT_BASELINE_BRIDGE -ErrorAction SilentlyContinue
}

# Final integrity check on baseline archive & source copy
& "$PSScriptRoot/VerifyCompanionBaseline.ps1" -Directory $base | Out-Host
if ((Get-FileHash -LiteralPath $afterInLibrary).Hash -cne $afterId) {
    throw 'Source after copy hash changed!'
}
$summary = [ordered]@{
    status = 'passed'
    runId = $runTag
    sourceAfterSaveId = $afterId
    migratedSaveIdB = $savedIdB
    companionInstance = $companionInstance
    brokenSession = $brokenSessionKey
    upgradeSession = $upgradeSessionKey
    rollbackSession = $rollbackSessionKey
    completedUtc = ([datetime]::UtcNow.ToString('o'))
}
$summary | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $work 'summary.json') -Encoding utf8
Write-Host "PASS 22.1.2 full live migration acceptance! Evidence: $work"

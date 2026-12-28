param([string]$BaselineDir = 'artifacts/baseline-22.1.1')
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$pwsh = (Get-Process -Id $PID).Path
$base = (Resolve-Path -LiteralPath (Join-Path $root $BaselineDir)).Path

# 1. Verify baseline A integrity + confirm tampered manifest hash stops preflight
& "$PSScriptRoot/VerifyCompanionBaseline.ps1" -Directory $base | Out-Host

$work = Join-Path $root ('artifacts/companion-migration/offline-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $work -Force | Out-Null

$tampered = Join-Path $work 'tampered-baseline'
New-Item -ItemType Directory -Path "$tampered/bridge","$tampered/companion","$tampered/saves" -Force | Out-Null
Copy-Item "$base/manifest.json" "$tampered/manifest.json"
Copy-Item "$base/bridge/*" "$tampered/bridge"
Copy-Item "$base/companion/*" "$tampered/companion"
'corrupted' | Set-Content "$tampered/companion/Info.json"
$tamperedFailed = $false
try { & "$PSScriptRoot/VerifyCompanionBaseline.ps1" -Directory $tampered *> $null } catch { $tamperedFailed = $true }
if (!$tamperedFailed) { throw 'Tampered baseline passed verification' }
Write-Host 'PASS baseline preflight tamper rejection'

# 2. Build package B (0.2.0) against baseline A's blueprint-ids.json
$fixture = Join-Path $PSScriptRoot 'fixtures/TestCompanionV2'
$validateScript = Join-Path $root 'src/Token/ValidateBlueprintIds.ps1'
$projB = Join-Path $work 'build-B'
New-Item -ItemType Directory -Path $projB | Out-Null
Copy-Item "$fixture/*" $projB
Copy-Item "$base/companion/blueprint-ids.json" "$projB/blueprint-ids.released.json"

dotnet build "$projB/TestCompanionV2.csproj" -c Release --nologo -p:PwshExe="$pwsh" -p:ValidateScript="$validateScript" | Out-Host
if ($LASTEXITCODE) { throw 'Package B (0.2.0) build failed' }

$genCs = Get-Content "$projB/obj/Release/net48/BlueprintIds.g.cs" -Raw
if (!$genCs.Contains('Id_Companion = "4000eeeec53b4122aa8e8b893e3ca048"') -or
    !$genCs.Contains('Name_Companion = "PathfinderTestCompanion_SentryV2"') -or
    !$genCs.Contains('Id_StateVersion = "e8b14c2a7d934f06b5c1a9e2d4f80202"') -or
    $genCs.Contains('Id_Decline')) {
    throw "Unexpected generated BlueprintIds.g.cs for 0.2.0:`n$genCs"
}
Write-Host 'PASS package B build (Companion renamed, Decline retired, StateVersion added)'

# 3. Run static modcheck.py against baseline A registry
dotnet build "$root/src/Metadata" -c Release --nologo | Out-Host
if ($LASTEXITCODE) { throw 'Metadata build failed' }
$binB = Join-Path $projB 'bin/Release/net48'
$modcheckJson = & py -3.13 -B "$root/src/Metadata/modcheck.py" WOTR $projB $binB --previous "$base/companion/blueprint-ids.json"
if ($LASTEXITCODE -ne 0) { throw "modcheck failed on valid package B ($LASTEXITCODE): $modcheckJson" }
Write-Host 'PASS modcheck static verification on package B (0.2.0 vs 0.1.0)'

# 4. Broken GUID gates: MSBuild ValidateBlueprintIds AND modcheck --previous
$projBroken = Join-Path $work 'build-broken-reg'
New-Item -ItemType Directory -Path $projBroken | Out-Null
Copy-Item "$projB/*" $projBroken -Exclude bin,obj
$regBroken = Get-Content "$projBroken/blueprint-ids.json" -Raw | ConvertFrom-Json
($regBroken.objects | Where-Object key -ceq 'Companion').guid = '4000eeeec53b4122aa8e8b893e3ca999'
$regBroken | ConvertTo-Json -Depth 8 | Set-Content "$projBroken/blueprint-ids.json"

$brokenLog = Join-Path $work 'broken-build.log'
dotnet build "$projBroken/TestCompanionV2.csproj" -c Release --nologo -p:PwshExe="$pwsh" -p:ValidateScript="$validateScript" *> $brokenLog
if ($LASTEXITCODE -eq 0 -or !(Select-String -LiteralPath $brokenLog -SimpleMatch 'Released identity changed: Companion')) {
    throw "Expected MSBuild rejection for broken Companion GUID. See $brokenLog"
}
Write-Host 'PASS MSBuild rejected broken Companion GUID'

# Even if someone overwrites local blueprint-ids.released.json, modcheck --previous catches RELEASED_CHANGED
Copy-Item "$projBroken/blueprint-ids.json" "$projBroken/blueprint-ids.released.json" -Force
dotnet build "$projBroken/TestCompanionV2.csproj" -c Release --nologo -p:PwshExe="$pwsh" -p:ValidateScript="$validateScript" *> $null
if ($LASTEXITCODE) { throw 'Bypassed build failed unexpectedly' }
$mcBrokenRaw = & py -3.13 -B "$root/src/Metadata/modcheck.py" WOTR $projBroken "$projBroken/bin/Release/net48" --previous "$base/companion/blueprint-ids.json"
$mcBrokenExit = $LASTEXITCODE
$mcBroken = $mcBrokenRaw | ConvertFrom-Json
if ($mcBrokenExit -ne 1 -or !@($mcBroken.issues | Where-Object { $_.code -ceq 'RELEASED_CHANGED' -and $_.value -ceq 'Companion' }).Count) {
    throw "Expected modcheck RELEASED_CHANGED for Companion, got exit=$mcBrokenExit raw=$mcBrokenRaw"
}
Write-Host 'PASS modcheck --previous caught broken Companion GUID (RELEASED_CHANGED)'

# Removing Decline without retired=true must fail with RELEASED_MISSING
$regMissing = Get-Content "$projB/blueprint-ids.json" -Raw | ConvertFrom-Json
$regMissing.objects = @($regMissing.objects | Where-Object key -cne 'Decline')
$regMissing | ConvertTo-Json -Depth 8 | Set-Content "$projBroken/blueprint-ids.json"
Copy-Item "$projBroken/blueprint-ids.json" "$projBroken/blueprint-ids.released.json" -Force
$mcMissRaw = & py -3.13 -B "$root/src/Metadata/modcheck.py" WOTR $projBroken "$projBroken/bin/Release/net48" --previous "$base/companion/blueprint-ids.json"
$mcMissExit = $LASTEXITCODE
$mcMiss = $mcMissRaw | ConvertFrom-Json
if ($mcMissExit -ne 1 -or !@($mcMiss.issues | Where-Object { $_.code -ceq 'RELEASED_MISSING' -and $_.value -ceq 'Decline' }).Count) {
    throw "Expected modcheck RELEASED_MISSING for unretired Decline, got exit=$mcMissExit"
}
Write-Host 'PASS modcheck --previous caught unretired deleted key (RELEASED_MISSING)'

# 5. Build runtime broken-GUID variant (BROKEN_COMPANION_GUID) for live negative test
$projRuntimeBroken = Join-Path $work 'build-B-runtime-broken'
New-Item -ItemType Directory -Path $projRuntimeBroken | Out-Null
Copy-Item "$projB/*" $projRuntimeBroken -Exclude bin,obj
dotnet build "$projRuntimeBroken/TestCompanionV2.csproj" -c Release --nologo -p:PwshExe="$pwsh" -p:ValidateScript="$validateScript" -p:DefineConstants=BROKEN_COMPANION_GUID | Out-Host
if ($LASTEXITCODE) { throw 'Runtime broken-GUID build failed' }
Write-Host "PASS offline 22.1.2 migration tests ($work)"

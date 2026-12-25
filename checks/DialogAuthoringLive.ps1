param(
    [ValidatePattern('^[A-F0-9]{64}$')][string]$SaveId = '19E96DBCCD9F0370CDA3DC0C88331C492C854420014AC568C81E06CF2ACBD63C',
    [string]$McpDll = 'src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll'
)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$pwsh = (Get-Process -Id $PID).Path
$mcpFull = (Resolve-Path -LiteralPath (Join-Path $root $McpDll)).Path
$destMod = Join-Path $env:WOTR_PATH 'Mods/PathfinderTestCompanion'
$journal = Join-Path $root 'artifacts/bridge/run.json'

if ((Test-Path -LiteralPath $destMod) -or (Get-Process Wrath,Kingmaker -ErrorAction SilentlyContinue) -or (Test-Path -LiteralPath $journal)) {
    throw 'Close WotR and clear any pending Bridge/TestCompanion installation first.'
}

$saveFile = Join-Path $root "artifacts/saves/$SaveId.zks"
if (!(Test-Path -LiteralPath $saveFile -PathType Leaf)) {
    throw "Missing imported prologue save copy: $saveFile"
}
if ((Get-FileHash -LiteralPath $saveFile).Hash -cne $SaveId) {
    throw "Save copy hash mismatch: $saveFile"
}

$runTag = (Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + ([guid]::NewGuid().ToString('N').Substring(0, 8))
$work = Join-Path $root "artifacts/dialog-authoring/live-$runTag"
New-Item -ItemType Directory -Path $work -Force | Out-Null

# 1. Validate spec against WOTR index, build TestCompanion + Bridge + Client, and verify modcheck
$validateArgs = @('-3.13', '-B', "$root/src/Metadata/dialog_builder.py", 'validate',
    "$root/src/TestCompanion/dialogs/recruitment.dialog.json",
    '--registry', "$root/src/TestCompanion/blueprint-ids.json",
    '--base-dir', "$root/src/TestCompanion",
    '--manifest', "$work/recruitment.manifest.json")
$wotrIndex = Join-Path $root 'artifacts/blueprints/WOTR.sqlite'
if (Test-Path -LiteralPath $wotrIndex) { $validateArgs += @('--verify-index', $wotrIndex) }
& py @validateArgs | Out-Host
if ($LASTEXITCODE) { throw 'dialog_builder validate failed' }

dotnet build "$root/src/Bridge/Bridge.csproj" -c Release --nologo | Out-Host
if ($LASTEXITCODE) { throw 'Bridge build failed' }
dotnet build "$root/src/Client/Client.csproj" -c Release --nologo | Out-Host
if ($LASTEXITCODE) { throw 'Client build failed' }
dotnet build "$root/src/TestCompanion/TestCompanion.csproj" -c Release --nologo "-p:PwshExe=$pwsh" | Out-Host
if ($LASTEXITCODE) { throw 'TestCompanion build failed' }

$mcOut = & py -3.13 -B "$root/src/Metadata/modcheck.py" WOTR "$root/src/TestCompanion" "$root/src/TestCompanion/bin/Release/net48"
if ($LASTEXITCODE -ne 0) { throw "modcheck failed: $mcOut" }
Set-Content -LiteralPath "$work/modcheck.json" -Value $mcOut -Encoding utf8

$reg = Get-Content "$root/src/TestCompanion/blueprint-ids.json" -Raw | ConvertFrom-Json
$ids = @{}
foreach ($o in $reg.objects) { $ids[$o.key] = $o.guid }

# MCP stdio JSON-RPC helper (same contract as SceneSnapshotLive.ps1)
function Start-McpServer {
    $psi = [Diagnostics.ProcessStartInfo]::new('dotnet')
    $psi.ArgumentList.Add($mcpFull)
    $psi.ArgumentList.Add('--repo')
    $psi.ArgumentList.Add($root)
    $psi.ArgumentList.Add('--pwsh')
    $psi.ArgumentList.Add($pwsh)
    $psi.WorkingDirectory = $root
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.RedirectStandardInput = $true
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $psi.StandardOutputEncoding = [Text.UTF8Encoding]::new($false)
    $psi.StandardInputEncoding = [Text.UTF8Encoding]::new($false)
    $p = [Diagnostics.Process]::Start($psi)
    $initReq = @{ jsonrpc = '2.0'; id = 1; method = 'initialize'; params = @{ protocolVersion = '2024-11-05'; capabilities = @{}; clientInfo = @{ name = 'dialog-live'; version = '1.0' } } } | ConvertTo-Json -Depth 6 -Compress
    $p.StandardInput.WriteLine($initReq)
    $p.StandardInput.Flush()
    $line = $p.StandardOutput.ReadLine()
    if (!$line) { throw "MCP initialize EOF. stderr=$($p.StandardError.ReadToEnd())" }
    $initResp = $line | ConvertFrom-Json -Depth 16
    if (!$initResp.result) { throw "MCP initialize failed: $line" }
    $p.StandardInput.WriteLine((@{ jsonrpc = '2.0'; method = 'notifications/initialized' } | ConvertTo-Json -Compress))
    $p.StandardInput.Flush()
    return $p
}

$script:rpcId = 10
function Invoke-McpTool($proc, [string]$name, [hashtable]$arguments) {
    $script:rpcId++
    $req = @{ jsonrpc = '2.0'; id = $script:rpcId; method = 'tools/call'; params = @{ name = $name; arguments = $arguments } } | ConvertTo-Json -Depth 12 -Compress
    $proc.StandardInput.WriteLine($req)
    $proc.StandardInput.Flush()
    $line = $proc.StandardOutput.ReadLine()
    if (!$line) { throw "MCP returned EOF for $name. stderr=$($proc.StandardError.ReadToEnd())" }
    $resp = $line | ConvertFrom-Json -Depth 16
    if ($resp.error) { throw "MCP RPC error on ${name}: $($resp.error | ConvertTo-Json -Compress)" }
    return $resp.result.structuredContent
}

function Invoke-DriveAction($proc, [string]$tool, [hashtable]$arguments, [int]$timeoutSec = 45) {
    $actionId = [guid]::NewGuid().ToString('N')
    $argsCopy = @{} + $arguments
    $argsCopy['actionId'] = $actionId
    $deadline = [datetime]::UtcNow.AddSeconds($timeoutSec)
    while ([datetime]::UtcNow -lt $deadline) {
        $res = Invoke-McpTool $proc $tool $argsCopy
        if (!$res.ok) { throw "Drive tool $tool failed: $($res | ConvertTo-Json -Depth 8 -Compress)" }
        if ($res.data.status -notin 'running', 'queued', 'pending') { return $res.data }
        Start-Sleep -Milliseconds 500
    }
    throw "Drive tool $tool timed out after ${timeoutSec}s (actionId=$actionId)"
}

# 2. Live Session 1: Interactive authored dialogue verification via TestCompanion -Drive + MCP
Write-Host '=== SESSION 1: authored branches (showOnce, skill check, flag condition, shared transition, decline) ==='
$bridgeRoot = Join-Path $root 'artifacts/bridge'
$existingSessions = if (Test-Path $bridgeRoot) { @(Get-ChildItem $bridgeRoot -Directory | Select-Object -ExpandProperty Name) } else { @() }
$driverLog = Join-Path $work 'driver.log'
$driverErr = Join-Path $work 'driver.err.log'
$driver = Start-Process -FilePath $pwsh -ArgumentList @('-NoProfile', '-File', "$root/checks/TestCompanion.ps1", '-SaveId', $SaveId, '-Drive') `
    -WorkingDirectory $root -RedirectStandardOutput $driverLog -RedirectStandardError $driverErr -PassThru

$session = $null
$sessionDir = $null
$mcp = $null
$branchTrace = [ordered]@{}
try {
    $ready = $null
    $deadline = [datetime]::UtcNow.AddSeconds(360)
    while ([datetime]::UtcNow -lt $deadline) {
        if ($driver.HasExited) {
            throw "TestCompanion -Drive exited early (code=$($driver.ExitCode)). Log: $(Get-Content $driverLog -Raw -ErrorAction SilentlyContinue) $(Get-Content $driverErr -Raw -ErrorAction SilentlyContinue)"
        }
        $candidates = @(Get-ChildItem $bridgeRoot -Directory -ErrorAction SilentlyContinue | Where-Object { $_.Name -notin $existingSessions })
        foreach ($c in $candidates) {
            $rf = Join-Path $c.FullName 'ready.json'
            if (Test-Path -LiteralPath $rf) {
                $ready = Get-Content -LiteralPath $rf -Raw | ConvertFrom-Json
                $session = $c.Name
                $sessionDir = $c.FullName
                break
            }
        }
        if ($ready) { break }
        Start-Sleep -Seconds 2
    }
    if (!$ready) { throw 'Timeout waiting for TestCompanion -Drive ready.json' }
    Write-Host "Drive session ready: $session area=$($ready.area)"

    $mcp = Start-McpServer
    $npcSnap = Invoke-McpTool $mcp 'pfkit_snapshot' @{ action = 'capture'; session = $session; guids = @($ids.MeetingNpc); includeParty = $false; limit = 4 }
    if (!$npcSnap.ok -or $npcSnap.data.areaUnits.matched -ne 1) {
        throw "Failed to locate MeetingNpc: $($npcSnap | ConvertTo-Json -Depth 6 -Compress)"
    }
    $npcInstance = $npcSnap.data.areaUnits.items[0].instance
    $baseDrive = @{ session = $session; area = $ready.area }

    $mv = Invoke-DriveAction $mcp 'move_to_unit' ($baseDrive + @{ instance = $npcInstance }) 30
    if ($mv.status -ne 'ok') { throw "move_to_unit failed: $($mv | ConvertTo-Json -Compress)" }
    $inter = Invoke-DriveAction $mcp 'interact' ($baseDrive + @{ instance = $npcInstance }) 20
    if ($inter.status -ne 'ok') { throw "interact failed: $($inter | ConvertTo-Json -Compress)" }

    # Step 1a: Initial Greeting -> 4 answers in exact authored order
    $d0 = Invoke-DriveAction $mcp 'dialog_state' ($baseDrive + @{ instance = $npcInstance; dialog = $ids.Dialog }) 15
    $expected0 = "$($ids.AskDuty),$($ids.InspectPass),$($ids.Join),$($ids.Decline)"
    if ($d0.status -ne 'ok' -or $d0.data.cue -cne $ids.Greeting -or ($d0.data.answers -join ',') -cne $expected0) {
        throw "Unexpected initial Greeting state: $($d0 | ConvertTo-Json -Depth 6 -Compress)"
    }
    $branchTrace['step1_greeting'] = $d0.data
    Write-Host "PASS Step 1a: Greeting offers authored SharedRecruitmentAnswers [AskDuty, InspectPass, Join, Decline]"

    # Step 1b: Select one-time AskDuty -> DutyReply + Continue
    $d1 = Invoke-DriveAction $mcp 'dialog_select' ($baseDrive + @{ instance = $npcInstance; dialog = $ids.Dialog; cue = $ids.Greeting; answer = $ids.AskDuty }) 20
    if ($d1.status -ne 'ok' -or $d1.data.cue -cne $ids.DutyReply -or $d1.data.answers.Count -ne 1) {
        throw "Expected DutyReply with Continue answer: $($d1 | ConvertTo-Json -Depth 6 -Compress)"
    }
    $continueGuid = $d1.data.answers[0]
    $branchTrace['step2_ask_duty'] = $d1.data
    Write-Host "PASS Step 1b: AskDuty -> DutyReply (Continue=$continueGuid)"

    # Step 1c: Continue -> shared ReturnCue; AskDuty must now be hidden (showOnce)
    $d2 = Invoke-DriveAction $mcp 'dialog_select' ($baseDrive + @{ instance = $npcInstance; dialog = $ids.Dialog; cue = $ids.DutyReply; answer = $continueGuid }) 20
    $expected2 = "$($ids.InspectPass),$($ids.Join),$($ids.Decline)"
    if ($d2.status -ne 'ok' -or $d2.data.cue -cne $ids.ReturnCue -or ($d2.data.answers -join ',') -cne $expected2) {
        throw "Expected ReturnCue with AskDuty hidden: $($d2 | ConvertTo-Json -Depth 6 -Compress)"
    }
    $branchTrace['step3_return_after_duty'] = $d2.data
    Write-Host "PASS Step 1c: Shared transition -> ReturnCue; one-time AskDuty hidden"

    # Step 1d: Select InspectPass -> BlueprintCheck (SkillPerception DC 0) -> PassCheckSuccess
    $d3 = Invoke-DriveAction $mcp 'dialog_select' ($baseDrive + @{ instance = $npcInstance; dialog = $ids.Dialog; cue = $ids.ReturnCue; answer = $ids.InspectPass }) 20
    if ($d3.status -ne 'ok' -or $d3.data.cue -cne $ids.PassCheckSuccess -or $d3.data.answers.Count -ne 1) {
        throw "Expected PassCheckSuccess after skill check: $($d3 | ConvertTo-Json -Depth 6 -Compress)"
    }
    $branchTrace['step4_skill_check'] = $d3.data
    Write-Host "PASS Step 1d: Skill check PassPerceptionCheck -> PassCheckSuccess (onShow unlock_flag ScoutedPass=1)"

    # Step 1e: Continue -> conditional ReturnCueScouted; both AskDuty and InspectPass hidden
    $d4 = Invoke-DriveAction $mcp 'dialog_select' ($baseDrive + @{ instance = $npcInstance; dialog = $ids.Dialog; cue = $ids.PassCheckSuccess; answer = $d3.data.answers[0] }) 20
    $expected4 = "$($ids.Join),$($ids.Decline)"
    if ($d4.status -ne 'ok' -or $d4.data.cue -cne $ids.ReturnCueScouted -or ($d4.data.answers -join ',') -cne $expected4) {
        throw "Expected conditional ReturnCueScouted with [Join, Decline]: $($d4 | ConvertTo-Json -Depth 6 -Compress)"
    }
    $branchTrace['step5_conditional_return'] = $d4.data
    Write-Host "PASS Step 1e: Conditional shared transition -> ReturnCueScouted; only [Join, Decline] remain"

    # Step 1f: Decline -> closes dialog; re-interact on Greeting confirms one-time answers stay hidden across dialogs
    $d5 = Invoke-DriveAction $mcp 'dialog_select' ($baseDrive + @{ instance = $npcInstance; dialog = $ids.Dialog; cue = $ids.ReturnCueScouted; answer = $ids.Decline }) 20
    if ($d5.status -ne 'ok' -or $d5.data.active -ne $false) {
        throw "Expected dialog closed after Decline: $($d5 | ConvertTo-Json -Depth 6 -Compress)"
    }
    Start-Sleep -Seconds 1
    $inter2 = Invoke-DriveAction $mcp 'interact' ($baseDrive + @{ instance = $npcInstance }) 20
    if ($inter2.status -ne 'ok') { throw "Second interact failed: $($inter2 | ConvertTo-Json -Compress)" }
    $d6 = Invoke-DriveAction $mcp 'dialog_state' ($baseDrive + @{ instance = $npcInstance; dialog = $ids.Dialog }) 15
    if ($d6.status -ne 'ok' -or $d6.data.cue -cne $ids.Greeting -or ($d6.data.answers -join ',') -cne $expected4) {
        throw "Expected Greeting on re-talk with [Join, Decline] only: $($d6 | ConvertTo-Json -Depth 6 -Compress)"
    }
    $branchTrace['step6_retalk_after_decline'] = $d6.data
    Write-Host "PASS Step 1f: Decline left NPC intact; re-talk Greeting preserves showOnce state [Join, Decline]"

    $closed = Invoke-DriveAction $mcp 'dialog_close' ($baseDrive + @{ instance = $npcInstance; dialog = $ids.Dialog; cue = $ids.Greeting }) 15
    if ($closed.status -ne 'ok' -or $closed.data.active -ne $false) {
        throw "dialog_close failed: $($closed | ConvertTo-Json -Compress)"
    }
} finally {
    if ($mcp -and !$mcp.HasExited) {
        try { $mcp.StandardInput.Close() } catch {}
        if (!$mcp.WaitForExit(5000)) { $mcp.Kill() }
    }
    if ($sessionDir -and (Test-Path -LiteralPath $sessionDir)) {
        New-Item -ItemType File -Path (Join-Path $sessionDir 'STOP') -Force | Out-Null
    }
    if (!$driver.WaitForExit(120000)) { throw 'TestCompanion -Drive did not exit cleanly after STOP' }
    if ($driver.ExitCode -ne 0) {
        throw "TestCompanion -Drive exited with code $($driver.ExitCode). Log: $(Get-Content $driverLog -Raw -ErrorAction SilentlyContinue)"
    }
}
$branchTrace | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath "$work/branch-trace.json" -Encoding utf8
Write-Host "PASS Session 1 cleanly stopped and restored (session=$session)"

# 3. Live Session 2: Full Join recruitment + save + cold reload
Write-Host '=== SESSION 2: TestCompanion.ps1 -Choice Join (save + cold reload) ==='
& "$root/checks/TestCompanion.ps1" -SaveId $SaveId -Choice Join | Out-Host
if ($LASTEXITCODE) { throw 'TestCompanion -Choice Join failed' }

# 4. Live Session 3: Full Decline outcome + save + cold reload
Write-Host '=== SESSION 3: TestCompanion.ps1 -Choice Decline (save + cold reload) ==='
& "$root/checks/TestCompanion.ps1" -SaveId $SaveId -Choice Decline | Out-Host
if ($LASTEXITCODE) { throw 'TestCompanion -Choice Decline failed' }

$summary = [ordered]@{
    status = 'passed'
    runId = $runTag
    saveId = $SaveId
    driveSession = $session
    outcomesVerified = @('showOnce_AskDuty', 'shared_transition_ReturnCue', 'skill_check_PassPerceptionCheck', 'flag_condition_ReturnCueScouted', 'retalk_showOnce_persisted', 'Join_save_reload', 'Decline_save_reload')
    completedUtc = ([datetime]::UtcNow.ToString('o'))
}
$summary | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath "$work/summary.json" -Encoding utf8
Write-Host "PASS 19.1.1 full live dialog authoring acceptance! Evidence: $work"

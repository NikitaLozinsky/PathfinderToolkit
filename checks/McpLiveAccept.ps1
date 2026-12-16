param(
    [Parameter(Mandatory)][ValidatePattern('^[A-F0-9]{64}$')][string]$SaveId,
    [string]$ConfigPath = (Join-Path $env:USERPROFILE '.gemini\config\mcp_config.json'),
    [string]$ServerName = 'pathfinder-toolkit'
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/Saves.ps1"
$repo = Split-Path $PSScriptRoot

if (Get-Process Wrath -ErrorAction SilentlyContinue) { throw 'Close Wrath.exe before live MCP acceptance' }
if (Test-Path "$repo/artifacts/bridge/run.json") { throw 'Pending bridge run.json found; restore first' }
$cloudBefore = Get-CloudEvidence

$cfg = Get-Content -LiteralPath $ConfigPath -Raw | ConvertFrom-Json -AsHashtable
if (!$cfg.Contains('mcpServers') -or !$cfg.mcpServers.Contains($ServerName)) {
    throw "Server '$ServerName' missing from $ConfigPath"
}
$entry = $cfg.mcpServers[$ServerName]

function Open-ConfiguredMcp {
    $psi = [Diagnostics.ProcessStartInfo]::new([string]$entry.command)
    foreach ($a in @($entry.args)) { $psi.ArgumentList.Add([string]$a) }
    $psi.WorkingDirectory = $repo
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.RedirectStandardInput = $true
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $proc = [Diagnostics.Process]::Start($psi)
    $client = [pscustomobject]@{ Proc = $proc; In = $proc.StandardInput; Out = $proc.StandardOutput; Err = $proc.StandardError; NextId = 1 }
    $init = Send-Rpc $client 'initialize' @{ protocolVersion = '2025-03-26'; clientInfo = @{ name = 'McpLiveAccept'; version = '1.0' } }
    if ($init.result.serverInfo.name -ne 'pathfinder-toolkit-mcp') { throw 'Unexpected MCP serverInfo' }
    $client.In.WriteLine('{"jsonrpc":"2.0","method":"notifications/initialized"}')
    $client.In.Flush()
    $client
}
function Send-Rpc($Client, [string]$Method, $Params) {
    $id = $Client.NextId++
    $req = [ordered]@{ jsonrpc = '2.0'; id = $id; method = $Method }
    if ($null -ne $Params) { $req.params = $Params }
    $Client.In.WriteLine(($req | ConvertTo-Json -Depth 12 -Compress))
    $Client.In.Flush()
    $task = $Client.Out.ReadLineAsync()
    if (!$task.Wait(45000)) { throw "Timeout waiting for MCP response to $Method" }
    $line = $task.Result
    if (!$line) { throw "MCP server closed stdout on $Method. stderr=$($Client.Err.ReadToEnd())" }
    $resp = $line | ConvertFrom-Json -Depth 16
    if ($resp.id -ne $id -or $resp.error) { throw "MCP error on $($Method): $line" }
    $resp
}
function Call-Tool($Client, [string]$Name, $ArgsObj = @{}) {
    $r = Send-Rpc $Client 'tools/call' @{ name = $Name; arguments = $ArgsObj }
    $r.result.structuredContent
}
function Close-Mcp($Client, [switch]$HardKill) {
    if ($HardKill) {
        try { $Client.Proc.Kill() } catch {}
        $null = $Client.Proc.WaitForExit(5000)
    } else {
        try { $Client.In.Close() } catch {}
        if (!$Client.Proc.WaitForExit(5000)) { try { $Client.Proc.Kill() } catch {} }
    }
    $Client.Proc.Dispose()
}

$stamp = [datetime]::UtcNow.ToString('yyyyMMdd-HHmmss')
$outDir = Join-Path $repo 'artifacts/mcp'
New-Item -ItemType Directory -Force $outDir | Out-Null
$evidencePath = Join-Path $outDir "live-accept-$stamp.json"
$ev = [ordered]@{
    startedUtc = [datetime]::UtcNow.ToString('O')
    configPath = $ConfigPath
    saveId = $SaveId
    cloudBefore = $cloudBefore
}

# === Phase 1: Fresh client #1 starts Stage 03 via MCP and disconnects during load ===
Write-Host '[Phase 1] Opening fresh MCP client #1 from client config...'
$c1 = Open-ConfiguredMcp
$mcpPid1 = $c1.Proc.Id
$tools = @((Send-Rpc $c1 'tools/list' @{}).result.tools | ForEach-Object { $_.name })
$st0 = Call-Tool $c1 'pfkit_status' @{}
if (!$st0.ok -or $st0.data.gameRunning -or $st0.data.bridgeActive -or $st0.data.activeRun) {
    Close-Mcp $c1
    throw "Precondition failed: $($st0 | ConvertTo-Json -Compress)"
}
$offset = 0
do {
    $lst = Call-Tool $c1 'pfkit_list' @{ limit = 50; offset = $offset }
    $copy = $lst.data.saves | Where-Object { $_.id -ceq $SaveId }
    $offset = $lst.data.nextOffset
} while ($lst.ok -and !$copy -and $lst.data.hasMore)
if (!$lst.ok -or $copy.status -ne 'indexed') {
    Close-Mcp $c1
    throw "SaveId $SaveId not indexed in pfkit_list"
}

$reqKey1 = "live-ok-$stamp"
$owner = 'accept-client'
$run1 = Call-Tool $c1 'pfkit_run' @{ scenario = 'token'; saveId = $SaveId; requestKey = $reqKey1; owner = $owner }
if (!$run1.ok -or $run1.data.reused) {
    Close-Mcp $c1
    throw "pfkit_run #1 failed: $($run1 | ConvertTo-Json -Compress)"
}
$runId1 = $run1.data.runId
$runnerPid1 = $run1.data.pid
Write-Host "[Phase 1] Started run1=$runId1 runnerPid=$runnerPid1 via mcpPid=$mcpPid1"

# Wait until Wrath.exe is loading (control phase started) before cutting the MCP connection
$loadDeadline = [datetime]::UtcNow.AddMinutes(4)
$wrathPidAtCut = $null
$phaseAtCut = $null
while ([datetime]::UtcNow -lt $loadDeadline) {
    $w = Call-Tool $c1 'pfkit_wait' @{ runId = $runId1; timeoutSeconds = 5 }
    if ($w.data.status -ne 'running') {
        Close-Mcp $c1
        throw "Run #1 ended before disconnect test: $($w | ConvertTo-Json -Compress)"
    }
    $wrath = Get-Process Wrath -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($w.data.currentPhase -eq 'control' -and $wrath) {
        $wrathPidAtCut = $wrath.Id
        $phaseAtCut = $w.data.currentPhase
        break
    }
}
if (!$wrathPidAtCut) {
    Close-Mcp $c1
    throw 'Timed out waiting for control load before disconnect'
}
Write-Host "[Phase 1] Hard-killing MCP client #1 (mcpPid=$mcpPid1) while phase=$phaseAtCut wrathPid=$wrathPidAtCut..."
Close-Mcp $c1 -HardKill
Start-Sleep -Seconds 2

$ev.phase1 = [ordered]@{
    tools = $tools
    mcpPid1 = $mcpPid1
    runId1 = $runId1
    runnerPid1 = $runnerPid1
    requestKey1 = $reqKey1
    phaseAtDisconnect = $phaseAtCut
    wrathPidAtDisconnect = $wrathPidAtCut
}
$ev | ConvertTo-Json -Depth 12 | Set-Content $evidencePath

# === Phase 2: Fresh client #2 reconnects by runId1, verifies same runner/owner, waits for passed ===
Write-Host '[Phase 2] Reconnecting with fresh MCP client #2...'
$c2 = Open-ConfiguredMcp
$mcpPid2 = $c2.Proc.Id
try {
    $stAfter = Call-Tool $c2 'pfkit_status' @{ runId = $runId1 }
    if (!$stAfter.ok -or !$stAfter.data.run.runnerAlive -or $stAfter.data.run.owner -ne $owner -or $stAfter.data.run.pid -ne $runnerPid1) {
        throw "Reconnect identity mismatch: $($stAfter | ConvertTo-Json -Compress)"
    }
    Write-Host "[Phase 2] Resumed run1=$runId1 status=$($stAfter.data.run.status) phase=$($stAfter.data.run.currentPhase) runnerPid=$($stAfter.data.run.pid) alive=$($stAfter.data.run.runnerAlive)"

    # Re-sending same requestKey after reconnect must reuse runId1 without launching a second game
    $replay = Call-Tool $c2 'pfkit_run' @{ scenario = 'token'; saveId = $SaveId; requestKey = $reqKey1; owner = $owner }
    if (!$replay.ok -or !$replay.data.reused -or $replay.data.runId -ne $runId1) {
        throw "Reconnect idempotency failed: $($replay | ConvertTo-Json -Compress)"
    }

    $timeoutsSeen = 0
    $finishDeadline = [datetime]::UtcNow.AddMinutes(20)
    $finalWait1 = $null
    while ([datetime]::UtcNow -lt $finishDeadline) {
        $w = Call-Tool $c2 'pfkit_wait' @{ runId = $runId1; timeoutSeconds = 25 }
        Write-Host "[Phase 2] wait status=$($w.data.status) phase=$($w.data.currentPhase) timedOut=$($w.data.timedOut) alive=$($w.data.runnerAlive)"
        if ($w.data.timedOut) { $timeoutsSeen++ }
        if ($w.data.status -ne 'running') {
            $finalWait1 = $w
            break
        }
    }
    if (!$finalWait1 -or $finalWait1.data.status -ne 'passed') {
        throw "Run #1 did not pass after reconnect: $($finalWait1 | ConvertTo-Json -Compress)"
    }
    $rep1 = Call-Tool $c2 'pfkit_report' @{ runId = $runId1 }
    if (!$rep1.ok -or $rep1.data.status -ne 'passed' -or $rep1.data.attemptCount -ne 1 -or
        $rep1.data.newExceptionsCount -ne 0 -or !$rep1.data.cleanup -or
        !$rep1.data.files.screenshot -or !$rep1.data.files.packageZip) {
        throw "Run #1 report failed checks: $($rep1 | ConvertTo-Json -Compress)"
    }
    Write-Host "[Phase 2] PASS run1=$runId1 seconds=$($rep1.data.seconds) packageHash=$($rep1.data.packageHash)"

    $ev.phase2 = [ordered]@{
        mcpPid2 = $mcpPid2
        statusAtReconnect = $stAfter.data.run
        reusedAfterReconnect = $replay.data.reused
        waitTimeoutsWithoutCancel = $timeoutsSeen
        report1 = $rep1.data
    }
    $ev | ConvertTo-Json -Depth 12 | Set-Content $evidencePath

    # === Phase 3: Second run via MCP, foreign cancel rejected, owner cancel succeeds with clean rollback ===
    Write-Host '[Phase 3] Starting second run via MCP to verify owner guard and graceful cancellation...'
    $reqKey2 = "live-cancel-$stamp"
    $run2 = Call-Tool $c2 'pfkit_run' @{ scenario = 'token'; saveId = $SaveId; requestKey = $reqKey2; owner = $owner }
    if (!$run2.ok -or $run2.data.reused -or $run2.data.runId -eq $runId1) {
        throw "pfkit_run #2 failed: $($run2 | ConvertTo-Json -Compress)"
    }
    $runId2 = $run2.data.runId
    Write-Host "[Phase 3] Started run2=$runId2 runnerPid=$($run2.data.pid)"

    # Wait until control phase starts (or Wrath starts) before cancelling
    $cancelStartDeadline = [datetime]::UtcNow.AddMinutes(4)
    $controlStarted = $false
    while ([datetime]::UtcNow -lt $cancelStartDeadline) {
        $w2 = Call-Tool $c2 'pfkit_wait' @{ runId = $runId2; timeoutSeconds = 5 }
        if ($w2.data.status -ne 'running') {
            throw "Run #2 ended unexpectedly before cancel: $($w2 | ConvertTo-Json -Compress)"
        }
        if ($w2.data.currentPhase -eq 'control' -and (Get-Process Wrath -ErrorAction SilentlyContinue)) {
            $controlStarted = $true
            break
        }
    }

    $foreignCancel = Call-Tool $c2 'pfkit_cancel' @{ runId = $runId2; owner = 'other-client' }
    if ($foreignCancel.ok -or $foreignCancel.error.code -ne 'forbidden') {
        throw "Foreign cancel was not rejected: $($foreignCancel | ConvertTo-Json -Compress)"
    }
    Write-Host '[Phase 3] Foreign cancel rejected (forbidden). Sending valid owner cancel...'

    $ownCancel = Call-Tool $c2 'pfkit_cancel' @{ runId = $runId2; owner = $owner }
    if (!$ownCancel.ok -or !$ownCancel.data.cancelRequested) {
        throw "Owner cancel failed: $($ownCancel | ConvertTo-Json -Compress)"
    }

    $cancelDeadline = [datetime]::UtcNow.AddMinutes(5)
    $finalWait2 = $null
    while ([datetime]::UtcNow -lt $cancelDeadline) {
        $w2 = Call-Tool $c2 'pfkit_wait' @{ runId = $runId2; timeoutSeconds = 10 }
        Write-Host "[Phase 3] cancel wait status=$($w2.data.status) phase=$($w2.data.currentPhase) alive=$($w2.data.runnerAlive)"
        if ($w2.data.status -ne 'running') {
            $finalWait2 = $w2
            break
        }
    }
    if (!$finalWait2 -or $finalWait2.data.status -ne 'cancelled') {
        throw "Run #2 did not end as cancelled: $($finalWait2 | ConvertTo-Json -Compress)"
    }
    $rep2 = Call-Tool $c2 'pfkit_report' @{ runId = $runId2 }
    if (!$rep2.ok -or $rep2.data.status -ne 'cancelled' -or !$rep2.data.cleanup) {
        throw "Run #2 cancel report invalid: $($rep2 | ConvertTo-Json -Compress)"
    }
    if (!$controlStarted) { throw 'Cancelled run #2 but could not verify cancellation during control load' }
    $ev.phase3 = [ordered]@{
        runId2 = $runId2
        foreignCancelError = $foreignCancel.error.code
        report2 = $rep2.data
    }
} finally {
    Close-Mcp $c2
}

# === Phase 4: Fresh client #3 confirms cancelled run does NOT auto-resume and environment is clean ===
Start-Sleep -Seconds 2
$c3 = Open-ConfiguredMcp
try {
    $stFinal1 = Call-Tool $c3 'pfkit_status' @{ runId = $runId1 }
    $stFinal2 = Call-Tool $c3 'pfkit_status' @{ runId = $runId2 }
    if ($stFinal2.data.gameRunning -or $stFinal2.data.bridgeActive -or $stFinal2.data.activeRun -or
        $stFinal2.data.run.status -ne 'cancelled' -or $stFinal1.data.run.status -ne 'passed') {
        throw "Final post-reconnect verification failed"
    }
} finally {
    Close-Mcp $c3
}

$cloudAfter = Get-CloudEvidence
if ($cloudBefore.Hash -ne $cloudAfter.Hash -or $cloudBefore.Change -ne $cloudAfter.Change -or $cloudBefore.Count -ne $cloudAfter.Count) {
    throw 'Steam Cloud manifest changed during live MCP acceptance'
}
$ev.cloudAfter = $cloudAfter
$ev.finishedUtc = [datetime]::UtcNow.ToString('O')
$ev.result = 'PASSED'
$ev | ConvertTo-Json -Depth 12 | Set-Content $evidencePath
Write-Host "PASS LIVE MCP ACCEPTANCE evidence=$evidencePath"
$evidencePath

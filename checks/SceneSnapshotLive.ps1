param(
    [Parameter(Mandatory)][string]$SaveId,
    [string]$McpDll
)
$ErrorActionPreference = 'Stop'

$repo = Split-Path $PSScriptRoot
$journal = Join-Path $repo 'artifacts/bridge/run.json'
$mcpDll = if ($McpDll) { (Resolve-Path -LiteralPath $McpDll).Path } else { Join-Path $repo 'src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll' }
$pwsh = (Get-Process -Id $PID).Path

$meetingGuid = '9d0e8767d8ae4536b0667a9cb71644bc'
$companionGuid = '4000eeeec53b4122aa8e8b893e3ca048'
$dialogGuid = 'c3aadf871f4642918b3343fc02d4b39c'
$joinAnswerGuid = 'd71b314045de4a889dc12d057910f6a9'

function Start-Mcp {
    $psi = [Diagnostics.ProcessStartInfo]::new('dotnet')
    $psi.ArgumentList.Add($mcpDll)
    $psi.ArgumentList.Add('--repo')
    $psi.ArgumentList.Add($repo)
    $psi.ArgumentList.Add('--pwsh')
    $psi.ArgumentList.Add($pwsh)
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.RedirectStandardInput = $true
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $proc = [Diagnostics.Process]::Start($psi)
    [pscustomobject]@{ Proc = $proc; In = $proc.StandardInput; Out = $proc.StandardOutput; Err = $proc.StandardError; NextId = 1 }
}

function Send-Mcp($Client, [string]$Method, $Params) {
    $id = $Client.NextId++
    $req = [ordered]@{ jsonrpc = '2.0'; id = $id; method = $Method }
    if ($null -ne $Params) { $req.params = $Params }
    $Client.In.WriteLine(($req | ConvertTo-Json -Depth 12 -Compress))
    $Client.In.Flush()
    $line = $Client.Out.ReadLine()
    if (!$line) { throw "MCP stdout closed. stderr=$($Client.Err.ReadToEnd())" }
    $resp = $line | ConvertFrom-Json -Depth 16
    if ($resp.id -ne $id) { throw "Mismatched JSON-RPC id" }
    $resp
}

function Invoke-McpTool($Client, [string]$Tool, $ArgsObj) {
    $r = Send-Mcp $Client 'tools/call' @{ name = $Tool; arguments = $ArgsObj }
    if ($r.error) { throw "JSON-RPC error calling ${Tool}: $($r.error.message)" }
    $r.result.structuredContent
}

function Invoke-CliTool([string]$Tool, $ArgsObj) {
    $json = $ArgsObj | ConvertTo-Json -Depth 12 -Compress
    $raw = & dotnet $mcpDll cli $Tool $json --repo $repo --pwsh $pwsh
    $raw | ConvertFrom-Json -Depth 16
}

function Invoke-DriveAction($Client, [string]$Tool, [hashtable]$BaseArgs, [int]$TimeoutSec = 30) {
    $argsObj = @{}
    foreach ($k in $BaseArgs.Keys) { $argsObj[$k] = $BaseArgs[$k] }
    $argsObj['actionId'] = [guid]::NewGuid().ToString('N')
    $deadline = [datetime]::UtcNow.AddSeconds($TimeoutSec)
    do {
        $res = Invoke-McpTool $Client $Tool $argsObj
        if (!$res.ok) { throw "${Tool} failed: $($res.error.code) $($res.error.message)" }
        if ($res.data.status -ne 'running') { return $res.data }
        Start-Sleep -Milliseconds 500
    } while ([datetime]::UtcNow -lt $deadline)
    throw "${Tool} timed out"
}

$driverLog = Join-Path $repo "artifacts/bridge/snapshot-live-driver.log"
New-Item -ItemType Directory -Path (Split-Path $driverLog) -Force | Out-Null
$driver = Start-Process -FilePath $pwsh -ArgumentList @('-NoProfile', '-File', (Join-Path $PSScriptRoot 'TestCompanion.ps1'), '-SaveId', $SaveId, '-Drive') -PassThru -NoNewWindow -RedirectStandardOutput $driverLog -RedirectStandardError ($driverLog + '.err')

$mcp = Start-Mcp
$session = $null
$sessionDir = $null
$snap1Id = $null
$snap2Id = $null
$snap3Id = $null

try {
    $init = Send-Mcp $mcp 'initialize' @{ protocolVersion = '2025-03-26'; clientInfo = @{ name = 'live-14.2.1'; version = '1.0' } }
    if ($init.result.protocolVersion -ne '2025-03-26') { throw 'Bad MCP initialize' }
    $mcp.In.WriteLine('{"jsonrpc":"2.0","method":"notifications/initialized"}')
    $mcp.In.Flush()

    $deadline = [datetime]::UtcNow.AddMinutes(6)
    $ready = $null
    while ([datetime]::UtcNow -lt $deadline) {
        if ($driver.HasExited) {
            throw "Driver exited early ($($driver.ExitCode)). Log: $(Get-Content $driverLog -Raw -ErrorAction SilentlyContinue) Err: $(Get-Content ($driverLog + '.err') -Raw -ErrorAction SilentlyContinue)"
        }
        if (Test-Path $journal) {
            $run = Get-Content $journal -Raw | ConvertFrom-Json
            $candDir = Join-Path $repo "artifacts/bridge/$($run.key)"
            $readyPath = Join-Path $candDir 'ready.json'
            if (Test-Path $readyPath) {
                $session = $run.key
                $sessionDir = $candDir
                $ready = Get-Content $readyPath -Raw | ConvertFrom-Json
                break
            }
        }
        Start-Sleep -Seconds 2
    }
    if (!$ready) { throw 'Timeout waiting for TestCompanion -Drive ready.json' }
    Start-Sleep -Seconds 3
    Write-Host "Drive ready: session=$session area=$($ready.area) game=$($ready.game)"

    # 1. Capture snap1 via MCP, snap2 via CLI (no action in between)
    $s1 = Invoke-McpTool $mcp 'pfkit_snapshot' @{ action = 'capture'; session = $session; limit = 32 }
    if (!$s1.ok -or $s1.data.protocolVersion -ne 1 -or $s1.data.session -cne $session -or $s1.data.live.stale) {
        throw "Snap1 capture failed: $($s1 | ConvertTo-Json -Depth 6 -Compress)"
    }
    $snap1Id = $s1.data.snapshotId
    Write-Host "Snap1 (MCP): id=$snap1Id frames=($($s1.data.frames.party),$($s1.data.frames.area)) party=$($s1.data.party.count) units=$($s1.data.areaUnits.totalInArea)"

    $s2 = Invoke-CliTool 'pfkit_snapshot' @{ action = 'capture'; session = $session; limit = 32 }
    if (!$s2.ok -or $s2.data.live.stale) { throw 'Snap2 capture failed' }
    $snap2Id = $s2.data.snapshotId

    # 2. No-op compare via MCP and CLI -> identical & unchanged
    $cmpNoopArgs = @{ action = 'compare'; session = $session; before = $snap1Id; after = $snap2Id; checkLive = $false }
    $mcpNoop = Invoke-McpTool $mcp 'pfkit_snapshot' $cmpNoopArgs
    $cliNoop = Invoke-CliTool 'pfkit_snapshot' $cmpNoopArgs
    if (($mcpNoop | ConvertTo-Json -Depth 16 -Compress) -cne ($cliNoop | ConvertTo-Json -Depth 16 -Compress)) {
        throw 'CLI vs MCP compare mismatch (noop)'
    }
    if ($mcpNoop.data.partyDiff.changed -or $mcpNoop.data.unitsDiff.changed) {
        throw "Read-only capture mutated state: $($mcpNoop | ConvertTo-Json -Depth 8 -Compress)"
    }
    Write-Host "PASS read-only no-op compare & CLI/MCP parity"

    # 3. Filtered capture by MeetingNpc GUID
    $sNpc = Invoke-McpTool $mcp 'pfkit_snapshot' @{ action = 'capture'; session = $session; guids = @($meetingGuid); includeParty = $false; limit = 4 }
    if (!$sNpc.ok -or $sNpc.data.areaUnits.matched -ne 1 -or $sNpc.data.areaUnits.items[0].guid -cne $meetingGuid) {
        throw "Filtered MeetingNpc capture failed: $($sNpc | ConvertTo-Json -Depth 6 -Compress)"
    }
    $npcInstance = $sNpc.data.areaUnits.items[0].instance
    Write-Host "PASS filtered MeetingNpc capture: instance=$npcInstance active=$($sNpc.data.areaUnits.items[0].active)"

    # 4. Live get while in area -> stale=false, areaMatches=true
    $liveGet = Invoke-McpTool $mcp 'pfkit_snapshot' @{ action = 'get'; session = $session; snapshotId = $snap1Id; checkLive = $true; limit = 4 }
    if (!$liveGet.ok -or $liveGet.data.live.stale -or $liveGet.data.live.areaMatches -ne $true) {
        throw "Expected fresh live get, got $($liveGet.data.live | ConvertTo-Json -Compress)"
    }
    Write-Host "PASS live get fresh (stale=false, areaMatches=true, currentFrame=$($liveGet.data.live.currentFrame))"

    # 5. Recruit Sentry via MCP: move_to_unit -> interact -> dialog_state -> dialog_select(Join)
    $baseDrive = @{ session = $session; area = $ready.area }
    $mv = Invoke-DriveAction $mcp 'move_to_unit' ($baseDrive + @{ instance = $npcInstance }) 30
    if ($mv.status -ne 'ok') { throw "move_to_unit status=$($mv.status) reason=$($mv.reason)" }
    $inter = Invoke-DriveAction $mcp 'interact' ($baseDrive + @{ instance = $npcInstance }) 20
    if ($inter.status -ne 'ok') { throw "interact status=$($inter.status) reason=$($inter.reason)" }
    $dlg = Invoke-DriveAction $mcp 'dialog_state' ($baseDrive + @{ instance = $npcInstance; dialog = $dialogGuid }) 15
    if ($dlg.status -ne 'ok' -or $joinAnswerGuid -notin $dlg.data.answers) {
        throw "dialog_state missing Join answer: $($dlg | ConvertTo-Json -Depth 6 -Compress)"
    }
    $sel = Invoke-DriveAction $mcp 'dialog_select' ($baseDrive + @{ instance = $npcInstance; dialog = $dialogGuid; cue = $dlg.data.cue; answer = $joinAnswerGuid }) 20
    if ($sel.status -ne 'ok') { throw "dialog_select status=$($sel.status) reason=$($sel.reason)" }
    Start-Sleep -Seconds 2
    Write-Host "Recruited Sentry via MCP (active dialog=$($sel.data.active))"

    # 6. Capture snap3 after recruitment and compare snap1 vs snap3 via MCP & CLI
    $s3 = Invoke-McpTool $mcp 'pfkit_snapshot' @{ action = 'capture'; session = $session; limit = 32 }
    if (!$s3.ok) { throw 'Snap3 capture failed' }
    $snap3Id = $s3.data.snapshotId

    $cmpRecruitArgs = @{ action = 'compare'; session = $session; before = $snap1Id; after = $snap3Id; guids = @($meetingGuid, $companionGuid); checkLive = $false }
    $mcpRecruit = Invoke-McpTool $mcp 'pfkit_snapshot' $cmpRecruitArgs
    $cliRecruit = Invoke-CliTool 'pfkit_snapshot' $cmpRecruitArgs
    if (($mcpRecruit | ConvertTo-Json -Depth 16 -Compress) -cne ($cliRecruit | ConvertTo-Json -Depth 16 -Compress)) {
        throw 'CLI vs MCP compare mismatch (after recruit)'
    }
    $joined = @($mcpRecruit.data.partyDiff.joined | Where-Object originalGuid -ceq $companionGuid)
    if (!$mcpRecruit.data.partyDiff.changed -or $joined.Count -ne 1 -or $joined[0].role -cne 'party') {
        throw "Expected Sentry joined in partyDiff: $($mcpRecruit.data.partyDiff | ConvertTo-Json -Depth 8 -Compress)"
    }
    if (!$mcpRecruit.data.unitsDiff.changed) {
        throw "Expected MeetingNpc change in unitsDiff: $($mcpRecruit.data.unitsDiff | ConvertTo-Json -Depth 8 -Compress)"
    }
    Write-Host "PASS before/after recruitment diff: joined=$($joined[0].name) ($($joined[0].instance)), portraitsAdded=$(@($mcpRecruit.data.partyDiff.portraitsDiff.added).Count), unitsChanged=$($mcpRecruit.data.unitsDiff.changedTotal) spawned=$($mcpRecruit.data.unitsDiff.spawnedTotal) despawned=$($mcpRecruit.data.unitsDiff.despawnedTotal) (CLI == MCP)"
} finally {
    if ($sessionDir -and (Test-Path $sessionDir)) {
        New-Item -ItemType File -Path (Join-Path $sessionDir 'STOP') -Force | Out-Null
    }
    if (!$driver.WaitForExit(120000)) { throw 'TestCompanion -Drive did not exit after STOP' }
    Write-Host "--- DRIVER OUTPUT ---"
    Get-Content $driverLog -Tail 15 -ErrorAction SilentlyContinue | Out-Host
    if ($driver.ExitCode -ne 0) {
        throw "Driver exited with $($driver.ExitCode). Err: $(Get-Content ($driverLog + '.err') -Raw -ErrorAction SilentlyContinue)"
    }
}

# 7. Post-exit staleness verification via BOTH MCP and CLI
try {
    $staleGetArgs = @{ action = 'get'; session = $session; snapshotId = $snap1Id; checkLive = $true; limit = 4 }
    $mcpStale = Invoke-McpTool $mcp 'pfkit_snapshot' $staleGetArgs
    $cliStale = Invoke-CliTool 'pfkit_snapshot' $staleGetArgs
    if (($mcpStale | ConvertTo-Json -Depth 16 -Compress) -cne ($cliStale | ConvertTo-Json -Depth 16 -Compress)) {
        throw 'CLI vs MCP post-exit get mismatch'
    }
    if (!$mcpStale.ok -or !$mcpStale.data.live.stale -or $mcpStale.data.live.staleReasons -notcontains 'session_ended') {
        throw "Expected stale session_ended after exit, got $($mcpStale.data.live | ConvertTo-Json -Compress)"
    }
    $staleCmpArgs = @{ action = 'compare'; session = $session; before = $snap1Id; after = $snap3Id; guids = @($meetingGuid, $companionGuid); checkLive = $true }
    $mcpStaleCmp = Invoke-McpTool $mcp 'pfkit_snapshot' $staleCmpArgs
    if ($mcpStaleCmp.data.warnings -notcontains 'before_stale' -or $mcpStaleCmp.data.warnings -notcontains 'after_stale') {
        throw 'Expected before_stale and after_stale warnings after exit'
    }
    Write-Host "PASS post-exit staleness marked (session_ended, before_stale, after_stale) & CLI == MCP"
    Write-Host "PASS live 14.2.1 acceptance (session=$session snap1=$snap1Id snap2=$snap2Id snap3=$snap3Id)"
} finally {
    try { $mcp.In.Close() } catch {}
    if (!$mcp.Proc.WaitForExit(5000)) { try { $mcp.Proc.Kill() } catch {} }
    $mcp.Proc.Dispose()
}

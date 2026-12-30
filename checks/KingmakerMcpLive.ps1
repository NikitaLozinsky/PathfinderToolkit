param([Parameter(Mandatory)][ValidatePattern('^[A-F0-9]{64}$')][string]$SaveId,
      [switch]$Dialog,
      [ValidateSet('First','Second')][string]$Farewell,
      [string]$McpDll="$PSScriptRoot/../src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll")
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
. "$PSScriptRoot/McpTestClient.ps1"
$entry=@{command='dotnet';args=@((Resolve-Path $McpDll).Path,'--repo',$repo,'--pwsh',(Get-Process -Id $PID).Path)}
$request=@{scenario='kingmaker';saveId=$SaveId;requestKey=[guid]::NewGuid().ToString('N')}
$client=Open-ConfiguredMcp
$id=$null
try {
    $offset=0
    do {
        $list=Call-Tool $client pfkit_list @{game='Kingmaker';limit=100;offset=$offset}
        $slot=$list.data.saves | Where-Object id -eq $SaveId
        $offset=$list.data.nextOffset
    } while (!$slot -and $list.data.hasMore)
    if ($slot.status -ne 'indexed') {throw 'Kingmaker copy not indexed'}
    $start=Call-Tool $client pfkit_run $request
    if (!$start.ok -or $start.data.reused) {throw ($start | ConvertTo-Json -Depth 5)}
    $id=$start.data.runId
    Close-Mcp $client -HardKill
    $client=Open-ConfiguredMcp
    $again=Call-Tool $client pfkit_run $request
    if (!$again.data.reused -or $again.data.runId -ne $id -or $again.data.pid -ne $start.data.pid) {throw 'Lost run on reconnect'}
    if ((Call-Tool $client pfkit_cancel @{runId=$id;owner='other'}).error.code -ne 'forbidden') {throw 'Foreign cancellation accepted'}
    $end=[datetime]::UtcNow.AddMinutes(15)
    do {
        $status=(Call-Tool $client pfkit_status @{runId=$id}).data
        $run=$status.run
        if ($run.status -ne 'running' -or [datetime]::UtcNow -gt $end) {throw "Unexpected status $($run.status) $($run.error)"}
        if ($run.session.phase -eq 'area_ready') {break}
        Start-Sleep -Seconds 3
    } while ($true)
    $s=$run.session
    if (!$s.verified -or $s.area -ne $slot.area -or $s.game -ne 'Kingmaker' -or $s.writeDenied -ne 'read_only' -or
        $s.capabilities -contains 'save' -or (Get-Process -Id $s.process).ProcessName -ne 'Kingmaker') {throw 'Wrong live state'}
    if (!$status.bridgeActive -or $status.bridgeSession.step.session -ne $s.key -or
        $status.bridgeSession.step.lastConfirmed.area -ne $s.area -or $status.bridgeSession.step.writePending) {
        throw "Invalid live diagnostics for $($s.key)"
    }
    'PASS Kingmaker MCP reconnect, loaded state, verified diagnostics and write refusal'
    if ($Dialog -or $Farewell) { & "$PSScriptRoot/KingmakerDialogLive.ps1" -Farewell $Farewell }
} finally {
    try {
        if ($id) {
            $null=Call-Tool $client pfkit_cancel @{runId=$id}
            $end=[datetime]::UtcNow.AddMinutes(6)
            do {
                $final=(Call-Tool $client pfkit_wait @{runId=$id;timeoutSeconds=10}).data
            } while ($final.status -eq 'running' -and [datetime]::UtcNow -lt $end)
            if ($final.status -ne 'cancelled' -or !$final.session.cleanup -or (Test-Path "$repo/artifacts/kingmaker/bridge/run.json") -or
                (Get-Process Kingmaker -ErrorAction Ignore)) {throw "Check cleanup: $($final.status) $($final.error)"}
            $report=(Call-Tool $client pfkit_report @{runId=$id}).data
            if (!$report.cleanup -or !$report.checks.verified -or $report.checks.key -ne $s.key) {throw 'Missing verified report'}
            $closed=(Call-Tool $client pfkit_status @{runId=$id}).data
            if ($closed.bridgeActive -or $closed.activeRun -or $closed.run.runnerAlive -or
                (Test-Path "$repo/artifacts/kingmaker/bridge/$($s.key)/ready.json")) {throw 'Stale activity after cleanup'}
            'PASS Kingmaker cancellation and restore'
        }
    } finally {Close-Mcp $client}
}

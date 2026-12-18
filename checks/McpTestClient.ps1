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

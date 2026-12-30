# Shared stdio client for the local Toolkit server. Caller sets $mcpDll and $pwsh.
function Start-McpClient([string]$RepoPath) {
    $psi=[Diagnostics.ProcessStartInfo]::new('dotnet')
    $psi.ArgumentList.Add($mcpDll)
    $psi.ArgumentList.Add('--repo')
    $psi.ArgumentList.Add($RepoPath)
    $psi.ArgumentList.Add('--pwsh')
    $psi.ArgumentList.Add($pwsh)
    $psi.UseShellExecute=$false
    $psi.CreateNoWindow=$true
    $psi.RedirectStandardInput=$true
    $psi.RedirectStandardOutput=$true
    $psi.RedirectStandardError=$true
    $psi.StandardOutputEncoding=[Text.UTF8Encoding]::new($false)
    $psi.StandardInputEncoding=[Text.UTF8Encoding]::new($false)
    $proc=[Diagnostics.Process]::Start($psi)
    [pscustomobject]@{Proc=$proc; In=$proc.StandardInput; Out=$proc.StandardOutput; Err=$proc.StandardError.ReadToEndAsync(); NextId=1}
}
function Send-Mcp($Client,[string]$Method,$Params) {
    $id=$Client.NextId++
    $req=[ordered]@{jsonrpc='2.0'; id=$id; method=$Method}
    if ($null -ne $Params) {$req.params=$Params}
    $Client.In.WriteLine(($req | ConvertTo-Json -Depth 12 -Compress))
    $Client.In.Flush()
    $read=$Client.Out.ReadLineAsync()
    if (!$read.Wait(60000)) {throw "No MCP response for $Method, request $id"}
    $line=$read.Result
    if (!$line) {
        $stderr=if ($Client.Err.Wait(1000)) {$Client.Err.Result} else {'MCP output closed'}
        throw "MCP server closed stdout unexpectedly. stderr=$stderr"
    }
    $resp=$line | ConvertFrom-Json -Depth 16
    if ($resp.id -ne $id) {throw "Mismatched JSON-RPC id: expected $id got $($resp.id)"}
    $resp
}
function Invoke-McpTool($Client,[string]$Tool,$ArgsObj=@{}) {
    $r=Send-Mcp $Client 'tools/call' @{name=$Tool; arguments=$ArgsObj}
    if ($r.error) {throw "JSON-RPC error calling $($Tool): $($r.error.message)"}
    $r.result.structuredContent
}
function Stop-McpClient($Client) {
    try {$Client.In.Close()} catch {}
    if (!$Client.Proc.WaitForExit(5000)) {try {$Client.Proc.Kill()} catch {}}
    $Client.Proc.Dispose()
}

param(
    [Parameter(Mandatory)][ValidateSet('install','verify','restore')] [string]$Action,
    [string]$ConfigPath = (Join-Path $env:USERPROFILE '.gemini\config\mcp_config.json'),
    [string]$ServerName = 'pathfinder-toolkit',
    [string]$BackupDir = (Join-Path (Split-Path $PSScriptRoot) 'artifacts\mcp\config-backups')
)
$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot
$dll = Join-Path $repo 'src\Mcp\bin\Release\net8.0-windows\PathfinderMcp.dll'
$backupDir = $BackupDir
$backupFile = Join-Path $backupDir 'mcp_config.before.json'
$backupMeta = Join-Path $backupDir 'mcp_config.before.meta.json'

function Test-McpEntry([string]$Path, [string]$Name) {
    if (!(Test-Path -LiteralPath $Path -PathType Leaf)) { throw "Missing MCP config: $Path" }
    $cfg = Get-Content -LiteralPath $Path -Raw | ConvertFrom-Json -AsHashtable
    if (!$cfg.Contains('mcpServers') -or !$cfg.mcpServers.Contains($Name)) {
        throw "Entry '$Name' not found in $Path"
    }
    $entry = $cfg.mcpServers[$Name]
    $psi = [Diagnostics.ProcessStartInfo]::new([string]$entry.command)
    foreach ($a in @($entry.args)) { $psi.ArgumentList.Add([string]$a) }
    $psi.WorkingDirectory = $repo
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.RedirectStandardInput = $true
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $proc = [Diagnostics.Process]::Start($psi)
    try {
        function Send-Rpc([int]$Id, [string]$Method, $Params) {
            $req = [ordered]@{ jsonrpc = '2.0'; id = $Id; method = $Method }
            if ($null -ne $Params) { $req.params = $Params }
            $proc.StandardInput.WriteLine(($req | ConvertTo-Json -Depth 10 -Compress))
            $proc.StandardInput.Flush()
            $task = $proc.StandardOutput.ReadLineAsync()
            if (!$task.Wait(10000)) { throw "Timeout waiting for MCP response to $Method" }
            $line = $task.Result
            if (!$line) { throw "MCP server exited before answering $Method. stderr=$($proc.StandardError.ReadToEnd())" }
            $resp = $line | ConvertFrom-Json -Depth 16
            if ($resp.id -ne $Id -or $resp.error) { throw "Protocol error on $($Method): $line" }
            $resp
        }
        $init = Send-Rpc 1 'initialize' @{ protocolVersion = '2025-03-26'; clientInfo = @{ name = 'McpConfigVerify'; version = '1.0' } }
        if ($init.result.serverInfo.name -ne 'pathfinder-toolkit-mcp') { throw "Unexpected serverInfo: $($init.result.serverInfo.name)" }
        $proc.StandardInput.WriteLine('{"jsonrpc":"2.0","method":"notifications/initialized"}')
        $proc.StandardInput.Flush()
        $list = Send-Rpc 2 'tools/list' @{}
        $names = @($list.result.tools | ForEach-Object { $_.name })
        foreach ($reqTool in 'pfkit_status','pfkit_list','pfkit_run','pfkit_wait','pfkit_cancel','pfkit_report') {
            if ($reqTool -notin $names) { throw "Missing discovered tool: $reqTool" }
        }
        $st = Send-Rpc 3 'tools/call' @{ name = 'pfkit_status'; arguments = @{} }
        $sc = $st.result.structuredContent
        if (!$sc.ok) { throw "pfkit_status failed: $($sc | ConvertTo-Json -Compress)" }
        [pscustomobject]@{
            config = $Path
            server = $Name
            protocolVersion = $init.result.protocolVersion
            serverName = $init.result.serverInfo.name
            tools = $names
            gameRunning = $sc.data.gameRunning
            bridgeActive = $sc.data.bridgeActive
        }
    } finally {
        try { $proc.StandardInput.Close() } catch {}
        if (!$proc.WaitForExit(3000)) { try { $proc.Kill() } catch {} }
        $proc.Dispose()
    }
}

function Restore-Config {
    if (!(Test-Path -LiteralPath $backupFile -PathType Leaf)) { throw "Backup not found: $backupFile" }
    $meta = Get-Content -LiteralPath $backupMeta -Raw | ConvertFrom-Json
    if ((Get-FileHash -LiteralPath $backupFile).Hash -cne $meta.sha256) { throw 'Backup hash mismatch' }
    $tmp = "$ConfigPath.pfkit.restore"
    Copy-Item -LiteralPath $backupFile -Destination $tmp -Force
    Move-Item -LiteralPath $tmp -Destination $ConfigPath -Force
    if ((Get-FileHash -LiteralPath $ConfigPath).Hash -cne $meta.sha256) { throw 'Restored hash mismatch' }
    "Restored $ConfigPath (SHA256=$($meta.sha256))"
}

if ($Action -eq 'restore') {
    Restore-Config
    return
}

if ($Action -eq 'verify') {
    Test-McpEntry $ConfigPath $ServerName
    return
}

# install
if (!(Test-Path -LiteralPath $dll -PathType Leaf)) {
    dotnet build "$repo/PathfinderToolkit.slnx" -c Release --nologo | Out-Host
    if ($LASTEXITCODE) { throw 'Release build failed' }
}
if (!(Test-Path -LiteralPath $ConfigPath -PathType Leaf)) { throw "Target MCP config not found: $ConfigPath" }
New-Item -ItemType Directory -Force $backupDir | Out-Null
if (!(Test-Path -LiteralPath $backupFile -PathType Leaf)) {
    Copy-Item -LiteralPath $ConfigPath -Destination $backupFile -Force
    @{
        source = $ConfigPath
        sha256 = (Get-FileHash -LiteralPath $backupFile).Hash
        savedUtc = [datetime]::UtcNow.ToString('O')
    } | ConvertTo-Json | Set-Content -LiteralPath $backupMeta
}

$cfg = Get-Content -LiteralPath $ConfigPath -Raw | ConvertFrom-Json -AsHashtable
if (!$cfg.Contains('mcpServers') -or $null -eq $cfg.mcpServers) { $cfg.mcpServers = [ordered]@{} }
$cfg.mcpServers[$ServerName] = [ordered]@{
    command = 'dotnet'
    args = @($dll, '--repo', $repo)
}
$tmp = "$ConfigPath.pfkit.tmp"
$cfg | ConvertTo-Json -Depth 16 | Set-Content -LiteralPath $tmp -Encoding utf8NoBOM
Move-Item -LiteralPath $tmp -Destination $ConfigPath -Force

try {
    $verified = Test-McpEntry $ConfigPath $ServerName
    $verified
} catch {
    Write-Warning "Protocol verification failed; restoring original config: $_"
    Restore-Config | Out-Host
    throw
}

param(
    [Parameter(Mandatory)][ValidateSet('install','verify','restore')] [string]$Action,
    [string]$ConfigPath = (Join-Path $env:USERPROFILE '.gemini\config\mcp_config.json'),
    [string]$ServerName = 'pathfinder-toolkit',
    [string]$BackupDir = (Join-Path (Split-Path $PSScriptRoot) 'artifacts\mcp\config-backups'),
    [string]$McpDll = ''
)
$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot
$dll = if ($McpDll) { (Resolve-Path -LiteralPath $McpDll).Path } else { Join-Path $repo 'src\Mcp\bin\Release\net8.0-windows\PathfinderMcp.dll' }
$ConfigPath = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($ConfigPath)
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
        foreach ($reqTool in 'pfkit_status','pfkit_list','pfkit_run','pfkit_wait','pfkit_cancel','pfkit_report','pfkit_search','pfkit_blueprints') {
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

if ($Action -eq 'verify') {
    Test-McpEntry $ConfigPath $ServerName
    return
}

if ($Action -eq 'install' -and !(Test-Path -LiteralPath $dll -PathType Leaf)) {
    dotnet build "$repo/PathfinderToolkit.slnx" -c Release --nologo | Out-Host
    if ($LASTEXITCODE) { throw 'Release build failed' }
}
if (!(Test-Path -LiteralPath $ConfigPath -PathType Leaf)) { throw "Target MCP config not found: $ConfigPath" }
$currentHash = (Get-FileHash -LiteralPath $ConfigPath).Hash
if (!(Test-Path -LiteralPath $backupFile -PathType Leaf)) {
    if ($Action -eq 'restore') { throw "Backup not found: $backupFile" }
    New-Item -ItemType Directory -Force $backupDir | Out-Null
    Copy-Item -LiteralPath $ConfigPath -Destination $backupFile
    @{
        source = $ConfigPath
        sha256 = $currentHash
        savedUtc = [datetime]::UtcNow.ToString('O')
    } | ConvertTo-Json | Set-Content -LiteralPath $backupMeta
}

$meta = Get-Content -LiteralPath $backupMeta -Raw | ConvertFrom-Json
if ($meta.source -ne $ConfigPath) { throw 'Backup belongs to another config. Use a separate -BackupDir.' }
if ((Get-FileHash -LiteralPath $backupFile).Hash -cne $meta.sha256) { throw 'Backup hash mismatch' }

# Reconstruct the expected installation, including backups from the original installer.
$cfg = Get-Content -LiteralPath $backupFile -Raw | ConvertFrom-Json -AsHashtable
if (!$cfg.Contains('mcpServers') -or $null -eq $cfg.mcpServers) { $cfg.mcpServers = [ordered]@{} }
$cfg.mcpServers[$ServerName] = [ordered]@{
    command = 'dotnet'
    args = @($dll, '--repo', $repo)
}
$tmp = "$ConfigPath.$([guid]::NewGuid().ToString('N')).tmp"
try {
    $cfg | ConvertTo-Json -Depth 100 -WarningAction Stop | Set-Content -LiteralPath $tmp -Encoding utf8NoBOM
    $installedHash = (Get-FileHash -LiteralPath $tmp).Hash
    if ($currentHash -cne $meta.sha256 -and $currentHash -cne $installedHash) {
        throw 'Config changed since backup. Keep newer settings and use a separate -BackupDir for a new installation.'
    }
    if ($Action -eq 'restore') {
        Copy-Item -LiteralPath $backupFile -Destination $tmp -Force
        $targetHash = $meta.sha256
    } else {
        # Verify the candidate before touching the active config.
        $verified = Test-McpEntry $tmp $ServerName
        $verified.config = $ConfigPath
        $targetHash = $installedHash
    }
    if ((Get-FileHash -LiteralPath $ConfigPath).Hash -cne $currentHash) { throw 'Config changed during operation' }
    if ($targetHash -cne $currentHash) { [IO.File]::Move($tmp, $ConfigPath, $true) }
    if ((Get-FileHash -LiteralPath $ConfigPath).Hash -cne $targetHash) { throw 'Config hash mismatch' }
    if ($Action -eq 'restore') { "Restored $ConfigPath (SHA256=$targetHash)" } else { $verified }
} finally {
    if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Force }
}

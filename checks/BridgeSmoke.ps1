param([ValidateRange(0,10)][int]$Runs=1, [switch]$IncludeOrdinary,
    [ValidateSet('WotR','Kingmaker')][string]$Adapter='WotR',
    [ValidatePattern('^[A-F0-9]{64}$')][string]$SaveId,
    [switch]$Diagnostics)
$ErrorActionPreference='Stop'
$bridge=Join-Path $PSScriptRoot 'Bridge.ps1'
$km=$Adapter -eq 'Kingmaker'
$repo=Split-Path $PSScriptRoot
$root=if ($km) {"$repo/artifacts/kingmaker/bridge"} else {"$repo/artifacts/bridge"}
if ($IncludeOrdinary -and ($km -or $SaveId -or $Diagnostics)) {throw 'Ordinary requires the regular WotR smoke test'}
if ($Diagnostics -and !$SaveId) {throw 'Diagnostics requires a verified copy'}
function Read-SessionStatus {
    $reply=dotnet "$repo/src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll" cli pfkit_status '{}' | ConvertFrom-Json
    if (!$reply.ok) {throw 'Cannot verify MCP status'}
    $reply.data
}
function Read-BridgeStatus([string]$Command='status',[int]$TimeoutMs=6000) {
    $observation = & $bridge $Command -Adapter $Adapter -TimeoutMs $TimeoutMs | ConvertFrom-Json
    if (!$observation.state) {throw 'Empty observation'}
    Write-Host "$($observation.pid) $($observation.state) $($observation.reason) frame=$($observation.frame)"
    return $observation
}
function Wait-BridgeMenu {
    $deadline=[datetime]::UtcNow.AddMinutes(6)
    $dismissed=$false
    $probed=$false
    while ([datetime]::UtcNow -lt $deadline) {
        $result=Read-BridgeStatus
        if ($Diagnostics -and !$probed -and $result.state -eq 'timeout' -and $result.reason -eq 'frame') {
            $probed=$true
            # Observe the real frame deadline while Unity is busy starting up.
            $probe=Read-BridgeStatus dismiss 5000
            if ($probe.state -eq 'timeout') {
                $trace=Get-Content "$dir/last-step.json" -Raw|ConvertFrom-Json
                if (!$trace.recheck) {throw 'Missing frame recheck'}
                Write-Host "PASS dismiss timeout $($probe.reason), probe $($trace.recheck)"
            }
        }
        switch ($result.state) {
            'menu_ready' {
                Start-Sleep -Milliseconds 650
                $second=Read-BridgeStatus
                if ($second.state -eq 'menu_ready' -and $second.frame -gt $result.frame -and
                    $second.thread -eq $result.thread -and $second.build -and $second.game) {return $second}
            }
            'blocked' {
                if ($result.reason -ne 'umm' -or $dismissed) {throw "Blocked: $($result.reason)"}
                $dismissed=$true
                if ($Diagnostics) {
                    $null=Read-BridgeStatus dismiss 1
                    $attempts=@(Get-Content "$dir/steps.jsonl"|ConvertFrom-Json | Where-Object {
                        $_.command -like 'dismiss*' -and $_.lastConfirmed.frame -ge $result.frame
                    })
                    if ($attempts.Count -gt 2 -or $attempts[0].state -notin 'timeout','connecting' -or
                        $attempts[0].reason -ne 'deadline' -or !$attempts[0].recheck) {throw 'Missing timeout, probe or retry bound'}
                    Write-Host "PASS dismiss deadline, recheck $($attempts[0].recheck), attempts $($attempts.Count)"
                } else {$null=Read-BridgeStatus dismiss}
            }
            'unknown' {throw $result.reason}
            'offline' {throw 'Game exited before menu'}
        }
        Start-Sleep -Seconds 3
    }
    throw 'Menu deadline exceeded'
}
function Invoke-BridgeSmoke([bool]$Ordinary) {
    $mode=if ($Ordinary) {'ordinary'} else {'start'}
    $options=@{Adapter=$Adapter}
    if ($SaveId) {$options.SaveId=$SaveId;$options.KmReadOnly=$km}
    elseif ($km) {$options.SaveId='empty'}
    & $bridge $mode @options
    try {
        $run=Get-Content "$root/run.json" -Raw|ConvertFrom-Json
        $dir="$root/$($run.key)"
        Write-Host "$Adapter $($run.key)"
        if ($Ordinary) {
            $log=Join-Path $HOME 'AppData/LocalLow/Owlcat Games/Pathfinder Wrath Of The Righteous/Player.log'
            $end=[datetime]::UtcNow.AddMinutes(3)
            while (!(Select-String -LiteralPath $log -SimpleMatch '[PathfinderBridge] Inactive: no test session' -Quiet -ErrorAction SilentlyContinue)) {
                if ([datetime]::UtcNow -gt $end) {throw 'Missing inactive marker'}
                Start-Sleep -Seconds 2
            }
            # Wait until UMM has flushed its log and mods have completed startup.
            $gameLog=Join-Path (Split-Path $log) 'GameLogFull.txt'
            $ummLog=Join-Path $env:WOTR_PATH 'Wrath_Data/Managed/UnityModManager/Log.txt'
            $end=[datetime]::UtcNow.AddMinutes(6)
            while (!(Select-String -LiteralPath $gameLog -SimpleMatch 'GameStarter.StartGame finished' -Quiet -ErrorAction SilentlyContinue) -or
                !(Select-String -LiteralPath $ummLog -SimpleMatch '[PathfinderBridge] Inactive: no test session' -Quiet -ErrorAction SilentlyContinue)) {
                if ([datetime]::UtcNow -gt $end) {throw 'Ordinary startup deadline exceeded'}
                Start-Sleep -Seconds 3
            }
            Start-Sleep -Seconds 6
            if ((Read-BridgeStatus status 2000).state -ne 'connecting') {throw 'Unexpected connection'}
        } else {
            $ready=Wait-BridgeMenu
            if ((Read-BridgeStatus cancel).state -ne 'cancelled') {throw 'Cancellation failed'}
            Start-Sleep -Milliseconds 800
            $again=Read-BridgeStatus
            if ($again.state -ne 'menu_ready' -or $again.id -eq $ready.id -or $again.frame -le $ready.frame) {
                throw 'Reconnect failed'
            }
            if ($Diagnostics) {
                if (!(Get-Content "$dir/steps.jsonl"|ConvertFrom-Json|Where-Object command -eq dismiss)) {throw 'UMM window not present'}
                if ((Read-BridgeStatus load).state -ne 'loading') {throw 'Expected isolated load'}
                $end=[datetime]::UtcNow.AddMinutes(6)
                do {
                    $live=Read-BridgeStatus
                    if ($live.state -eq 'area_ready' -and !$live.loadingScreen) {break}
                    if ($live.state -notin 'connecting','timeout','loading','area_ready' -or [datetime]::UtcNow -gt $end) {throw 'Unverified load'}
                    Start-Sleep -Seconds 2
                } while ($true)
                $status=Read-SessionStatus
                $step=$status.bridgeSession.step
                if (!$status.bridgeActive -or $step.session -ne $run.key -or $step.pid -ne $run.process -or
                    $step.lastConfirmed.frame -ne $live.frame -or !$live.isolated -or $step.writePending) {throw 'Invalid session progress'}
                $steps=Get-Content "$dir/steps.jsonl"|ConvertFrom-Json
                if (!($steps|Where-Object phase -eq 'loading') -or ($steps|Where-Object command -in 'save','dialog_select')) {throw 'Unexpected replay'}
                Write-Host "PASS live progress $($live.area)"
            }
        }
    }
    finally {
        & $bridge stop -Adapter $Adapter
        try {
            if ((Read-BridgeStatus).state -ne 'offline') {throw 'Stale status after stop'}
            if ($Diagnostics) {
                $gone=Read-SessionStatus
                if ($gone.bridgeActive -or $gone.bridgeSession.phase -ne 'process_exit') {throw 'Stale process after exit'}
            }
        } finally { & $bridge restore -Adapter $Adapter }
        if ($Diagnostics) {
            $clean=Read-SessionStatus
            if ($clean.bridgeActive -or $clean.bridgeSession -or (Test-Path "$dir/ready.json")) {throw 'Stale activity after restore'}
            Write-Host 'PASS process exit, cancellation, reconnect and restore'
        }
    }
}
if (!$Runs -and !$IncludeOrdinary) {throw 'Specify at least one run'}
for ($i=0;$i -lt $Runs;$i++) {
    Invoke-BridgeSmoke $false
    if ($i+1 -lt $Runs -or $IncludeOrdinary) {Start-Sleep -Seconds 5}
}
if ($IncludeOrdinary) {Invoke-BridgeSmoke $true}

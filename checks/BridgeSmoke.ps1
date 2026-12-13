param([ValidateRange(0,10)][int]$Runs=1, [switch]$IncludeOrdinary)
$ErrorActionPreference='Stop'
$bridge=Join-Path $PSScriptRoot 'Bridge.ps1'
function Read-BridgeStatus([string]$Command='status',[int]$TimeoutMs=6000) {
    $observation = & $bridge $Command $TimeoutMs | ConvertFrom-Json
    if (!$observation.state) {throw 'Empty observation'}
    Write-Host "$($observation.pid) $($observation.state) $($observation.reason) frame=$($observation.frame)"
    return $observation
}
function Wait-BridgeMenu {
    $deadline=[datetime]::UtcNow.AddMinutes(6)
    $dismissed=$false
    while ([datetime]::UtcNow -lt $deadline) {
        $result=Read-BridgeStatus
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
                $null=Read-BridgeStatus dismiss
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
    & $bridge $mode
    try {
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
        }
    }
    finally {
        & $bridge stop
        if ((Read-BridgeStatus).state -ne 'offline') {throw 'Stale status after stop'}
        & $bridge restore
    }
}
if (!$Runs -and !$IncludeOrdinary) {throw 'Specify at least one run'}
for ($i=0;$i -lt $Runs;$i++) {
    Invoke-BridgeSmoke $false
    if ($i+1 -lt $Runs -or $IncludeOrdinary) {Start-Sleep -Seconds 5}
}
if ($IncludeOrdinary) {Invoke-BridgeSmoke $true}

param([Parameter(Mandatory,ParameterSetName='copy')][string]$SaveId,
      [Parameter(Mandatory,ParameterSetName='audit')][switch]$Empty)
$ErrorActionPreference='Stop'
. "$PSScriptRoot/Saves.ps1"
. "$PSScriptRoot/KingmakerSaves.ps1"
$bridge="$PSScriptRoot/Bridge.ps1"
$work="$(Split-Path $PSScriptRoot)/artifacts/kingmaker/bridge"
function Send-Km([string]$Action,[string]$Arg='') {
    $r=& $bridge $Action -Adapter Kingmaker -Arg $Arg | ConvertFrom-Json
    if (!$r.state -or $r.state -eq 'offline' -or $r.pid -ne $run.process) {throw "Lost session $Action"}
    if ($r.state -notin 'connecting','timeout','busy','cancelled' -and $r.reason -ne 'unsupported_command' -and
        ($r.adapter -cne 'Kingmaker' -or !$r.isolated -or $r.capabilities -notcontains 'quest_complete' -or
        $r.capabilities -contains 'grant')) {throw "Invalid adapter: $($r.reason)"}
    Write-Host "$($r.pid) $Action $($r.state) $($r.reason) $($r.objectiveState)"
    $r
}
function Wait-Km([string]$State) {
    $deadline=[datetime]::UtcNow.AddMinutes(6)
    $dismissed=$false
    while ([datetime]::UtcNow -lt $deadline) {
        $r=Send-Km status
        if ($r.state -eq $State) {return $r}
        if ($r.state -eq 'blocked' -and $r.reason -eq 'umm' -and !$dismissed) {
            $null=Send-Km dismiss
            $dismissed=$true
        } elseif ($r.state -notin 'loading','saving','connecting','timeout','busy') {
            throw "Expected $State, received $($r.state) $($r.reason)"
        }
        Start-Sleep -Seconds 2
    }
    throw "Timeout $State"
}
function Invoke-KmSession([string]$Id,[string]$Phase) {
    if ($Phase -ne 'empty') {
        if ($Id -cnotmatch '^[A-F0-9]{64}$') {throw 'Invalid SHA256'}
        $slot=Read-KmSlot "$kmLibrary/$Id.zks"
        $expected=if ($Phase -eq 'change') {'Started'} else {'Completed'}
        if ($slot.id -cne $Id -or $slot.objective -ne $expected) {throw 'Wrong source state'}
    }
    & $bridge start -Adapter Kingmaker -SaveId $Id | Out-Host
    $run=Get-Content "$work/run.json" -Raw|ConvertFrom-Json
    $pending=$false
    try {
        $menu=Wait-Km menu_ready
        if ((Send-Km grant).reason -ne 'unsupported_command') {throw 'WotR command accepted'}
        if ($Phase -eq 'empty') {
            if ($menu.slots -ne 0 -or (Send-Km load).reason -ne 'empty_or_missing_dlc') {throw 'Nonempty profile'}
            if ((Send-Km cancel).state -ne 'cancelled' -or (Wait-Km menu_ready).slots -ne 0) {throw 'Cancel failed'}
            return
        }
        if ($menu.slots -ne 1 -or (Send-Km load).state -ne 'loading') {throw 'Load refused'}
        $before=Wait-Km area_ready
        if ($before.gameId -ne $slot.gameId -or $before.area -ne $slot.area -or $before.money -ne $slot.money -or
            $before.heroId -ne $slot.hero -or ($before.party -join ',') -ne ($slot.party -join ',') -or
            $before.objective -ne $kmGoal -or $before.objectiveState -ne $expected -or $before.questState -ne $slot.quest) {throw 'Loaded state mismatch'}
        if ($Phase -eq 'reload') {return $before}
        if ((Send-Km auto_check).reason -ne 'auto_blocked') {throw 'Autosave guard'}
        if ((Send-Km quest_complete 'invalid').reason -ne 'quest_precondition') {throw 'Wrong recipe accepted'}
        $after=Send-Km quest_complete $kmGoal
        if ($after.objectiveState -ne 'Completed') {throw 'Transition failed'}
        $pending=$true
        $start=Send-Km save
        if ($start.state -eq 'blocked') {$pending=$false;throw "Save blocked $($start.reason)"}
        $saved=Wait-Km saved
        $pending=$false
        if ($saved.output -notmatch '^Manual_\d+_PFKITRESULT\.zks$') {throw 'Unexpected output'}
        $dir=Join-Path $kmProfiles $run.key
        if ((Get-FileHash "$dir/Manual_1_PFKIT.zks").Hash -ne $Id) {throw 'Input changed'}
        $result=Import-KmSlot "$dir/$($saved.output)"
        if ($result.gameId -ne $slot.gameId -or $result.objective -ne 'Completed' -or $result.id -eq $Id) {throw 'Persistence failed'}
        [pscustomobject]@{before=$before;after=$after;result=$result.id}
    } finally {
        if ($pending -and (Get-Process -Id $run.process -ErrorAction Ignore)) {
            $end=[datetime]::UtcNow.AddMinutes(6)
            do {
                $last=& $bridge status -Adapter Kingmaker | ConvertFrom-Json
                if ($last.state -in 'saved','failed','offline','area_ready') {break}
                if ([datetime]::UtcNow -ge $end) {throw 'Write outcome unknown. Check Bridge status before stop and restore.'}
                Start-Sleep 2
            } while ($true)
        }
        & $bridge stop -Adapter Kingmaker|Out-Host
        & $bridge restore -Adapter Kingmaker|Where-Object {$_ -is [string]}|Out-Host
    }
}
if ($Empty) {Invoke-KmSession empty empty;return}
$change=Invoke-KmSession $SaveId change
$reload=Invoke-KmSession $change.result reload
if ($reload.pid -eq $change.before.pid -or $reload.gameId -ne $change.before.gameId) {throw 'Cold reload mismatch'}
$report="$work/quest-$($reload.id).json"
@{adapter='Kingmaker';source=$SaveId;change=$change;reload=$reload}|ConvertTo-Json -Depth 8|Set-Content $report
"PASS Kingmaker $report"

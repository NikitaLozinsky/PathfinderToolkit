param([Parameter(Mandatory,ParameterSetName='copy')][string]$SaveId,
      [Parameter(ParameterSetName='copy')][switch]$ReadOnly,
      [Parameter(ParameterSetName='copy')][ValidatePattern('^[a-f0-9]{32}$')][string]$ScenarioId,
      [Parameter(Mandatory,ParameterSetName='audit')][switch]$Empty)
$ErrorActionPreference='Stop'
. "$PSScriptRoot/KingmakerSession.ps1"
if ($Empty) {Invoke-KmSession empty empty;return}
if ($ScenarioId) {
    Publish-KmSession starting
    try {
        $null=Invoke-KmSession $SaveId inspect
        Assert-KmActive
        Publish-KmSession finished passed
    } catch {
        if ($_.Exception.Message -eq 'CANCELLED') {Publish-KmSession closed cancelled;return}
        Publish-KmSession failed infrastructure_failed $_.Exception.Message
        throw
    }
    return
}
if ($ReadOnly) {
    $null=Invoke-KmSession $SaveId inspect
    'PASS Kingmaker read-only'
    return
}
$change=Invoke-KmSession $SaveId change
$reload=Invoke-KmSession $change.result reload
if ($reload.pid -eq $change.before.pid -or $reload.gameId -ne $change.before.gameId) {throw 'Cold reload mismatch'}
$report="$work/quest-$($reload.id).json"
@{adapter='Kingmaker';source=$SaveId;change=$change;reload=$reload}|ConvertTo-Json -Depth 8|Set-Content $report
"PASS Kingmaker $report"

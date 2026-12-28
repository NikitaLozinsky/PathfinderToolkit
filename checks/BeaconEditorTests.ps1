# Run against a fresh TestCompanion -DecorEditor session.
$ErrorActionPreference='Stop'
$editor="$PSScriptRoot/BeaconEditor.ps1"
$file="$PSScriptRoot/../artifacts/beacon-$([guid]::NewGuid().ToString('N')).json"
function Assert-Pose($actual,$expected) {
    for ($i=0;$i -lt 5;$i++) {
        if ([Math]::Abs($actual.pose[$i]-$expected[$i]) -gt .001) {throw "Mismatch at pose[$i]"}
    }
}
$original=& $editor read
if ($original.preview) {throw 'Cancel current preview before testing'}
try {
    $pose=119,39.81,156,45,0.8
    $changed=& $editor set -Pose $pose
    Assert-Pose $changed $pose
    if (!$changed.preview -or $changed.overlap -or $changed.blocksApproach -or !$changed.reachable) {throw 'Invalid clear placement'}
    $null=& $editor export -File $file
    $reset=& $editor cancel
    if ($reset.preview) {throw 'Preview still active'}
    Assert-Pose $reset $original.pose
    $imported=& $editor import -File $file
    Assert-Pose $imported $pose
    $blocked=& $editor set -Pose ($original.hero + @(0,1))
    if (!$blocked.blocksApproach) {throw 'Missed blocked approach'}
    try {$null=& $editor set -Pose 117,40,154,0,0;throw 'Accepted invalid scale'}
    catch {if ($_.Exception.Message -notmatch 'invalid_pose') {throw}}
    Assert-Pose (& $editor read) $blocked.pose
    $changed | ConvertTo-Json -Compress
    $blocked | ConvertTo-Json -Compress
    Write-Host "PASS placement round trip, cancellation and approach warning. $file"
} finally {
    $restored=& $editor cancel
    Assert-Pose $restored $original.pose
}

param([Parameter(Mandatory)][ValidatePattern('^[A-F0-9]{64}$')][string]$SaveId, [string]$CancelFile, [switch]$Drive, [switch]$RosterCycle, [switch]$QuestCycle, [switch]$ReactionCycle, [switch]$BondCycle, [switch]$FinaleCycle, [switch]$RoomProbe, [switch]$RoomCycle, [switch]$DecorCycle, [switch]$DecorEditor, [ValidateRange(1,2147483647)][int]$ExpectedQuestReward=25, [switch]$ProgressionCycle, [switch]$ReadOnly,
    [ValidateSet('Meeting','Join','Decline','Full')][string]$Choice='Meeting')
$ErrorActionPreference='Stop'
if (@($QuestCycle,$RosterCycle,$ReactionCycle,$BondCycle,$FinaleCycle,$RoomProbe,$RoomCycle,$DecorCycle,$DecorEditor | Where-Object {$_}).Count -gt 1) {throw 'Choose one companion scenario'}
$root=Split-Path $PSScriptRoot
$bin="$root/src/TestCompanion/bin/Release/net48"
if ($env:PFKIT_BASELINE_BRIDGE) {
    $base=(Resolve-Path -LiteralPath $env:PFKIT_BASELINE_BRIDGE).Path
    & "$PSScriptRoot/VerifyCompanionBaseline.ps1" -Directory $base
    $bin=Join-Path $base 'companion'
}
$dest=Join-Path $env:WOTR_PATH 'Mods/PathfinderTestCompanion'
if ((Test-Path $dest) -or (Get-Process Wrath -ErrorAction SilentlyContinue) -or (Test-Path "$root/artifacts/bridge/run.json")) {
    throw 'Close WotR or inspect the existing test installation first'
}
$known=@{}
foreach ($file in 'Info.json','PathfinderTestCompanion.dll') {$known[$file]=(Get-FileHash "$bin/$file").Hash}
if ($RoomProbe -or $RoomCycle -or $DecorCycle -or $DecorEditor) {
    $bundle="$root/artifacts/UnityRoom21-2020/Bundles/pfkitroom21.scenes"
    if ($DecorCycle -or $DecorEditor) {$known['pfkitbeacon.assets']=(Get-FileHash "$root/artifacts/UnityRoom21-2020/Bundles/pfkitbeacon.assets").Hash}
    $known['pfkitroom21.scenes']=(Get-FileHash $bundle).Hash
}
$backup="$root/artifacts/companion-test/$([guid]::NewGuid().ToString('N'))"
New-Item $backup -ItemType Directory | Out-Null
$known | ConvertTo-Json | Set-Content "$backup/manifest.json"
Write-Host "Test installation journal $backup"
New-Item -ItemType Directory -Path $dest | Out-Null
try {
    foreach ($file in $known.Keys) {if ($file -in 'pfkitroom21.scenes','pfkitbeacon.assets') {Copy-Item -LiteralPath "$root/artifacts/UnityRoom21-2020/Bundles/$file" -Destination $dest}
        else {Copy-Item -LiteralPath "$bin/$file" -Destination $dest}}
    if ($DecorCycle -or $DecorEditor) {
        if ($Drive -or $ProgressionCycle -or $Choice -ne "Meeting") {throw "Choose one companion scenario"}
        $phases=if ($DecorEditor) {"editor"} else {"visit","restart"}
        foreach ($phase in $phases) {
            & "$PSScriptRoot/SaveCycle.ps1" -SaveId $SaveId -DecorPhase $phase -ReadOnly -CancelFile $CancelFile
        }
    } elseif ($RosterCycle -or $QuestCycle -or $ReactionCycle -or $BondCycle -or $FinaleCycle -or $RoomProbe -or $RoomCycle) {
        if ($Drive -or $ProgressionCycle -or $Choice -ne "Meeting") {throw 'Choose one companion scenario'}
        & "$PSScriptRoot/SaveCycle.ps1" -SaveId $SaveId -RosterCycle:$RosterCycle -QuestCycle:$QuestCycle -ReactionCycle:$ReactionCycle -BondCycle:$BondCycle -FinaleCycle:$FinaleCycle -RoomProbe:$RoomProbe -RoomCycle:$RoomCycle -ExpectedQuestReward $ExpectedQuestReward -ReadOnly:$ReadOnly -CancelFile $CancelFile
    } elseif ($ProgressionCycle) {
        if ($Drive -or $Choice -ne "Meeting") {throw 'Choose one companion scenario'}
        & "$PSScriptRoot/SaveCycle.ps1" -SaveId $SaveId -ProgressionCycle -ReadOnly:$ReadOnly -CancelFile $CancelFile
    } elseif ($ReadOnly) {
        if ($Drive -or $Choice -ne "Meeting") {throw "ReadOnly cannot select a choice"}
        & "$PSScriptRoot/SaveCycle.ps1" -SaveId $SaveId -ReadOnly
    } elseif ($Drive) {
        & "$PSScriptRoot/SaveCycle.ps1" -SaveId $SaveId -ReadOnly -Drive lab -WithSentry
    } else {
        & "$PSScriptRoot/SaveCycle.ps1" -SaveId $SaveId -CompanionTest -Choice $Choice -CancelFile $CancelFile
    }
} finally {
    if ((Get-Process Wrath -ErrorAction SilentlyContinue) -or (Test-Path "$root/artifacts/bridge/run.json")) {
        throw "Pending session. Restore Bridge before removing the test install. See $backup"
    }
    if ((Get-Item -LiteralPath $dest).Attributes -band [IO.FileAttributes]::ReparsePoint) {throw 'Unexpected link'}
    foreach ($item in Get-ChildItem -LiteralPath $dest -Force) {
        if ($item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {throw "Unexpected path $item"}
        if ($item.Name -match '^PathfinderTestCompanion\.dll\.\d+\.cache$') {continue}
        if ((Get-FileHash -LiteralPath $item.FullName).Hash -ne $known[$item.Name]) {throw "Preserved conflict $item"}
    }
    Move-Item -LiteralPath $dest -Destination "$backup/installed"
}

if ($DecorCycle) {
    & "$PSScriptRoot/SaveCycle.ps1" -SaveId $SaveId -DecorPhase removed -ReadOnly -CancelFile $CancelFile
}

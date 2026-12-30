$ErrorActionPreference='Stop'
. "$PSScriptRoot/Saves.ps1"
$test=Join-Path (Split-Path $PSScriptRoot) "artifacts/save-tests/$([guid]::NewGuid().ToString('N'))"
$library=Join-Path $test 'library'
New-Item -ItemType Directory $test | Out-Null
function New-ExampleSlot($File,$Amount,$KmType,$Dlc='None',$Preset='d673702583d8ca14db0cd2f30363b7d3') {
    $zip=[IO.Compression.ZipFile]::Open($File,'Create')
    try {
        $entries=@{
            'header.json'='{"Type":"Manual","Name":"Twin","GameId":"game","Area":"here","CompatibilityVersion":2,"m_DlcRewards":["extra"]}'
            'player.json'='{"PartyCharacters":["a"],"Money":'+$Amount+'}'
            'party.json'=$(if ($Amount -eq -1) {'{"m_Blueprint": "94c78aad3d124516bd300efd60b86fb2"}'} else {'{}'})
        }
        if ($KmType) {
            $entries['header.json']='{"Type":"'+$KmType+'","GameId":"game","Area":"fd1b6fa9f788ca24e86bd922a10da080","CompatibilityVersion":1,"CampaignDLC":"'+$Dlc+'"}'
            $entries['player.json']='{"StartPreset":"'+$Preset+'","m_Dialog":{"SelectedAnswers":[]},"m_UnlockableFlags":{"m_UnlockedFlags":[]},"Money":0,"m_MainCharacter":{"m_UniqueId":"hero"},"PartyCharacters":[{"m_UniqueId":"hero"}]}'
        }
        foreach ($key in $entries.Keys) {
            $w=[IO.StreamWriter]::new($zip.CreateEntry($key).Open())
            try {$w.Write($entries[$key])} finally {$w.Dispose()}
        }
    }finally {$zip.Dispose()}
}
function Assert-Rejected([scriptblock]$Operation,[string]$Reason) {
    try { & $Operation | Out-Null } catch { if ($_.Exception.Message -notmatch $Reason) {throw}; return }
    throw "Unexpected success: $Reason"
}
New-ExampleSlot "$test/token.zks" -1
Assert-Rejected {Assert-TokenDependency "$test/token.zks"} 'save_requires_PathfinderToken'
Remove-Item -LiteralPath "$test/token.zks"
$a="$test/a.zks"
New-ExampleSlot $a 10
. "$PSScriptRoot/KingmakerSaves.ps1"
$kmLibrary="$test/km-library"
Assert-Rejected {Import-KmSlot $a} 'wrong_game_or_campaign'
Assert-Rejected {Import-KmSlot $a -ReadOnly} 'wrong_game_or_campaign'
if (Test-Path $kmLibrary) {throw 'Foreign save reached Kingmaker library'}
'PASS WotR archive rejected before Kingmaker import'
New-ExampleSlot "$test/b.zks" 11
'incomplete'|Set-Content "$test/broken.zks"
$index=@(Get-SaveIndex $test)
if ($index.Count -ne 3 -or @($index|Where-Object duplicateName).Count -ne 2 -or
    $index[2].status -ne 'invalid' -or $index[0].id -eq $index[1].id) {throw 'Index mismatch'}
if ((Get-SlotInfo $a -AvailableDlc @()).dependencies -ne 'missing') {throw 'Missing DLC not detected'}
if ((Get-SlotInfo $a -AvailableDlc extra).dependencies -ne 'matched') {throw 'Present DLC not detected'}
if ((Get-SlotInfo $a).dependencies -ne 'unknown') {throw 'Unsupported inference'}
$copy=Import-TestCopy $a $index[0].id
$null=Import-TestCopy $a $copy.id
if (@(Get-SaveIndex $library).Count -ne 1) {throw 'Duplicate library entry'}
Assert-Rejected {Import-TestCopy "$test/b.zks" $copy.id} 'Rejected copy'
Assert-Rejected {Import-TestCopy "$test/broken.zks"} 'Rejected copy'
Assert-Rejected {Assert-LocalFolder '../relative'} 'Unknown path'
Assert-Rejected {New-IsolatedProfile '../other' empty $test} 'Invalid profile'
New-Item -ItemType Junction -Path "$test/link" -Target $library | Out-Null
Assert-Rejected {Assert-LocalFolder "$test/link"} 'Linked path'
if (@(Get-SaveIndex $library).Count -ne 1) {throw 'Partial file appeared in list'}
'PASS duplicate names, missing DLC, unknown DLC, deduplication, damaged and changed input, path and junction guards'

# A cancelled publish leaves only a staging file. A failed copy cannot
# replace the content-addressed object, even when the name is reused.
$partial=Join-Path $library 'cancelled.partial'
[IO.File]::Copy($a,$partial)
$stream=[IO.File]::Open($partial,'Open','ReadWrite','None')
try {
    $rejected=$false
    try {Import-TestCopy $partial | Out-Null} catch {$rejected=$true}
    if (!$rejected) {throw 'Expected a sharing violation'}
} finally {$stream.Dispose()}
if (@(Get-SaveIndex $library).Count -ne 1) {throw 'Cancelled publish visible'}
if ((Get-FileHash "$library/$($copy.id).zks").Hash -ne $copy.id) {throw 'Existing entry was modified'}
'PASS cancelled staging and denied copy'

# Rehearse recovery of a staged install in an independent tree.
if (!(Get-Process Wrath -ErrorAction SilentlyContinue)) {
    $before=$env:WOTR_PATH
    try {
        $env:WOTR_PATH="$test/game"
        $dest="$env:WOTR_PATH/Mods/PathfinderBridge"
        $key=[guid]::NewGuid().ToString('N')
        $work="$test/artifacts/bridge"
        New-Item -ItemType Directory "$test/checks","$work/$key",$dest | Out-Null
        Copy-Item "$PSScriptRoot/Bridge.ps1","$PSScriptRoot/Saves.ps1" "$test/checks"
        'untouched' | Set-Content "$env:WOTR_PATH/Mods/test.txt"
        Get-FileHash "$env:WOTR_PATH/Mods/test.txt" | Export-Csv "$work/$key/before.csv"
        'partial install'|Set-Content "$dest/Info.json"
        @{key=$key;process=0;hashes=@{'Info.json'=(Get-FileHash "$dest/Info.json").Hash}} |
            ConvertTo-Json |Set-Content "$work/run.json"
        & "$test/checks/Bridge.ps1" restore | Out-Null
        & "$test/checks/Bridge.ps1" restore | Out-Null
        if ((Test-Path $dest) -or !(Test-Path "$work/$key/installed/Info.json") -or
            (Get-Content "$env:WOTR_PATH/Mods/test.txt") -ne 'untouched') {throw 'Recovery mismatch'}
        'PASS recovery and idempotent restore'
    } finally {$env:WOTR_PATH=$before}
}

# A conflicting object at the target must survive a failed publication.
$bId=(Get-FileHash "$test/b.zks").Hash
$occupied=Join-Path $library "$bId.zks"
'reserved by another writer'|Set-Content $occupied
Assert-Rejected { Import-TestCopy "$test/b.zks" $bId } 'Library conflict'
if ((Get-Content $occupied) -ne 'reserved by another writer') {throw 'Conflicting object overwritten'}
$bad=Get-SlotInfo $occupied
if ($bad.status -ne 'invalid') {throw 'Truncated copy accepted'}
'PASS publication conflict and rejected truncated archive'

# Preserve changed third-party data, archive only the newly created slot.
$kmSidecars="$test/sidecars"
$journal="$test/km-report"
New-Item -ItemType Directory $kmSidecars,$journal | Out-Null
$xml="$kmSidecars/Manual_2_PFKITRESULT.xml"
'{"state":"saved","output":"Manual_2_PFKITRESULT.zks"}' | Set-Content "$journal/events.jsonl"
'new' | Set-Content $xml
Get-FileHash $xml | Select-Object Path,Hash,@{n='SideIndicator';e={'=>'}} | Export-Csv "$journal/delta.csv"
'changed' | Set-Content $xml
Assert-Rejected {Move-KmSidecar $journal} 'Preserved conflict'
if ((Get-Content $xml) -ne 'changed') {throw 'Changed sidecar overwritten'}
'new' | Set-Content $xml
Move-KmSidecar $journal
Move-KmSidecar $journal
if ((Test-Path $xml) -or !(Test-Path "$journal/Manual_2_PFKITRESULT.xml")) {throw 'Sidecar not archived'}
'PASS Kingmaker sidecar conflict and idempotent cleanup'

New-ExampleSlot "$test/late.zks" 0 Manual
New-ExampleSlot "$test/auto.zks" 0 Auto
Assert-Rejected {Import-KmSlot "$test/auto.zks" -ReadOnly} 'wrong_game_or_campaign'
Assert-Rejected {Import-KmSlot "$test/late.zks"} 'wrong_game_or_campaign'
$late=Import-KmSlot "$test/late.zks" -ReadOnly
$copy=Read-KmSlot "$kmLibrary/$($late.id).zks" -ReadOnly
if ($copy.id -ne $late.id -or $copy.hero -ne 'hero' -or $copy.party[0] -ne 'hero') {throw 'Late copy mismatch'}
'PASS Kingmaker late manual copy requires an explicit mode'
New-ExampleSlot "$test/wrong.zks" 0 Manual Varnhold
New-ExampleSlot "$test/varn.zks" 0 Manual Varnhold '3bdba70ca8ec2694aa8e613ac3e8c51d'
Assert-Rejected {Import-KmSlot "$test/wrong.zks" -Story -Campaign Varnhold} 'wrong_preset'
Assert-Rejected {Import-KmSlot "$test/varn.zks" -Story} 'wrong_game_or_campaign'
Assert-Rejected {Import-KmSlot "$test/varn.zks" -ReadOnly} 'wrong_game_or_campaign'
Assert-Rejected {Import-KmSlot "$test/late.zks" -Story -Campaign Varnhold} 'wrong_game_or_campaign'
Assert-Rejected {Import-KmSlot "$test/varn.zks" -Campaign Varnhold} 'invalid_km_mode'
Assert-Rejected {Import-KmSlot "$test/late.zks" -ReadOnly -Story} 'invalid_km_mode'
Assert-Rejected {Import-KmSlot "$test/auto.zks" -Story} 'wrong_game_or_campaign'
$varn=Import-KmSlot "$test/varn.zks" -Story -Campaign Varnhold
if ($varn.id -eq $late.id -or $varn.campaign -ne 'Varnhold' -or $varn.flags.Count) {throw 'Campaign mismatch'}
'PASS Kingmaker story mode, campaign and preset guards'

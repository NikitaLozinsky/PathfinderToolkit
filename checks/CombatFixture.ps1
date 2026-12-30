# One-time preparation, never part of ability.use. Native walk, then save to a different file.
param([Parameter(Mandatory)][ValidatePattern('^[A-F0-9]{64}$')][string]$SaveId,
    [string]$ExpectedGameVersion='2.7.0x')
$ErrorActionPreference='Stop'
. "$PSScriptRoot/StorySession.ps1"
$runId=[guid]::NewGuid().ToString('N')
$outDir="$(Split-Path $PSScriptRoot)/artifacts/combat/prepare-$runId"
Assert-LocalFolder $outDir
New-Item -ItemType Directory "$outDir/copies" -Force|Out-Null
# KitsunePortrait rewrites its cache on a normal save, even in an isolated Owlcat profile.
function Restore-CombatPortraitCache([string]$File,[string]$Folder,[string]$Campaign) {
    $backup="$Folder/portraits.before.xml"
    if (!(Test-Path -LiteralPath $backup)) {return}
    Assert-LocalFolder $File
    $original=(Get-FileHash -LiteralPath $backup).Hash
    $updated=(Get-FileHash -LiteralPath $File).Hash
    if ($original -ceq $updated) {return}
    if ((Get-Process Wrath -ErrorAction Ignore) -or (Test-Path -LiteralPath $journal)) {throw 'Unfinished session, portrait backup retained'}
    $after="$Folder/portraits.after.xml"
    Copy-Item -LiteralPath $File -Destination $after
    function Other-Entries([string]$Path) {
        $pattern='(?s)    <CharacterPortraitEntry>(?:(?!</CharacterPortraitEntry>).)*<SaveKey>manual_\d+_pfkitresult(?:_1)?\.zks</SaveKey>\s*<GameId>'+
            [regex]::Escape($Campaign)+'</GameId>\s*</CharacterPortraitEntry>\r?\n'
        [IO.File]::ReadAllText($Path) -creplace $pattern,''
    }
    if (!$Campaign -or (Other-Entries $after) -cne (Other-Entries $backup)) {
        throw "Other portrait settings changed. Preserved both versions in $Folder"
    }
    $temp="$File.$([guid]::NewGuid().ToString('N')).tmp"
    Copy-Item -LiteralPath $backup -Destination $temp
    if ((Get-FileHash -LiteralPath $temp).Hash -cne $original -or (Get-FileHash -LiteralPath $after).Hash -cne $updated -or
        (Get-FileHash -LiteralPath $File).Hash -cne $updated) {throw 'Concurrent portrait change'}
    [IO.File]::Move($temp,$File,$true)
    if ((Get-FileHash -LiteralPath $File).Hash -cne $original) {throw 'Portrait cache restore failed'}
    Write-Host 'KitsunePortrait test entries restored'
}

$settings=Join-Path $env:WOTR_PATH 'Mods/KitsunePortrait/Settings.xml'
if (Test-Path -LiteralPath $settings) {
    Assert-LocalFolder $settings
    Copy-Item -LiteralPath $settings -Destination "$outDir/portraits.before.xml"
    $campaign=(Get-SlotInfo "$library/$SaveId.zks" -WithPlayer).GameId
}
try {
$result=Invoke-StorySession 'midnight' $SaveId -Lab prepare -SaveResult -Body {
    if ($area.area -cne '8c78892604c58f443a8fa522ca99fcfc') {throw 'Expected Midnight fixture'}
    $selector=@{v=1;session=$run.key;actorGuid='2779754eecffd044fbd4842dba55312c';meta='Selective';
        targetGuid='a1b06220efb4f0545a870ce52fadd678';ability='2d81362af43aeac4387a3d4fced489c3'}|ConvertTo-Json -Compress
    $start=(Send-StoryCmd combat_state $selector).combat|ConvertFrom-Json
    if ($start.reason -cne 'movement_required' -or $start.inCombat -or !$start.target.identity.enemy) {throw 'Unexpected source'}
    $id=[guid]::NewGuid().ToString('N')
    $payload=@{session=$run.key;area=$area.area;actionId=$id;instance=$start.actor.identity.instance;
        x=156.52;y=45.004;z=-100.78;angle=0}|ConvertTo-Json -Compress
    $until=[datetime]::UtcNow.AddSeconds(60)
    do {
        $walk=(Send-StoryCmd control "2|lab|$InputSaveId|model_walk|$payload").control|ConvertFrom-Json
        if ($walk.status -ne 'running') {break}
        Start-Sleep -Milliseconds 300
    } while ([datetime]::UtcNow -lt $until)
    $finish=(Send-StoryCmd combat_state $selector).combat|ConvertFrom-Json
    if ($walk.status -ne 'ok' -or !$finish.ok -or $finish.inCombat -or
        $start.selected.resource.count -ne $finish.selected.resource.count -or
        $start.target.identity.instance -cne $finish.target.identity.instance -or
        $start.target.vitals.hp -ne $finish.target.vitals.hp) {
        throw "Walk $($walk.status), distance $($finish.distance), blocked $($finish.reason)"
    }
    @{walk=$walk;before=$start;after=$finish}
}
} finally {
    Restore-CombatPortraitCache $settings $outDir $campaign
}
$result|ConvertTo-Json -Depth 16|Set-Content "$outDir/result.json"
$copy=Import-TestCopy "$outDir/copies/$($result.outputFile)" $result.outputSaveId
"PASS $($result.key) native walk, saved $($copy.id)"

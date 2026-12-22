param(
    [Parameter(Mandatory)][ValidatePattern('^[A-F0-9]{64}$')][string]$SaveId,
    [string]$CancelFile,
    [string]$ExpectedGameVersion = '2.7.0x'
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/Saves.ps1"
. "$PSScriptRoot/StoryComparison.ps1"

$repo = Split-Path $PSScriptRoot
$bridge = Join-Path $PSScriptRoot 'Bridge.ps1'
$storyDll = Join-Path $repo 'src/Story/bin/Release/net8.0-windows/PathfinderStory.dll'
$cachePath = Join-Path $repo 'artifacts/story/guid-index.json'
$journal = Join-Path $repo 'artifacts/bridge/run.json'

if (Get-Process Wrath -ErrorAction SilentlyContinue) { throw 'Close Wrath.exe before running StoryRun' }
if (Test-Path $journal) { throw 'Pending artifacts/bridge/run.json found; restore first' }
Assert-LocalFolder $library
if ($SaveId -cnotmatch '^[A-F0-9]{64}\z') { throw 'Expected an uppercase SHA256 save ID' }
if (!(Test-Path (Join-Path $library "$SaveId.zks") -PathType Leaf)) { throw "Base save not found in artifacts/saves: $SaveId" }

# Native Arueshalae romance branch constants (verified in WOTR_BLUEPRINTS & WOTR_DECOMPILED)
$mainCampaign = 'fd2e11ebb8a14d6599450fc27f03486a'
$dialogGuid = 'a718e45e4ea8f8a45acde516d72b6584'         # Dialogue_Arueshalae_Main
$answersListGuid = '03ebad9587cbea0438d901a0f8df44f1'    # AnswersList_0003 (shared root answers hub)
$companionGuid = 'a352873d37ec6c54c9fa8f6da3a6b3e1'      # Arueshalae_Companion
$targetAnswer = '110f4150cd4aeba469b20663a386d581'       # Answer_0237 (visible iff romance active)
$keepAnswer = 'b4b37a1b45240cf4c9ac52eade66c35a'         # Answer_0240 (keep romance)
$breakAnswer = '7cdc65d66f8eea045a6021406739f10d'        # Answer_0241 (OnSelect: CompleteEtude ArueshalaeRomance)
$cueRomanceBranch = 'da57f021a3e1e34408f263d141cdb073'   # Cue_0238 (next event after Answer_0237)
$cueAfterBreak = '9442b0be109a52448a0555b41de6ba61'      # Cue_0243 (next node after Answer_0241)
$etudeRomance = 'd6a90c0f6536331498cafa1f3195d886'       # ArueshalaeRomance
$etudeRomanceActive = '6a3fdd0758fe78d4aa2c3b26d7614fbc' # ArueshalaeRomance_Active
$stateArg = "$etudeRomance,$etudeRomanceActive|$targetAnswer,$keepAnswer,$breakAnswer"

$runId = [guid]::NewGuid().ToString('N')
$outDir = Join-Path $repo "artifacts/story/live-$runId"
New-Item -ItemType Directory -Force $outDir | Out-Null
Write-Host "StoryRun $outDir"

$cloudBefore = Get-CloudEvidence

# === 0. Preflight recipe checks (05.2.3): valid, incompatible game version, tampered base hash ===
$recipe = [ordered]@{
    schemaVersion = 1
    id = 'arueshalae-break-romance'
    gameVersion = $ExpectedGameVersion
    campaign = $mainCampaign
    baseSave = @{ saveId = $SaveId; file = "$SaveId.zks" }
    targetAnswer = $targetAnswer
    expectedAvailable = $false
    preconditions = @(
        @{ kind = 'etude_status'; sourceType = 'EtudeStatus'; not = $false; targetGuid = $etudeRomance; etudeStates = @('Playing') }
        @{ kind = 'etude_status'; sourceType = 'EtudeStatus'; not = $false; targetGuid = $etudeRomanceActive; etudeStates = @('Playing') }
    )
    steps = @(
        @{ id = 'open_romance_branch'; kind = 'select_answer'; guid = $targetAnswer; dependsOn = @(); description = 'Select Answer_0237 in Dialogue_Arueshalae_Main' }
        @{ id = 'break_romance'; kind = 'select_answer'; guid = $breakAnswer; dependsOn = @('open_romance_branch'); description = 'Select Answer_0241 triggering OnSelect CompleteEtude(ArueshalaeRomance)' }
    )
    expectedChanges = @(
        @{ kind = 'etude_status'; guid = $etudeRomance; state = 'Completed' }
        @{ kind = 'etude_status'; guid = $etudeRomanceActive; state = 'Completed' }
        @{ kind = 'answer_selected'; guid = $breakAnswer; state = 'Selected' }
    )
}
$recipePath = Join-Path $outDir 'recipe-break.json'
$recipe | ConvertTo-Json -Depth 12 | Set-Content $recipePath

$preflightValid = (dotnet $storyDll validate $recipePath --cache $cachePath --saves $library --game-version $ExpectedGameVersion) | ConvertFrom-Json -Depth 12
if ($LASTEXITCODE -ne 0 -or !$preflightValid.valid -or !$preflightValid.baseCopyUnchanged) {
    throw "Preflight valid recipe failed: $($preflightValid | ConvertTo-Json -Depth 6)"
}
$preflightBadVerRaw = dotnet $storyDll validate $recipePath --cache $cachePath --saves $library --game-version '2.6.0-incompatible'
if ($LASTEXITCODE -ne 1) { throw 'Incompatible game version was not rejected before write' }
$preflightBadVer = $preflightBadVerRaw | ConvertFrom-Json -Depth 12
if (!($preflightBadVer.issues | Where-Object { $_.code -eq 'game_version_mismatch' })) { throw 'Missing game_version_mismatch issue' }

$badHashRecipe = $recipe | ConvertTo-Json -Depth 12 | ConvertFrom-Json -AsHashtable
$badHashRecipe.baseSave = @{ saveId = ('F' * 64); file = "$SaveId.zks" }
$badHashPath = Join-Path $outDir 'recipe-bad-hash.json'
$badHashRecipe | ConvertTo-Json -Depth 12 | Set-Content $badHashPath
$preflightBadHashRaw = dotnet $storyDll validate $badHashPath --cache $cachePath --saves $library --game-version $ExpectedGameVersion
if ($LASTEXITCODE -ne 1) { throw 'Mismatched base hash was not rejected before write' }
$preflightBadHash = $preflightBadHashRaw | ConvertFrom-Json -Depth 12
if (!($preflightBadHash.issues | Where-Object { $_.code -eq 'base_save_hash_mismatch' })) { throw 'Missing base_save_hash_mismatch issue' }
Write-Host 'PASS preflight (valid, incompatible version rejected, base hash mismatch rejected)'

function Send-StoryCmd([string]$Action, [string]$Arg = '') {
    if ($CancelFile -and !$startedWrite -and (Test-Path -LiteralPath $CancelFile)) {throw 'CANCELLED'}
    $raw = if ($Arg) { & $bridge $Action -Arg $Arg } else { & $bridge $Action }
    $r = $raw | ConvertFrom-Json -Depth 12
    if (!$r.state) { throw "Missing reply for $Action" }
    Write-Host "  $Action $($r.pid) $($r.state) $($r.reason) frame=$($r.frame)"
    $r
}
function Wait-StoryState([string]$Target) {
    $until = [datetime]::UtcNow.AddMinutes(6)
    $dismissed = $false
    while ([datetime]::UtcNow -lt $until) {
        $r = Send-StoryCmd status
        if ($r.state -eq $Target -and $r.isolated) { return $r }
        if ($r.state -eq 'blocked' -and $r.reason -eq 'umm' -and !$dismissed -and $Target -eq 'menu_ready') {
            $null = Send-StoryCmd dismiss
            $dismissed = $true
        } elseif ($r.state -notin 'loading','connecting','timeout','saving','busy') {
            throw "Expected $Target, got $($r.state) $($r.reason)"
        }
        Start-Sleep -Seconds 3
    }
    throw "Timeout waiting for $Target"
}
function Compare-QuestMaps($MapA, $MapB) {
    $diffs = @()
    $keys = @($MapA.PSObject.Properties.Name) + @($MapB.PSObject.Properties.Name) | Sort-Object -Unique
    foreach ($k in $keys) {
        $va = $MapA.$k
        $vb = $MapB.$k
        if ($va -cne $vb) { $diffs += "$($k): '$va' -> '$vb'" }
    }
    $diffs
}

function Invoke-StorySession([string]$Label, [string]$InputSaveId, [scriptblock]$Body, [switch]$SaveResult) {
    Write-Host "=== Session [$Label] input=$InputSaveId ==="
    $baseInfo = Get-SlotInfo (Join-Path $library "$InputSaveId.zks") -WithPlayer
    if ($baseInfo.status -ne 'indexed' -or $baseInfo.id -cne $InputSaveId -or
        $baseInfo.Type -ne 'Manual' -or $baseInfo.CompatibilityVersion -ne 2) { throw "Invalid base save $InputSaveId" }
    if ($CancelFile -and (Test-Path -LiteralPath $CancelFile)) {throw 'CANCELLED'}
    & $bridge start -SaveId $InputSaveId -Story | Out-Host
    $run = Get-Content $journal -Raw | ConvertFrom-Json
    $profile = Join-Path $profileRoot $run.key
    $startedWrite = $false
    $result = [ordered]@{ label = $Label; key = $run.key; pid = $run.process; input = $InputSaveId }
    try {
        $menu = Wait-StoryState menu_ready
        if ($menu.game -cne $ExpectedGameVersion) {
            throw "Game version mismatch at runtime: expected $ExpectedGameVersion got $($menu.game)"
        }
        $result.gameVersion = $menu.game
        $loadReply = Send-StoryCmd load
        if ($loadReply.state -ne 'loading') { throw "Load refused: $($loadReply.reason)" }
        $area = Wait-StoryState area_ready
        if ($area.heroId -cne $baseInfo.heroId -or $area.area -cne $baseInfo.Area -or $area.money -ne $baseInfo.Money -or
            $area.gameId -cne $baseInfo.GameId -or ($area.party -join ',') -cne ($baseInfo.party -join ',')) {
            throw 'Loaded player state mismatch'
        }
        $result.observations = & $Body
        if ($SaveResult) {
            $startedWrite = $true
            $sv = Send-StoryCmd save
            if ($sv.state -eq 'blocked') { $startedWrite = $false; throw "Save refused: $($sv.reason)" }
            $saved = Wait-StoryState saved
            $startedWrite = $false
            if ($saved.output -cnotmatch '^Manual_\d+_PFKITRESULT(?:_1)?\.zks$') { throw "Unexpected save output $($saved.output)" }
            if ((Get-FileHash "$profile/Manual_1_PFKIT.zks").Hash -cne $InputSaveId) { throw 'Source copy mutated' }
            $imported = Import-TestCopy (Join-Path $profile $saved.output)
            if ($imported.money -ne $baseInfo.Money) { throw "Unexpected money change in story mode: $($imported.money) vs $($baseInfo.Money)" }
            $result.outputSaveId = $imported.id
            $result.outputFile = $imported.file
            Write-Host "  Saved $Label -> $($imported.id)"
        }
        return [pscustomobject]$result
    } finally {
        if ($startedWrite) {
            $end = [datetime]::UtcNow.AddMinutes(6)
            do {
                $final = Send-StoryCmd status
                if ($final.state -in 'saved','failed','offline','area_ready') { break }
                if ([datetime]::UtcNow -gt $end) { throw 'Write state unknown' }
                Start-Sleep -Seconds 2
            } while ($true)
        }
        & $bridge stop | Out-Host
        & $bridge restore | Where-Object { $_ -is [string] } | Out-Host
    }
}

# === 1. Positive copy creation (keep romance: Answer_0237 -> Answer_0240) ===
$sPosCreate = Invoke-StorySession 'positive_create' $SaveId -SaveResult {
    $null = Send-StoryCmd dialog_open "$dialogGuid|$companionGuid"
    Start-Sleep -Milliseconds 1500
    $before = Send-StoryCmd dialog_state $stateArg
    if (!$before.dialogActive -or $before.dialogGuid -cne $dialogGuid -or $targetAnswer -notin $before.answers) {
        throw "Positive before check failed: active=$($before.dialogActive) answers=$($before.answers -join ',')"
    }
    if ($before.etudeStates.$etudeRomance -ne 'Playing' -or $before.etudeStates.$etudeRomanceActive -ne 'Playing') {
        throw 'Expected active romance before choice'
    }
    $null = Send-StoryCmd dialog_select $targetAnswer
    Start-Sleep -Milliseconds 1500
    $mid = Send-StoryCmd dialog_state $stateArg
    if ($mid.cueGuid -cne $cueRomanceBranch -or $keepAnswer -notin $mid.answers -or $breakAnswer -notin $mid.answers) {
        throw "Expected Cue_0238 with keep/break answers, got cue=$($mid.cueGuid)"
    }
    $null = Send-StoryCmd dialog_select $keepAnswer
    Start-Sleep -Milliseconds 1500
    $after = Send-StoryCmd dialog_state $stateArg
    if ($after.etudeStates.$etudeRomance -ne 'Playing' -or $after.etudeStates.$etudeRomanceActive -ne 'Playing' -or $targetAnswer -notin $after.answers) {
        throw 'Keep romance route unexpectedly changed romance state'
    }
    $null = Send-StoryCmd dialog_close
    Start-Sleep -Milliseconds 1500
    [ordered]@{ rootCue = $before.cueGuid; before = $before; mid = $mid; after = $after; syntheticChanges = @() }
}
$posSaveId = $sPosCreate.outputSaveId
$rootCue = $sPosCreate.observations.rootCue
$comparison = @{ StoryDll = $storyDll; Library = $library }
$null = Compare-StoryCopies @comparison -FirstId $SaveId -SecondId $posSaveId -Mode baseline -Report "$outDir/base-vs-pos-compare.json"

# === 2. Negative copy #1 creation (05.2.1: SelectAnswer + OnSelect CompleteEtude + unavailable answer rejection) ===
function Run-BreakRomanceBody {
    $null = Send-StoryCmd dialog_open "$dialogGuid|$companionGuid"
    Start-Sleep -Milliseconds 1500
    $before = Send-StoryCmd dialog_state $stateArg
    if (!$before.dialogActive -or $targetAnswer -notin $before.answers -or $breakAnswer -in $before.selectedHistory) {
        throw 'Negative before check failed'
    }
    if ($before.etudeStates.$etudeRomance -ne 'Playing' -or $before.etudeStates.$etudeRomanceActive -ne 'Playing') {
        throw 'Expected active romance before break'
    }
    $null = Send-StoryCmd dialog_select $targetAnswer
    Start-Sleep -Milliseconds 1500
    $mid = Send-StoryCmd dialog_state $stateArg
    if ($mid.cueGuid -cne $cueRomanceBranch -or $breakAnswer -notin $mid.answers) {
        throw 'Expected Cue_0238 with Answer_0241'
    }
    $null = Send-StoryCmd dialog_select $breakAnswer
    Start-Sleep -Milliseconds 2000
    $after = Send-StoryCmd dialog_state $stateArg
    if ($after.cueGuid -cne $cueAfterBreak) { throw "Expected Cue_0243 after Answer_0241, got $($after.cueGuid)" }
    if ($breakAnswer -notin $after.selectedHistory) { throw 'Answer_0241 missing from SelectedAnswers after SelectAnswer' }
    if ($after.etudeStates.$etudeRomance -ne 'Completed' -or $after.etudeStates.$etudeRomanceActive -ne 'Completed') {
        throw "OnSelect CompleteEtude effect missing: rom=$($after.etudeStates.$etudeRomance) active=$($after.etudeStates.$etudeRomanceActive)"
    }
    if ($targetAnswer -in $after.answers) { throw 'Answer_0237 still visible after breaking romance' }
    # Verify unavailable answer is rejected by controller guard
    $rejected = Send-StoryCmd dialog_select $targetAnswer
    if ($rejected.state -ne 'blocked' -or $rejected.reason -ne 'answer_unavailable') {
        throw "Unavailable answer was not rejected: $($rejected.state) $($rejected.reason)"
    }
    $null = Send-StoryCmd dialog_close
    Start-Sleep -Milliseconds 1500
    [ordered]@{ rootCue = $before.cueGuid; before = $before; mid = $mid; after = $after; rejectedUnavailable = @{ state = $rejected.state; reason = $rejected.reason }; syntheticChanges = @() }
}

$sNegCreate1 = Invoke-StorySession 'negative_create_1' $SaveId -SaveResult { Run-BreakRomanceBody }
$negSaveId1 = $sNegCreate1.outputSaveId
$posNegCmp = Compare-StoryCopies @comparison -FirstId $posSaveId -SecondId $negSaveId1 -Mode branches -Report "$outDir/pos-vs-neg-compare.json"

# === 3. Cold reload verification of positive copy (05.2.2) ===
$sPosVerify = Invoke-StorySession 'positive_cold_verify' $posSaveId {
    $null = Send-StoryCmd dialog_open "$dialogGuid|$companionGuid"
    Start-Sleep -Milliseconds 1500
    $open = Send-StoryCmd dialog_state $stateArg
    if (!$open.dialogActive -or $open.dialogGuid -cne $dialogGuid -or $answersListGuid -notin $open.answerLists -or $targetAnswer -notin $open.answers) {
        throw "Positive cold verify failed: cue=$($open.cueGuid) answerLists=$($open.answerLists -join ',') hasTarget=$($targetAnswer -in $open.answers)"
    }
    if ($open.etudeStates.$etudeRomance -ne 'Playing' -or $open.etudeStates.$etudeRomanceActive -ne 'Playing') {
        throw 'Positive cold reload lost active romance state'
    }
    # Verify next event opens cleanly from positive copy
    $null = Send-StoryCmd dialog_select $targetAnswer
    Start-Sleep -Milliseconds 1500
    $nextEvt = Send-StoryCmd dialog_state $stateArg
    if ($nextEvt.cueGuid -cne $cueRomanceBranch -or $breakAnswer -notin $nextEvt.answers) {
        throw "Positive next event check failed: cue=$($nextEvt.cueGuid)"
    }
    $null = Send-StoryCmd dialog_close
    Start-Sleep -Milliseconds 1200
    [ordered]@{ open = $open; nextEvent = $nextEvt }
}

# === 4. Cold reload verification of negative copy (05.2.2) ===
$sNegVerify = Invoke-StorySession 'negative_cold_verify' $negSaveId1 {
    $null = Send-StoryCmd dialog_open "$dialogGuid|$companionGuid"
    Start-Sleep -Milliseconds 1500
    $open = Send-StoryCmd dialog_state $stateArg
    if (!$open.dialogActive -or $open.dialogGuid -cne $dialogGuid -or $answersListGuid -notin $open.answerLists -or $open.answers.Count -lt 1) {
        throw "Negative dialog invalid (must stay open at same AnswersList hub): active=$($open.dialogActive) cue=$($open.cueGuid) answerLists=$($open.answerLists -join ',') answers=$($open.answers.Count)"
    }
    if ($targetAnswer -in $open.answers) { throw 'Target answer unexpectedly visible in negative copy' }
    if ($open.etudeStates.$etudeRomance -ne 'Completed' -or $open.etudeStates.$etudeRomanceActive -ne 'Completed') {
        throw 'Negative cold reload did not persist Completed romance etudes'
    }
    $rejected = Send-StoryCmd dialog_select $targetAnswer
    if ($rejected.state -ne 'blocked' -or $rejected.reason -ne 'answer_unavailable') {
        throw 'Negative cold reload did not reject hidden target answer'
    }
    $null = Send-StoryCmd dialog_close
    Start-Sleep -Milliseconds 1200
    [ordered]@{ open = $open; rejectedUnavailable = @{ state = $rejected.state; reason = $rejected.reason } }
}

$expectedNegAnswers = @($sPosVerify.observations.open.answers | Where-Object { $_ -cne $targetAnswer })
$actualNegAnswers = @($sNegVerify.observations.open.answers)
if (($expectedNegAnswers -join ',') -cne ($actualNegAnswers -join ',')) {
    throw "Negative copy answer set mismatch at shared hub AnswersList_0003: expected=[$($expectedNegAnswers -join ',')] actual=[$($actualNegAnswers -join ',')]"
}

if (!$sPosVerify.observations.open.questStates -or !$sNegVerify.observations.open.questStates) {
    throw 'Missing runtime quest observations'
}
$questDiffsPosNeg = @(Compare-QuestMaps $sPosVerify.observations.open.questStates $sNegVerify.observations.open.questStates)
if ($questDiffsPosNeg.Count -gt 0) {
    throw "Unexpected neighboring quest differences between positive and negative saves: $($questDiffsPosNeg -join '; ')"
}

# === 5. Repeatability of negative recipe on independent base copy (05.2.3) ===
$sNegCreate2 = Invoke-StorySession 'negative_create_2_repeat' $SaveId -SaveResult { Run-BreakRomanceBody }
$negSaveId2 = $sNegCreate2.outputSaveId

$cmp = Compare-StoryCopies @comparison -FirstId $negSaveId1 -SecondId $negSaveId2 -Mode repeat -Report "$outDir/repeat-compare.json"

$cloudAfter = Get-CloudEvidence
if ($cloudBefore.Hash -cne $cloudAfter.Hash -or $cloudBefore.Change -ne $cloudAfter.Change -or $cloudBefore.Count -ne $cloudAfter.Count) {
    throw 'Steam Cloud manifest changed during StoryRun'
}

$finalReport = [ordered]@{
    runId = $runId
    status = 'passed'
    baseSaveId = $SaveId
    gameVersion = $ExpectedGameVersion
    dialogGuid = $dialogGuid
    answersListGuid = $answersListGuid
    companionGuid = $companionGuid
    rootCueGuid = $rootCue
    positiveColdCueGuid = $sPosVerify.observations.open.cueGuid
    negativeColdCueGuid = $sNegVerify.observations.open.cueGuid
    positiveColdAnswerLists = $sPosVerify.observations.open.answerLists
    negativeColdAnswerLists = $sNegVerify.observations.open.answerLists
    targetAnswerGuid = $targetAnswer
    positiveSaveId = $posSaveId
    negativeSaveId1 = $negSaveId1
    negativeSaveId2 = $negSaveId2
    syntheticChanges = @()
    preflight = [ordered]@{
        valid = $preflightValid.valid
        badVersionCode = ($preflightBadVer.issues | Select-Object -First 1).code
        badHashCode = ($preflightBadHash.issues | Select-Object -First 1).code
    }
    neighboringQuestDiffs = $questDiffsPosNeg
    positiveColdAnswers = $sPosVerify.observations.open.answers
    negativeColdAnswers = $sNegVerify.observations.open.answers
    posVsNegDiffs = $posNegCmp.diffs
    repeatComparison = $cmp
    sessions = @(
        @{ label = $sPosCreate.label; key = $sPosCreate.key; pid = $sPosCreate.pid; output = $posSaveId }
        @{ label = $sNegCreate1.label; key = $sNegCreate1.key; pid = $sNegCreate1.pid; output = $negSaveId1 }
        @{ label = $sPosVerify.label; key = $sPosVerify.key; pid = $sPosVerify.pid }
        @{ label = $sNegVerify.label; key = $sNegVerify.key; pid = $sNegVerify.pid }
        @{ label = $sNegCreate2.label; key = $sNegCreate2.key; pid = $sNegCreate2.pid; output = $negSaveId2 }
    )
    cloudBefore = $cloudBefore
    cloudAfter = $cloudAfter
}
$reportPath = Join-Path $outDir 'report.json'
$finalReport | ConvertTo-Json -Depth 12 | Set-Content $reportPath
Write-Host "PASS STORY LIVE ACCEPTANCE 05.2.1-05.2.3 report=$reportPath"
$reportPath

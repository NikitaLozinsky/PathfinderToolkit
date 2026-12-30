param(
    [Parameter(Mandatory)][ValidatePattern('^[A-F0-9]{64}$')][string]$SaveId,
    [string]$CancelFile,
    [string]$ExpectedGameVersion = '2.7.0x'
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/StorySession.ps1"
. "$PSScriptRoot/StoryComparison.ps1"

$repo = Split-Path $PSScriptRoot
$storyDll = Join-Path $repo 'src/Story/bin/Release/net8.0-windows/PathfinderStory.dll'
$cachePath = Join-Path $repo 'artifacts/story/guid-index.json'

if (Get-Process Wrath -ErrorAction SilentlyContinue) { throw 'Close Wrath.exe before running StoryRun' }
if (Test-Path $journal) { throw 'Pending artifacts/bridge/run.json found; restore first' }
Assert-LocalFolder $library
if ($SaveId -cnotmatch '^[A-F0-9]{64}\z') { throw 'Expected an uppercase SHA256 save ID' }
if (!(Test-Path (Join-Path $library "$SaveId.zks") -PathType Leaf)) { throw "Base save not found in artifacts/saves: $SaveId" }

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
    if ($nextEvt.cueGuid -cne $cueRomanceBranch -or $keepAnswer -notin $nextEvt.answers -or $breakAnswer -notin $nextEvt.answers) {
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

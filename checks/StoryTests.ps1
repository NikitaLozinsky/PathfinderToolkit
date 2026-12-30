$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot
$storyDll = Join-Path $repo 'src/Story/bin/Release/net8.0-windows/PathfinderStory.dll'
if (!(Test-Path -LiteralPath $storyDll -PathType Leaf)) {
    dotnet build "$repo/PathfinderToolkit.slnx" -c Release --nologo | Out-Host
    if ($LASTEXITCODE) { throw 'Release build failed' }
}

# 0. Built-in unit self-test (cycles, unknown marking, contradictions)
dotnet $storyDll test | Out-Host
if ($LASTEXITCODE) { throw 'Story self-test failed' }

$test = Join-Path $repo "artifacts/story-tests/$([guid]::NewGuid().ToString('N'))"
$cachePath = Join-Path $test 'guid-index.json'
New-Item -ItemType Directory "$test/saves","$test/empty-only-bad","$test/recipes" | Out-Null

# 1. 05.1.1 — Trace real companion scene Arueshalae / Answer_0218 in WOTR_BLUEPRINTS
$answerGuid = '668da1b9a4aa62d40841b44ddc78c8fc'
$mainCampaign = 'fd2e11ebb8a14d6599450fc27f03486a'
$dlc1Campaign = 'd79943b9b59b446ea5bfc14fa4005b26'
$etudeAeon = '3a040afde22f4b742a2f607354ab17e7'
$questQ3 = 'a836a86056d777b418cf421aebbc6030'
$objQ3 = '1a32315f0f94f6a4588c2705f9782fee'
$ans293 = 'af13fd266b4060b4ca7ddacc4559f9e6'
$ans100 = 'bb3fd5290709c814182da326b29aa5c2'
$flagBarks = '9dac70e5ac8de9f4f923d5ac73fb5ca7'
$etudeJailBark = 'd2718d286d0ee1e43835ef7abe66823f'
$etudeNexusBark = 'd731152b6ea020d4cbddfe70ce2261f5'
$etudeConflict1 = 'fb85f6b621d246b08a79765efe246d3e'
$etudeConflict2 = '7076d6e6f8e984749829211b04119a80'

$traceOut = "$test/trace-arueshalae-0218.json"
$null = dotnet $storyDll trace $answerGuid --cache $cachePath --out $traceOut
if ($LASTEXITCODE) { throw 'trace Arueshalae Answer_0218 failed' }
$trace = Get-Content $traceOut -Raw | ConvertFrom-Json -Depth 16

if ($trace.dialogName -ne 'Dialogue_Arueshalae_Main' -or $trace.ancestry.Count -ne 4) {
    throw "Unexpected ancestry count=$($trace.ancestry.Count) dialog=$($trace.dialogName)"
}
if ($trace.cyclesDetected.Count -ne 0) {
    throw "DAG shared root should not be reported as cycle: $($trace.cyclesDetected -join ', ')"
}
if ($trace.requiredConditions.Count -ne 4 -or $trace.alternativeGroups.Count -ne 1 -or
    $trace.unknownConditions.Count -lt 3 -or $trace.locationTriggers.Count -lt 3) {
    throw "Incomplete branch map counts: req=$($trace.requiredConditions.Count) alt=$($trace.alternativeGroups.Count) unk=$($trace.unknownConditions.Count) trig=$($trace.locationTriggers.Count)"
}
if (!$trace.availableExample.answerAvailable -or $trace.blockedExample.answerAvailable) {
    throw 'Contrast example states invalid'
}
'PASS 05.1.1 real branch trace (Arueshalae Answer_0218, ancestry, negations, Or-group, etudes, locations, unknown conditions, no false DAG cycle)'

# Helper to build synthetic .zks saves matching real player.json schema
function New-StorySave(
    [string]$Path,
    [string]$Name,
    [string]$Campaign,
    [string]$GameTime,
    [int]$Chapter,
    [hashtable]$Etudes = @{},
    [string[]]$ActiveEtudes = @(),
    [hashtable]$Quests = @{},
    [hashtable]$Flags = @{},
    [string[]]$SelectedAnswers = @(),
    [string]$SaveType = 'Manual',
    [string]$ObjectiveState
) {
    $etudeData = @($Etudes.GetEnumerator() | ForEach-Object { @{ Key = $_.Key; Value = $_.Value } })
    $etudeFacts = @($ActiveEtudes | ForEach-Object { @{ Blueprint = $_; IsActive = $true; CompletionInProgress = $false; IsCompleted = $false } })
    $questFacts = @($Quests.GetEnumerator() | ForEach-Object { @{ '$type' = 'Kingmaker.AreaLogic.QuestSystem.Quest, Assembly-CSharp'; Blueprint = $_.Key; m_State = $_.Value; PersistentObjectives = @() } })
    $flagList = @($Flags.GetEnumerator() | ForEach-Object { @{ Key = $_.Key; Value = $_.Value } })
    if ($ObjectiveState) {
        $questFacts[0].PersistentObjectives = @(@{ Blueprint = ('a' * 32); m_State = $ObjectiveState })
    }

    $header = @{
        Name = $Name; Type = $SaveType; GameId = 'story-test'; Area = '8217b05e37078414981d994151f0ffb1'
        Campaign = $Campaign; GameSaveTime = $GameTime; CompatibilityVersion = 2
    } | ConvertTo-Json -Compress
    $player = @{
        Chapter = $Chapter
        CurrentArea = '8217b05e37078414981d994151f0ffb1'
        VisitedAreas = @('8217b05e37078414981d994151f0ffb1')
        EtudesSystem = @{ m_EtudesData = $etudeData; Facts = @{ m_Facts = $etudeFacts } }
        m_UnlockableFlags = @{ m_UnlockedFlags = $flagList }
        m_QuestBook = @{ Facts = @{ m_Facts = $questFacts } }
        m_Dialog = @{ SelectedAnswers = $SelectedAnswers; ShownDialogs = @(); ShownCues = @() }
    } | ConvertTo-Json -Depth 10 -Compress

    $zip = [IO.Compression.ZipFile]::Open($Path, 'Create')
    try {
        foreach ($pair in @(@('header.json', $header), @('player.json', $player), @('party.json', '{}'))) {
            $e = $zip.CreateEntry($pair[0])
            $w = [IO.StreamWriter]::new($e.Open())
            try { $w.Write($pair[1]) } finally { $w.Dispose() }
        }
    } finally { $zip.Dispose() }
}

# 2. 05.1.2 — Nearest save ranking before fork (exact > partial, late past-fork excluded, wrong campaign excluded, unknown not counted as match, no-base reason)
New-StorySave "$test/saves/01_exact.zks" 'Exact Match' $mainCampaign '40.00:00:00' 3 `
    -Etudes @{ $etudeAeon = 'Started' } -ActiveEtudes @($etudeAeon) `
    -Quests @{ $questQ3 = 'Started' } -SelectedAnswers @($ans293)
New-StorySave "$test/saves/02_partial.zks" 'Partial Match' $mainCampaign '60.00:00:00' 4 `
    -Etudes @{} -Quests @{ $questQ3 = 'Started' }
New-StorySave "$test/saves/03_late_past_fork.zks" 'Late Past Fork' $mainCampaign '200.00:00:00' 5 `
    -Etudes @{ $etudeAeon = 'Started' } -ActiveEtudes @($etudeAeon) `
    -Quests @{ $questQ3 = 'Completed' } -SelectedAnswers @($ans293)
New-StorySave "$test/saves/04_wrong_campaign.zks" 'DLC1 Campaign' $dlc1Campaign '50.00:00:00' 1 `
    -Etudes @{ $etudeAeon = 'Started' } -ActiveEtudes @($etudeAeon) -SelectedAnswers @($ans293)

$specObj = [ordered]@{
    schemaVersion = 1
    campaign = $mainCampaign
    targetAnswerGuid = $answerGuid
    requiredConditions = $trace.requiredConditions
    alternativeGroups = $trace.alternativeGroups
    unknownConditions = @()
    irreversiblePoints = @(
        @{ kind = 'quest_finished'; guid = $questQ3; reason = 'Arueshalae Q3 quest already completed/failed (irreversible fork passed)' }
    )
}
$specPath = "$test/target-spec.json"
$specObj | ConvertTo-Json -Depth 16 | Set-Content $specPath

$rankOut = "$test/rank-clean.json"
$null = dotnet $storyDll rank $specPath --saves "$test/saves" --out $rankOut
if ($LASTEXITCODE) { throw 'rank clean failed' }
$rank = Get-Content $rankOut -Raw | ConvertFrom-Json -Depth 12
if ($rank.status -ne 'ok' -or $rank.candidates.Count -ne 2 -or $rank.excluded.Count -ne 2) {
    throw "Unexpected rank counts: cand=$($rank.candidates.Count) excl=$($rank.excluded.Count)"
}
if ($rank.candidates[0].file -ne '01_exact.zks' -or $rank.candidates[0].mismatchCount -ne 0 -or !$rank.candidates[0].exactMatch) {
    throw 'Expected 01_exact.zks as top exact match'
}
if ($rank.candidates[1].file -ne '02_partial.zks' -or $rank.candidates[1].mismatchCount -ne 2) {
    throw "Expected 02_partial.zks second with 2 mismatches, got $($rank.candidates[1].mismatchCount)"
}
$exclCodes = @($rank.excluded | ForEach-Object { "$($_.file):$($_.reasonCode)" })
if ('03_late_past_fork.zks:past_irreversible_point' -notin $exclCodes -or
    '04_wrong_campaign.zks:campaign_mismatch' -notin $exclCodes) {
    throw "Unexpected exclusion reasons: $($exclCodes -join ', ')"
}

# Verify unknown conditions are never counted as exact match
$specUnkObj = [ordered]@{
    schemaVersion = 1
    campaign = $mainCampaign
    targetAnswerGuid = $answerGuid
    requiredConditions = $trace.requiredConditions
    alternativeGroups = $trace.alternativeGroups
    unknownConditions = $trace.unknownConditions
    irreversiblePoints = $specObj.irreversiblePoints
}
$specUnkPath = "$test/target-spec-unk.json"
$specUnkObj | ConvertTo-Json -Depth 16 | Set-Content $specUnkPath
$rankUnk = (dotnet $storyDll rank $specUnkPath --saves "$test/saves") | ConvertFrom-Json -Depth 12
if ($rankUnk.candidates[0].exactMatch -or $rankUnk.candidates[0].unknownCount -lt 3) {
    throw 'Unknown condition was mistakenly counted as exact match'
}

# Verify no-base-found returns explicit reason
Copy-Item "$test/saves/03_late_past_fork.zks","$test/saves/04_wrong_campaign.zks" "$test/empty-only-bad/"
$noBaseRaw = dotnet $storyDll rank $specPath --saves "$test/empty-only-bad"
if ($LASTEXITCODE -ne 1) { throw 'Expected exit code 1 when no valid base save exists' }
$noBase = $noBaseRaw | ConvertFrom-Json -Depth 12
if ($noBase.status -ne 'no_base_found' -or $noBase.reason -notmatch 'past_irreversible_point' -or $noBase.reason -notmatch 'campaign_mismatch') {
    throw "Missing explicit no-base reason: $($noBase.reason)"
}

# Verify rank against any real verified manual copy in artifacts/saves (read-only)
$realCopy = Get-ChildItem -LiteralPath "$repo/artifacts/saves" -File -Filter '*.zks' -ErrorAction SilentlyContinue |
    Where-Object { $_.BaseName -cmatch '^[A-F0-9]{64}$' } | Select-Object -First 1
if ($realCopy) {
    $realRank = (dotnet $storyDll rank $specUnkPath --saves "$repo/artifacts/saves") | ConvertFrom-Json -Depth 12
    $realCand = $realRank.candidates | Where-Object { $_.sha256 -eq $realCopy.BaseName } | Select-Object -First 1
    if (!$realCand -or $realCand.unknownCount -lt 3) {
        throw 'Real artifacts/saves ranking failed'
    }
}
'PASS 05.1.2 ranking (exact > partial, late past-fork excluded, wrong campaign excluded, unknown not counted as match, explicit no-base reason, real save ranked)'

# 3. 05.1.3 — Validatable story recipe (valid + rejected variants with step IDs + base copy unchanged)
$baseCopyPath = "$test/saves/02_partial.zks"
$baseCopySha = (Get-FileHash -LiteralPath $baseCopyPath).Hash

$validRecipe = [ordered]@{
    schemaVersion = 1
    id = 'arueshalae-aeon-available'
    gameVersion = '2.7.0x'
    campaign = $mainCampaign
    baseSave = @{ saveId = $baseCopySha; file = '02_partial.zks' }
    targetAnswer = $answerGuid
    expectedAvailable = $true
    preconditions = @(
        @{ kind = 'quest_status'; sourceType = 'QuestStatus'; not = $true; targetGuid = $questQ3; questState = 'Completed' }
        @{ kind = 'flag_unlocked'; sourceType = 'FlagUnlocked'; not = $true; targetGuid = $flagBarks }
    )
    steps = @(
        @{ id = 'enable_aeon'; kind = 'start_etude'; guid = $etudeAeon; dependsOn = @(); description = 'Activate PlayerIsAeon etude' }
        @{ id = 'record_prev_answer'; kind = 'select_answer'; guid = $ans293; dependsOn = @('enable_aeon'); description = 'Record prior Aeon dialog answer in history' }
    )
    expectedChanges = @(
        @{ kind = 'etude_status'; guid = $etudeAeon; state = 'Playing' }
        @{ kind = 'answer_selected'; guid = $ans293; state = 'Selected' }
    )
}
$validPath = "$test/recipes/valid.json"
$validRecipe | ConvertTo-Json -Depth 12 | Set-Content $validPath
$valRes = (dotnet $storyDll validate $validPath --cache $cachePath --saves "$test/saves") | ConvertFrom-Json -Depth 12
if ($LASTEXITCODE -ne 0 -or !$valRes.valid -or !$valRes.baseCopyUnchanged -or $valRes.baseSaveSha256After -cne $baseCopySha) {
    throw "Valid recipe rejected: $($valRes | ConvertTo-Json -Depth 8)"
}

function Assert-RejectedRecipe([string]$Name, $RecipeObj, [string]$ExpectedCode, [string]$ExpectedStep) {
    $p = "$test/recipes/$Name.json"
    $RecipeObj | ConvertTo-Json -Depth 12 | Set-Content $p
    $raw = dotnet $storyDll validate $p --cache $cachePath --saves "$test/saves"
    if ($LASTEXITCODE -ne 1) { throw "Expected recipe '$Name' to fail validation" }
    $r = $raw | ConvertFrom-Json -Depth 12
    $hit = $r.issues | Where-Object { $_.code -eq $ExpectedCode -and (!$ExpectedStep -or $_.stepId -eq $ExpectedStep) }
    if ($r.valid -or !$hit) {
        throw "Recipe '$Name' missing expected issue $ExpectedCode (step=$ExpectedStep): $($r.issues | ConvertTo-Json -Compress)"
    }
    if ((Get-FileHash -LiteralPath $baseCopyPath).Hash -cne $baseCopySha) {
        throw "Preflight validation mutated base copy during '$Name'"
    }
}

function Copy-Recipe($Obj) {
    $Obj | ConvertTo-Json -Depth 12 | ConvertFrom-Json -AsHashtable
}

$rLab = Copy-Recipe $validRecipe
$rLab.steps = @(@{id='mark';kind='mark_dialog_seen';guid='236c03b731a071d4da064274f04c1260'})
Assert-RejectedRecipe 'route-synthetic' $rLab 'lab_required' 'mark'
$rLab.mode = 'lab'
$rLab.steps[0].guid = $ans293
Assert-RejectedRecipe 'lab-not-dialog' $rLab 'not_a_dialog' 'mark'

# Rejected 1: Incompatible etudes sharing real m_ConflictingGroups (27d10af5650a01b4d803da81799cbc86)
$rConflictEtude = Copy-Recipe $validRecipe
$rConflictEtude.id = 'bad-conflicting-etudes'
$rConflictEtude.steps = @(
    @{ id = 'etude_1'; kind = 'start_etude'; guid = $etudeConflict1; dependsOn = @() }
    @{ id = 'etude_2'; kind = 'start_etude'; guid = $etudeConflict2; dependsOn = @('etude_1') }
)
Assert-RejectedRecipe 'conflicting-etudes' $rConflictEtude 'conflicting_etudes' 'etude_2'

# Rejected 2: Simultaneous objective success and failure
$rConflictObj = Copy-Recipe $validRecipe
$rConflictObj.id = 'bad-objective-outcome'
$rConflictObj.steps = @(
    @{ id = 'obj_win'; kind = 'complete_objective'; guid = $objQ3; dependsOn = @() }
    @{ id = 'obj_lose'; kind = 'fail_objective'; guid = $objQ3; dependsOn = @('obj_win') }
)
Assert-RejectedRecipe 'conflicting-objective' $rConflictObj 'conflicting_objective_outcome' 'obj_lose'

# Rejected 3: Unresolved GUID
$rBadGuid = Copy-Recipe $validRecipe
$rBadGuid.id = 'bad-guid'
$rBadGuid.steps = @(
    @{ id = 'ghost_step'; kind = 'start_etude'; guid = 'ffffffffffffffffffffffffffffffff'; dependsOn = @() }
)
Assert-RejectedRecipe 'unresolved-guid' $rBadGuid 'unresolved_guid' 'ghost_step'

# Rejected 4: Mandatory action dependency cycle
$rCycle = Copy-Recipe $validRecipe
$rCycle.id = 'bad-cycle'
$rCycle.steps = @(
    @{ id = 'step_a'; kind = 'start_etude'; guid = $etudeAeon; dependsOn = @('step_b') }
    @{ id = 'step_b'; kind = 'select_answer'; guid = $ans293; dependsOn = @('step_a') }
)
Assert-RejectedRecipe 'cycle' $rCycle 'dependency_cycle' ''

# Rejected 5: Order violation & tampered base hash
$rOrder = Copy-Recipe $validRecipe
$rOrder.id = 'bad-order'
$rOrder.steps = @(
    @{ id = 'second_first'; kind = 'select_answer'; guid = $ans293; dependsOn = @('first_second') }
    @{ id = 'first_second'; kind = 'start_etude'; guid = $etudeAeon; dependsOn = @() }
)
Assert-RejectedRecipe 'order' $rOrder 'order_violation' 'second_first'

$rHash = Copy-Recipe $validRecipe
$rHash.id = 'bad-hash'
$rHash.baseSave = @{ saveId = ('F' * 64); file = '02_partial.zks' }
Assert-RejectedRecipe 'hash-mismatch' $rHash 'base_save_hash_mismatch' ''

'PASS 05.1.3 recipe preflight (valid recipe, conflicting real etudes, conflicting objective outcome, unresolved GUID, action cycle, order violation, hash mismatch, copy unchanged)'

# 4. 05.2.3 — Offline game-version gate & significant-field save comparison
$verOkRaw = dotnet $storyDll validate $validPath --cache $cachePath --saves "$test/saves" --game-version '2.7.0x'
if ($LASTEXITCODE -ne 0) { throw "Matching game version unexpectedly rejected: $verOkRaw" }
$verBadRaw = dotnet $storyDll validate $validPath --cache $cachePath --saves "$test/saves" --game-version '2.6.0-old'
if ($LASTEXITCODE -ne 1) { throw 'Incompatible game version was not rejected before write' }
$verBad = $verBadRaw | ConvertFrom-Json -Depth 12
if ($verBad.valid -or !($verBad.issues | Where-Object { $_.code -eq 'game_version_mismatch' })) {
    throw "Missing game_version_mismatch issue: $($verBad | ConvertTo-Json -Compress)"
}
if ((Get-FileHash -LiteralPath $baseCopyPath).Hash -cne $baseCopySha) {
    throw 'Game version mismatch check mutated base copy'
}

New-StorySave "$test/saves/cmp_a.zks" 'Run A' $mainCampaign '40.00:00:00' 3 `
    -Etudes @{ $etudeAeon = 'Started' } -ActiveEtudes @($etudeAeon) `
    -Quests @{ $questQ3 = 'Started' } -Flags @{ $flagBarks = 1 } -SelectedAnswers @($ans293)
New-StorySave "$test/saves/cmp_b_same.zks" 'Run B Different Volatile Time' $mainCampaign '40.05:12:34' 3 `
    -Etudes @{ $etudeAeon = 'Started' } -ActiveEtudes @($etudeAeon) `
    -Quests @{ $questQ3 = 'Started' } -Flags @{ $flagBarks = 1 } -SelectedAnswers @($ans293)
New-StorySave "$test/saves/cmp_c_diff.zks" 'Run C Changed Story' $mainCampaign '40.05:12:34' 3 `
    -Etudes @{ $etudeAeon = 'Completed' } -ActiveEtudes @() `
    -Quests @{ $questQ3 = 'Started' } -Flags @{ $flagBarks = 0 } -SelectedAnswers @($ans293, $ans100)

$cmpEqOut = "$test/cmp-eq.json"
$cmpEq = (dotnet $storyDll compare "$test/saves/cmp_a.zks" "$test/saves/cmp_b_same.zks" --out $cmpEqOut) | ConvertFrom-Json -Depth 10
if ($LASTEXITCODE -ne 0 -or !$cmpEq.equal -or $cmpEq.diffs.Count -ne 0 -or $cmpEq.excludedVolatileFields.Count -lt 8) {
    throw "Equivalent saves with different volatile fields failed compare: $($cmpEq | ConvertTo-Json -Compress)"
}
$cmpDiffRaw = dotnet $storyDll compare "$test/saves/cmp_a.zks" "$test/saves/cmp_c_diff.zks"
if ($LASTEXITCODE -ne 1) { throw 'Differing saves unexpectedly returned exit 0' }
$cmpDiff = $cmpDiffRaw | ConvertFrom-Json -Depth 10
if ($cmpDiff.equal -or $cmpDiff.diffs.Count -lt 3) {
    throw "Differing saves did not report expected diffs: $($cmpDiff | ConvertTo-Json -Compress)"
}
'PASS 05.2.3 offline checks (game_version_mismatch rejection, volatile-field exclusion, significant-field save comparison)'

. "$PSScriptRoot/StoryComparison.ps1"
$copies = New-Item -ItemType Directory "$test/comparisons"
$ids = foreach ($state in 'Started','Completed') {
    $tmp = Join-Path $copies "$state.zks"
    New-StorySave $tmp 'Objective' $mainCampaign '1.00:00:00' 3 -Quests @{ $questQ3 = 'Started' } -ObjectiveState $state
    $id = (Get-FileHash $tmp).Hash
    Move-Item -LiteralPath $tmp -Destination "$copies/$id.zks"
    $id
}
$comparison = @{StoryDll=$storyDll; Library=$copies.FullName; FirstId=$ids[0]; Report="$test/quest-check.json"}
try {
    Compare-StoryCopies @comparison -SecondId $ids[1] -Mode branches
    throw 'Unexpected objective change accepted'
} catch { if ($_.Exception.Message -notlike 'Unexpected quest or objective change*Objective*') {throw} }
try {
    Compare-StoryCopies @comparison -SecondId $ids[0] -Mode branches
    throw 'Identical branches accepted'
} catch { if ($_.Exception.Message -ne 'The two story branches did not differ') {throw} }
$null = Compare-StoryCopies @comparison -SecondId $ids[0] -Mode repeat
'not an archive' | Set-Content "$copies/broken.zks"
$null = dotnet $storyDll compare "$copies/broken.zks" $baseCopyPath 2>$null
if ($LASTEXITCODE -ne 2) { throw 'Unreadable save mistaken for a valid difference' }
$null = dotnet $storyDll compare $baseCopyPath $baseCopyPath --out $baseCopyPath 2>$null
if ($LASTEXITCODE -ne 2 -or (Get-FileHash $baseCopyPath).Hash -cne $baseCopySha) { throw 'Unsafe report destination' }
New-StorySave "$copies/auto.zks" 'Auto' $mainCampaign '1.00:00:00' 3 -SaveType 'Auto'
$rankChecks = dotnet $storyDll rank $specPath --saves $copies.FullName | ConvertFrom-Json
if ('not_manual' -notin $rankChecks.excluded.reasonCode -or 'invalid_save' -notin $rankChecks.excluded.reasonCode) {
    throw 'Invalid story base accepted'
}
$badBase = Get-Content $validPath -Raw | ConvertFrom-Json -AsHashtable
$badBase.baseSave = @{file='auto.zks';saveId=(Get-FileHash "$copies/auto.zks").Hash}
Copy-Item "$copies/auto.zks" "$test/saves/"
Assert-RejectedRecipe 'auto' $badBase 'incompatible_base_save'
$badBase.baseSave = @{file='../02_partial.zks';saveId=$baseCopySha}
Assert-RejectedRecipe 'unsafe-path' $badBase 'invalid_base_file'
'PASS 05.3.1 objective changes, identical branches, broken archives, manual bases and input protection'

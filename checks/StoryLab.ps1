param(
    [Parameter(Mandatory)][ValidatePattern('^[A-F0-9]{64}$')][string]$SaveId,
    [Parameter(Mandatory)][ValidatePattern('^[a-f0-9]{32}$')][string]$Reference,
    [string]$CancelFile,
    [string]$ExpectedGameVersion='2.7.0x'
)
$ErrorActionPreference='Stop'
. "$PSScriptRoot/StorySession.ps1"

# A StoryRun control is a native branch on an unprepared save. Its cold check is the oracle.
$repo=Split-Path $PSScriptRoot
$storyDll=Join-Path $repo 'src/Story/bin/Release/net8.0-windows/PathfinderStory.dll'
$cache=Join-Path $repo 'artifacts/story/guid-index.json'
$referencePath=Join-Path $repo "artifacts/story/live-$Reference/report.json"
if ($Reference -cnotmatch '^[a-f0-9]{32}\z' -or $SaveId -cnotmatch '^[A-F0-9]{64}\z') {throw 'Invalid IDs'}
$ref=Get-Content -LiteralPath $referencePath -Raw | ConvertFrom-Json
$witness=@($ref.sessions | Where-Object label -eq positive_cold_verify)
if ($witness.Count -ne 1 -or $witness[0].key -cnotmatch '^[a-f0-9]{32}\z') {throw 'Missing cold session'}
$folder=Join-Path $repo "artifacts/bridge/$($witness[0].key)"
Assert-LocalFolder $folder
$session=Get-Content "$folder/run.json" -Raw|ConvertFrom-Json
$observed=@(Get-Content "$folder/events.jsonl"|ConvertFrom-Json|Where-Object {
    $_.command -eq 'dialog_state' -and $_.isolated -and $_.pid -eq $session.process -and
    $_.game -ceq $ExpectedGameVersion -and $_.dialogGuid -ceq $dialogGuid -and $_.cueGuid -ceq $cueRomanceBranch
})
if ($observed.Count -ne 1 -or $session.key -cne $witness[0].key -or $session.process -ne $witness[0].pid -or
    $session.drive -or $session.saveId -cne $ref.positiveSaveId) {throw 'Invalid control provenance'}
$branch=$observed[0]
if ($ref.status -cne 'passed' -or $ref.runId -cne $Reference -or $ref.gameVersion -cne $ExpectedGameVersion -or
    $ref.syntheticChanges.Count -or $ref.targetAnswerGuid -cne $targetAnswer -or $ref.dialogGuid -cne $dialogGuid -or
    $ref.positiveSaveId -cnotmatch '^[A-F0-9]{64}\z' -or $targetAnswer -notin $ref.positiveColdAnswers -or
    $targetAnswer -in $ref.negativeColdAnswers -or $keepAnswer -notin $branch.answers -or $breakAnswer -notin $branch.answers) {
    throw 'Need a matching StoryRun with a verified cold branch'
}
$runId=[guid]::NewGuid().ToString('N')
$outDir=Join-Path $repo "artifacts/story/lab-$runId"
Assert-LocalFolder $outDir
New-Item -ItemType Directory $outDir | Out-Null
Write-Host "StoryLab $outDir"
$trace=dotnet $storyDll trace $targetAnswer --cache $cache --out "$outDir/trace.json" | ConvertFrom-Json -Depth 64
$group=$trace.ancestry[0].showConditions[0]
$required=@($group.children | Where-Object {$_.kind -eq 'dialog_seen' -and !$_.not})
if ($LASTEXITCODE -or $trace.dialogGuid -cne $dialogGuid -or $group.operation -cne 'And' -or $required.Count -ne 1 -or
    $etudeRomanceActive -notin $group.children.targetGuid) {throw 'Branch requirements changed'}
$missing=$required[0].targetGuid

function Read-LabInput($dir,$hash) {
    Assert-LocalFolder $dir
    $file=Join-Path $dir "$hash.zks"
    $slot=Get-SlotInfo $file
    if ($slot.status -ne 'indexed' -or $slot.id -cne $hash -or $slot.Type -ne 'Manual' -or
        $slot.Campaign -cne $mainCampaign -or $slot.CompatibilityVersion -ne 2) {throw 'Wrong hash, save type or campaign'}
    $zip=[IO.Compression.ZipFile]::OpenRead($file)
    try {
        $p=Read-SlotJson $zip player.json 134217728
        if (!$p.m_Dialog.Contains('ShownDialogs')) {throw 'Missing dialog history'}
        [ordered]@{hash=$hash;campaign=$slot.Campaign;gameId=$slot.GameId;area=$slot.Area;chapter=$p.Chapter
            time=$slot.GameSaveTime;compatibility=$slot.CompatibilityVersion;seen=($missing -in $p.m_Dialog.ShownDialogs)}
    } finally {$zip.Dispose()}
}

$source=Read-LabInput $library $SaveId
$control=Read-LabInput $library $ref.positiveSaveId
if ($source.seen -or !$control.seen -or $source.gameId -cne $control.gameId) {throw 'Need a missing prerequisite and a control from the same playthrough'}
$recipe=[ordered]@{
    schemaVersion=1;id='arueshalae-missing-dialog';mode='lab';gameVersion=$ExpectedGameVersion;campaign=$mainCampaign
    baseSave=@{saveId=$SaveId;file="$SaveId.zks"};targetAnswer=$targetAnswer;expectedAvailable=$true
    preconditions=@(@{kind='dialog_seen';targetGuid=$missing;not=$true},@{kind='etude_status';targetGuid=$etudeRomanceActive;etudeStates=@('Playing')})
    steps=@(@{id='supply_history';kind='mark_dialog_seen';guid=$missing})
    expectedChanges=@(@{kind='dialog_seen';guid=$missing;state='Seen'})
}
$recipe | ConvertTo-Json -Depth 10 | Set-Content "$outDir/recipe.json"
$check=dotnet $storyDll validate "$outDir/recipe.json" --cache $cache --saves $library --game-version $ExpectedGameVersion | ConvertFrom-Json
if ($LASTEXITCODE -or !$check.valid -or !$check.baseCopyUnchanged -or $check.mode -cne 'lab') {throw "Invalid lab recipe $($check.issues.code)"}

function Open-LabDialog([bool]$available) {
    $r=Send-StoryCmd dialog_open "$dialogGuid|$companionGuid"
    if ($r.state -ne 'area_ready') {throw "Cannot open dialog $($r.reason)"}
    Start-Sleep -Milliseconds 1500
    $r=Send-StoryCmd dialog_state $stateArg
    if (!$r.dialogActive -or $r.dialogGuid -cne $dialogGuid -or !$r.cueGuid -or $answersListGuid -notin $r.answerLists -or
        ($targetAnswer -in $r.answers) -ne $available -or $targetAnswer -in $r.selectedHistory -or
        $r.etudeStates.$etudeRomance -ne 'Playing' -or $r.etudeStates.$etudeRomanceActive -ne 'Playing') {
        throw "Unexpected dialog, etudes or availability ($available) in $($r.cueGuid)"
    }
    $r | Select-Object area,dialogGuid,cueGuid,answers,answerLists,etudeStates,selectedHistory
}
function Close-LabDialog {
    $r=Send-StoryCmd dialog_close
    if ($r.state -ne 'area_ready' -or $r.dialogActive) {throw 'Dialog close unconfirmed'}
    Start-Sleep -Milliseconds 1200
}

$action=[guid]::NewGuid().ToString('N')
$report=[ordered]@{
    runId=$runId;mode='lab';eligibleForNaturalAcceptance=$false;gameVersion=$ExpectedGameVersion
    controlSession=$session.key;controlBranch=($branch | Select-Object cueGuid,answers,etudeStates)
    source=$source;control=$control;referenceRun=$Reference;referenceHash=(Get-FileHash $referencePath).Hash
    blueprint=$trace.answerPath;blueprintHash=(Get-FileHash (Join-Path $env:WOTR_BLUEPRINTS $trace.answerPath)).Hash
    required=$required[0];actionId=$action;syntheticChanges=$recipe.steps;status='preparing'
}
function Save-LabReport {
    $report|ConvertTo-Json -Depth 16|Set-Content "$outDir/report.tmp"
    Move-Item -LiteralPath "$outDir/report.tmp" -Destination "$outDir/report.json" -Force
}
Save-LabReport
try {
    $prepared=Invoke-StorySession 'prepare' $SaveId -Lab prepare -SaveResult {
        $before=Open-LabDialog $false
        $report.before=$before
        $arg="$action|$SaveId|$($before.area)|$dialogGuid|$($before.cueGuid)|$targetAnswer|$missing"
        $wrong=Send-StoryCmd story_prepare ($arg.Replace($before.cueGuid,('0'*32)))
        if ($wrong.reason -ne 'lab_scene_changed') {throw 'Expected refusal for stale cue'}
        $report.status='requesting_history'
        Save-LabReport
        $reply=Send-StoryCmd story_prepare $arg
        if ($reply.state -ne 'area_ready' -or !$reply.control) {throw "Unconfirmed lab action $($reply.reason)"}
        $change=$reply.control|ConvertFrom-Json
        if ($change.actionId -cne $action -or $change.guid -cne $missing -or !$change.after -or $change.before) {
            throw 'Wrong change'
        }
        $report.change=$change
        $report.status='history_confirmed'
        Save-LabReport
        if ((Send-StoryCmd story_prepare $arg).reason -cne 'lab_already_attempted') {throw 'Lab replay guard failed'}
        Close-LabDialog
    }
    $report.prepared=$prepared
    $copies=Join-Path $outDir 'copies'
    $output=Read-LabInput $copies $prepared.outputSaveId
    $report.output=$output
    $report.status='verifying_save'
    Save-LabReport
    $diff=dotnet $storyDll compare "$library/$SaveId.zks" "$copies/$($output.hash).zks" --out "$outDir/change.json" | ConvertFrom-Json
    if ($LASTEXITCODE -ne 1 -or $diff.sha256A -cne $SaveId -or $diff.sha256B -cne $output.hash -or
        !$output.seen -or $output.gameId -cne $source.gameId -or $output.area -cne $source.area -or
        $diff.questAndObjectiveDiffs.Count -or "ShownDialog: only in B ($missing)" -notin $diff.diffs -or
        ($diff.diffs -match "^SelectedAnswer|$etudeRomance|$etudeRomanceActive")) {throw 'Unexpected saved deltas, inspect change.json'}
    # Loading a save with a newer build can itself change etudes. Isolate any additional changes.
    if ($diff.diffs.Count -gt 1) {
        $report.status='source_control'
        Save-LabReport
        $baseline=Invoke-StorySession 'source_control' $SaveId -Lab control -SaveResult {
            $opened=Open-LabDialog $false
            if ($opened.cueGuid -cne $report.before.cueGuid -or
                ($opened.answers -join ',') -cne ($report.before.answers -join ',')) {throw 'Source control differs before preparation'}
            Close-LabDialog
        }
        $report.baseline=$baseline
        $plain=Read-LabInput $copies $baseline.outputSaveId
        $delta=dotnet $storyDll compare "$copies/$($plain.hash).zks" "$copies/$($output.hash).zks" --out "$outDir/isolated-change.json" | ConvertFrom-Json
        if ($LASTEXITCODE -ne 1 -or $plain.seen -or $delta.sha256A -cne $plain.hash -or $delta.sha256B -cne $output.hash -or
            $delta.diffs.Count -ne 1 -or $delta.diffs[0] -cne "ShownDialog: only in B ($missing)") {
            throw 'Unexpected difference from unprepared control. See isolated-change.json'
        }
        $report.isolatedChange=$delta.diffs
        Write-Host 'PASS same source without preparation, only the required dialog differs'
    }
    $report.status='cold_check'
    Save-LabReport
    $cold=Invoke-StorySession 'cold_check' $output.hash -Lab cold {
        $open=Open-LabDialog $true
        if ((Send-StoryCmd story_prepare 'denied').reason -cne 'lab_required') {throw 'Preparation enabled during cold check'}
        if ((Send-StoryCmd dialog_select $targetAnswer).state -ne 'area_ready') {throw 'Unconfirmed selection'}
        Start-Sleep -Milliseconds 1500
        $next=Send-StoryCmd dialog_state $stateArg
        if ($next.cueGuid -cne $branch.cueGuid -or
            ($next.answers -join ',') -cne ($branch.answers -join ',') -or
            $next.etudeStates.$etudeRomance -cne $branch.etudeStates.$etudeRomance -or
            $next.etudeStates.$etudeRomanceActive -cne $branch.etudeStates.$etudeRomanceActive) {
            throw "Cold branch differs at $($next.cueGuid)"
        }
        Close-LabDialog
        [ordered]@{open=$open;branch=($next | Select-Object cueGuid,answers,etudeStates)}
    }
    if ($cold.key -eq $prepared.key -or $cold.input -cne $output.hash) {throw 'Missing independent reload'}
    $report.cold=$cold
    $prepDir="$repo/artifacts/bridge/$($prepared.key)"
    $changes=@(Get-Content "$prepDir/timeline.jsonl"|ConvertFrom-Json|Where-Object kind -eq lab)
    $writes=@(Get-Content "$prepDir/steps.jsonl"|ConvertFrom-Json|Where-Object command -eq save)
    $choices=@(Get-Content "$repo/artifacts/bridge/$($cold.key)/timeline.jsonl"|ConvertFrom-Json|Where-Object kind -in lab,choice)
    if ($changes.Count -ne 1 -or $changes[0].value.actionId -cne $action -or
        @($writes|Where-Object state -eq in_flight).Count -ne 1 -or
        $choices.Count -ne 1 -or $choices[0].kind -ne 'choice' -or $choices[0].guid -cne $targetAnswer) {
        throw 'Expected one preparation, one write and one cold choice'
    }
    $report.hubDifferences=@(Compare-Object $ref.positiveColdAnswers $cold.observations.open.answers |
        Select-Object InputObject,SideIndicator)
    $report.status='verified_lab'
    Write-Host "PASS LAB ONLY $missing -> $targetAnswer -> $cueRomanceBranch"
} catch {
    $report.interruptedAt=$report.status
    $report.status='interrupted'
    $report.error=$_.Exception.Message
    throw
} finally {Save-LabReport}

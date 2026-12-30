. "$PSScriptRoot/Saves.ps1"
$bridge = Join-Path $PSScriptRoot 'Bridge.ps1'
$journal = Join-Path (Split-Path $PSScriptRoot) 'artifacts/bridge/run.json'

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
        if ($r.state -eq $Target -and $r.isolated) {
            if ($Target -ne 'area_ready' -or !$r.loadingScreen) { return $r }
            Start-Sleep -Milliseconds 500
            continue
        }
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

function Invoke-StorySession([string]$Label, [string]$InputSaveId, [scriptblock]$Body, [switch]$SaveResult,
    [ValidateSet('prepare','control','cold','romance')][string]$Lab) {
    $options = @{}
    if ($Lab) {
        if ($SaveResult.IsPresent -ne ($Lab -ne 'cold') -or $runId -cnotmatch '^[a-f0-9]{32}\z') {
            throw 'Invalid lab session'
        }
        if ($Lab -ne 'control') { $options.StoryLabId = $runId }
        if ($Lab -eq 'prepare') { $options.Drive = 'lab' }
        if ($Lab -in 'cold','romance') { $library = Join-Path $outDir 'copies' }
        if ($Lab -eq 'romance') { $options.RomanceLab = $true }
    }
    Write-Host "=== Session [$Label] input=$InputSaveId ==="
    $baseInfo = Get-SlotInfo (Join-Path $library "$InputSaveId.zks") -WithPlayer
    if ($baseInfo.status -ne 'indexed' -or $baseInfo.id -cne $InputSaveId -or
        $baseInfo.Type -ne 'Manual' -or $baseInfo.CompatibilityVersion -ne 2) { throw "Invalid base save $InputSaveId" }
    if ($CancelFile -and (Test-Path -LiteralPath $CancelFile)) {throw 'CANCELLED'}
    & $bridge start -SaveId $InputSaveId -Story @options | Out-Host
    $run = Get-Content $journal -Raw | ConvertFrom-Json
    $profile = Join-Path $profileRoot $run.key
    $startedWrite = $false
    $result = [ordered]@{ label = $Label; key = $run.key; pid = $run.process; input = $InputSaveId }
    try {
        if ($Lab) {
            $result | ConvertTo-Json -Compress | Add-Content "$outDir/sessions.jsonl"
        }
        $menu = Wait-StoryState menu_ready
        if ($menu.game -cne $ExpectedGameVersion) {
            throw "Game version mismatch at runtime: expected $ExpectedGameVersion got $($menu.game)"
        }
        $result.gameVersion = $menu.game
        $loadReply = Send-StoryCmd load
        if ($loadReply.state -ne 'loading') { throw "Load refused: $($loadReply.reason)" }
        $area = Wait-StoryState area_ready
        $mismatch = @('heroId','area','money','gameId','party' | Where-Object {
            ($area.$_ -join ',') -cne ($baseInfo.$_ -join ',')
        })
        if ($mismatch) { throw "Loaded player state mismatch ($($mismatch -join ', ')). Compare the input with events.jsonl and GameLogFull.txt in $($run.key)." }
        $result.observations = & $Body
        if ($SaveResult) {
            $startedWrite = $true
            $sv = Send-StoryCmd save
            if ($sv.state -eq 'blocked') { $startedWrite = $false; throw "Save refused: $($sv.reason)" }
            $saved = Wait-StoryState saved
            $startedWrite = $false
            if ($saved.output -cnotmatch '^Manual_\d+_PFKITRESULT(?:_1)?\.zks$') { throw "Unexpected save output $($saved.output)" }
            if ((Get-FileHash "$profile/Manual_1_PFKIT.zks").Hash -cne $InputSaveId) { throw 'Source copy mutated' }
            if ($Lab) { $library = Join-Path $outDir 'copies' }
            $imported = Import-TestCopy (Join-Path $profile $saved.output)
            if ($imported.money -ne $baseInfo.Money) { throw "Unexpected money change in story mode: $($imported.money) vs $($baseInfo.Money)" }
            $result.outputSaveId = $imported.id
            $result.outputFile = $imported.file
            if ($Lab) {
                @{key=$run.key;input=$InputSaveId;output=$imported.id} |
                    ConvertTo-Json -Compress | Add-Content "$outDir/sessions.jsonl"
            }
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

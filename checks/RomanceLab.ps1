# Technical controls only. Each branch and reload has its own process and isolated save profile.
param(
    [Parameter(Mandatory)][ValidatePattern('^[A-F0-9]{64}\z')][string]$SaveId,
    [Parameter(Mandatory)][ValidatePattern('^(KM|DLC|W)[1-9][0-9]?\z')][string]$Batch,
    [ValidatePattern('^[a-f0-9]{32}\z')][string]$RunId=[guid]::NewGuid().ToString('N'),
    [string]$CancelFile
)
$ErrorActionPreference='Stop'
$ExpectedGameVersion='2.7.0x'
$plan=node "$PSScriptRoot/RomanceLab.cjs" $Batch|ConvertFrom-Json
if ($LASTEXITCODE -or !$plan.cases.Count -or $plan.batch -cne $Batch) {throw 'Missing or stale dossier'}
$km=$plan.game -eq 'KM'
$root=Join-Path (Split-Path $PSScriptRoot) 'artifacts'
if ($km) {
    . "$PSScriptRoot/KingmakerSession.ps1"
    . "$PSScriptRoot/KingmakerWalk.ps1"
    $root=Join-Path $root kingmaker
    $source="$kmLibrary/$SaveId.zks"
} else {
    . "$PSScriptRoot/StorySession.ps1"
    $source="$library/$SaveId.zks"
}
$outDir=Join-Path $root "story/lab-$RunId"
$copies=Join-Path $outDir copies
Assert-LocalFolder $copies
Write-Host "Technical comparison: $outDir"
if ((Get-Item -LiteralPath $source).LinkType -or (Get-FileHash -LiteralPath $source).Hash -cne $SaveId) {throw 'Bad source'}
if (!(Test-Path $outDir)) {
    New-Item -ItemType Directory -Path $copies|Out-Null
    [IO.File]::Copy($source,"$copies/$SaveId.zks")
    @{lab=$true;batch=$Batch;source=$SaveId;run=$RunId}|ConvertTo-Json|Set-Content "$outDir/input.json"
}
$inputInfo=Get-Content "$outDir/input.json" -Raw|ConvertFrom-Json
if (!$inputInfo.lab -or $inputInfo.run -cne $RunId -or $inputInfo.batch -cne $Batch -or $inputInfo.source -cne $SaveId -or
    (Get-FileHash "$copies/$SaveId.zks").Hash -cne $SaveId) {throw 'Unrelated lab directory'}

function Read-RomanceState($Case) {
    $answers=@($Case.bad,$Case.good)
    if ($km) {
        $s=Get-KmFacts ($Case.on+$answers) ''
        $selected=@($answers|Where-Object {$s.facts.$_})
        $values=[ordered]@{}
        foreach ($id in $Case.on) {$values[$id]=$s.facts.$id}
        return [pscustomobject]@{values=$values;selected=$selected;active=$s.dialog}
    }
    $r=Send-StoryCmd dialog_state "$($Case.on -join ',')|$($answers -join ',')"
    if ($r.state -ne 'area_ready' -or $r.area -cne $area.area -or $r.pid -ne $run.process -or !$r.isolated -or
        !$r.etudeStates -or ($r.etudeStates.psobject.Properties.Value -contains 'Missing')) {throw 'Lost lab state'}
    [pscustomobject]@{values=$r.etudeStates;selected=@($r.selectedHistory);active=$r.dialogGuid;cue=$r.cueGuid;
        options=@($r.answers);lists=@($r.answerLists)}
}
function Invoke-RomancePair($Case,$Side) {
    $pick=$Case.$Side
    Write-Host "Testing $($Case.key) $Side $pick"
    $location=if ($km) {$slot.area} else {$area.area}
    $request='romance',$SaveId,$location,$Case.dialog,$Case.cue,$Case.parent,$Case.bad,$Case.good,($Case.seed -join ',') -join '|'
    $prepared=if ($km) {Send-Km story_prepare $request} else {Send-StoryCmd story_prepare $request}
    if ($prepared.state -ne 'area_ready' -or !$prepared.control -or !$prepared.isolated) {throw "Lab refused: $($prepared.reason)"}
    $fixture=$prepared.control|ConvertFrom-Json
    if ($fixture.a -cne $Case.bad -or $fixture.b -cne $Case.good -or $fixture.parent -cne $Case.parent) {throw 'Fixture mismatch'}
    $end=[datetime]::UtcNow.AddSeconds(35)
    do {
        Start-Sleep -Milliseconds 650
        if ($km) {
            $menu=Invoke-KmAnswer
            $dialog=$menu.dialog
            $options=@($menu.answers|Where-Object available|ForEach-Object guid)
        } else {
            $menu=Read-RomanceState $Case
            $dialog=$menu.active
            $options=$menu.options
        }
        if ($dialog -and $menu.cue) {break}
    } while ([datetime]::UtcNow -lt $end)
    if ($dialog -cne $Case.dialog -or $menu.cue -cne $Case.cue -or
        ($Case.parent -ne $Case.cue -and $Case.parent -notin $menu.lists) -or
        $Case.bad -notin $options -or $Case.good -notin $options) {
        throw "Both alternatives required at $($Case.key): $dialog $($menu.cue) $options"
    }
    $before=Read-RomanceState $Case
    if ($before.selected.Count) {throw 'Already selected'}
    if ($km) {
        $next=Invoke-KmAnswer $menu $pick
        $reply=$next.cue
        if ($next.active) {
            $exit=@($next.answers|Where-Object {$_.kind -eq 'exit' -and $_.available})
            if ($exit.Count -ne 1 -or (Invoke-KmAnswer $next $exit[0].guid).active) {throw "Unexpected reply $reply"}
        }
    } else {
        $chosen=Send-StoryCmd dialog_select $pick
        if ($chosen.state -ne 'area_ready') {throw "Selection failed: $($chosen.reason)"}
        $end=[datetime]::UtcNow.AddSeconds(35)
        do {
            Start-Sleep -Milliseconds 650
            $next=Read-RomanceState $Case
            if (!$next.active -or ($next.cue -and $next.cue -ne $Case.cue)) {break}
        } while ([datetime]::UtcNow -lt $end)
        $reply=$next.cue
        if ($next.active) {
            if ($next.active -ne $dialog -or $next.options.Count -ne 1 -or
                (Send-StoryCmd dialog_select $next.options[0]).state -ne 'area_ready') {throw "Exit unavailable at $reply"}
        }
    }
    $allowed=$Case.($Side+'Cues')
    if (($allowed.Count -and $reply -notin $allowed) -or (!$allowed.Count -and $reply)) {throw "Reply mismatch: $reply"}
    $end=[datetime]::UtcNow.AddSeconds(30)
    do {
        Start-Sleep -Milliseconds 800
        $after=Read-RomanceState $Case
        if ($after.active -and $after.active -ne $dialog) {throw 'Different dialog during close'}
    } while ($after.active -and [datetime]::UtcNow -lt $end)
    if ($after.active -or $after.selected.Count -ne 1 -or $after.selected[0] -cne $pick) {throw 'Choice or dialog close not confirmed'}
    Write-Host "PASS $($Case.key) $Side $reply $($after.values|ConvertTo-Json -Compress)"
    [pscustomobject]@{key=$Case.key;before=$before;fixture=$fixture;options=$options;pick=$pick;reply=$reply;after=$after}
}
foreach ($side in 'bad','good') {
    foreach ($cold in $false,$true) {
        $label=if ($cold) {"$side-reload"} else {$side}
        $target="$outDir/$label.json"
        if (Test-Path -LiteralPath $target) {Write-Host "Checking existing $label at comparison";continue}
        $id=$SaveId
        if ($cold) {
            $created=Get-Content "$outDir/$side.json" -Raw|ConvertFrom-Json
            $id=if ($km) {$created.output} else {$created.outputSaveId}
            if (!$id -or $id -eq $SaveId) {throw 'No independent result'}
        }
        $body={
            foreach ($case in $plan.cases) {
                if ($cold) {Read-RomanceState $case} else {Invoke-RomancePair $case $side}
            }
        }
        if ($km) {
            $r=Invoke-KmSession $id story -Campaign $plan.campaign -LabId $RunId -Play $body -RomanceLab:(!$cold) -WriteResult:(!$cold)
        } else {
            $mode=if ($cold) {'cold'} else {'romance'}
            $r=Invoke-StorySession $label $id $body -Lab $mode -SaveResult:(!$cold)
        }
        $r|ConvertTo-Json -Depth 16|Set-Content -LiteralPath $target
    }
}
node "$PSScriptRoot/RomanceLab.cjs" $Batch $RunId
if ($LASTEXITCODE) {throw 'Failed to confirm lab comparison'}

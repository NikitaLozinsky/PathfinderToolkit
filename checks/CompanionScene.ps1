# The only entry to the lesson is the visible Talk ability and a dialogue choice.
param(
    [Parameter(Mandatory)][string]$SaveId,
    [Parameter(Mandatory)][string]$Package,
    [Parameter(Mandatory)][string]$ExpectedInstance,
    [ValidateSet('lesson','reload')][string]$Step='lesson',
    [string]$Manifest="$PSScriptRoot/../recipes/lantern/LanternWarden.companion.json"
)
$ErrorActionPreference='Stop'
$data=Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json
$dir=Split-Path $Manifest
$registry=Get-Content -LiteralPath (Join-Path $dir $data.registry) -Raw | ConvertFrom-Json
$story=Get-Content -LiteralPath (Join-Path $dir $data.story) -Raw | ConvertFrom-Json
$ids=@{}
foreach ($node in $registry.objects) {$ids[$node.key]=$node.guid}
if ((Get-Content -LiteralPath "$Package/Info.json" -Raw | ConvertFrom-Json).Id -cne $registry.owner) {throw 'Wrong package'}
& "$PSScriptRoot/CompanionRun.ps1" -SaveId $SaveId -Package $Package -Scenario {
    Start-Sleep -Seconds 2
    $actor=(Read-Game party_state).roster | Where-Object originalGuid -ceq $ids.Companion
    if (@($actor).Count -ne 1 -or $actor.instance -cne $ExpectedInstance -or !$actor.travelling) {throw 'Wrong actor'}
    $actor.instance | Set-Content "$case/instance.id"
    $unit=@{instance=$actor.instance}
    function Read-Lesson {
        Invoke-GameAction story_facts @{guids=@($ids.SignalKnown,$ids.AskSignal,$ids.EndSignal)}
    }
    function Open-Command {
        $result=Invoke-GameAction companion_talk ($unit+@{abilityGuid=$ids.TalkAbility;dialog=$ids.CampDialog})
        $result | ConvertTo-Json -Compress | Add-Content "$case/ability.jsonl"
        if ($result.count -ne 1 -or !$result.icon -or $result.cue -cne $ids.CampCue) {throw 'Missing Talk ability or wrong opening cue'}
        Invoke-GameAction dialog_state ($unit+@{dialog=$ids.CampDialog})
    }
    function Read-Stage($Key) {
        $answer=Invoke-GameAction dialog_state ($unit+@{dialog=$ids.SignalLesson})
        $answer | ConvertTo-Json -Depth 7 | Set-Content "$case/$Key.json"
        if ($answer.cue -cne $ids[$Key] -or $answer.animation -cne $story.animations.$Key -or
            $answer.speaker -cne $actor.instance) {throw "Wrong $Key speaker or animation"}
        if (($answer.clip -replace '_','') -cne ('Ambient'+$answer.animation)) {throw "Wrong clip $($answer.clip)"}
        $shot=Invoke-GameAction screenshot
        Copy-Item -LiteralPath $shot.files[0] -Destination "$case/$Key.png"
        Write-Host "Stage $Key clip $($answer.clip) at $($answer.position)"
        $answer
    }
    $before=Read-Lesson
    if ($Step -eq 'lesson') {
        if ($before.facts[0].state.value -ne 0) {throw 'Already completed'}
        $position=((Invoke-GameAction pfkit_control @{operation='units'}).units | Where-Object instance -ceq $actor.instance)
        $position | ConvertTo-Json | Set-Content "$case/origin.json"
        $v=Open-Command
        if ($ids.AskSignal -cnotin $v.answers) {throw 'Lesson not offered'}
        $null=Invoke-GameAction dialog_select ($unit+@{dialog=$ids.CampDialog;cue=$v.cue;answer=$ids.AskSignal})
        $until=[datetime]::UtcNow.AddSeconds(38)
        do {
            Start-Sleep -Milliseconds 200
            $facts=Read-Lesson
        } while ($facts.dialog -cne $ids.SignalLesson -and [datetime]::UtcNow -lt $until)
        if ($facts.dialog -cne $ids.SignalLesson) {throw "No lesson after movement, mode $($facts.mode)"}
        $v=Read-Stage PointAtLight
        $dest=$story.events.Lesson.scene.moves[0].position
        $distance=0
        $moved=0
        for ($i=0;$i -lt 3;$i++) {
            $distance+=[math]::Pow($v.position[$i]-$dest[$i],2)
            $moved+=[math]::Pow($v.position[$i]-@($position.x,$position.y,$position.z)[$i],2)
        }
        if ($distance -gt 0.64 -or $moved -lt 0.25) {throw 'Movement not proven'}
        $lesson=$unit+@{dialog=$ids.SignalLesson}
        $null=Invoke-GameAction dialog_select ($lesson+@{cue=$v.cue;answer=$ids.AnswerSignal})
        $v=Read-Stage SignalAnswer
        $done=Invoke-GameAction dialog_select ($lesson+@{cue=$v.cue;answer=$ids.EndSignal})
        if ($done.active) {throw 'Scene did not finish'}
        Start-Sleep -Seconds 1
    }
    $facts=Read-Lesson
    if ($facts.facts[0].state.value -ne 1 -or !$facts.facts[1].state -or !$facts.facts[2].state) {throw 'Lost scene choices'}
    $v=Open-Command
    if ($ids.AskSignal -cin $v.answers) {throw 'Completed lesson available again'}
    $null=Invoke-GameAction dialog_select ($unit+@{dialog=$ids.CampDialog;cue=$v.cue;answer=$ids.Later})
    Start-Sleep -Seconds 2
    if ((Read-Lesson).dialog) {throw 'Scene repeated'}
    if ($Step -eq 'lesson') {Save-GameCopy}
}

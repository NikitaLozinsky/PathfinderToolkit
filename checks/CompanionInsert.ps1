# Real clicks via UnitInteractWithUnit and visible answers. The companion starts in reserve.
param(
    [Parameter(Mandatory)][string]$SaveId,
    [Parameter(Mandatory)][string]$Package,
    [Parameter(Mandatory)][string]$ExpectedInstance,
    [ValidateSet('compare','conflict','reload')][string]$Step='compare',
    [string]$Manifest="$PSScriptRoot/../recipes/lantern/LanternWarden.companion.json"
)
$ErrorActionPreference='Stop'
$data=Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json
$dir=Split-Path $Manifest
$registry=Get-Content -LiteralPath (Join-Path $dir $data.registry) -Raw | ConvertFrom-Json
$insert=(Get-Content -LiteralPath (Join-Path $dir $data.story) -Raw | ConvertFrom-Json).insertions.GolemLens
$ids=@{}
foreach ($node in $registry.objects) {$ids[$node.key]=$node.guid}
if ((Get-Content -LiteralPath "$Package/Info.json" -Raw | ConvertFrom-Json).Id -cne $registry.owner) {throw 'Wrong package'}
& "$PSScriptRoot/CompanionRun.ps1" -SaveId $SaveId -Package $Package -Scenario {
    Start-Sleep -Seconds 2
    $actor=(Read-Game party_state).roster | Where-Object originalGuid -ceq $ids.Companion
    if (@($actor).Count -ne 1 -or $actor.instance -cne $ExpectedInstance -or
        ($actor.travelling -and $Step -ne 'reload') -or
        (!$actor.travelling -and (!$actor.capital -or !$actor.inGame -or $actor.role -ne 'reserve'))) {throw 'Unexpected party'}
    Write-Host "Actor $($actor.instance) travelling=$($actor.travelling) capital=$($actor.capital)"
    $actor.instance | Set-Content "$case/instance.id"
    $units=(Invoke-GameAction pfkit_control @{operation='units'}).units
    $golem=$units | Where-Object guid -ceq 'cbe36bd024d64c5e97c3895808b680dd'
    if (@($golem).Count -ne 1) {throw 'No unique golem'}
    $target=@{instance=$golem.instance;dialog=$insert.dialog}
    $bye='62e41282e3524eb29c2d77818c5ba79d'
    function Select-GameAnswer($State,$Choice) {
        $State | ConvertTo-Json -Depth 7 -Compress | Add-Content "$case/dialogs.jsonl"
        if (!$Choice -or $Choice -cnotin $State.answers) {throw "Unavailable answer $Choice at $($State.cue)"}
        Invoke-GameAction dialog_select ($target+@{cue=$State.cue;answer=$Choice})
    }
    function Open-Golem {
        $talk=Invoke-GameAction interact @{instance=$golem.instance}
        if ($talk.dialog -cne $insert.dialog) {throw "Unexpected dialogue $($talk.dialog)"}
        $v=Invoke-GameAction dialog_state $target
        for ($i=0; $i -lt 12 -and $v.next -cin $v.answers; $i++) {$v=Select-GameAnswer $v $v.next}
        $v
    }
    function Close-Golem($State) {
        $byeState=Select-GameAnswer $State $bye
        if ($byeState.active) {$byeState=Select-GameAnswer $byeState $byeState.exit}
        if ($byeState.active) {throw 'Unfinished golem conversation'}
        Start-Sleep -Seconds 2
    }
    function Check-Original {
        $v=Open-Golem
        if ($ids.AskLens -cin $v.answers) {throw 'Unexpected custom option'}
        $v=Select-GameAnswer $v $insert.anchor
        if ($v.cue -cne $insert.resume -or $v.speaker -cne $golem.instance) {throw 'Unexpected original continuation'}
        Close-Golem $v
        Write-Host "Original continuation $($v.cue)"
    }
    Check-Original
    # Drezen can park every companion when a capital save is reloaded. Verify the choice again after rejoining.
    if (!$actor.travelling) {
        $talk=Invoke-GameAction interact @{instance=$actor.instance}
        if ($talk.dialog -cne $ids.CampDialog) {throw 'No personal dialogue'}
        if ($Step -eq 'conflict') {
            $state=Invoke-GameAction dialog_state @{instance=$actor.instance;dialog=$talk.dialog}
            if ($ids.AskFire -cin $state.answers) {throw 'QuestBook conflict ignored'}
            $facts=Invoke-GameAction story_facts @{guids=@($ids.Trust,$ids.ReadMark)}
            if ($facts.facts[0].state.value -ne 0 -or $facts.facts[1].state -ne 'None') {throw 'Partial action'}
        }
        $null=Invoke-GameAction dialog_select @{instance=$actor.instance;dialog=$talk.dialog;cue=$ids.CampCue;answer=$ids.Rejoin}
        Start-Sleep -Seconds 2
        if (!((Read-Game party_state).roster | Where-Object instance -ceq $actor.instance).travelling) {throw 'Did not join'}
        if ($Step -eq 'conflict') {Check-Original; return}
        if ($Step -eq 'reload') {Check-Original}
    }
    if ($Step -eq 'compare') {
        $v=Open-Golem
        if ($ids.AskLens -cnotin $v.answers) {throw 'Missing additional choice'}
        $v=Select-GameAnswer $v $insert.anchor
        if ($v.cue -cne $ids.GolemAside -or $v.speaker -cne $actor.instance) {throw 'Missing interjection'}
        $v=Select-GameAnswer $v $v.next
        if ($v.cue -cne $insert.resume -or $v.speaker -cne $golem.instance) {throw 'Lost continuation'}
        $v=Select-GameAnswer $v $ids.AskLens
        if ($v.cue -cne $ids.GolemReply -or $v.speaker -cne $golem.instance) {throw 'Missing NPC reply'}
        $v=Select-GameAnswer $v $v.next
        if ($v.cue -cne $ids.GolemHint -or $v.speaker -cne $actor.instance) {throw 'Missing companion reply'}
        $v=Select-GameAnswer $v $v.next
        if ($v.cue -cne $insert.resume -or $ids.AskLens -cin $v.answers) {throw 'Lost return after new question'}
        Close-Golem $v
    }
    $facts=Invoke-GameAction story_facts @{guids=@($ids.AskedGolem,$ids.GolemAside,$ids.AskLens)}
    if ($facts.facts[0].state.value -ne 1 -or !$facts.facts[1].state -or !$facts.facts[2].state) {throw 'Choice not recorded'}
    if ($Step -eq 'compare') {Save-GameCopy}
}

# The lab may prepare a vacancy. Only the game's rest controller chooses and plays the exchange.
param(
    [Parameter(Mandatory)][string]$SaveId,
    [Parameter(Mandatory)][string]$Package,
    [Parameter(Mandatory)][string]$ExpectedInstance,
    [ValidateSet('rest','repeat','absent','waiting')][string]$Step='rest',
    [string]$Manifest="$PSScriptRoot/../recipes/lantern/LanternWarden.companion.json"
)
$ErrorActionPreference='Stop'
$data=Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json
$dir=Split-Path $Manifest
$registry=Get-Content -LiteralPath (Join-Path $dir $data.registry) -Raw | ConvertFrom-Json
$exchange=(Get-Content -LiteralPath (Join-Path $dir $data.story) -Raw | ConvertFrom-Json).banters.BeaconRest
$prefix=(Get-Content -LiteralPath (Join-Path $dir $data.spec) -Raw | ConvertFrom-Json).prefix
if (!$prefix) {$prefix="$($registry.owner)."}
$ids=@{}
foreach ($node in $registry.objects) {$ids[$node.key]=$node.guid}
if ((Get-Content -LiteralPath "$Package/Info.json" -Raw | ConvertFrom-Json).Id -cne $registry.owner) {throw 'Wrong package'}
& "$PSScriptRoot/CompanionRun.ps1" -SaveId $SaveId -Package $Package -Scenario {
    function Read-Banter([string]$Name,[bool]$Played) {
        $facts=Invoke-GameAction story_facts @{guids=@($ids.BeaconRest,$ids.AcceptWatch,$ids.AskLens)}
        $facts | ConvertTo-Json -Depth 7 | Set-Content "$case/$Name.json"
        $fact=$facts.facts[0]
        if ($fact.kind -cne 'BlueprintBarkBanter' -or $fact.state.played -ne $Played) {throw "Banter state at $Name"}
        if (($facts.facts[1].state -or $facts.facts[2].state) -ne ($Step -in 'rest','repeat')) {
            throw "Unexpected conversation history at $Name"
        }
        $fact.state
    }
    Start-Sleep -Seconds 2
    $party=(Read-Game party_state).roster
    $actor=$party | Where-Object originalGuid -ceq $ids.Companion
    $other=$party | Where-Object originalGuid -ceq $exchange.respondent
    if (@($actor).Count -ne 1 -or $actor.instance -cne $ExpectedInstance -or !$other.travelling -or
        $actor.travelling -ne ($Step -eq 'repeat')) {throw 'Unexpected party'}
    $actor.instance | Set-Content "$case/instance.id"
    if ($Step -in 'rest','waiting') {
        $vacancy=$party | Where-Object originalGuid -ceq 'ae766624c03058440a036de90a7f2009'
        $null=Invoke-GameAction reserve_slot @{unitGuid=$vacancy.originalGuid;instance=$vacancy.instance}
        if ($Step -eq 'rest') {
            $talk=Invoke-GameAction interact @{instance=$actor.instance}
            $who=@{instance=$actor.instance;dialog=$ids.CampDialog}
            if ($talk.dialog -cne $who.dialog) {throw 'No personal quest'}
            $state=Invoke-GameAction dialog_select ($who+@{cue=$ids.CampCue;answer=$ids.AskFire})
            if ($state.cue -cne $ids.Past) {throw 'Missing introduction'}
            $state=Invoke-GameAction dialog_select ($who+@{cue=$state.cue;answer=$ids.AcceptWatch})
            if ($state.active) {throw 'Unexpected followup'}
            Start-Sleep -Seconds 2
        }
        $talk=Invoke-GameAction interact @{instance=$actor.instance}
        if ($talk.dialog -cne $ids.CampDialog) {throw 'No personal dialogue'}
        $reply=Invoke-GameAction dialog_select @{instance=$actor.instance;dialog=$talk.dialog;cue=$ids.CampCue;answer=$ids.Rejoin}
        if ($reply.active -or !((Read-Game party_state).roster | Where-Object instance -ceq $actor.instance).travelling) {
            throw 'Could not join'
        }
        Start-Sleep -Seconds 2
    }
    $before=Read-Banter before ($Step -eq 'repeat')
    if ($Step -eq 'rest') {
        $camp=Invoke-GameAction camp
        $stop=Invoke-GameAction cancel_camp @{campId=$camp.campId} interrupted
        if ($stop.rested -ne $false) {throw 'Cancellation counted as rest'}
        Start-Sleep -Seconds 2
        $null=Read-Banter cancelled $false
    }
    $camp=Invoke-GameAction camp
    $result=Invoke-GameAction rest @{campId=$camp.campId}
    $result | ConvertTo-Json -Depth 8 | Set-Content "$case/rest.json"
    if (!$result.rested -or $result.hours -le 0 -or $result.result -ne 'Success' -or $result.observationError) {
        throw "Rest not confirmed $($result.observationError)"
    }
    $after=Read-Banter after ($Step -in 'rest','repeat')
    $line="$($prefix)Story.BeaconRest."
    $lines=@($result.lines | Where-Object {$_.key -clike "$line*"})
    if ($after.camps -le $before.camps) {throw 'No new camp'}
    if ($Step -eq 'rest') {
        if ($lines.Count -ne 2 -or $lines[0].key -cne ($line+'text') -or $lines[1].key -cne ($line+'reply') -or
            $lines[0].instance -cne $actor.instance -or $lines[1].instance -cne $other.instance -or
            $lines[0].frame -ge $lines[1].frame -or @($lines | Where-Object phase -cne 'AnimationsAndBarks').Count) {
            throw "Unexpected lines $($lines | ConvertTo-Json -Compress)"
        }
        Save-GameCopy
    } elseif ($lines.Count -ne 0 -or $after.last -ne $before.last) {throw "Unexpected banter at $Step"}
    Write-Host "Banter $Step · $($lines.Count) played lines in $($result.hours) hours"
}

# Both projects deliberately reuse local names. All lookups are scoped by owner and checked against game data.
param(
    [Parameter(Mandatory)][string]$SaveId,
    [Parameter(Mandatory)][string]$Package,
    [Parameter(Mandatory)][string]$Courier,
    [ValidateSet('new','upgrade','reload')][string]$Step='new',
    [string]$ExpectedInstance,
    [string]$CourierInstance,
    [switch]$DismissCourier
)
$ErrorActionPreference='Stop'
function Get-CompanionIds($Recipe,$Path) {
    $registry=Get-Content "$PSScriptRoot/../recipes/$Recipe/blueprint-ids.json" -Raw | ConvertFrom-Json
    if ((Get-Content "$Path/Info.json" -Raw | ConvertFrom-Json).Id -cne $registry.owner) {throw "Wrong $Recipe package"}
    $result=@{}
    foreach ($obj in $registry.objects) {$result[$obj.key]=$obj.guid}
    $result
}
$mira=Get-CompanionIds lantern $Package
$taren=Get-CompanionIds courier $Courier
if (@($mira.Values | Where-Object {$_ -cin $taren.Values}).Count) {throw 'Registry collision'}
& "$PSScriptRoot/CompanionRun.ps1" -SaveId $SaveId -Package $Package,$Courier -Scenario {
    Start-Sleep -Seconds 2
    function Get-Actor($Id) {
        $units=(Invoke-GameAction pfkit_control @{operation='units'}).units
        $found=@($units | Where-Object guid -ceq $Id)
        if ($found.Count -ne 1) {throw "Expected one visible $Id. Found $($found.Count)"}
        $found[0]
    }
    function Invoke-Scene($Ids,[string[]]$Path,[string[]]$Visible=@(),[string[]]$Hidden=@()) {
        $hire=$Path[0] -eq 'Join'
        $unit=if ($hire) {Get-Actor $Ids.MeetingNpc} else {Get-Actor $Ids.Companion}
        $dialog=if ($hire) {$Ids.Dialog} else {$Ids.CampDialog}
        $talk=if ($hire) {Invoke-GameAction interact @{instance=$unit.instance}}
            else {Invoke-GameAction companion_talk @{instance=$unit.instance;abilityGuid=$Ids.TalkAbility;dialog=$dialog}}
        if ($talk.dialog -cne $dialog) {throw "Wrong dialogue with $($unit.name)"}
        $target=@{instance=$unit.instance;dialog=$dialog}
        $state=Invoke-GameAction dialog_state $target
        if (!$hire -and !(Test-Path -LiteralPath "$case/$dialog.png")) {
            Start-Sleep -Milliseconds 1800
            $live=Invoke-GameAction story_view
            $live | ConvertTo-Json -Depth 8 | Set-Content "$case/$dialog.json"
            if ($live.dialog -cne $dialog -or $live.cue -cne $state.cue) {throw 'Unexpected scene'}
            $shot=Invoke-GameAction screenshot
            Copy-Item -LiteralPath $shot.files[0] -Destination "$case/$dialog.png"
            foreach ($answer in $live.answers) {
                if (!$answer.text -or !($live.visible | Where-Object {$_.Contains($answer.text)})) {
                    throw "Answer text not shown for $($answer.id)"
                }
            }
        }
        foreach ($choice in $Path) {
            $state | ConvertTo-Json -Depth 6 -Compress | Add-Content "$case/branches.jsonl"
            if ($choice -ceq $Path[-1]) {
                foreach ($key in $Visible) {if ($Ids[$key] -cnotin $state.answers) {throw "$key should be visible"}}
                foreach ($key in $Hidden) {if ($Ids[$key] -cin $state.answers) {throw "$key should be hidden"}}
            }
            if ($Ids[$choice] -cnotin $state.answers) {throw "Unavailable $choice at $($state.cue)"}
            $state=Invoke-GameAction dialog_select ($target+@{cue=$state.cue;answer=$Ids[$choice]})
        }
        if ($state.active) {throw "Unfinished $Path"}
        Write-Host "$($unit.name) $Path"
        Start-Sleep -Milliseconds 800
    }
    function Test-Trust($Label,$First,$Second,$Delivery) {
        $wanted=@($mira.Trust,$taren.Trust,$taren.Delivery,$mira.KeeperQuest,$mira.ReadMark,$mira.Companion,$taren.Companion)
        $status=Invoke-GameAction story_facts @{guids=$wanted}
        $status | ConvertTo-Json -Depth 8 | Set-Content "$case/$Label.json"
        $values=@($First,$Second,$Delivery)
        for ($i=0;$i -lt 3;$i++) {
            $fact=$status.facts | Where-Object id -ceq $wanted[$i]
            if ($fact.state.value -ne $values[$i]) {throw "Expected $($values[$i]) for $($fact.name) at $Label"}
        }
        Write-Host "Trust $Label verified $First/$Second delivery=$Delivery"
    }
    if ($Step -ne 'reload') {
        if ($Step -eq 'new') {Invoke-Scene $taren Join}
        elseif (!$CourierInstance) {throw 'Missing original courier ID'}
        Invoke-Scene $mira Join
    } elseif (!$ExpectedInstance -or !$CourierInstance) {throw 'Missing pair identity'}
    $roster=(Read-Game party_state).roster
    $roster | ConvertTo-Json -Depth 8 | Set-Content "$case/party.json"
    $first=$roster | Where-Object originalGuid -ceq $mira.Companion
    $second=$roster | Where-Object originalGuid -ceq $taren.Companion
    if (@($first).Count -ne 1 -or @($second).Count -ne 1 -or !$first.travelling -or !$second.travelling -or
        $first.instance -ceq $second.instance -or ($ExpectedInstance -and $ExpectedInstance -cne $first.instance) -or
        ($CourierInstance -and $CourierInstance -cne $second.instance)) {throw 'Pair identity or membership mismatch'}
    $first.instance | Set-Content "$case/instance.id"
    $second.instance | Set-Content "$case/courier.id"
    if ($Step -ne 'reload') {
        Test-Trust initial 0 0 0
        Invoke-Scene $mira Personal,Later -Hidden Confess
        Invoke-Scene $taren Support -Hidden Confide,DeliveryPromise
        Test-Trust courier 0 1 0
        Invoke-Scene $mira AskFire,AcceptWatch
        Test-Trust both 1 1 0
        Invoke-Scene $mira Personal,Support -Hidden Confess
        Test-Trust first 2 1 0
        Invoke-Scene $taren DeliveryPromise -Hidden Confide,Support
        Invoke-Scene $taren Confide,Later
        Test-Trust eligible 2 2 1
    } else {Test-Trust loaded 2 2 1}
    Invoke-Scene $mira Personal,Later -Visible Confess -Hidden Support
    Invoke-Scene $taren Later -Hidden Confide,Support,DeliveryPromise
    Test-Trust final 2 2 1
    if ($DismissCourier) {
        Invoke-Scene $taren Farewell
        $roles=Invoke-GameAction story_facts @{guids=@($mira.Companion,$taren.Companion)}
        $roles | ConvertTo-Json -Depth 7 | Set-Content "$case/roles.json"
        if ($roles.facts[0].state[0].role -cne 'InParty' -or
            $roles.facts[1].state[0].role -cne 'ExCompanion') {throw 'Unexpected dismissal effects'}
        Test-Trust departed 2 2 1
    }
    if ($Step -ne 'reload' -or $DismissCourier) {Save-GameCopy}
}

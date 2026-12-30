# The item must leave its saved entity through LootVM. Run setup, take and reload in separate processes.
param(
    [Parameter(Mandatory)][string]$SaveId,
    [Parameter(Mandatory)][string]$Package,
    [ValidateSet('setup','take','trip','reload','reserve','leave')][string]$Step,
    [string]$ExpectedInstance,
    [string]$Manifest="$PSScriptRoot/../recipes/lantern/LanternWarden.companion.json"
)
$ErrorActionPreference='Stop'
$data=Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json
$registry=Get-Content -LiteralPath (Join-Path (Split-Path $Manifest) $data.registry) -Raw | ConvertFrom-Json
$ids=@{}
foreach ($node in $registry.objects) {$ids[$node.key]=$node.guid}
if ((Get-Content -LiteralPath "$Package/Info.json" -Raw | ConvertFrom-Json).Id -cne $registry.owner) {throw 'Wrong package'}
$prism=(Get-Content -LiteralPath "$Package/Compatibility.json" -Raw | ConvertFrom-Json).guids.PrismLight
& "$PSScriptRoot/CompanionRun.ps1" -SaveId $SaveId -Package $Package -Scenario {
    $object=@{objectGuid=$ids.KeeperCache}
    $stand=@{objectGuid=$ids.WatchLectern}
    function Read-MapNote([string]$Label,[bool]$Visible,[string]$Choice) {
        $note=Invoke-GameAction object_state $stand
        $note | ConvertTo-Json -Depth 5 | Set-Content "$case/note-$Label.json"
        if ([bool]$note.inGame -ne $Visible) {throw "Note visibility mismatch at $Label"}
        if (!$Visible) {return}
        if (!$note.available -or $note.dialog -cne $ids.WatchNote) {throw "Note unavailable at $Label"}
        $opened=Invoke-GameAction object_use ($stand+@{instance=$note.instance})
        if (!$opened.reading) {throw 'Map did not open'}
        Start-Sleep -Seconds 2
        $view=Invoke-GameAction story_view
        $view | ConvertTo-Json -Depth 6 | Set-Content "$case/view-$Label.json"
        if ($view.cue -cne $ids.PrismNote -or $ids.FoldRoute -cnotin $view.answers.id -or
            ($ids.CopyRoute -cin $view.answers.id) -ne ($Choice -ceq 'CopyRoute')) {throw "Wrong options at $Label"}
        if ($Choice -ceq 'CopyRoute') {
            Copy-Item -LiteralPath (Invoke-GameAction screenshot).files[0] -Destination "$case/note.png"
        }
        $null=Invoke-GameAction story_select @{dialog=$ids.WatchNote;cue=$ids.PrismNote;answer=$ids[$Choice]}
        Start-Sleep -Seconds 2
        $flag=Invoke-GameAction story_facts @{guids=@($ids.KnowsRoute)}
        if ($flag.facts[0].state.value -ne 1) {throw "Missing route at $Label"}
        Write-Host "Map $($note.instance) read=$Choice"
    }
    function Read-Cache($Label,[int]$Held,[bool]$Visible) {
        $result=Invoke-GameAction object_state $object
        $facts=Invoke-GameAction story_facts @{guids=@($ids.OldPrism,$ids.HasPrism,$ids.Played_PrismFound,$ids.Stocked_KeeperCache)}
        @{box=$result;story=$facts} | ConvertTo-Json -Depth 8 | Set-Content "$case/$Label.json"
        if ([bool]$result.inGame -ne $Visible -or $facts.facts[0].state -ne $Held -or
            $facts.facts[1].state.value -ne $Held -or $facts.facts[2].state.unlocked -ne [bool]$Held) {
            throw "State mismatch at $Label"
        }
        if ($Visible) {
            if (!$result.exists -or !$result.view -or !$result.instance -or !$facts.facts[3].state.unlocked -or
                @($result.contents).Count -ne (1-$Held) -or $result.available -ne (!$Held) -or
                (!$Held -and ($result.contents[0].guid -cne $ids.OldPrism -or $result.contents[0].count -ne 1))) {
                throw "Contents or interaction mismatch at $Label"
            }
        }
        Write-Host "$Label chest=$($result.instance) available=$($result.available) held=$Held visible=$Visible"
        $result
    }
    function Send-CampAnswer($key) {
        $who=@{instance=$actor.instance;dialog=$ids.CampDialog}
        $talk=if ($actor.travelling) {Invoke-GameAction companion_talk ($who+@{abilityGuid=$ids.TalkAbility})}
            else {Invoke-GameAction interact @{instance=$actor.instance}}
        if ($talk.dialog -cne $ids.CampDialog) {throw 'Missing personal dialogue'}
        $reply=Invoke-GameAction dialog_select ($who+@{cue=$ids.CampCue;answer=$ids[$key]})
        if ($reply.active) {throw "Unexpected conversation after $key"}
        Start-Sleep -Seconds 2
    }
    function Test-RoundTrip([string]$label,[int]$heldCount) {
        $originArea='6369196c9fe31304b8c17bea915d94c9'
        $next='019995543cfe2314793bb2898d8fe66f'
        $ways=Invoke-GameAction area_exits
        $ways | ConvertTo-Json -Depth 6 | Set-Content "$case/$label-exits.json"
        $out=$ways.exits | Where-Object destination -ceq $next | Sort-Object distance | Select-Object -First 1
        if (!$out -or $ways.from -cne $originArea) {throw 'Not at the expected Drezen stairs'}
        $null=Invoke-GameAction area_enter @{instance=$out.instance;destination=$next}
        Start-Sleep -Seconds 3
        if ((Invoke-GameAction object_state $object).exists -or (Invoke-GameAction object_state $stand).exists) {
            throw "Objects leaked into another area at $label"
        }
        $back=(Invoke-GameAction area_exits).exits |
            Where-Object {$_.entry -ceq '38c0d124cbb456740ac54b75e67fbb33' -and $_.destination -ceq $originArea} |
            Select-Object -First 1
        if (!$back) {throw 'Missing return stairs'}
        $null=Invoke-GameAction area_return @{instance=$back.instance;destination=$originArea}
        Start-Sleep -Seconds 3
        $returned=Read-Cache $label $heldCount $true
        if ($returned.instance -cne $chest.instance) {throw 'Lost the original chest on return'}
        Read-MapNote $label $true FoldRoute
    }
    Start-Sleep -Seconds 2
    if ($Step -eq 'setup') {
        $null=Read-Cache absent 0 $false
        Read-MapNote absent $false
        $npc=(Invoke-GameAction pfkit_control @{operation='units'}).units | Where-Object guid -ceq $ids.MeetingNpc
        if (@($npc).Count -ne 1) {throw 'Expected one introduction'}
        Save-ModelPreview $npc @(0,90,180) 'meeting'
        $who=@{instance=$npc.instance;dialog=$ids.Dialog}
        $talk=Invoke-GameAction interact @{instance=$npc.instance}
        if ($talk.dialog -cne $ids.Dialog) {throw 'Missing introduction'}
        $null=Invoke-GameAction dialog_select ($who+@{cue=$ids.Greeting;answer=$ids.Join})
        Start-Sleep -Seconds 3
    }
    $actor=(Read-Game party_state).roster | Where-Object originalGuid -ceq $ids.Companion
    if (@($actor).Count -ne 1 -or ($ExpectedInstance -and $actor.instance -cne $ExpectedInstance)) {throw 'Wrong actor'}
    $actor.instance | Set-Content "$case/instance.id"
    if ($Step -in 'setup','reload') { Save-ModelPreview $actor @(0,90,180) }
    $held=[int]($Step -in 'reload','reserve','leave')
    $chest=Read-Cache before $held $true
    $target=$object+@{instance=$chest.instance}
    function Set-Prism([string]$mode,[bool]$change) {
        $result=Invoke-GameAction ability_toggle @{instance=$actor.instance;abilityGuid=$prism;desiredState=$mode}
        $result | ConvertTo-Json -Compress | Add-Content "$case/light.jsonl"
        if ($result.buffGuid -cne $ids.PrismBuff -or $result.hasBuff -ne ($mode -eq 'on') -or
            $result.isOn -ne ($mode -eq 'on') -or $result.changed -ne $change) {throw "Unexpected prism state $mode"}
        $result.perception
    }
    if ($Step -in 'setup','trip') {Read-MapNote hired $true CopyRoute}
    if ($Step -eq 'trip') {Test-RoundTrip closed 0}
    if ($Step -in 'take','trip') {
        if ($prism) {
            $reason=Invoke-GameAction ability_toggle @{instance=$actor.instance;abilityGuid=$prism;desiredState='on'} blocked
            if ($reason -cne 'ability_unavailable') {throw "Expected item restriction, got $reason"}
        }
        $null=Invoke-GameAction camera_zoom @{distance=0.87}
        $shots=Invoke-GameAction screenshot_turntable @{instance=$actor.instance;angles=@(0,120,240)}
        for ($i=0;$i -lt 3;$i++) {Copy-Item -LiteralPath $shots.files[$i] -Destination "$case/camp-$i.png"}
        $null=Invoke-GameAction camera_reset
        $null=Read-Cache returned 0 $true
        Invoke-GameAction object_state $stand | ConvertTo-Json -Depth 8 | Set-Content "$case/stand.json"
        $opened=Invoke-GameAction object_use $target
        if (!$opened.open -or !$opened.viewed) {throw 'Chest did not open'}
        Start-Sleep -Seconds 2
        Copy-Item -LiteralPath (Invoke-GameAction screenshot).files[0] -Destination "$case/loot.png"
        $null=Invoke-GameAction object_loot $target
        Start-Sleep -Seconds 3
        $held=1
        if ($prism) {
            $baseScore=Set-Prism off $false
            if ((Set-Prism on $true) -ne ($baseScore+2) -or (Set-Prism on $false) -ne ($baseScore+2) -or
                (Set-Prism off $true) -ne $baseScore -or (Set-Prism on $true) -ne ($baseScore+2)) {throw 'Wrong stat bonus'}
            $used=Invoke-GameAction story_facts @{guids=@($ids.PrismLit)}
            if ($used.facts[0].state.value -ne 1) {throw 'Missing first activation'}
        }
    }
    if ($held) {
        if ($Step -eq 'trip') {Test-RoundTrip emptied 1}
        $null=Invoke-GameAction object_use $target blocked
        $after=Read-Cache empty 1 $true
        if ($after.instance -cne $chest.instance -or !$after.viewed) {throw 'Chest was replaced'}
    }
    if ($Step -eq 'reserve') {
        Send-CampAnswer StandDown
        $null=Read-Cache reserve 1 $true
        if ($prism) {$null=Set-Prism off $false}
        Read-MapNote reserve $true FoldRoute
    }
    if ($Step -eq 'reload') {
        if ($prism) {$null=Set-Prism on $false}
        Read-MapNote reload $true FoldRoute
    }
    if ($Step -eq 'leave') {
        Send-CampAnswer Farewell
        $null=Invoke-GameAction object_use $target blocked
        $null=Read-Cache hidden 1 $false
        Read-MapNote hidden $false
    }
    Save-GameCopy
}

# Drive only through interaction, visible choices, level state and native saves.
param(
    [Parameter(Mandatory)][string]$SaveId,
    [Parameter(Mandatory)][string]$Package,
    [Parameter(Mandatory)][string]$ExpectedInstance,
    [ValidateSet('start','guide','watch','failure','romance','friend','ashes','skill')][string]$Step='start',
    [string]$Manifest="$PSScriptRoot/../recipes/lantern/LanternWarden.companion.json"
)
$ErrorActionPreference='Stop'
$data=Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json
$quest=(Get-Content -LiteralPath (Join-Path (Split-Path $Manifest) $data.story) -Raw | ConvertFrom-Json).quests.KeeperQuest
$registry=Get-Content -LiteralPath (Join-Path (Split-Path $Manifest) $data.registry) -Raw | ConvertFrom-Json
$ids=@{}
foreach ($node in $registry.objects) {$ids[$node.key]=$node.guid}
if ((Get-Content -LiteralPath "$Package/Info.json" -Raw | ConvertFrom-Json).Id -cne $registry.owner) {throw 'Wrong package'}
& "$PSScriptRoot/CompanionRun.ps1" -SaveId $SaveId -Package $Package -Scenario {
    Start-Sleep -Seconds 2
    $actor=(Read-Game party_state).roster | Where-Object originalGuid -ceq $ids.Companion
    if (@($actor).Count -ne 1 -or $actor.instance -cne $ExpectedInstance -or
        (!$actor.travelling -and $actor.role -ne 'reserve')) {throw 'Wrong party'}
    $actor.instance | Set-Content "$case/instance.id"
    $target=@{instance=$actor.instance;dialog=$ids.CampDialog}
    if ($Step -in 'guide','failure') {Save-ModelPreview $actor @(0)}

    function Assert-Story($Label,[hashtable]$Expected) {
        $wanted=@('KeeperQuest','ReadMark','FindLens','DecideLight','Refuge','Signal','Ashes','Trust','Bond','Lens','BeaconFate','Companion')
        $wanted+=@($Expected.Keys | Where-Object {$_ -notin $wanted})
        $snapshot=Invoke-GameAction story_facts @{guids=@($wanted | ForEach-Object {$ids[$_]})}
        $snapshot | ConvertTo-Json -Depth 9 | Set-Content "$case/$Label.json"
        $journal=($snapshot.facts | Where-Object id -ceq $ids.KeeperQuest).journal
        $lang=if ($journal.title -ceq $quest.title.ru) {'ru'} else {'en'}
        if ($journal.group -cne 'CompanionQuests' -or $journal.title -cne $quest.title.$lang -or
            $journal.description -cne $quest.description.$lang -or $journal.completion -cne $quest.completion.$lang) {
            throw "$Label quest journal mismatch"
        }
        foreach ($goal in $quest.objectives.PSObject.Properties) {
            $entry=($snapshot.facts | Where-Object id -ceq $ids[$goal.Name]).journal
            if ($entry.title -cne $goal.Value.title.$lang -or $entry.final -ne [bool]$goal.Value.final) {
                throw "$Label journal mismatch for $($goal.Name)"
            }
        }
        foreach ($key in $Expected.Keys) {
            $fact=$snapshot.facts | Where-Object id -ceq $ids[$key]
            if (!$fact.kind -or $null -eq $fact.state) {throw "$Label missing fact $key"}
            $value=if ($key -clike 'Played_*') {[int]$fact.state.unlocked}
                elseif ($fact.kind -eq 'BlueprintUnlockableFlag') {$fact.state.value} else {$fact.state}
            if ($value -cne $Expected[$key]) {throw "$Label $key expected $($Expected[$key]), got $value"}
        }
        Write-Host "$Label verified · $($snapshot.money) gold"
        $snapshot
    }

    function Invoke-Conversation([string[]]$Path,[string[]]$Visible=@(),[string[]]$Hidden=@()) {
        $talk=if ($actor.travelling) {Invoke-GameAction companion_talk ($target+@{abilityGuid=$ids.TalkAbility})}
            else {Invoke-GameAction interact @{instance=$actor.instance}}
        if ($talk.dialog -cne $ids.CampDialog) {throw 'No personal dialogue'}
        $state=Invoke-GameAction dialog_state $target
        if ($state.cue -cne $ids.CampCue) {throw "Wrong opening cue $($state.cue)"}
        foreach ($key in $Path) {
            $state | ConvertTo-Json -Depth 6 -Compress | Add-Content "$case/dialogues.jsonl"
            if ($key -in 'ShadeLantern','HoldBright') {
                $other=(Read-Game party_state).roster | Where-Object originalGuid -ceq '54be53f0b35bf3c4592a97ae335fe765'
                if (!$other.instance -or $state.speaker -cne $other.instance -or $state.cue -cne $ids.SeelahOrders -or
                    $ids.ShadeLantern -cnotin $state.answers -or $ids.HoldBright -cnotin $state.answers) {throw 'Seelah interjection missing'}
                Start-Sleep -Seconds 2
                Copy-Item -LiteralPath (Invoke-GameAction screenshot).files[0] -Destination "$case/SeelahOrders.png"
            }
            if ($key -ceq $Path[-1]) {
                foreach ($test in $Visible) {if ($ids[$test] -cnotin $state.answers) {throw "Expected $test before $key"}}
                foreach ($test in $Hidden) {if ($ids[$test] -cin $state.answers) {throw "Unexpected $test before $key"}}
            }
            if (!$state.active -or $ids[$key] -cnotin $state.answers) {throw "Missing choice $key at $($state.cue)"}
            $state=Invoke-GameAction dialog_select ($target+@{cue=$state.cue;answer=$ids[$key]})
            Write-Host "Selected $key"
        }
        if ($state.active) {throw "Unfinished conversation $Path"}
        Start-Sleep -Milliseconds 550
    }

    if ($Step -eq 'start') {
        $null=Assert-Story before @{KeeperQuest='None';Trust=0;Bond=0}
        Invoke-Conversation Personal,Later -Visible Support,Blame -Hidden Friendship,Confess,Reconcile,AskWings
        Invoke-Conversation AskFire,AcceptWatch
        $null=Assert-Story accepted @{KeeperQuest='Started';ReadMark='Started';Trust=1;AcceptWatch=$true}
        Invoke-Conversation Later -Visible AskMap,ReadRunes -Hidden AskFire,LendGlass
        Invoke-Conversation Personal,Support -Visible Friendship -Hidden Confess
        $threshold=Assert-Story threshold @{Trust=2;Bond=0;Played_Support=1}
        if ($threshold.chapter -eq 6) {
            Invoke-Conversation Personal,AskWings,ShadeLantern,Later
            $null=Assert-Story wings @{SeelahOrders=$true;MiraShade=$true;ShadeLantern=$true;HoldBright=$false}
        } elseif ($threshold.chapter -eq 0) {
            $null=Assert-Story near @{Played_BeaconCave=1}
        }
        Invoke-Conversation Personal,Later -Visible Friendship,Confess -Hidden Support,Reconcile,AskWings
    } elseif ($Step -in 'romance','friend','ashes') {
        $goal=@{romance='Refuge';friend='Signal';ashes='Ashes'}[$Step]
        $end=if ($Step -eq 'ashes') {'Failed'} else {'Completed'}
        $bond=@{romance=6;friend=3;ashes=1}[$Step]
        $facts=Assert-Story reload @{KeeperQuest=$end; $goal=$end;Bond=$bond}
        Invoke-Conversation Later -Hidden AskFire,ReadRunes,LendGlass,Decide
        Invoke-Conversation Personal,Later -Hidden Confess,Reconcile,Support
        $after=Assert-Story unchanged @{KeeperQuest=$end;Bond=$bond}
        if ($after.money -ne $facts.money) {throw 'Repeated reward'}
        return
    } else {
        $prior=Assert-Story resumed @{KeeperQuest='Started';ReadMark='Started';Trust=2;Bond=0;Played_Support=1}
        if ($Step -eq 'failure') {
            Invoke-Conversation Personal,Blame
            $null=Assert-Story conflict @{Trust=1;Bond=4}
            Invoke-Conversation Personal,Forgive -Hidden Friendship,Confess
            Invoke-Conversation Personal,Friendship
            $null=Assert-Story friendship @{Trust=2;Bond=1}
        }
        if ($Step -in 'skill','watch') {
            Invoke-Conversation ReadRunes,Later
            $roll=Assert-Story roll @{ReadRunes=$true}
            $read=$roll.facts | Where-Object id -ceq $ids.ReadMark
            if ($read.state -eq 'Started') {Invoke-Conversation AskMap,Later}
        } else {Invoke-Conversation AskMap,Later}
        $null=Assert-Story mapped @{ReadMark='Completed';FindLens='Started';KeeperQuest='Started'}
        if ($Step -ne 'skill') {
            Invoke-Conversation LendGlass
            $null=Assert-Story lens @{FindLens='Completed';DecideLight='Started';Lens=1}
            $choice=@{guide='Guide';watch='Watch';failure='Snuff'}[$Step]
            Invoke-Conversation Decide,$choice -Visible Guide,Watch,Snuff
            $goal=@{guide='Refuge';watch='Signal';failure='Ashes'}[$Step]
            $end=if ($Step -eq 'failure') {'Failed'} else {'Completed'}
            $expected=@{KeeperQuest=$end;DecideLight='Completed';$goal=$end}
            foreach ($other in 'Refuge','Signal','Ashes') {if ($other -cne $goal) {$expected[$other]='None'}}
            $done=Assert-Story finished $expected
            $reward=$done.money-$prior.money
            if (($Step -eq 'failure' -and $reward -ne 0) -or ($Step -ne 'failure' -and $reward -le 0)) {throw "Reward $reward"}
            Write-Host "Reward $reward"
            Invoke-Conversation Later -Hidden AskFire,ReadRunes,LendGlass,Decide
            if ($Step -eq 'guide') {
                Invoke-Conversation Personal,Confess
                $null=Assert-Story love @{Bond=2}
                Invoke-Conversation Personal,Part -Hidden Reconcile
                $null=Assert-Story broken @{Bond=5}
                Invoke-Conversation Personal,Reconcile -Hidden Confess
                $null=Assert-Story reconciled @{Bond=6}
                Invoke-Conversation Personal,Later -Hidden Reconcile,Part,Confess
                $null=Assert-Story oath @{Played_BeaconOath=[int]$actor.travelling}
            } elseif ($Step -eq 'watch') {
                Invoke-Conversation Personal,Friendship
                Invoke-Conversation Personal,RefuseLove
                $null=Assert-Story declined @{Bond=3}
            } else {
                Invoke-Conversation Personal,Later -Hidden Confess,Reconcile
                $null=Assert-Story lost @{Trust=0;Bond=1}
            }
        }
    }
    Save-GameCopy
}

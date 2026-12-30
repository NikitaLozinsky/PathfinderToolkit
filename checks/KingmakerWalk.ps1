# Dot-source after KingmakerSession.ps1. Inputs and expected cues come from the KM story graph.
$walkDialog='3b3494309e81a3e489767449ed22d2f9'
$walkZone='0e7f32907320d5046931ed0691be7b4e'
$walkStart='c79a588f2a4cdaa4aa6632f24d09009a'
$walkInvite='402b7088924e01a4bb84749c9316ba27'
$walkLeave='884e35b725dcce947abf0874b6489cbe'
$walkFlirt='e09027d8ad65cc5428715708888e6f02'
$walkRoom='e9b257dfc38b3da4e9cb0ba7d5f225cf'
$walkSecret='4e6146973ade9934c82b34d33ace656c'
$walkCounter='5a996f65c447d52489ffc0e0c0ab5ba9','351b1ca1dc38952429ad4e606dbbb744','4a9c0e6d8787c984c900d5f2eae23067'
$walkFlag='01a6d243674285f43a7bba485f8b3700'
$walkFirstList='15148135ec1d38e4bb5343407fb199e7'
$walkSecondList='b0e974f5d5aa13a469162e3aa75a82e7'
$diskObjective='d61b68544298c4a46986554e65498664'
$walkBlock='6c4352309b7095e4aa4e0b9d04fb668a'
$twinsDialog='cc84ee93d2f328c48a7747e7e8e8a234'
$twinsOffer='513cdc5f931714c45b288beed47871da'
$twinsExit='d089f72601c0c5749beb9cf34d37ac66'
$twinsList='32b41d72ba9f2c8418600c69e8e9167f'
$twinsReply='bf44c18352a326542bcb4f5aaa1a105c'
$twinsGoodbye='e0524f8d597a820498de1ff91637debb'
$walkNoDialog='ffe624196181ab44e93b9408834b8a43'
$stairsDown='701b008c59927bb44959b88e3d1e0fa3'
$leaveHouse='0d023b445bb2d234c9d0631123e8437f'
$enterHouse='aa795a9ca0fa9304d8fe28b1ec682a2e'
$stairsUp='8e5021de559a44d459b7eec54094d47f'
$walkFacts=$walkCounter+@('300a2b47e93b7404fb87758da60360a7','b06473f2499aca84facbf56e2bb9a8e3',$walkFlag,$walkStart,$walkDialog,$walkLeave,$walkInvite,$walkFlirt,$walkFirstList,
    $walkSecondList,$diskObjective,$walkBlock,$walkRoom,$walkSecret,'4e8c3b0cf972c90438de318c30e36e6b',
    '7a9dbf7baedf0f24c9b186e51fb0415e','3a3b72ea745996846b4b9aa7eb732773','8035bf0adfa6b1f48be550de727fea8e',$twinsOffer,$walkNoDialog,$twinsExit)

function Get-KmFacts([string[]]$Ids=$walkFacts,[string]$Zone=$walkZone) {
    Assert-KmActive
    $r=Send-Km inspect "story|$($Ids -join ',')|$Zone"
    if ($r.state -ne 'area_ready' -or $r.gameId -cne $slot.gameId -or $r.heroId -cne $slot.hero -or
        $r.area -cne $slot.area -or !$r.control) {throw "Unexpected area, player or status: $($r.reason) $($r.area)"}
    $s=$r.control|ConvertFrom-Json
    if ($s.preset -cne $slot.preset -or $s.campaign -cne $slot.campaign) {throw 'Unexpected campaign'}
    $s
}

function Invoke-KmAnswer($Cue,$Pick) {
    $cmd=if ($Pick) {'dialog_select'} else {'dialog_state'}
    $a="$($slot.area)|$([guid]::NewGuid().ToString('N'))"
    if ($Pick) {
        if (!$Cue.active -or !$Cue.cue -or !$Cue.dialog -or $Pick -notin @($Cue.answers|Where-Object available).guid) {
            throw "Answer unavailable: $Pick"
        }
        $a+="|$($Cue.dialog)|$($Cue.cue)|$Pick"
    }
    $deadline=[datetime]::UtcNow.AddSeconds(90)
    do {
        Assert-KmActive
        $r=Send-Km $cmd $a
        if ($r.state -eq 'area_ready') {
            if ($r.area -cne $slot.area -or $r.gameId -cne $slot.gameId -or !$r.control) {throw "Scene changed: $($r.area)"}
            $next=$r.control|ConvertFrom-Json
            if ($next.status -notin 'running','ok','closed') {throw "Dialog error: $($next.status) $($next.reason)"}
            if ($next.status -ne 'running') {
                if ($Pick -and $next.selected -cne $Pick) {throw "Lost choice $Pick"}
                return $next
            }
        } elseif ($r.state -notin 'timeout','busy','connecting','loading') {throw "Cannot confirm $cmd"}
        Start-Sleep -Milliseconds 450
    } while ([datetime]::UtcNow -lt $deadline)
    throw "Dialog deadline: $cmd $a"
}

function Complete-KmWalk([ValidateSet('Farewell','Flirt','Decline','SecretRefusal')][string]$Choice) {
    $cue=Invoke-KmAnswer
    if ($cue.cue -cne $walkStart -or $cue.dialog -cne $walkDialog) {throw "Not at the first cue: $($cue.cue)"}
    $beforeSave=Send-Km save
    if ($beforeSave.state -ne 'blocked' -or $beforeSave.reason -ne 'dialog_active') {throw 'Save must be refused in dialog'}
    $wanted=@($walkInvite)
    if ($Choice -eq 'Farewell') {$wanted+=$walkLeave}
    elseif ($Choice -eq 'Decline') {$wanted+=@($walkFlirt,'300a2b47e93b7404fb87758da60360a7')}
    else {
        $wanted+=@($walkFlirt,$walkRoom)
        if ($Choice -eq 'Flirt') {$wanted+=$walkSecret} else {$wanted+='b06473f2499aca84facbf56e2bb9a8e3'}
    }
    $decisions=@()
    for ($i=0;$i -lt 27;$i++) {
        if (!$cue.active) {
            if ($decisions.Count -eq $wanted.Count) {break}
            if ($decisions[-1].selected -ne $walkRoom) {throw 'Dialog ended before expected choice'}
            $end=[datetime]::UtcNow.AddSeconds(80)
            do {
                Start-Sleep -Milliseconds 700
                $cue=Invoke-KmAnswer
            } while (!$cue.active -and [datetime]::UtcNow -lt $end)
            if ($cue.cue -ne '4e8c3b0cf972c90438de318c30e36e6b') {throw "Unexpected room cue: $($cue.cue)"}
        }
        if ($cue.dialog -cne $walkDialog) {throw "Unexpected dialog: $($cue.dialog)"}
        $options=@($cue.answers|Where-Object available)
        if ($options.Count -eq 1 -and $options[0].kind -in 'continue','exit') {$pick=$options[0].guid}
        else {
            $idx=$decisions.Count
            $pick=$wanted[$idx]
            $list=@($walkFirstList,$walkSecondList,'3c4e86523bef4654aa21d0bacf1b1265','2cb7eeec17cf4834fbc0ed58db4e8ab2')[$idx]
            $alt=@($walkLeave,$walkLeave,'300a2b47e93b7404fb87758da60360a7','b06473f2499aca84facbf56e2bb9a8e3')[$idx]
            $good=@($walkInvite,$walkFlirt,$walkRoom,$walkSecret)[$idx]
            if (!$pick -or $list -notin $cue.lists -or $alt -notin $options.guid -or $good -notin $options.guid) {
                throw "Wrong list or alternatives at $($cue.cue): $($options.guid)"
            }
            $decisions+=@([ordered]@{cue=$cue.cue;list=$list;available=@($options.guid);selected=$pick})
        }
        $cue=Invoke-KmAnswer $cue $pick
    }
    if ($cue.active -or $decisions.Count -ne $wanted.Count) {throw 'Incomplete walk'}
    $end=[datetime]::UtcNow.AddSeconds(90)
    do {
        Assert-KmActive
        Start-Sleep -Seconds 1
        $r=Send-Km status
        if ($r.state -eq 'area_ready' -and $r.area -ne $slot.area) {throw "Unexpected destination $($r.area)"}
        if ($r.mode -eq 'Dialog') {throw 'Unexpected new dialog'}
    } while (($r.mode -ne 'Default' -or $r.loadingScreen -or $r.paused) -and [datetime]::UtcNow -lt $end)
    $facts=Get-KmFacts
    if (!$facts.canSave -or $facts.dialog -or $facts.scheduled -or $facts.moving) {throw 'Walk not finished'}
    $target=if ($Choice -eq 'Flirt') {60} else {-1}
    if (@($walkCounter|Where-Object {$facts.facts.$_ -ne $target}).Count -or
        @($wanted|Where-Object {!$facts.facts.$_}).Count) {throw "Unexpected history or counter after $Choice"}
    [ordered]@{choice=$Choice;decisions=$decisions;after=$facts}
}

function Get-KmWalkEligibility($State) {
    $f=$State.facts
    if (!$f -or $null -eq $State.activeZones -or $State.activeZones -gt 1 -or
        $null -eq $f.$walkStart -or $null -eq $f.$walkBlock -or !$f.$diskObjective -or
        $null -eq $f.($walkCounter[0])) {return 'unknown'}
    if ($f.($walkCounter[0]) -lt 0 -or $f.$walkBlock -or $f.$walkStart) {return 'blocked'}
    if ($State.dialog -or $State.scheduled -or $State.moving -or $State.inside -or
        $f.($walkCounter[0]) -lt 20 -or $f.($walkCounter[0]) -gt 100 -or $f.$diskObjective -ne 'Completed' -or
        $null -eq $f.$walkFlag -or $State.activeZones -ne 1) {return 'waiting'}
    if ($null -eq $State.distance -or $null -eq $State.inside) {return 'unknown'}
    'ready'
}

function Invoke-KmWalk([ValidateSet('Farewell','Flirt','Decline','SecretRefusal','Blocked')][string]$Choice) {
    if ($slot.area -cne '0eed7a8820af0c549a7eee0a6bd1feb9' -or $slot.campaign -cne 'None') {
        throw "Expected CapitalSquareVillage, got $($slot.area)"
    }
    $start=Get-KmFacts
    $eligibility=Get-KmWalkEligibility $start
    Write-Host "Walk $eligibility, zones=$($start.activeZones), distance=$($start.distance)"
    $action=[guid]::NewGuid().ToString('N')
    $argsMove="$($slot.area)|$action|$walkZone"
    if ($Choice -eq 'Blocked') {
        if ($eligibility -ne 'blocked' -or !$start.facts.$walkLeave -or $start.dialog -or $start.scheduled -or
            $start.activeZones -ne 0 -or @($walkCounter|Where-Object {$start.facts.$_ -ne -1}).Count) {
            throw 'Missing refusal evidence'
        }
        $refused=Send-Km story_move $argsMove
        if ($refused.reason -ne 'zone_unavailable' -or $refused.state -ne 'blocked' -or (Invoke-KmAnswer).active) {
            throw 'Unexpected scene after refusal'
        }
        return [ordered]@{eligibility=$eligibility;start=$start;reason=$refused.reason}
    }
    if ($eligibility -ne 'ready' -or $start.facts.$walkInvite -or $start.facts.$walkFlirt -or $start.facts.$walkLeave) {
        throw "Walk unavailable: $eligibility"
    }
    $expires=[datetime]::UtcNow.AddSeconds(90)
    do {
        Assert-KmActive
        $r=Send-Km story_move $argsMove
        if ($r.state -eq 'area_ready') {
            if ($r.area -cne $slot.area -or $r.gameId -cne $slot.gameId -or !$r.control) {throw 'Lost walk context'}
            $step=$r.control|ConvertFrom-Json
            if ($step.actionId -cne $action) {throw 'Lost movement request'}
            if ($step.dialog) {
                if ($step.dialog -cne $walkDialog) {throw "Unexpected dialog $($step.dialog)"}
                if ($step.cue) {break}
            }
        } elseif ($r.state -notin 'timeout','busy','connecting') {throw "Walk failed: $($r.state) $($r.reason)"}
        Start-Sleep -Milliseconds 750
    } while ([datetime]::UtcNow -lt $expires)
    if ($step.dialog -cne $walkDialog -or $step.cue -cne $walkStart) {throw "Walk stopped at $($step.cue) $($step.moveResult)"}
    Write-Host "PASS natural dialog $walkDialog at $walkStart"
    $walk=Complete-KmWalk $Choice
    $walk.start=$start
    $walk.action=$action
    $walk
}

function Test-KmWalkReload([bool]$Flirt) {
    $state=Get-KmFacts -Zone $twinsDialog
    $f=$state.facts
    $expected=if ($Flirt) {60} else {-1}
    foreach ($id in $walkCounter) {
        if ($f.$id -ne $expected -or $slot.flags[$id] -ne $expected) {throw "Wrong romance value: $id"}
    }
    foreach ($id in $walkInvite,$walkFlirt,$walkLeave,$walkRoom,$walkSecret) {
        $chosen=($id -eq $walkInvite -or (($id -ne $walkLeave) -eq $Flirt))
        if ($f.$id -ne $chosen -or ($id -in $slot.answers) -ne $chosen) {throw "Wrong answer: $id"}
    }
    foreach ($id in $walkStart,'8035bf0adfa6b1f48be550de727fea8e','4e8c3b0cf972c90438de318c30e36e6b','7a9dbf7baedf0f24c9b186e51fb0415e') {
        $shown=$id -eq $walkStart -or $Flirt
        if ($f.$id -ne $shown -or ($id -in $slot.cues) -ne $shown) {throw "Wrong cue: $id"}
    }
    if (!$f.$walkDialog -or !$f.$walkFirstList -or !$f.$walkSecondList -or $walkSecondList -notin $slot.lists -or
        $null -ne $f.$walkFlag -or $state.offerAllowed -ne $Flirt -or $state.dialog -or $state.scheduled) {
        throw 'Wrong history or next invitation conditions'
    }
    Write-Host "PASS cold reload: $expected, offer=$($state.offerAllowed), speakers=$($state.speakers.Count)"
    $state
}

function Assert-KmChoice($Rows,$Events,$List,$Selected,$Alternative,$Dialog=$walkDialog,[switch]$Hidden) {
    $choices=@($Rows|Where-Object {$_.kind -eq 'choice' -and $_.dialog -eq $Dialog -and $List -in $_.lists})
    if ($choices.Count -ne 1 -or $choices[0].answer -cne $Selected) {throw "Missing or wrong choice at $List"}
    $choice=$choices[0]
    $seen=$Events|Where-Object {$_.frame -le $choice.frame -and $_.control -like '{*' -and
        $_.command -in 'dialog_state','dialog_select'}|ForEach-Object {$_.control|ConvertFrom-Json}|
        Where-Object {$_.active -and $_.dialog -eq $Dialog -and $_.cue -eq $choice.cue -and $List -in $_.lists -and $_.status -eq 'ok'}|
        Select-Object -Last 1
    $available=@($seen.answers|Where-Object available|ForEach-Object guid)
    if ($Selected -notin $available -or ($Hidden -and $Alternative -in $seen.answers.guid) -or
        (!$Hidden -and $Alternative -notin $available)) {throw "Unconfirmed alternatives at $List"}
    [ordered]@{list=$List;cue=$choice.cue;seq=$choice.seq;frame=$choice.frame;available=$available;selected=$Selected}
}

function Confirm-KmBranch([string]$Base,[string]$Branch,[string]$Cold,[bool]$Flirt) {
    if ($Base -cnotmatch '^[A-F0-9]{64}\z' -or $Branch -cnotmatch '^[a-f0-9]{32}\z' -or $Cold -cnotmatch '^[a-f0-9]{32}\z') {
        throw 'Expected base SHA256 and two session IDs'
    }
    $dir="$work/$Branch"
    $live=Get-Content "$dir/run.json" -Raw|ConvertFrom-Json
    $reload=Get-Content "$work/$Cold/run.json" -Raw|ConvertFrom-Json
    if ($live.saveId -cne $Base -or $live.key -cne $Branch -or $reload.key -cne $Cold -or $live.process -eq $reload.process -or
        !$live.kmStory -or !$reload.kmStory -or $live.kmCampaign -cne 'None' -or $reload.kmCampaign -cne 'None' -or
        $reload.saveId -cnotmatch '^[A-F0-9]{64}\z' -or $reload.saveId -ceq $Base) {throw 'Wrong base or reload'}
    $events=@(Get-Content "$dir/events.jsonl"|ConvertFrom-Json)
    if ($events|Where-Object {$_.pid -ne $live.process}) {throw 'Mixed session events'}
    $saved=@($events|Where-Object state -eq 'saved'|Select-Object -ExpandProperty output -Unique)
    $output=$reload.saveId
    if (@(Get-ChildItem "$dir/$Branch" -File -Filter '*.zks').Count -ne 2 -or
        $saved.Count -ne 1 -or $saved[0] -cnotmatch '^Manual_\d+_PFKITRESULT(?:_1)?\.zks\z' -or
        (Get-FileHash "$dir/$Branch/Manual_1_PFKIT.zks").Hash -cne $Base -or
        (Get-FileHash "$dir/$Branch/$($saved[0])").Hash -cne $output -or
        (Get-FileHash "$work/$Cold/$Cold/Manual_1_PFKIT.zks").Hash -cne $output) {throw 'Unrelated save or input'}
    $timeline=node "$PSScriptRoot/../src/Metadata/timeline.cjs" KM $Branch 0 $output|ConvertFrom-Json
    if ($LASTEXITCODE -or !$timeline.archived -or $timeline.lab -or $timeline.gaps.Count -or
        $timeline.comparison.source -ne $Base -or $timeline.comparison.reference -ne $output) {throw 'Incomplete or staged session'}
    $rows=$timeline.observations
    $cue=$rows|Where-Object {$_.kind -eq 'cue' -and $_.guid -eq $walkStart}|Select-Object -First 1
    $starts=@($rows|Where-Object kind -eq 'save_start')
    $ends=@($rows|Where-Object kind -eq 'save_end')
    if (!$cue -or !($events|Where-Object {$_.command -eq 'story_move' -and $_.state -eq 'area_ready' -and $_.frame -le $cue.frame}) -or
        $starts.Count -ne 1 -or $ends.Count -ne 1 -or $starts[0].seq -ge $ends[0].seq) {throw 'Missing movement, first cue or unique write'}
    $both=@(Assert-KmChoice $rows $events $walkFirstList $walkInvite $walkLeave)
    if ($Flirt) {$both+=Assert-KmChoice $rows $events $walkSecondList $walkFlirt $walkLeave}
    else {$both+=Assert-KmChoice $rows $events $walkSecondList $walkLeave $walkFlirt}
    if ($cue.seq -ge $both[0].seq -or $both[0].seq -ge $both[1].seq -or $both[1].seq -ge $starts[0].seq -or
        ($rows|Where-Object {$_.kind -eq 'gap' -and $_.seq -gt $cue.seq -and $_.seq -lt $both[1].seq})) {
        throw 'Choice order or gap'
    }
    $coldLog=node "$PSScriptRoot/../src/Metadata/timeline.cjs" KM $Cold|ConvertFrom-Json
    if ($LASTEXITCODE -or !$coldLog.archived -or $coldLog.lab -or $coldLog.gaps.Count -or
        !($coldLog.observations|Where-Object kind -eq 'load_end') -or ($coldLog.observations|Where-Object kind -eq 'save_start')) {
        throw 'Incomplete or staged cold load'
    }
    $coldEvents=@(Get-Content "$work/$Cold/events.jsonl"|ConvertFrom-Json)
    if ($coldEvents|Where-Object {$_.pid -ne $reload.process}) {throw 'Mixed cold session events'}
    $next=if ($Flirt) {Assert-KmChoice $coldLog.observations $coldEvents $twinsList $twinsOffer $twinsExit $twinsDialog}
          else {Assert-KmChoice $coldLog.observations $coldEvents $twinsList $twinsExit $twinsOffer $twinsDialog -Hidden}
    $reply=$coldLog.observations|Where-Object {$_.kind -eq 'cue' -and $_.dialog -eq $twinsDialog -and $_.seq -gt $next.seq}|Select-Object -First 1
    $expectedReply=if ($Flirt) {$twinsReply} else {$twinsGoodbye}
    if ($reply.guid -cne $expectedReply -or
        !($coldEvents|Where-Object {$_.command -eq 'story_move' -and $_.state -eq 'area_ready' -and $_.frame -le $next.frame -and $_.control -like "*$twinsDialog*"})) {
        throw 'Missing natural interaction or follow-up reply'
    }
    $snapshots=@($coldEvents|Where-Object {
        $_.command -eq 'inspect' -and $_.state -eq 'area_ready' -and $_.control -like '{*'
    }|ForEach-Object {$_.control|ConvertFrom-Json}|Where-Object {$null -ne $_.facts.$walkSecondList})
    $check=$snapshots[0]
    $after=$snapshots[-1]
    if ($snapshots.Count -lt 2 -or !$after.facts.($next.selected) -or $after.dialog -or $after.scheduled -or
        ($Flirt -and $null -eq $after.facts.$walkNoDialog)) {throw 'Unconfirmed end of the follow-up'}
    $expected=if ($Flirt) {60} else {-1}
    foreach ($id in $walkCounter) {
        $delta=$timeline.comparison.checks|Where-Object guid -eq $id
        if (!$delta.matches -or $delta.actual -ne $expected -or $check.facts.$id -ne $expected) {throw "Unverified change $id"}
    }
    if ($check.offerAllowed -ne $Flirt -or $check.facts.$walkLeave -ne (!$Flirt) -or
        $check.facts.$walkFlirt -ne $Flirt -or !$check.facts.$walkInvite -or !$check.facts.$walkSecondList) {throw 'Reload missing history or follow-up'}
    [pscustomobject]@{source=$Base;session=$Branch;process=$live.process;started=$live.start;reload=$Cold;result=$output;choices=$both;followup=$next;reply=$reply.guid;nextOffer=$check.offerAllowed;
        gaps=@($rows|Where-Object kind -eq 'gap'|Select-Object seq,value)}
}

function Invoke-KmFollowup([bool]$Flirt) {
    $loaded=Test-KmWalkReload $Flirt
    $at=$loaded
    if ($null -ne $loaded.facts.$walkNoDialog) {
        if ($loaded.exits|Where-Object {$_.id -eq $stairsDown -and !$_.fog}) {$at=Invoke-KmDoor $stairsDown}
        $at=Invoke-KmDoor $leaveHouse
        if ($null -ne $at.facts.$walkNoDialog) {throw 'Conversation still blocked after leaving'}
    }
    if ($at.exits|Where-Object {$_.id -eq $enterHouse -and !$_.fog}) {
        $at=Invoke-KmDoor $enterHouse
    } elseif (!$at.speakers.Count -and !($at.exits|Where-Object {!$_.fog})) {
        $null=Invoke-KmDoor $enterHouse -Approach
        $at=Invoke-KmDoor $enterHouse
    }
    if (!$at.speakers.Count -and ($at.exits|Where-Object {$_.id -eq $stairsUp -and !$_.fog})) {
        $at=Invoke-KmDoor $stairsUp
    }
    if ($at.speakers.Count -ne 1) {throw "Expected one active twin, found $($at.speakers.Count)"}
    $request="$($slot.area)|$([guid]::NewGuid().ToString('N'))|$twinsDialog"
    $end=[datetime]::UtcNow.AddSeconds(90)
    do {
        Assert-KmActive
        $r=Send-Km story_move $request
        if ($r.state -eq 'area_ready') {
            if ($r.gameId -cne $slot.gameId -or $r.area -cne $slot.area -or !$r.control) {throw 'Lost interaction context'}
            $s=$r.control|ConvertFrom-Json
            if ($s.dialog -and $s.dialog -ne $twinsDialog) {throw "Unexpected dialog $($s.dialog)"}
            if ($s.dialog -and $s.cue) {break}
        } elseif ($r.state -notin 'busy','timeout','connecting') {throw "Interaction failed $($r.reason)"}
        Start-Sleep -Milliseconds 700
    } while ([datetime]::UtcNow -lt $end)
    if ($s.dialog -cne $twinsDialog -or !$s.cue) {throw 'Interaction deadline'}
    $cue=Invoke-KmAnswer
    if ($cue.dialog -cne $twinsDialog) {throw 'The twins did not respond'}
    if ('9140d7d0dbc43bf4a93deba8ca2e6bd7' -in $cue.lists) {
        $cue=Invoke-KmAnswer $cue '36690d96a930e6c4e918d92bf84d4641'
        if ($cue.cue -cne 'f386456f4a137d44299fefbe00ee3beb') {throw 'Failed to request Kanerah'}
        $next=@($cue.answers|Where-Object {$_.kind -eq 'continue' -and $_.available})
        if ($next.Count -ne 1) {throw 'No continuation after the switch'}
        $cue=Invoke-KmAnswer $cue $next[0].guid
    }
    $options=@($cue.answers|Where-Object available|ForEach-Object guid)
    if ($cue.dialog -cne $twinsDialog -or $twinsList -notin $cue.lists -or
        ($twinsOffer -in $options) -ne $Flirt -or (!$Flirt -and $twinsOffer -in $cue.answers.guid)) {
        throw "Wrong follow-up at $($cue.cue): $options"
    }
    $pick=if ($Flirt) {$twinsOffer} else {$twinsExit}
    $reply=Invoke-KmAnswer $cue $pick
    $expectedReply=if ($Flirt) {$twinsReply} else {$twinsGoodbye}
    if ($reply.cue -cne $expectedReply) {throw "Wrong follow-up reply $($reply.cue)"}
    Write-Host "PASS TwinsCompanion dialog: offer=$Flirt, answer=$pick, reply=$($reply.cue)"
    $finish=$reply
    if ($finish.active) {
        $exitAnswer=@($finish.answers|Where-Object {$_.kind -eq 'exit' -and $_.available})
        if ($exitAnswer.Count -ne 1) {throw "Unexpected continuation $($finish.cue)"}
        $finish=Invoke-KmAnswer $finish $exitAnswer[0].guid
    }
    if ($finish.active) {throw 'Follow-up remained active'}
    $end=[datetime]::UtcNow.AddSeconds(90)
    do {
        Start-Sleep -Seconds 1
        Assert-KmActive
        $ready=Send-Km status
    } while (($ready.state -ne 'area_ready' -or $ready.mode -ne 'Default' -or $ready.loadingScreen) -and [datetime]::UtcNow -lt $end)
    $verified=Get-KmFacts -Zone $twinsDialog
    if (!$verified.facts.$pick -or $verified.dialog -or $verified.scheduled -or $ready.mode -ne 'Default') {throw 'Follow-up did not finish'}
    [ordered]@{loaded=$loaded;list=$cue.lists;options=$options;selected=$pick;reply=$reply.cue;after=$verified}
}

function Compare-KmWalk([string]$Base,[string]$Good,[string]$GoodReload,[string]$Bad,[string]$BadReload) {
    $flirt=Confirm-KmBranch $Base $Good $GoodReload $true
    $farewell=Confirm-KmBranch $Base $Bad $BadReload $false
    if (($flirt.process -eq $farewell.process -and $flirt.started -eq $farewell.started) -or
        $flirt.result -eq $farewell.result) {throw 'Duplicate process or result'}
    foreach ($i in 0,1) {
        if ($flirt.choices[$i].cue -ne $farewell.choices[$i].cue -or
            (Compare-Object $flirt.choices[$i].available $farewell.choices[$i].available)) {
            throw "Different choice context at step $i"
        }
    }
    $comparison=node "$PSScriptRoot/../src/Metadata/compare.cjs" KM "$kmLibrary/$($farewell.result).zks" "$kmLibrary/$($flirt.result).zks"|ConvertFrom-Json
    if ($LASTEXITCODE -or $comparison.copies[0].hash -ne $farewell.result -or $comparison.copies[1].hash -ne $flirt.result) {
        throw 'Comparison or SHA validation failed'
    }
    foreach ($id in $walkCounter) {
        if (!($comparison.changes|Where-Object {$_.key -eq 'flags' -and $_.id -eq $id -and $_.before -eq -1 -and $_.after -eq 60})) {
            throw "Missing delta for $id"
        }
    }
    [ordered]@{flirt=$flirt;farewell=$farewell;comparison=$comparison;
        explanation='Farewell: RomanceLock (-1/-1/-1). Flirt, room and agreement: Cue_0035 sets maximum/minimum to 60 and adds 40, capped at 60. Answer_0246 accepts 60..79.'}
}

function Invoke-KmDoor([string]$Target,[switch]$Approach) {
    $action=[guid]::NewGuid().ToString('N')
    $request="$($slot.area)|$action|$Target"
    if ($Approach) {$request+="|approach"}
    $end=[datetime]::UtcNow.AddSeconds(90)
    do {
        Assert-KmActive
        $r=Send-Km story_move $request
        if ($r.state -eq 'area_ready') {
            if ($r.area -cne $slot.area -or $r.gameId -cne $slot.gameId -or !$r.control) {throw 'Wrong transition destination'}
            $s=$r.control|ConvertFrom-Json
            if ($s.actionId -cne $action -or $s.dialog) {throw "Unexpected transition state $($s.dialog)"}
            if (!$s.moving -and !$r.loadingScreen -and $r.mode -eq 'Default') {
                if ($s.moveResult -ne 'Success') {throw "Transition failed $Target $($s.moveResult)"}
                # TeleportParty starts after the command ends. Wait for the new floor and its fog to settle.
                do {
                    Assert-KmActive
                    Start-Sleep -Milliseconds 900
                    $ready=Send-Km status
                    if ($ready.state -eq 'area_ready' -and !$ready.loadingScreen -and $ready.mode -eq 'Default') {
                        $view=Get-KmFacts -Zone $twinsDialog
                        $old=@($view.exits|Where-Object id -eq $Target)
                        if ($Approach -and $old.Count -eq 1 -and !$old[0].fog) {return $view}
                        if (!$Approach -and $old.Count -eq 1 -and $old[0].fog -and ($view.exits|Where-Object {!$_.fog})) {return $view}
                    }
                } while ([datetime]::UtcNow -lt $end)
                throw "Door did not change floors: $Target"
            }
        } elseif ($r.state -notin 'loading','timeout','connecting','busy') {throw "Cannot use $Target ($($r.reason))"}
        Start-Sleep -Milliseconds 900
    } while ([datetime]::UtcNow -lt $end)
    throw "Transition deadline $Target"
}

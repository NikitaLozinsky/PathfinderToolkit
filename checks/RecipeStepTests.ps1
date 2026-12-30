$ErrorActionPreference='Stop'
. "$PSScriptRoot/RecipeSteps.ps1"
$repo=Split-Path $PSScriptRoot
$RecipeDir="$repo/artifacts/recipes/preflight/$([guid]::NewGuid().ToString('N'))/attempt-1"
New-Item -ItemType Directory $RecipeDir|Out-Null
$RecipeDeadline=[datetime]::UtcNow.AddMinutes(1)
function Test-Reply($Reply,$Field,$Expected,[string]$Failure) {
    $plan=@{recipe=@{steps=@(
        @{id='read';op='inspect'},
        @{id='compare';op='assert';from='read';field=$Field;expected=$Expected},
        @{id='end';op='assert';from='read';field='party.count';expected=2}
    )}}
    $report=@{checks=@()}
    $script:calls=0
    try {Invoke-RecipeSteps $plan $report {$script:calls++; $Reply}}
    catch {
        if (!$Failure -or !$_.Exception.Message.StartsWith($Failure)) {throw}
        if ($report.checks.Count -gt 2) {throw 'Continued after failure'}
        return
    }
    if ($Failure -or $script:calls -ne 1 -or $report.checks.Count -ne 3) {throw "Unexpected result: $Failure"}
}
$ok=@{state='area_ready';money=0;party=@('hero','friend');area='a'}
Test-Reply $ok money 0
Test-Reply $ok area 'b' 'ASSERT compare'
Test-Reply $ok heroId 'hero' 'Missing or invalid field'
Test-Reply $ok party.count 3 'ASSERT compare'
Test-Reply @{state='offline'} money 0 'Expected area_ready, got offline'
$RecipeDeadline=[datetime]::UtcNow.AddSeconds(-1)
Test-Reply $ok money 0 'Recipe timeout'
New-Item -ItemType File "$RecipeDir/../CANCEL"|Out-Null
Test-Reply $ok money 0 'CANCELLED'
'PASS snapshot reuse, zero, missing field, first failed step, loss, timeout, cancellation'

# Exercise the real load loop and finally block against an isolated fake bridge.
foreach ($mode in 'cancel','exit','wrong-adapter') {
    $test="$RecipeDir/$mode"
    New-Item -ItemType Directory "$test/checks","$test/artifacts/bridge","$test/run/attempt-1" | Out-Null
    Copy-Item "$PSScriptRoot/SaveCycle.ps1","$PSScriptRoot/TokenGate.ps1","$PSScriptRoot/RecipeSteps.ps1" "$test/checks"
    {
        $profileRoot=$library=$PSScriptRoot
        function Get-SlotInfo($Path,[switch]$WithPlayer) {
            @{status='indexed';id=('A'*64);Type='Manual'}
        }
        function Assert-TokenDependency($Path) {
            if ($Path -cne (Join-Path $PSScriptRoot (('A'*64)+'.zks'))) {throw 'Unexpected test copy'}
        }
    }.ToString()|Set-Content "$test/checks/Saves.ps1"
    {
        param($Action,$SaveId,$TokenAttempt,$StaleAttempt)
        $Action|Add-Content "$PSScriptRoot/actions"
        $journal="$PSScriptRoot/../artifacts/bridge/run.json"
        if($Action -eq 'start'){
            '{"key":"test","process":77,"hashes":{"PathfinderBridge.dll":"test"}}'|Set-Content $journal
        }elseif($Action -eq 'load'){
            if($mode -eq 'cancel'){New-Item -ItemType File "$PSScriptRoot/../run/CANCEL"|Out-Null}
            '{"state":"loading","version":1,"hash":"test","pid":77,"adapter":"WotR"}'
        }elseif($Action -eq 'status'){
            if((Get-Content "$PSScriptRoot/actions") -contains 'load'){'{"state":"offline","reason":"exit"}'}
            else{
                $adapter=if($mode -eq 'wrong-adapter'){'Kingmaker'}else{'WotR'}
                @{state='menu_ready';isolated=$true;adapter=$adapter;build='test';game='test';pid=77;hash='test';version=1;slots=1;capabilities=@('load','inspect')}|ConvertTo-Json -Compress
            }
        }
    }.ToString()|Set-Content "$test/checks/Bridge.ps1"
    $expected=@{cancel='CANCELLED';exit='Expected area_ready, got offline';'wrong-adapter'='Bridge identity mismatch'}[$mode]
    try{
        & "$test/checks/SaveCycle.ps1" -ReadOnly -SaveId ('A'*64) -RecipePlan @{saveId='A'*64} -RecipeReport @{} -RecipeDir "$test/run/attempt-1" -RecipeDeadline ([datetime]::UtcNow.AddMinutes(1))
        throw 'Expected rejection'
    }catch{if(!$_.Exception.Message.StartsWith($expected)){throw}}
    $actions=(Get-Content "$test/checks/actions") -join ','
    if(!$actions.EndsWith('stop,restore') -or $actions -match 'inspect|grant|save' -or ($mode -eq 'wrong-adapter' -and $actions.Contains('load'))){throw "Unsafe sequence $actions"}
}
'PASS cancellation during load, process loss, wrong adapter and cleanup'

# Recipe v2 step interpreter tests: inspect_unit, act, screenshot, save_and_reload, equalsValue, equalsRef, notEqualsRef, nonEmpty, negative assertion
$v2Dir="$repo/artifacts/recipes/preflight/$([guid]::NewGuid().ToString('N'))/attempt-1"
New-Item -ItemType Directory $v2Dir | Out-Null
$RecipeDir=$v2Dir
$RecipeDeadline=[datetime]::UtcNow.AddMinutes(1)
$v2Plan=@{recipe=@{version=2;steps=@(
    @{id='u0';op='inspect_unit';selector=@{role='hero';raceGuid='fd188bb7bb0002e49863aec93bfb9d99'}},
    @{id='c_race';op='assert';from='u0';field='unit.raceGuid';expected='fd188bb7bb0002e49863aec93bfb9d99'},
    @{id='c_fox';op='assert';from='u0';field='unit.portrait.id';expected='fox_custom'},
    @{id='shot0';op='screenshot'},
    @{id='on';op='act';action='ability_toggle';from='u0';abilityGuid='4252c9d9a25549146b8683c5ea45e14e';desiredState='on'},
    @{id='c_on';op='assert';from='on';field='act.status';expected='ok'},
    @{id='u1';op='inspect_unit';selector=@{fromInstance='u0'}},
    @{id='c_buff';op='assert';from='u1';field='unit.buffs.has:ee6c7f5437a57ad48aaf47320129df33';expected=$true},
    @{id='c_pdiff';op='assert';from='u1';field='unit.portrait.id';notEqualsRef=@{from='u0';field='unit.portrait.id'}},
    @{id='c_pnonempty';op='assert';from='u1';field='unit.portrait.id';nonEmpty=$true},
    @{id='c_icon';op='assert';from='u1';field='unit.abilities.iconId:4252c9d9a25549146b8683c5ea45e14e';notEqualsRef=@{from='u0';field='unit.abilities.iconId:4252c9d9a25549146b8683c5ea45e14e'}},
    @{id='re';op='save_and_reload'},
    @{id='u2';op='inspect_unit';selector=@{role='hero';raceGuid='fd188bb7bb0002e49863aec93bfb9d99'}},
    @{id='c_re';op='assert';from='u2';field='unit.portrait.id';equalsRef=@{from='u1';field='unit.portrait.id'}}
)}}
$script:v2Phase=0
$v2Rep=@{checks=@()}
$cbU={
    param($f)
    if ($script:v2Phase -eq 0) {
        @{state='area_ready';frame=10;unit=@{matchedCount=1;instance='hero-1';role='hero';raceGuid='fd188bb7bb0002e49863aec93bfb9d99';portrait=@{id='fox_custom';isCustom=$true;hasSmallSprite=$true;uiMatchesUnit=$true};buffs=@();activatableAbilities=@(@{guid='4252c9d9a25549146b8683c5ea45e14e';isOn=$false;isStarted=$false;isAvailable=$true;isCustomIcon=$true;iconId=101})}}
    } else {
        @{state='area_ready';frame=20;unit=@{matchedCount=1;instance='hero-1';role='hero';raceGuid='fd188bb7bb0002e49863aec93bfb9d99';portrait=@{id='human_custom';isCustom=$true;hasSmallSprite=$true;uiMatchesUnit=$true};buffs=@(@{guid='ee6c7f5437a57ad48aaf47320129df33';name='KitsunePolymorphBuff';isCustomIcon=$true;iconId=202});activatableAbilities=@(@{guid='4252c9d9a25549146b8683c5ea45e14e';isOn=$true;isStarted=$true;isAvailable=$true;isCustomIcon=$true;iconId=202})}}
    }
}
$cbA={ param($st,$inst) if ($inst -cne 'hero-1') {throw 'Bad instance'}; $script:v2Phase=1; @{status='ok';data=@{changed=$true;isOn=$true;hasBuff=$true}} }
$cbS={ param($id) "screenshots/$id.png" }
$cbR={ param($id) @{step=$id;resultSave='B'*64;session='2'*32} }
Invoke-RecipeSteps $v2Plan $v2Rep {@{state='area_ready'}} $cbU $cbA $cbS $cbR
if ($v2Rep.checks.Count -ne 14 -or @($v2Rep.checks | Where-Object status -ne 'passed').Count -ne 0) {throw 'v2 positive steps failed'}

# Negative control on v2 assertion
$v2NegPlan=@{recipe=@{version=2;steps=@(
    @{id='u0';op='inspect_unit';selector=@{role='hero'}},
    @{id='c_wrong';op='assert';from='u0';field='unit.portrait.id';expected='WRONG_PORTRAIT'},
    @{id='never';op='screenshot'}
)}}
$script:v2Phase=0
$v2NegRep=@{checks=@()}
$negCaught=$false
try { Invoke-RecipeSteps $v2NegPlan $v2NegRep {@{state='area_ready'}} $cbU $cbA $cbS $cbR }
catch {
    if ($_.Exception.Message -notlike 'ASSERT c_wrong*') { throw }
    $negCaught=$true
}
if (!$negCaught -or $v2NegRep.checks.Count -ne 2 -or $v2NegRep.checks[1].status -ne 'failed') {throw 'v2 negative assertion did not stop cleanly'}
'PASS v2 inspect_unit, act, screenshot, save_and_reload, ref assertions and negative control'

# Recipe v2 UI & mod_toggle step interpreter tests
$uiDir="$repo/artifacts/recipes/preflight/$([guid]::NewGuid().ToString('N'))/attempt-1"
New-Item -ItemType Directory $uiDir | Out-Null
$RecipeDir=$uiDir
$RecipeDeadline=[datetime]::UtcNow.AddMinutes(1)
$uiPlan=@{recipe=@{version=2;steps=@(
    @{id='open';op='ui_act';action='actionbar_group';groupType='Ability';visible=$true},
    @{id='c_open';op='assert';from='open';field='ui_act.visibleState';expected=$true},
    @{id='ui0';op='inspect_ui';selector=@{name='AbilityPanelResize_Viewport';includeInactive=$false}},
    @{id='c_cnt';op='assert';from='ui0';field='ui.matchedCount';greaterThanValue=0},
    @{id='c_mask';op='assert';from='ui0';field='ui.first.maskableFalse';expected=0},
    @{id='drag';op='ui_act';action='drag';uiSelector=@{name='AbilityPanelResize_ResizeRight'};deltaX=80;deltaY=0},
    @{id='ui1';op='inspect_ui';selector=@{name='AbilityPanelResize_Viewport';includeInactive=$false}},
    @{id='c_wider';op='assert';from='ui1';field='ui.first.width';greaterThanRef=@{from='ui0';field='ui.first.width'}},
    @{id='c_less';op='assert';from='ui0';field='ui.first.width';lessThanRef=@{from='ui1';field='ui.first.width'}},
    @{id='c_ltval';op='assert';from='ui1';field='ui.first.width';lessThanValue=1000},
    @{id='off';op='mod_toggle';modId='AbilityPanelResize';desiredState='off'},
    @{id='c_off';op='assert';from='off';field='mod_toggle.active';expected=$false},
    @{id='on';op='mod_toggle';modId='AbilityPanelResize';desiredState='on'},
    @{id='c_on';op='assert';from='on';field='mod_toggle.active';expected=$true}
)}}
$script:uiW=420.5
$uiRep=@{checks=@()}
$cbUi={
    param($f)
    @{state='area_ready';frame=30;ui=@{matchedCount=1;screenWidth=1920;screenHeight=1080;cursorResize=$false;selectedUnitsCount=1;selectedUnitId='hero-1';firstSelectedUnitId='hero-1';items=@(@{name='AbilityPanelResize_Viewport';width=$script:uiW;height=300.0;maskableTrue=12;maskableFalse=0;activeInHierarchy=$true})}}
}
$cbUiAct={
    param($st,$inst)
    if ($st.action -eq 'actionbar_group') { return @{status='ok';data=@{visibleState=$true}} }
    if ($st.action -eq 'drag') { $script:uiW += [double]$st.deltaX; return @{status='ok';data=@{action='drag'}} }
    @{status='ok';data=@{}}
}
$cbMod={
    param($st)
    $act = ($st.desiredState -eq 'on')
    @{status='ok';data=@{modId=$st.modId;active=$act;enabled=$act;changed=$true}}
}
Invoke-RecipeSteps $uiPlan $uiRep {@{state='area_ready'}} $null $null $null $null $cbUi $cbUiAct $cbMod
if ($uiRep.checks.Count -ne 14 -or @($uiRep.checks | Where-Object status -ne 'passed').Count -ne 0) {throw 'v2 UI/mod_toggle steps failed'}

$uiNegPlan=@{recipe=@{version=2;steps=@(
    @{id='ui0';op='inspect_ui';selector=@{name='AbilityPanelResize_Viewport'}},
    @{id='c_fail_gt';op='assert';from='ui0';field='ui.first.width';greaterThanValue=9999}
)}}
$uiNegRep=@{checks=@()}
$uiNegCaught=$false
try { Invoke-RecipeSteps $uiNegPlan $uiNegRep {@{state='area_ready'}} $null $null $null $null $cbUi $cbUiAct $cbMod }
catch {
    if ($_.Exception.Message -notlike 'ASSERT c_fail_gt*') { throw }
    $uiNegCaught=$true
}
if (!$uiNegCaught -or $uiNegRep.checks[1].status -ne 'failed') {throw 'v2 UI negative assertion did not fail cleanly'}
'PASS v2 inspect_ui, ui_act, mod_toggle, numeric order comparators and negative control'

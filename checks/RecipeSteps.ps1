# Only data from a verified RecipePlan may reach this interpreter.
function Test-RecipeDeadline {
    if (Test-Path -LiteralPath "$RecipeDir/../CANCEL") {throw 'CANCELLED'}
    if ([datetime]::UtcNow -ge $RecipeDeadline) {throw 'Recipe timeout'}
}

function Test-RecipeNumber($Value) {
    return ($Value -is [int] -or $Value -is [long] -or $Value -is [double] -or $Value -is [float] -or $Value -is [decimal])
}

function Compare-RecipeValues($Left, $Right) {
    if ($null -eq $Left -or $null -eq $Right) { return $false }
    if ($Left -is [bool] -or $Right -is [bool]) {
        return ($Left -is [bool]) -and ($Right -is [bool]) -and ($Left -eq $Right)
    }
    if ((Test-RecipeNumber $Left) -and (Test-RecipeNumber $Right)) {
        return ([Math]::Abs([double]$Left - [double]$Right) -le 1e-4)
    }
    if ($Left -is [string] -and $Right -is [string]) {
        return ($Left -ceq $Right)
    }
    return $false
}

function Compare-RecipeOrder($Left, $Right, [string]$Mode) {
    if (!(Test-RecipeNumber $Left) -or !(Test-RecipeNumber $Right)) { return $false }
    $l = [double]$Left
    $r = [double]$Right
    if ($Mode -ceq 'gt') { return $l -gt $r }
    if ($Mode -ceq 'lt') { return $l -lt $r }
    return $false
}

function Test-RecipeStepProp($Obj, [string]$Name) {
    if ($null -eq $Obj) { return $false }
    if ($Obj -is [hashtable] -or $Obj -is [System.Collections.IDictionary]) {
        return $Obj.Contains($Name) -and $null -ne $Obj[$Name]
    }
    return [bool]($Obj.PSObject.Properties[$Name] -and $null -ne $Obj.$Name)
}

function Get-RecipeFieldValue($Snapshot, [string]$SourceOp, [string]$Field) {
    if ($null -eq $Snapshot) { return $null }
    if ($SourceOp -ceq 'inspect') {
        switch -CaseSensitive ($Field) {
            'party.count' { if ($Snapshot.party -is [array]) { return $Snapshot.party.Length } }
            'money' { if ($Snapshot.money -is [long] -or $Snapshot.money -is [int]) { return $Snapshot.money } }
            'area' { if ($Snapshot.area -is [string]) { return $Snapshot.area } }
            'heroId' { if ($Snapshot.heroId -is [string]) { return $Snapshot.heroId } }
            default { throw 'Unsupported assertion' }
        }
        return $null
    }
    if ($SourceOp -ceq 'act') {
        switch -CaseSensitive ($Field) {
            'act.status' { if ($Snapshot.status -is [string]) { return $Snapshot.status } }
            'act.changed' { if ($null -ne $Snapshot.data -and $Snapshot.data.changed -is [bool]) { return $Snapshot.data.changed } }
            'act.isOn' { if ($null -ne $Snapshot.data -and $Snapshot.data.isOn -is [bool]) { return $Snapshot.data.isOn } }
            'act.hasBuff' { if ($null -ne $Snapshot.data -and $Snapshot.data.hasBuff -is [bool]) { return $Snapshot.data.hasBuff } }
            default { throw 'Unsupported assertion' }
        }
        return $null
    }
    if ($SourceOp -ceq 'ui_act') {
        switch -CaseSensitive ($Field) {
            'ui_act.status' { if ($Snapshot.status -is [string]) { return $Snapshot.status } }
            'ui_act.selectedUnitId' { if ($null -ne $Snapshot.data -and $Snapshot.data.selectedUnitId -is [string]) { return $Snapshot.data.selectedUnitId } }
            'ui_act.firstSelectedUnitId' { if ($null -ne $Snapshot.data -and $Snapshot.data.firstSelectedUnitId -is [string]) { return $Snapshot.data.firstSelectedUnitId } }
            'ui_act.visibleState' { if ($null -ne $Snapshot.data -and $Snapshot.data.visibleState -is [bool]) { return $Snapshot.data.visibleState } }
            'ui_act.width' { if ($null -ne $Snapshot.data -and (Test-RecipeNumber $Snapshot.data.width)) { return [long]$Snapshot.data.width } }
            'ui_act.height' { if ($null -ne $Snapshot.data -and (Test-RecipeNumber $Snapshot.data.height)) { return [long]$Snapshot.data.height } }
            default { throw 'Unsupported assertion' }
        }
        return $null
    }
    if ($SourceOp -ceq 'mod_toggle') {
        switch -CaseSensitive ($Field) {
            'mod_toggle.status' { if ($Snapshot.status -is [string]) { return $Snapshot.status } }
            'mod_toggle.active' { if ($null -ne $Snapshot.data -and $Snapshot.data.active -is [bool]) { return $Snapshot.data.active } }
            'mod_toggle.enabled' { if ($null -ne $Snapshot.data -and $Snapshot.data.enabled -is [bool]) { return $Snapshot.data.enabled } }
            'mod_toggle.changed' { if ($null -ne $Snapshot.data -and $Snapshot.data.changed -is [bool]) { return $Snapshot.data.changed } }
            default { throw 'Unsupported assertion' }
        }
        return $null
    }
    if ($SourceOp -ceq 'inspect_ui') {
        $ui = $Snapshot.ui
        if ($null -eq $ui) { return $null }
        switch -CaseSensitive ($Field) {
            'ui.matchedCount' { if (Test-RecipeNumber $ui.matchedCount) { return [long]$ui.matchedCount } }
            'ui.screenWidth' { if (Test-RecipeNumber $ui.screenWidth) { return [long]$ui.screenWidth } }
            'ui.screenHeight' { if (Test-RecipeNumber $ui.screenHeight) { return [long]$ui.screenHeight } }
            'ui.selectedUnitsCount' { if (Test-RecipeNumber $ui.selectedUnitsCount) { return [long]$ui.selectedUnitsCount } }
            'ui.cursorResize' { if ($ui.cursorResize -is [bool]) { return $ui.cursorResize } }
            'ui.fullScreen' { if ($ui.fullScreen -is [bool]) { return $ui.fullScreen } }
            'ui.selectedUnitId' { if ($ui.selectedUnitId -is [string]) { return $ui.selectedUnitId } }
            'ui.firstSelectedUnitId' { if ($ui.firstSelectedUnitId -is [string]) { return $ui.firstSelectedUnitId } }
        }
        if ($Field.StartsWith('ui.first.')) {
            $first = if ($ui.items -and @($ui.items).Count -gt 0) { @($ui.items)[0] } else { $null }
            if ($null -eq $first) { return $null }
            $sub = $Field.Substring(9)
            switch -CaseSensitive ($sub) {
                'siblingIndex' { if (Test-RecipeNumber $first.siblingIndex) { return [long]$first.siblingIndex } }
                'childCount' { if (Test-RecipeNumber $first.childCount) { return [long]$first.childCount } }
                'slotCount' { if (Test-RecipeNumber $first.slotCount) { return [long]$first.slotCount } }
                'totalGraphics' { if (Test-RecipeNumber $first.totalGraphics) { return [long]$first.totalGraphics } }
                'maskableTrue' { if (Test-RecipeNumber $first.maskableTrue) { return [long]$first.maskableTrue } }
                'maskableFalse' { if (Test-RecipeNumber $first.maskableFalse) { return [long]$first.maskableFalse } }
                'width' { if (Test-RecipeNumber $first.width) { return [double]$first.width } }
                'height' { if (Test-RecipeNumber $first.height) { return [double]$first.height } }
                'sizeDeltaX' { if (Test-RecipeNumber $first.sizeDeltaX) { return [double]$first.sizeDeltaX } }
                'sizeDeltaY' { if (Test-RecipeNumber $first.sizeDeltaY) { return [double]$first.sizeDeltaY } }
                'anchoredX' { if (Test-RecipeNumber $first.anchoredX) { return [double]$first.anchoredX } }
                'anchoredY' { if (Test-RecipeNumber $first.anchoredY) { return [double]$first.anchoredY } }
                'screenX' { if (Test-RecipeNumber $first.screenX) { return [double]$first.screenX } }
                'screenY' { if (Test-RecipeNumber $first.screenY) { return [double]$first.screenY } }
                'screenWidth' { if (Test-RecipeNumber $first.screenWidth) { return [double]$first.screenWidth } }
                'screenHeight' { if (Test-RecipeNumber $first.screenHeight) { return [double]$first.screenHeight } }
                'canvasScaleFactor' { if (Test-RecipeNumber $first.canvasScaleFactor) { return [double]$first.canvasScaleFactor } }
                'scrollVertical' { if (Test-RecipeNumber $first.scrollVertical) { return [double]$first.scrollVertical } }
                'overlapArea' { if (Test-RecipeNumber $first.overlapArea) { return [double]$first.overlapArea } }
                'activeSelf' { if ($first.activeSelf -is [bool]) { return $first.activeSelf } }
                'activeInHierarchy' { if ($first.activeInHierarchy -is [bool]) { return $first.activeInHierarchy } }
                'visibleState' { if ($first.visibleState -is [bool]) { return $first.visibleState } }
                'overlapsTarget' { if ($first.overlapsTarget -is [bool]) { return $first.overlapsTarget } }
                'scrollEnabled' { if ($first.scrollEnabled -is [bool]) { return $first.scrollEnabled } }
                'scrollbarActive' { if ($first.scrollbarActive -is [bool]) { return $first.scrollbarActive } }
                'name' { if ($first.name -is [string]) { return $first.name } }
                'path' { if ($first.path -is [string]) { return $first.path } }
                'canvasRenderMode' { if ($first.canvasRenderMode -is [string]) { return $first.canvasRenderMode } }
                'groupType' { if ($first.groupType -is [string]) { return $first.groupType } }
                default { throw 'Unsupported assertion' }
            }
            return $null
        }
        return $null
    }
    if ($SourceOp -ceq 'inspect_unit') {
        $u = $Snapshot.unit
        if ($null -eq $u) { return $null }
        switch -CaseSensitive ($Field) {
            'unit.found' { return [bool]($u.matchedCount -gt 0 -and $u.instance) }
            'unit.instance' { return $(if ($u.instance -is [string]) { $u.instance }) }
            'unit.guid' { return $(if ($u.guid -is [string]) { $u.guid }) }
            'unit.originalGuid' { return $(if ($u.originalGuid -is [string]) { $u.originalGuid }) }
            'unit.name' { return $(if ($u.name -is [string]) { $u.name }) }
            'unit.role' { return $(if ($u.role -is [string]) { $u.role }) }
            'unit.raceGuid' { return $(if ($u.raceGuid -is [string]) { $u.raceGuid }) }
            'unit.portrait.id' { return $(if ($u.portrait -and $u.portrait.id -is [string]) { $u.portrait.id }) }
            'unit.portrait.blueprintGuid' { return $(if ($u.portrait -and $u.portrait.blueprintGuid -is [string]) { $u.portrait.blueprintGuid }) }
            'unit.portrait.customId' { return $(if ($u.portrait -and $u.portrait.customId -is [string]) { $u.portrait.customId }) }
            'unit.portrait.smallSpriteName' { return $(if ($u.portrait -and $u.portrait.smallSpriteName -is [string]) { $u.portrait.smallSpriteName }) }
            'unit.portrait.uiSpriteName' { return $(if ($u.portrait -and $u.portrait.uiSpriteName -is [string]) { $u.portrait.uiSpriteName }) }
            'unit.portrait.isCustom' { return $(if ($u.portrait -and $u.portrait.isCustom -is [bool]) { $u.portrait.isCustom }) }
            'unit.portrait.hasSmallSprite' { return $(if ($u.portrait -and $u.portrait.hasSmallSprite -is [bool]) { $u.portrait.hasSmallSprite }) }
            'unit.portrait.uiMatchesUnit' { return $(if ($u.portrait -and $u.portrait.uiMatchesUnit -is [bool]) { $u.portrait.uiMatchesUnit }) }
            'unit.portrait.smallSpriteId' { return $(if ($u.portrait -and ($u.portrait.smallSpriteId -is [int] -or $u.portrait.smallSpriteId -is [long])) { [long]$u.portrait.smallSpriteId }) }
            'unit.portrait.uiSpriteId' { return $(if ($u.portrait -and ($u.portrait.uiSpriteId -is [int] -or $u.portrait.uiSpriteId -is [long])) { [long]$u.portrait.uiSpriteId }) }
        }
        if ($Field -cmatch '^(unit\.(?:buffs|abilities)\.[A-Za-z]+):([0-9a-f]{32})$') {
            $prefix = $Matches[1]
            $guid = $Matches[2]
            if ($prefix.StartsWith('unit.buffs.')) {
                $buff = @($u.buffs) | Where-Object { $_ -and $_.guid -ieq $guid } | Select-Object -First 1
                switch -CaseSensitive ($prefix) {
                    'unit.buffs.has' { return [bool]($null -ne $buff) }
                    'unit.buffs.iconCustom' { if ($null -ne $buff -and $buff.isCustomIcon -is [bool]) { return $buff.isCustomIcon } }
                    'unit.buffs.iconName' { if ($null -ne $buff -and $buff.iconName -is [string]) { return $buff.iconName } }
                    'unit.buffs.iconId' { if ($null -ne $buff -and ($buff.iconId -is [int] -or $buff.iconId -is [long])) { return [long]$buff.iconId } }
                    default { throw 'Unsupported assertion' }
                }
                return $null
            } else {
                $ab = @($u.activatableAbilities) | Where-Object { $_ -and $_.guid -ieq $guid } | Select-Object -First 1
                switch -CaseSensitive ($prefix) {
                    'unit.abilities.has' { return [bool]($null -ne $ab) }
                    'unit.abilities.isOn' { if ($null -ne $ab -and $ab.isOn -is [bool]) { return $ab.isOn } }
                    'unit.abilities.isStarted' { if ($null -ne $ab -and $ab.isStarted -is [bool]) { return $ab.isStarted } }
                    'unit.abilities.isAvailable' { if ($null -ne $ab -and $ab.isAvailable -is [bool]) { return $ab.isAvailable } }
                    'unit.abilities.iconCustom' { if ($null -ne $ab -and $ab.isCustomIcon -is [bool]) { return $ab.isCustomIcon } }
                    'unit.abilities.iconName' { if ($null -ne $ab -and $ab.iconName -is [string]) { return $ab.iconName } }
                    'unit.abilities.iconId' { if ($null -ne $ab -and ($ab.iconId -is [int] -or $ab.iconId -is [long])) { return [long]$ab.iconId } }
                    default { throw 'Unsupported assertion' }
                }
                return $null
            }
        }
    }
    throw 'Unsupported assertion'
}

function Invoke-RecipeSteps(
    $Plan,
    $Report,
    [scriptblock]$Inspect,
    [scriptblock]$InspectUnit = $null,
    [scriptblock]$Act = $null,
    [scriptblock]$Screenshot = $null,
    [scriptblock]$SaveAndReload = $null,
    [scriptblock]$InspectUi = $null,
    [scriptblock]$UiAct = $null,
    [scriptblock]$ModToggle = $null
) {
    $snapshots = @{}
    $sourceOps = @{}
    foreach ($step in $Plan.recipe.steps) {
        Test-RecipeDeadline
        $row = [ordered]@{id=$step.id; op=$step.op; status='running'}
        $Report.checks += @($row)
        try {
            if ($step.op -ceq 'inspect') {
                $r = & $Inspect
                Test-RecipeDeadline
                if ($r.state -cne 'area_ready') {throw "Expected area_ready, got $($r.state) $($r.reason)"}
                $snapshots[$step.id] = $r
                $sourceOps[$step.id] = 'inspect'
                $row.snapshot = $r | Select-Object heroId,area,party,money,frame
            } elseif ($step.op -ceq 'inspect_unit') {
                if (!$InspectUnit) { throw 'inspect_unit callback not configured' }
                $filter = [ordered]@{}
                $sel = $step.selector
                if ($sel.role) { $filter.role = $sel.role }
                if ($sel.instance) { $filter.instance = $sel.instance }
                if ($sel.fromInstance) {
                    $prev = $snapshots[$sel.fromInstance]
                    if (!$prev -or !$prev.unit -or !$prev.unit.instance) {
                        throw "Missing instance from snapshot $($sel.fromInstance)"
                    }
                    $filter.instance = $prev.unit.instance
                }
                if ($sel.blueprintGuid) { $filter.blueprintGuid = $sel.blueprintGuid }
                if ($sel.raceGuid) { $filter.raceGuid = $sel.raceGuid }
                if ($null -ne $sel.index) { $filter.index = [int]$sel.index }
                $filterJson = $filter | ConvertTo-Json -Compress
                $r = & $InspectUnit $filterJson
                Test-RecipeDeadline
                if ($r.state -cne 'area_ready') { throw "Expected area_ready, got $($r.state) $($r.reason)" }
                $snapshots[$step.id] = $r
                $sourceOps[$step.id] = 'inspect_unit'
                $u = $r.unit
                $row.snapshot = [ordered]@{
                    matchedCount = $(if ($u) { $u.matchedCount } else { 0 })
                    instance = $(if ($u) { $u.instance })
                    name = $(if ($u) { $u.name })
                    role = $(if ($u) { $u.role })
                    raceGuid = $(if ($u) { $u.raceGuid })
                    portrait = $(if ($u) { $u.portrait })
                    buffCount = $(if ($u -and $u.buffs) { @($u.buffs).Count } else { 0 })
                    abilityCount = $(if ($u -and $u.activatableAbilities) { @($u.activatableAbilities).Count } else { 0 })
                    frame = $r.frame
                }
            } elseif ($step.op -ceq 'inspect_ui') {
                if (!$InspectUi) { throw 'inspect_ui callback not configured' }
                $filter = [ordered]@{}
                $sel = $step.uiSelector
                if ($sel.name) { $filter.name = $sel.name }
                if ($sel.namePrefix) { $filter.namePrefix = $sel.namePrefix }
                if ($sel.path) { $filter.path = $sel.path }
                if ($sel.component) { $filter.component = $sel.component }
                if ($null -ne $sel.includeInactive) { $filter.includeInactive = [bool]$sel.includeInactive }
                if ($sel.overlapWith) { $filter.overlapWith = $sel.overlapWith }
                if ($null -ne $sel.limit) { $filter.limit = [int]$sel.limit }
                $filterJson = $filter | ConvertTo-Json -Compress
                $r = & $InspectUi $filterJson
                Test-RecipeDeadline
                if ($r.state -cne 'area_ready') { throw "Expected area_ready, got $($r.state) $($r.reason)" }
                $snapshots[$step.id] = $r
                $sourceOps[$step.id] = 'inspect_ui'
                $ui = $r.ui
                $first = if ($ui -and $ui.items -and @($ui.items).Count -gt 0) { @($ui.items)[0] } else { $null }
                $row.snapshot = [ordered]@{
                    matchedCount = $(if ($ui) { $ui.matchedCount } else { 0 })
                    screenWidth = $(if ($ui) { $ui.screenWidth })
                    screenHeight = $(if ($ui) { $ui.screenHeight })
                    cursorResize = $(if ($ui) { $ui.cursorResize })
                    selectedUnitId = $(if ($ui) { $ui.selectedUnitId })
                    firstSelectedUnitId = $(if ($ui) { $ui.firstSelectedUnitId })
                    first = $first
                    issues = $(if ($ui) { $ui.issues })
                    frame = $r.frame
                }
            } elseif ($step.op -ceq 'ui_act') {
                if (!$UiAct) { throw 'ui_act callback not configured' }
                $targetInstance = $null
                if ($step.from) {
                    $prev = $snapshots[$step.from]
                    if (!$prev -or !$prev.unit -or !$prev.unit.instance) {
                        throw "Missing instance from snapshot $($step.from)"
                    }
                    $targetInstance = $prev.unit.instance
                }
                $r = & $UiAct $step $targetInstance
                Test-RecipeDeadline
                $snapshots[$step.id] = $r
                $sourceOps[$step.id] = 'ui_act'
                $row.action = $step.action
                $row.result = $r
                if ($r.status -cne 'ok') {
                    throw "UI action $($step.id) ($($step.action)) failed: status=$($r.status) data=$($r.data | ConvertTo-Json -Compress)"
                }
            } elseif ($step.op -ceq 'mod_toggle') {
                if (!$ModToggle) { throw 'mod_toggle callback not configured' }
                $r = & $ModToggle $step
                Test-RecipeDeadline
                $snapshots[$step.id] = $r
                $sourceOps[$step.id] = 'mod_toggle'
                $row.modId = $step.modId
                $row.desiredState = $step.desiredState
                $row.result = $r
                if ($r.status -cne 'ok') {
                    throw "Mod toggle $($step.id) ($($step.modId)) failed: status=$($r.status) data=$($r.data | ConvertTo-Json -Compress)"
                }
            } elseif ($step.op -ceq 'act') {
                if (!$Act) { throw 'act callback not configured' }
                $targetInstance = $null
                if ($step.from) {
                    $prev = $snapshots[$step.from]
                    if (!$prev -or !$prev.unit -or !$prev.unit.instance) {
                        throw "Missing instance from snapshot $($step.from)"
                    }
                    $targetInstance = $prev.unit.instance
                }
                $r = & $Act $step $targetInstance
                Test-RecipeDeadline
                $snapshots[$step.id] = $r
                $sourceOps[$step.id] = 'act'
                $row.action = $step.action
                $row.result = $r
                if ($r.status -cne 'ok') {
                    throw "Action $($step.id) ($($step.action)) failed: status=$($r.status) data=$($r.data | ConvertTo-Json -Compress)"
                }
            } elseif ($step.op -ceq 'screenshot') {
                if (!$Screenshot) { throw 'screenshot callback not configured' }
                $shotRel = & $Screenshot $step.id
                Test-RecipeDeadline
                $row.screenshot = $shotRel
            } elseif ($step.op -ceq 'save_and_reload') {
                if (!$SaveAndReload) { throw 'save_and_reload callback not configured' }
                $reloadInfo = & $SaveAndReload $step.id
                Test-RecipeDeadline
                $row.reload = $reloadInfo
            } elseif ($step.op -ceq 'assert') {
                $r = $snapshots[$step.from]
                $srcOp = $sourceOps[$step.from]
                $row.from = $step.from
                $row.field = $step.field
                $actual = Get-RecipeFieldValue $r $srcOp $step.field
                $row.actual = $actual
                if ($null -eq $actual) { throw "Missing or invalid field $($step.field)" }

                $hasExpected = Test-RecipeStepProp $step 'expected'
                $hasNotExpected = Test-RecipeStepProp $step 'notExpected'
                $hasEqRef = Test-RecipeStepProp $step 'equalsRef'
                $hasNeqRef = Test-RecipeStepProp $step 'notEqualsRef'
                $hasGtVal = Test-RecipeStepProp $step 'greaterThanValue'
                $hasLtVal = Test-RecipeStepProp $step 'lessThanValue'
                $hasGtRef = Test-RecipeStepProp $step 'greaterThanRef'
                $hasLtRef = Test-RecipeStepProp $step 'lessThanRef'
                $hasNonEmpty = (Test-RecipeStepProp $step 'nonEmpty') -and ($step.nonEmpty -eq $true)

                if ($hasExpected) {
                    $row.expected = $step.expected
                    if (!(Compare-RecipeValues $actual $step.expected)) {
                        throw "ASSERT $($step.id) expected=$($step.expected) actual=$actual"
                    }
                } elseif ($hasNotExpected) {
                    $row.notExpected = $step.notExpected
                    if (Compare-RecipeValues $actual $step.notExpected) {
                        throw "ASSERT $($step.id) notExpected=$($step.notExpected) actual=$actual"
                    }
                } elseif ($hasEqRef) {
                    $refVal = Get-RecipeFieldValue $snapshots[$step.equalsRef.from] $sourceOps[$step.equalsRef.from] $step.equalsRef.field
                    if ($null -eq $refVal) { throw "Missing or invalid reference field $($step.equalsRef.from).$($step.equalsRef.field)" }
                    $row.expected = $refVal
                    $row.expectedRef = "$($step.equalsRef.from).$($step.equalsRef.field)"
                    if (!(Compare-RecipeValues $actual $refVal)) {
                        throw "ASSERT $($step.id) expected=$refVal actual=$actual"
                    }
                } elseif ($hasNeqRef) {
                    $refVal = Get-RecipeFieldValue $snapshots[$step.notEqualsRef.from] $sourceOps[$step.notEqualsRef.from] $step.notEqualsRef.field
                    if ($null -eq $refVal) { throw "Missing or invalid reference field $($step.notEqualsRef.from).$($step.notEqualsRef.field)" }
                    $row.notExpected = $refVal
                    $row.notExpectedRef = "$($step.notEqualsRef.from).$($step.notEqualsRef.field)"
                    if (Compare-RecipeValues $actual $refVal) {
                        throw "ASSERT $($step.id) expected!=$refVal actual=$actual"
                    }
                } elseif ($hasGtVal) {
                    $row.expected = ">$($step.greaterThanValue)"
                    if (!(Compare-RecipeOrder $actual $step.greaterThanValue 'gt')) {
                        throw "ASSERT $($step.id) expected>$($step.greaterThanValue) actual=$actual"
                    }
                } elseif ($hasLtVal) {
                    $row.expected = "<$($step.lessThanValue)"
                    if (!(Compare-RecipeOrder $actual $step.lessThanValue 'lt')) {
                        throw "ASSERT $($step.id) expected<$($step.lessThanValue) actual=$actual"
                    }
                } elseif ($hasGtRef) {
                    $refVal = Get-RecipeFieldValue $snapshots[$step.greaterThanRef.from] $sourceOps[$step.greaterThanRef.from] $step.greaterThanRef.field
                    if ($null -eq $refVal) { throw "Missing or invalid reference field $($step.greaterThanRef.from).$($step.greaterThanRef.field)" }
                    $row.expected = ">$refVal"
                    $row.expectedRef = "$($step.greaterThanRef.from).$($step.greaterThanRef.field)"
                    if (!(Compare-RecipeOrder $actual $refVal 'gt')) {
                        throw "ASSERT $($step.id) expected>$refVal actual=$actual"
                    }
                } elseif ($hasLtRef) {
                    $refVal = Get-RecipeFieldValue $snapshots[$step.lessThanRef.from] $sourceOps[$step.lessThanRef.from] $step.lessThanRef.field
                    if ($null -eq $refVal) { throw "Missing or invalid reference field $($step.lessThanRef.from).$($step.lessThanRef.field)" }
                    $row.expected = "<$refVal"
                    $row.expectedRef = "$($step.lessThanRef.from).$($step.lessThanRef.field)"
                    if (!(Compare-RecipeOrder $actual $refVal 'lt')) {
                        throw "ASSERT $($step.id) expected<$refVal actual=$actual"
                    }
                } elseif ($hasNonEmpty) {
                    $row.expected = '<non-empty>'
                    if (!($actual -is [string]) -or [string]::IsNullOrWhiteSpace($actual)) {
                        throw "ASSERT $($step.id) expected=<non-empty> actual=$actual"
                    }
                } else {
                    throw 'Unsupported assertion comparator'
                }
            } else {
                throw 'Unsupported step'
            }
            $row.status = 'passed'
        } catch {
            $row.status = 'failed'
            $row.error = $_.Exception.Message
            throw
        }
    }
}

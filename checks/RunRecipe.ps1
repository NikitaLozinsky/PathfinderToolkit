param(
    [Parameter(Mandatory)][ValidatePattern('^[A-F0-9]{64}$')][string]$SaveId,
    [Parameter(Mandatory)][ValidatePattern('^[a-f0-9]{32}$')][string]$ScenarioId,
    [Parameter(Mandatory)][ValidatePattern('^[A-F0-9]{64}$')][string]$Fingerprint,
    [ValidateRange(1,2)][int]$MaxAttempts=1,
    [string]$McpDll=''
)
$ErrorActionPreference='Stop'
. "$PSScriptRoot/Saves.ps1"
. "$PSScriptRoot/RecipeSteps.ps1"
. "$PSScriptRoot/CombatSteps.ps1"
$repo=Split-Path $PSScriptRoot
$root="$repo/artifacts/scenario/$ScenarioId"
Assert-LocalFolder $root
if (Test-Path "$root/index.json") {throw 'Run already started'}
$summary=[ordered]@{id=$ScenarioId;source=$SaveId;fingerprint=$Fingerprint;limit=$MaxAttempts;attempts=@();status='running'}
function Publish-RecipeJson($Value,[string]$Path) {
    $Value | ConvertTo-Json -Depth 16 | Set-Content -LiteralPath "$Path.tmp"
    [IO.File]::Move("$Path.tmp",$Path,$true)
}

function Read-ModDllMetadata([string]$PackageDir, [string]$ModId, [string]$AssemblyName, [string]$ExpectedVersion) {
    Assert-LocalFolder $PackageDir
    $infoPath = Join-Path $PackageDir 'Info.json'
    $dllPath = Join-Path $PackageDir $AssemblyName
    if (!(Test-Path -LiteralPath $infoPath -PathType Leaf)) { throw "Missing mod Info.json: $infoPath" }
    if (!(Test-Path -LiteralPath $dllPath -PathType Leaf)) { throw "Missing mod DLL: $dllPath" }
    $info = Get-Content -LiteralPath $infoPath -Raw | ConvertFrom-Json
    if ($info.Id -cne $ModId) { throw "Mod Info.json Id mismatch: expected $ModId got $($info.Id)" }
    if ($info.AssemblyName -and $info.AssemblyName -cne $AssemblyName) {
        throw "Mod Info.json AssemblyName mismatch: expected $AssemblyName got $($info.AssemblyName)"
    }
    if ($ExpectedVersion -and $info.Version -cne $ExpectedVersion) {
        throw "ASSERT mod version expected=$ExpectedVersion actual=$($info.Version)"
    }
    $stream = [IO.File]::OpenRead($dllPath)
    try {
        $pe = [Reflection.PortableExecutable.PEReader]::new($stream)
        $reader = [Reflection.Metadata.PEReaderExtensions]::GetMetadataReader($pe)
        $mvid = $reader.GetGuid($reader.GetModuleDefinition().Mvid).ToString()
    } finally {
        if ($pe) { $pe.Dispose() }
        $stream.Dispose()
    }
    return [ordered]@{
        modId = $info.Id
        version = $info.Version
        assemblyName = $AssemblyName
        mvid = $mvid
        dllSha256 = (Get-FileHash -LiteralPath $dllPath).Hash
        infoSha256 = (Get-FileHash -LiteralPath $infoPath).Hash
        packageDir = $PackageDir
    }
}

function Invoke-RecipeV2Preflight($TargetMod, [string]$AttemptDir, $Report) {
    $modId = $TargetMod.modId
    $assemblyName = if ($TargetMod.assemblyName) { $TargetMod.assemblyName } else { "$modId.dll" }
    $modsCfgDir = Join-Path $repo 'artifacts/recipes/mods'
    $bindingPath = Join-Path $modsCfgDir "$modId.json"
    $binding = $null
    if (Test-Path -LiteralPath $bindingPath -PathType Leaf) {
        Assert-LocalFolder $modsCfgDir
        if ((Get-Item -LiteralPath $bindingPath).Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw "Unsafe mod binding link: $bindingPath"
        }
        $binding = Get-Content -LiteralPath $bindingPath -Raw | ConvertFrom-Json
        if ($binding.modId -and $binding.modId -cne $modId) { throw "Mod binding modId mismatch in $bindingPath" }
    }

    # Build/deploy external mod BEFORE Bridge.ps1 start records before.csv
    if ($binding -and $binding.buildBeforeRun -eq $true -and $binding.projectFile) {
        $projFile = (Resolve-Path -LiteralPath $binding.projectFile).Path
        $config = if ($binding.buildConfiguration) { $binding.buildConfiguration } else { 'Release' }
        $Report.validation.step = 'mod_build'
        dotnet build $projFile -c $config --nologo *> "$AttemptDir/mod-build.log"
        if ($LASTEXITCODE) { throw "External mod build failed ($projFile), see mod-build.log" }
    }

    $packageDir = if ($binding -and $binding.packageDir -and $binding.packageDir -ne 'installed') {
        (Resolve-Path -LiteralPath $binding.packageDir).Path
    } else {
        if (!$env:WOTR_PATH) { throw 'WOTR_PATH is not set' }
        Join-Path $env:WOTR_PATH "Mods/$modId"
    }
    $projectDir = if ($binding -and $binding.projectDir) {
        (Resolve-Path -LiteralPath $binding.projectDir).Path
    } else {
        $packageDir
    }

    $meta = Read-ModDllMetadata $packageDir $modId $assemblyName $TargetMod.expectedVersion
    $Report.validation.modId = $meta.modId
    $Report.validation.version = $meta.version
    $Report.validation.expectedMvid = $meta.mvid
    $Report.validation.dllSha256 = $meta.dllSha256

    if ($TargetMod.staticCheck -ne $false) {
        $Report.validation.step = 'static'
        $raw = py -3.13 -B "$repo/src/Metadata/modcheck.py" WOTR $projectDir $packageDir
        $code = $LASTEXITCODE
        $raw | Set-Content -LiteralPath "$AttemptDir/static.json" -Encoding utf8NoBOM
        $static = $raw | ConvertFrom-Json
        $Report.validation.static = $static.status
        $Report.validation.checkedMembers = $static.checkedMembers
        if ($null -ne $static.checkedHarmonyTargets) {
            $Report.validation.checkedHarmonyTargets = $static.checkedHarmonyTargets
        }
        $Report.validation.revision = $static.blueprints.revision
        $Report.validation.issues = @($static.issues | ForEach-Object { "$($_.severity):$($_.code)" })
        $blocked = ($code -eq 1) -or ($static.status -eq 'fail') -or (($code -eq 2 -or $static.status -eq 'review') -and !$TargetMod.allowReview)
        if ($blocked) {
            throw "ASSERT static check blocked launch (status=$($static.status) exit=$code), see static.json"
        }
    }

    $baselineDir = $null
    if ($binding -and $binding.baselineSession) {
        if ($binding.baselineSession -cnotmatch '^[a-f0-9]{32}$') { throw 'Invalid baselineSession in mod binding' }
        $candidate = Join-Path $repo "artifacts/bridge/$($binding.baselineSession)"
        if (Test-Path -LiteralPath $candidate -PathType Container) { $baselineDir = $candidate }
    }
    return [ordered]@{ meta = $meta; baselineDir = $baselineDir; failOnNewLogErrors = [bool]($binding -and $binding.failOnNewLogErrors) }
}

function Invoke-RecipeV2Run($Plan, $Report, [string]$Dir, [datetime]$Deadline, $ModContext, [ref]$SessionsRef) {
    $bridge = Join-Path $PSScriptRoot 'Bridge.ps1'
    $journal = Join-Path $repo 'artifacts/bridge/run.json'
    $usesControl = @($Plan.recipe.steps | Where-Object { $_.op -in 'act','screenshot','ui_act','mod_toggle' }).Count -gt 0
    $usesReload = @($Plan.recipe.steps | Where-Object { $_.op -eq 'save_and_reload' }).Count -gt 0
    $targetMod = $Plan.recipe.targetMod

    $script:RecipeDir = $Dir
    $script:RecipeDeadline = $Deadline
    $script:v2Run = $null
    $script:v2Area = $null
    $script:v2SaveId = $Plan.saveId
    $script:v2StartedWrite = $false
    $script:v2PhaseIdx = 0
    $script:v2CurrentSessionEntry = $null

    function Send-V2([string]$Command, [string]$Arg = '', [int]$TimeoutMs = 6000) {
        Test-RecipeDeadline
        if ((Get-Content $journal -Raw | ConvertFrom-Json).key -cne $script:v2Run.key) { throw 'Bridge session changed' }
        $argsMap = @{ Action = $Command; TimeoutMs = $TimeoutMs }
        if ($Arg -ne '') { $argsMap.Arg = $Arg }
        $r = & $bridge @argsMap | ConvertFrom-Json
        if (!$r.state) { throw 'Missing reply' }
        Write-Host "$Command $($r.pid) $($r.state) $($r.reason) frame=$($r.frame)"
        if ($r.state -notin 'connecting','timeout','offline','unknown') {
            if ($r.pid -ne $script:v2Run.process -or $r.adapter -cne 'WotR' -or $r.version -ne 1 -or
                $r.hash -ne $script:v2Run.hashes.'PathfinderBridge.dll') { throw 'Bridge identity mismatch' }
        }
        return $r
    }

    function Wait-V2State([string]$State) {
        $until = [datetime]::UtcNow.AddMinutes(6)
        $dismissed = $false
        while ([datetime]::UtcNow -lt $until) {
            Test-RecipeDeadline
            $r = Send-V2 'status'
            if ($r.state -eq $State -and $r.isolated) {
                if ($State -ne 'area_ready' -or !$r.loadingScreen) {return $r}
                Start-Sleep -Milliseconds 250
                continue
            }
            if ($r.state -eq 'blocked' -and $r.reason -eq 'umm' -and !$dismissed -and $State -eq 'menu_ready') {
                $null = Send-V2 'dismiss'
                $dismissed = $true
            } elseif ($r.state -notin 'loading','connecting','timeout','saving','busy') {
                throw "Expected $State, got $($r.state) $($r.reason)"
            }
            Start-Sleep -Seconds 3
        }
        throw "Timeout waiting for $State"
    }

    function Verify-LoadedMod([string]$PhaseName) {
        if (!$targetMod -or !$ModContext) { return }
        $modId = $targetMod.modId
        $reply = Send-V2 'mod_state' $modId
        $m = $reply.modInfo
        $match = ($null -ne $m) -and $m.found -and $m.active -and
            ($m.mvid -ceq $ModContext.meta.mvid) -and
            (!$targetMod.expectedVersion -or $m.version -ceq $targetMod.expectedVersion)
        $gate = [ordered]@{
            modId = $modId
            phase = $PhaseName
            expectedMvid = $ModContext.meta.mvid
            expectedVersion = $ModContext.meta.version
            actualFound = [bool]($m -and $m.found)
            actualActive = [bool]($m -and $m.active)
            actualVersion = $(if ($m) { $m.version })
            actualMvid = $(if ($m) { $m.mvid })
            actualDllSha256 = $(if ($m) { $m.dllSha256 })
            match = $match
        }
        $gate | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath "$repo/artifacts/bridge/$($script:v2Run.key)/build-check.json"
        $script:v2CurrentSessionEntry.loadedMvid = $gate.actualMvid
        $script:v2CurrentSessionEntry.loadedVersion = $gate.actualVersion
        if (!$match) {
            throw "ASSERT mod_state mismatch ($modId): expected active mvid=$($ModContext.meta.mvid) ver=$($ModContext.meta.version), got found=$($gate.actualFound) active=$($gate.actualActive) mvid=$($gate.actualMvid) ver=$($gate.actualVersion)"
        }
    }

    function Start-V2Session([string]$SessionSaveId, [string]$PhaseName) {
        Test-RecipeDeadline
        $base = Get-SlotInfo (Join-Path $library "$SessionSaveId.zks") -WithPlayer
        if ($base.status -ne 'indexed' -or $base.id -ne $SessionSaveId -or $base.Type -ne 'Manual') {
            throw "Invalid source save $SessionSaveId"
        }
        $startParams = @{ Action = 'start'; SaveId = $SessionSaveId }
        if ($Plan.recipe.mode -eq 'combat') {
            if ($Plan.recipe.steps[0].op -eq 'ability.use') {$startParams.CombatMode='recipe'}
            if ($targetMod.modId -cmatch '^[A-Za-z][A-Za-z0-9_]{2,48}$') {
                # Track only the default UMM entry created during the test. No mod deployment here.
                $startParams.CompanionIds=@($targetMod.modId)
            }
        }
        if ($usesControl) { $startParams.Drive = 'route' }
        if ($usesReload) { $startParams.RecipeMode = $true }
        & $bridge @startParams | Out-Host
        $script:v2Run = Get-Content $journal -Raw | ConvertFrom-Json
        $script:v2SaveId = $SessionSaveId
        $entry = [ordered]@{
            phase = $PhaseName
            key = $script:v2Run.key
            inputSaveId = $SessionSaveId
            wroteSave = $false
            loadedMvid = $null
            loadedVersion = $null
        }
        $script:v2CurrentSessionEntry = $entry
        $SessionsRef.Value += @($entry)
        if (!$Report.session) { $Report.session = $script:v2Run.key }
        $Report.gamePid = $script:v2Run.process
        $script:v2Run.key | Set-Content -LiteralPath "$Dir/$PhaseName.key"

        $menu = Wait-V2State 'menu_ready'
        if ($menu.adapter -cne 'WotR' -or !$menu.game -or !$menu.build) { throw 'Expected WotR adapter with version' }
        foreach ($reqCap in $Plan.verifyAtRuntime) {
            if ($reqCap -in 'load','inspect','unit_state','ui_probe','mod_state','control','save','combat_state','combat_trace','ability.use' -and $menu.capabilities -cnotcontains $reqCap) {
                throw "Bridge missing required capability: $reqCap"
            }
        }
        if (!$Report.build) {
            $Report.build = $menu | Select-Object game,build,hash,version,adapter
        }
        Verify-LoadedMod $PhaseName
        if ($menu.slots -ne 1) { throw 'Expected exactly one slot' }
        $loadReply = Send-V2 'load'
        if ($loadReply.state -ne 'loading') { throw 'Load refused' }
        $ready = Wait-V2State 'area_ready'
        if ($ready.gameId -cne $base.GameId) { throw 'Loaded another campaign save' }
        $script:v2Area = $ready.area
        return $base
    }

    function Stop-V2Session {
        if ($null -eq $script:v2Run) { return }
        try {
            if ($script:v2StartedWrite) {
                $end = [datetime]::UtcNow.AddMinutes(6)
                do {
                    $final = Send-V2 'status'
                    if ($final.state -in 'saved','failed','offline','area_ready') { break }
                    if ([datetime]::UtcNow -gt $end) { throw 'Write state unknown. Inspect run.json before restoring.' }
                    Start-Sleep -Seconds 2
                } while ($true)
                $script:v2StartedWrite = $false
            }
            if ((Get-Content $journal -Raw | ConvertFrom-Json).key -cne $script:v2Run.key) { throw 'Bridge session changed' }
            & $bridge stop | Out-Host
            & $bridge restore | Where-Object { $_ -is [string] } | Out-Host
        } finally {
            $script:v2Run = $null
            $script:v2Area = $null
            $script:v2CurrentSessionEntry = $null
        }
    }

    function Invoke-V2Control([string]$Command, [hashtable]$ExtraArgs) {
        $actionId = [guid]::NewGuid().ToString('N')
        $payloadObj = [ordered]@{ session = $script:v2Run.key; area = $script:v2Area; actionId = $actionId }
        foreach ($k in $ExtraArgs.Keys) { $payloadObj[$k] = $ExtraArgs[$k] }
        $payload = $payloadObj | ConvertTo-Json -Compress -Depth 6
        $wireArg = "2|route|$($script:v2SaveId)|$Command|$payload"
        while ($true) {
            Test-RecipeDeadline
            $reply = Send-V2 'control' $wireArg 10000
            if ($reply.state -cne 'area_ready' -or !$reply.control) {
                throw "Control $Command failed: state=$($reply.state) reason=$($reply.reason)"
            }
            $ctrl = $reply.control | ConvertFrom-Json -Depth 12
            if ($ctrl.status -ceq 'running') {
                Start-Sleep -Milliseconds 350
                continue
            }
            return $ctrl
        }
    }

    $currentBase = $null
    try {
        if ($Report.validation) { $Report.validation.step = 'session-1' }
        $currentBase = Start-V2Session $Plan.saveId 'session-1'
        if ($Plan.recipe.mode -eq 'combat') {
            Invoke-CombatPlan $Plan $Report $Dir $ModContext
            return
        }

        $cbInspect = {
            $reply = Send-V2 'inspect'
            if ($reply.state -eq 'area_ready' -and (!$reply.isolated -or $reply.gameId -cne $currentBase.GameId)) { throw 'Wrong profile' }
            $reply
        }
        $cbInspectUnit = {
            param([string]$FilterJson)
            $reply = Send-V2 'unit_state' $FilterJson
            if ($reply.state -eq 'area_ready' -and (!$reply.isolated -or $reply.gameId -cne $currentBase.GameId)) { throw 'Wrong profile' }
            $reply
        }
        $cbInspectUi = {
            param([string]$FilterJson)
            $reply = Send-V2 'ui_probe' $FilterJson
            if ($reply.state -eq 'area_ready' -and (!$reply.isolated -or $reply.gameId -cne $currentBase.GameId)) { throw 'Wrong profile' }
            $reply
        }
        $cbUiAct = {
            param($Step, $TargetInstance)
            $extra = [ordered]@{ action = $Step.action }
            if ($Step.uiSelector) {
                $t = [ordered]@{}
                if ($Step.uiSelector.name) { $t.name = $Step.uiSelector.name }
                if ($Step.uiSelector.namePrefix) { $t.namePrefix = $Step.uiSelector.namePrefix }
                if ($Step.uiSelector.path) { $t.path = $Step.uiSelector.path }
                if ($Step.uiSelector.component) { $t.component = $Step.uiSelector.component }
                if ($null -ne $Step.uiSelector.index) { $t.index = [int]$Step.uiSelector.index }
                $extra.target = $t
            }
            if ($null -ne $Step.deltaX) { $extra.deltaX = [double]$Step.deltaX }
            if ($null -ne $Step.deltaY) { $extra.deltaY = [double]$Step.deltaY }
            if ($null -ne $Step.steps) { $extra.steps = [int]$Step.steps }
            if ($null -ne $Step.normalizedPosition) { $extra.normalizedPosition = [double]$Step.normalizedPosition }
            if ($Step.groupType) { $extra.groupType = $Step.groupType }
            if ($null -ne $Step.visible) { $extra.visible = [bool]$Step.visible }
            if ($TargetInstance) { $extra.instance = $TargetInstance }
            if ($Step.unitRole) { $extra.role = $Step.unitRole }
            if ($null -ne $Step.unitIndex) { $extra.index = [int]$Step.unitIndex }
            if ($Step.selectMethod) { $extra.method = $Step.selectMethod }
            if ($null -ne $Step.width) { $extra.width = [int]$Step.width }
            if ($null -ne $Step.height) { $extra.height = [int]$Step.height }
            if ($null -ne $Step.restore) { $extra.restore = [bool]$Step.restore }
            Invoke-V2Control 'ui_act' $extra
        }
        $cbModToggle = {
            param($Step)
            Invoke-V2Control 'mod_toggle' @{ modId = $Step.modId; desiredState = $Step.desiredState }
        }
        $cbAct = {
            param($Step, $TargetInstance)
            $extra = [ordered]@{}
            if ($Step.action -ceq 'ability_toggle') {
                $extra.instance = $TargetInstance
                $extra.abilityGuid = $Step.abilityGuid
                $extra.desiredState = $Step.desiredState
            } elseif ($Step.action -ceq 'camera_focus') {
                $extra.instance = $TargetInstance
            }
            Invoke-V2Control $Step.action $extra
        }
        $cbScreenshot = {
            param([string]$StepId)
            $ctrl = Invoke-V2Control 'screenshot' @{}
            if ($ctrl.status -cne 'ok' -or !$ctrl.data -or !$ctrl.data.files -or !@($ctrl.data.files).Count) {
                throw "Screenshot $StepId failed: $($ctrl | ConvertTo-Json -Compress)"
            }
            $srcPng = @($ctrl.data.files)[0]
            if (!(Test-Path -LiteralPath $srcPng -PathType Leaf)) { throw "Missing screenshot file: $srcPng" }
            $shotsDir = Join-Path $Dir 'screenshots'
            New-Item -ItemType Directory -Force -Path $shotsDir | Out-Null
            $destPng = Join-Path $shotsDir "$StepId.png"
            Copy-Item -LiteralPath $srcPng -Destination $destPng -Force
            "screenshots/$StepId.png"
        }
        $cbSaveAndReload = {
            param([string]$StepId)
            $profile = Join-Path $profileRoot $script:v2Run.key
            $script:v2StartedWrite = $true
            $saveReply = Send-V2 'save'
            if ($saveReply.state -eq 'blocked') { $script:v2StartedWrite = $false; throw "Save refused: $($saveReply.reason)" }
            $saved = Wait-V2State 'saved'
            $script:v2StartedWrite = $false
            if ($saved.output -cnotmatch '^Manual_\d+_PFKITRESULT(?:_1)?\.zks$') { throw "Unexpected save output: $($saved.output)" }
            if ((Get-FileHash -LiteralPath "$profile/Manual_1_PFKIT.zks").Hash -cne $script:v2SaveId) { throw 'Isolated source changed during save' }
            $script:v2CurrentSessionEntry.wroteSave = $true
            $newCopy = Import-TestCopy (Join-Path $profile $saved.output)
            if ($newCopy.id -ceq $script:v2SaveId) { throw 'Reload save identical to input' }
            $Report.resultSave = $newCopy.id
            Stop-V2Session
            $script:v2PhaseIdx++
            $nextPhase = "reload-$($script:v2PhaseIdx)"
            if ($Report.validation) { $Report.validation.step = $nextPhase }
            $currentBase = Start-V2Session $newCopy.id $nextPhase
            [ordered]@{ step = $StepId; resultSave = $newCopy.id; session = $script:v2Run.key; area = $script:v2Area }
        }

        Invoke-RecipeSteps $Plan $Report $cbInspect $cbInspectUnit $cbAct $cbScreenshot $cbSaveAndReload $cbInspectUi $cbUiAct $cbModToggle
    } finally {
        Stop-V2Session
    }
}

$watch=[Diagnostics.Stopwatch]::StartNew()
for($n=1;$n -le $MaxAttempts;$n++){
    $dir="$root/attempt-$n"
    New-Item -ItemType Directory $dir |Out-Null
    $report=[ordered]@{id=$ScenarioId;number=$n;source=$SaveId;status='running';checks=@();cleanup=$false}
    $summary.attempts+=@($report)
    Publish-RecipeJson $summary "$root/index.json"
    $v2Sessions = @()
    $modContext = $null
    $plan = $null
    try {
        if (Test-Path "$root/CANCEL") {throw 'CANCELLED'}
        $request=Get-Content "$root/request.json" -Raw
        $mcpBin = if ($McpDll) { $McpDll } else { "$repo/src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll" }
        $verified=dotnet $mcpBin --repo $repo recipes verify $request $Fingerprint
        if ($LASTEXITCODE) {throw "Rejected plan $verified"}
        $plan=($verified |ConvertFrom-Json -DateKind String).plan
        if ($plan.saveId -cne $SaveId) {throw 'Save mismatch'}
        if ($plan.recipe.mode -eq 'combat') {
            if ($MaxAttempts -ne 1) {throw 'Automatic combat retries prohibited'}
            $report.combat=[ordered]@{recipe=$plan.recipe.id;version=$plan.recipe.version;revision=$plan.recipe.revision}
        }
        if ($n -eq 1) {Publish-RecipeJson $plan "$root/plan.json"}
        $deadline=[datetime]::UtcNow.AddSeconds($plan.timeoutSeconds-$watch.Elapsed.TotalSeconds)

        if ($plan.recipe.version -eq 2) {
            if ($plan.recipe.targetMod) {
                $report.validation = [ordered]@{
                    profile = "WOTR/$($plan.recipe.targetMod.modId)"
                    version = 2
                    step = 'preflight'
                    sessions = @()
                }
                $modContext = Invoke-RecipeV2Preflight $plan.recipe.targetMod $dir $report
                Publish-RecipeJson $summary "$root/index.json"
            }
            Invoke-RecipeV2Run $plan $report $dir $deadline $modContext ([ref]$v2Sessions)
        } else {
            & "$PSScriptRoot/SaveCycle.ps1" -SaveId $SaveId -ReadOnly -RecipePlan $plan -RecipeReport $report -RecipeDir $dir -RecipeDeadline $deadline | Out-Host
        }
        $report.status='passed'
    } catch {
        $report.error=$_.Exception.Message
        $report.status=if ($report.error -eq 'CANCELLED') {'cancelled'} elseif ($report.error.StartsWith('ASSERT ')) {'assertion_failed'} else {'infrastructure_failed'}
        $_|Out-String|Set-Content "$dir/error.txt"
    } finally {
        try {
            if (Test-Path "$repo/artifacts/bridge/run.json") {throw 'Bridge journal pending'}
            if ((Get-FileHash "$library/$SaveId.zks").Hash -cne $SaveId) {throw 'Source changed'}
            if ($plan -and $plan.recipe.version -eq 2) {
                foreach ($sess in $v2Sessions) {
                    $folder="$repo/artifacts/bridge/$($sess.key)"
                    $profile="$profileRoot/$($sess.key)"
                    if (!$report.recipeJournal) { $report.recipeJournal="../../../bridge/$($sess.key)/" }
                    if ($sess.phase.StartsWith('reload-')) { $report.reloadJournal="../../../bridge/$($sess.key)/" }
                    $delta=@(Import-Csv "$folder/delta.csv")
                    $report.modChanges=($report.modChanges ?? 0) + $delta.Count
                    $protected=@($delta | Where-Object Path -Match '(\\Pathfinder(Bridge|Token)\\|\.dll$|\\Info\.json$)')
                    $expectedZks = if ($sess.wroteSave) { 2 } else { 1 }
                    if (!(Test-Path "$folder/run.json") -or !(Test-Path "$folder/cloud-after.json") -or
                        (Test-Path "$folder/changed.csv") -or $protected.Count -or
                        (Get-Content "$folder/cloud-before.json" -Raw) -cne (Get-Content "$folder/cloud-after.json" -Raw) -or
                        @(Get-ChildItem -LiteralPath $profile -File -Filter '*.zks').Count -ne $expectedZks -or
                        (Get-FileHash "$profile/Manual_1_PFKIT.zks").Hash -cne $sess.inputSaveId) {
                        throw "Unexpected write or restore mismatch in $($sess.phase)"
                    }
                    if ($plan.recipe.targetMod -and $plan.recipe.targetMod.checkLogs -ne $false) {
                        $logArgs = @()
                        if ($modContext -and $modContext.baselineDir) { $logArgs = @('--baseline', $modContext.baselineDir) }
                        $logsRaw = py -3.13 -B "$repo/src/Metadata/logcheck.py" WOTR $folder @logArgs
                        if ($LASTEXITCODE) { throw "Log analysis failed for $($sess.phase)" }
                        $logsRaw | Set-Content -LiteralPath "$dir/$($sess.phase).logs.json" -Encoding utf8NoBOM
                        $logItems = @($logsRaw | ConvertFrom-Json)
                        $fresh = @($logItems | Where-Object { $null -ne $_.new -and $_.new -gt 0 })
                        $modId = $plan.recipe.targetMod.modId
                        $modErrors = @($logItems | Where-Object { $_.possible_mod -ieq $modId -and ($null -eq $_.new -or $_.new -gt 0) })
                        $report.validation.sessions += [ordered]@{
                            phase = $sess.phase
                            session = $sess.key
                            loadedMvid = $sess.loadedMvid
                            loadedVersion = $sess.loadedVersion
                            totalGroups = $logItems.Count
                            newGroups = $fresh.Count
                            modErrorGroups = $modErrors.Count
                            sample = @($fresh | Select-Object -First 1)
                        }
                        if ($modErrors.Count -gt 0) {
                            $report.newExceptions = @($report.newExceptions) + @($modErrors | ForEach-Object { "$($sess.phase) $($_.possible_mod) $($_.errors -join ',')" })
                        } elseif ($modContext -and $modContext.failOnNewLogErrors -and $fresh.Count -gt 0) {
                            $report.newExceptions = @($report.newExceptions) + @($fresh | ForEach-Object { "$($sess.phase) $($_.errors -join ',')" })
                        }
                    }
                }
                if ($report.status -eq 'passed' -and $report.newExceptions -and @($report.newExceptions).Count -gt 0) {
                    $report.status = 'assertion_failed'
                    $report.error = "ASSERT new log exceptions: $($report.newExceptions[0])"
                }
                if ($report.validation -and $report.status -eq 'passed') {
                    $report.validation.step = 'complete'
                }
            } elseif ($report.session) {
                $folder="$repo/artifacts/bridge/$($report.session)"
                $profile="$profileRoot/$($report.session)"
                $report.recipeJournal="../../../bridge/$($report.session)/"
                $delta=@(Import-Csv "$folder/delta.csv")
                $report.modChanges=$delta.Count
                $protected=@($delta | Where-Object Path -Match '(\\Pathfinder(Bridge|Token)\\|\.dll$|\\Info\.json$)')
                if (!(Test-Path "$folder/run.json") -or !(Test-Path "$folder/cloud-after.json") -or
                    (Test-Path "$folder/changed.csv") -or $protected.Count -or
                    (Get-Content "$folder/cloud-before.json" -Raw) -cne (Get-Content "$folder/cloud-after.json" -Raw) -or
                    @(Get-ChildItem -LiteralPath $profile -File -Filter '*.zks').Count -ne 1 -or
                    (Get-FileHash "$profile/Manual_1_PFKIT.zks").Hash -cne $SaveId) {throw 'Unexpected write or restore mismatch'}
            }
            $report.cleanup=$true
            if ($report.status -eq 'passed' -and (Test-Path "$root/CANCEL")) {$report.status='cancelled'}
        } catch {
            $report.error="Cleanup: $($_.Exception.Message) $($report.error)"
            $report.status='infrastructure_failed'
        }
        if ($report.combat -and $report.session -and $plan.recipe.steps[0].op -eq 'ability.use') {
            try {Read-CombatOrders $report $dir}
            catch {
                $report.status='infrastructure_failed'
                $report.error="Order evidence: $($_.Exception.Message) $($report.error)"
            }
        }
        $report.seconds=[int]$watch.Elapsed.TotalSeconds
        $maxTimeout = if ($plan) { $plan.timeoutSeconds } else { 600 }
        $retry=$plan.recipe.mode -ne 'combat' -and $n -lt $MaxAttempts -and $report.cleanup -and $report.status -eq 'infrastructure_failed' -and
            $report.error -match '^(Timeout waiting|Expected .* got offline)' -and $watch.Elapsed.TotalSeconds -lt $maxTimeout
        if (!$retry) {$summary.status=$report.status}
        $notes=if ($report.combat) {
            $report.combat.command=$report.command
            $report.combat.actionId=$report.actionId
            "$($report.combat.recipe) v$($report.combat.version) · $($report.combat.revision)"
            foreach ($file in 'combat.json','verdict.json','action.json','orders.jsonl') {
                if (Test-Path -LiteralPath "$dir/$file") {"[$file]($file)"}
            }
            foreach ($row in $report.checks) {"- $($row.id) · $($row.result.status) · $($row.result.field)"}
        } else {
            $report.checks | ForEach-Object {"- $($_.id) · $($_.op) · $($_.status) · expected $($_.expected) · actual $($_.actual)"}
        }
        Publish-RecipeJson $report "$dir/report.json"
        @("# $ScenarioId · $($report.status)", "", "Cleanup · $($report.cleanup)", "", $report.error, $notes) | Set-Content "$dir/report.md"
        Publish-RecipeJson $summary "$root/index.json"
    }
    if (!$retry) {break}
}
if ($summary.status -ne 'passed') {exit 1}

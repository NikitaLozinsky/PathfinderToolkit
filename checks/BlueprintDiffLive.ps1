param(
    [Parameter(Mandatory)][string]$SaveId,
    [Parameter(Mandatory)][string]$TokenAttempt,
    [int]$PatchedCost = 777
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/Saves.ps1"

$repo = Split-Path $PSScriptRoot
$bridge = Join-Path $PSScriptRoot 'Bridge.ps1'
$journal = Join-Path $repo 'artifacts/bridge/run.json'
$runTag = (Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + ([guid]::NewGuid().ToString('N').Substring(0, 8))
$outDir = Join-Path $repo "artifacts/blueprint-diff/$runTag"
$ommRoot = Join-Path $outDir 'omm'
$ommModDir = Join-Path $ommRoot 'PathfinderBlueprintDiffProbe'

foreach ($sub in 'Assemblies', 'Blueprints', 'Bundles', 'Localization') {
    New-Item -ItemType Directory -Path (Join-Path $ommModDir $sub) -Force | Out-Null
}

$bloodstoneGuid = '5f5ae4248e3d2bb479007ac219a8e3c2'
$citrineGuid = 'a51ba2a93e7d49247a2e03d069d8d9cf'
$tokenGuid = '94c78aad3d124516bd300efd60b86fb2'
$blessGuid = '90e59f4a4ada87243b7b3535a06d0638'
$weaponFocusGuid = '1e1f627d26ad36f43bbd26cc2bf8ac7e'
$missingGuid = '00000000000000000000000000000001'

@{
    UniqueName  = 'PathfinderBlueprintDiffProbe'
    Version     = '0.1.0'
    DisplayName = 'Pathfinder Blueprint Diff Probe'
    Description = 'Temporary isolated OMM blueprint patch for 14.1.3 acceptance'
    Author      = 'PathfinderToolkit'
    Dependencies = @()
} | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath (Join-Path $ommModDir 'OwlcatModificationManifest.json') -Encoding utf8

@{
    BundlesLayout = @{ m_Guids = @(); m_Bundles = @() }
    BundleDependencies = @{ m_List = @() }
    BlueprintPatches = @(
        @{ Guid = $bloodstoneGuid; Filename = 'Bloodstone.patch.json' }
    )
} | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath (Join-Path $ommModDir 'OwlcatModificationSettings.json') -Encoding utf8

@{ m_Cost = $PatchedCost } | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $ommModDir 'Blueprints/Bloodstone.patch.json') -Encoding utf8

function Send-Bridge([string]$Command, [string]$Arg = '', [int]$TimeoutMs = 10000) {
    $raw = if ($Arg) { & $bridge $Command -Arg $Arg -TimeoutMs $TimeoutMs } else { & $bridge $Command -TimeoutMs $TimeoutMs }
    $obj = $raw | ConvertFrom-Json
    if (!$obj.state) { throw "Missing state for $Command" }
    return @{ Raw = $raw; Obj = $obj }
}

function Wait-BridgeState([string]$Target) {
    $until = [datetime]::UtcNow.AddMinutes(6)
    $dismissed = $false
    while ([datetime]::UtcNow -lt $until) {
        $r = (Send-Bridge status).Obj
        Write-Host "status $($r.pid) $($r.state) $($r.reason) frame=$($r.frame)"
        if ($r.state -eq $Target -and $r.isolated) { return $r }
        if ($r.state -eq 'blocked' -and $r.reason -eq 'umm' -and !$dismissed -and $Target -eq 'menu_ready') {
            $null = Send-Bridge dismiss
            $dismissed = $true
        } elseif ($r.state -notin 'loading', 'connecting', 'timeout', 'saving', 'busy') {
            throw "Expected $Target, got $($r.state) $($r.reason)"
        }
        Start-Sleep -Seconds 3
    }
    throw "Timeout waiting for $Target"
}

$targets = @(
    @{ Name = 'citrine'; Guid = $citrineGuid },
    @{ Name = 'bloodstone'; Guid = $bloodstoneGuid },
    @{ Name = 'token'; Guid = $tokenGuid },
    @{ Name = 'bless'; Guid = $blessGuid },
    @{ Name = 'weapon_focus'; Guid = $weaponFocusGuid },
    @{ Name = 'missing'; Guid = $missingGuid }
)

& $bridge start -SaveId $SaveId -TokenAttempt $TokenAttempt -OmmSourceDir $ommRoot -OmmModName 'PathfinderBlueprintDiffProbe' | Out-Host
$run = Get-Content $journal -Raw | ConvertFrom-Json
try {
    $menu = Wait-BridgeState menu_ready
    if ($menu.capabilities -cnotcontains 'blueprint_state') { throw 'Missing blueprint_state capability' }
    if ($menu.slots -ne 1) { throw 'Expected exactly one slot' }
    $load = (Send-Bridge load).Obj
    if ($load.state -ne 'loading') { throw "Load refused: $($load.state) $($load.reason)" }
    $area = Wait-BridgeState area_ready
    Write-Host "Area ready: game=$($area.game) area=$($area.area) frame=$($area.frame)"

    $bad = (Send-Bridge blueprint_state 'not-a-guid').Obj
    if ($bad.state -ne 'blocked' -or $bad.reason -ne 'invalid_blueprint_request') {
        throw "Expected invalid_blueprint_request, got $($bad.state) $($bad.reason)"
    }
    Write-Host "PASS invalid_blueprint_request rejected"

    foreach ($t in $targets) {
        $res = Send-Bridge blueprint_state $t.Guid 15000
        $snapPath = Join-Path $outDir "$($t.Name).snapshot.json"
        Set-Content -LiteralPath $snapPath -Value $res.Raw -Encoding utf8
        $bp = $res.Obj.blueprint
        Write-Host "Captured $($t.Name): state=$($res.Obj.state) found=$($bp.found) inPack=$($bp.inPack) prov=$($bp.provenance) issues=$(@($bp.issues).Count)"
    }
} finally {
    if (Get-Process -Id $run.process -ErrorAction SilentlyContinue) {
        & $bridge stop | Out-Host
    }
    & $bridge restore | Out-Host
}

Write-Host "--- RUNNING DIFF ANALYSIS ---"
$summary = @()
$reports = @{}
foreach ($t in $targets) {
    $snapPath = Join-Path $outDir "$($t.Name).snapshot.json"
    $diffPath = Join-Path $outDir "$($t.Name).diff.json"
    $diffJson = & py -3.13 -B "$repo/src/Metadata/blueprint_diff.py" $snapPath --expected-game-version $area.game
    $code = $LASTEXITCODE
    Set-Content -LiteralPath $diffPath -Value $diffJson -Encoding utf8
    $d = $diffJson | ConvertFrom-Json
    $reports[$t.Name] = $d
    $summary += [pscustomobject]@{
        Target      = $t.Name
        ExitCode    = $code
        Status      = $d.status
        Fields      = @($d.fields).Count
        Links       = @($d.links).Count
        Attribution = $d.provenance.attribution
        Mods        = (@($d.provenance.attributedMods | ForEach-Object { $_.modId }) -join ',')
    }
}
$summary | Format-Table -AutoSize

if ($reports.citrine.status -ne 'unchanged' -or @($reports.citrine.fields).Count -ne 0) {
    throw "Control citrine expected unchanged, got $($reports.citrine.status)"
}
$costField = @($reports.bloodstone.fields | Where-Object path -ceq 'Data.m_Cost')
if ($reports.bloodstone.status -ne 'modified' -or $costField.Count -ne 1 -or
    $costField[0].dump -ne 60 -or $costField[0].runtime -ne $PatchedCost -or
    $reports.bloodstone.provenance.attribution -ne 'proven_omm_patch' -or
    @($reports.bloodstone.provenance.attributedMods | Where-Object modId -ceq 'PathfinderBlueprintDiffProbe').Count -ne 1) {
    throw "Patched bloodstone assertion failed"
}
if ($reports.token.status -ne 'runtime_only' -or $reports.token.runtime.inPack -ne $false -or
    $reports.token.provenance.attribution -ne 'proven' -or
    @($reports.token.provenance.attributedMods | Where-Object modId -ceq 'PathfinderToken').Count -ne 1) {
    throw "In-memory token assertion failed"
}
if ($reports.weapon_focus.status -eq 'modified' -and
    ($reports.weapon_focus.provenance.attribution -ne 'unknown' -or @($reports.weapon_focus.provenance.attributedMods).Count -ne 0)) {
    throw "Unknown modification falsely attributed to a mod"
}
if ($reports.missing.status -ne 'missing_both') {
    throw "Missing GUID expected missing_both, got $($reports.missing.status)"
}
$conflictOut = & py -3.13 -B "$repo/src/Metadata/blueprint_diff.py" (Join-Path $outDir 'citrine.snapshot.json') --expected-game-version '0.0.0-mismatch'
if ($LASTEXITCODE -ne 2) { throw "Expected exit code 2 on version conflict, got $LASTEXITCODE" }
$conflictObj = $conflictOut | ConvertFrom-Json
if ($conflictObj.status -ne 'conflict' -or $conflictObj.conflicts[0].code -ne 'game_version_mismatch') {
    throw "Expected game_version_mismatch conflict"
}
Write-Host "PASS live 14.1.3 acceptance (control, patched field, new object, unattributed edit, missing, conflict)"
Write-Host "Artifacts saved in $outDir (bridge session $($run.key))"

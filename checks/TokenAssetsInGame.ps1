param(
    [Parameter(Mandatory)][ValidatePattern('^[A-F0-9]{64}$')][string]$SaveId, [switch]$MissingBundle
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/Saves.ps1"
$repo = Split-Path $PSScriptRoot
$bridge = Join-Path $PSScriptRoot 'Bridge.ps1'
$ommRoot = Join-Path $repo 'artifacts\token-omm'
$stageDir = Join-Path $ommRoot 'stage'
$journal = Join-Path $repo 'artifacts\bridge\run.json'

if (Get-Process Wrath -ErrorAction SilentlyContinue) { throw 'Close Wrath.exe first' }
if (Test-Path $journal) { throw 'Pending run.json found; restore first' }
if (!(Test-Path (Join-Path $stageDir 'PathfinderTokenAssets\Bundles\PathfinderTokenAssets_content'))) {
    throw 'Missing staged PathfinderTokenAssets OMM package; run checks/BuildOmmPackage.ps1 first'
}

$expectedPrefabGuid = 'c4e8a1b2f3d44a5e8b9c0d1e2f3a4b01'
$tokenBpGuid = '94c78aad3d124516bd300efd60b86fb2'
$vanillaAgateGuid = 'b1cae77a29e4503438dc200b6b8a007e'

# Build fresh verifiable PathfinderToken attempt
$buildOut = & "$PSScriptRoot/Token.ps1" build
$attempt = ($buildOut | Select-Object -Last 1).attempt
if (!$attempt -or $attempt -notmatch '^[0-9a-f]{32}$') { throw "Could not parse Token build attempt: $($buildOut | ConvertTo-Json -Compress)" }
Write-Host "Built PathfinderToken attempt=$attempt"

$cloudBefore = Get-CloudEvidence
$ommSettings = Join-Path $HOME 'AppData/LocalLow/Owlcat Games/Pathfinder Wrath Of The Righteous/OwlcatModificationManagerSettings.json'
$ommBeforeSha = if (Test-Path $ommSettings) { (Get-FileHash $ommSettings).Hash } else { $null }

function Send-Cmd([string]$Action, [string]$Arg = '', [int]$TimeoutMs = 15000) {
    $raw = if ($Arg) { & $bridge $Action -TimeoutMs $TimeoutMs -Arg $Arg } else { & $bridge $Action -TimeoutMs $TimeoutMs }
    $r = $raw | ConvertFrom-Json -Depth 12
    Write-Host "  $Action $($r.pid) $($r.state) $($r.reason) ok=$($r.assetOk) tris=$($r.assetTriangles) shader=$($r.assetShader)"
    $r
}

$created = $started = $false
try {
    if ($MissingBundle) {
        $source = Join-Path $stageDir PathfinderTokenAssets
        $stageDir = Join-Path $ommRoot "incomplete-$attempt"
        $target = Join-Path $stageDir PathfinderTokenAssets
        $files = 'OwlcatModificationManifest.json','OwlcatModificationSettings.json','Bundles/PathfinderTokenAssets_BlueprintDirectReferences'
        New-Item -ItemType Directory "$target/Bundles" | Out-Null
        $created = $true
        foreach ($name in 'Assemblies','Blueprints','Localization') { New-Item -ItemType Directory "$target/$name" | Out-Null }
        foreach ($file in $files) { Copy-Item -LiteralPath "$source/$file" -Destination "$target/$file" }
    }
    & $bridge start -SaveId $SaveId -TokenAttempt $attempt -Assets -OmmSourceDir $stageDir -OmmModName PathfinderTokenAssets | Out-Host
    $started = $true
    $run = Get-Content $journal -Raw | ConvertFrom-Json
    $snapPath = Join-Path $ommRoot 'explorer-token-ingame.png'
    $res = [ordered]@{
        key = $run.key
        pid = $run.process
        tokenAttempt = $attempt
        expectedPrefabGuid = $expectedPrefabGuid
    }
    $until = [datetime]::UtcNow.AddMinutes(5)
    $dismissed = $false
    while ([datetime]::UtcNow -lt $until) {
        $st = Send-Cmd status '' 6000
        if ($st.state -eq 'menu_ready') { $res.gameVersion = $st.game; $res.tokenMvid = $st.tokenMvid; break }
        if ($st.state -eq 'blocked' -and $st.reason -eq 'umm' -and !$dismissed) {
            $null = Send-Cmd dismiss '' 6000
            $dismissed = $true
        } elseif ($st.state -notin 'loading','connecting','timeout','busy') {
            throw "Unexpected menu state: $($st.state) $($st.reason)"
        }
        Start-Sleep -Seconds 3
    }
    if (!$res.gameVersion) { throw 'Timeout waiting for menu_ready' }

    # Empty first slot forces AssetProbe to resolve PrefabLink.AssetId directly from PathfinderToken's TokenVisualComponent!
    $probe = Send-Cmd asset_probe "resource||$tokenBpGuid|$vanillaAgateGuid|$snapPath"
    $res.probe = $probe

    if ($MissingBundle) {
        if ($probe.assetOk -or $probe.reason -ne 'bundle_missing' -or $probe.assetGuid -cne $expectedPrefabGuid -or
            $probe.assetDetail -notlike '*PathfinderTokenAssets/Bundles/PathfinderTokenAssets_content*') {
            throw "Missing bundle control failed: $($probe.assetDetail)"
        }
        Write-Host $probe.assetDetail
    } else {
        if (!$probe.assetOk) { throw "Resource probe failed: $($probe.assetDetail)" }
        if ($probe.assetGuid -cne $expectedPrefabGuid) { throw "Resolved GUID mismatch: $($probe.assetGuid) vs $expectedPrefabGuid" }
        if ($probe.assetTriangles -ne 130) { throw "Expected 130 triangles, got $($probe.assetTriangles)" }
        if ($probe.assetShader -cne 'Owlcat/Lit' -or !$probe.assetShaderSupported) { throw "Invalid shader: $($probe.assetShader) supported=$($probe.assetShaderSupported)" }
        if ($probe.assetDetail -notmatch 'bundle=PathfinderTokenAssets_content') { throw "Wrong bundle: $($probe.assetDetail)" }
        if ($probe.assetDetail -notmatch 'componentPrefab=c4e8a1b2f3d44a5e8b9c0d1e2f3a4b01') { throw "Missing TokenVisualComponent PrefabLink: $($probe.assetDetail)" }
        if ($probe.assetDetail -notmatch 'tokenIcon=ExplorerToken_Icon:128x128') { throw "Custom OMM icon not bound: $($probe.assetDetail)" }
        if ($probe.assetDetail -notmatch 'vanillaIcon=Agate:4096x4096' -or $probe.assetDetail -notmatch 'sameIcon=False') {
            throw "Vanilla Agate modified or icon shared: $($probe.assetDetail)"
        }
        if ($probe.assetDetail -notmatch 'baseMap=ExplorerToken_Albedo:512x512') { throw "Albedo texture missing on Owlcat/Lit material: $($probe.assetDetail)" }
        if ($probe.assetDetail -notmatch 'magenta=0') { throw "Magenta pixels detected in snapshot: $($probe.assetDetail)" }
    }
} finally {
    if ($started) {
        & $bridge stop | Out-Host
        & $bridge restore | Where-Object { $_ -is [string] } | Out-Host
    }
    if ($MissingBundle -and $created -and $files -and !(Test-Path $journal) -and (Test-Path "$target/Bundles")) {
        foreach ($file in $files) {
            if (!(Test-Path -LiteralPath "$target/$file")) {continue}
            if ((Get-FileHash "$source/$file").Hash -cne (Get-FileHash "$target/$file").Hash) {throw "Changed test file $file"}
            Remove-Item -LiteralPath "$target/$file"
        }
        $log = "$stageDir/PathfinderTokenAssets_Log.txt"
        if (Test-Path -LiteralPath $log) { Move-Item -LiteralPath $log -Destination "$ommRoot/missing-$attempt.log" }
        foreach ($dir in "$target/Assemblies","$target/Blueprints","$target/Localization","$target/Bundles",$target,$stageDir) {
            if (Test-Path -LiteralPath $dir) { [IO.Directory]::Delete($dir) }
        }
    }
}

$cloudAfter = Get-CloudEvidence
$ommAfterSha = if (Test-Path $ommSettings) { (Get-FileHash $ommSettings).Hash } else { $null }
if ($cloudBefore.Hash -cne $cloudAfter.Hash -or $cloudBefore.Change -ne $cloudAfter.Change -or $cloudBefore.Count -ne $cloudAfter.Count) {
    throw 'Steam Cloud changed'
}
if ($ommBeforeSha -cne $ommAfterSha) { throw 'OwlcatModificationManagerSettings.json hash mismatch after restore' }

$res.cloudBefore = $cloudBefore
$res.cloudAfter = $cloudAfter
$res.ommSettingsRestoredByteExact = $true
$reportPath = Join-Path $ommRoot 'ingame-link-report.json'
if ($MissingBundle) { $reportPath = Join-Path $ommRoot 'missing-bundle.json' }
$res | ConvertTo-Json -Depth 10 | Set-Content $reportPath
Write-Host "PASS asset probe missingBundle=$MissingBundle report=$reportPath"

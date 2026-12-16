$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/Saves.ps1"
$repo = Split-Path $PSScriptRoot
$bridge = Join-Path $PSScriptRoot 'Bridge.ps1'
$evalDir = Join-Path $repo 'artifacts\unity-eval'
$journal = Join-Path $repo 'artifacts\bridge\run.json'

if (Get-Process Wrath -ErrorAction SilentlyContinue) { throw 'Close Wrath.exe first' }
if (Test-Path $journal) { throw 'Pending run.json found; restore first' }

$b2019 = Join-Path $evalDir '2019.4.26f1\Build\PfKitProbe\Bundles\PfKitProbe_content'
$b2020 = Join-Path $evalDir '2020.3.48f1-filtered\Build\PfKitProbe\Bundles\PfKitProbe_content'
$ommStage2019 = Join-Path $evalDir 'omm-stage-2019'
if (Test-Path $ommStage2019) { Remove-Item -LiteralPath $ommStage2019 -Recurse -Force }
New-Item -ItemType Directory -Force $ommStage2019 | Out-Null
Copy-Item -Path (Join-Path $evalDir '2019.4.26f1\Build\PfKitProbe') -Destination (Join-Path $ommStage2019 'PfKitProbe') -Recurse -Force
$objFile = Join-Path $repo 'artifacts\token.obj'

foreach ($f in @($b2019, $b2020, $objFile)) {
    if (!(Test-Path $f -PathType Leaf)) { throw "Missing artifact: $f" }
}

$s2019 = Get-Content (Join-Path $evalDir '2019.4.26f1\Build\PfKitProbe\OwlcatModificationSettings.json') -Raw | ConvertFrom-Json
$s2020 = Get-Content (Join-Path $evalDir '2020.3.48f1-filtered\Build\PfKitProbe\OwlcatModificationSettings.json') -Raw | ConvertFrom-Json

# Read actual prefab GUIDs from pass2 logs
$guid2019 = ([regex]::Match((Get-Content (Join-Path $evalDir '2019.4.26f1\pass2-build.log') -Raw), 'prefabGuid=([0-9a-f]{32})')).Groups[1].Value
$guid2020 = ([regex]::Match((Get-Content (Join-Path $evalDir '2020.3.48f1-filtered\pass2-build.log') -Raw), 'prefabGuid=([0-9a-f]{32})')).Groups[1].Value
if (!$guid2019 -or !$guid2020) { throw "Missing prefab GUIDs: 2019=$guid2019 2020=$guid2020" }

$cloudBefore = Get-CloudEvidence
$ommSettings = Join-Path $HOME 'AppData/LocalLow/Owlcat Games/Pathfinder Wrath Of The Righteous/OwlcatModificationManagerSettings.json'
$ommBeforeSha = if (Test-Path $ommSettings) { (Get-FileHash $ommSettings).Hash } else { $null }

function Send-AssetCmd([string]$Action, [string]$Arg = '', [int]$TimeoutMs = 15000) {
    $raw = if ($Arg) { & $bridge $Action -TimeoutMs $TimeoutMs -Arg $Arg } else { & $bridge $Action -TimeoutMs $TimeoutMs }
    $r = $raw | ConvertFrom-Json -Depth 12
    Write-Host "  $Action $($r.pid) $($r.state) $($r.reason) ok=$($r.assetOk) tris=$($r.assetTriangles) shader=$($r.assetShader)"
    $r
}

& $bridge start -Assets -OmmSourceDir $ommStage2019 -OmmModName PfKitProbe | Out-Host
$run = Get-Content $journal -Raw | ConvertFrom-Json
$res = [ordered]@{ key = $run.key; pid = $run.process }
try {
    $until = [datetime]::UtcNow.AddMinutes(5)
    $dismissed = $false
    while ([datetime]::UtcNow -lt $until) {
        $st = Send-AssetCmd status '' 6000
        if ($st.state -eq 'menu_ready') { $res.gameVersion = $st.game; break }
        if ($st.state -eq 'blocked' -and $st.reason -eq 'umm' -and !$dismissed) {
            $null = Send-AssetCmd dismiss '' 6000
            $dismissed = $true
        } elseif ($st.state -notin 'loading','connecting','timeout','busy') {
            throw "Unexpected menu state: $($st.state) $($st.reason)"
        }
        Start-Sleep -Seconds 3
    }
    if (!$res.gameVersion) { throw 'Timeout waiting for menu_ready' }

    $snapDir = Join-Path $evalDir 'snapshots'
    New-Item -ItemType Directory -Force $snapDir | Out-Null

    $res.bundle2019 = Send-AssetCmd asset_probe "bundle|$b2019|$guid2019|$(Join-Path $snapDir 'bundle-2019.png')"
    $res.bundle2020 = Send-AssetCmd asset_probe "bundle|$b2020|$guid2020|$(Join-Path $snapDir 'bundle-2020.png')"
    $res.ommResource2019 = Send-AssetCmd asset_probe "resource|$guid2019|94c78aad3d124516bd300efd60b86fb2|b1cae77a29e4503438dc200b6b8a007e|$(Join-Path $snapDir 'omm-resource-2019.png')"
    $res.runtimeObj = Send-AssetCmd asset_probe "obj|$objFile||$(Join-Path $snapDir 'runtime-obj.png')"
} finally {
    & $bridge stop | Out-Host
    & $bridge restore | Where-Object { $_ -is [string] } | Out-Host
}

$cloudAfter = Get-CloudEvidence
$ommAfterSha = if (Test-Path $ommSettings) { (Get-FileHash $ommSettings).Hash } else { $null }
if ($cloudBefore.Hash -cne $cloudAfter.Hash -or $cloudBefore.Change -ne $cloudAfter.Change -or $cloudBefore.Count -ne $cloudAfter.Count) {
    throw 'Steam Cloud changed'
}
if ($ommBeforeSha -cne $ommAfterSha) { throw 'OwlcatModificationManagerSettings.json hash mismatch after restore' }

$res.cloudBefore = $cloudBefore
$res.cloudAfter = $cloudAfter
$res.ommSettingsRestoredByteExact = ($ommBeforeSha -ceq $ommAfterSha)
$outPath = Join-Path $evalDir 'ingame-report.json'
$res | ConvertTo-Json -Depth 10 | Set-Content $outPath
Write-Host "PASS IN-GAME 06.1.1 EVAL report=$outPath"

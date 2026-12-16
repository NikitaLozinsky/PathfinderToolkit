param(
    [switch]$SingleBuild
)
$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot
$wotr = $env:WOTR_PATH
$refs = $env:WOTR_REFS
if (!$wotr -or !(Test-Path $wotr)) { throw 'WOTR_PATH is not set' }
if (!$refs -or !(Test-Path $refs)) { throw 'WOTR_REFS is not set' }

$templateSrc = Join-Path $refs 'github\WrathModificationTemplate'
$assetsDir = Join-Path $repo 'artifacts\token-assets'
foreach ($f in @('ExplorerToken.obj', 'ExplorerToken_Albedo.png', 'ExplorerToken_Mask.png', 'ExplorerToken_Icon.png')) {
    if (!(Test-Path (Join-Path $assetsDir $f))) { throw "Missing $f; run checks/BuildTokenAssets.ps1 first" }
}

$editors = (Get-Content "$env:APPDATA/UnityHub/editors-v2.json" -Raw | ConvertFrom-Json).data
$unityVer = '2019.4.26f1'
$ed = ($editors | Where-Object version -eq $unityVer).location[0]
if (!$ed -or !(Test-Path $ed)) { throw "Selected Unity editor $unityVer not found" }

$ommRoot = Join-Path $repo 'artifacts\token-omm'
New-Item -ItemType Directory -Force $ommRoot | Out-Null

$fixedGuids = [ordered]@{
    'ExplorerToken.prefab'      = 'c4e8a1b2f3d44a5e8b9c0d1e2f3a4b01'
    'ExplorerToken.mat'         = 'c4e8a1b2f3d44a5e8b9c0d1e2f3a4b02'
    'ExplorerToken_Icon.prefab' = 'c4e8a1b2f3d44a5e8b9c0d1e2f3a4b03'
    'ExplorerToken_Albedo.png'  = 'c4e8a1b2f3d44a5e8b9c0d1e2f3a4b04'
    'ExplorerToken_Mask.png'    = 'c4e8a1b2f3d44a5e8b9c0d1e2f3a4b05'
    'ExplorerToken.obj'         = 'c4e8a1b2f3d44a5e8b9c0d1e2f3a4b06'
    'ExplorerToken_Icon.png'    = 'c4e8a1b2f3d44a5e8b9c0d1e2f3a4b07'
}
# Public entry-point assets indexed by Owlcat's DefaultBundleLayoutManager (.prefab/.mat/.asset)
$publicBundleGuids = [ordered]@{
    'ExplorerToken.prefab'      = $fixedGuids['ExplorerToken.prefab']
    'ExplorerToken.mat'         = $fixedGuids['ExplorerToken.mat']
    'ExplorerToken_Icon.prefab' = $fixedGuids['ExplorerToken_Icon.prefab']
}
$skipDlls = @('mscorlib.dll', 'Unity.ScriptableBuildPipeline.dll', 'Owlcat.SharedTypes.dll')

function Invoke-OmmUnityBuild([string]$Label) {
    $proj = Join-Path $ommRoot $Label
    Write-Host "=== OMM Build [$Label] in Unity $unityVer ==="
    if (Test-Path $proj) { Remove-Item -LiteralPath $proj -Recurse -Force }
    New-Item -ItemType Directory -Force $proj | Out-Null

    foreach ($sub in @('Assets', 'Packages', 'ProjectSettings')) {
        Copy-Item -Path (Join-Path $templateSrc $sub) -Destination (Join-Path $proj $sub) -Recurse -Force
    }
    "m_EditorVersion: $unityVer" | Set-Content (Join-Path $proj 'ProjectSettings\ProjectVersion.txt') -Encoding ascii

    $asmDir = Join-Path $proj 'Assets\PathfinderAssemblies'
    New-Item -ItemType Directory -Force $asmDir | Out-Null
    Get-ChildItem (Join-Path $wotr 'Wrath_Data\Managed') -Filter '*.dll' | ForEach-Object {
        if ($_.Name -notin $skipDlls) { Copy-Item $_.FullName -Destination (Join-Path $asmDir $_.Name) -Force }
    }
    Copy-Item (Join-Path $wotr 'Bundles\utility_shaders') -Destination (Join-Path $proj 'Assets\RenderPipeline\utility_shaders') -Force

    Get-ChildItem (Join-Path $proj 'Assets\RenderPipeline') -Recurse -Include '*.hlsl','*.shader','*.compute' | ForEach-Object {
        $txt = Get-Content $_.FullName -Raw
        if ($txt -and $txt.Contains('Packages/com.unity.render-pipelines.core/ShaderLibrary/')) {
            $txt.Replace('Packages/com.unity.render-pipelines.core/ShaderLibrary/', 'Assets/RenderPipeline/UnityShaders/') |
                Set-Content $_.FullName -NoNewline
        }
    }

    $contentDir = Join-Path $proj 'Assets\Modifications\PathfinderTokenAssets\Content'
    New-Item -ItemType Directory -Force $contentDir | Out-Null
    foreach ($f in @('ExplorerToken.obj', 'ExplorerToken_Albedo.png', 'ExplorerToken_Mask.png', 'ExplorerToken_Icon.png')) {
        Copy-Item (Join-Path $assetsDir $f) -Destination (Join-Path $contentDir $f) -Force
    }
    Copy-Item (Join-Path $PSScriptRoot 'unity\PfKitAssetBuild.cs') -Destination (Join-Path $proj 'Assets\Editor\PfKitAssetBuild.cs') -Force

    $log1 = Join-Path $proj 'pass1-import.log'
    $p1 = Start-Process -FilePath $ed -WindowStyle Hidden -ArgumentList "-batchmode -nographics -quit -projectPath `"$proj`" -logFile `"$log1`"" -PassThru
    if (!$p1.WaitForExit(300000)) { $p1.Kill(); throw "Pass 1 timeout ($Label)" }
    if ($p1.ExitCode -ne 0) { throw "Pass 1 failed ($Label) exit=$($p1.ExitCode)" }

    # Pin deterministic GUIDs in the full valid .meta files Unity generated during pass 1
    foreach ($f in @('ExplorerToken.obj', 'ExplorerToken_Albedo.png', 'ExplorerToken_Mask.png', 'ExplorerToken_Icon.png')) {
        $meta = Join-Path $contentDir "$f.meta"
        if (!(Test-Path $meta)) { throw "Missing generated meta: $meta" }
        $txt = Get-Content $meta -Raw
        $txt = [regex]::Replace($txt, '(?m)^guid:\s*[0-9a-fA-F]{32}\s*$', "guid: $($fixedGuids[$f])")
        Set-Content -Path $meta -Value $txt -NoNewline -Encoding ascii
    }

    $log2 = Join-Path $proj 'pass2-build.log'
    $p2 = Start-Process -FilePath $ed -WindowStyle Hidden -ArgumentList "-batchmode -nographics -quit -projectPath `"$proj`" -executeMethod PfKitAssetBuild.BuildPackage -logFile `"$log2`"" -PassThru
    if (!$p2.WaitForExit(360000)) { $p2.Kill(); throw "Pass 2 timeout ($Label)" }
    if ($p2.ExitCode -ne 0) { throw "Pass 2 failed ($Label) exit=$($p2.ExitCode). See $log2" }

    $verifiedLine = (Select-String -Path $log2 -Pattern 'PFKIT_ASSET_VERIFIED' | Select-Object -Last 1).Line
    if (!$verifiedLine) { throw "Missing PFKIT_ASSET_VERIFIED in $log2" }
    Write-Host "  $verifiedLine"

    $outPkg = Join-Path $proj 'Build\PathfinderTokenAssets'
    $settingsPath = Join-Path $outPkg 'OwlcatModificationSettings.json'
    $bundlePath = Join-Path $outPkg 'Bundles\PathfinderTokenAssets_content'
    if (!(Test-Path $settingsPath) -or !(Test-Path $bundlePath)) {
        throw "Missing OMM outputs in $outPkg"
    }
    $settings = Get-Content $settingsPath -Raw | ConvertFrom-Json
    $guids = @($settings.BundlesLayout.m_Guids)
    foreach ($k in $publicBundleGuids.Keys) {
        if ($publicBundleGuids[$k] -notin $guids) {
            throw "Public bundle GUID for $k ($($publicBundleGuids[$k])) missing from BundlesLayout.m_Guids in $Label"
        }
    }
    [pscustomobject]@{
        label = $Label
        outPkg = $outPkg
        bundlePath = $bundlePath
        bundleSize = (Get-Item $bundlePath).Length
        bundleSha256 = (Get-FileHash $bundlePath).Hash
        layoutGuids = $guids
        fixedGuidsPresent = $true
        verifiedLine = $verifiedLine
        log2 = $log2
    }
}

$b1 = Invoke-OmmUnityBuild 'build-1'
$builds = @($b1)
$idsStable = $true
if (!$SingleBuild) {
    $b2 = Invoke-OmmUnityBuild 'build-2'
    $builds += $b2
    foreach ($k in $publicBundleGuids.Keys) {
        $g = $publicBundleGuids[$k]
        if (($g -notin $b1.layoutGuids) -or ($g -notin $b2.layoutGuids)) { $idsStable = $false }
    }
    if (!$idsStable) { throw 'Stable asset GUIDs diverged between build-1 and build-2' }
}

# Stage clean OMM package (without Intermediate) for Bridge.ps1 -OmmSourceDir
$stageRoot = Join-Path $ommRoot 'stage'
if (Test-Path $stageRoot) { Remove-Item -LiteralPath $stageRoot -Recurse -Force }
New-Item -ItemType Directory -Force $stageRoot | Out-Null
Copy-Item -Path $b1.outPkg -Destination (Join-Path $stageRoot 'PathfinderTokenAssets') -Recurse -Force

$summary = [ordered]@{
    unityVersion = $unityVer
    modName = 'PathfinderTokenAssets'
    fixedGuids = $fixedGuids
    twoBuildsPreservedIds = $idsStable
    stageDir = $stageRoot
    builds = $builds
}
$reportPath = Join-Path $ommRoot 'omm-build-report.json'
$summary | ConvertTo-Json -Depth 10 | Set-Content $reportPath
Write-Host "PASS 06.1.2-06.1.3 OMM build (stableIds=$idsStable) report=$reportPath"

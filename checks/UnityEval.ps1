param(
    [string[]]$Versions = @('2019.4.26f1', '2020.3.48f1')
)
$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot
$wotr = $env:WOTR_PATH
$refs = $env:WOTR_REFS
if (!$wotr -or !(Test-Path $wotr)) { throw 'WOTR_PATH is not set or missing' }
if (!$refs -or !(Test-Path $refs)) { throw 'WOTR_REFS is not set or missing' }

$templateSrc = Join-Path $refs 'github\WrathModificationTemplate'
if (!(Test-Path $templateSrc)) { throw "WrathModificationTemplate not found at $templateSrc" }
$objSrc = Join-Path $repo 'artifacts\token.obj'
if (!(Test-Path $objSrc)) { throw 'artifacts/token.obj missing; run checks/Model.ps1 first' }

$editors = (Get-Content "$env:APPDATA/UnityHub/editors-v2.json" -Raw | ConvertFrom-Json).data
$evalRoot = Join-Path $repo 'artifacts\unity-eval'
New-Item -ItemType Directory -Force $evalRoot | Out-Null

# Fixed stable GUIDs for ProbeToken prefab/material so both Unity versions emit identical AssetIds
$prefabGuid = '6a1f0b2c4e8d41a09c3e5f7b1d2a8c01'
$matGuid    = '6a1f0b2c4e8d41a09c3e5f7b1d2a8c02'

$unityPlayerVer = (Get-Item (Join-Path $wotr 'UnityPlayer.dll')).VersionInfo.ProductVersion
$templateProjVer = (Get-Content (Join-Path $templateSrc 'ProjectSettings\ProjectVersion.txt') -Raw).Trim()
$templateGitRev = (git -C $templateSrc rev-parse --short HEAD 2>$null)
$skipDlls = @('mscorlib.dll', 'Unity.ScriptableBuildPipeline.dll', 'Owlcat.SharedTypes.dll')

$results = @()

foreach ($ver in $Versions) {
    $ed = ($editors | Where-Object version -eq $ver).location[0]
    if (!$ed -or !(Test-Path $ed)) { throw "Unity editor $ver not found in Unity Hub" }

    $proj = Join-Path $evalRoot $ver
    Write-Host "=== Evaluating WrathModificationTemplate in Unity $ver ==="
    if (Test-Path $proj) { Remove-Item -LiteralPath $proj -Recurse -Force }
    New-Item -ItemType Directory -Force $proj | Out-Null

    # Copy template cleanly without touching the original repository
    foreach ($sub in @('Assets', 'Packages', 'ProjectSettings')) {
        Copy-Item -Path (Join-Path $templateSrc $sub) -Destination (Join-Path $proj $sub) -Recurse -Force
    }
    "m_EditorVersion: $ver" | Set-Content (Join-Path $proj 'ProjectSettings\ProjectVersion.txt') -Encoding ascii

    # Replicate ProjectSetup.cs headlessly (Managed DLLs + utility_shaders)
    $asmDir = Join-Path $proj 'Assets\PathfinderAssemblies'
    New-Item -ItemType Directory -Force $asmDir | Out-Null
    Get-ChildItem (Join-Path $wotr 'Wrath_Data\Managed') -Filter '*.dll' | ForEach-Object {
        if ($_.Name -notin $skipDlls) {
            Copy-Item $_.FullName -Destination (Join-Path $asmDir $_.Name) -Force
        }
    }
    Copy-Item (Join-Path $wotr 'Bundles\utility_shaders') -Destination (Join-Path $proj 'Assets\RenderPipeline\utility_shaders') -Force

    # Fix shader #includes beforehand (as ToolsMenu.SetupRenderPipeline does)
    Get-ChildItem (Join-Path $proj 'Assets\RenderPipeline') -Recurse -Include '*.hlsl','*.shader','*.compute' | ForEach-Object {
        $txt = Get-Content $_.FullName -Raw
        if ($txt -and $txt.Contains('Packages/com.unity.render-pipelines.core/ShaderLibrary/')) {
            $txt.Replace('Packages/com.unity.render-pipelines.core/ShaderLibrary/', 'Assets/RenderPipeline/UnityShaders/') |
                Set-Content $_.FullName -NoNewline
        }
    }

    # Add probe content with deterministic GUIDs + eval script
    $probeContent = Join-Path $proj 'Assets\Modifications\PfKitProbe\Content'
    New-Item -ItemType Directory -Force $probeContent | Out-Null
    Copy-Item $objSrc -Destination (Join-Path $probeContent 'token.obj') -Force
    Copy-Item (Join-Path $PSScriptRoot 'unity\PfKitEval.cs') -Destination (Join-Path $proj 'Assets\Editor\PfKitEval.cs') -Force

    # Pre-seed .meta files with fixed GUIDs (actual assets created/updated in Unity keeping GUIDs)
    @"
fileFormatVersion: 2
guid: $matGuid
NativeFormatImporter:
  externalObjects: {}
  mainObjectFileID: 2100000
"@ | Set-Content (Join-Path $probeContent 'ProbeToken.mat.meta') -Encoding ascii

    @"
fileFormatVersion: 2
guid: $prefabGuid
PrefabImporter:
  externalObjects: {}
"@ | Set-Content (Join-Path $probeContent 'ProbeToken.prefab.meta') -Encoding ascii

    # Pass 1: Initial import / compile (as README prescribes close & reopen after Setup project)
    $log1 = Join-Path $proj 'pass1-import.log'
    Write-Host "  Pass 1 (import)..."
    $p1 = Start-Process -FilePath $ed -WindowStyle Hidden -ArgumentList "-batchmode -nographics -quit -projectPath `"$proj`" -logFile `"$log1`"" -PassThru
    if (!$p1.WaitForExit(300000)) { $p1.Kill(); throw "Pass 1 timeout for $ver" }
    Write-Host "  Pass 1 exit=$($p1.ExitCode)"

    # Pass 2: BuildProbe
    $log2 = Join-Path $proj 'pass2-build.log'
    Write-Host "  Pass 2 (BuildProbe)..."
    $p2 = Start-Process -FilePath $ed -WindowStyle Hidden -ArgumentList "-batchmode -nographics -quit -projectPath `"$proj`" -executeMethod PfKitEval.BuildProbe -logFile `"$log2`"" -PassThru
    if (!$p2.WaitForExit(300000)) { $p2.Kill(); throw "Pass 2 timeout for $ver" }
    Write-Host "  Pass 2 exit=$($p2.ExitCode)"

    $log2Text = if (Test-Path $log2) { Get-Content $log2 -Raw } else { '' }
    $compileErrors = @(Select-String -Path $log2 -Pattern 'error CS\d+' | Select-Object -First 10 | ForEach-Object { $_.Line.Trim() })
    $doneLine = (Select-String -Path $log2 -Pattern 'PFKIT_EVAL_DONE' | Select-Object -Last 1).Line
    $shaderLine = (Select-String -Path $log2 -Pattern 'PFKIT_EVAL_SHADER' | Select-Object -Last 1).Line
    $tplErrLine = (Select-String -Path $log2 -Pattern 'PFKIT_EVAL_TEMPLATE_ERROR|PFKIT_EVAL_TEMPLATE_BUILD' | Select-Object -Last 1).Line

    $ommOut = Join-Path $proj 'Build\PfKitProbe'
    $ommBundle = Join-Path $ommOut 'Bundles\pfkitprobe_assets'
    $rawBundle = Join-Path $proj 'BuildRawBundle\pfkitprobe_raw'

    $entry = [ordered]@{
        unityVersion = $ver
        pass1Exit = $p1.ExitCode
        pass2Exit = $p2.ExitCode
        compileErrorCount = $compileErrors.Count
        sampleCompileErrors = $compileErrors
        shaderLine = $shaderLine
        templateResult = $tplErrLine
        doneLine = $doneLine
        ommBuildExists = (Test-Path $ommOut)
        ommBundlePath = if (Test-Path $ommBundle) { $ommBundle } else { $null }
        ommBundleSize = if (Test-Path $ommBundle) { (Get-Item $ommBundle).Length } else { 0 }
        rawBundlePath = if (Test-Path $rawBundle) { $rawBundle } else { $null }
        rawBundleSize = if (Test-Path $rawBundle) { (Get-Item $rawBundle).Length } else { 0 }
        pass1Log = $log1
        pass2Log = $log2
    }
    $results += [pscustomobject]$entry
    Write-Host "  Result $ver : ommBundle=$($entry.ommBundleSize)B rawBundle=$($entry.rawBundleSize)B compileErrors=$($entry.compileErrorCount)"
}

$report = [ordered]@{
    unityPlayerVersion = $unityPlayerVer
    templateProjectVersion = $templateProjVer
    templateGitRev = $templateGitRev
    probePrefabGuid = $prefabGuid
    probeMaterialGuid = $matGuid
    editors = $results
}
$reportPath = Join-Path $evalRoot 'eval-report.json'
$report | ConvertTo-Json -Depth 10 | Set-Content $reportPath
Write-Host "Eval report written to $reportPath"
Get-Content $reportPath

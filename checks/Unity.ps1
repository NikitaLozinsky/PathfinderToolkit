$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot
$editors = (Get-Content "$env:APPDATA/UnityHub/editors-v2.json" -Raw | ConvertFrom-Json).data
foreach ($version in '2019.4.26f1','2020.3.48f1') {
    $editor = ($editors | Where-Object version -eq $version).location[0]
    $project = Join-Path $repo "artifacts/Unity-$version"
    $log = Join-Path $project 'check.log'
    New-Item -ItemType Directory -Force -Path "$project/Assets/Editor","$project/Packages","$project/ProjectSettings" | Out-Null
    Copy-Item "$repo/artifacts/token.obj" "$project/Assets/"
    Copy-Item "$PSScriptRoot/TokenCheck.cs" "$project/Assets/Editor/"
    '{"dependencies":{}}' | Set-Content "$project/Packages/manifest.json" -Encoding ascii
    "m_EditorVersion: $version" | Set-Content "$project/ProjectSettings/ProjectVersion.txt" -Encoding ascii
    $process = Start-Process -FilePath $editor -WindowStyle Hidden -ArgumentList "-batchmode -nographics -quit -projectPath `"$project`" -executeMethod TokenCheck.Run -logFile `"$log`"" -PassThru
    if (!$process.WaitForExit(180000)) {
        $process.Kill()
        throw "Timeout $version. See $log"
    }
    if ($process.ExitCode -ne 0 -or !(Select-String -LiteralPath $log -SimpleMatch "TOKEN_OK $version triangles=144" -Quiet)) {
        throw "Failed $version. See $log"
    }
    Write-Output "PASS $version"
}

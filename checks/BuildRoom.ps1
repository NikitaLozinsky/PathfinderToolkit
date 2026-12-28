$ErrorActionPreference='Stop'
$version='2020.3.48f1'
$editor=((Get-Content "$env:APPDATA/UnityHub/editors-v2.json" -Raw | ConvertFrom-Json).data | Where-Object version -eq $version).location[0]
$project=Join-Path (Split-Path $PSScriptRoot) 'artifacts/UnityRoom21-2020'
New-Item -ItemType Directory -Force -Path "$project/Assets/Editor","$project/Packages","$project/ProjectSettings" | Out-Null
Copy-Item "$PSScriptRoot/unity/RoomBuild.cs" "$project/Assets/Editor/"
'{"dependencies":{"com.unity.modules.assetbundle":"1.0.0","com.unity.modules.physics":"1.0.0"}}' | Set-Content "$project/Packages/manifest.json" -Encoding ascii
"m_EditorVersion: $version" | Set-Content "$project/ProjectSettings/ProjectVersion.txt" -Encoding ascii
$log="$project/build.log"
$p=Start-Process -FilePath $editor -WindowStyle Hidden -ArgumentList "-batchmode -nographics -quit -projectPath `"$project`" -executeMethod RoomBuild.Build -logFile `"$log`"" -PassThru
if (!$p.WaitForExit(240000) -or $p.ExitCode -ne 0 -or !(Select-String -LiteralPath $log -SimpleMatch "ROOM_OK $version" -Quiet)) {throw "Build failed. See $log"}
Get-FileHash "$project/Bundles/pfkitroom21.scenes"

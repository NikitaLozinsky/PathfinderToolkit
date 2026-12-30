$ErrorActionPreference="Stop"
. "$PSScriptRoot/Saves.ps1"
. "$PSScriptRoot/CleanPlayer.ps1"
$homeDir="$PSScriptRoot/../artifacts/marathon/umm-test-$([guid]::NewGuid().ToString('N'))"
$key=[guid]::NewGuid().ToString('N')
$folder="$homeDir/backup"
$mods="$homeDir/PfKitPlayerMods"
$null=New-Item -ItemType Directory $folder
$config="$homeDir/Config.xml"
$paramsPath="$homeDir/Params.xml"
$run=[ordered]@{key=$key;companionIds=@('DemoAlpha','DemoBeta')}
function Save-Session { $run|ConvertTo-Json|Set-Content "$folder/owner.json" }
'<Config><ModsDirectory>Mods</ModsDirectory></Config>' |Set-Content $config
'<Param><WindowWidth>1920</WindowWidth><LastUpdateCheck>1</LastUpdateCheck><ModParams><Mod Id="UserMod"/></ModParams></Param>' |Set-Content $paramsPath
$first=(Get-FileHash $config).Hash
$second=(Get-FileHash $paramsPath).Hash
Copy-Item $paramsPath "$folder/Params.before.xml"
Set-CleanPlayerDirectory
if(([xml](Get-Content $config -Raw)).Config.ModsDirectory -cne 'PfKitPlayerMods' -or !(Test-Path "$folder/owner.json")){throw 'UMM test configuration'}
'<Param><WindowWidth>1920</WindowWidth><LastUpdateCheck>7</LastUpdateCheck><ModParams><Mod Id="DemoBeta"/><Mod Id="DemoAlpha"/></ModParams></Param>' | Set-Content $paramsPath
Restore-CleanPlayerDirectory
Restore-CleanPlayerDirectory
if((Get-FileHash $config).Hash -cne $first -or (Get-FileHash $paramsPath).Hash -cne $second){throw 'UMM test restore'}
$run.ownsBridge=$true
'<Param><WindowWidth>1920</WindowWidth><ModParams><Mod Id="PathfinderBridge"/><Mod Id="DemoAlpha"/><Mod Id="DemoBeta"/></ModParams></Param>' | Set-Content $paramsPath
Restore-CleanPlayerDirectory
if ((Get-FileHash $paramsPath).Hash -cne $second) {throw 'UMM lab restore'}
'<Param><WindowWidth>1920</WindowWidth><ModParams><Mod Id="SomeoneElse"/></ModParams></Param>'| Set-Content $paramsPath
try{Restore-CleanPlayerDirectory;throw 'Missed conflict'}catch{if($_.Exception.Message -notlike 'Unexpected UMM mod list*'){throw}}
if(!([IO.File]::ReadAllText($paramsPath).Contains("SomeoneElse"))){throw 'UMM conflict lost'}
"PASS player and lab install, cleanup twice, conflict preserved"

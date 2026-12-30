param(
    [Parameter(Mandatory)][ValidateSet('start','status','dismiss','cancel','stop','restore','ordinary','load','save','inspect','grant','inventory','filter','capture','dialog_open','dialog_state','dialog_select','dialog_close','story_move','story_prepare','asset_probe','area_units','party_state','unit_state','ui_probe','mod_state','blueprint_state','combat_state','combat_trace','ability.use','control','quest_complete','auto_check')] [string]$Action,
    [ValidateSet('WotR','Kingmaker')][string]$Adapter='WotR',
    [int]$TimeoutMs=6000,
    [string]$SaveId,
    [switch]$KmReadOnly, [switch]$KmStory,
    [ValidateSet('None','Varnhold')][string]$KmCampaign='None',
    [string]$TokenAttempt,
    [string]$StaleAttempt,
    [ValidateSet('route','lab')][string]$Drive, [switch]$CompanionTest, [switch]$OpenMeeting, [switch]$FullParty, [switch]$RosterCycle, [switch]$ProgressionCycle,
    [switch]$Story, [string]$StoryLabId, [switch]$RomanceLab,
    [ValidatePattern('^[A-Za-z][A-Za-z0-9_]{2,48}$')][string[]]$CompanionIds,
    [hashtable]$PlayerWitness,
    [switch]$CleanPlayer,
    [ValidateSet('manual','recipe')][string]$CombatMode,
    [switch]$RecipeMode, [switch]$WeaponModels, [switch]$BladePoses,
    [switch]$Assets,
    [string]$OmmSourceDir,
    [string]$OmmModName,
    [string]$Arg
)
$ErrorActionPreference='Stop'
. "$PSScriptRoot/Saves.ps1"
$repo=Split-Path $PSScriptRoot
$km=$Adapter -eq 'Kingmaker'
if ($CombatMode -and ($km -or $Action -ne 'start' -or $SaveId -cnotmatch '^[A-F0-9]{64}\z' -or
    $Drive -or $RecipeMode -or $Story -or $StoryLabId -or $CompanionTest -or $TokenAttempt -or $StaleAttempt -or
    $PlayerWitness -or $CleanPlayer -or $Assets -or $WeaponModels -or $BladePoses -or $OmmSourceDir -or $OmmModName)) {
    throw 'Expected a dedicated isolated WotR combat session'
}
if ($RomanceLab -and (!$StoryLabId -or $Drive)) {throw 'Expected isolated romance lab copies'}
if ($StoryLabId) {
    if ($StoryLabId -cnotmatch '^[a-f0-9]{32}\z' -or $Action -ne 'start' -or
        ($km -and !$KmStory) -or (!$km -and !$Story) -or
        $SaveId -cnotmatch '^[A-F0-9]{64}\z' -or ($Drive -and $Drive -ne 'lab') -or $PlayerWitness -or
        $CompanionTest -or $CompanionIds -or $TokenAttempt -or $RecipeMode -or $Assets) { throw 'Invalid story lab' }
    if (!$km -and !$Drive) {
        $library=Join-Path $repo "artifacts/story/lab-$StoryLabId/copies"
        Assert-LocalFolder $library
    }
}
if ($KmReadOnly -or $KmStory -or $KmCampaign -ne 'None') {
    if (!$km -or $Action -ne 'start' -or $SaveId -cnotmatch '^[A-F0-9]{64}\z' -or
        $KmReadOnly.IsPresent -eq $KmStory.IsPresent) {throw 'Expected Kingmaker start with a copy and one mode'}
}
if ($km) {
    . "$PSScriptRoot/KingmakerSaves.ps1"
    if ($StoryLabId) {
        $kmLibrary=Join-Path $repo "artifacts/kingmaker/story/lab-$StoryLabId/copies"
        Assert-LocalFolder $kmLibrary
    }
    if ($Action -like 'combat_*' -or $Action -eq 'ability.use' -or $Drive -or $Action -eq 'ordinary' -or $TokenAttempt -or $StaleAttempt -or $Story -or $RecipeMode -or $Assets -or $OmmSourceDir -or $OmmModName) {throw 'unsupported_command'}
    if ($Action -eq 'start' -and !$SaveId) {throw 'Kingmaker requires isolated profile'}
    $gameRoot=$env:KM_PATH
    $processName='Kingmaker'
    $appId=640820
    $work=Join-Path $repo 'artifacts/kingmaker/bridge'
    $bin=Join-Path $repo 'src/Kingmaker/bin/Release/net48'
} else {
    $gameRoot=$env:WOTR_PATH
    $processName='Wrath'
    $appId=1184370
    $work=Join-Path $repo 'artifacts/bridge'
    $bin=Join-Path $repo 'src/Bridge/bin/Release/net48'
}
if ($env:PFKIT_BASELINE_BRIDGE) {
    $baseline=(Resolve-Path -LiteralPath $env:PFKIT_BASELINE_BRIDGE).Path
    $manifest=Get-Content (Join-Path $baseline 'manifest.json') -Raw | ConvertFrom-Json -AsHashtable
    foreach ($name in 'Info.json','PathfinderBridge.dll') {
        if ((Get-FileHash (Join-Path $baseline "bridge/$name")).Hash -ne $manifest["files"]["bridge/$name"]) {throw 'Baseline bridge hash mismatch'}
    }
    $bin=Join-Path $baseline 'bridge'
}
$state=Join-Path $work 'run.json'
if (!$km -and $Action -notin 'start','ordinary' -and (Test-Path $state)) {
    $CleanPlayer=[bool](Get-Content $state -Raw | ConvertFrom-Json).cleanPlayer
}
if ($CleanPlayer) {
    if ($km) {throw 'Clean player supports WotR only'}
    . "$PSScriptRoot/CleanPlayer.ps1"
}
$client=Join-Path $repo 'src/Client/bin/Release/net8.0-windows/Client.dll'
$game=Join-Path $gameRoot "$processName.exe"
$mods=Join-Path $gameRoot 'Mods'
if ($CleanPlayer) {$mods=Join-Path $gameRoot 'PfKitPlayerMods'}
$dest=Join-Path $mods PathfinderBridge
$tokenDest=Join-Path $mods PathfinderToken
$paramsPath=Join-Path $gameRoot "${processName}_Data/Managed/UnityModManager/Params.xml"
$ommSettingsPath=Join-Path $HOME 'AppData/LocalLow/Owlcat Games/Pathfinder Wrath Of The Righteous/OwlcatModificationManagerSettings.json'
$files='Info.json','PathfinderBridge.dll'
function Get-ModManifest {
    Get-ChildItem -LiteralPath $mods -Recurse -File | Get-FileHash | Select-Object Path,Hash
}
function Save-Session {
    $run | ConvertTo-Json | Set-Content "$state.tmp"
    Move-Item "$state.tmp" $state -Force
}
if ($Action -in 'start','ordinary') {
    $menuOnly = $Action -eq 'ordinary' -and $CompanionIds
    if ($CleanPlayer) {
        Assert-LocalFolder $mods
        $cleanLab=$Action -eq 'start' -and $Drive -eq 'lab' -and $Story -and !$PlayerWitness -and
            $SaveId -cmatch '^[A-F0-9]{64}$' -and !$TokenAttempt -and !$CompanionTest -and !$Assets -and
            !$OmmSourceDir -and !$OmmModName -and !$WeaponModels -and !$BladePoses -and !$RecipeMode
        if ((!$PlayerWitness -and !$menuOnly -and !$cleanLab) -or !$CompanionIds -or
            (Compare-Object @($CompanionIds) @(Get-ChildItem -LiteralPath $mods -Force -Name))) {
            throw 'Expected a clean WotR directory and only the declared packages'
        }
    }
    if ($menuOnly -and ($km -or $SaveId -or $PlayerWitness -or $Drive -or $Story -or $TokenAttempt -or
        $CompanionTest -or $OmmSourceDir -or $OmmModName -or $Assets -or $WeaponModels -or $BladePoses -or
        $RecipeMode -or $KmReadOnly -or (Test-Path "$mods/PfPlayerWitness"))) {throw 'Invalid menu-only launch'}
    if ($PlayerWitness -and ($km -or $Action -ne 'start' -or $SaveId -cnotmatch '^[A-F0-9]{64}$' -or
        'PfPlayerWitness' -cnotin $CompanionIds -or $Drive -or $Story -or $TokenAttempt -or $CompanionTest -or
        $OmmSourceDir -or $Assets -or $WeaponModels -or $BladePoses -or $RecipeMode)) {throw 'Invalid isolated player check'}
    if (Get-Process Wrath,Kingmaker -ErrorAction SilentlyContinue) {throw 'Game already running'}
    $other=if ($km) {'artifacts/bridge/run.json'} else {'artifacts/kingmaker/bridge/run.json'}
    if (Test-Path "$repo/$other") {throw 'Other adapter has an unfinished session'}
    if (Test-Path $state) {throw 'Unfinished run. Inspect run.json and restore first.'}
    if (Test-Path $dest) {throw 'Mod folder already exists'}
    $required=if ($menuOnly) {$game} elseif ($PlayerWitness) {@($game,"$mods/PfPlayerWitness/PfPlayerWitness.dll")} else {@($game,$client,"$bin/Info.json","$bin/PathfinderBridge.dll")}
    foreach ($path in $required) {
        if (!(Test-Path -LiteralPath $path -PathType Leaf)) {throw "Missing $path"}
    }
    if ($StaleAttempt -and !$TokenAttempt) {throw 'Expected build required'}
    if ($TokenAttempt) {
        if ($Action -ne 'start' -or $SaveId -cnotmatch '^[A-F0-9]{64}$') {throw 'Token requires isolated copy'}
        if (Test-Path $tokenDest) {throw 'Token folder already exists'}
        $expected=& "$PSScriptRoot/Token.ps1" verify -Attempt $TokenAttempt
        $package=$expected
        if ($StaleAttempt) {
            $package=& "$PSScriptRoot/Token.ps1" verify -Attempt $StaleAttempt
            if ($expected.version -ne $package.version -or $expected.mvid -eq $package.mvid) {throw 'Need distinct modules of same version'}
        }
    }
    $steam=Get-Process steam -ErrorAction Stop | Select-Object -First 1
    $key=[guid]::NewGuid().ToString('N')
    $folder=Join-Path $work $key
    New-Item -ItemType Directory $folder | Out-Null
    Get-ModManifest | Export-Csv "$folder/before.csv"
    if (Test-Path $paramsPath) {Copy-Item $paramsPath "$folder/Params.before.xml"}
    if ($SaveId) {
        if ($Action -ne 'start') {throw 'Only explicit test sessions can load saves'}
        if ($km) {New-KmProfile $key $SaveId $folder -ReadOnly:$KmReadOnly -Story:$KmStory -Campaign $KmCampaign}
        else {
            if ($SaveId -and $SaveId -ne 'empty' -and $SaveId -cmatch '^[A-F0-9]{64}$' -and
                (Get-SlotInfo "$library/$SaveId.zks").CompatibilityVersion -ne 2) {throw 'wrong_game_or_campaign'}
            New-IsolatedProfile $key $SaveId $folder
        }
    }
    $run=[ordered]@{adapter=$Adapter;saveId=$SaveId;key=$key; drive=$Drive; companionTest=[bool]$CompanionTest; ownsBridge=$false; ownsToken=$false; ownsOmm=$false; process=0; start=''; ordinary=($Action -eq 'ordinary'); hashes=@{}}
    if ($CombatMode) {$run.combatMode=$CombatMode}
    if ($StoryLabId) {$run.storyLabId=$StoryLabId}
    if ($RomanceLab) {$run.romanceLab=$true}
    if ($km) {$run.kmCampaign=$KmCampaign;$run.kmStory=[bool]$KmStory;$run.kmReadOnly=[bool]$KmReadOnly}
    if ($PlayerWitness) {$run.ordinary=$true; $run.playerCheck=$true; $files=@()}
    if ($menuOnly) {
        $files=@()
        $run.menuOnly=$true
        Get-CloudEvidence | ConvertTo-Json | Set-Content "$folder/cloud-before.json"
        Get-OriginalHashes | Export-Csv "$folder/originals.csv"
    }
    if ($CompanionIds) {
        if (!$menuOnly -and ($km -or !$SaveId -or $Action -ne 'start')) {throw 'Companions require an isolated WotR session'}
        $run.companionIds=$CompanionIds
    }
    if ($CleanPlayer) {$run.cleanPlayer=$true}
    if ($OmmSourceDir -or $OmmModName -or $CleanPlayer) {
        if (!$CleanPlayer) {
            if ($Action -ne 'start' -or !$OmmSourceDir -or !$OmmModName) {throw 'OmmSourceDir and OmmModName must be provided together in start mode'}
            if (!(Test-Path -LiteralPath $OmmSourceDir -PathType Container)) {throw "Missing OmmSourceDir $OmmSourceDir"}
            $run.ommSourceDir = (Resolve-Path -LiteralPath $OmmSourceDir).Path
            $run.ommModName = $OmmModName
        }
        if (Test-Path -LiteralPath $ommSettingsPath -PathType Leaf) {
            Copy-Item -LiteralPath $ommSettingsPath -Destination "$folder/OmmSettings.before.json"
            $run.ommSettingsExisted = $true
            $run.ommSettingsBeforeSha = (Get-FileHash -LiteralPath $ommSettingsPath).Hash
        } else {
            $run.ommSettingsExisted = $false
        }
    }
    if ($TokenAttempt) {
        $run.expected=$expected
        $run.token=$package
    }
    foreach ($file in $files) {$run.hashes[$file]=(Get-FileHash "$bin/$file").Hash}
    if (Get-Process Wrath,Kingmaker -ErrorAction SilentlyContinue) {throw 'Game already running'}
    New-Item -ItemType File $state | Out-Null
    Save-Session
    try {
        if (!$PlayerWitness -and !$menuOnly) {
            New-Item -ItemType Directory $dest | Out-Null
            $run.ownsBridge=$true
            Save-Session
            foreach ($file in $files) {Copy-Item "$bin/$file" $dest}
        }

        if ($TokenAttempt) {
            New-Item -ItemType Directory $tokenDest | Out-Null
            $run.ownsToken=$true
            Save-Session
            $source="$repo/artifacts/token/$($package.attempt)/package"
            Copy-Item "$source/Info.json","$source/PathfinderToken.dll" $tokenDest
            if ((Get-FileHash "$tokenDest/Info.json").Hash -ne $package.infoSha256 -or
                (Get-FileHash "$tokenDest/PathfinderToken.dll").Hash -ne $package.dllSha256) {throw 'Token copy mismatch'}
        }
        if ($CleanPlayer) {Set-CleanPlayerDirectory}
        if ($run.ommModName -or $CleanPlayer) {
            $ommObj = if ($run.ommSettingsExisted) { Get-Content -LiteralPath $ommSettingsPath -Raw | ConvertFrom-Json -AsHashtable } else { @{} }
            $srcList = @()
            if ($ommObj.ContainsKey('SourceDirectories') -and $ommObj['SourceDirectories']) { $srcList = @($ommObj['SourceDirectories']) }
            if ($run.ommSourceDir -notin $srcList) { $srcList += $run.ommSourceDir }
            $enList = @()
            if ($ommObj.ContainsKey('EnabledModifications') -and $ommObj['EnabledModifications']) { $enList = @($ommObj['EnabledModifications']) }
            if ($run.ommModName -notin $enList) { $enList += $run.ommModName }
            if ($CleanPlayer) {$srcList=@(); $enList=@()}
            $ommObj['SourceDirectories'] = $srcList
            $ommObj['EnabledModifications'] = $enList
            $ommDir = Split-Path $ommSettingsPath
            if (!(Test-Path $ommDir)) { New-Item -ItemType Directory -Force $ommDir | Out-Null }
            $tmp = "$ommSettingsPath.$key.tmp"
            $ommObj | ConvertTo-Json -Depth 100 | Set-Content -LiteralPath $tmp -Encoding utf8
            $run.ommInstalledSha = (Get-FileHash -LiteralPath $tmp).Hash
            $run.ownsOmm = $true
            Save-Session
            if ($run.ommSettingsExisted) {
                if ((Get-FileHash $ommSettingsPath).Hash -cne $run.ommSettingsBeforeSha) {throw 'Concurrent OMM update'}
                [IO.File]::Replace($tmp,$ommSettingsPath,"$folder/OmmSettings.backup.json")
            } else { [IO.File]::Move($tmp,$ommSettingsPath) }
        }
        $steamReady=[datetime]::UtcNow.AddSeconds(45)
        while ([datetime]::UtcNow -lt $steamReady) {
            $app=Get-ItemProperty "HKCU:\Software\Valve\Steam\Apps\$appId" -ErrorAction SilentlyContinue
            if (!$app -or (!$app.Running -and !$app.Updating)) {break}
            Start-Sleep -Milliseconds 500
        }
        $launchArgs="-applaunch $appId"
        if (!$run.ordinary) {$launchArgs+=" -pfkit=$key"}
        if ($SaveId -and !$PlayerWitness) {$launchArgs+=" -pfprofile=$SaveId"}
        if ($KmReadOnly) {$launchArgs+=" -pfkmreadonly"}
        if ($KmStory) {$launchArgs+=" -pfkmstory"}
        if ($RomanceLab) {$launchArgs+=" -pfromancelab"}
        if ($KmCampaign -eq 'Varnhold') {$launchArgs+=" -pfkmvarnhold"}
        if ($TokenAttempt) {$launchArgs+=" -pftoken=$($expected.mvid)"}
        if ($Drive -and $SaveId -and !$run.ordinary) {$launchArgs+=" -pfdrive=$Drive"}
        if ($Story) {$launchArgs+=" -pfstory"}
        if ($StoryLabId -and $Drive) {$launchArgs+=" -pfstorylab"}
        if ($RosterCycle -and $CompanionTest -and $SaveId) {$launchArgs+=" -pfroster"}
        if ($ProgressionCycle -and $CompanionTest -and $SaveId) {$launchArgs+=" -pfprogression"}
        if ($BladePoses) {$launchArgs+=" -pfbladeposes"}
        if ($WeaponModels) {$launchArgs+=" -pfweapons"}
        if ($CombatMode) {$launchArgs+=" -pfcombat=$CombatMode"}
        if ($RecipeMode) {$launchArgs+=" -pfrecipe"}
        if ($CompanionTest -and $Story) {
            if ($OpenMeeting) {$launchArgs+=" -pfmeeting"}
            if ($FullParty) {$launchArgs+=" -pffullparty"}
        }
        if ($Assets) {$launchArgs+=" -pfassets"}
        Start-Process -FilePath $steam.Path -ArgumentList $launchArgs -WindowStyle Hidden
    } catch {
        if (!(Get-Process $processName -ErrorAction SilentlyContinue)) {& $PSCommandPath restore -Adapter $Adapter | Out-Host}
        throw
    }
    $deadline=[datetime]::UtcNow.AddSeconds(120)
    do {
        Start-Sleep -Milliseconds 400
        $proc=Get-Process $processName -ErrorAction SilentlyContinue
        if ([datetime]::UtcNow -gt $deadline) {throw 'Steam launch timeout'}
        # Steam may replace a bootstrap process before its image path is readable.
        if (@($proc).Count -gt 1) {throw 'Unexpected game process'}
        $identity=$null
        if ($proc -and $proc.Path) {
            if ($proc.Path -ne $game) {throw 'Unexpected game process'}
            $identity=Get-CimInstance Win32_Process -Filter "ProcessId=$($proc.Id)"
        }
    } until ($identity.CommandLine -and !$proc.HasExited)
    if ($TokenAttempt -and !$identity.CommandLine.Contains("-pftoken=$($expected.mvid)")) {throw 'Missing token gate'}
    if ($identity.ParentProcessId -ne $steam.Id -or (!$run.ordinary -and !$identity.CommandLine.Contains("-pfkit=$key"))) {
        throw 'Steam session mismatch'
    }
    $run.process=$proc.Id
    $run.start=$proc.StartTime.ToUniversalTime().Ticks.ToString()
    Save-Session
    if ($PlayerWitness) {
        if ($identity.CommandLine -match '\s-pf' -or (Test-Path $dest)) {throw 'Unexpected game instrumentation'}
        $permit=Join-Path $profileRoot "approve-$($proc.Id).json"
        $record=$PlayerWitness + @{session=$key;pid=$proc.Id;copy=$SaveId}
        $record | ConvertTo-Json | Set-Content "$profileRoot/$key.tmp"
        [IO.File]::Move("$profileRoot/$key.tmp",$permit)
    }
    "Started PID=$($proc.Id) ordinary=$($run.ordinary)"
    return
}
if (!(Test-Path $state)) {
    if ($Action -eq 'restore') { 'No pending installation'; return }
    if ($Action -eq 'status') { '{"state":"offline","reason":"no_session"}'; return }
    throw 'Missing run.json'
}
$run=Get-Content $state -Raw | ConvertFrom-Json -AsHashtable
if ($run.adapter -and $run.adapter -ne $Adapter) {throw "Wrong adapter"}
if ($run.key -notmatch '^[0-9a-f]{32}$') {throw 'Invalid session'}
$folder=Join-Path $work $run.key
$proc=Get-Process -Id $run.process -ErrorAction SilentlyContinue
if ($Action -eq 'restore') {
    if (Get-Process $processName -ErrorAction SilentlyContinue) {throw 'Close game first'}
    # Older journals predate the ownership flags.
    if ($run.ownsBridge -ne $false -and (Test-Path -LiteralPath $dest)) {
        if ((Get-Item $dest).Attributes -band [IO.FileAttributes]::ReparsePoint) {throw 'Unexpected link'}
        foreach ($item in Get-ChildItem -LiteralPath $dest -Force) {
            if ($item.Name -match '^PathfinderBridge\.dll\.\d+\.cache$' -and !$item.PSIsContainer) {continue}
            if ($item.Name -notin $files -or $item.PSIsContainer -or (Get-FileHash $item.FullName).Hash -ne $run.hashes[$item.Name]) {
                throw "Preserved conflict $item"
            }
        }
        Move-Item -LiteralPath $dest -Destination (Join-Path $folder 'installed')
    }
    if ($run.ownsToken -ne $false -and $run.token -and (Test-Path -LiteralPath $tokenDest)) {
        if ((Get-Item $tokenDest).Attributes -band [IO.FileAttributes]::ReparsePoint) {throw 'Unexpected token link'}
        $known=@{'Info.json'=$run.token.infoSha256; 'PathfinderToken.dll'=$run.token.dllSha256}
        foreach ($item in Get-ChildItem -LiteralPath $tokenDest -Force) {
            if ($item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {throw "Unexpected token path $item"}
            if ($item.Name -match '^PathfinderToken\.dll\.\d+\.cache$') {continue}
            if ((Get-FileHash -LiteralPath $item.FullName).Hash -ne $known[$item.Name]) {throw "Preserved conflict $item"}
        }
        Move-Item -LiteralPath $tokenDest -Destination (Join-Path $folder 'token')
    }
    try {
        if ($CleanPlayer) {Restore-CleanPlayerDirectory}
    } finally {
        if ($run.ownsOmm -eq $true) {
            $current = if (Test-Path $ommSettingsPath) { (Get-FileHash $ommSettingsPath).Hash }
            if ($run.ommInstalledSha -and $current -ne $run.ommInstalledSha -and $current -ne $run.ommSettingsBeforeSha) {
                throw "Concurrent OMM update preserved. Inspect $folder before restoring."
            }
            if ($run.ommSettingsExisted -eq $true) {
                Copy-Item -LiteralPath "$folder/OmmSettings.before.json" -Destination $ommSettingsPath -Force
                if ((Get-FileHash -LiteralPath $ommSettingsPath).Hash -cne $run.ommSettingsBeforeSha) {
                    throw 'Failed to restore OwlcatModificationManagerSettings.json byte-exactly'
                }
            } elseif (Test-Path -LiteralPath $ommSettingsPath) {
                Remove-Item -LiteralPath $ommSettingsPath -Force
            }
        }
    }
    $logs=Join-Path $HOME 'AppData/LocalLow/Owlcat Games/Pathfinder Wrath Of The Righteous'
    if ($km) {
        $logs=$kmRoot
        if (Test-Path "$logs/output_log.txt") {Copy-Item "$logs/output_log.txt" $folder}
    }
    foreach ($log in "$(Split-Path $paramsPath)/Log.txt","$logs/Player.log","$logs/GameLogFull.txt") {
        if (Test-Path $log) {Copy-Item $log $folder}
    }
    # UMM appends a default record to Params.xml even when Bridge stays inactive.
    # Only remove this exact new record, preserving all other settings.
    $ids=@()
    if ($run.ownsBridge -ne $false) {$ids+='PathfinderBridge'}
    if ($run.ownsToken -ne $false -and $run.token) {$ids+='PathfinderToken'}
    if ($run.companionTest) {$ids+='PathfinderTestCompanion'}
    foreach ($id in $run.companionIds) {
        if ($id -cnotmatch '^[A-Za-z][A-Za-z0-9_]{2,48}$') {throw 'Invalid companion ID'}
        $ids+=$id
    }
    foreach ($id in $ids) {
        if ((Test-Path "$folder/Params.before.xml") -and (Test-Path $paramsPath) -and
            !(Select-String -Path "$folder/Params.before.xml" -SimpleMatch ('Id="'+$id+'"') -Quiet)) {
            $xml=[IO.File]::ReadAllText($paramsPath)
            $pattern='(?m)^    <Mod Id="PathfinderBridge" Enabled="true">\s*<Hotkey>\s*<keyCode>None</keyCode>\s*<modifiers>0</modifiers>\s*</Hotkey>\s*</Mod>\r?\n'.Replace('PathfinderBridge',$id)
            if ([regex]::Matches($xml,$pattern).Count -eq 1) {
                Copy-Item $paramsPath "$folder/Params.$id.after.xml"
                $newXml=$xml -replace $pattern,''
                $null=[xml]$newXml
                if ($xml -cne [IO.File]::ReadAllText($paramsPath)) {throw 'Concurrent UMM update'}
                [IO.File]::WriteAllText("$paramsPath.pfkit",$newXml)
                [IO.File]::Replace("$paramsPath.pfkit",$paramsPath,"$folder/Params.$id.backup.xml")
            } elseif ($xml.Contains(('Id="'+$id+'"'))) {Write-Warning "Preserved non-default $id preferences"}
        }
    }
    Get-ModManifest | Export-Csv "$folder/after.csv"
    $delta=Compare-Object (Import-Csv "$folder/before.csv") (Import-Csv "$folder/after.csv") -Property Path,Hash
    $delta | Export-Csv "$folder/delta.csv"
    if (Test-Path -LiteralPath "$folder/ready.json") {
        Move-Item -LiteralPath "$folder/ready.json" -Destination "$folder/ready.closed.json"
    }
    if ($km) {
        Move-KmSidecar $folder
        Test-KmProfile $run $folder
    }
    $profileBase=if ($km) {$kmProfiles} else {$profileRoot}
    $journal=Join-Path $profileBase "$($run.key).timeline.jsonl"
    if (Test-Path -LiteralPath $journal) {
        if ((Get-Item -LiteralPath $journal).LinkType) {throw 'Linked story timeline'}
        Move-Item -LiteralPath $journal -Destination "$folder/timeline.jsonl"
    }
    Move-Item -LiteralPath $state -Destination "$folder/run.json"
    if (!$km -and ($run.saveId -or $run.menuOnly)) {Test-IsolatedProfile $folder}
    "Restored. Differences: $(@($delta).Count)"
    $delta | Select-Object -First 10 Path,SideIndicator
    return
}
if (!$run.process) {throw 'Launch incomplete. Inspect the session before restore.'}
if (!$proc) { '{"state":"offline","reason":"exit"}' | Tee-Object -FilePath "$folder/events.jsonl" -Append; return }
if ($proc.Path -ne $game -or $proc.StartTime.ToUniversalTime().Ticks.ToString() -ne $run.start) {throw 'Unexpected process'}
if ($Action -eq 'stop') {
    if ($run.saveId -and (Test-Path "$folder/last-step.json")) {
        $step=Get-Content "$folder/last-step.json" -Raw|ConvertFrom-Json
        if ($step.session -cne $run.key -or $step.pid -ne $run.process -or $step.start -cne $run.start) {throw 'Journal identity mismatch'}
        if ($step.writePending) {throw 'Write outcome unknown. Read status before closing.'}
    }
    if ($run.saveId -and (Test-Path "$folder/events.jsonl")) {
        $last=Get-Content "$folder/events.jsonl" -Tail 1 | ConvertFrom-Json
        if ($last.state -eq 'saving') {throw 'Write pending. Wait for saved status before closing.'}
    }
    if (!$proc.CloseMainWindow()) {throw 'Unable to request window close'}
    if (!$proc.WaitForExit(60000)) {throw 'Game still running'}
    return
}
if ($PSBoundParameters.ContainsKey('Arg') -and $null -ne $Arg -and $Arg -ne '') {
    dotnet $client $Action $run.process $run.key $run.hashes['PathfinderBridge.dll'] $TimeoutMs $Arg | Tee-Object -FilePath "$folder/events.jsonl" -Append
} else {
    dotnet $client $Action $run.process $run.key $run.hashes['PathfinderBridge.dll'] $TimeoutMs | Tee-Object -FilePath "$folder/events.jsonl" -Append
}

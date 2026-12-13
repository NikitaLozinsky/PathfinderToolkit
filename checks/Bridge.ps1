param(
    [Parameter(Mandatory)][ValidateSet('start','status','dismiss','cancel','stop','restore','ordinary','load','save')] [string]$Action,
    [int]$TimeoutMs=6000,
    [string]$SaveId
)
$ErrorActionPreference='Stop'
. "$PSScriptRoot/Saves.ps1"
$repo=Split-Path $PSScriptRoot
$work=Join-Path $repo 'artifacts/bridge'
$state=Join-Path $work 'run.json'
$bin=Join-Path $repo 'src/Bridge/bin/Release/net48'
$client=Join-Path $repo 'src/Client/bin/Release/net8.0-windows/Client.dll'
$game=Join-Path $env:WOTR_PATH 'Wrath.exe'
$mods=Join-Path $env:WOTR_PATH 'Mods'
$dest=Join-Path $mods PathfinderBridge
$paramsPath=Join-Path $env:WOTR_PATH 'Wrath_Data/Managed/UnityModManager/Params.xml'
$files='Info.json','PathfinderBridge.dll'
function Get-ModManifest {
    Get-ChildItem -LiteralPath $mods -Recurse -File | Get-FileHash | Select-Object Path,Hash
}
function Save-Session {
    $run | ConvertTo-Json | Set-Content "$state.tmp"
    Move-Item "$state.tmp" $state -Force
}
if ($Action -in 'start','ordinary') {
    if (Get-Process Wrath -ErrorAction SilentlyContinue) {throw 'Wrath already running'}
    if (Test-Path $state) {throw 'Unfinished run. Inspect run.json and restore first.'}
    if (Test-Path $dest) {throw 'Mod folder already exists'}
    foreach ($path in $game,$client,"$bin/Info.json","$bin/PathfinderBridge.dll") {
        if (!(Test-Path -LiteralPath $path -PathType Leaf)) {throw "Missing $path"}
    }
    $steam=Get-Process steam -ErrorAction Stop | Select-Object -First 1
    $key=[guid]::NewGuid().ToString('N')
    $folder=Join-Path $work $key
    New-Item -ItemType Directory $folder | Out-Null
    Get-ModManifest | Export-Csv "$folder/before.csv"
    if (Test-Path $paramsPath) {Copy-Item $paramsPath "$folder/Params.before.xml"}
    if ($SaveId) {
        if ($Action -ne 'start') {throw 'Only explicit test sessions can load saves'}
        New-IsolatedProfile $key $SaveId $folder
    }
    $run=[ordered]@{saveId=$SaveId;key=$key; process=0; start=''; ordinary=($Action -eq 'ordinary'); hashes=@{}}
    foreach ($file in $files) {$run.hashes[$file]=(Get-FileHash "$bin/$file").Hash}
    if (Get-Process Wrath -ErrorAction SilentlyContinue) {throw 'Wrath already running'}
    New-Item -ItemType File $state | Out-Null
    Save-Session
    New-Item -ItemType Directory $dest | Out-Null
    foreach ($file in $files) {Copy-Item "$bin/$file" $dest}

    $launchArgs='-applaunch 1184370'
    if (!$run.ordinary) {$launchArgs+=" -pfkit=$key"}
    if ($SaveId) {$launchArgs+=" -pfprofile=$SaveId"}
    Start-Process -FilePath $steam.Path -ArgumentList $launchArgs -WindowStyle Hidden
    $deadline=[datetime]::UtcNow.AddSeconds(55)
    do {
        Start-Sleep -Milliseconds 400
        $proc=Get-Process Wrath -ErrorAction SilentlyContinue
        if ([datetime]::UtcNow -gt $deadline) {throw 'Steam launch timeout'}
    } until ($proc)
    if (@($proc).Count -ne 1 -or $proc.Path -ne $game) {throw 'Unexpected game process'}
    $identity=Get-CimInstance Win32_Process -Filter "ProcessId=$($proc.Id)"
    if ($identity.ParentProcessId -ne $steam.Id -or (!$run.ordinary -and !$identity.CommandLine.Contains("-pfkit=$key"))) {
        throw 'Steam session mismatch'
    }
    $run.process=$proc.Id
    $run.start=$proc.StartTime.ToUniversalTime().Ticks.ToString()
    Save-Session
    "Started PID=$($proc.Id) ordinary=$($run.ordinary)"
    return
}
if (!(Test-Path $state)) {
    if ($Action -eq 'restore') { 'No pending installation'; return }
    if ($Action -eq 'status') { '{"state":"offline","reason":"no_session"}'; return }
    throw 'Missing run.json'
}
$run=Get-Content $state -Raw | ConvertFrom-Json -AsHashtable
if ($run.key -notmatch '^[0-9a-f]{32}$') {throw 'Invalid session'}
$folder=Join-Path $work $run.key
$proc=Get-Process -Id $run.process -ErrorAction SilentlyContinue
if ($Action -eq 'restore') {
    if (Get-Process Wrath -ErrorAction SilentlyContinue) {throw 'Close game first'}
    if (Test-Path -LiteralPath $dest) {
        if ((Get-Item $dest).Attributes -band [IO.FileAttributes]::ReparsePoint) {throw 'Unexpected link'}
        foreach ($item in Get-ChildItem -LiteralPath $dest -Force) {
            if ($item.Name -match '^PathfinderBridge\.dll\.\d+\.cache$' -and !$item.PSIsContainer) {continue}
            if ($item.Name -notin $files -or $item.PSIsContainer -or (Get-FileHash $item.FullName).Hash -ne $run.hashes[$item.Name]) {
                throw "Preserved conflict $item"
            }
        }
        Move-Item -LiteralPath $dest -Destination (Join-Path $folder 'installed')
    }
    $logs=Join-Path $HOME 'AppData/LocalLow/Owlcat Games/Pathfinder Wrath Of The Righteous'
    foreach ($log in "$env:WOTR_PATH/Wrath_Data/Managed/UnityModManager/Log.txt","$logs/Player.log","$logs/GameLogFull.txt") {
        if (Test-Path $log) {Copy-Item $log $folder}
    }
    # UMM appends a default record to Params.xml even when Bridge stays inactive.
    # Only remove this exact new record, preserving all other settings.
    if ((Test-Path "$folder/Params.before.xml") -and (Test-Path $paramsPath) -and
        !(Select-String -Path "$folder/Params.before.xml" -SimpleMatch 'Id="PathfinderBridge"' -Quiet)) {
        $xml=[IO.File]::ReadAllText($paramsPath)
        $pattern='(?m)^    <Mod Id="PathfinderBridge" Enabled="true">\s*<Hotkey>\s*<keyCode>None</keyCode>\s*<modifiers>0</modifiers>\s*</Hotkey>\s*</Mod>\r?\n'
        if ([regex]::Matches($xml,$pattern).Count -eq 1) {
            Copy-Item $paramsPath "$folder/Params.after.xml"
            $newXml=$xml -replace $pattern,''
            $null=[xml]$newXml
            if ($xml -cne [IO.File]::ReadAllText($paramsPath)) {throw 'Concurrent UMM update'}
            [IO.File]::WriteAllText("$paramsPath.pfkit",$newXml)
            [IO.File]::Replace("$paramsPath.pfkit",$paramsPath,"$folder/Params.backup.xml")
        } elseif ($xml.Contains('Id="PathfinderBridge"')) {Write-Warning 'Preserved non-default Bridge preferences'}
    }
    Get-ModManifest | Export-Csv "$folder/after.csv"
    $delta=Compare-Object (Import-Csv "$folder/before.csv") (Import-Csv "$folder/after.csv") -Property Path,Hash
    $delta | Export-Csv "$folder/delta.csv"
    Move-Item -LiteralPath $state -Destination "$folder/run.json"
    if ($run.saveId) {Test-IsolatedProfile $folder}
    "Restored. Differences: $(@($delta).Count)"
    $delta | Select-Object -First 10 Path,SideIndicator
    return
}
if (!$proc) { '{"state":"offline","reason":"exit"}' | Tee-Object -FilePath "$folder/events.jsonl" -Append; return }
if ($proc.Path -ne $game -or $proc.StartTime.ToUniversalTime().Ticks.ToString() -ne $run.start) {throw 'Unexpected process'}
if ($Action -eq 'stop') {
    if ($run.saveId -and (Test-Path "$folder/events.jsonl")) {
        $last=Get-Content "$folder/events.jsonl" -Tail 1 | ConvertFrom-Json
        if ($last.state -eq 'saving') {throw 'Write pending. Wait for saved status before closing.'}
    }
    if (!$proc.CloseMainWindow()) {throw 'Unable to request window close'}
    if (!$proc.WaitForExit(60000)) {throw 'Game still running'}
    return
}
dotnet $client $Action $run.process $run.key $run.hashes['PathfinderBridge.dll'] $TimeoutMs | Tee-Object -FilePath "$folder/events.jsonl" -Append

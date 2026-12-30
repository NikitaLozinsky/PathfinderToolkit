# A scenario uses a verified copy. MenuOnly just observes a normal Steam launch.
[CmdletBinding(DefaultParameterSetName='Session')]
param(
    [Parameter(Mandatory,ParameterSetName='Session')][ValidatePattern('^[A-F0-9]{64}$')][string]$SaveId,
    [Parameter(Mandatory)][string[]]$Package,
    [Parameter(Mandatory,ParameterSetName='Session')][scriptblock]$Scenario,
    [Parameter(ParameterSetName='Session')][string]$CancelFile,
    [Parameter(ParameterSetName='Session')][hashtable]$PlayerWitness,
    [switch]$CleanPlayer,
    [Parameter(ParameterSetName='Session')][switch]$CleanLab,
    [Parameter(Mandatory,ParameterSetName='Menu')][switch]$MenuOnly
)
$ErrorActionPreference='Stop'
. "$PSScriptRoot/Saves.ps1"
$repo=Split-Path $PSScriptRoot
$bridge=Join-Path $PSScriptRoot Bridge.ps1
$journal="$repo/artifacts/bridge/run.json"
$mods=Join-Path $env:WOTR_PATH Mods
if ($CleanLab -and ($CleanPlayer -or $PlayerWitness)) {throw 'Clean lab includes Bridge and requires its own session'}
if ($CleanPlayer -and !$PlayerWitness -and !$MenuOnly) {throw 'Clean player only supports menu and witness checks'}
$isolatedMods=$CleanPlayer -or $CleanLab
if ($isolatedMods) {
    $mods=Join-Path $env:WOTR_PATH 'PfKitPlayerMods'
}
$case="$repo/artifacts/marathon/run-$([guid]::NewGuid().ToString('N'))"
if (!$MenuOnly) {
    $inputSlot=Get-SlotInfo "$library/$SaveId.zks" -WithPlayer
    if ($inputSlot.status -ne 'indexed' -or $inputSlot.id -cne $SaveId -or $inputSlot.Type -ne 'Manual' -or
        $inputSlot.CompatibilityVersion -ne 2) {throw 'Invalid local WotR copy'}
}
Assert-LocalFolder $mods
Assert-LocalFolder $case
if ((Get-Process Wrath,Kingmaker -ErrorAction Ignore) -or (Test-Path $journal)) {throw 'Another game or session is active'}

function Get-PackageFiles([string]$Dir,[string]$Id) {
    Assert-LocalFolder $Dir
    $files=@{}
    foreach ($item in Get-ChildItem -LiteralPath $Dir -Recurse -Force) {
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {throw "Unexpected link $item"}
        if ($item.PSIsContainer -or $item.Name -match "^$Id\.dll\.\d+\.cache(?:\.pdb)?$") {continue}
        $files[[IO.Path]::GetRelativePath($Dir,$item.FullName)]=(Get-FileHash -LiteralPath $item.FullName).Hash
    }
    $files
}

function Read-Game([string]$Command,[string]$Arg='') {
    if ((Get-Content $journal -Raw | ConvertFrom-Json).key -cne $run.key) {throw 'Session changed'}
    if (!(Get-Process -Id $run.process -ErrorAction Ignore)) {throw "Game exited before $Command"}
    # The client returns structured connecting/timeout states with exit code 1 during startup.
    $PSNativeCommandUseErrorActionPreference=$false
    $reply=& $bridge $Command -Arg $Arg -TimeoutMs 15000 | ConvertFrom-Json
    if (!$reply.state) {throw "Missing Bridge state for $Command"}
    if ($reply.state -notin 'connecting','timeout','loading' -and
        ($reply.pid -ne $run.process -or $reply.hash -cne $run.hashes.'PathfinderBridge.dll' -or
        (!$reply.isolated -and $reply.reason -ne 'umm'))) {throw "Unexpected reply to $Command, $($reply.state) $($reply.reason)"}
    $reply
}

function Wait-Game([string]$State) {
    $until=[datetime]::UtcNow.AddMinutes(6)
    $dismissed=$false
    do {
        $reply=Read-Game status
        Write-Host "$State -> $($reply.state) $($reply.reason) frame=$($reply.frame)"
        if ($reply.state -eq $State -and $reply.isolated) {
            if ($CancelFile -and $State -ne 'saved' -and (Test-Path -LiteralPath $CancelFile)) {
                throw 'Route cancelled'
            }
            return $reply
        }
        if ($State -eq 'menu_ready' -and $reply.reason -eq 'umm' -and !$dismissed) {
            $null=Read-Game dismiss
            $dismissed=$true
        } elseif ($reply.state -notin 'connecting','timeout','loading','busy','saving') {
            throw "Expected $State, received $($reply.state) $($reply.reason)"
        }
        Start-Sleep -Seconds 3
    } while ([datetime]::UtcNow -lt $until)
    throw "Timeout waiting for $State"
}

function Invoke-GameAction([string]$Name,[hashtable]$Fields=@{},[string[]]$ExpectedStatus=@('ok'),[switch]$MovingScene) {
    if ($MovingScene -and $Name -ne 'story_view') {throw 'Only a read can be skipped on transition'}
    $action=[guid]::NewGuid().ToString('N')
    $argsJson=(@{actionId=$action;session=$run.key;area=$ready.area}+$Fields) | ConvertTo-Json -Compress -Depth 7
    $request="2|lab|$SaveId|$Name|$argsJson"
    $until=[datetime]::UtcNow.AddSeconds(195)
    do {
        $reply=Read-Game control $request
        if ($MovingScene -and ($reply.state -eq 'loading' -or ($reply.area -and $reply.area -cne $ready.area))) {
            return $null
        }
        if ($reply.state -in 'timeout','connecting','busy' -or
            ($reply.state -in 'loading','saving' -and $Name -in 'area_enter','area_return','world_prepare','world_enter','rest')) {
            Start-Sleep -Milliseconds 500
            continue
        }
        if (!$reply.control) {throw "$Name missing control reply, $($reply.state) $($reply.reason)"}
        $v=$reply.control | ConvertFrom-Json
        if ($v.status -in $ExpectedStatus) {
            if ($Name -in 'area_enter','area_return','world_prepare','world_enter') {
                if ($v.data.area -cne $Fields.destination -or $v.data.from -cne $ready.area) {throw 'Unexpected area change'}
                $ready.area=$v.data.area
            }
            Write-Host "$Name $($v.status) $action"
            return $v.data
        }
        if ($v.status -ne 'running') {throw "$Name $($reply.state) $($reply.reason) $($reply.control)"}
        Start-Sleep -Milliseconds 250
    } while ([datetime]::UtcNow -lt $until)
    throw "Timeout $Name $action"
}

function Save-ModelPreview($actor,[int[]]$angles=@(0,90),[string]$prefix='model') {
    foreach ($angle in $angles) {
        $preview=Invoke-GameAction model_preview @{instance=$actor.instance;angle=$angle}
        foreach ($file in $preview.files) {
            Copy-Item -LiteralPath $file -Destination "$case/$prefix-$angle$([IO.Path]::GetExtension($file))"
        }
    }
}

function Save-GameCopy {
    $reply=Read-Game save
    if ($reply.state -ne 'saving') {throw "Save refused $($reply.state) $($reply.reason)"}
    $saved=Wait-Game saved
    Import-GameCopy $saved.output
}

function Import-GameCopy([string]$Name) {
    if ($Name -cnotmatch '^Manual_\d+_PFKITRESULT(?:_1)?\.zks$' -or
        (Get-FileHash "$profileRoot/$($run.key)/Manual_1_PFKIT.zks").Hash -cne $SaveId) {throw 'Unexpected save output or input change'}
    $result=Import-TestCopy (Join-Path "$profileRoot/$($run.key)" $Name)
    $result.id | Set-Content "$case/output.id"
    Write-Host "Saved copy $($result.id)"
    $result.id
}

New-Item -ItemType Directory $case | Out-Null
Write-Host "Evidence $case"
$installed=@{}
if ($isolatedMods) {New-Item -ItemType Directory -Path $mods | Out-Null}
try {
    if ($PlayerWitness) {
        $Package+="$PSScriptRoot/Witness/bin/Release/net48"
        $PlayerWitness+=@{hero=$inputSlot.heroId;game=$inputSlot.GameId;area=$inputSlot.Area}
    }
    foreach ($folder in $Package) {
        $path=(Resolve-Path -LiteralPath $folder).Path
        $info=Get-Content -LiteralPath "$path/Info.json" -Raw | ConvertFrom-Json
        $id=$info.Id
        $entry=if ($PlayerWitness -and $id -ceq 'PfPlayerWitness') {'PathfinderToolkit.Entry.Load'} else {"$id.Entry.Load"}
        if ($id -cnotmatch '^[A-Za-z][A-Za-z0-9_]{2,48}$' -or $info.AssemblyName -cne "$id.dll" -or
            $info.EntryMethod -cne $entry -or (Test-Path -LiteralPath "$mods/$id")) {throw "Invalid or existing package $id"}
        $known=Get-PackageFiles $path $id
        if (!$known["$id.dll"]) {throw "Missing assembly $id"}
        $known | ConvertTo-Json | Set-Content "$case/$id.json"
        Copy-Item -LiteralPath $path -Destination "$case/$id" -Recurse
        if ((Get-Process Wrath -ErrorAction Ignore) -or (Test-Path -LiteralPath "$mods/$id")) {throw 'Game or package appeared'}
        [IO.Directory]::Move("$case/$id","$mods/$id")
        $installed[$id]=$known
    }
    if ($MenuOnly) {
        & $bridge ordinary -CleanPlayer:$CleanPlayer -CompanionIds @($installed.Keys) | Out-Host
    } else {
        $start=if ($PlayerWitness) {@{PlayerWitness=$PlayerWitness}} else {@{Drive='lab';Story=$true}}
        & $bridge start -CleanPlayer:$isolatedMods -SaveId $SaveId -CompanionIds @($installed.Keys) @start | Out-Host
    }
    $run=Get-Content $journal -Raw | ConvertFrom-Json
    $run.key | Set-Content "$case/session.id"
    try {
        if ($MenuOnly) {
            $identity=Get-CimInstance Win32_Process -Filter "ProcessId=$($run.process)"
            if (!$run.menuOnly -or !$run.ordinary -or $run.ownsBridge -or $run.saveId -or
                !$identity.CommandLine -or $identity.CommandLine -match '\s-pf' -or
                (Test-Path "$mods/PathfinderBridge") -or (Test-Path "$mods/PfPlayerWitness")) {throw 'Not an ordinary launch'}
            $logs=Split-Path $saveRoot
            $until=[datetime]::UtcNow.AddMinutes(7)
            do {
                Start-Sleep -Seconds 3
                $proc=Get-Process -Id $run.process -ErrorAction Stop
                $log=Get-Item "$logs/GameLogFull.txt" -ErrorAction Ignore
                if ([datetime]::UtcNow -gt $until) {throw 'Menu not observed'}
            } until ($log -and $log.LastWriteTimeUtc -ge $proc.StartTime.ToUniversalTime() -and
                     (Select-String -LiteralPath $log.FullName -SimpleMatch -Pattern 'GameStarter.StartGame finished' -Quiet))
            $messages=Get-Content "$logs/Player.log" -Raw
            if ($messages -match '\[(PathfinderBridge|PfPlayerWitness)\]') {throw 'Unexpected instrumentation'}
            foreach ($id in $installed.Keys) {
                if (!$messages.Contains("[$id] Active.") -or !$messages.Contains("[$id] Registered ${id}_Companion ")) {
                    throw "No registration for $id"
                }
                Write-Host "Registered $id without a driver"
            }
        } elseif ($PlayerWitness) {
            if (!$run.ordinary -or $run.ownsBridge -or (Test-Path "$mods/PathfinderBridge")) {throw 'Bridge present'}
            $output="$profileRoot/$($run.key).result.json"
            $until=[datetime]::UtcNow.AddMinutes(9)
            while (!(Test-Path $output)) {
                if (!(Get-Process -Id $run.process -ErrorAction Ignore) -or [datetime]::UtcNow -gt $until) {
                    throw 'No acceptance report from player process'
                }
                Start-Sleep -Seconds 2
            }
            Copy-Item -LiteralPath $output -Destination "$case/witness.json"
            $proof=Get-Content -LiteralPath $output -Raw | ConvertFrom-Json
            if ($proof.session -cne $run.key -or $proof.pid -ne $run.process -or !$proof.ok -or !$proof.instance) {
                throw "Player check failed at $($proof.stage) $($proof.detail)"
            }
        } else {
            $menu=Wait-Game menu_ready
            if ($menu.slots -ne 1 -or $menu.adapter -cne 'WotR') {throw 'Expected one isolated WotR slot'}
            $load=Read-Game load
            if ($load.state -ne 'loading') {throw "Load refused $($load.reason)"}
            $ready=Wait-Game area_ready
            if ($ready.gameId -cne $inputSlot.GameId -or $ready.area -cne $inputSlot.Area -or
                $ready.heroId -cne $inputSlot.heroId) {throw 'Loaded a different save'}
            $ready | ConvertTo-Json -Depth 8 | Set-Content "$case/ready.json"
            Copy-Item "$case/ready.json" "$repo/artifacts/bridge/$($run.key)/ready.json"
        }
        if (!$MenuOnly) {& $Scenario}
    } finally {
        try {
            if (Get-Process -Id $run.process -ErrorAction Ignore) {& $bridge stop | Out-Host}
        } finally {
            if (!(Get-Process Wrath -ErrorAction Ignore) -and (Test-Path $journal) -and
                (Get-Content $journal -Raw | ConvertFrom-Json).key -ceq $run.key) {
                & $bridge restore | Out-Host
            }
        }
    }
} finally {
    if ((Get-Process Wrath -ErrorAction Ignore) -or (Test-Path $journal)) {throw "Pending recovery at $case"}
    foreach ($id in $installed.Keys) {
        $current=Get-PackageFiles "$mods/$id" $id
        $known=$installed[$id]
        if ($known.Count -ne $current.Count -or @($known.Keys | Where-Object {$known[$_] -cne $current[$_]}).Count) {
            throw "Preserved conflict at $mods/$id, journal $case"
        }
        [IO.Directory]::Move("$mods/$id","$case/$id")
    }
    if ($isolatedMods) {[IO.Directory]::Delete($mods,$false)}
}
if ($MenuOnly) {Write-Host "PASS ordinary menu $case"} else {Write-Host "PASS isolated companion scenario $case"}

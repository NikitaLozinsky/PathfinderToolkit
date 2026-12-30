# Drive a forecast over stdio MCP. The lab owns installation, the isolated save and cleanup.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Manifest,
    [Parameter(Mandatory)][string]$Package,
    [Parameter(Mandatory)][ValidatePattern('^[A-F0-9]{64}$')][string]$SaveId,
    [Parameter(Mandatory)][string[]]$Choices,
    [string]$Hire,
    [string]$ReconnectAt,
    [switch]$CleanLab,
    [ValidatePattern('^[A-Za-z0-9_-]{1,64}$')][string]$ReportName="route-$([guid]::NewGuid().ToString('N'))"
)
$ErrorActionPreference='Stop'
. "$PSScriptRoot/McpClient.ps1"
. "$PSScriptRoot/Saves.ps1"
$repo=Split-Path $PSScriptRoot
$pwsh=(Get-Process -Id $PID).Path
$mcpDll="$repo/src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll"
$work="$repo/artifacts/marathon/$ReportName"
Assert-LocalFolder $work
New-Item -ItemType Directory -Path $work | Out-Null
Write-Host "Route $work"
$route=[ordered]@{status='checking';input=$SaveId;cases=@();phase='forecast';completed=@();reconnected=$false}
$ctx=@{client=$null}

function Connect-Route {
    if ($ctx.client) {Stop-McpClient $ctx.client; $ctx.client=$null}
    $ctx.client=Start-McpClient $repo
    $init=Send-Mcp $ctx.client initialize @{protocolVersion='2025-03-26';capabilities=@{};clientInfo=@{name='companion-route';version='1.0'}}
    if ($init.result.serverInfo.name -cne 'pathfinder-toolkit-mcp') {throw 'Unexpected MCP server'}
    $ctx.client.In.WriteLine('{"jsonrpc":"2.0","method":"notifications/initialized"}')
    $ctx.client.In.Flush()
}

function Assert-Running {
    if (!(Test-Path -LiteralPath "$work/cancel")) {return}
    $route.status='cancelled'
    if ($ctx.client) {
        $cancel=Invoke-McpTool $ctx.client pfkit_control @{operation='cancel';session=$run.key;area=$ready.area;actionId=[guid]::NewGuid().ToString('N')}
        $route.cancelReply=$cancel.data.status
    }
    throw 'Route cancelled'
}

function Invoke-Route([string]$Name,[hashtable]$Fields,[switch]$Reconnect) {
    $cmd=@{session=$run.key;area=$ready.area;actionId=[guid]::NewGuid().ToString('N')}+$Fields
    $until=[datetime]::UtcNow.AddSeconds(70)
    Assert-Running
    $route.pendingAction=@{session=$run.key;tool=$Name;actionId=$cmd.actionId}
    $cmd+@{tool=$Name} | ConvertTo-Json -Depth 5 -Compress | Add-Content "$work/requests.jsonl"
    do {
        Assert-Running
        $answer=Invoke-McpTool $ctx.client $Name $cmd
        if (!$answer.ok) {throw "$Name request $($cmd.actionId) failed. $($answer.error | ConvertTo-Json -Compress)"}
        $v=$answer.data
        if ($Reconnect -and !$route.reconnected) {
            # Repeat an identical request once across a fresh stdio connection, never a second action ID.
            Connect-Route
            $route.reconnected=$true
            continue
        }
        if ($v.status -ne 'running') {
            $v | ConvertTo-Json -Depth 12 -Compress | Add-Content "$work/observations.jsonl"
            $route.pendingAction=$null
            if ($v.status -ne 'ok') {throw "$Name $($cmd.actionId) returned $($v.status) $($v.reason)"}
            return $v.data
        }
        Start-Sleep -Milliseconds 300
    } while ([datetime]::UtcNow -lt $until)
    throw "Interrupted $Name $($cmd.actionId). Result unknown"
}

function Confirm-Facts($Step) {
    $keys=@($Step.facts.Keys)+@($route.history)
    $keys=@($keys | Select-Object -Unique)
    if (!$keys.Count) {$route.money=(Read-Game party_state).money}
    for ($i=0;$i -lt $keys.Count;$i+=48) {
        $batch=@($keys | Select-Object -Skip $i -First 48)
        $facts=Invoke-Route story_facts @{guids=@($batch | ForEach-Object {$ids[$_]})}
        $route.money=$facts.money
        foreach ($key in $batch) {
            $row=$facts.facts | Where-Object id -ceq $ids[$key]
            if (!$row.kind -or $null -eq $row.state) {throw "Missing fact $key"}
            $expected=$Step.facts[$key]
            $actual=$row.state
            switch ($layout.kinds[$key]) {
                'answer' {$expected=$true}
                'flag' {
                    if (!$actual.unlocked) {throw "$key expected unlocked, actual locked"}
                    $actual=$actual.value
                    if ($layout.stages[$key]) {$expected=$layout.stages[$key][$expected]}
                }
                'quest' {if (!$row.journal.title -or $row.journal.group -cne 'CompanionQuests') {throw "Missing quest journal $key"}}
                'objective' {if (!$row.journal.title) {throw "Missing journal objective $key"}}
                default {throw "Unsupported fact $key"}
            }
            if ($actual -cne $expected) {throw "$key expected $expected, actual $actual"}
        }
    }
}

function Invoke-Meeting {
    $units=Invoke-Route pfkit_control @{operation='units'}
    $npc=@($units.units | Where-Object guid -ceq $ids.MeetingNpc)
    if ($npc.Count -ne 1) {throw 'Expected exactly one available meeting NPC'}
    $instance=$npc[0].instance
    $null=Invoke-Route move_to_unit @{instance=$instance}
    $talk=Invoke-Route interact @{instance=$instance}
    if ($talk.dialog -cne $plan.meeting.guid) {throw 'Unexpected recruitment dialogue'}
    $target=@{dialog=$talk.dialog;instance=$instance}
    $view=Invoke-Route dialog_state $target
    if (!$view.active -or $ids[$Hire] -cnotin $view.answers) {throw "Recruitment choice $Hire unavailable"}
    $result=Invoke-Route dialog_select ($target+@{cue=$view.cue;answer=$ids[$Hire]})
    if ($result.active) {throw 'Recruitment did not finish'}
    Start-Sleep -Seconds 2
}

function Test-Route {
    $route.cases+=$case
    $route.sessions+=$run.key
    Start-Sleep -Seconds 2
    try {
        Connect-Route
        Assert-Running
        if ($Hire -and $route.phase -ceq 'play') {Invoke-Meeting}
        $party=Read-Game party_state
        $actor=@($party.roster | Where-Object originalGuid -ceq $ids.Companion)
        if ($actor.Count -ne 1 -or !$actor[0].instance -or
            ($route.instance -and $route.instance -cne $actor[0].instance)) {throw 'Unexpected party or companion instance'}
        $route.instance=$actor[0].instance
        $route.instance | Set-Content "$case/instance.id"
        if ($route.phase -ceq 'reload') {
            $balance=$route.money
            Confirm-Facts $plan.steps[-1]
            if ($null -ne $balance -and $balance -ne $route.money) {throw 'Money changed on reload'}
            return
        }
        $route.money=$party.money
        $route.rewards=@()
        $route.options=@()
        $baseReward=0
        $target=@{instance=$route.instance;dialog=$ids.CampDialog}
        $state=$null
        foreach ($step in $plan.steps) {
            $route.node=$step.choice
            $route.line=$step.line
            if (!$state.active) {
                $talk=if ($actor[0].travelling) {Invoke-Route companion_talk ($target+@{abilityGuid=$ids.TalkAbility})}
                    else {Invoke-Route interact @{instance=$route.instance}}
                if ($talk.dialog -cne $target.dialog) {throw 'No personal dialogue'}
                $state=Invoke-Route dialog_state $target
            }
            if (!$state.active -or $state.cue -cne $step.cueGuid -or $step.guid -cnotin $state.answers) {
                throw "Expected $($step.choice) at $($step.cue), actual cue $($state.cue), visible $($state.answers -join ',')"
            }
            foreach ($key in $step.options.Keys) {
                if (!$ids[$key]) {throw "Unknown answer $key"}
                $present=$ids[$key] -cin $state.answers
                $expected=$step.options[$key]
                $route.options+=@{cue=$step.cue;choice=$step.choice;answer=$key;expected=$expected;available=$present}
                if ($null -ne $expected -and $present -ne $expected) {
                    throw "Unexpected availability at $($step.cue) for $key. Expected $expected, observed $present"
                }
            }
            $state=Invoke-Route dialog_select ($target+@{cue=$step.cueGuid;answer=$step.guid}) -Reconnect:($step.choice -ceq $ReconnectAt)
            if ($state.active -eq $step.end) {throw "Unexpected dialogue end at $($step.choice)"}
            if ($step.history) {$route.history+=$step.choice}
            $before=$route.money
            Confirm-Facts $step
            $expectedMoney=$step.baseReward-$baseReward
            $actualMoney=$route.money-$before
            if ($expectedMoney -or $actualMoney) {
                # Game modifiers can change the final award. Confirm its timing, keep both amounts for review.
                $route.rewards+=@{node=$step.choice;base=$expectedMoney;received=$actualMoney}
                if ($expectedMoney -le 0 -or $actualMoney -le 0) {throw "Reward expected base $expectedMoney, received $actualMoney"}
            }
            $baseReward=$step.baseReward
            $route.completed+=$step.choice
            Write-Host "Confirmed $($step.choice) at $($plan.source):$($step.line)"
        }
        if ($ReconnectAt -and !$route.reconnected) {throw 'No reconnect observed'}
        Assert-Running
        $route.output=Save-GameCopy
    } finally {
        if ($ctx.client) {Stop-McpClient $ctx.client; $ctx.client=$null}
    }
}

try {
    $Choices=@($Choices -split '[,\s]+' | Where-Object {$_})
    if (!$Choices.Count -or ($ReconnectAt -and $ReconnectAt -cnotin $Choices)) {throw 'Empty route or unknown reconnect choice'}
    if (!(Test-Path -LiteralPath $mcpDll -PathType Leaf)) {throw 'Build src/Mcp in Release first'}
    $layout=Get-Content -LiteralPath "$Package/Compatibility.json" -Raw | ConvertFrom-Json -AsHashtable
    $ids=$layout.guids
    $source=if ($Hire) {'new'} else {$SaveId}
    & py -3.13 -X utf8 -B "$repo/src/Metadata/companion_project.py" $Manifest --simulate $source --choices @Choices > "$work/plan.json"
    if (!(Test-Path "$work/plan.json") -or !(Get-Item "$work/plan.json").Length) {throw 'Forecast failed'}
    $plan=Get-Content "$work/plan.json" -Raw | ConvertFrom-Json -AsHashtable
    $route.source=$plan.source
    $route.version=$plan.version
    $route.sha256=$plan.sha256
    $route.history=@()
    $route.sessions=@()
    $route.instance=$plan.initial.actor.instance
    if ($plan.status -ne 'forecast' -or !$plan.steps[-1].end) {
        $route.status='skipped'
        $route.node=$plan.firstStop.next
        $route.line=$plan.firstStop.line
        throw "No complete forecast. $($plan.firstStop.reason)"
    }
    if ($layout.id -cne $plan.owner -or $layout.version -cne $plan.version -or
        $ids.Companion -cne $plan.companionGuid -or ($Hire -and $Hire -cnotin $plan.recruitment)) {
        throw 'Wrong package, version or recruitment answer'
    }
    foreach ($step in $plan.steps) {
        if (!$step.cueGuid -or $step.cueGuid -cne $ids[$step.cue] -or $step.guid -cne $ids[$step.choice]) {
            throw "Incompatible package at $($step.choice)"
        }
    }
    $managed=Join-Path $env:WOTR_PATH 'Wrath_Data/Managed'
    $files=@("$managed/Assembly-CSharp.dll","$managed/UnityModManager/UnityModManager.dll",
        "$managed/UnityModManager/0Harmony.dll","$repo/src/Bridge/bin/Release/net48/PathfinderBridge.dll",$mcpDll,"$Package/Compatibility.json","$Package/$($plan.owner).dll")
    $route.dependencies=@(foreach ($file in $files) {
        $item=Get-Item -LiteralPath $file
        @{name=$item.Name;version=$item.VersionInfo.FileVersion;sha256=(Get-FileHash -LiteralPath $file).Hash}
    })
    $route | ConvertTo-Json -Depth 6 | Set-Content "$work/inputs.json"
    $route.status='running'
    foreach ($phase in 'play','reload') {
        $route.phase=$phase
        Assert-Running
        $inputId=if ($phase -eq 'play') {$SaveId} else {$route.output}
        & "$PSScriptRoot/CompanionRun.ps1" -SaveId $inputId -Package $Package -CleanLab:$CleanLab -CancelFile "$work/cancel" -Scenario {Test-Route}
    }
    $route.status='passed'
    Write-Host "PASS forecast and reload $work"
} catch {
    if ($_.Exception.Message -eq 'Route cancelled') {$route.status='cancelled'}
    if ($route.status -notin 'cancelled','skipped') {$route.status='stopped'}
    $route.reason=$_.Exception.Message
    throw
} finally {
    $route.unverified=@($Choices | Select-Object -Skip $route.completed.Count)
    $route | ConvertTo-Json -Depth 8 | Set-Content "$work/result.json"
}

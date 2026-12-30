# Advance a companion using its earned XP. Each invocation uses a fresh isolated process.
param(
    [Parameter(Mandatory)][ValidatePattern('^[A-F0-9]{64}$')][string]$SaveId,
    [Parameter(Mandatory)][string]$Package,
    [Parameter(Mandatory)][int]$Before, [Parameter(Mandatory)][int]$To,
    [string]$Plan="$PSScriptRoot/../recipes/combat/mutation-warrior.json",
    [string]$McpDll="$PSScriptRoot/../src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll",
    [switch]$TestInterruption
)
$ErrorActionPreference='Stop'
. "$PSScriptRoot/McpClient.ps1"
$pwsh=(Get-Process -Id $PID).Path
$buildPlan=Get-Content -LiteralPath $Plan -Raw|ConvertFrom-Json
if ($Before -lt 1 -or $To -lt $Before -or $To -gt 40 -or ($TestInterruption -and $Before -eq $To)) {throw 'Expected increasing class levels'}
$McpDll=(Resolve-Path -LiteralPath $McpDll).Path
& "$PSScriptRoot/CompanionRun.ps1" -SaveId $SaveId -Package $Package -Scenario {
    function Invoke-ClassTool($Name,$Fields,$Action=[guid]::NewGuid().ToString('N')) {
        $request=[ordered]@{session=$run.key;area=$ready.area;actionId=$Action}+$Fields
        $response=Invoke-McpTool $client $Name $request
        if (!$response.ok) {throw ($response|ConvertTo-Json -Depth 4 -Compress)}
        $response.data
    }
    function Read-Level([int]$Level,[string]$Label) {
        $v=Invoke-ClassTool combat_state @{query=@{actorGuid=$buildPlan.unitGuid;details=$true}}
        $v|ConvertTo-Json -Depth 15|Set-Content "$case/$Label.json"
        $c=@($v.actor.classes|Where-Object guid -CEQ $buildPlan.classGuid)
        if (!$v.ok -or $v.inCombat -or $v.save -cne $SaveId -or $v.session -cne $run.key -or
            $c.Count -ne 1 -or $c[0].level -ne $Level -or ($c[0].archetypes -join ',') -cne $buildPlan.archetypeGuid) {
            throw "Invalid class profile at $Label ($($v.reason), class level $($c[0].level))"
        }
        $facts=@($v.actor.facts|Where-Object active)
        if ($facts.guid -ccontains $buildPlan.excluded) {throw "Excluded feature at $Label"}
        foreach ($prior in $buildPlan.prior) {
            if ($facts.guid -cnotcontains $prior) {throw "Missing prior choice $prior"}
        }
        foreach ($s in $buildPlan.steps) {
            foreach ($id in @(@($s.choices)+@($s.grant)|Where-Object {$_}|Select-Object -Unique)) {
                $hits=@($facts|Where-Object guid -CEQ $id)
                if ($s.level -gt $Level) {
                    if ($hits.Count) {throw "Premature feature $id at $Label"}
                } elseif ($hits.Count -ne 1 -or $hits[0].rank -ne 1 -or $hits[0].item -or $hits[0].level -ne $s.level) {
                    throw "Invalid feature $id at $Label ($($hits|ConvertTo-Json -Compress))"
                }
            }
        }
        Write-Host "Verified $Label instance=$($v.actor.identity.instance) level=$Level frame=$($v.frame) facts=$($facts.Count)"
        $v.actor.identity.instance
    }
    $client=Start-McpClient $repo
    try {
        $actorId=Read-Level $Before "before-$Before"
        for ($n=$Before+1;$n -le $To;$n++) {
            $s=@($buildPlan.steps|Where-Object level -EQ $n)
            if ($s.Count -ne 1) {throw "Missing or duplicate step at $n"}
            $fields=[ordered]@{instance=$actorId;classGuid=$buildPlan.classGuid;archetypeGuid=$buildPlan.archetypeGuid;
                before=$n-1;attribute=$s[0].attribute;choices=$s[0].choices}
            $key=[guid]::NewGuid().ToString('N')
            if ($TestInterruption -and $n -eq $Before+1) {
                $noChoices=[ordered]@{}+$fields
                $noChoices.choices=@()
                $refused=Invoke-ClassTool class_level $noChoices
                $refused|ConvertTo-Json -Depth 6|Set-Content "$case/incomplete.json"
                if ($refused.status -ne 'blocked' -or $refused.data -notlike 'level_plan_incomplete*') {throw "Incomplete plan: $($refused|ConvertTo-Json -Compress)"}
                if ((Read-Level $Before 'after-refusal') -cne $actorId) {throw 'Partial commit'}
                # Discard the first response and reconnect using the identical request, including actionId.
                $payload=[ordered]@{session=$run.key;area=$ready.area;actionId=$key}+$fields
                $message=@{jsonrpc='2.0';id=$client.NextId++;method='tools/call';params=@{name='class_level';arguments=$payload}}
                $client.In.WriteLine(($message|ConvertTo-Json -Depth 8 -Compress))
                $client.In.Flush()
                $one=[char[]]::new(1)
                $read=$client.Out.ReadAsync($one,0,1)
                if (!$read.Wait(30000) -or $read.Result -ne 1) {throw 'No response to interrupt'}
                Stop-McpClient $client
                $client=Start-McpClient $repo
            }
            $result=Invoke-ClassTool class_level $fields $key
            $result|ConvertTo-Json -Depth 6|Set-Content "$case/commit-$n.json"
            if ($result.status -cne 'ok' -or $result.actionId -cne $key -or $result.data.level -ne ($result.data.before+1)) {
                throw "Level $n failed $($result|ConvertTo-Json -Depth 5 -Compress)"
            }
            if ((Read-Level $n "after-$n") -cne $actorId) {throw 'Companion changed'}
            if ($s[0].attribute -ne 'none') {
                $stat=$s[0].attribute
                $prior=if ($n -eq $Before+1) {"before-$Before"} else {"after-$($n-1)"}
                $old=(Get-Content "$case/$prior.json" -Raw|ConvertFrom-Json).actor.stats.$stat
                $new=(Get-Content "$case/after-$n.json" -Raw|ConvertFrom-Json).actor.stats.$stat
                if ($null -eq $old -or $new -ne ($old+1)) {throw "Attribute $stat did not increase by one"}
            }
            if ($TestInterruption -and $n -eq $Before+1) {
                $actions=Join-Path $env:LOCALAPPDATA "PathfinderToolkit/Control/$($run.key)/actions.jsonl"
                $rows=@(Get-Content $actions|ForEach-Object {$_|ConvertFrom-Json}|Where-Object actionId -CEQ $key)
                if (($rows.status -join ',') -cne 'accepted,ok') {throw 'Unconfirmed replay'}
                Write-Host "PASS incomplete plan, interrupted MCP and one commit $key"
            }
        }
        if ($Before -lt $To) {Save-GameCopy}
    } finally {Stop-McpClient $client}
}

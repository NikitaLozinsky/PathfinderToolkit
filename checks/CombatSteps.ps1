# WotR-only recipe helpers. Send-V2 verifies the session, game process and build before consuming a reply.
function Read-CombatReply([string]$Op,[System.Collections.IDictionary]$Fields) {
    $payload=([ordered]@{v=1;session=$script:v2Run.key}+$Fields)|ConvertTo-Json -Depth 12 -Compress
    $wire=Send-V2 $Op $payload
    if (!$wire.isolated -or !$wire.combat) {throw "Combat $Op $($wire.state) $($wire.reason)"}
    $wire.combat|ConvertFrom-Json -Depth 24
}

function Receive-CombatTrace([string]$Id) {
    $cursor=0
    do {
        $page=Read-CombatReply combat_trace @{op='page';trace=$Id;cursor=$cursor}
        if (!$page.closed -or $page.trace -cne $Id -or $page.session -cne $script:v2Run.key -or
            $page.cursor -ne $cursor -or $page.next -gt $page.last -or
            ($page.next -le $cursor -and $cursor -lt $page.last) -or $page.events.Count -gt 16) {
            throw 'Invalid or incomplete combat page'
        }
        $page
        $cursor=$page.next
    } while ($cursor -lt $page.last)
}

function Invoke-CombatCast([hashtable]$Query,$Spec,$Evidence,$Report) {
    $id=[guid]::NewGuid().ToString('N')
    $action=[guid]::NewGuid().ToString('N')
    $Evidence.trace=$id
    $Evidence.actionId=$action
    $until=if ($Spec.kind -eq 'buff') {$Spec.buff} else {'delivery'}
    $closed=$false
    try {
        $open=Read-CombatReply combat_trace ($Query+@{op='open';trace=$id;until=$until})
        $pre=$Evidence.before=$open.state
        if (!$open.ok -or !$pre.ok -or !$pre.guard -or $pre.session -cne $script:v2Run.key -or
            $pre.pid -ne $script:v2Run.process -or $pre.save -cne $script:v2SaveId -or
            $pre.area -cne $script:v2Area -or $pre.paused -or $pre.inCombat -or $pre.mode -cne 'Default') {
            throw "ASSERT ability blocked $($open.reason) $($pre.reason)"
        }
        $Report.actionId=$action
        $Report.command='pending'
        $request=@{trace=$id;actionId=$action;guard=$pre.guard}
        Test-RecipeDeadline
        # Persist the ID before the only write. A transport exception is not a reason to issue another order.
        $request|ConvertTo-Json -Compress|Set-Content -LiteralPath "$RecipeDir/action.json"
        $clock=[Diagnostics.Stopwatch]::StartNew()
        $reply=$null
        try { $reply=Read-CombatReply ability.use $request }
        catch {
            if ($_.Exception.Message -in 'CANCELLED','Recipe timeout') {throw}
            $Report.command='unknown'
            $Evidence.transport=$_.Exception.Message
        }
        if ($reply.reason) {
            $Report.command='rejected'
            throw "ASSERT ability blocked $($reply.reason)"
        }
        if ($reply -and $reply.actionId -cne $action) {throw 'Mismatched action receipt'}
        $paused=$false
        do {
            Test-RecipeDeadline
            $result=Read-CombatReply combat_trace @{trace=$id;op='result'}
            if ($result.trace -cne $id -or ($result.action -and $result.action.actionId -cne $action)) {
                throw 'Combat receipt mismatch'
            }
            if (!$result.action) {throw 'Action outcome unknown. No acceptance receipt, no retry.'}
            $Report.command=$result.action.status
            $Evidence.receipt=$result.action
            $closed=[bool]$result.closed
            if ($closed) {
                if ($result.closed -ne 'closed' -or !$result.state) {throw "Incomplete combat capture $($result.closed)"}
                $Evidence.after=$result.state
                break
            }
            if ($result.action.status -in 'unknown','unconfirmed' -or
                ($result.action.status -eq 'finished' -and $result.action.result -ne 'Success')) {
                $Evidence.after=Read-CombatReply combat_state $Query
                $null=Read-CombatReply combat_trace @{op='close';trace=$id;cursor=0}
                $closed=$true
                break
            }
            $sample=Read-CombatReply combat_state $Query
            $paused=$sample.paused
            if (!$Evidence.during -and $Spec.kind -eq 'buff' -and $sample.actor.effects.guid -ccontains $Spec.buff) {
                $Evidence.during=$sample
            }
            if ($clock.Elapsed.TotalSeconds -ge 45) {throw "Action timeout paused=$paused, no retry"}
            Start-Sleep -Milliseconds 180
        } while ($true)
        $Evidence.pages=@(Receive-CombatTrace $id)
    } finally {
        if (!$closed -and $script:v2Run -and (Test-Path -LiteralPath $journal) -and
            (Get-Content $journal -Raw|ConvertFrom-Json).key -ceq $script:v2Run.key) {
            # Cancellation stops observations. A command already accepted by the game may have run.
            $stop=@{v=1;session=$script:v2Run.key;trace=$id;op='close';cursor=0}|ConvertTo-Json -Compress
            $wire=& $bridge combat_trace -Arg $stop|ConvertFrom-Json
            if ($wire.combat) {$Evidence.stop=$wire.combat|ConvertFrom-Json -Depth 24}
        }
    }
}

# Read only after the game has stopped. Cancellation may leave just an accepted or started order.
function Read-CombatOrders($Report,[string]$Dir) {
    if ($Report.session -cnotmatch '^[a-f0-9]{32}$') {throw 'Unexpected session'}
    $folder=Join-Path $env:LOCALAPPDATA "PathfinderToolkit/Control/$($Report.session)"
    Assert-LocalFolder $folder
    $path=Join-Path $folder 'combat.jsonl'
    $Report.combat.orders=@()
    if (Test-Path -LiteralPath $path -PathType Leaf) {
        $file=Get-Item -LiteralPath $path
        if ($file.LinkType -or $file.Length -gt 65536) {throw 'Unsafe order log'}
        Copy-Item -LiteralPath $path -Destination "$Dir/orders.jsonl" -ErrorAction Stop
        $request=Get-Content -LiteralPath "$Dir/action.json" -Raw|ConvertFrom-Json
        foreach ($line in Get-Content -LiteralPath "$Dir/orders.jsonl") {
            $entry=$line|ConvertFrom-Json
            if ($entry.actionId -cne $Report.actionId -or $entry.actionId -cne $request.actionId -or
                $entry.trace -cne $request.trace -or $entry.mode -cne 'recipe') {throw 'Unrelated order'}
            $Report.combat.orders+=$entry.status
        }
    }
    if ($Report.status -eq 'passed' -and ($Report.combat.orders -join ',') -cne 'accepted,queued,started,finished') {
        throw 'Expected exactly one accepted and completed order'
    }
}

function Invoke-CombatPlan($Plan,$Report,[string]$Dir,$ModContext) {
    $trial,$verification=$Plan.recipe.steps
    $query=$trial.query|ConvertTo-Json -Compress|ConvertFrom-Json -AsHashtable
    if ($ModContext) {
        $query.modId=$ModContext.meta.modId
        $query.mvid=$ModContext.meta.mvid
    }
    $data=[ordered]@{version=1;recipe=$Plan.recipe.id;revision=$Plan.recipe.revision;run=$Report.id;
        query=$query;expect=$verification.expect}
    $Report.combat.evidence='combat.json'
    $path=Join-Path $Dir 'combat.json'
    try {
        if ($trial.op -eq 'level.read') {
            $query.details=$true
            $data.before=Read-CombatReply combat_state $query
            Stop-V2Session
            $null=Start-V2Session $trial.afterSaveId 'reload-level'
            $data.after=Read-CombatReply combat_state $query
            if ($data.before.save -cne $Plan.saveId -or $data.after.save -cne $trial.afterSaveId) {throw 'Level copy mismatch'}
        } elseif ($trial.op -eq 'ability.use') {
            Invoke-CombatCast $query $verification.expect $data $Report
        } else {throw 'Invalid trial operation'}
    } finally {
        $data|ConvertTo-Json -Compress -Depth 28|Set-Content -LiteralPath $path -Encoding utf8NoBOM
    }
    Test-RecipeDeadline
    $raw=py -3.13 -B "$repo/src/Metadata/combat.py" $path
    $code=$LASTEXITCODE
    if ($code -notin @(0,2) -or !$raw) {throw 'Combat evidence analysis failed'}
    $raw|Set-Content -LiteralPath "$Dir/verdict.json" -Encoding utf8NoBOM
    $verdict=$raw|ConvertFrom-Json
    $Report.combat.verdict='verdict.json'
    $Report.combat.status=$verdict.status
    $Report.combat.first=$verdict.first
    foreach ($row in $verdict.checks.psobject.Properties) {
        $Report.checks+=@([ordered]@{id=$row.Name;ok=$row.Value.status -eq 'pass';result=$row.Value})
    }
    if ($code -or $verdict.status -cne 'pass') {
        $first=$verdict.first|ConvertTo-Json -Compress -Depth 8
        if ($verdict.status -eq 'insufficient') {throw "Incomplete combat evidence $first"}
        throw "ASSERT combat $first"
    }
}

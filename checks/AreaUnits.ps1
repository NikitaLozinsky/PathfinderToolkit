function Test-AreaUnits($session, $loaded, $oldHandle, [switch]$SnapshotOnly) {
    function Read-Units([string]$Request, [string]$Failure) {
        $reply = & $bridge area_units -Arg $Request | ConvertFrom-Json
        if (!$reply.isolated -or $reply.pid -ne $session.process -or $reply.area -cne $loaded.area -or
            $reply.hash -cne $session.hashes.'PathfinderBridge.dll' -or $reply.capabilities -cnotcontains 'area_units') {
            throw 'Unexpected snapshot session'
        }
        if ($Failure) {
            if ($reply.state -ne 'blocked' -or $reply.reason -ne $Failure) {throw "Expected $Failure"}
        } elseif ($reply.state -ne 'area_ready' -or !$reply.units.snapshot -or $reply.units.items.Count -gt 32) {
            throw "Snapshot failed: $($reply.state) $($reply.reason)"
        }
        return $reply.units
    }
    $page = Read-Units
    $first = $page
    if ($oldHandle) { $null = Read-Units $oldHandle 'stale_snapshot' }
    $rows = @($page.items)
    while ($page.next) {
        $page = Read-Units $page.next
        if ($page.snapshot -cne $first.snapshot -or $page.frame -ne $first.frame -or
            !$page.items.Count -or $rows.Count -ge $first.total) {throw 'Inconsistent snapshot'}
        $rows += $page.items
    }
    if ($rows.Count -ne $first.total -or $first.issue) {throw "Partial snapshot: $($first.issue), $($rows.Count) units"}
    if ($SnapshotOnly) {
        return [pscustomobject]@{area=$loaded.area;gameId=$loaded.gameId;frame=$first.frame;snapshot=$first.snapshot;items=$rows}
    }
    $pair = $rows | Where-Object { $_.active -and !$_.playerFaction } | Group-Object guid |
        Where-Object Count -ge 2 | Select-Object -First 1
    if (!$pair -or $pair.Group[0].instance -ceq $pair.Group[1].instance) {throw "No distinct active NPC pair among $($rows.Count) units"}
    $unit = $pair.Group[0]
    $handle = "get|$($first.snapshot)|$($unit.instance)"
    $single = Read-Units $handle
    if ($single.items.Count -ne 1 -or $single.items[0].instance -cne $unit.instance -or
        $single.items[0].guid -cne $unit.guid) {throw 'Wrong instance'}
    $null = Read-Units "get|$($first.snapshot)|missing" 'instance_missing'
    $null = Read-Units "page|$($first.snapshot)|-1" 'invalid_area_request'
    Write-Host "PASS area units=$($rows.Count) matching NPCs=$($pair.Count) staleChecked=$([bool]$oldHandle)"
    return $handle
}

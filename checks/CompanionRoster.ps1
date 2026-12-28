# Dedicated isolated WotR session. Never retry a mutating command.
function Invoke-SentryStep([string]$Action,[string]$Expected,[string]$Outcome='ok') {
    if ($CancelFile -and (Test-Path $CancelFile)) {throw 'CANCELLED'}
    $r=& $bridge control -Arg $Action -TimeoutMs 20000 | ConvertFrom-Json
    if (!$r.isolated -or $r.pid -ne $run.process -or $r.hash -cne $run.hashes.'PathfinderBridge.dll' -or
        $r.state -ne 'area_ready' -or !$r.control -or $r.gameId -cne $base.GameId) {
        throw "Sentry $Action failed: $($r.state) $($r.reason)"
    }
    $s=$r.control | ConvertFrom-Json
    Write-Host "$Action $($s.instance) $($s.from) -> $($s.state) $($s.outcome) camp=$($s.available)"
    if (!$s.instance -or $s.instance -cne $script:sentryId -or $s.command -cne $Action -or
        $s.state -cne $Expected -or $s.outcome -cne $Outcome -or $s.canRecruit -or
        $s.active -ne ($Expected -eq 'InParty') -or $s.reserve -ne ($Expected -eq 'Remote')) {
        throw "Conflicting $Action evidence: $($r.control)"
    }
    if ($Action -eq 'inspect' -and $Expected -eq 'Remote' -and $s.area -eq $base.area) {
        if (!$s.view -or !$s.inGame -or !$s.available -or [math]::Abs($s.x-118.7) -gt .15 -or
            [math]::Abs($s.z-153.57) -gt .15 -or [math]::Abs($s.y-39.81) -gt .3) {
            throw "Camp mismatch: $($r.control)"
        }
    }
    if ($Expected -ne 'Remote' -and $s.available) {throw 'Camp talk outside reserve'}
    $s
}

function Read-SentrySlot([string]$SlotId,[string]$Expected) {
    $registry=Get-Content "$PSScriptRoot/../src/TestCompanion/blueprint-ids.json" -Raw | ConvertFrom-Json
    $guid=($registry.objects | Where-Object key -ceq Companion).guid
    $archive=[IO.Compression.ZipFile]::OpenRead((Join-Path $library "$SlotId.zks"))
    try {
        $party=Read-SlotJson $archive party.json 134217728
        $members=@($party.m_EntityData | Where-Object {$_.Descriptor.OriginalBlueprint -ceq $guid})
        if ($members.Count -ne 1 -or !$members[0].UniqueId -or $members[0].Descriptor.Blueprint -cne $guid) {
            throw "Expected one untransformed sentry"
        }
        $unit=$members[0]
        $parts=@($unit.Parts.m_Parts | Where-Object {$_['$type'] -like 'Kingmaker.UnitLogic.Parts.UnitPartCompanion,*'})
        if ($parts.Count -ne 1 -or $parts[0].State -cne $Expected) {throw "Unexpected saved state, expected $Expected"}
        if ($Expected -eq 'Remote') {
            $coords=$unit.Position -split '\|'
            if ($coords.Count -ne 3 -or [math]::Abs([int]$coords[0]-11870) -gt 15 -or
                [math]::Abs([int]$coords[1]-3981) -gt 30 -or [math]::Abs([int]$coords[2]-15357) -gt 15) {
                throw "Wrong saved post: $($unit.Position)"
            }
        }
        Write-Host "party.json $($unit.UniqueId) $Expected $($unit.Position)"
        return $unit.UniqueId
    } finally {$archive.Dispose()}
}

function Test-SentryRoster {
    $expected=if ($Write) {'InParty'} else {'Remote'}
    $savedId=Read-SentrySlot $Id $expected
    if ($script:sentryId -and $script:sentryId -cne $savedId) {throw 'Instance changed during reload'}
    $script:sentryId=$savedId
    if ($base.Area -cne 'bad465e5404604346bdf71ef50b3299a') {throw 'Expected the cave meeting copy'}
    Start-Sleep -Seconds 3
    if ($Write) {
        $s=Invoke-SentryStep inspect InParty
        if ($base.party -cnotcontains $s.instance) {throw 'Missing active sentry in input'}
        $null=Invoke-SentryStep reserve Remote
        Start-Sleep -Seconds 2
        $null=Invoke-SentryStep inspect Remote
        return
    }
    if ($base.party -ccontains $savedId) {throw 'Remote sentry in saved party'}
    $null=Invoke-SentryStep inspect Remote
    $null=Invoke-SentryStep talk Remote
    Start-Sleep -Seconds 2
    $s=Invoke-SentryStep inspect Remote
    if ($s.cue -cne 'f7892b24e57143cba85e1c828f36b9da') {throw "Wrong camp cue $($s.cue)"}
    $null=Invoke-SentryStep close Remote
    Start-Sleep -Seconds 2
    $null=Invoke-SentryStep return InParty
    $null=Invoke-SentryStep detach InPartyDetached
    $null=Invoke-SentryStep return InPartyDetached blocked_InPartyDetached
    $null=Invoke-SentryStep attach InParty
    $null=Invoke-SentryStep reserve Remote
    $null=Invoke-SentryStep inspect Remote
    $null=Invoke-SentryStep return InParty
    $null=Invoke-SentryStep reserve Remote
    $null=Invoke-SentryStep travel Remote
    Start-Sleep -Seconds 4
    $arrived=Wait-State area_ready
    if (!$arrived.isolated -or $arrived.gameId -cne $base.GameId -or $arrived.area -cne '61fcf2a352daa394ebae399b1348ba62') {throw "Wrong arrival $($arrived.area)"}
    $s=Invoke-SentryStep inspect Remote
    if ($s.available -or $s.inGame) {throw 'Camp visible in another area'}
    $null=Invoke-SentryStep leave ExCompanion
    $null=Invoke-SentryStep return ExCompanion blocked_ExCompanion
    $null=Invoke-SentryStep inspect ExCompanion
}

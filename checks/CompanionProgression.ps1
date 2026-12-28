# Dedicated isolated WotR progression, equipment and survival verification (18.2.3).
function Invoke-ProgressionStep([string]$Action, [string]$Outcome='ok') {
    if ($CancelFile -and (Test-Path $CancelFile)) {throw 'CANCELLED'}
    $r=& $bridge control -Arg $Action -TimeoutMs 25000 | ConvertFrom-Json
    if (!$r.isolated -or $r.pid -ne $run.process -or $r.hash -cne $run.hashes.'PathfinderBridge.dll' -or
        $r.state -ne 'area_ready' -or !$r.control -or $r.gameId -cne $base.GameId) {
        throw "Progression $Action failed: $($r.state) $($r.reason)"
    }
    $s=$r.control | ConvertFrom-Json
    Write-Host "$Action $($s.instance) lvl=$($s.level) cleave=$($s.hasCleave) wpn=$($s.primaryHand) arm=$($s.armor) life=$($s.lifeState) raise=$($s.canRaiseDead) count=$($s.unitCount) outcome=$($s.outcome)"
    if (!$s.instance -or $s.command -cne $Action -or $s.outcome -cne $Outcome -or $s.unitCount -ne 1) {
        throw "Conflicting $Action evidence: $($r.control)"
    }
    if ($script:sentryId -and $s.instance -cne $script:sentryId) {
        throw "Instance changed during ${Action}: expected $($script:sentryId) got $($s.instance)"
    }
    $s
}

function Read-ProgressionSlot([string]$SlotId, [int]$ExpectedLevel, [bool]$ExpectDodge, [string]$ExpectedWeapon, [string]$ExpectedArmor) {
    $registry=Get-Content "$PSScriptRoot/../src/TestCompanion/blueprint-ids.json" -Raw | ConvertFrom-Json
    $guid=($registry.objects | Where-Object key -ceq Companion).guid
    $archive=[IO.Compression.ZipFile]::OpenRead((Join-Path $library "$SlotId.zks"))
    try {
        $party=Read-SlotJson $archive party.json 134217728
        $members=@($party.m_EntityData | Where-Object {$_.Descriptor.OriginalBlueprint -ceq $guid})
        if ($members.Count -ne 1 -or !$members[0].UniqueId -or $members[0].Descriptor.Blueprint -cne $guid) {
            throw "Expected exactly one untransformed companion in party.json, got $($members.Count)"
        }
        $unit=$members[0]
        $prog=$unit.Descriptor.Progression
        $savedLevel=[int](($prog.Classes | Measure-Object -Property Level -Sum).Sum)
        if ($savedLevel -ne $ExpectedLevel) {
            throw "Saved level mismatch: expected $ExpectedLevel got $savedLevel"
        }
        $factsJson=($unit.Facts | ConvertTo-Json -Depth 32 -Compress)
        $hasCleave=$factsJson -match 'd809b6c4ff2aaff4fa70d712a70f7d7b'
        if ($hasCleave -ne $ExpectDodge) {
            throw "Saved Cleave fact mismatch: expected $ExpectDodge got $hasCleave"
        }
        $body=$unit.Descriptor.Body
        if (!$body.Armor -or !$body.m_HandsEquipmentSets[0].PrimaryHand) {
            throw 'Saved Body missing equipped weapon or armor slot'
        }
        Write-Host "party.json $($unit.UniqueId) lvl=$savedLevel cleave=$hasCleave body_refs=ok"
        return $unit.UniqueId
    } finally {$archive.Dispose()}
}

function Assert-CompanionIdentity($s) {
    if ($s.gender -cne 'Female') {throw "Expected Female gender, got $($s.gender)"}
    if ($s.name -notin 'Дозорная','Sentry') {throw "Expected Дозорная/Sentry, got $($s.name)"}
    if ($s.portrait -cne 'fffa210b164ce9549bf8ecc7f6a3fa34') {throw "Unexpected portrait $($s.portrait)"}
    if ($s.prefab -cne '1088cee2dc6a9144fbc95e84efa273b2') {throw "Unexpected prefab $($s.prefab)"}
    if ($s.companionState -cne 'InParty' -or !$s.active -or $s.unitCount -ne 1) {
        throw "Unexpected companion state: $($s | ConvertTo-Json -Compress)"
    }
}

function Test-SentryProgression {
    $longsword='6fd0a849531617844b195f452661b2cd'
    $chainshirt='c65f6fc979d5556489b20e478189cbdd'
    $greatsword='2fff2921851568a4d80ed52f76cccdb6'
    $breastplate='9809987cc12d94545a64ff20e6fdb216'

    $dir=Join-Path (Split-Path $journal) $run.key
    if ($Write) {
        $savedId=Read-ProgressionSlot $Id 1 $false $longsword $chainshirt
        $script:sentryId=$savedId
        Start-Sleep -Seconds 3
        $before=Invoke-ProgressionStep inspect
        Assert-CompanionIdentity $before
        if ($before.level -ne 1 -or $before.hasCleave -or $before.primaryHand -cne $longsword -or $before.armor -cne $chainshirt -or $before.isDead -or $before.canRaiseDead) {
            throw "Unexpected initial state: $($before | ConvertTo-Json -Compress)"
        }
        $before | ConvertTo-Json -Depth 6 | Set-Content "$dir/progression-before.json"

        $lvl=Invoke-ProgressionStep levelup
        if ($lvl.level -ne 2 -or $lvl.fighterLevel -ne 2 -or !$lvl.hasCleave -or $lvl.athleticsRank -le $before.athleticsRank) {
            throw "LevelUp check failed: $($lvl | ConvertTo-Json -Compress)"
        }

        $eq=Invoke-ProgressionStep equip
        if ($eq.primaryHand -cne $greatsword -or $eq.armor -cne $breastplate) {
            throw "Equip check failed: $($eq | ConvertTo-Json -Compress)"
        }

        $blkAlive=Invoke-ProgressionStep resurrect_blocked_alive blocked_alive
        if ($blkAlive.isDead -or $blkAlive.canRaiseDead) {throw 'Alive unit should block RaiseDead'}

        $dead=Invoke-ProgressionStep kill
        if (!$dead.isDead -or !$dead.canRaiseDead) {throw 'Dead companion should allow RaiseDead'}

        $res=Invoke-ProgressionStep resurrect
        if ($res.isDead -or !$res.isConscious -or $res.hp -ne $res.maxHp -or $res.canRaiseDead) {
            throw "Resurrect check failed: $($res | ConvertTo-Json -Compress)"
        }
        $res | ConvertTo-Json -Depth 6 | Set-Content "$dir/progression-after.json"
        return
    }

    # Cold reload verification!
    $savedId=Read-ProgressionSlot $Id 2 $true $greatsword $breastplate
    if ($script:sentryId -and $script:sentryId -cne $savedId) {throw 'Instance changed during reload'}
    $script:sentryId=$savedId
    Start-Sleep -Seconds 3
    $reloaded=Invoke-ProgressionStep inspect
    Assert-CompanionIdentity $reloaded
    if ($reloaded.level -ne 2 -or $reloaded.fighterLevel -ne 2 -or !$reloaded.hasCleave -or
        $reloaded.primaryHand -cne $greatsword -or $reloaded.armor -cne $breastplate -or
        $reloaded.isDead -or !$reloaded.isConscious -or $reloaded.hp -ne $reloaded.maxHp -or $reloaded.canRaiseDead) {
        throw "Reloaded progression state mismatch: $($reloaded | ConvertTo-Json -Compress)"
    }
    $reloaded | ConvertTo-Json -Depth 6 | Set-Content "$dir/progression-reloaded.json"

    # Read-only negative resurrection check under Petrified condition (no save follows).
    $dead2=Invoke-ProgressionStep kill
    if (!$dead2.isDead -or !$dead2.canRaiseDead) {throw 'Reloaded dead companion should allow RaiseDead'}
    $blkPet=Invoke-ProgressionStep resurrect_blocked_petrified blocked_petrified
    if (!$blkPet.isDead -or $blkPet.canRaiseDead -or !$blkPet.petrified) {throw 'Petrified block check failed'}
}

param([Parameter(Mandatory)][string]$SaveId, [switch]$ReadOnly, [switch]$AreaUnits,
    [string]$TokenAttempt, [string]$StaleAttempt, [switch]$BuildOnly, [switch]$Visuals,
    [object]$RecipePlan, [object]$RecipeReport, [string]$RecipeDir, [datetime]$RecipeDeadline,
    [string]$CancelFile, [string]$Evidence, [switch]$Control, [ValidateSet(1,2)][int]$ExpectedCount=1, [switch]$PartyState,
    [ValidateSet('route','lab')][string]$Drive, [switch]$WithSentry, [switch]$RecruitmentSnapshot, [switch]$CompanionTest,
    [ValidateSet('Meeting','Join','Decline','Full')][string]$Choice='Meeting')
$ErrorActionPreference='Stop'
. "$PSScriptRoot/Saves.ps1"
. "$PSScriptRoot/TokenGate.ps1"
$recruit=$Choice -ne 'Meeting'
if ($recruit -and !$CompanionTest) {throw 'Choice requires CompanionTest'}
if ($CompanionTest) {
    $registry=Get-Content "$PSScriptRoot/../src/TestCompanion/blueprint-ids.json" -Raw | ConvertFrom-Json
    $meetingGuid=($registry.objects | Where-Object key -ceq MeetingNpc).guid
    if ($meetingGuid -cnotmatch '^[0-9a-f]{32}$') {throw 'Missing MeetingNpc'}
    if ($ReadOnly -or $AreaUnits -or $PartyState -or $RecruitmentSnapshot -or $RecipePlan -or $TokenAttempt -or $Evidence -or $Control -or $Visuals) {
        throw 'CompanionTest requires a standalone save cycle'
    }
    . "$PSScriptRoot/AreaUnits.ps1"
    if ($recruit) { . "$PSScriptRoot/CompanionChoice.ps1" }
}
if ($RecruitmentSnapshot) {
    if ($PartyState) {throw 'Choose one snapshot mode'}
    $PartyState=$true
    . "$PSScriptRoot/AreaUnits.ps1"
}
if ($PartyState -and (!$ReadOnly -or $AreaUnits -or $RecipePlan -or $TokenAttempt -or $Evidence -or $Visuals -or $Control)) {
    throw 'PartyState requires an isolated read-only cycle'
}
if ($AreaUnits) {
    if (!$ReadOnly -or $RecipePlan -or $TokenAttempt -or $Evidence) {throw 'AreaUnits requires an isolated read-only cycle'}
    . "$PSScriptRoot/AreaUnits.ps1"
}
if (($StaleAttempt -or $BuildOnly) -and !$TokenAttempt) {throw 'TokenAttempt required'}
if ($StaleAttempt -and !$BuildOnly) {throw 'StaleAttempt requires BuildOnly'}
if ($Evidence) {
    . "$PSScriptRoot/TokenAssertions.ps1"
    if ($BuildOnly -or $StaleAttempt -or ($Control -and $TokenAttempt) -or (!$Control -and !$TokenAttempt)) {throw 'Invalid scenario'}
    if ($Control) {$ReadOnly=$true}
} elseif ($Control) {throw 'Missing evidence directory'}
if (!$Evidence -and $TokenAttempt -and !$ReadOnly -and !$BuildOnly) {throw 'Token requires ReadOnly or BuildOnly'}
if ($RecipePlan) {
    if (!$ReadOnly -or $TokenAttempt -or $Evidence -or $Visuals -or !$RecipeDir -or $RecipePlan.saveId -cne $SaveId) {throw 'Invalid recipe mode'}
    . "$PSScriptRoot/RecipeSteps.ps1"
    Test-RecipeDeadline
}
$bridge=Join-Path $PSScriptRoot 'Bridge.ps1'
$options=@{CompanionTest=$CompanionTest}
if ($Drive) {
    if (!$ReadOnly -or $TokenAttempt -or $AreaUnits -or $PartyState -or $RecipePlan -or $Control -or $Evidence -or $CompanionTest) {throw 'Drive requires a dedicated read-only session'}
    $options.Drive=$Drive
    $options.CompanionTest=$WithSentry
}
if ($Visuals) {
    if (!$ReadOnly -or !$Evidence -or !$TokenAttempt) {throw 'Visuals requires a read-only token scenario'}
    $options=@{Assets=$true; OmmSourceDir="$(Split-Path $PSScriptRoot)/artifacts/token-omm/stage"; OmmModName='PathfinderTokenAssets'}
    $bundle=Join-Path $options.OmmSourceDir 'PathfinderTokenAssets/Bundles/PathfinderTokenAssets_content'
    if (!(Test-Path -LiteralPath $bundle -PathType Leaf)) {throw "Отсутствует бандл $bundle. Повторите BuildOmmPackage.ps1."}
    $Evidence=(Resolve-Path -LiteralPath $Evidence).Path
    if (Get-ChildItem -LiteralPath $Evidence -Force) {throw 'Visuals requires an empty evidence directory'}
}
$journal=Join-Path (Split-Path $PSScriptRoot) 'artifacts/bridge/run.json'
function Send-Command([string]$Command) {
    if ($RecipePlan) {
        Test-RecipeDeadline
        if ($Command -cnotin 'status','dismiss','load','inspect') {throw 'Unexpected command'}
        if ((Get-Content $journal -Raw|ConvertFrom-Json).key -cne $run.key) {throw 'Bridge session changed'}
    }
    if ($CancelFile -and !$startedWrite -and (Test-Path -LiteralPath $CancelFile)) {throw 'CANCELLED'}
    if ($Evidence -and !$startedWrite -and ((Test-Path "$Evidence/CANCEL") -or (Test-Path "$(Split-Path $Evidence)/CANCEL"))) {throw 'CANCELLED'}
    $r=& $bridge $Command | ConvertFrom-Json
    if (!$r.state) {throw 'Missing reply'}
    Write-Host "$Command $($r.pid) $($r.state) $($r.reason) frame=$($r.frame)"
    if ($RecipePlan -and $r.state -notin 'connecting','timeout','offline','unknown') {
        if ($r.pid -ne $run.process -or $r.adapter -cne 'WotR' -or $r.version -ne 1 -or
            $r.hash -ne $run.hashes.'PathfinderBridge.dll') {throw 'Bridge identity mismatch'}
    }
    return $r
}
function Wait-State([string]$State) {
    $until=[datetime]::UtcNow.AddMinutes(6)
    $dismissed=$false
    while ([datetime]::UtcNow -lt $until) {
        $r=Send-Command status
        if ($State -eq 'menu_ready' -and $TokenAttempt -and $r.state -eq 'blocked') {
            if ($BuildOnly) {return $r}
            if ($r.reason -ne 'umm') {Assert-TokenBuild $run $r}
        }
        if ($r.state -eq $State -and $r.isolated) {return $r}
        if ($r.state -eq 'blocked' -and $r.reason -eq 'umm' -and !$dismissed -and $State -eq 'menu_ready') {
            $null=Send-Command dismiss
            $dismissed=$true
        } elseif ($r.state -notin 'loading','connecting','timeout','saving','busy') {
            throw "Expected $State, got $($r.state) $($r.reason)"
        }
        Start-Sleep -Seconds 3
    }
    throw "Timeout waiting for $State"
}
function Assert-Player($Expected,$Actual) {
    foreach ($field in 'gameId','area','money') {
        if ($Actual.$field -ne $Expected.$field) {throw "Mismatch $field"}
    }
    if ($null -eq $Expected.heroId -or $Actual.heroId -cne $Expected.heroId -or !$Actual.party.Count -or
        ($Actual.party -join ',') -cne ($Expected.party -join ',')) {throw 'Hero or party mismatch'}
}
function Invoke-SaveSession([string]$Id,[bool]$Write) {
    if ($Id -cnotmatch '^[A-F0-9]{64}$') {throw 'Expected a SHA256 from Import-TestCopy'}
    if ($CancelFile -and (Test-Path -LiteralPath $CancelFile)) {throw 'CANCELLED'}
    if ($Evidence -and ((Test-Path "$Evidence/CANCEL") -or (Test-Path "$(Split-Path $Evidence)/CANCEL"))) {throw 'CANCELLED'}
    if ($RecipePlan) {Test-RecipeDeadline}
    $base=Get-SlotInfo (Join-Path $library "$Id.zks") -WithPlayer
    if ($base.status -ne 'indexed' -or $base.id -ne $Id -or $base.Type -ne 'Manual') {throw 'Invalid source'}
    if (!$TokenAttempt -and !(Test-Path "$env:WOTR_PATH/Mods/PathfinderToken")) {
        Assert-TokenDependency (Join-Path $library "$Id.zks")
    }
    if ($recruit) {
        $full=$Choice -eq 'Full'
        $area=if ($full) {'8217b05e37078414981d994151f0ffb1'} else {'bad465e5404604346bdf71ef50b3299a'}
        if ($base.area -cne $area -or ($base.party.Count -eq 6) -ne $full) {throw 'Wrong meeting area or group size'}
        $options.Story=$true
        $options.OpenMeeting=$Write -or $declined
        $options.FullParty=$full
    }
    if ($Evidence) {
        $phase=if ($Control) {'control'} elseif ($Write) {'grant'} else {'reload'}
        $phase | Set-Content "$Evidence/phase.txt"
    }
    & $bridge start -SaveId $Id -TokenAttempt $TokenAttempt -StaleAttempt $StaleAttempt @options | Out-Host
    $run=Get-Content $journal -Raw|ConvertFrom-Json
    $profile=Join-Path $profileRoot $run.key
    $startedWrite=$false
    try {
        if ($Evidence) {
            $run.key | Set-Content "$Evidence/$phase.key"
        }
        if ($RecipePlan) {
            $RecipeReport.session=$run.key
            $RecipeReport.gamePid=$run.process
            $run.key | Set-Content "$RecipeDir/recipe.key"
        }
        $menu=Wait-State menu_ready
        if ($menu.adapter -cne 'WotR' -or (!$RecipePlan -and $menu.capabilities -notcontains 'grant') -or
            $menu.capabilities -contains 'quest_complete') {throw 'Expected WotR adapter'}
        if ($TokenAttempt) {
            Assert-TokenBuild $run $menu
            if ($StaleAttempt) {
                $refused=Send-Command load
                if ($refused.state -ne 'blocked' -or $refused.reason -ne 'token_mvid') {throw 'Stale load gate failed'}
            }
            if ($BuildOnly) {return}
        }
        if ($RecipePlan) {
            if (!$menu.game -or !$menu.build -or $menu.capabilities -cnotcontains 'inspect' -or
                $menu.capabilities -cnotcontains 'load') {throw 'Missing version or capability'}
            $RecipeReport.build=$menu | Select-Object game,build,hash,version,adapter
        }
        if ($menu.slots -ne 1) {throw 'Expected exactly one slot'}
        $response=Send-Command load
        if ($response.state -ne 'loading') {throw 'Load refused'}
        $player=Wait-State area_ready
        if ($RecipePlan) {
            if ($player.gameId -cne $base.GameId) {throw 'Loaded another campaign save'}
            Invoke-RecipeSteps $RecipePlan $RecipeReport {
                $reply=Send-Command inspect
                if ($reply.state -eq 'area_ready' -and (!$reply.isolated -or $reply.gameId -cne $base.GameId)) {throw 'Wrong profile'}
                $reply
            }
            return
        }
        Assert-Player $base $player
        if ($Drive) {
            $dir=Join-Path (Split-Path $journal) $run.key
            $player | ConvertTo-Json -Depth 8 | Set-Content "$dir/ready.json"
            Write-Host "Control $Drive session=$($run.key) area=$($player.area)"
            $deadline=[datetime]::UtcNow.AddMinutes(20)
            while (!(Test-Path "$dir/STOP") -and [datetime]::UtcNow -lt $deadline) {
                if (!(Get-Process -Id $run.process -ErrorAction SilentlyContinue)) {break}
                Start-Sleep -Seconds 1
            }
            return
        }
        if ($recruit) {
            Test-CompanionChoice
        } elseif ($CompanionTest) {
            Start-Sleep -Seconds 3
            $scene=Test-AreaUnits $run $player -SnapshotOnly
            $scene | ConvertTo-Json -Depth 8 | Set-Content "$(Split-Path $journal)/$($run.key)/area-state.json"
            $units=@($scene.items | Where-Object originalGuid -ceq $meetingGuid)
            if ($units.Count -ne 1 -or !$units[0].active -or $units[0].playerFaction -or $units[0].guid -cne $meetingGuid) {
                throw "Expected one active meeting NPC, found $($units.Count). Inspect $($run.key)"
            }
            if ($Write) {$script:meetingInstance=$units[0].instance}
            elseif ($units[0].instance -cne $script:meetingInstance) {throw 'Meeting NPC recreated'}
            Write-Host "Verified meeting NPC $($units[0].instance) session $($run.key)"
        }
        if ($PartyState -or $recruit) {
            for ($i=0; $i -lt 15; $i++) {
                Start-Sleep -Seconds 1
                $snapshot=Send-Command party_state
                if ($snapshot.state -ne 'area_ready' -or !$snapshot.isolated -or $snapshot.pid -ne $run.process -or
                    $snapshot.hash -cne $run.hashes.'PathfinderBridge.dll' -or $snapshot.capabilities -cnotcontains 'party_state') {
                    throw 'Unexpected party snapshot session'
                }
                Assert-Player $base $snapshot
                if ($snapshot.portraits.Count -eq $base.party.Count) {break}
            }
            $report="$(Split-Path $journal)/$($run.key)/party-state.json"
            $snapshot | ConvertTo-Json -Depth 12 | Set-Content $report
            Write-Host "Party report $report"
            if ($snapshot.partyIssues.Count) {throw "Partial snapshot: $($snapshot.partyIssues -join ', ')"}
            $rows=$snapshot.roster
            $active=@($rows | Where-Object role -in 'hero','party')
            $reserve=@($rows | Where-Object role -eq 'reserve')
            $expected=($base.party | Sort-Object) -join ','
            if (!$RecruitmentSnapshot -and !$recruit -and (!$reserve.Count -or $active.Count -lt 2)) {throw 'Expected active and reserve companions'}
            if ((($active.instance | Sort-Object) -join ',') -cne $expected -or
                (($rows | Where-Object role -eq 'hero').instance -join ',') -cne $base.heroId -or
                ($rows.instance | Sort-Object -Unique).Count -ne $rows.Count) {throw 'Invalid party or reserve'}
            if ((($snapshot.portraits | Sort-Object) -join ',') -cne $expected) {throw 'HUD mismatch'}
            foreach ($row in $rows) {
                if (!$row.instance -or !$row.guid -or !$row.equipment.Count -or $null -eq $row.handSet) {throw 'Incomplete member'}
                foreach ($slot in $row.equipment) {
                    if (!$slot.slot -or $null -eq $slot.occupied -or $slot.occupied -ne [bool]$slot.guid) {throw 'Incomplete slot'}
                }
            }
            Write-Host "Verified $($active.Count) portraits and $($reserve.Count) reserve members"
            if ($RecruitmentSnapshot) {
                Test-AreaUnits $run $player -SnapshotOnly | ConvertTo-Json -Depth 8 | Set-Content (Join-Path (Split-Path $report) 'area-state.json')
            }
            if (!$recruit) {return}
            Test-CompanionRoster $snapshot
        }
        if ($AreaUnits) {
            Test-AreaUnits $run $player $previousHandle
            return
        }
        if ($ReadOnly -and !$TokenAttempt -and !$Control) {
            $foreign=Send-Command quest_complete
            if ($foreign.reason -ne 'unsupported_command') {throw 'Kingmaker command accepted'}
            $report="$(Split-Path $journal)/$($run.key)/wotr.json"
            @{adapter=$player.adapter;source=$Id;menu=$menu;loaded=$player;foreign=$foreign}|ConvertTo-Json -Depth 8|Set-Content $report
            Write-Host "WotR report $report"
        }
        if ($Visuals) {
            Start-Sleep -Seconds 4
            $ids='||94c78aad3d124516bd300efd60b86fb2|b1cae77a29e4503438dc200b6b8a007e'
            $bad=& $bridge asset_probe -Arg "missing_texture$ids" | ConvertFrom-Json
            $bad | ConvertTo-Json | Set-Content "$Evidence/missing-texture.json"
            if ($bad.assetOk -or $bad.reason -ne 'missing_base_map') {throw 'Texture control failed'}
            $scene=& $bridge asset_probe -Arg "scene$ids|$Evidence/scene.png" -TimeoutMs 20000 | ConvertFrom-Json
            $scene | ConvertTo-Json | Set-Content "$Evidence/scene.json"
            if (!$scene.assetOk -or $scene.assetTriangles -ne 130 -or $scene.assetShader -cne 'Owlcat/Lit' -or
                $scene.assetDetail -notmatch 'tokenIcon=ExplorerToken_Icon:128x128;' -or
                $scene.assetDetail -notmatch 'baseMap=ExplorerToken_Albedo:512x512;' -or
                $scene.assetDetail -notmatch 'magenta=0$') {throw "Scene failed: $($scene.assetDetail)"}
        }
        Write-Host "Verified party=$($base.party.Count) money=$($player.money)"
        if ($Evidence) {Test-TokenPhase $phase $profile}
        if (!$Write -and !$Control) {return}
        $startedWrite=$true
        $response=Send-Command save
        if ($response.state -eq 'blocked') {$startedWrite=$false;throw "Save refused: $($response.reason)"}
        $saved=Wait-State saved
        $startedWrite=$false
        if ($saved.output -cnotmatch '^Manual_\d+_PFKITRESULT(?:_1)?\.zks$') {throw 'Unexpected output'}
        if ((Get-FileHash "$profile/Manual_1_PFKIT.zks").Hash -ne $Id) {throw 'Source changed'}
        if ($Control) {return}
        $new=Import-TestCopy (Join-Path $profile $saved.output)
        if (!$TokenAttempt -and !$recruit) {$base.Money=[long]$base.Money+1}
        Assert-Player $base $saved
        if ($new.money -ne $base.Money -or $new.id -eq $Id) {throw 'Invalid persisted state'}
        if ($Evidence) {$new.id | Set-Content "$Evidence/result.id"}
        return $new.id
    } finally {
        if ($startedWrite) {
            # Never close the process during a pending commit.
            $end=[datetime]::UtcNow.AddMinutes(6)
            do {
                $final=Send-Command status
                if ($final.state -in 'saved','failed','offline','area_ready') {break}
                if ([datetime]::UtcNow -gt $end) {throw 'Write state unknown. Inspect run.json before restoring.'}
                Start-Sleep -Seconds 2
            } while ($true)
        }
        if ($RecipePlan -and (Get-Content $journal -Raw|ConvertFrom-Json).key -cne $run.key) {throw 'Bridge session changed'}
        if (!$Drive -or (Get-Process -Id $run.process -ErrorAction SilentlyContinue)) { & $bridge stop | Out-Host }
        & $bridge restore | Where-Object {$_ -is [string]} | Out-Host
        if ($recruit) {
            Assert-CompanionLog "$(Split-Path $journal)/$($run.key)/GameLogFull.txt" ($Write -and !$declined)
        }
    }
}
if ($BuildOnly) {$ReadOnly=$true}
$previousHandle=$null
$result=Invoke-SaveSession $SaveId (!$ReadOnly)
if ($AreaUnits) {
    if (!$result) {throw 'Missing first snapshot handle'}
    $previousHandle=$result
    $null=Invoke-SaveSession $SaveId $false
}
if (!$ReadOnly) {
    Write-Host "Cold reload $result"
    Invoke-SaveSession $result $false
}
if ($BuildOnly) {'PASS build gate'} else {'PASS save cycle'}

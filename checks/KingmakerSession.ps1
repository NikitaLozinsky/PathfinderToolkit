. "$PSScriptRoot/Saves.ps1"
. "$PSScriptRoot/KingmakerSaves.ps1"
$bridge="$PSScriptRoot/Bridge.ps1"
$work="$(Split-Path $PSScriptRoot)/artifacts/kingmaker/bridge"
if ($ScenarioId) {
    if (!$ReadOnly) {throw 'Kingmaker MCP requires read-only mode'}
    $scenarioDir="$(Split-Path $PSScriptRoot)/artifacts/scenario/$ScenarioId"
    Assert-LocalFolder $scenarioDir
    $session=[ordered]@{game='Kingmaker';mode='read_only';phase='starting';verified=$false;cleanup=$false}
}
function Publish-KmSession($Phase,$Status='running',$Failure=$null) {
    if (!$ScenarioId) {return}
    $session.phase=$Phase
    $attempt=@{status=$Status;error=$Failure;cleanup=$session.cleanup;checks=$session}
    $index=@{source=$SaveId;status=$Status;session=$session;attempts=@($attempt)}
    $index | ConvertTo-Json -Depth 6 | Set-Content "$scenarioDir/index.tmp"
    [IO.File]::Move("$scenarioDir/index.tmp","$scenarioDir/index.json",$true)
}
function Assert-KmActive {
    if ($CancelFile -and (Test-Path -LiteralPath $CancelFile)) {throw 'CANCELLED'}
    if ($ScenarioId -and (Test-Path "$scenarioDir/CANCEL")) {throw 'CANCELLED'}
}
function Send-Km([string]$Action,[string]$Arg='') {
    $r=& $bridge $Action -Adapter Kingmaker -Arg $Arg | ConvertFrom-Json
    if (!$r.state -or $r.state -eq 'offline' -or $r.pid -ne $run.process) {throw "Lost session $Action"}
    if ($r.state -notin 'connecting','timeout','busy','cancelled' -and $r.reason -ne 'unsupported_command' -and
        ($r.adapter -cne 'Kingmaker' -or !$r.isolated -or $r.capabilities -notcontains 'quest_complete' -or
        $r.capabilities -contains 'grant')) {throw "Invalid adapter: $($r.reason)"}
    Write-Host "$($r.pid) $Action $($r.state) $($r.reason) $($r.objectiveState)"
    $r
}
function Wait-Km([string]$State) {
    $deadline=[datetime]::UtcNow.AddMinutes(6)
    $dismissed=$false
    while ([datetime]::UtcNow -lt $deadline) {
        Assert-KmActive
        $r=Send-Km status
        if ($r.state -eq $State) {
            if ($State -ne 'area_ready' -or !$r.loadingScreen) {return $r}
            Start-Sleep -Milliseconds 400
            continue
        }
        if ($r.state -eq 'blocked' -and $r.reason -eq 'umm' -and !$dismissed) {
            $dismiss=Send-Km dismiss
            $dismissed=$dismiss.state -ne 'busy'
        } elseif ($r.state -notin 'loading','saving','connecting','timeout','busy') {
            throw "Expected $State, received $($r.state) $($r.reason)"
        }
        Start-Sleep -Seconds 2
    }
    throw "Timeout $State"
}
function Invoke-KmSession([string]$Id,[string]$Phase,[scriptblock]$Play,[switch]$WriteResult,
                          [ValidateSet('None','Varnhold')][string]$Campaign='None',[switch]$Interrupt,
                          [string]$LabId,[switch]$RomanceLab) {
    if ($LabId) {
        if ($LabId -cnotmatch '^[a-f0-9]{32}\z' -or $Phase -notin 'story','missingDlc') {throw 'Invalid Kingmaker lab'}
        $kmLibrary=Join-Path (Split-Path $PSScriptRoot) "artifacts/kingmaker/story/lab-$LabId/copies"
    }
    $story=$null -ne $Play -or $Phase -eq 'missingDlc'
    if ($story -ne ($Phase -in 'story','missingDlc') -or ($story -and ($ReadOnly -or $ScenarioId)) -or
        ($Interrupt -and !$WriteResult)) {throw 'Invalid Kingmaker mode'}
    if ($Phase -ne 'empty') {
        if ($Id -cnotmatch '^[A-F0-9]{64}$') {throw 'Invalid SHA256'}
        $slot=Read-KmSlot "$kmLibrary/$Id.zks" -ReadOnly:$ReadOnly -Story:$story -Campaign $Campaign
        $expected=if ($Phase -eq 'change') {'Started'} else {'Completed'}
        if ($slot.id -cne $Id -or (!$ReadOnly -and !$story -and $slot.objective -ne $expected)) {throw 'Wrong source state'}
    }
    Assert-KmActive
    & $bridge start -Adapter Kingmaker -SaveId $Id -KmReadOnly:$ReadOnly -KmStory:$story -KmCampaign $Campaign -StoryLabId $LabId -RomanceLab:$RomanceLab | Out-Host
    $run=Get-Content "$work/run.json" -Raw|ConvertFrom-Json
    $pending=$false
    try {
        if ($ScenarioId) {
            $session.key=$run.key
            $session.process=$run.process
            Publish-KmSession menu
        }
        $menu=Wait-Km menu_ready
        if ((Send-Km grant).reason -ne 'unsupported_command') {throw 'WotR command accepted'}
        if ($Phase -eq 'empty') {
            if ($menu.slots -ne 0 -or (Send-Km load).reason -ne 'empty_or_missing_dlc') {throw 'Nonempty profile'}
            if ((Send-Km cancel).state -ne 'cancelled' -or (Wait-Km menu_ready).slots -ne 0) {throw 'Cancel failed'}
            return
        }
        Assert-KmActive
        if ($menu.slots -ne 1) {throw 'Wrong slot count'}
        $load=Send-Km load
        if ($Phase -eq 'missingDlc') {
            if ($load.state -ne 'blocked' -or $load.reason -ne 'missing_dlc') {throw 'Expected missing_dlc'}
            return [pscustomobject]@{key=$run.key;source=$Id;reason=$load.reason}
        }
        if ($load.state -ne 'loading') {throw "Load refused: $($load.reason)"}
        Publish-KmSession loading
        $before=Wait-Km area_ready
        if ($before.gameId -ne $slot.gameId -or $before.area -ne $slot.area -or $before.money -ne $slot.money -or
            $before.heroId -ne $slot.hero -or ($before.party -join ',') -ne ($slot.party -join ',')) {throw 'Loaded state mismatch'}
        if ($story) {
            if ($menu.game -cne '2.1.7b' -or !$run.kmStory -or $run.kmCampaign -cne $Campaign -or $run.saveId -cne $Id) {
                throw 'Unexpected story profile'
            }
            $result=[ordered]@{key=$run.key;pid=$run.process;game=$menu.game;campaign=$Campaign;source=$Id;area=$slot.area}
            $observation=& $Play
            $result.observation=$observation
            if ($WriteResult) {
                Assert-KmActive
                $pending=$true
                $result.output=Save-KmStoryResult -Interrupt:$Interrupt
                $pending=$false
            }
            return [pscustomobject]$result
        }
        if ($ReadOnly) {
            foreach ($command in 'quest_complete','save') {
                $reply=Send-Km $command
                if ($reply.state -ne 'blocked' -or $reply.reason -ne 'read_only') {throw "Expected read_only for $command"}
            }
            if ($ScenarioId) {
                $session.area=$before.area
                $session.verified=$true
                $session.capabilities=@('status','inspect','cancel','km_dialog_state','km_dialog_select')
                $session.writeDenied=$reply.reason
                $session | ConvertTo-Json | Set-Content "$work/$($run.key)/ready.json"
                Publish-KmSession area_ready
                $end=[datetime]::UtcNow.AddMinutes(5)
                while ([datetime]::UtcNow -lt $end) {
                    Start-Sleep -Seconds 2
                    Assert-KmActive
                    $state=Send-Km inspect
                    if ($state.state -eq 'busy') {continue}
                    if ($state.state -ne 'area_ready' -or $state.area -ne $slot.area -or $state.gameId -ne $slot.gameId) {
                        throw "Lost verified area: $($state.state) $($state.reason)"
                    }
                }
            }
            return $before
        }
        if ($before.objective -ne $kmGoal -or $before.objectiveState -ne $expected -or $before.questState -ne $slot.quest) {throw 'Loaded quest mismatch'}
        if ($Phase -eq 'reload') {return $before}
        if ((Send-Km auto_check).reason -ne 'auto_blocked') {throw 'Autosave guard'}
        if ((Send-Km quest_complete 'invalid').reason -ne 'quest_precondition') {throw 'Wrong recipe accepted'}
        $after=Send-Km quest_complete $kmGoal
        if ($after.objectiveState -ne 'Completed') {throw 'Transition failed'}
        $pending=$true
        $start=Send-Km save
        if ($start.state -eq 'blocked') {$pending=$false;throw "Save blocked $($start.reason)"}
        $saved=Wait-Km saved
        $pending=$false
        if ($saved.output -notmatch '^Manual_\d+_PFKITRESULT\.zks$') {throw 'Unexpected output'}
        $dir=Join-Path $kmProfiles $run.key
        if ((Get-FileHash "$dir/Manual_1_PFKIT.zks").Hash -ne $Id) {throw 'Input changed'}
        $result=Import-KmSlot "$dir/$($saved.output)"
        if ($result.gameId -ne $slot.gameId -or $result.objective -ne 'Completed' -or $result.id -eq $Id) {throw 'Persistence failed'}
        [pscustomobject]@{before=$before;after=$after;result=$result.id}
    } finally {
        if ($pending -and (Get-Process -Id $run.process -ErrorAction Ignore)) {
            $end=[datetime]::UtcNow.AddMinutes(6)
            do {
                $last=& $bridge status -Adapter Kingmaker | ConvertFrom-Json
                if ($last.state -in 'saved','failed','offline','area_ready') {break}
                if ([datetime]::UtcNow -ge $end) {throw 'Write outcome unknown. Check Bridge status before stop and restore.'}
                Start-Sleep 2
            } while ($true)
        }
        $current=Get-Content "$work/run.json" -Raw | ConvertFrom-Json
        if ($current.key -cne $run.key -or $current.process -ne $run.process -or $current.start -ne $run.start) {
            throw 'Bridge session changed before cleanup'
        }
        try {
            if ($ScenarioId) {
                $session.capabilities=@()
                $ready="$work/$($run.key)/ready.json"
                if (Test-Path -LiteralPath $ready) {Remove-Item -LiteralPath $ready}
            }
            Publish-KmSession restoring
        } finally {
            & $bridge stop -Adapter Kingmaker|Out-Host
            & $bridge restore -Adapter Kingmaker|Where-Object {$_ -is [string]}|Out-Host
            if ($ScenarioId) {$session.cleanup=$true}
        }
    }
}

function Save-KmStoryResult([switch]$Interrupt) {
    $start=Send-Km save
    if ($start.state -notin 'saving','saved','unknown','timeout','connecting') {throw "Story save refused: $($start.reason)"}
    if ($Interrupt) {
        if ($start.state -ne 'saving' -or !$start.saveRequested) {throw 'No write in progress'}
        $lost=Send-Km cancel
        if ($lost.state -ne 'cancelled') {throw "Interruption not observed: $($lost.state)"}
        $step=Get-Content "$work/$($run.key)/last-step.json" -Raw |ConvertFrom-Json
        if (!$step.writePending -or $step.next -ne 'observe_write_only') {throw 'Pending write was lost'}
        Write-Host 'PASS interrupted client while saving, observation only'
    }
    $saved=Wait-Km saved
    if ($saved.output -cnotmatch '^Manual_\d+_PFKITRESULT(?:_1)?\.zks$') {throw 'Unexpected story slot name'}
    $repeat=& $bridge save -Adapter Kingmaker|ConvertFrom-Json
    if ($repeat.state -ne 'blocked' -or $repeat.reason -ne 'write_already_requested') {throw 'Save replay guard'}
    $profile=Join-Path $kmProfiles $run.key
    $file=Join-Path $profile $saved.output
    if (@(Get-ChildItem $profile -File -Filter '*.zks').Count -ne 2 -or
        (Get-FileHash "$profile/Manual_1_PFKIT.zks").Hash -cne $slot.id) {throw 'Unexpected profile changes'}
    $out=Read-KmSlot $file -Story -Campaign $slot.campaign
    if ($out.gameId -cne $slot.gameId -or $out.hero -cne $saved.heroId -or $out.area -cne $saved.area -or
        $out.id -ceq $slot.id -or $out.money -ne $saved.money -or ($out.party -join ',') -cne ($saved.party -join ',')) {
        throw 'Saved state differs from runtime'
    }
    $copy=Import-KmSlot $file -Story -Campaign $slot.campaign
    if ($copy.id -cne $out.id) {throw 'Story result changed during import'}
    Write-Host "PASS one result $($copy.id)"
    $copy.id
}

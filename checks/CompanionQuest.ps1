function Invoke-SealStep($Action) {
    if ($CancelFile -and (Test-Path $CancelFile)) {throw 'CANCELLED'}
    $r=& $bridge control -Arg "seal_$Action" -TimeoutMs 20000 | ConvertFrom-Json
    if (!$r.isolated -or $r.pid -ne $run.process -or $r.hash -cne $run.hashes.'PathfinderBridge.dll' -or
        $r.state -ne 'area_ready' -or !$r.control -or $r.gameId -cne $base.GameId) {throw "$Action failed $($r.reason)"}
    $s=$r.control | ConvertFrom-Json
    if ($s.action -cne $Action -or $s.UniqueId -cne $savedId) {throw "Unexpected reply $($r.control)"}
    return $s
}

function Assert-Seal($State,$Goals,$Answers,$Reward=0) {
    $null=Invoke-SealStep open
    Start-Sleep -Seconds 2
    $s=Invoke-SealStep read
    Write-Host ($s | ConvertTo-Json -Compress)
    $Answers=(@($Answers,"later") | Where-Object {$_}) -join ","
    if (!$s.open -or $s.state -cne $State -or ($s.goals -join ',') -cne $Goals -or
        ($s.answers -join ',') -cne $Answers -or $s.Money -ne ([long]$base.Money+$Reward) -or
        $s.journal -ne [int]($State -ne 'None')) {throw 'Quest journal, choices or reward mismatch'}
}

function Select-Seal($Choice) {
    $null=Invoke-SealStep $Choice
    Start-Sleep -Seconds 2
    if ((Invoke-SealStep read).busy) {throw "Still talking after $Choice"}
}

function Test-SentryQuest {
    $savedId=Read-SentrySlot $Id Remote
    Start-Sleep -Seconds 3
    if ($Write) {
        Assert-Seal None 'None,None,None,None,None' accept
        Select-Seal accept
        Assert-Seal Started 'Started,None,None,None,None' study
        Select-Seal later
        return
    }
    Assert-Seal Started 'Started,None,None,None,None' study
    Select-Seal study
    Assert-Seal Started 'Completed,Started,None,None,None' 'warn,hold,break'
    Select-Seal $route
    $end=switch ($route) {
        warn {'Completed,Completed,Completed,None,None'}
        hold {'Completed,Completed,None,Completed,None'}
        break {'Completed,Completed,None,None,Failed'}
    }
    $state,$reward=if ($route -eq 'break') {'Failed',0} else {'Completed',$ExpectedQuestReward}
    1..2 | ForEach-Object {
        Assert-Seal $state $end '' $reward
        Select-Seal later
    }
}

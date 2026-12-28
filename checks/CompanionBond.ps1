# Never retry an answer after an uncertain result. The Bridge journal retains each reply.
function Test-BondChoice($Stage,$Trust,$Answers,$Choose) {
    $null=Invoke-SealStep open
    Start-Sleep -Seconds 2
    $s=Invoke-SealStep read
    Write-Host "$bondPhase $($s.bond.stage) trust=$($s.bond.trust) money=$($s.Money) $($s.answers -join ',') -> $Choose"
    $expected=(@($Answers,'later') | Where-Object {$_}) -join ','
    if (!$s.open -or !$s.bond.rest -or $s.bond.stage -cne $Stage -or $s.bond.trust -ne $Trust -or
        $s.Money -ne $base.Money -or ($s.answers -join ',') -cne $expected -or $s.answers -cnotcontains $Choose) {
        throw "Bond mismatch before $Choose"
    }
    Select-Seal $Choose
}

function Test-SentryBond {
    $expected=if ($bondPhase -eq 'prepare') {'InParty'} else {'Remote'}
    $savedId=Read-SentrySlot $Id $expected
    if ($script:sentryId -and $script:sentryId -cne $savedId) {throw 'Sentry changed'}
    $script:sentryId=$savedId
    Start-Sleep -Seconds 3
    Write-Host "Bond phase $bondPhase from $Id"
    $threshold='BondFriends,BondCourt,BondPromise'
    switch ($bondPhase) {
        prepare {
            $null=Invoke-SentryStep reserve Remote
            $base.party=@($base.party | Where-Object {$_ -cne $savedId})
            Test-BondChoice Знакомство 1 'accept,BondFlirt,BondFriends' BondFlirt
            Test-BondChoice Флирт 1 'accept,BondFriends' accept
            Test-BondChoice Флирт 1 'study,BondFriends' study
            Test-BondChoice Флирт 1 'warn,hold,break,BondFriends' warn
            $base.Money=[long]$base.Money+$ExpectedQuestReward
            Test-BondChoice Флирт 2 $threshold later
        }
        friends {
            Test-BondChoice Флирт 2 $threshold BondFriends
            Test-BondChoice Дружба 2 '' later
        }
        conflict {
            Test-BondChoice Флирт 2 $threshold BondPromise
            Test-BondChoice Конфликт 2 'BondFriends,BondChoose' BondChoose
            Test-BondChoice Роман 2 BondBreak BondBreak
            Test-BondChoice Разрыв 2 'BondReconcile,BondGoodbye' later
        }
        reconcile {
            Test-BondChoice Разрыв 2 'BondReconcile,BondGoodbye' BondReconcile
            Test-BondChoice Примирение 2 BondGoodbye BondGoodbye
            Test-BondChoice 'Окончательный разрыв' 2 '' later
        }
        default {throw 'Unknown bond phase'}
    }
}

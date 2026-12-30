# Loaded by KingmakerMcpLive.ps1 inside its verified, disposable profile.
param([string]$Farewell)
$dialogId=if ($Farewell) {'3b3494309e81a3e489767449ed22d2f9'} else {'0d62b704677dbda4f9c1cb173ce0aa4b'}
$first='0850de858e913e64ea0bef59c7f3820e'
$second='95ec0c5b9f0078e44ac1a8e6f81842ae'
$last='a4540983dcda50342af64e7d9bf993c8'
function Invoke-KmDialogStep($Fields=@{},$ActionId=[guid]::NewGuid().ToString('N')) {
    $tool=if ($Fields.Count) {'km_dialog_select'} else {'km_dialog_state'}
    $parameters=@{session=$s.key;area=$s.area;actionId=$ActionId}+$Fields
    $end=[datetime]::UtcNow.AddSeconds($(if ($Farewell) {55} else {12}))
    while ([datetime]::UtcNow -lt $end) {
        $reply=Call-Tool $client $tool $parameters
        if ($reply.ok -and $reply.data.status -ne 'running') {return $reply.data}
        if (!$reply.ok -and $reply.error.code -ne 'control_unavailable') {throw $reply.error.message}
        Start-Sleep -Milliseconds 250
    }
    throw "No confirmed response: $tool $($reply.error.code)"
}
$initial=Invoke-KmDialogStep
if ($initial.status -ne 'closed') {throw "Unexpected dialog before fixture: $($initial | ConvertTo-Json -Compress)"}
$openArg=if ($Farewell) {"$dialogId|actors"} else {$dialogId}
for ($i=0;$i -lt 6;$i++) {
    $open=& "$PSScriptRoot/Bridge.ps1" dialog_open -Adapter Kingmaker -Arg $openArg | ConvertFrom-Json
    if ($open.state -ne 'busy') {break}
    Start-Sleep -Milliseconds 300
}
if ($open.control -ne 'scheduled') {throw "Fixture start failed: $($open.state) $($open.reason)"}
$startCue=Invoke-KmDialogStep
if ($Farewell) {
    $farewellId='884e35b725dcce947abf0874b6489cbe'
    $invite='402b7088924e01a4bb84749c9316ba27'
    $list=if ($Farewell -eq 'First') {'15148135ec1d38e4bb5343407fb199e7'} else {'b0e974f5d5aa13a469162e3aa75a82e7'}
    if (!$startCue.active) {throw "No first cue for $dialogId"}
    $current=$startCue
    for ($step=0;$step -lt 9 -and $current.active;$step++) {
        if ($current.dialog -ne $dialogId) {throw "Wrong dialog $($current.dialog)"}
        $answers=@($current.answers | Where-Object available)
        if ($farewellId -in $answers.guid) {
            $pick=if ($Farewell -eq 'Second' -and $invite -in $answers.guid) {$invite} else {$farewellId}
        } elseif ($answers.Count -eq 1 -and $answers[0].kind -in 'continue','exit') {
            $pick=$answers[0].guid
        } else {throw "Unexpected answers at $($current.cue) $($answers.guid)"}
        $fields=@{dialog=$dialogId;cue=$current.cue;answer=$pick}
        $action=[guid]::NewGuid().ToString('N')
        $current=Invoke-KmDialogStep $fields $action
        if ($current.selected -ne $pick) {throw "Unconfirmed choice $pick $($current.reason)"}
        if ($pick -eq $farewellId) {
            for ($i=0;$i -lt 5;$i++) {
                $lost=& "$PSScriptRoot/Bridge.ps1" cancel -Adapter Kingmaker | ConvertFrom-Json
                if ($lost.state -ne 'busy') {break}
                Start-Sleep -Milliseconds 250
            }
            if ($lost.state -ne 'cancelled') {throw 'Expected deliberate transport interruption'}
            $replay=Invoke-KmDialogStep $fields $action
            if ($replay.selected -ne $pick -or $replay.historyCount -ne $current.historyCount) {throw 'Choice replay changed the result'}
        }
    }
    if ($current.active) {throw 'Dialog did not finish'}
    $rows=Get-Content "$env:LOCALAPPDATA/PathfinderToolkit/Kingmaker/$($s.key).timeline.jsonl" | ConvertFrom-Json
    if (!($rows | Where-Object {$_.kind -eq 'gap' -and $_.value -like 'transport*'})) {throw 'Missing transport gap'}
    $choices=@($rows | Where-Object kind -eq choice)
    $hit=@($choices | Where-Object guid -eq $farewellId)
    if ($hit.Count -ne 1 -or $hit[0].dialog -ne $dialogId -or $hit[0].lists -join ',' -ne $list -or
        !$hit[0].cue -or !$hit[0].during -or ($invite -in $choices.guid) -ne ($Farewell -eq 'Second')) {
        throw "Wrong choice context $($s.key)"
    }
    'PASS Kanerah '+$Farewell+' '+$s.key+' '+$list
    return
}
if ($startCue.dialog -ne $dialogId -or $startCue.cue -ne $first) {throw "Wrong fixture: $($startCue | ConvertTo-Json -Compress)"}
$next=$startCue.answers | Where-Object kind -eq continue
if (!$next.available -or $next.guid -ne '17cf846dddf09244a93b53eaf26c8539') {throw 'Continue unavailable'}
$hiddenId=[guid]::NewGuid().ToString('N')
$bad=Invoke-KmDialogStep @{dialog=$dialogId;cue=$first;answer=$last} $hiddenId
if ($bad.reason -ne 'answer_unavailable' -or $bad.historyCount -ne $startCue.historyCount) {throw 'Hidden answer accepted'}
$action=[guid]::NewGuid().ToString('N')
$step=@{dialog=$dialogId;cue=$first;answer=$next.guid}
$shown=Invoke-KmDialogStep $step $action
if ($shown.selected -ne $next.guid -or $shown.cue -ne $second -or $last -notin $shown.answers.guid) {throw "Continue failed: $($shown | ConvertTo-Json -Compress)"}
$repeat=Invoke-KmDialogStep $step $action
$stale=Invoke-KmDialogStep $step
$finish=@{dialog=$dialogId;cue=$second;answer=$last}
$conflict=Invoke-KmDialogStep $finish $action
$retry=Invoke-KmDialogStep $finish $hiddenId
if ($retry.reason -ne 'action_conflict') {throw 'Reused a rejected actionId'}
if ($repeat.cue -ne $second -or $repeat.selected -ne $next.guid -or $stale.reason -ne 'cue_changed' -or
    $conflict.reason -ne 'action_conflict' -or $conflict.historyCount -ne $shown.historyCount) {throw 'Replay or stale cue guard failed'}
$done=Invoke-KmDialogStep $finish
if ($done.selected -ne $last -or $done.active -or (Invoke-KmDialogStep).status -ne 'closed') {throw 'Missing end of dialogue'}
'PASS Kingmaker dialogue, hidden answer, continue, replay, stale cue, conflict, selection and close'

# Loaded by KingmakerMcpLive.ps1 inside its verified, disposable profile.
$dialogId='0d62b704677dbda4f9c1cb173ce0aa4b'
$first='0850de858e913e64ea0bef59c7f3820e'
$second='95ec0c5b9f0078e44ac1a8e6f81842ae'
$last='a4540983dcda50342af64e7d9bf993c8'
function Invoke-KmDialogStep($Fields=@{},$ActionId=[guid]::NewGuid().ToString('N')) {
    $tool=if ($Fields.Count) {'km_dialog_select'} else {'km_dialog_state'}
    $parameters=@{session=$s.key;area=$s.area;actionId=$ActionId}+$Fields
    for ($i=0;$i -lt 14;$i++) {
        $reply=Call-Tool $client $tool $parameters
        if ($reply.ok -and $reply.data.status -ne 'running') {return $reply.data}
        if (!$reply.ok -and $reply.error.code -ne 'control_unavailable') {throw $reply.error.message}
        Start-Sleep -Milliseconds 250
    }
    throw "No confirmed response: $tool $($reply.error.code)"
}
$initial=Invoke-KmDialogStep
if ($initial.status -ne 'closed') {throw "Unexpected dialog before fixture: $($initial | ConvertTo-Json -Compress)"}
for ($i=0;$i -lt 6;$i++) {
    $open=& "$PSScriptRoot/Bridge.ps1" dialog_open -Adapter Kingmaker -Arg $dialogId | ConvertFrom-Json
    if ($open.state -ne 'busy') {break}
    Start-Sleep -Milliseconds 300
}
if ($open.control -ne 'scheduled') {throw "Fixture start failed: $($open.state) $($open.reason)"}
$startCue=Invoke-KmDialogStep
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

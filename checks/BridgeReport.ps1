param([int[]]$ProcessIds)
$ErrorActionPreference='Stop'
$base=Join-Path (Split-Path $PSScriptRoot) 'artifacts/bridge'
$records=foreach ($file in Get-ChildItem "$base/*/run.json" | Sort-Object LastWriteTime) {
    $run=Get-Content $file -Raw | ConvertFrom-Json
    if ($ProcessIds -and $run.process -notin $ProcessIds) {continue}
    $folder=$file.DirectoryName
    $errors=0
    $logs=0
    foreach ($log in 'Player.log','Log.txt','GameLogFull.txt') {
        $path=Join-Path $folder $log
        if (Test-Path $path) {
            $logs++
            $errors+=@(Select-String -Path $path -Pattern 'PathfinderBridge.*(error|exception)|at PathfinderToolkit\.').Count
        }
    }
    $events=@(Get-Content "$folder/events.jsonl" | ForEach-Object {$_ | ConvertFrom-Json})
    $ready=@($events | Where-Object state -eq 'menu_ready')
    $delta=@(Import-Csv "$folder/delta.csv")
    $invalid=@($delta | Where-Object Path -Match '(\\PathfinderBridge\\|\.dll$|\\Info\.json$)')
    $passed=$logs -eq 3 -and !$errors -and !$invalid.Count -and $events[-1].state -eq 'offline'
    if ($run.ordinary) {
        $passed=$passed -and !$ready.Count -and ($events.state -contains 'connecting') -and
            (Select-String -LiteralPath "$folder/Player.log" -SimpleMatch '[PathfinderBridge] Inactive: no test session' -Quiet)
    } else {
        $passed=$passed -and $ready.Count -ge 3 -and ($ready[-1].frame -gt $ready[0].frame) -and
            ($events.state -contains 'cancelled') -and ($events[-2].state -eq 'menu_ready') -and
            (@($ready | Where-Object { $_.pid -ne $run.process -or $_.hash -ne $run.hashes.'PathfinderBridge.dll' -or !$_.build -or !$_.game }).Count -eq 0)
    }
    [pscustomobject]@{
        PID=$run.process; Ordinary=$run.ordinary; Frames=($ready.frame -join ','); Logs=$logs
        Errors=$errors; ChangedPaths=@($delta.Path | Sort-Object -Unique).Count; Passed=$passed
    }
}
$records
if (!$records -or ($ProcessIds -and @($records).Count -ne $ProcessIds.Count) -or $false -in $records.Passed) {
    throw 'Incomplete or failed run. Inspect artifacts/bridge.'
}

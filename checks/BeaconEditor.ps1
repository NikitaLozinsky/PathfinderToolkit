param(
    [Parameter(Mandatory,Position=0)][ValidateSet('read','set','cancel','export','import','stop')][string]$Action,
    [double[]]$Pose, [string]$File
)
$ErrorActionPreference='Stop'
$root="$PSScriptRoot/../artifacts/bridge"
$run=Get-Content "$root/run.json" -Raw | ConvertFrom-Json
if ($run.key -cnotmatch '^[0-9a-f]{32}$') {throw 'Invalid session'}
$dir="$root/$($run.key)"
$ready=Get-Content "$dir/editor.json" -Raw | ConvertFrom-Json
if (!$ready.isolated -or $ready.pid -ne $run.process -or $ready.hash -cne $run.hashes.'PathfinderBridge.dll' -or
    $ready.area -cne 'bad465e5404604346bdf71ef50b3299a') {throw 'Wrong editor session'}
if ($Action -eq 'stop') {New-Item -ItemType File "$dir/STOP" | Out-Null; return}
$key='PfKit17.Caves1.Beacon'
if ($Action -in 'import','export' -and (!$File -or [IO.Path]::GetExtension($File) -ne '.json')) {throw 'Specify -File path.json'}
if ($Action -eq 'import') {
    $data=Get-Content -LiteralPath $File -Raw | ConvertFrom-Json
    if ($data.schema -ne 1 -or $data.area -cne $ready.area -or $data.key -cne $key -or
        $data.pose -isnot [array] -or @($data.pose | Where-Object {$_ -isnot [double] -and $_ -isnot [long]}).Count) {
        throw 'Wrong placement file'
    }
    $Pose=$data.pose
}
$command='read'
if ($Action -in 'set','import') {
    if ($Pose.Count -ne 5) {throw 'Expected -Pose x,y,z,yaw,scale'}
    $numbers=$Pose | ForEach-Object {$_.ToString('R',[cultureinfo]::InvariantCulture)}
    $command="set|$($ready.area)|$key|$($numbers -join '|')"
} elseif ($Action -eq 'cancel') {$command='cancel'}
$r=& "$PSScriptRoot/Bridge.ps1" control -Arg "decor_$command" -TimeoutMs 15000 | ConvertFrom-Json
if ($r.state -ne 'area_ready' -or !$r.isolated -or $r.pid -ne $ready.pid -or $r.hash -cne $ready.hash -or
    $r.gameId -cne $ready.gameId -or $r.area -cne $ready.area -or !$r.control) {throw "Editor: $($r.state) $($r.reason)"}
$s=$r.control | ConvertFrom-Json
if ($s.key -cne $key -or $s.area -cne $ready.area -or $s.pose.Count -ne 5) {throw 'Invalid placement reply'}
if ($Action -eq 'export') {
    $json=[ordered]@{schema=1;area=$s.area;key=$s.key;pose=$s.pose} | ConvertTo-Json
    $path=$ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($File)
    $stream=[IO.File]::Open($path,[IO.FileMode]::CreateNew)
    try {$stream.Write([Text.Encoding]::UTF8.GetBytes($json))} finally {$stream.Dispose()}
}
$s

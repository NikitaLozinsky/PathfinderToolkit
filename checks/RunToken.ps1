param(
    [Parameter(Mandatory)][ValidatePattern('^[A-F0-9]{64}$')][string]$SaveId,
    [ValidateRange(1,2)][int]$MaxAttempts=1,
    [switch]$Negative, [switch]$ModCheck,
    [ValidateSet('Story','Companion')][string]$Extra,
    [ValidatePattern('^$|^[a-f0-9]{32}$')][string]$ScenarioId=''
)
$ErrorActionPreference='Stop'
. "$PSScriptRoot/TokenAssertions.ps1"
. "$PSScriptRoot/TokenReport.ps1"
if ($Extra -and !$ModCheck) {throw 'Extra scenarios require ModCheck'}
$repo=Split-Path $PSScriptRoot
$id=if ($ScenarioId) {$ScenarioId} else {[guid]::NewGuid().ToString('N')}
$root=Join-Path $repo "artifacts/scenario/$id"
if (Test-Path -LiteralPath "$root/index.json") {throw 'Scenario already exists'}
New-Item -ItemType Directory -Force $root|Out-Null
Write-Host "Scenario $root"
$expected=if ($Negative) {2} else {1}
$summary=[ordered]@{id=$id;source=$SaveId;expected=$expected;limit=$MaxAttempts;attempts=@();status='running'}
function Write-ScenarioIndex {
    $summary | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath "$root/index.tmp"
    [IO.File]::Move("$root/index.tmp","$root/index.json",$true)
}
$reference=if (Test-Path "$repo/docs/TOKEN.md") {"$repo/docs/TOKEN.md"} else {"$repo/README.md"}
$plan=(Get-FileHash $reference).Hash
for ($n=1;$n -le $MaxAttempts;$n++) {
    $dir=Join-Path $root "attempt-$n"
    New-Item -ItemType Directory $dir|Out-Null
    $watch=[Diagnostics.Stopwatch]::StartNew()
    $report=[ordered]@{id=$id;number=$n;source=$SaveId;planHash=$plan;expected=$expected;status='running'}
    if ($ModCheck) {
        $report.validation=[ordered]@{profile='WOTR/PathfinderToken';version=1;step='build';sessions=@()}
    }
    $summary.attempts+=$report
    Write-ScenarioIndex
    try {
        if ((Test-Path "$root/CANCEL")) {throw 'CANCELLED'}
        if ((Test-Path "$repo/artifacts/bridge/run.json") -or (Get-Process Wrath -ErrorAction SilentlyContinue)) {throw 'Session busy'}
        if ((Get-FileHash $reference).Hash -cne $plan) {throw 'ASSERT reference changed'}
        # The active MCP server locks its DLL. Token.ps1 builds the mod from a separate snapshot.
        foreach ($project in 'Bridge','Client') {
            if (Test-Path "$root/CANCEL") {throw 'CANCELLED'}
            if (!(Test-Path "$repo/src/$project/$project.csproj") -and (Test-Path "$repo/pfkit.exe")) {
                $binary=if ($project -eq 'Bridge') {'net48/PathfinderBridge.dll'} else {'net8.0-windows/Client.dll'}
                if (!(Test-Path "$repo/src/$project/bin/Release/$binary")) {throw "Missing packaged $project"}
                continue
            }
            dotnet build "$repo/src/$project/$project.csproj" -c Release --nologo *>> "$dir/build.log"
            if ($LASTEXITCODE) {throw "$project Release failed, see build.log"}
        }
        $attempt=[guid]::NewGuid().ToString('N')
        $report.buildId=$attempt
        $build=& "$PSScriptRoot/Token.ps1" build -Attempt $attempt
        $report.build=$build
        $report.plan="../../../token/$attempt/TOKEN.md"
        if ((Get-FileHash "$dir/$($report.plan)").Hash -cne $plan) {throw 'ASSERT snapshot changed'}
        if ($ModCheck) {
            $report.validation.step='static'
            $snapshot="$repo/artifacts/token/$attempt"
            $raw=py -B "$repo/src/Metadata/modcheck.py" WOTR "$snapshot/src" "$snapshot/package"
            $code=$LASTEXITCODE
            $raw | Set-Content "$dir/static.json"
            $static=$raw | ConvertFrom-Json
            $report.validation.static=$static.status
            $report.validation.revision=$static.blueprints.revision
            $report.validation.issues=@($static.issues | ForEach-Object code)
            if ($code -or $static.status -ne 'pass') {throw 'ASSERT static check blocked launch, see static.json'}
            if (Test-Path "$root/CANCEL") {throw 'CANCELLED'}
            $report.validation.step='control'
            Write-ScenarioIndex
        }
        $cycle="$PSScriptRoot/SaveCycle.ps1"
        & $cycle -SaveId $SaveId -Control -Evidence $dir | Out-Host
        if ($ModCheck) {$report.validation.step='grant'; Write-ScenarioIndex}
        & $cycle -SaveId $SaveId -TokenAttempt $attempt -Evidence $dir -ExpectedCount $expected | Out-Host
        if ($Negative) {throw 'ASSERT negative test unexpectedly passed'}
        $verified=& "$PSScriptRoot/Token.ps1" verify -Attempt $attempt
        if ($ModCheck) {$report.validation.step='verify'}
        Complete-Scenario $dir $report $verified $SaveId
        if ($ModCheck -and (Test-Path "$root/CANCEL")) {throw 'CANCELLED'}
        if ($Extra) {
            $report.validation.step=$Extra
            Write-ScenarioIndex
            $options=@{SaveId=$SaveId;CancelFile="$root/CANCEL"}
            if ($Extra -eq 'Story') {
                & "$PSScriptRoot/StoryRun.ps1" @options *> "$dir/Story.log"
            } else {
                dotnet build "$repo/src/TestCompanion" -c Release --nologo *>> "$dir/build.log"
                if ($LASTEXITCODE) {throw 'TestCompanion build failed'}
                & "$PSScriptRoot/TestCompanion.ps1" @options *> "$dir/Companion.log"
            }
            $report.validation.extraPassed=$Extra
        }
        $report.status='passed'
    } catch {
        $report.error=$_.Exception.Message
        $report.status=if ($report.error -eq 'CANCELLED') {'cancelled'} elseif ($report.error.StartsWith('ASSERT ')) {'assertion_failed'} else {'infrastructure_failed'}
        if ($report.error -match '^ASSERT count expected=(\d+) actual=(\d+)') {$report.actual=[int]$Matches[2]}
        $_|Out-String|Set-Content "$dir/error.txt"
    } finally {
        $report.seconds=[int]$watch.Elapsed.TotalSeconds
        $report.cleanup=!(Test-Path "$repo/artifacts/bridge/run.json")
        foreach ($phase in 'control','grant','reload') {
            if (Test-Path "$dir/$phase.key") {
                $key=(Get-Content "$dir/$phase.key" -Raw).Trim()
                $report["$($phase)Journal"]="../../../bridge/$key/"
                if (!(Test-Path "$repo/artifacts/bridge/$key/cloud-after.json")) {$report.cleanup=$false}
            }
        }
        if ($ModCheck) {
            $v=$report.validation
            if ($v.step -eq 'grant' -and (Test-Path "$dir/phase.txt")) {$v.step=Get-Content "$dir/phase.txt"}
            if ($report.newExceptions.Count) {$v.step=($report.newExceptions[0] -split ' ')[0]}
            try {
                $baseline=$null
                foreach ($phase in 'control','grant','reload') {
                    if (!(Test-Path "$dir/$phase.key")) {continue}
                    $key=(Get-Content "$dir/$phase.key" -Raw).Trim()
                    if ($key -cnotmatch '^[a-f0-9]{32}$') {throw 'Invalid session key'}
                    $folder="$repo/artifacts/bridge/$key"
                    $options=@()
                    if ($baseline) {$options=@('--baseline',$baseline)}
                    $logs=py -B "$repo/src/Metadata/logcheck.py" WOTR $folder @options
                    if ($LASTEXITCODE) {throw "Log analysis failed for $phase"}
                    $logs | Set-Content "$dir/$phase.logs.json"
                    $fresh=@($logs | ConvertFrom-Json | Where-Object new -gt 0)
                    $item=[ordered]@{phase=$phase;newGroups=$fresh.Count;sample=@($fresh | Select-Object -First 1)}
                    $v.sessions+=$item
                    if ($phase -eq 'control') {$baseline=$folder;continue}
                    $gate=Get-Content "$folder/build-check.json" -Raw -ErrorAction Stop | ConvertFrom-Json
                    $item.loadedMvid=$gate.actualMvid
                    if (!$gate.match -or $gate.actualMvid -cne $build.mvid) {throw "Loaded module mismatch in $phase"}
                }
                if ($report.status -eq 'passed') {
                    if (!$report.cleanup -or $v.sessions.Count -ne 3) {throw 'Incomplete cleanup or evidence'}
                    if (Test-Path "$root/CANCEL") {
                        $report.status='cancelled'
                        $report.error='CANCELLED'
                    } else {$v.step='complete'}
                }
            } catch {
                $v.diagnosticError=$_.Exception.Message
                if ($report.status -eq 'passed') {
                    $v.step='diagnostics'
                    $report.status='infrastructure_failed'
                    $report.error=$v.diagnosticError
                }
            }
        }
        Write-ScenarioReport $dir $report
        # A failed attempt is not a terminal result while a retry is pending.
        $retry=$n -lt $MaxAttempts -and $report.status -eq 'infrastructure_failed' -and $report.cleanup -and
            $report.error -match '^(Timeout waiting|Session busy|Expected .* got offline)'
        if (!$retry) {$summary.status=$report.status}
        Write-ScenarioIndex
        Write-Host "$($report.status) $dir/report.md"
    }
    if (!$retry) {break}
}
if ($summary.status -ne 'passed') {throw "$($summary.status) $($report.error)"}
"$dir/report.md"

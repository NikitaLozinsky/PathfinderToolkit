param(
    [Parameter(Mandatory)][ValidatePattern('^[A-F0-9]{64}$')][string]$SaveId,
    [ValidateRange(1,2)][int]$MaxAttempts=1,
    [switch]$Negative,
    [ValidatePattern('^$|^[a-f0-9]{32}$')][string]$ScenarioId=''
)
$ErrorActionPreference='Stop'
. "$PSScriptRoot/TokenAssertions.ps1"
. "$PSScriptRoot/TokenReport.ps1"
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
    $summary.attempts+=$report
    Write-ScenarioIndex
    try {
        if ((Test-Path "$root/CANCEL")) {throw 'CANCELLED'}
        if ((Test-Path "$repo/artifacts/bridge/run.json") -or (Get-Process Wrath -ErrorAction SilentlyContinue)) {throw 'Session busy'}
        if ((Get-FileHash $reference).Hash -cne $plan) {throw 'ASSERT reference changed'}
        # The active MCP server locks its DLL. Token.ps1 builds the mod from a separate snapshot.
        foreach ($project in 'Bridge','Client') {
            if (Test-Path "$root/CANCEL") {throw 'CANCELLED'}
            dotnet build "$repo/src/$project/$project.csproj" -c Release --nologo *>> "$dir/build.log"
            if ($LASTEXITCODE) {throw "$project Release failed, see build.log"}
        }
        $attempt=[guid]::NewGuid().ToString('N')
        $report.buildId=$attempt
        $build=& "$PSScriptRoot/Token.ps1" build -Attempt $attempt
        $report.build=$build
        $report.plan="../../../token/$attempt/TOKEN.md"
        if ((Get-FileHash "$dir/$($report.plan)").Hash -cne $plan) {throw 'ASSERT snapshot changed'}
        $cycle="$PSScriptRoot/SaveCycle.ps1"
        & $cycle -SaveId $SaveId -Control -Evidence $dir | Out-Host
        & $cycle -SaveId $SaveId -TokenAttempt $attempt -Evidence $dir -ExpectedCount $expected | Out-Host
        if ($Negative) {throw 'ASSERT negative test unexpectedly passed'}
        $verified=& "$PSScriptRoot/Token.ps1" verify -Attempt $attempt
        Complete-Scenario $dir $report $verified $SaveId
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

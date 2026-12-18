param(
    [Parameter(Mandatory)][ValidatePattern('^[A-F0-9]{64}$')][string]$SaveId,
    [Parameter(Mandatory)][ValidatePattern('^[a-f0-9]{32}$')][string]$ScenarioId,
    [Parameter(Mandatory)][ValidatePattern('^[A-F0-9]{64}$')][string]$Fingerprint,
    [ValidateRange(1,2)][int]$MaxAttempts=1
)
$ErrorActionPreference='Stop'
. "$PSScriptRoot/Saves.ps1"
$repo=Split-Path $PSScriptRoot
$root="$repo/artifacts/scenario/$ScenarioId"
Assert-LocalFolder $root
if (Test-Path "$root/index.json") {throw 'Run already started'}
$summary=[ordered]@{id=$ScenarioId;source=$SaveId;fingerprint=$Fingerprint;limit=$MaxAttempts;attempts=@();status='running'}
function Publish-RecipeJson($Value,[string]$Path) {
    $Value | ConvertTo-Json -Depth 16 | Set-Content -LiteralPath "$Path.tmp"
    [IO.File]::Move("$Path.tmp",$Path,$true)
}
$watch=[Diagnostics.Stopwatch]::StartNew()
for($n=1;$n -le $MaxAttempts;$n++){
    $dir="$root/attempt-$n"
    New-Item -ItemType Directory $dir |Out-Null
    $report=[ordered]@{id=$ScenarioId;number=$n;source=$SaveId;status='running';checks=@();cleanup=$false}
    $summary.attempts+=@($report)
    Publish-RecipeJson $summary "$root/index.json"
    try {
        if (Test-Path "$root/CANCEL") {throw 'CANCELLED'}
        $request=Get-Content "$root/request.json" -Raw
        $verified=dotnet "$repo/src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll" --repo $repo recipes verify $request $Fingerprint
        if ($LASTEXITCODE) {throw "Rejected plan $verified"}
        $plan=($verified |ConvertFrom-Json -DateKind String).plan
        if ($plan.saveId -cne $SaveId) {throw 'Save mismatch'}
        if ($n -eq 1) {Publish-RecipeJson $plan "$root/plan.json"}
        $deadline=[datetime]::UtcNow.AddSeconds($plan.timeoutSeconds-$watch.Elapsed.TotalSeconds)
        & "$PSScriptRoot/SaveCycle.ps1" -SaveId $SaveId -ReadOnly -RecipePlan $plan -RecipeReport $report -RecipeDir $dir -RecipeDeadline $deadline | Out-Host
        $report.status='passed'
    } catch {
        $report.error=$_.Exception.Message
        $report.status=if ($report.error -eq 'CANCELLED') {'cancelled'} elseif ($report.error.StartsWith('ASSERT ')) {'assertion_failed'} else {'infrastructure_failed'}
        $_|Out-String|Set-Content "$dir/error.txt"
    } finally {
        try {
            if (Test-Path "$repo/artifacts/bridge/run.json") {throw 'Bridge journal pending'}
            if ((Get-FileHash "$library/$SaveId.zks").Hash -cne $SaveId) {throw 'Source changed'}
            if ($report.session) {
                $folder="$repo/artifacts/bridge/$($report.session)"
                $profile="$profileRoot/$($report.session)"
                $report.recipeJournal="../../../bridge/$($report.session)/"
                $delta=@(Import-Csv "$folder/delta.csv")
                $report.modChanges=$delta.Count
                $protected=@($delta | Where-Object Path -Match '(\\Pathfinder(Bridge|Token)\\|\.dll$|\\Info\.json$)')
                if (!(Test-Path "$folder/run.json") -or !(Test-Path "$folder/cloud-after.json") -or
                    (Test-Path "$folder/changed.csv") -or $protected.Count -or
                    (Get-Content "$folder/cloud-before.json" -Raw) -cne (Get-Content "$folder/cloud-after.json" -Raw) -or
                    @(Get-ChildItem -LiteralPath $profile -File -Filter '*.zks').Count -ne 1 -or
                    (Get-FileHash "$profile/Manual_1_PFKIT.zks").Hash -cne $SaveId) {throw 'Unexpected write or restore mismatch'}
            }
            $report.cleanup=$true
            if ($report.status -eq 'passed' -and (Test-Path "$root/CANCEL")) {$report.status='cancelled'}
        } catch {
            $report.error="Cleanup: $($_.Exception.Message) $($report.error)"
            $report.status='infrastructure_failed'
        }
        $report.seconds=[int]$watch.Elapsed.TotalSeconds
        $retry=$n -lt $MaxAttempts -and $report.cleanup -and $report.status -eq 'infrastructure_failed' -and
            $report.error -match '^(Timeout waiting|Expected .* got offline)' -and $watch.Elapsed.TotalSeconds -lt $plan.timeoutSeconds
        if (!$retry) {$summary.status=$report.status}
        Publish-RecipeJson $report "$dir/report.json"
        @("# $ScenarioId · $($report.status)", "", "Cleanup · $($report.cleanup)", "", $report.error,
            $($report.checks | ForEach-Object {"- $($_.id) · $($_.status) · expected $($_.expected) · actual $($_.actual)"})) | Set-Content "$dir/report.md"
        Publish-RecipeJson $summary "$root/index.json"
    }
    if (!$retry) {break}
}
if ($summary.status -ne 'passed') {exit 1}

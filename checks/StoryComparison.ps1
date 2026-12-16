# Comparisons for the Arueshalae scenario. All three inputs come from the local SHA256 library.
function Compare-StoryCopies {
    param(
        [Parameter(Mandatory)][string]$StoryDll,
        [Parameter(Mandatory)][string]$Library,
        [Parameter(Mandatory)][ValidatePattern('^[A-F0-9]{64}$')][string]$FirstId,
        [Parameter(Mandatory)][ValidatePattern('^[A-F0-9]{64}$')][string]$SecondId,
        [Parameter(Mandatory)][ValidateSet('baseline','branches','repeat')][string]$Mode,
        [Parameter(Mandatory)][string]$Report
    )
    # Exit 1 is a successful comparison with differences.
    $PSNativeCommandUseErrorActionPreference = $false
    $raw = dotnet $StoryDll compare "$Library/$FirstId.zks" "$Library/$SecondId.zks" --out $Report
    $code = $LASTEXITCODE
    if ($code -notin 0,1 -or !$raw) { throw "Story comparison failed ($Mode, exit $code)" }
    $cmp = $raw | ConvertFrom-Json -Depth 10
    if ($cmp.sha256A -cne $FirstId -or $cmp.sha256B -cne $SecondId) { throw "Story copy hash mismatch ($Mode)" }
    if ($null -eq $cmp.questAndObjectiveDiffs -or $cmp.questCountA -lt 1 -or $cmp.questCountB -lt 1 -or
        $cmp.objectiveCountA -lt 1 -or $cmp.objectiveCountB -lt 1) {
        throw "Missing quest or objective data ($Mode). Rebuild PathfinderStory and check the input saves."
    }
    if ($cmp.questAndObjectiveDiffs.Count) {
        throw "Unexpected quest or objective change ($Mode): $($cmp.questAndObjectiveDiffs -join '; ')"
    }
    if ($Mode -eq 'branches' -and ($code -ne 1 -or $cmp.equal -or !$cmp.diffs.Count)) {
        throw 'The two story branches did not differ'
    }
    if ($Mode -eq 'repeat' -and ($code -ne 0 -or !$cmp.equal -or $cmp.diffs.Count)) {
        throw "Significant fields differed on repeat: $($cmp.diffs -join '; ')"
    }
    $cmp
}

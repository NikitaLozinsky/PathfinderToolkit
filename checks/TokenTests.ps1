$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$test = Join-Path $root ('artifacts/token-tests/' + [guid]::NewGuid().ToString('N'))
function Expect-Failure([scriptblock]$Run, [string]$Pattern) {
    try { & $Run | Out-Null }
    catch {
        if ($_.Exception.Message -notmatch $Pattern) { throw }
        return
    }
    throw "Expected failure: $Pattern"
}
New-Item -ItemType Directory "$test/checks","$test/docs","$test/src/Token" | Out-Null
try {
    $script = "$test/checks/Token.ps1"
    Copy-Item "$PSScriptRoot/Token.ps1" $script
    Copy-Item "$root/docs/TOKEN.md" "$test/docs"
    $src = "$test/src/Token"
    Copy-Item "$root/src/Token/*.cs","$root/src/Token/Token.csproj","$root/src/Token/Info.json" $src
    $runs = "$test/artifacts/token"
    $first = & $script build
    $one = "$runs/$($first.attempt)"
    $verified = & $script verify $first.attempt
    if (!$verified.mvid -or $verified.dllSha256 -ne $first.dllSha256) { throw 'Verification failed' }

    Expect-Failure { & $script build $first.attempt } ".+"
    & $script verify $first.attempt | Out-Null
    Set-Content "$one/package/extra.dll" "unexpected"
    Expect-Failure { & $script verify $first.attempt } "Unexpected package contents"
    Remove-Item "$one/package/extra.dll"

    # Старая DLL остаётся и в предыдущей попытке, и в обычном bin.
    New-Item -ItemType Directory "$src/bin/Release/net48" | Out-Null
    Copy-Item "$one/package/PathfinderToken.dll" "$src/bin/Release/net48"
    Set-Content "$src/Bad.cs" '#error IntentionalFailure'
    $bad = [guid]::NewGuid().ToString('N')
    Expect-Failure { & $script build $bad } 'compile failed'
    if (!(Select-String -LiteralPath "$runs/$bad/build.log" -Pattern 'IntentionalFailure') -or
        (Test-Path "$runs/$bad/manifest.json") -or (Test-Path "$runs/$bad/package")) { throw 'Unsafe failed build' }
    Expect-Failure { & $script verify $bad } 'manifest.json'
    Remove-Item "$src/Bad.cs"

    $original = Get-Content "$src/Info.json" -Raw
    Set-Content "$src/Info.json" '{}'
    $broken = [guid]::NewGuid().ToString('N')
    Expect-Failure { & $script build $broken } 'package failed'
    Expect-Failure { & $script verify $broken } 'manifest.json'
    Set-Content "$src/Info.json" $original -NoNewline

    Add-Content "$src/Entry.cs" 'public class DifferentBuild {}'
    $second = & $script build
    if ($second.version -ne $first.version -or $second.mvid -eq $first.mvid) { throw 'Expected distinct builds' }
    $two = "$runs/$($second.attempt)"
    Add-Content "$two/package/PathfinderToken.dll" "trailing bytes"
    Expect-Failure { & $script verify $second.attempt } "dllSha256"
    Copy-Item "$one/package/PathfinderToken.dll" "$two/package" -Force
    Expect-Failure { & $script verify $second.attempt } 'mvid'
    Add-Content "$one/package/Info.json" ' '
    Expect-Failure { & $script verify $first.attempt } 'infoSha256'
    Write-Host 'PASS: build, stale DLL, compile error, packaging error, MVID, Info.json'
} finally {
    Remove-Item -LiteralPath $test -Recurse -Force
}

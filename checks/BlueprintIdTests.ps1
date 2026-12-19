$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$test = Join-Path $root ('artifacts/blueprint-id-tests/' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory $test | Out-Null
Copy-Item "$root/src/Token/*.cs","$root/src/Token/Token.csproj","$root/src/Token/Info.json","$root/src/Token/ValidateBlueprintIds.ps1","$root/src/Token/blueprint-ids*.json" $test

$currentPath = "$test/blueprint-ids.json"
$releasedPath = "$test/blueprint-ids.released.json"
$original = Get-Content -LiteralPath $currentPath -Raw
$guid = '94c78aad3d124516bd300efd60b86fb2'
function Set-Registry($Registry, $Path = $currentPath) {
    $Registry | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $Path
}
function Invoke-TestBuild([string]$Name, [string]$ExpectedError = '') {
    $log = "$test/$Name.log"
    dotnet build "$test/Token.csproj" -c Release --nologo *> $log
    $exit = $LASTEXITCODE
    if ($ExpectedError) {
        if ($exit -eq 0 -or !(Select-String -LiteralPath $log -SimpleMatch $ExpectedError)) {
            throw "Expected build failure: $ExpectedError. See $log"
        }
    } elseif ($exit -ne 0) {
        throw "Build failed: $log"
    }
    Write-Host "PASS $Name"
}
function New-Registry { $original | ConvertFrom-Json }
function Assert-Generated([string]$Name) {
    $source = Get-Content "$test/obj/Release/net48/BlueprintIds.g.cs" -Raw
    if (!$source.Contains("Id_Token = `"$guid`"") -or !$source.Contains("Name_Token = `"$Name`"")) {
        throw 'Unexpected generated identity'
    }
    $stream = [IO.File]::OpenRead("$test/bin/Release/net48/PathfinderToken.dll")
    try {
        $pe = [Reflection.PortableExecutable.PEReader]::new($stream)
        $reader = [Reflection.Metadata.PEReaderExtensions]::GetMetadataReader($pe)
        $values = @{}
        foreach ($type in $reader.TypeDefinitions) {
            $definition = $reader.GetTypeDefinition($type)
            if ($reader.GetString($definition.Name) -cne 'BlueprintIds') { continue }
            foreach ($handle in $definition.GetFields()) {
                $field = $reader.GetFieldDefinition($handle)
                $constant = $reader.GetConstant($field.GetDefaultValue())
                $values[$reader.GetString($field.Name)] = [Text.Encoding]::Unicode.GetString($reader.GetBlobBytes($constant.Value))
            }
        }
        if ($values.Id_Token -cne $guid -or $values.Name_Token -cne $Name) {
            throw 'Unexpected compiled identity'
        }
    } finally {
        if ($pe) { $pe.Dispose() }
        $stream.Dispose()
    }
}

Invoke-TestBuild 'original'
Assert-Generated 'PathfinderToken'
Invoke-TestBuild 'repeat'
Assert-Generated 'PathfinderToken'
$renamed = New-Registry
$renamed.objects[0].names += 'RenamedToken'
Set-Registry $renamed
Invoke-TestBuild 'renamed'
Assert-Generated 'RenamedToken'

$bad = New-Registry
$bad.objects += [pscustomobject]@{key='Other'; guid=$guid; names=@('Other'); retired=$false}
Set-Registry $bad
Invoke-TestBuild 'duplicate-guid' 'Duplicate GUID'
$bad.objects[1].key = 'token'
Set-Registry $bad
Invoke-TestBuild 'duplicate-key' 'Duplicate key'

$bad = New-Registry
$bad.objects[0].guid = '11111111111111111111111111111111'
Set-Registry $bad
Invoke-TestBuild 'changed-guid' 'Released identity changed'
$bad = New-Registry
$bad.objects = @()
Set-Registry $bad
Invoke-TestBuild 'missing-key' 'Released key missing'
$bad = New-Registry
$bad.objects[0].names = @('RenamedToken')
Set-Registry $bad
Invoke-TestBuild 'erased-history' 'Name history changed'

$retired = [pscustomobject]@{key='Removed'; guid='22222222222222222222222222222222'; names=@('Removed'); retired=$true}
$baseline = New-Registry
$baseline.objects += $retired
Set-Registry $baseline $releasedPath
Set-Registry $baseline
Invoke-TestBuild 'retired-ok'
if ((Get-Content "$test/obj/Release/net48/BlueprintIds.g.cs" -Raw).Contains('Id_Removed')) {
    throw 'Retired identifier generated'
}
$baseline.objects[1].retired = $false
Set-Registry $baseline
Invoke-TestBuild 'retired-reuse' 'Retired key reused'
$baseline.objects[1].retired = $true
$baseline.objects += [pscustomobject]@{key='NewObject'; guid=$retired.guid; names=@('NewObject'); retired=$false}
Set-Registry $baseline
Invoke-TestBuild 'retired-guid-reuse' 'Duplicate GUID'
$bad = New-Registry
$bad.owner = 'WrongOwner'
Set-Registry $bad
Invoke-TestBuild 'wrong-owner' 'Invalid registry header'

Set-Content -LiteralPath $releasedPath -Value $original
Set-Content -LiteralPath $currentPath -Value $original
Invoke-TestBuild 'recovered'
Assert-Generated 'PathfinderToken'
Write-Host "PASS registry builds and compatibility. Logs: $test"

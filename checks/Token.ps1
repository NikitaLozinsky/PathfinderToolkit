param(
    [ValidateSet('build','verify')] [string]$Action = 'build',
    [ValidatePattern('^[0-9a-f]{32}$')] [string]$Attempt
)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
if (!$Attempt) {
    if ($Action -eq 'verify') { throw 'Specify the build attempt ID' }
    $Attempt = [guid]::NewGuid().ToString('N')
}
$dir = Join-Path $root "artifacts/token/$Attempt"
$package = "$dir/package"
$manifest = "$dir/manifest.json"
$dll = "$package/PathfinderToken.dll"
$info = "$package/Info.json"

function Get-TokenManifest {
    if (@(Get-ChildItem -LiteralPath $package -Force).Count -ne 2) { throw "Unexpected package contents" }
    $metadata = Get-Content -LiteralPath $info -Raw | ConvertFrom-Json
    $name = [Reflection.AssemblyName]::GetAssemblyName($dll)
    if ($metadata.Id -cne 'PathfinderToken' -or $metadata.AssemblyName -cne 'PathfinderToken.dll' -or
        $metadata.EntryMethod -cne 'PathfinderToken.Entry.Load' -or $name.Name -cne $metadata.Id -or
        $name.Version.ToString(3) -cne $metadata.Version) { throw 'Info.json does not match the assembly' }

    # Читаем идентификатор модуля без загрузки игрового кода в PowerShell.
    $stream = [IO.File]::OpenRead($dll)
    try {
        $pe = [Reflection.PortableExecutable.PEReader]::new($stream)
        $reader = [Reflection.Metadata.PEReaderExtensions]::GetMetadataReader($pe)
        $mvid = $reader.GetGuid($reader.GetModuleDefinition().Mvid)
    } finally {
        if ($pe) { $pe.Dispose() }
        $stream.Dispose()
    }
    [ordered]@{
        attempt = $Attempt
        version = $metadata.Version
        mvid = $mvid.ToString()
        dllSha256 = (Get-FileHash -LiteralPath $dll).Hash
        infoSha256 = (Get-FileHash -LiteralPath $info).Hash
    }
}

if ($Action -eq 'build') {
    New-Item -ItemType Directory -Path $dir | Out-Null
    Write-Host "Attempt $Attempt — $dir"
    $stage = 'snapshot'
    try {
        New-Item -ItemType Directory "$dir/src" | Out-Null
        $reference=if (Test-Path "$root/docs/TOKEN.md") {"$root/docs/TOKEN.md"} else {"$root/README.md"}
        Copy-Item $reference "$dir/TOKEN.md"
        Copy-Item "$root/src/Token/*.cs","$root/src/Token/Token.csproj","$root/src/Token/Info.json","$root/src/Token/ValidateBlueprintIds.ps1","$root/src/Token/blueprint-ids*.json" "$dir/src"
        $stage = 'compile'
        dotnet build "$dir/src/Token.csproj" -c Release --nologo *> "$dir/build.log"
        if ($LASTEXITCODE) { throw (Get-Content "$dir/build.log" -Tail 20 | Out-String) }

        $stage = 'package'
        New-Item -ItemType Directory $package | Out-Null
        $bin = "$dir/src/bin/Release/net48"
        Copy-Item "$bin/PathfinderToken.dll","$bin/Info.json" $package
        Get-TokenManifest | ConvertTo-Json | Set-Content "$manifest.tmp"
        [IO.File]::Move("$manifest.tmp", $manifest)
    } catch {
        "$stage — $_" | Set-Content "$dir/error.txt"
        throw "$stage failed ($dir) — $_"
    }
} else {
    $saved = Get-Content -LiteralPath $manifest -Raw | ConvertFrom-Json
    $actual = Get-TokenManifest
    foreach ($field in $actual.Keys) {
        if ($saved.$field -isnot [string] -or $saved.$field -cne $actual[$field]) {
            throw "Invalid build manifest field: $field"
        }
    }
}
Get-Content -LiteralPath $manifest -Raw | ConvertFrom-Json

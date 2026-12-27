# Dot-source from PowerShell 7. Never replace the real Saved Games directory.
$saveRoot=Join-Path $HOME 'AppData/LocalLow/Owlcat Games/Pathfinder Wrath Of The Righteous/Saved Games'
$profileRoot=Join-Path $env:LOCALAPPDATA 'PathfinderToolkit/WotR'
$library=Join-Path (Split-Path $PSScriptRoot) 'artifacts/saves'

function Assert-LocalFolder([string]$Path) {
    if (![IO.Path]::IsPathFullyQualified($Path) -or $Path.StartsWith('\\')) {throw "Unknown path $Path"}
    for ($d=[IO.DirectoryInfo]::new($Path); $d; $d=$d.Parent) {
        if ($d.Exists -and ($d.Attributes -band [IO.FileAttributes]::ReparsePoint)) {throw "Linked path $d"}
    }
}
function Get-OriginalHashes {
    Assert-LocalFolder $saveRoot
    if (!(Test-Path -LiteralPath $saveRoot -PathType Container)) {throw 'Missing save root'}
    Get-ChildItem -LiteralPath $saveRoot -File -Force -Recurse | Sort-Object FullName |
        Get-FileHash -Algorithm SHA256 | Select-Object Path,Hash
}
function Get-CloudEvidence {
    $steamPath=Split-Path (Get-Process steam -ErrorAction Stop | Select-Object -First 1).Path
    $cache=@(Get-ChildItem "$steamPath/userdata/*/1184370/remotecache.vdf")
    if ($cache.Count -ne 1) {throw 'Ambiguous Steam account'}
    $vdf=Get-Content $cache[0].FullName -Raw
    if (!$vdf.Contains('/Saved Games/') -or $vdf -match 'PathfinderToolkit|PFKITRESULT|Manual_1_PFKIT') {throw 'Check Steam cloud scope'}
    [pscustomobject]@{Change=[regex]::Match($vdf,'"ChangeNumber"\s+"(\d+)"').Groups[1].Value
        Hash=(Get-FileHash $cache[0].FullName).Hash; Count=([regex]::Matches($vdf,'\.zks"')).Count}
}
function New-IsolatedProfile([string]$Key,[string]$SaveId,[string]$Journal) {
    if ($Key -cnotmatch '^[a-f0-9]{32}$' -or $SaveId -cnotmatch '^(empty|[A-F0-9]{64})$') {throw 'Invalid profile or save ID'}
    Assert-LocalFolder $profileRoot
    $folder=Join-Path $profileRoot $Key
    if (Test-Path -LiteralPath $folder) {throw 'Profile collision'}
    Get-CloudEvidence | ConvertTo-Json | Set-Content "$Journal/cloud-before.json"
    Get-OriginalHashes | Export-Csv "$Journal/originals.csv"
    New-Item -ItemType Directory $folder | Out-Null
    if ($SaveId -ne 'empty') {
        Assert-LocalFolder $library
        $file=Join-Path $library "$SaveId.zks"
        $target=Join-Path $folder 'Manual_1_PFKIT.zks'
        if ((Get-Item -LiteralPath $file).LinkType) {throw 'Linked input'}
        [IO.File]::Copy($file,$target,$false)
        if ((Get-FileHash -LiteralPath $target).Hash -cne $SaveId) {throw 'Input hash changed'}
    }
}
function Test-IsolatedProfile([string]$Journal) {
    $diff=Compare-Object (Import-Csv "$Journal/originals.csv") (Get-OriginalHashes) -Property Path,Hash
    if ($diff) { $diff | Export-Csv "$Journal/changed.csv"; throw 'User saves changed. See changed.csv' }
    $before=Get-Content "$Journal/cloud-before.json" -Raw|ConvertFrom-Json
    $after=Get-CloudEvidence
    $after|ConvertTo-Json|Set-Content "$Journal/cloud-after.json"
    if ($before.Hash -ne $after.Hash -or !$before.Change -or $before.Change -ne $after.Change -or $before.Count -ne $after.Count) {throw 'Steam cloud manifest changed'}
    "Originals unchanged. Cloud change $($after.Change), slots $($after.Count)"
}

function Read-SlotJson($Zip,[string]$Entry,[int]$Limit) {
    $item=$Zip.GetEntry($Entry)
    if (!$item -or $item.Length -gt $Limit -or $item.Length -eq 0) {throw "Missing or oversized $Entry"}
    $reader=[IO.StreamReader]::new($item.Open())
    try { $reader.ReadToEnd() | ConvertFrom-Json -AsHashtable -Depth 512 -ErrorAction Stop }
    finally {$reader.Dispose()}
}
function Assert-TokenDependency([string]$Path) {
    $zip=[IO.Compression.ZipFile]::OpenRead($Path)
    try {
        $item=$zip.GetEntry('party.json')
        if (!$item -or $item.Length -gt 134217728) {throw 'Missing or oversized party.json'}
        $reader=[IO.StreamReader]::new($item.Open())
        try {
            if ($reader.ReadToEnd() -match '"m_Blueprint"\s*:\s*"94c78aad3d124516bd300efd60b86fb2"') {
                throw 'save_requires_PathfinderToken: use -TokenAttempt with a verified build or choose a copy without the token'
            }
        } finally {$reader.Dispose()}
    } finally {$zip.Dispose()}
}

function Get-SlotInfo([string]$Path,[string[]]$AvailableDlc,[switch]$WithPlayer) {
    $entry=[ordered]@{schema=1;file=[IO.Path]::GetFileName($Path);status='invalid';dependencies='unknown'}
    try {
        if ((Get-Item -LiteralPath $Path).LinkType) {throw 'Link'}
        $entry.id=(Get-FileHash -LiteralPath $Path -ErrorAction Stop).Hash
        $zip=[IO.Compression.ZipFile]::OpenRead($Path)
        try {
            $h=Read-SlotJson $zip header.json 2097152
            if (!$h.GameId -or !$h.Area -or !$zip.GetEntry('player.json') -or !$zip.GetEntry('party.json')) {throw 'Incomplete WotR save'}
            foreach ($k in 'Name','PlayerCharacterName','GameId','Type','Area','Campaign','SystemSaveTime','GameSaveTime','CompatibilityVersion','m_DlcRewards') {
                $entry[$k]=$h[$k]
            }
            if ($WithPlayer) {
                $player=Read-SlotJson $zip player.json 134217728
                $entry.party=@($player.PartyCharacters)
                $entry.heroId=$player.m_MainCharacter
                $entry.money=$player.Money
                if (!$entry.party.Count -or $null -eq $entry.money) {throw 'Incomplete player state'}
            }
            if ($PSBoundParameters.ContainsKey('AvailableDlc') -and $h.Contains('m_DlcRewards')) {
                $entry.missing=@($h.m_DlcRewards | Where-Object {$_ -and $_ -notin $AvailableDlc})
                $entry.dependencies=if ($entry.missing.Count) {'missing'} else {'matched'}
            }
            $entry.status='indexed'
        } finally {$zip.Dispose()}
    } catch {$entry.error=$_.Exception.Message}
    [pscustomobject]$entry
}
function Get-SaveIndex([string]$Directory=$saveRoot) {
    Assert-LocalFolder $Directory
    $rows=@(Get-ChildItem -LiteralPath $Directory -File -Filter '*.zks' | Sort-Object Name | ForEach-Object {Get-SlotInfo $_.FullName})
    foreach ($row in $rows) {
        $duplicates=@($rows | Where-Object {$row.Name -and $_.Name -eq $row.Name -and $_.file -ne $row.file})
        $row | Add-Member -NotePropertyName duplicateName -NotePropertyValue ($duplicates.Count -gt 0) -PassThru
    }
}
function Import-TestCopy([string]$Path,[string]$ExpectedId) {
    Assert-LocalFolder $library
    New-Item -ItemType Directory -Force $library | Out-Null
    $temp=Join-Path $library "$([guid]::NewGuid()).partial"
    [IO.File]::Copy($Path,$temp,$false)
    $info=Get-SlotInfo $temp -WithPlayer
    if ($info.status -ne 'indexed' -or $info.Type -ne 'Manual' -or $info.CompatibilityVersion -ne 2 -or
        ($ExpectedId -and $info.id -ne $ExpectedId)) {throw "Rejected copy: $($info.error) $temp"}
    $final=Join-Path $library "$($info.id).zks"
    if (Test-Path $final) {
        if ((Get-FileHash -LiteralPath $final).Hash -ne $info.id) {throw 'Library conflict'}
        Remove-Item -LiteralPath $temp
    } else {[IO.File]::Move($temp,$final)}
    $info.file=[IO.Path]::GetFileName($final)
    $info
}

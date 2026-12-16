# Uses Saves.ps1 for archive limits, directory guards and the WotR baseline.
$kmRoot=Join-Path $HOME 'AppData/LocalLow/Owlcat Games/Pathfinder Kingmaker'
$kmProfiles=Join-Path $env:LOCALAPPDATA 'PathfinderToolkit/Kingmaker'
$kmLibrary=Join-Path (Split-Path $PSScriptRoot) 'artifacts/kingmaker/saves'
$kmGoal='319ba8947403b03429e749f07aeb0af4'
$kmSidecars=if ($env:KM_PATH) {Join-Path $env:KM_PATH 'Mods/BagOfTricks/Saves'}

function Read-KmSlot([string]$Path) {
    Assert-LocalFolder (Split-Path $Path)
    if ((Get-Item -LiteralPath $Path).LinkType) {throw 'Linked slot'}
    $zip=[IO.Compression.ZipFile]::OpenRead($Path)
    try {
        $h=Read-SlotJson $zip header.json 2097152
        if ($h.CompatibilityVersion -ne 1 -or $h.CampaignDLC -cne 'None' -or $h.Type -cne 'Manual' -or
            !$h.GameId -or $h.Area -cne '0a89ba823d7eab045949d98cf22dcd2c' -or !$zip.GetEntry('party.json')) {throw 'wrong_game_or_campaign'}
        $player=Read-SlotJson $zip player.json 134217728
        if ($player.StartPreset -cne 'd673702583d8ca14db0cd2f30363b7d3') {throw 'wrong_preset'}
        $quest=@($player.m_QuestBook.PersistentQuests | Where-Object Blueprint -eq '6c33517bb4678d146b4811a14b09b05e')
        $goal=@($quest.PersistentObjectives | Where-Object Blueprint -eq $kmGoal)
        if ($quest.Count -ne 1 -or $goal.Count -ne 1 -or $goal[0].m_State -notin 'Started','Completed') {throw 'wrong_objective'}
        [pscustomobject]@{id=(Get-FileHash -LiteralPath $Path).Hash;gameId=$h.GameId;area=$h.Area;money=$player.Money
            quest=$quest[0].m_State;objective=$goal[0].m_State;hero=$player.m_MainCharacter.m_UniqueId;party=@($player.PartyCharacters.m_UniqueId)}
    } finally {$zip.Dispose()}
}

function Import-KmSlot([string]$Path) {
    $slot=Read-KmSlot $Path
    Assert-LocalFolder $kmLibrary
    New-Item -ItemType Directory $kmLibrary -Force|Out-Null
    $target="$kmLibrary/$($slot.id).zks"
    if (!(Test-Path -LiteralPath $target)) {[IO.File]::Copy($Path,$target)}
    if ((Get-Item $target).LinkType -or (Get-FileHash $target).Hash -cne $slot.id) {throw 'Library conflict'}
    $slot
}

function Get-KmBaseline {
    Get-OriginalHashes
    Assert-LocalFolder "$kmRoot/Saved Games"
    $steam=Split-Path (Get-Process steam|Select-Object -First 1).Path
    $cloud=@(Get-ChildItem "$steam/userdata/*/640820/remotecache.vdf")
    if (!$cloud.Count) {throw 'Missing Kingmaker Steam manifest'}
    $files=@(Get-ChildItem "$kmRoot/Saved Games" -File -Force -Recurse)
    $files+=Get-Item "$kmRoot/steam-saves-release.json"
    $files+=$cloud
    foreach ($cache in $cloud) {
        $files+=@(Get-ChildItem "$($cache.DirectoryName)/remote" -File -Recurse -ErrorAction SilentlyContinue)
    }
    $files|Sort-Object FullName|Get-FileHash|Select-Object Path,Hash
}

function New-KmProfile($Key,$Id,$Journal) {
    if ($Id -cnotmatch '^(empty|[A-F0-9]{64})$') {throw 'Expected empty or Kingmaker SHA256'}
    Assert-LocalFolder $kmSidecars
    if (Test-Path "$kmSidecars/Manual_*_PFKIT*.xml") {throw 'Existing Bag of Tricks toolkit slot. Check the previous run.'}
    $dir=Join-Path $kmProfiles $Key
    Assert-LocalFolder $dir
    if ($Id -ne 'empty') {
        $src="$kmLibrary/$Id.zks"
        if ((Read-KmSlot $src).id -cne $Id) {throw 'Input mismatch'}
    }
    Get-KmBaseline | Export-Csv "$Journal/originals.csv"
    New-Item -ItemType Directory $dir | Out-Null
    if ($Id -ne 'empty') {
        [IO.File]::Copy($src,"$dir/Manual_1_PFKIT.zks")
        if ((Get-FileHash "$dir/Manual_1_PFKIT.zks").Hash -cne $Id) {throw 'Copy mismatch'}
    }
}

function Move-KmSidecar($Journal) {
    if (!(Test-Path "$Journal/events.jsonl")) {return}
    $saved=Get-Content "$Journal/events.jsonl" | ConvertFrom-Json | Where-Object state -eq saved | Select-Object -Last 1
    if (!$saved.output -or $saved.output -cnotmatch '^Manual_\d+_PFKITRESULT\.zks$') {return}
    $path=Join-Path $kmSidecars ([IO.Path]::ChangeExtension($saved.output,'xml'))
    if (!(Test-Path -LiteralPath $path)) {return}
    Assert-LocalFolder $kmSidecars
    $item=Get-Item -LiteralPath $path
    $new=Import-Csv "$Journal/delta.csv" | Where-Object Path -eq $item.FullName
    if ($item.LinkType -or $item.PSIsContainer -or @($new).Count -ne 1 -or
        $new.SideIndicator -ne '=>' -or (Get-FileHash $path).Hash -ne $new.Hash) {throw "Preserved conflict $path"}
    Move-Item -LiteralPath $path -Destination $Journal
}

function Test-KmProfile($Run,$Journal) {
    $diff=Compare-Object (Import-Csv "$Journal/originals.csv") (Get-KmBaseline) -Property Path,Hash
    if ($diff) {$diff|Export-Csv "$Journal/changed.csv";throw "Saves or cloud changed. Inspect $Journal"}
    $dir=Join-Path $kmProfiles $Run.key
    if ($Run.saveId -ne 'empty' -and (Test-Path -LiteralPath $dir) -and
        (Get-FileHash "$dir/Manual_1_PFKIT.zks").Hash -cne $Run.saveId) {throw 'Input changed'}
    foreach ($path in $dir,"$dir-areas") {
        if (!(Test-Path -LiteralPath $path)) {continue}
        Assert-LocalFolder $path
        if (Get-ChildItem -LiteralPath $path -Force -Recurse -Attributes ReparsePoint) {throw 'Linked profile content'}
        Move-Item -LiteralPath $path -Destination $Journal
    }
    'Both games and Kingmaker Steam files unchanged. Profile archived.'
}

# Steam restarts WotR from the original installation. Redirect UMM's supported ModsDirectory for one launch.
# The journal and the pre-launch copies belong to Bridge.ps1. No player mods are moved or disabled individually.
function Set-CleanPlayerDirectory {
    $config=Join-Path (Split-Path $paramsPath) 'Config.xml'
    Assert-LocalFolder (Split-Path $paramsPath)
    foreach ($path in $config,$paramsPath) {
        if ((Get-Item -LiteralPath $path).Attributes -band [IO.FileAttributes]::ReparsePoint) {throw "Unexpected link $path"}
    }
    if ((Get-FileHash "$folder/Params.before.xml").Hash -cne (Get-FileHash $paramsPath).Hash) {
        throw 'Concurrent change in UMM settings'
    }
    Copy-Item -LiteralPath $config -Destination "$folder/Config.before.xml"
    $xml=[IO.File]::ReadAllText("$folder/Config.before.xml")
    if (([xml]$xml).Config.ModsDirectory -cne 'Mods' -or !$xml.Contains('<ModsDirectory>Mods</ModsDirectory>')) {
        throw 'Expected UMM with the original Mods directory'
    }
    $tmp="$config.$key.tmp"
    $trial=$xml.Replace('<ModsDirectory>Mods</ModsDirectory>',"<ModsDirectory>$(Split-Path $mods -Leaf)</ModsDirectory>")
    [IO.File]::WriteAllText($tmp,$trial)
    $run.ummBefore=(Get-FileHash "$folder/Config.before.xml").Hash
    $run.ummTrial=(Get-FileHash $tmp).Hash
    Save-Session
    if ((Get-FileHash $config).Hash -cne $run.ummBefore) {throw 'Concurrent change in UMM directory'}
    [IO.File]::Replace($tmp,$config,"$folder/Config.backup.xml")
}

function Restore-PlayerFile([string]$Path,[string]$Name,[string]$Expected) {
    $before="$folder/$Name.before.xml"
    $tmp="$Path.$($run.key).restore"
    Copy-Item -LiteralPath $before -Destination $tmp
    if ((Get-FileHash $Path).Hash -cne $Expected) {throw "Concurrent UMM change, preserved both versions at $folder"}
    [IO.File]::Replace($tmp,$Path,"$folder/$Name.clean.xml")
    if ((Get-FileHash $Path).Hash -cne (Get-FileHash $before).Hash) {throw "$Name restore failed"}
}

function Restore-CleanPlayerDirectory {
    if (!$run.ummTrial) {return}
    $config=Join-Path (Split-Path $paramsPath) 'Config.xml'
    if ((Get-FileHash "$folder/Config.before.xml").Hash -cne $run.ummBefore) {throw 'Changed UMM backup'}
    $current=(Get-FileHash $config).Hash
    if ($current -ceq $run.ummTrial) {Restore-PlayerFile $config Config $current}
    elseif ($current -cne $run.ummBefore) {throw "UMM configuration conflict. Check $folder"}
    # UMM rewrites ModParams from the scanned directories. Restore only a list exclusive to this run.
    $hash=(Get-FileHash $paramsPath).Hash
    if ($hash -ceq (Get-FileHash "$folder/Params.before.xml").Hash) {return}
    $before=[xml](Get-Content "$folder/Params.before.xml" -Raw)
    $after=[xml](Get-Content $paramsPath -Raw)
    $loaded=@($after.SelectNodes('/Param/ModParams/Mod') | ForEach-Object Id)
    $expected=@($run.companionIds)
    if ($run.ownsBridge) {$expected+='PathfinderBridge'}
    if (!$loaded.Count -or (Compare-Object $expected $loaded)) {throw "Unexpected UMM mod list. Check $folder"}
    foreach ($doc in $before,$after) {
        foreach ($node in $doc.SelectNodes('/Param/ModParams|/Param/LastUpdateCheck')) {
            $null=$node.ParentNode.RemoveChild($node)
        }
    }
    if ($before.OuterXml -cne $after.OuterXml) {throw "Other UMM settings changed. Check $folder"}
    Restore-PlayerFile $paramsPath Params $hash
}

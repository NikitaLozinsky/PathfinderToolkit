$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$done = $total = 0
$ids = @{}
foreach ($stage in Get-ChildItem "$root/stages/*.md" | Sort-Object Name) {
    $items = @(Select-String -LiteralPath $stage.FullName -Pattern '^- \[([ x])\] (\d{2}\.\d+\.\d+) ')
    if (!$items.Count) { throw "Empty stage $stage" }
    foreach ($item in $items) {
        $key = $item.Matches[0].Groups[2].Value
        if ($ids.ContainsKey($key) -or !$key.StartsWith($stage.Name.Substring(0,2)+'.')) { throw "Invalid ID $key" }
        $ids[$key] = $true
    }
    $count = @($items | Where-Object Line -Match '^- \[x\]').Count
    $done += $count
    $total += $items.Count
    "{0,-25} {1}/{2}" -f $stage.BaseName,$count,$items.Count
}
foreach ($file in Get-ChildItem "$root/*.md","$root/docs/*.md","$root/stages/*.md") {
    foreach ($link in [regex]::Matches((Get-Content $file -Raw),'\]\(([^)]+)\)')) {
        $target = $link.Groups[1].Value
        if ($target -notmatch '^https?://' -and !(Test-Path -LiteralPath (Join-Path $file.DirectoryName $target))) { throw "Broken link $target in $file" }
    }
}
"Выполнено шагов — $done из $total. Ссылки проверены."

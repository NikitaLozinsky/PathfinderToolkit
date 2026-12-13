param([switch]$Refresh)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$cards = [ordered]@{}
$stages = Get-ChildItem "$root/stages/*.md" | Sort-Object Name
$index = @('[Главная](../README.md) · [Карта](../ROADMAP.md) · [Как добавить карточку](../docs/CARDS.md)', '',
    '# Задачи Pathfinder Toolkit', '',
    'В последнем столбце указаны только прямые зависимости. Полный список доступных задач выводит ./checks/Progress.ps1. Статус меняется в чекбоксе соответствующего этапа.')
foreach ($stage in $stages) {
    $heading = (Select-String '^# ' -LiteralPath $stage.FullName).Line.Substring(2)
    $index += '', "## [$heading](../stages/$($stage.Name))", '', '| ID | Карточка | Требуется |', '|---|---|---|'
    $items = @(Select-String -LiteralPath $stage.FullName -Pattern '^- \[')
    if (!$items.Count) { throw "Empty stage $stage" }
    $count = 0
    foreach ($item in $items) {
        if ($item.Line -cnotmatch '^- \[([ x])\] (\d{2}\.\d+\.\d+) \[(.+?)\]\(\.\./tasks/\2\.md\)') { throw "Invalid row $item" }
        $done, $id, $name = ($Matches[1] -eq 'x'), $Matches[2], $Matches[3]
        if ($cards.Contains($id) -or !$id.StartsWith($stage.Name.Substring(0,2)+'.')) { throw "Invalid ID $id" }
        $path = "$root/tasks/$id.md"
        $body = Get-Content -LiteralPath $path -Raw
        if (!$body.Contains("# $id · $name") -or !$body.Contains("../stages/$($stage.Name)")) { throw "Wrong title or stage $id" }
        $line = [regex]::Match($body,'(?m)^\*\*Зависимости\*\* — (.+)$').Groups[1].Value.Trim()
        $refs = @([regex]::Matches($line,'\[(\d{2}\.\d+\.\d+)\]\(\1\.md\)') | ForEach-Object { $_.Groups[1].Value })
        $expected = if ($refs.Count) { ($refs | Sort-Object -Unique | ForEach-Object { "[$_]($_.md)" }) -join ', ' } else { 'Нет' }
        if ($line -ne $expected) { throw "Invalid or unsorted dependencies $id" }
        $cards[$id] = [pscustomobject]@{ Done=$done; Needs=$refs; Name=$name; Path=$path; Body=$body }
        $index += "| [$id]($id.md) | [$name]($id.md) | $line |"
        if ($done) { $count++ }
    }
    "{0,-25} {1}/{2}" -f $stage.BaseName,$count,$items.Count
}
foreach ($file in Get-ChildItem "$root/tasks/*.md" -Exclude README.md) {
    if (!$cards.Contains($file.BaseName)) { throw "Orphan $file" }
}
$visited = @{}
function Test-CardChain([string]$Key, [string[]]$Trail) {
    if (!$cards.Contains($Key)) { throw "Unknown dependency $Key" }
    if ($Key -in $Trail) { throw "Cycle $($Trail -join ' -> ') -> $Key" }
    if ($visited[$Key]) { return }
    foreach ($req in $cards[$Key].Needs) {
        Test-CardChain $req (@($Trail) + $Key)
        if ($cards[$Key].Done -and !$cards[$req].Done) { throw "Closed $Key before $req" }
    }
    $visited[$Key] = $true
}
foreach ($id in $cards.Keys) { Test-CardChain $id @() }
function Sync-CardText($Path, $Text) {
    if ((Test-Path $Path) -and ((Get-Content $Path -Raw).TrimEnd().Replace("`r`n","`n") -ceq $Text.TrimEnd().Replace("`r`n","`n"))) { return }
    if (!$Refresh) { throw "Outdated $Path. Run ./checks/Progress.ps1 -Refresh" }
    Set-Content -LiteralPath $Path -Value $Text.TrimEnd() -Encoding utf8
}
foreach ($id in $cards.Keys) {
    $outgoing = @($cards.Keys | Where-Object { $id -in $cards[$_].Needs } | ForEach-Object { "[$_]($_.md)" })
    $next = if ($outgoing.Count) { $outgoing -join ', ' } else { 'Нет' }
    $card = $cards[$id]
    $pattern = '(?m)^\*\*Следующие карточки\*\* — [^\r\n]*'
    if ($card.Body -notmatch $pattern) { throw "Missing reverse links field $id" }
    Sync-CardText $card.Path ($card.Body -replace $pattern,"**Следующие карточки** — $next")
}
Sync-CardText "$root/tasks/README.md" ($index -join "`n")
foreach ($file in Get-ChildItem "$root/*.md","$root/docs/*.md","$root/stages/*.md","$root/tasks/*.md") {
    foreach ($link in [regex]::Matches((Get-Content $file -Raw),'\]\(([^)]+)\)')) {
        $target = $link.Groups[1].Value
        if ($target -notmatch '^https?://' -and !(Test-Path -LiteralPath (Join-Path $file.DirectoryName $target))) { throw "Broken link $target in $file" }
    }
}
"Выполнено шагов — $(@($cards.Values | Where-Object Done).Count) из $($cards.Count). Ссылки и зависимости проверены."
"Открытые задачи с выполненными зависимостями"
foreach ($id in $cards.Keys) {
    if (!$cards[$id].Done -and !($cards[$id].Needs | Where-Object { !$cards[$_].Done })) { "$id $($cards[$id].Name)" }
}

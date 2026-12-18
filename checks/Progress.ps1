param([switch]$Refresh)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$cards = [ordered]@{}
$stages = Get-ChildItem "$root/stages/*.md" | Sort-Object Name
$labels = [ordered]@{
    'Выполнена' = '✅'
    'Выполняется' = '🔵'
    'На проверке' = '🟣'
    'Есть проблемы' = '🔴'
    'Можно начинать' = '🟢'
    'Ждёт зависимостей' = '⏳'
}
$statusPattern = '(?m)^\*\*Статус\*\* — ([^\r\n]*)'
foreach ($stage in $stages) {
    $items = @(Select-String -LiteralPath $stage.FullName -Pattern '^- \[')
    if (!$items.Count) { throw "Empty stage $stage" }
    $count = 0
    foreach ($item in $items) {
        if ($item.Line -cnotmatch '^- \[([ x])\] (\d{2}\.\d+\.\d+) \[(.+?)\]\(\.\./tasks/\2\.md\)') { throw "Invalid row $item" }
        $id, $name = $Matches[2], $Matches[3]
        if ($cards.Contains($id) -or !$id.StartsWith($stage.Name.Substring(0,2)+'.')) { throw "Invalid ID $id" }
        $path = "$root/tasks/$id.md"
        $body = Get-Content -LiteralPath $path -Raw
        if (!$body.Contains("# $id · $name") -or !$body.Contains("../stages/$($stage.Name)")) { throw "Wrong title or stage $id" }
        $line = [regex]::Match($body,'(?m)^\*\*Зависимости\*\* — (.+)$').Groups[1].Value.Trim()
        $refs = @([regex]::Matches($line,'\[(\d{2}\.\d+\.\d+)\]\(\1\.md\)') | ForEach-Object { $_.Groups[1].Value })
        $expected = if ($refs.Count) { ($refs | Sort-Object -Unique | ForEach-Object { "[$_]($_.md)" }) -join ', ' } else { 'Нет' }
        if ($line -ne $expected) { throw "Invalid or unsorted dependencies $id" }
        $fields = [regex]::Matches($body,$statusPattern)
        $status = $fields[0].Groups[1].Value
        if ($fields.Count -ne 1 -or $status -cnotin $labels.Keys) { throw "Missing, duplicate or invalid status $id" }
        $done = $status -eq 'Выполнена'
        $hint = ''
        if (!$done) {
            $model = [regex]::Matches($body,'(?m)^\*\*Рекомендуемая модель\*\* — ([a-z0-9.-]+)\r?$')
            $effort = [regex]::Matches($body,'(?m)^\*\*Уровень рассуждения\*\* — ([a-z]+)\r?$')
            if ($model.Count -ne 1 -or $effort.Count -ne 1) { throw "Missing or duplicate model or effort $id" }
            $hint = "<br>$($model[0].Groups[1].Value) · $($effort[0].Groups[1].Value)"
        }
        $cards[$id] = [pscustomobject]@{ Status=$status; Dependencies=$line; Done=$done; Needs=$refs; Name=$name; Path=$path; Body=$body; Hint=$hint }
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
    $card = $cards[$id]
    $waiting = @($card.Needs | Where-Object { !$cards[$_].Done })
    if ($card.Status -in 'Можно начинать','Ждёт зависимостей') {
        $card.Status = if ($waiting.Count) { 'Ждёт зависимостей' } else { 'Можно начинать' }
    }
    $outgoing = @($cards.Keys | Where-Object { $id -in $cards[$_].Needs } | ForEach-Object { "[$_]($_.md)" })
    $next = if ($outgoing.Count) { $outgoing -join ', ' } else { 'Нет' }
    $card = $cards[$id]
    $pattern = '(?m)^\*\*Следующие карточки\*\* — [^\r\n]*'
    if ($card.Body -notmatch $pattern) { throw "Missing reverse links field $id" }
    $body = $card.Body -replace $statusPattern,"**Статус** — $($card.Status)"
    Sync-CardText $card.Path ($body -replace $pattern,"**Следующие карточки** — $next")
}
$index = @('[Главная](../README.md) · [Дорожная карта](../ROADMAP.md) · [Правила и статусы](../docs/CARDS.md)', '',
    '# Статусы задач Pathfinder Toolkit', '',
    "**Всего задач — $($cards.Count)** · [Журнал проверок](../docs/LOG.md)", '',
    '| Статус | Задач |', '|---|---:|')
foreach ($label in $labels.Keys) {
    $n = @($cards.Values | Where-Object Status -eq $label).Count
    $index += "| $($labels[$label]) $label | $n |"
}
$index += '', 'Откройте задачу по названию. В последнем столбце перечислены прямые зависимости. Статус меняется в самой карточке.'
foreach ($stage in $stages) {
    $heading = (Select-String '^# ' -LiteralPath $stage.FullName).Line.Substring(2)
    $ids = @($cards.Keys | Where-Object { $_.StartsWith($stage.Name.Substring(0,2)+'.') })
    $closed = @($ids | Where-Object { $cards[$_].Done }).Count
    $index += '', "## [$heading](../stages/$($stage.Name)) · $closed из $($ids.Count)", '',
        '| ID | Задача | Статус | Зависит от |', '|---|---|---|---|'
    $stageText = Get-Content $stage.FullName -Raw
    foreach ($id in $ids) {
        $card = $cards[$id]
        $index += "| $id | [$($card.Name)]($id.md)$($card.Hint) | $($labels[$card.Status]) $($card.Status) | $($card.Dependencies) |"
        $mark = if ($card.Done) { 'x' } else { ' ' }
        $stageText = $stageText -replace ('(?m)^- \[[ x]\] ' + [regex]::Escape($id) + ' '),"- [$mark] $id "
    }
    Sync-CardText $stage.FullName $stageText
}
Sync-CardText "$root/tasks/README.md" ($index -join "`n")
foreach ($file in Get-ChildItem "$root/*.md","$root/docs/*.md","$root/stages/*.md","$root/tasks/*.md") {
    foreach ($link in [regex]::Matches((Get-Content $file -Raw),'\]\(([^)]+)\)')) {
        $target = $link.Groups[1].Value
        if ($target -notmatch '^(https?://|#)' -and !(Test-Path -LiteralPath (Join-Path $file.DirectoryName $target))) { throw "Broken link $target in $file" }
    }
}
"Выполнено шагов — $(@($cards.Values | Where-Object Done).Count) из $($cards.Count). Ссылки и зависимости проверены."
"Можно начинать"
foreach ($id in $cards.Keys) {
    if ($cards[$id].Status -eq 'Можно начинать') { "$id $($cards[$id].Name)" }
}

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
$categories = @('Ядро Toolkit','Прототип спутника','Необязательные')
$statusPattern = '(?m)^\*\*Статус\*\* — ([^\r\n]*)'
foreach ($stage in $stages) {
    $topic = (Select-String '^# ' -LiteralPath $stage.FullName).Line -replace '^# [0-9]+[.] ', ''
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
        $category = [regex]::Matches($body,'(?m)^\*\*Категория\*\* — ([^\r\n]*)')
        $group = if ($category.Count) { $category[0].Groups[1].Value } else { '' }
        if ((!$done -or $category.Count) -and ($category.Count -ne 1 -or $group -cnotin $categories)) { throw "Invalid category $id" }
        $benefit = [regex]::Matches($body,'(?m)^\*\*Польза\*\* — ([SABCD]) · ([^|\r\n]+)\r?$')
        $tier = '—'
        $reason = ''
        if ($group -eq 'Необязательные') {
            if ($benefit.Count -ne 1) { throw "Missing or invalid benefit $id" }
            $tier = $benefit[0].Groups[1].Value
            $reason = $benefit[0].Groups[2].Value
        }
        $hint = ''
        if (!$done) {
            $model = [regex]::Matches($body,'(?m)^\*\*Рекомендуемая модель\*\* — ([a-z0-9.-]+(?: / [a-z0-9.-]+)?)\r?$')
            $effort = [regex]::Matches($body,'(?m)^\*\*Уровень рассуждения\*\* — ([a-z]+(?: / [a-z]+)?)\r?$')
            if ($model.Count -ne 1 -or $effort.Count -ne 1) { throw "Missing or duplicate model or effort $id" }
            $models = $model[0].Groups[1].Value -split ' / '
            $efforts = $effort[0].Groups[1].Value -split ' / '
            if ($models.Count -ne $efforts.Count) { throw "Model and effort count mismatch $id" }
            $pairs = for ($i = 0; $i -lt $models.Count; $i++) { "$($models[$i]) · $($efforts[$i])" }
            $hint = "<br>$($pairs -join ' / ')"
        }
        $cards[$id] = [pscustomobject]@{ Category=$group; Topic=$(if ($group -in $categories[0..1]) { $group } else { $topic }); Tier=$tier; Reason=$reason; Status=$status; Dependencies=$line; Done=$done; Needs=$refs; Name=$name; Path=$path; Body=$body; Hint=$hint }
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
        if (!$cards[$req].Done -and $categories.IndexOf($cards[$req].Category) -gt $categories.IndexOf($cards[$Key].Category)) {
            throw "Dependency outside scope $Key -> $req"
        }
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
$index = @('[Главная](../README.md) · [Дорожная карта](../ROADMAP.md) · [Правила и статусы](../docs/CARDS.md) · [Граф](graph/DEPENDENCIES.md)', '',
    '# Статусы задач Pathfinder Toolkit', '',
    "**Всего задач — $($cards.Count)** · [Журнал проверок](../docs/LOG.md)", '',
    '| Статус | Задач |', '|---|---:|')
foreach ($label in $labels.Keys) {
    $n = @($cards.Values | Where-Object Status -eq $label).Count
    $index += "| $($labels[$label]) $label | $n |"
}
$index += '', '## Открытые задачи по категориям', '', 'Ядро и прототип спутника проверяются отдельно. Необязательные задачи брать только для конкретной потребности мода.', ''
foreach ($group in $categories[0..1]) {
    $open = @($cards.Keys | Where-Object { !$cards[$_].Done -and $cards[$_].Category -eq $group })
    if (!$open.Count) {
        $total = @($cards.Values | Where-Object Category -eq $group).Count
        $index += "### $group · ✅ $total/$total", ''
        continue
    }
    $index += "### $group · $($open.Count)", '', '| Группа | Карточка | Статус |', '|---|---|---|'
    foreach ($id in $open) {
        $card = $cards[$id]
        $index += "| $($card.Topic) | [$id · $($card.Name)]($id.md) | $($labels[$card.Status]) $($card.Status) |"
    }
    $index += ''
}
$tiers = [ordered]@{S='Максимальная отдача'; A='Высокая польза'; B='Под конкретную задачу'; C='Когда вырастет объём работы'; D='При изменении планов'}
$optional = @($cards.Keys | Where-Object { !$cards[$_].Done -and $cards[$_].Category -eq 'Необязательные' })
$index += "## Необязательные · тир-лист пользы · $($optional.Count)", '',
    'Оценка для одного спутника WotR и собственных моделей. Выше стоят задачи, которые экономят повторные запуски, защищают сохранения или открывают работу над контентом при небольшом числе предпосылок. Внутри тира порядок по ID. 🟢 можно начать сейчас, ⏳ нужны зависимости.', ''
foreach ($tier in $tiers.Keys) {
    $ranked = @($optional | Where-Object { $cards[$_].Tier -eq $tier })
    if (!$ranked.Count) { continue }
    $index += "### $tier · $($tiers[$tier]) · $($ranked.Count)", '', '| Статус | Группа | Карточка | Что даст |', '|---|---|---|---|'
    foreach ($id in $ranked) {
        $card = $cards[$id]
        $index += "| $($labels[$card.Status]) | $($card.Topic) | [$id · $($card.Name)]($id.md) | $($card.Reason) |"
    }
    $index += ''
}
$index += '## Все этапы', '', 'Доступность отражает только зависимости. Порядок работы задаёт дорожная карта.'
foreach ($stage in $stages) {
    $heading = (Select-String '^# ' -LiteralPath $stage.FullName).Line.Substring(2)
    $ids = @($cards.Keys | Where-Object { $_.StartsWith($stage.Name.Substring(0,2)+'.') })
    $closed = @($ids | Where-Object { $cards[$_].Done }).Count
    $index += '', "## [$heading](../stages/$($stage.Name)) · $closed из $($ids.Count)", '',
        '| ID | Задача | Группа | Тир | Статус | Зависит от |', '|---|---|---|---|---|---|'
    $stageText = Get-Content $stage.FullName -Raw
    foreach ($id in $ids) {
        $card = $cards[$id]
        $depLinks = if ($card.Needs.Count) {
            ($card.Needs | Sort-Object -Unique | ForEach-Object { "$($labels[$cards[$_].Status]) [$_]($_.md)" }) -join ', '
        } else { 'Нет' }
        $index += "| $id | [$($card.Name)]($id.md)$($card.Hint) | $($card.Topic) | $($card.Tier) | $($labels[$card.Status]) $($card.Status) | $depLinks |"
        $mark = if ($card.Done) { 'x' } else { ' ' }
        $stageText = $stageText -replace ('(?m)^- \[[ x]\] ' + [regex]::Escape($id) + ' '),"- [$mark] $id "
    }
    Sync-CardText $stage.FullName $stageText
}
Sync-CardText "$root/tasks/README.md" ($index -join "`n")

$graphDir = "$root/tasks/graph"
if ($Refresh) { New-Item -ItemType Directory -Force -Path $graphDir | Out-Null }
$graphNodes = foreach ($id in $cards.Keys) {
    $c = $cards[$id]
    [ordered]@{
        id = $id
        name = $c.Name
        status = $c.Status
        category = $c.Category
        tier = $c.Tier
    }
}
$graphEdges = foreach ($id in $cards.Keys) {
    foreach ($dep in $cards[$id].Needs) {
        [ordered]@{
            source = $id
            target = $dep
            relation = 'depends_on'
        }
    }
}
$graphJson = ([ordered]@{
    nodes = @($graphNodes)
    edges = @($graphEdges)
} | ConvertTo-Json -Depth 4).Replace("`r`n", "`n")
Sync-CardText "$graphDir/graph.json" $graphJson

$depLines = @('[Реестр](../README.md)', '', '# Зависимости', '', 'Стрелка ведёт от задачи к её предпосылке.', '')
if ($cards.Count) {
    $depLines += '```mermaid', 'flowchart LR'
    foreach ($id in $cards.Keys) {
        $c = $cards[$id]
        $nodeId = 'n' + $id.Replace('.', '_')
        $depLines += "  $nodeId[`"$($labels[$c.Status]) $id`"]"
    }
    foreach ($id in $cards.Keys) {
        $srcId = 'n' + $id.Replace('.', '_')
        foreach ($dep in $cards[$id].Needs) {
            $dstId = 'n' + $dep.Replace('.', '_')
            $depLines += "  $srcId --> $dstId"
        }
    }
    $depLines += '```', ''
}
foreach ($id in $cards.Keys) {
    $c = $cards[$id]
    $links = if ($c.Needs.Count) {
        ($c.Needs | Sort-Object -Unique | ForEach-Object { "[$_](../$_.md)" }) -join ', '
    } else { 'Нет' }
    $depLines += "- [$id · $($c.Name)](../$id.md) → $links"
}
Sync-CardText "$graphDir/DEPENDENCIES.md" ($depLines -join "`n")

foreach ($file in Get-ChildItem "$root/*.md","$root/docs/*.md","$root/stages/*.md","$root/tasks/*.md","$root/tasks/graph/*.md") {
    foreach ($link in [regex]::Matches((Get-Content $file -Raw),'\]\(([^)]+)\)')) {
        $target = $link.Groups[1].Value
        if ($target -notmatch '^(https?://|#)' -and !(Test-Path -LiteralPath (Join-Path $file.DirectoryName $target))) { throw "Broken link $target in $file" }
    }
}
"Выполнено шагов — $(@($cards.Values | Where-Object Done).Count) из $($cards.Count). Ссылки и зависимости проверены."
foreach ($group in $categories) {
    "Можно начинать · $group"
    foreach ($id in $cards.Keys) {
        if ($cards[$id].Category -eq $group -and $cards[$id].Status -eq 'Можно начинать') { "$id $($cards[$id].Name)" }
    }
}

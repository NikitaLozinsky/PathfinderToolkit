# One isolated chapter-six copy. Never call the author's page or set relationship / quest flags.
param(
    [Parameter(Mandatory)][string]$SaveId,
    [Parameter(Mandatory)][string]$Package,
    [Parameter(Mandatory)][ValidateSet('absent','unfinished','EndingHearth','EndingWatch','EndingAshes','EndingHome')][string]$Step,
    [string]$ExpectedInstance,
    [string]$Manifest="$PSScriptRoot/../recipes/lantern/LanternWarden.companion.json"
)
$ErrorActionPreference='Stop'
$root=Split-Path $Manifest
$data=Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json
$registry=Get-Content -LiteralPath (Join-Path $root $data.registry) -Raw | ConvertFrom-Json
$story=Get-Content -LiteralPath (Join-Path $root $data.story) -Raw | ConvertFrom-Json
if ((Get-Content -LiteralPath "$Package/Info.json" -Raw | ConvertFrom-Json).Id -cne $registry.owner) {throw 'Wrong package'}
$ids=@{}
foreach ($node in $registry.objects) {$ids[$node.key]=$node.guid}
$books="$env:WOTR_BLUEPRINTS/blueprints/World/Dialogs/Epilogues"
$original=Get-Content -LiteralPath "$books/CueSequence_Companions.jbp" -Raw | ConvertFrom-Json
$pages=@($original.Data.Cues | ForEach-Object {$_.Substring(4)})
if (!$pages.Count) {throw 'Empty companion sequence'}
# Other mods can append a second Continue. Prefer the original answer on stock pages.
$stock=@{}
foreach ($path in Get-ChildItem -LiteralPath $books -Filter 'BookPage*.jbp' -File) {
    $page=Get-Content -LiteralPath $path.FullName -Raw | ConvertFrom-Json
    if ($page.Data.Answers.Count -eq 1) {$stock[$page.AssetId]=$page.Data.Answers[0].Substring(4)}
}
$stock[$ids.EndingPage]=$stock['8534fc624cc202148add7b96510d7842']
if (!$stock[$ids.EndingPage]) {throw 'Missing continuation of the model page'}
$expect=$Step -notin 'absent','unfinished'
$final='f125dc501dc6e984385332e67f324f01'
$epilogue='ae58532cb72b28b4eaaccb82eb78eaea'
# Choose a resolution which closes the Wound and keeps the companion sequence.
$choices=@('b5ee319b47b47d04c9690698b7b40313','779f15f6ac1633a4297484eec59ebe98',
    '945902d06595d0b48ae008fc9d3e6ae6','01d0a1e388ed46e44a981e4ee59532ad',
    '66887b99d21fb0549948f902247c7dcc','60a56f1ca99387f4b81e0284b2fa0dbd',
    '8623798c9b5b36f428caca23b0dac3ae','5b468c9f4c7f8f9458c4f484ddc23641',
    '437e31aa39cc4504bab1640515b710a9','7f7ce7350ec78a946a8092dd01079063')
& "$PSScriptRoot/CompanionRun.ps1" -SaveId $SaveId -Package $Package -Scenario {
    $actor=@((Read-Game party_state).roster | Where-Object originalGuid -ceq $ids.Companion)
    if ($Step -eq 'absent') {
        if ($actor.Count) {throw 'Unexpected companion'}
    } elseif ($actor.Count -ne 1 -or $actor[0].instance -cne $ExpectedInstance) {throw 'Wrong companion'}
    $facts=Invoke-GameAction story_facts @{guids=@($ids.KeeperQuest,$ids.Bond,$ids.BeaconFate,$ids.Companion,
        'c7f9774c28b345a29073aacd8e1fa0f9','9955b661dd7640b19986e453293a3e0a')}
    $facts | ConvertTo-Json -Depth 8 | Set-Content "$case/before.json"
    $prepared=Invoke-GameAction finale_prepare
    $prepared | ConvertTo-Json | Set-Content "$case/prepared.json"
    function Save-Page($name) {
        Start-Sleep -Seconds 3
        $shot=Invoke-GameAction screenshot
        Copy-Item -LiteralPath $shot.files[0] -Destination "$case/$name.png"
    }
    $count=0
    $found=$false
    $previous=''
    $idle=0
    $repeat=0
    $until=[datetime]::UtcNow.AddMinutes(6)
    while ([datetime]::UtcNow -lt $until -and $count -lt 120) {
        Start-Sleep -Milliseconds 700
        $current=Read-Game status
        if ($current.state -in 'loading','connecting','timeout','busy') {continue}
        if ($current.state -ne 'area_ready' -or $current.gameId -cne $ready.gameId -or
            $current.heroId -cne $ready.heroId -or $current.area -notin $prepared.area,'f1bc713e03c944518ae6505a11734be2') {
            throw "Unexpected area or identity $($current.area)"
        }
        $ready.area=$current.area
        # The cutscene may change areas between status and the read. Recheck both area and hero on the next poll.
        $view=Invoke-GameAction story_view -MovingScene
        if (!$view) {continue}
        $view | ConvertTo-Json -Compress -Depth 7 | Add-Content "$case/pages.jsonl"
        if (!$view.dialog -and $view.mode -eq 'Default' -and $current.area -eq $prepared.area) {
            if (++$idle -ge 15) {throw 'Final scene returned to normal play without a transition'}
        } else {$idle=0}
        if (!$view.dialog -or !$view.cue -or !$view.answers.Count) {continue}
        $key="$($view.dialog)-$($view.cue)-$($view.page.frame)"
        if ($previous -ceq $key) {
            if (++$repeat -ge 5) {throw "Page did not advance $key"}
            continue
        }
        $previous=$key
        $repeat=0
        $count++
        Write-Host "Step $count $($view.dialog) $($view.cue) $($view.page.id)"
        if ($view.dialog -ceq $epilogue) {
            if (!$view.page.id) {throw "Missing book event $($view.cue)"}
            if ($view.page.id -ceq $ids.EndingPage) {
                Save-Page ending
                # An unrelated epilogue mod appends an empty cue. Still require exactly one visible fate.
                $visible=@(for ($i=0; $i -lt $view.page.text.Count; $i++) {
                    if (![string]::IsNullOrWhiteSpace($view.page.text[$i])) {$i}
                })
                if (!$expect -or $found -or $visible.Count -ne 1 -or
                    $view.page.cues[$visible[0]] -cne $ids[$Step] -or
                    $view.page.text[$visible[0]] -cnotin $story.endings.$Step.text.ru,$story.endings.$Step.text.en) {
                    throw "Wrong or repeated ending at $($view.cue)"
                }
                $found=$true
            } elseif ($view.page.id -cin $pages) {
                Save-Page continuation
                if ($expect -ne $found) {throw 'Missing expected page'}
                Write-Host "Verified $Step and original continuation $($view.page.id)"
                return
            } elseif ($found) {throw "Wrong continuation $($view.page.id)"}
        }
        $answer=if ($view.dialog -ceq $epilogue) {
            $source=$stock[$view.page.id]
            if ($source -and $source -cin $view.answers.id) {$source}
            elseif (!$source -and $view.answers.Count -eq 1 -and $view.answers[0].text -cin 'Продолжить','Continue') {
                Write-Host "Additional page $($view.page.id) with a single Continue"
                $view.answers[0].id
            }
        } elseif ($view.answers.Count -eq 1) {$view.answers[0].id}
            elseif ($view.dialog -ceq $final) {$choices | Where-Object {$_ -cin $view.answers.id} | Select-Object -First 1}
        if (!$answer) {throw "No verified choice $key"}
        $null=Invoke-GameAction story_select @{dialog=$view.dialog;cue=$view.cue;answer=$answer}
    }
    throw 'No confirmed transition to an original companion page'
}

param([switch]$LocalSources)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$catalog = Get-Content "$root/docs/MOD_RECIPES.md" -Raw
foreach ($link in [regex]::Matches($catalog, '\]\(([^)]+)\)')) {
    $target = $link.Groups[1].Value
    if ($target.StartsWith('#')) { continue }
    if (!(Test-Path -LiteralPath (Join-Path "$root/docs" $target))) { throw "Missing source: $target" }
}
$entry = Get-Content "$root/src/Token/Entry.cs" -Raw
foreach ($symbol in 'BlueprintsCache.Init','LocalizationManager.LoadPack','harmony.PatchAll','harmony.UnpatchAll') {
    if (!$entry.Contains($symbol)) { throw "Source changed, review recipe: $symbol" }
}
$topics = 'Бафф','Вставка ответа','Патч Harmony','Заклинание','Архетип','Классовая особенность','Интерфейс','Локализация','Модель','Сохранение','Условие романа'
foreach ($topic in $topics) {
    $anchor = $topic.ToLowerInvariant().Replace(' ','-')
    if ($catalog -notmatch "(?m)^## $topic\r?$" -or !$catalog.Contains("](#$anchor)")) { throw "Missing recipe: $topic" }
}
if ($catalog -notmatch '(?s)## Сохранение\r?\n[^#]*?\*\*Откат\.') { throw 'Missing save rollback' }
function Assert-Source($path, $symbols) {
    $source = Get-Content -LiteralPath $path -Raw
    foreach ($symbol in $symbols) {
        if (!$source.Contains($symbol)) { throw "Review $path for $symbol" }
    }
}
Assert-Source "$root/src/Token/Entry.cs" @('PutString(NameKey','PutString(DescriptionKey')
Assert-Source "$root/checks/unity/PfKitAssetBuild.cs" @('Owlcat/Lit','shader.isSupported')
Assert-Source "$root/checks/SaveStory.cjs" @('110f4150cd4aeba469b20663a386d581','positiveColdAnswers','negativeColdAnswers')
if ($LocalSources) {
    if (!$env:WOTR_REFS -or !$env:WOTR_DECOMPILED) { throw 'WOTR_REFS and WOTR_DECOMPILED required' }
    Assert-Source "$env:WOTR_REFS/decompiled/ExpandedContent/ExpandedContent.Tweaks.Archetypes/ClutchThief.cs" @(
        'LevelEntry(4, blueprint5)','LevelEntry(4, feature)','LevelEntry(11, feature2)','ClutchThiefBondFeature','ClutchThiefOutflankFeature','AddFeatureToPet','AddFacts')
    Assert-Source "$env:WOTR_DECOMPILED/Kingmaker.Blueprints.Classes/BlueprintArchetype.cs" @('AddFeatures','RemoveFeatures')
    Assert-Source "$env:WOTR_DECOMPILED/Kingmaker.Blueprints.Classes.Spells/BlueprintSpellList.cs" @('SpellsByLevel')
    Assert-Source "$env:WOTR_DECOMPILED/Kingmaker.UI.MVVM._PCView.ActionBar/ActionBarGroupPCView.cs" @('Initialize(ActionBarGroupType type')
    Assert-Source "$root/../AbilityPanelResize/AbilityPanelResize/AbilityPanelBuildPatch.cs" @('ActionBarGroupType.Ability','PanelSwitch.IsEnabled','AddComponent<ScrollRect>')
}
Write-Host "PASS: $($topics.Count) recipes, links, rollback and source symbols. External sources checked: $LocalSources"

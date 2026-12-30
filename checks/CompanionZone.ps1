# Start from the end of CompanionTravel prepared (or a save made inside the chapel zone).
param(
    [Parameter(Mandatory)][string]$SaveId,
    [Parameter(Mandatory)][string]$Package,
    [ValidateSet('return','inside','otherMap')][string]$Step='return',
    [string]$Manifest="$PSScriptRoot/../recipes/lantern/LanternWarden.companion.json"
)
$ErrorActionPreference='Stop'
$project=Get-Content $Manifest -Raw | ConvertFrom-Json
$registry=Get-Content (Join-Path (Split-Path $Manifest) $project.registry) -Raw | ConvertFrom-Json
$story=Get-Content (Join-Path (Split-Path $Manifest) $project.story) -Raw | ConvertFrom-Json
$ids=@{}
foreach ($item in $registry.objects) {$ids[$item.key]=$item.guid}
& "$PSScriptRoot/CompanionRun.ps1" -SaveId $SaveId -Package $Package -Scenario {
    $chapel='c69821ae78cf7614b943fd0098fec57f'
    $fork='00ee9232cb0b57c4ab9ffdb324464bb8'
    $west='5049d14867467bf40be09c3b568a4f1f'
    function Test-ZoneFacts($Label,$Count,$Played) {
        Start-Sleep -Milliseconds 900
        $facts=Invoke-GameAction story_facts @{guids=@($ids.ChapelPasses,$ids.Played_WhiteStone,$ids.Companion)}
        $facts|ConvertTo-Json -Depth 9|Set-Content "$case/$Label-facts.json"
        $visits=($facts.facts | Where-Object id -ceq $ids.ChapelPasses).state.value
        $heard=($facts.facts | Where-Object id -ceq $ids.Played_WhiteStone).state.unlocked
        $actor=($facts.facts | Where-Object id -ceq $ids.Companion).state
        if ($visits -ne $Count -or $heard -ne $Played -or $actor.role -ne 'InParty') {
            throw "$Label visits=$visits played=$heard actor=$($actor.role)"
        }
        Write-Host "$Label verified visits=$visits played=$heard"
    }
    function Invoke-ZoneTrip($Label,$To,[bool]$Fast,[bool]$Speech) {
        $route=Invoke-GameAction world_travel @{destination=$To;fast=$Fast}
        $route|ConvertTo-Json -Depth 8|Set-Content "$case/$Label.json"
        $line=$story.events.WhiteStone.lines[0].text
        $said=@($route.lines | Where-Object text -cin @($line.ru,$line.en))
        if ($route.to -cne $To -or $route.miles -le 0 -or $route.accelerated -ne $Fast -or
            $route.mapGuid -cne $story.events.WhiteStone.trigger.map -or $route.samples.Count -lt 2 -or
            $said.Count -ne [int]$Speech) {throw "Unexpected trip $Label, WhiteStone count=$($said.Count)"}
        if ($Speech) {
            if ($said[0].unit -cne $ids.Companion -or $said[0].xz.Count -ne 2) {throw 'Wrong zone speaker'}
            # ScreenCapture writes the PNG asynchronously, sometimes after arrival.
            $until=[datetime]::UtcNow.AddSeconds(12)
            while (!(Test-Path -LiteralPath $said[0].image) -and [datetime]::UtcNow -lt $until) {Start-Sleep -Milliseconds 100}
            Copy-Item -LiteralPath $said[0].image -Destination "$case/stone.png"
        }
    }
    $world=Invoke-GameAction world_routes
    $world | ConvertTo-Json -Depth 7 | Set-Content "$case/routes.json"
    if ($world.mapGuid -cne $story.events.WhiteStone.trigger.map -or $world.xz.Count -ne 2) {throw 'Unexpected map'}
    switch ($Step) {
        'return' {
            Test-ZoneFacts before 1 $false
            Invoke-ZoneTrip back $chapel $true $true
            Test-ZoneFacts arrival 2 $true
            Save-GameCopy
        }
        inside {
            Test-ZoneFacts loaded 2 $true
            $army=Invoke-GameAction world_army @{army=$true}
            if (!$army.army) {throw 'Expected an available crusader army'}
            Test-ZoneFacts crusade 2 $true
            $party=Invoke-GameAction world_army @{army=$false}
            if ($party.army -or ($party.xz -join ',') -ne ($army.xz -join ',')) {throw 'Army selection moved the party'}
            Invoke-ZoneTrip neighbour $fork $false $false
            Test-ZoneFacts missed 2 $true
            Invoke-ZoneTrip forward $west $false $false
            Test-ZoneFacts repeat 3 $true
        }
        otherMap {
            # Use the package with both circles bound to KenabresMap and the original manifest.
            Test-ZoneFacts before 1 $false
            Invoke-ZoneTrip mismatch $chapel $false $false
            Test-ZoneFacts quiet 1 $false
        }
    }
}

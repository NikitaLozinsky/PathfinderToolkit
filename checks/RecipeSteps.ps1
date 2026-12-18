# Only data from a verified RecipePlan may reach this interpreter.
function Test-RecipeDeadline {
    if (Test-Path -LiteralPath "$RecipeDir/../CANCEL") {throw 'CANCELLED'}
    if ([datetime]::UtcNow -ge $RecipeDeadline) {throw 'Recipe timeout'}
}

function Invoke-RecipeSteps($Plan,$Report,[scriptblock]$Inspect) {
    $snapshots=@{}
    foreach($step in $Plan.recipe.steps) {
        Test-RecipeDeadline
        $row=[ordered]@{id=$step.id;op=$step.op;status='running'}
        $Report.checks+=@($row)
        try {
            if ($step.op -ceq 'inspect') {
                $r=& $Inspect
                Test-RecipeDeadline
                if ($r.state -cne 'area_ready') {throw "Expected area_ready, got $($r.state) $($r.reason)"}
                $snapshots[$step.id]=$r
                $row.snapshot=$r | Select-Object heroId,area,party,money,frame
            } elseif ($step.op -ceq 'assert') {
                $r=$snapshots[$step.from]
                $row.from=$step.from
                $row.field=$step.field
                $row.expected=$step.expected
                $row.actual=switch -CaseSensitive ($step.field) {
                    'party.count' {if ($r.party -is [array]) {$r.party.Length}}
                    'money' {if ($r.money -is [long] -or $r.money -is [int]) {$r.money}}
                    'area' {if ($r.area -is [string]) {$r.area}}
                    'heroId' {if ($r.heroId -is [string]) {$r.heroId}}
                    default {throw 'Unsupported assertion'}
                }
                if ($null -eq $row.actual) {throw "Missing or invalid field $($step.field)"}
                if ($row.actual -cne $row.expected) {throw "ASSERT $($step.id) expected=$($row.expected) actual=$($row.actual)"}
            } else {throw 'Unsupported step'}
            $row.status='passed'
        } catch {
            $row.status='failed'
            $row.error=$_.Exception.Message
            throw
        }
    }
}

# Offline only. The dummy copy and all reports stay under artifacts.
param([string]$McpDll)
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
$dll=if ($McpDll) { (Resolve-Path -LiteralPath $McpDll).Path } else { "$repo/src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll" }
$work="$repo/artifacts/recipes/preflight/$([guid]::NewGuid().ToString('N'))"
$catalog="$work/artifacts/recipes/catalog"
$saves="$work/artifacts/saves"
New-Item -ItemType Directory -Path $catalog,$saves | Out-Null
Copy-Item "$repo/recipes/examples/*.json" $catalog
$errors=[ordered]@{}
$script:launches=0

function New-RecipeTestCopy([string]$Campaign='fd2e11ebb8a14d6599450fc27f03486a',[int]$Compatibility=2,[string]$Party='{}') {
    $file="$saves/$([guid]::NewGuid()).partial"
    $zip=[IO.Compression.ZipFile]::Open($file,'Create')
    try {
        $rows=@{
            'header.json'=(@{Type='Manual';GameId='example';Area='area-example';Campaign=$Campaign;CompatibilityVersion=$Compatibility}|ConvertTo-Json -Compress)
            'player.json'='{"m_MainCharacter":"hero-example","PartyCharacters":["one"],"Money":0}'
            'party.json'=$Party
        }
        foreach($key in $rows.Keys) {
            $writer=[IO.StreamWriter]::new($zip.CreateEntry($key).Open())
            try {$writer.Write($rows[$key])} finally {$writer.Dispose()}
        }
    } finally {$zip.Dispose()}
    $hash=(Get-FileHash -LiteralPath $file).Hash
    Rename-Item -LiteralPath $file -NewName "$hash.zks"
    $hash
}

function Invoke-RecipePreview([string]$Json,[string]$Expected,[string]$Fingerprint) {
    $arguments=if($Fingerprint){'verify',$Json,$Fingerprint}else{'preview',$Json}
    $raw=dotnet $dll --repo $work recipes @arguments
    $exit=$LASTEXITCODE
    $response=$raw|ConvertFrom-Json -Depth 32
    if ($Expected) {
        if ($exit -eq 0) {$script:launches++}
        if ($exit -ne 1 -or $response.code -cne $Expected) {throw "Expected $Expected, got $raw"}
        $errors[$Expected]++
    } elseif ($exit -or !$response.fingerprint) {throw "Unexpected preview failure: $raw"}
    else {$response}
}

$hash=New-RecipeTestCopy
foreach($key in 'hero-area','party-size') {
    $request=Get-Content "$repo/recipes/requests/$key.json" -Raw|ConvertFrom-Json
    $request.saveId=$hash
    $json=$request|ConvertTo-Json -Compress
    $preview=Invoke-RecipePreview $json
    $preview|ConvertTo-Json -Depth 10|Set-Content "$work/$key.plan.json"
    $steps=$preview.plan.recipe.steps
    if ($steps[0].op -cne 'inspect' -or $steps.Count -ne $(if($key -eq 'hero-area'){3}else{2})) {throw 'Bad plan order'}
    foreach($step in $steps[1..($steps.Count-1)]) {
        if($step.expected -cne $request.values.($step.equals)){throw 'Bad plan binding'}
    }
    $verified=Invoke-RecipePreview $json '' $preview.fingerprint
    if($verified.fingerprint -cne $preview.fingerprint){throw 'Unstable plan'}
}
$path="$catalog/party-size.json"
$good=[IO.File]::ReadAllBytes($path)
$source=[Text.Encoding]::UTF8.GetString($good)
$cases=@{version='unsupported_version';duplicate='duplicate_step';type='invalid_type';forward='unknown_snapshot'}
foreach($key in $cases.Keys){
    Copy-Item "$repo/recipes/invalid/$key.json" $path -Force
    Invoke-RecipePreview $json $cases[$key]
}
foreach($test in @(
    @($source.Replace('party-size','token'),'reserved_id'),
    @($source.Replace('WotR','Kingmaker'),'unsupported_adapter'),
    @($source.Replace('"version": 1','"version": 1,"version": 1'),'duplicate_field'),
    @($source.Replace('"inspect"','"grant"'),'unknown_operation'),
    @($source.Replace('party.count','party[0]'),'unknown_field'),
    @($source.Replace('party-size','../outside'),'path_violation'),
    @(($source+' '),'revision_changed'),
    @(('x'*65537),'recipe_size')
)){
    [IO.File]::WriteAllText($path,$test[0])
    Invoke-RecipePreview $json $test[1] $preview.fingerprint
}
[IO.File]::WriteAllBytes($path,$good)
Copy-Item $path "$catalog/alias.json"
Invoke-RecipePreview $json 'duplicate_recipe'
Rename-Item "$catalog/alias.json" 'alias.off'
Invoke-RecipePreview ($json.Replace('"count":6','"count":6,"count":5')) 'duplicate_field'
Invoke-RecipePreview ($json.Replace('"count":6','"count":"6"')) 'invalid_type'
Invoke-RecipePreview ($json.Replace('"count":6','"count":0')) 'plan_changed' $preview.fingerprint
Invoke-RecipePreview ($json.Replace('"timeoutSeconds":240','"timeoutSeconds":601')) 'out_of_range'
Invoke-RecipePreview ($json.Replace($hash,(New-RecipeTestCopy 'other'))) 'wrong_campaign'
Invoke-RecipePreview ($json.Replace($hash,(New-RecipeTestCopy -Compatibility 1))) 'invalid_save'
$outside=New-Item -ItemType Directory -Path "$work/outside"
Copy-Item $path $outside
Rename-Item $catalog 'original'
$junction=New-Item -ItemType Junction -Path $catalog -Target $outside.FullName
try { Invoke-RecipePreview $json 'path_violation' } finally { $junction.Delete() }
Rename-Item "$work/artifacts/recipes/original" 'catalog'
[IO.File]::AppendAllText("$saves/$hash.zks",'changed')
Invoke-RecipePreview $json 'invalid_save' $preview.fingerprint

# Recipe v2 templates & rejections
$hashV2=New-RecipeTestCopy
Copy-Item "$repo/recipes/v2/*.json" $catalog
foreach($key in 'kitsune-portrait','kitsune-nenio-icons','ability-panel-resize') {
    $req2=Get-Content "$repo/recipes/v2/requests/$key.json" -Raw|ConvertFrom-Json
    $req2.saveId=$hashV2
    $json2=$req2|ConvertTo-Json -Compress
    $pre2=Invoke-RecipePreview $json2
    $pre2|ConvertTo-Json -Depth 16|Set-Content "$work/$key.v2.plan.json"
    $expectedMod = if ($key -eq 'ability-panel-resize') { 'AbilityPanelResize' } else { 'KitsunePortrait' }
    if ($pre2.plan.recipe.version -ne 2 -or $pre2.plan.recipe.targetMod.modId -cne $expectedMod) {throw "Bad v2 plan $key"}
    if ($pre2.plan.verifyAtRuntime -cnotcontains 'mod_state' -or $pre2.plan.verifyAtRuntime -cnotcontains 'control') {throw "Missing v2 runtime checks $key"}
    if ($key -eq 'ability-panel-resize' -and $pre2.plan.verifyAtRuntime -cnotcontains 'ui_probe') {throw 'Missing ui_probe runtime check'}
    if ($key -ne 'ability-panel-resize' -and $pre2.plan.verifyAtRuntime -cnotcontains 'unit_state') {throw "Missing unit_state runtime check $key"}
    if ($key -eq 'kitsune-portrait' -and $pre2.plan.verifyAtRuntime -cnotcontains 'save') {throw 'Missing save runtime check'}
    $ver2=Invoke-RecipePreview $json2 '' $pre2.fingerprint
    if ($ver2.fingerprint -cne $pre2.fingerprint) {throw "Unstable v2 plan $key"}
}
$kpReq=Get-Content "$repo/recipes/v2/requests/kitsune-portrait.json" -Raw|ConvertFrom-Json
$kpReq.saveId=$hashV2
$kpJson=$kpReq|ConvertTo-Json -Compress
Invoke-RecipePreview ($kpJson.Replace('"timeoutSeconds":900','"timeoutSeconds":1201')) 'out_of_range'
Invoke-RecipePreview ($kpJson.Replace('"version":2','"version":1')) 'unsupported_version'
$kpPath="$catalog/kitsune-portrait.json"
$kpGood=[IO.File]::ReadAllBytes($kpPath)
$kpSrc=[Text.Encoding]::UTF8.GetString($kpGood)
foreach($test in @(
    @($kpSrc.Replace('"modId": "KitsunePortrait"','"modId": "../evil"'),'invalid_mod_id'),
    @($kpSrc.Replace('"assemblyName": "KitsunePortrait.dll"','"assemblyName": "bad.exe"'),'invalid_assembly'),
    @($kpSrc.Replace('"action": "ability_toggle"','"action": "run_csharp"'),'unknown_action'),
    @($kpSrc.Replace('"desiredState": "on"','"desiredState": "maybe"'),'invalid_desired_state'),
    @($kpSrc.Replace('"field": "unit.portrait.id"','"field": "unit.secret.eval"'),'unknown_field')
)){
    [IO.File]::WriteAllText($kpPath,$test[0])
    Invoke-RecipePreview $kpJson $test[1]
}
[IO.File]::WriteAllBytes($kpPath,$kpGood)

# UI recipe v2 rejections
$aprReq=Get-Content "$repo/recipes/v2/requests/ability-panel-resize.json" -Raw|ConvertFrom-Json
$aprReq.saveId=$hashV2
$aprJson=$aprReq|ConvertTo-Json -Compress
$aprPath="$catalog/ability-panel-resize.json"
$aprGood=[IO.File]::ReadAllBytes($aprPath)
$aprSrc=[Text.Encoding]::UTF8.GetString($aprGood)
foreach($test in @(
    @(($aprSrc -replace '"modId": "AbilityPanelResize",\s+"desiredState": "off"','"modId": "PathfinderBridge", "desiredState": "off"'),'invalid_mod_id'),
    @($aprSrc.Replace('"action": "drag"','"action": "click_arbitrary"'),'unknown_action'),
    @($aprSrc.Replace('"field": "ui.matchedCount"','"field": "ui.first.name"'),'invalid_type')
)){
    [IO.File]::WriteAllText($aprPath,$test[0])
    Invoke-RecipePreview $aprJson $test[1]
}
[IO.File]::WriteAllBytes($aprPath,$aprGood)

# Two operations only. Bind the second save independently, validate before starting a process.
$after=New-RecipeTestCopy -Party '{"testLevel":3}'
Copy-Item "$repo/recipes/combat/v2/*.json" $catalog
foreach ($key in 'combat-accuracy','combat-fireball','combat-cinder','combat-mutation') {
    $file="$catalog/$key.json"
    $revision=(Get-FileHash $file).Hash
    $values=if ($key -eq 'combat-mutation') {@{after_save_id=$after}} else {@{}}
    $trial=@{version=2;recipeId=$key;saveId=$hashV2;revision=$revision;values=$values;timeoutSeconds=900}
    $json=$trial|ConvertTo-Json -Compress
    $pre=Invoke-RecipePreview $json
    $plan=$pre.plan
    if ($plan.recipe.mode -cne 'combat' -or $plan.verifyAtRuntime -cnotcontains 'combat_state' -or
        $plan.verifyAtRuntime -ccontains 'save' -or $plan.verifyAtRuntime -ccontains 'control') {throw 'Unexpected capabilities'}
    if ($key -eq 'combat-mutation') {
        if ($plan.recipe.steps[0].afterSaveId -cne $after -or $plan.verifyAtRuntime -ccontains 'ability.use') {throw 'Level plan'}
        Invoke-RecipePreview ($json.Replace($after,$hashV2)) 'invalid_save'
    } elseif ($plan.verifyAtRuntime -cnotcontains 'ability.use' -or $plan.verifyAtRuntime -cnotcontains 'combat_trace') {
        throw 'Missing cast capability'
    }
    $null=Invoke-RecipePreview $json '' $pre.fingerprint
    if ($key -ne 'combat-fireball') {continue}
    foreach ($options in @(@{requestKey='repeat';maxAttempts=2},@{preview=$true;maxAttempts=2},@{})) {
        $payload=($trial+@{scenario='recipe'}+$options)|ConvertTo-Json -Compress
        $raw=dotnet $dll --repo $work cli pfkit_run $payload
        if ($LASTEXITCODE -ne 1 -or ($raw|ConvertFrom-Json).error.code -cne 'combat_no_retry') {
            throw "Unsafe launch accepted or wrong rejection: $raw"
        }
        $errors['combat_no_retry']++
    }
    $template=[IO.File]::ReadAllText($file)
    $bytes=[IO.File]::ReadAllBytes($file)
    foreach ($test in @(
        @($template.Replace('WotR','Kingmaker'),'unsupported_adapter'),
        @($template.Replace('"resistance": 0','"resistance": 1'),'invalid_damage'),
        @($template.Replace('"source": "','"<invalid>": "'),'unknown_field'),
        @($template.Replace('"ability.use"','"act"'),'invalid_combat_order'),
        @($template.Replace('"verify"','"ability.use"'),'invalid_combat_order'),
        @($template.Replace('"ability":','"command":"save","ability":'),'unknown_field'),
        @($template.Replace('"rolls": 10','"rolls": 0'),'out_of_range'),
        @($template.Replace('"fire"','"level"'),'invalid_combat_check'),
        @($template.Replace('"percent": 0','"percent": "1 + 1"'),'invalid_type')
    )) {
        [IO.File]::WriteAllText($file,$test[0])
        Invoke-RecipePreview $json $test[1]
    }
    [IO.File]::WriteAllBytes($file,$bytes)
}

if($script:launches){throw 'Invalid request accepted by test dispatcher'}
@{errors=$errors;unexpectedLaunches=$script:launches}|ConvertTo-Json|Set-Content "$work/errors.json"
"PASS 9 plans (2 v1 + 3 v2 + 4 combat), $(($errors.Values|Measure-Object -Sum).Sum) rejections, no launches. $work"

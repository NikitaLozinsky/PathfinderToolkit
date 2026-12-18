# Offline only. The dummy copy and all reports stay under artifacts.
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
$dll="$repo/src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll"
$work="$repo/artifacts/recipes/preflight/$([guid]::NewGuid().ToString('N'))"
$catalog="$work/artifacts/recipes/catalog"
$saves="$work/artifacts/saves"
New-Item -ItemType Directory -Path $catalog,$saves | Out-Null
Copy-Item "$repo/recipes/examples/*.json" $catalog
$errors=[ordered]@{}
$script:launches=0

function New-RecipeTestCopy([string]$Campaign='fd2e11ebb8a14d6599450fc27f03486a',[int]$Compatibility=2) {
    $file="$saves/$([guid]::NewGuid()).partial"
    $zip=[IO.Compression.ZipFile]::Open($file,'Create')
    try {
        $rows=@{
            'header.json'=(@{Type='Manual';GameId='example';Area='area-example';Campaign=$Campaign;CompatibilityVersion=$Compatibility}|ConvertTo-Json -Compress)
            'player.json'='{"m_MainCharacter":"hero-example","PartyCharacters":["one"],"Money":0}'
            'party.json'='{}'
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
if($script:launches){throw 'Invalid request accepted by test dispatcher'}
@{errors=$errors;unexpectedLaunches=$script:launches}|ConvertTo-Json|Set-Content "$work/errors.json"
"PASS 2 plans, $(($errors.Values|Measure-Object -Sum).Sum) rejections, no launches. $work"

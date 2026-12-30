param([string]$McpDll)
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
$mcpDll=if ($McpDll) { (Resolve-Path -LiteralPath $McpDll).Path } else { Join-Path $repo 'src/Mcp/bin/Release/net8.0-windows/PathfinderMcp.dll' }
$pwsh=(Get-Process -Id $PID).Path
if (!(Test-Path -LiteralPath $mcpDll -PathType Leaf)) {
    dotnet build "$repo/PathfinderToolkit.slnx" -c Release --nologo | Out-Host
    if ($LASTEXITCODE) {throw 'Release build failed'}
}

. "$PSScriptRoot/McpClient.ps1"
function Invoke-CliTool([string]$RepoPath,[string]$Tool,$ArgsObj=@{}) {
    $json=$ArgsObj | ConvertTo-Json -Depth 12 -Compress
    $raw=& dotnet $mcpDll cli $Tool $json --repo $RepoPath --pwsh $pwsh
    $raw | ConvertFrom-Json -Depth 16
}
function New-MinimalSave([string]$Path,[string]$Name) {
    $zip=[IO.Compression.ZipFile]::Open($Path,'Create')
    try {
        foreach ($entry in @(
            @('header.json',(@{Name=$Name;Type='Manual';GameId='g1';Area='area1';Campaign='fd2e11ebb8a14d6599450fc27f03486a';GameSaveTime='1.00:00:00';CompatibilityVersion=2}|ConvertTo-Json -Compress)),
            @('player.json','{"Money":100,"m_MainCharacter":"hero-example","PartyCharacters":["hero-example"]}'),
            @('party.json','{}')
        )) {
            $e=$zip.CreateEntry($entry[0])
            $w=[IO.StreamWriter]::new($e.Open())
            try {$w.Write($entry[1])} finally {$w.Dispose()}
        }
    } finally {$zip.Dispose()}
}

# 1. Build isolated fixture repository reusing real RunToken.ps1/TokenReport.ps1/TokenAssertions.ps1
$test=Join-Path $repo "artifacts/mcp-tests/$([guid]::NewGuid().ToString('N'))"
New-Item -ItemType Directory "$test/checks","$test/docs","$test/artifacts/saves","$test/artifacts/bridge","$test/artifacts/scenario" | Out-Null
Copy-Item "$PSScriptRoot/RunToken.ps1","$PSScriptRoot/TokenReport.ps1","$PSScriptRoot/TokenAssertions.ps1" "$test/checks"
'fixed plan for mcp test' | Set-Content "$test/docs/TOKEN.md"
$tmpA="$test/artifacts/saves/tmpA.zks"
$tmpB="$test/artifacts/saves/tmpB.zks"
$tmpC="$test/artifacts/saves/tmpC.zks"
New-MinimalSave $tmpA 'Fixture Save A'
New-MinimalSave $tmpB 'Fixture Save B'
New-MinimalSave $tmpC 'Fixture Result C'
$saveA=(Get-FileHash $tmpA).Hash
$saveB=(Get-FileHash $tmpB).Hash
$resultSave=(Get-FileHash $tmpC).Hash
Move-Item $tmpA "$test/artifacts/saves/$saveA.zks"
Move-Item $tmpB "$test/artifacts/saves/$saveB.zks"
Move-Item $tmpC "$test/artifacts/saves/$resultSave.zks"
$resultSave | Set-Content "$test/artifacts/result_fixture.id"

# Stub Token.ps1 (no real dotnet build) and SaveCycle.ps1 (supports success, negative 2 vs 1, and slow cancel/concurrency mode)
@'
param($Action,$Attempt)
$repo=Split-Path $PSScriptRoot
$dir=Join-Path $repo "artifacts/token/$Attempt"
$pkg=Join-Path $dir 'package'
if ($Action -eq 'build') {
    New-Item -ItemType Directory -Force $pkg | Out-Null
    Copy-Item "$repo/docs/TOKEN.md" "$dir/TOKEN.md"
    '{"Id":"PathfinderToken","Version":"0.1.0"}' | Set-Content "$pkg/Info.json"
    [IO.File]::WriteAllBytes("$pkg/PathfinderToken.dll",[byte[]]@(1,2,3,4,5,6,7,8))
    $infoHash=(Get-FileHash "$pkg/Info.json").Hash
    $dllHash=(Get-FileHash "$pkg/PathfinderToken.dll").Hash
    $m=[ordered]@{attempt=$Attempt;version='0.1.0';mvid='11111111-1111-1111-1111-111111111111';dllSha256=$dllHash;infoSha256=$infoHash}
    $m | ConvertTo-Json | Set-Content "$dir/manifest.json"
    return [pscustomobject]$m
}
Get-Content "$dir/manifest.json" -Raw | ConvertFrom-Json
'@ | Set-Content "$test/checks/Token.ps1"

@'
param($SaveId,[switch]$Control,$Evidence,$TokenAttempt,[int]$ExpectedCount=1)
$ErrorActionPreference='Stop'
. "$PSScriptRoot/TokenAssertions.ps1"
$repo=Split-Path $PSScriptRoot
$scenarioRoot=Split-Path $Evidence
if ($Control -and (Test-Path "$repo/artifacts/RETRY")) {
    if ((Split-Path $Evidence -Leaf) -eq 'attempt-1') {throw 'Timeout waiting for area_ready'}
    $deadline=[datetime]::UtcNow.AddSeconds(20)
    while (Test-Path "$repo/artifacts/RETRY") {
        if ([datetime]::UtcNow -gt $deadline) {throw 'Test did not release retry'}
        Start-Sleep -Milliseconds 100
    }
}
if (!$Control) { $SaveId | Add-Content "$repo/artifacts/invocations.log" }
# Support slow mode for wait-timeout, cancellation, concurrency, and runner-death tests
$slowFlag=Join-Path $repo 'artifacts/SLOW_MODE'
if (Test-Path $slowFlag) {
    $deadline=[datetime]::UtcNow.AddSeconds(25)
    while ([datetime]::UtcNow -lt $deadline) {
        if ((Test-Path "$Evidence/CANCEL") -or (Test-Path "$scenarioRoot/CANCEL")) {throw 'CANCELLED'}
        Start-Sleep -Milliseconds 150
    }
}
if ((Test-Path "$Evidence/CANCEL") -or (Test-Path "$scenarioRoot/CANCEL")) {throw 'CANCELLED'}
function Write-FixtureSession([string]$Phase,[string]$InputId) {
    $key=[guid]::NewGuid().ToString('N')
    $j="$repo/artifacts/bridge/$key"
    New-Item -ItemType Directory -Force $j | Out-Null
    @{key=$key;process=$PID;saveId=$InputId} | ConvertTo-Json | Set-Content "$j/run.json"
    '{"Change":"1","Hash":"H","Count":1}' | Set-Content "$j/cloud-before.json"
    '{"Change":"1","Hash":"H","Count":1}' | Set-Content "$j/cloud-after.json"
    foreach ($f in 'events.jsonl','Log.txt','Player.log','GameLogFull.txt','delta.csv') { '' | Set-Content "$j/$f" }
    $prof="$env:LOCALAPPDATA/PathfinderToolkit/WotR/$key"
    New-Item -ItemType Directory -Force $prof | Out-Null
    Copy-Item "$repo/artifacts/saves/$InputId.zks" "$prof/Manual_1_PFKIT.zks" -Force
    $key | Set-Content "$Evidence/$Phase.key"
}
if ($Control) {
    Write-FixtureSession 'control' $SaveId
    '{"state":"area_ready","isolated":true,"tokenCount":0,"tokenStacks":[],"tokenLocale":"ruRU","localeRestored":false,"tokenIcon":false}' | Set-Content "$Evidence/control.json"
    return
}
$resultId=(Get-Content "$repo/artifacts/result_fixture.id" -Raw).Trim()
Write-FixtureSession 'grant' $SaveId
$obs=@{state='area_ready';isolated=$true;tokenCount=1;tokenStacks=@(1);tokenMvid='11111111-1111-1111-1111-111111111111';tokenLocale='ruRU';localeRestored=$true;tokenIcon=$true;tokenRu=@('a','b','a');tokenEn=@('c','d','c')}
Assert-TokenCount $obs $ExpectedCount
foreach ($step in 'initial','granted','repeated','reload','persisted') {
    $cnt=if ($step -eq 'initial') {0} else {1}
    $stacksJson=if ($cnt -eq 0) {'[]'} else {'[1]'}
    "{`"state`":`"area_ready`",`"isolated`":true,`"tokenCount`":$cnt,`"tokenStacks`":$stacksJson,`"tokenMvid`":`"11111111-1111-1111-1111-111111111111`",`"tokenLocale`":`"ruRU`",`"localeRestored`":true,`"tokenIcon`":true,`"tokenRu`":[`"a`",`"b`",`"a`"],`"tokenEn`":[`"c`",`"d`",`"c`"]}" | Set-Content "$Evidence/$step.json"
}
$resultId | Set-Content "$Evidence/result.id"
Write-FixtureSession 'reload' $resultId
[IO.File]::WriteAllBytes("$Evidence/inventory.png",[byte[]]@(0x89,0x50,0x4E,0x47,0x0D,0x0A,0x1A,0x0A))
'@ | Set-Content "$test/checks/SaveCycle.ps1"

# Exercise both dotnet invocations without building game-dependent projects.
foreach ($project in 'Bridge','Client') {
    New-Item -ItemType Directory "$test/src/$project" | Out-Null
    '<Project DefaultTargets="Build"><Target Name="Restore"/><Target Name="Build"/></Project>' | Set-Content "$test/src/$project/$project.csproj"
}

$client=Start-McpClient $test
try {
    # Handshake & discovery
    $init=Send-Mcp $client 'initialize' @{protocolVersion='2025-03-26'; clientInfo=@{name='test';version='1.0'}}
    if ($init.result.protocolVersion -ne '2025-03-26' -or $init.result.serverInfo.name -ne 'pathfinder-toolkit-mcp') {throw 'Bad initialize'}
    $client.In.WriteLine('{"jsonrpc":"2.0","method":"notifications/initialized"}')
    $client.In.Flush()
    $ping=Send-Mcp $client 'ping' @{}
    if ($ping.error) {throw 'Ping failed'}
    $tools=(Send-Mcp $client 'tools/list' @{}).result.tools
    $toolNames=@($tools | ForEach-Object { $_.name })
    foreach ($expectedTool in 'pfkit_status','pfkit_list','pfkit_run','pfkit_wait','pfkit_cancel','pfkit_report','pfkit_search','pfkit_blueprints','pfkit_story','pfkit_snapshot',
        'pfkit_control','camera_focus','camera_rotate','camera_zoom','camera_reset','screenshot','screenshot_turntable',
        'world_routes','world_travel','world_prepare','world_enter','world_army',
        'area_exits','area_enter','area_return','resume_after_transition','camp','rest','cancel_camp',
        'object_state','object_use','object_loot','story_facts','story_view','story_select','finale_prepare','model_preview','model_walk',
        'move_to','move_to_unit','interact','ability_toggle','ui_probe','ui_act','mod_toggle','dialog_open','dialog_state','dialog_select','dialog_close',
        'km_dialog_state','km_dialog_select') {
        if ($expectedTool -notin $toolNames) {throw "Missing tool $expectedTool"}
    }

    $kmAction=@{session='a'*32;area='b'*32;actionId='c'*32}
    if ((Invoke-McpTool $client world_travel ($kmAction+@{destination='d'*32;fast=3})).error.code -ne 'invalid_arguments') {throw 'Accepted custom travel multiplier'}
    if ((Invoke-McpTool $client world_travel ($kmAction+@{destination='d'*32;fast=$true})).error.code -ne 'offline') {throw 'Accelerated travel unavailable'}
    if ((Invoke-McpTool $client screenshot ($kmAction+@{locale='bad'})).error.code -ne 'invalid_arguments') {throw 'Accepted unsupported preview locale'}
    if ((Invoke-McpTool $client world_enter ($kmAction+@{destination='d'*32})).error.code -ne 'offline') {throw 'World location entry unavailable'}
    if ((Invoke-McpTool $client world_army ($kmAction+@{army='true'})).error.code -ne 'invalid_arguments') {throw 'Accepted invalid army selector'}
    if ((Invoke-McpTool $client resume_after_transition ($kmAction+@{transitionId='bad'})).error.code -ne 'invalid_arguments') {throw 'Accepted invalid transition ID'}
    if ((Invoke-McpTool $client area_enter ($kmAction+@{instance='i';destination='d'*32;pauseAfterLoad=$true})).error.code -ne 'invalid_arguments') {throw 'Accepted synthetic pause option'}
    if ((Invoke-McpTool $client object_state ($kmAction+@{objectGuid='invalid'})).error.code -ne 'invalid_arguments') {throw 'Invalid dynamic object accepted'}
    if ((Invoke-McpTool $client km_dialog_state $kmAction).error.code -ne 'offline') {throw 'Missing Kingmaker profile accepted'}
    $invalid=$kmAction+@{dialog='d'*32;cue='e'*32;answer='../bad'}
    if ((Invoke-McpTool $client km_dialog_select $invalid).error.code -ne 'invalid_arguments') {throw 'Invalid answer accepted'}

    # A stale marker, a reused PID and a step from another session confer no ownership.
    $fakeRoot="$test/artifacts/bridge"
    $fakeSession=[guid]::NewGuid().ToString('N')
    $fake=New-Item -ItemType Directory "$fakeRoot/$fakeSession"
    $stamp=(Get-Process -Id $PID).StartTime.ToUniversalTime().Ticks.ToString()
    @{adapter='WotR';drive='route';key=$fakeSession;process=$PID;start=$stamp} | ConvertTo-Json | Set-Content "$fakeRoot/run.json"
    '{}' | Set-Content "$fake/ready.json"
    @{session='b'*32;pid=$PID;start=$stamp;phase='saving'} | ConvertTo-Json | Set-Content "$fake/last-step.json"
    $staleStatus=Invoke-McpTool $client pfkit_status @{}
    if (!$staleStatus.ok -or $staleStatus.data.bridgeActive -or $staleStatus.data.bridgeSession.step -or
        $staleStatus.data.bridgeSession.phase -ne 'process_exit') {throw 'Stale process or foreign step considered live'}
    $replay=@{session=$fakeSession;area='b'*32;actionId='d'*32;transitionId='e'*32}
    if ((Invoke-McpTool $client resume_after_transition $replay).error.code -ne 'offline') {throw 'Reused process accepted'}
    Remove-Item -LiteralPath "$fakeRoot/run.json"

    # List via MCP and CLI must match
    $mcpList=Invoke-McpTool $client 'pfkit_list' @{limit=1;offset=0}
    $cliList=Invoke-CliTool $test 'pfkit_list' @{limit=1;offset=0}
    if (!$mcpList.ok -or $mcpList.data.total -ne 3 -or $mcpList.data.count -ne 1 -or !$mcpList.data.hasMore -or $mcpList.data.nextOffset -ne 1) {throw 'Pagination failed'}
    if (($mcpList|ConvertTo-Json -Depth 12 -Compress) -cne ($cliList|ConvertTo-Json -Depth 12 -Compress)) {throw 'List CLI vs MCP mismatch'}

    $kmRequest=@{scenario='kingmaker';saveId=$saveA}
    if ((Invoke-McpTool $client pfkit_run $kmRequest).error.code -ne 'invalid_arguments') {throw 'Missing Kingmaker key accepted'}
    $kmRequest.requestKey='km-test'
    if ((Invoke-McpTool $client pfkit_run $kmRequest).error.code -ne 'not_found') {throw 'Used WotR library for Kingmaker'}
    $kmDir="$test/artifacts/kingmaker"
    New-Item -ItemType Directory "$kmDir/saves","$kmDir/bridge" | Out-Null
    Copy-Item "$test/artifacts/saves/$saveA.zks" "$kmDir/saves"
    $kmList=Invoke-McpTool $client pfkit_list @{game='Kingmaker'}
    if ($kmList.data.total -ne 1 -or $kmList.data.saves[0].status -ne 'invalid') {throw 'Wrong Kingmaker catalog'}
    if ((Invoke-McpTool $client pfkit_run $kmRequest).error.code -ne 'invalid_save') {throw 'Accepted WotR archive as Kingmaker'}
    if ((Invoke-McpTool $client pfkit_run ($kmRequest+@{negative=$true})).error.code -ne 'invalid_arguments') {throw 'Accepted Token options'}
    '{}' | Set-Content "$kmDir/bridge/run.json"
    if ((Invoke-McpTool $client pfkit_run @{scenario='token';saveId=$saveA}).error.code -ne 'busy') {throw 'Ignored Kingmaker session'}
    Remove-Item -LiteralPath "$kmDir/bridge/run.json"

    $catalog="$test/artifacts/recipes/catalog"
    New-Item -ItemType Directory -Path $catalog|Out-Null
    Copy-Item "$repo/recipes/examples/*.json" $catalog
    @'
param($SaveId,$ScenarioId,$MaxAttempts,$Fingerprint)
$root="$(Split-Path $PSScriptRoot)/artifacts/scenario/$ScenarioId"
$until=[datetime]::UtcNow.AddSeconds(20)
while (!(Test-Path "$root/CANCEL") -and [datetime]::UtcNow -lt $until) {Start-Sleep -Milliseconds 100}
$status=if(Test-Path "$root/CANCEL"){'cancelled'}else{'infrastructure_failed'}
@{status=$status;fingerprint=$Fingerprint;source=$SaveId;attempts=@(@{status=$status;cleanup=$true})}|ConvertTo-Json -Depth 5|Set-Content "$root/index.tmp"
[IO.File]::Move("$root/index.tmp","$root/index.json")
'@ | Set-Content "$test/checks/RunRecipe.ps1"
    $recipes=(Invoke-McpTool $client pfkit_list @{}).data.recipes
    $party=$recipes | Where-Object id -eq 'party-size'
    $hero=$recipes | Where-Object id -eq 'hero-area'
    if($recipes.Count -ne 2 -or $party.parameters.count.type -ne 'integer' -or
        $party.parameters.count.maximum -ne [int]::MaxValue -or $hero.parameters.hero.maxLength -ne 128 -or
        $hero.timeoutSeconds.maximum -ne 600 -or !$hero.readOnly -or $hero.campaign -ne 'main'){
        throw 'Missing recipe metadata or limits'
    }
    foreach($key in 'hero-area','party-size'){
        $recipe=Get-Content "$repo/recipes/requests/$key.json" -Raw|ConvertFrom-Json -AsHashtable
        $recipe.saveId=$saveA
        $recipe.scenario='recipe'
        $recipe.owner='alice'
        $recipe.requestKey='recipe-replay'
        $recipe.preview=$true
        $pre=Invoke-McpTool $client pfkit_run $recipe
        $cli=Invoke-CliTool $test pfkit_run $recipe
        if(!$pre.ok -or $pre.data.runId -or !$pre.data.fingerprint -or $pre.data.fingerprint -cne $cli.data.fingerprint){throw "Recipe preview mismatch $key"}
    }
    foreach($field in 'maxAttempts','owner','requestKey','negative','script'){
        $bad=$recipe.Clone()
        $bad[$field]=3
        if((Invoke-McpTool $client pfkit_run $bad).error.code -ne 'invalid_arguments'){throw "Invalid preview accepted: $field"}
    }
    $recipe.Remove('preview')
    $accepted=Invoke-McpTool $client pfkit_run $recipe
    if(!$accepted.ok -or $accepted.data.reused){throw "Recipe start failed: $($accepted.error.message)"}
    $rid=$accepted.data.runId
    $other=$recipe.Clone()
    $other.requestKey='competitor'
    if((Invoke-CliTool $test pfkit_run $other).error.code -ne 'busy'){throw 'Concurrent recipe accepted'}
    Rename-Item "$catalog/party-size.json" 'disabled.off'
    $same=Invoke-CliTool $test pfkit_run $recipe
    if(!$same.data.reused -or $same.data.runId -cne $rid){throw 'Lost replay after catalogue change'}
    $changes=@{revision='C'*64;recipeId='hero-area';version=2;saveId=$saveB;owner='bob';maxAttempts=2;timeoutSeconds=30;values=@{count=3}}
    foreach($field in $changes.Keys){
        $changed=$recipe.Clone()
        $changed[$field]=$changes[$field]
        if((Invoke-McpTool $client pfkit_run $changed).error.code -ne 'conflict'){throw "Recipe conflict missed: $field"}
    }
    $null=Invoke-McpTool $client pfkit_cancel @{runId=$rid;owner='alice'}
    $finished=Invoke-CliTool $test pfkit_wait @{runId=$rid;timeoutSeconds=25}
    $cancelled=Invoke-McpTool $client pfkit_report @{runId=$rid}
    if($finished.data.status -ne 'cancelled' -or !$cancelled.data.cleanup){throw 'Recipe cancellation failed'}

    # Recipe v2 preview & metadata parity
    Copy-Item "$repo/recipes/v2/kitsune-portrait.json" $catalog
    $recipesV2=(Invoke-McpTool $client pfkit_list @{}).data.recipes
    $kp=$recipesV2 | Where-Object id -eq 'kitsune-portrait'
    if (!$kp -or $kp.version -ne 2 -or $kp.targetMod.modId -cne 'KitsunePortrait' -or !$kp.usesControl -or !$kp.usesSaveAndReload -or $kp.readOnly) {
        throw 'Missing recipe v2 metadata'
    }
    $kpReq=Get-Content "$repo/recipes/v2/requests/kitsune-portrait.json" -Raw | ConvertFrom-Json -AsHashtable
    $kpReq.saveId=$saveA
    $kpReq.scenario='recipe'
    $kpReq.owner='alice'
    $kpReq.requestKey='v2-preview-only'
    $kpReq.preview=$true
    $kpMcp=Invoke-McpTool $client pfkit_run $kpReq
    $kpCli=Invoke-CliTool $test pfkit_run $kpReq
    if (!$kpMcp.ok -or $kpMcp.data.runId -or !$kpMcp.data.fingerprint -or $kpMcp.data.fingerprint -cne $kpCli.data.fingerprint) {
        throw "Recipe v2 preview mismatch: $($kpMcp|ConvertTo-Json -Compress)"
    }
    Remove-Item "$catalog/kitsune-portrait.json" -Force
    'PASS recipe preview (v1 + v2), CLI/MCP parity, changed catalog replay, conflicts, busy, cancellation'

    # Success parity: MCP vs CLI
    $mcpRun=Invoke-McpTool $client 'pfkit_run' @{scenario='token';saveId=$saveA;requestKey='ok-mcp-1';owner='alice'}
    if (!$mcpRun.ok -or $mcpRun.data.reused) {throw "MCP run failed: $($mcpRun|ConvertTo-Json)"}
    $mcpWait=Invoke-McpTool $client 'pfkit_wait' @{runId=$mcpRun.data.runId;timeoutSeconds=30}
    if (!$mcpWait.ok -or $mcpWait.data.timedOut -or $mcpWait.data.status -ne 'passed') {throw "MCP wait failed: $($mcpWait|ConvertTo-Json)"}
    $mcpRep=Invoke-McpTool $client 'pfkit_report' @{runId=$mcpRun.data.runId}

    $cliRun=Invoke-CliTool $test 'pfkit_run' @{scenario='token';saveId=$saveA;requestKey='ok-cli-1';owner='alice'}
    $cliWait=Invoke-CliTool $test 'pfkit_wait' @{runId=$cliRun.data.runId;timeoutSeconds=30}
    $cliRep=Invoke-CliTool $test 'pfkit_report' @{runId=$cliRun.data.runId}
    if ($mcpRep.data.status -ne 'passed' -or $cliRep.data.status -ne 'passed' -or
        $mcpRep.data.source -ne $cliRep.data.source -or $mcpRep.data.expected -ne $cliRep.data.expected -or
        $mcpRep.data.newExceptionsCount -ne 0 -or $cliRep.data.newExceptionsCount -ne 0 -or
        !$mcpRep.data.files.packageZip -or !$cliRep.data.files.packageZip) {throw 'Success CLI vs MCP mismatch'}

    # Assertion failure parity (negative 2 vs 1): MCP vs CLI
    $mcpNeg=Invoke-McpTool $client 'pfkit_run' @{scenario='token';saveId=$saveA;negative=$true;requestKey='neg-mcp-1';owner='alice'}
    $mcpNegWait=Invoke-McpTool $client 'pfkit_wait' @{runId=$mcpNeg.data.runId;timeoutSeconds=30}
    $mcpNegRep=Invoke-McpTool $client 'pfkit_report' @{runId=$mcpNeg.data.runId}
    $cliNeg=Invoke-CliTool $test 'pfkit_run' @{scenario='token';saveId=$saveA;negative=$true;requestKey='neg-cli-1';owner='alice'}
    $cliNegWait=Invoke-CliTool $test 'pfkit_wait' @{runId=$cliNeg.data.runId;timeoutSeconds=30}
    $cliNegRep=Invoke-CliTool $test 'pfkit_report' @{runId=$cliNeg.data.runId}
    if ($mcpNegRep.data.status -ne 'assertion_failed' -or $cliNegRep.data.status -ne 'assertion_failed' -or
        $mcpNegRep.data.expected -ne 2 -or $mcpNegRep.data.actual -ne 1 -or
        $cliNegRep.data.expected -ne 2 -or $cliNegRep.data.actual -ne 1 -or
        $mcpNegRep.data.error -cne $cliNegRep.data.error) {throw 'Negative CLI vs MCP mismatch'}

    # Idempotent replay (same requestKey + same args => same runId, reused=true) and conflict (different args => conflict)
    $invBefore=(Get-Content "$test/artifacts/invocations.log").Count
    $replay=Invoke-McpTool $client 'pfkit_run' @{scenario='token';saveId=$saveA;requestKey='ok-mcp-1';owner='alice'}
    if (!$replay.ok -or !$replay.data.reused -or $replay.data.runId -ne $mcpRun.data.runId) {throw 'Idempotent replay failed'}
    $conflict1=Invoke-McpTool $client 'pfkit_run' @{scenario='token';saveId=$saveB;requestKey='ok-mcp-1';owner='alice'}
    $conflict2=Invoke-McpTool $client 'pfkit_run' @{scenario='token';saveId=$saveA;requestKey='ok-mcp-1';owner='bob'}
    $conflict3=Invoke-McpTool $client 'pfkit_run' @{scenario='token';saveId=$saveA;negative=$true;requestKey='ok-mcp-1';owner='alice'}
    if ($conflict1.ok -or $conflict1.error.code -ne 'conflict' -or
        $conflict2.ok -or $conflict2.error.code -ne 'conflict' -or
        $conflict3.ok -or $conflict3.error.code -ne 'conflict') {throw 'RequestKey conflict guard failed'}
    if ((Get-Content "$test/artifacts/invocations.log").Count -ne $invBefore) {throw 'Replay/conflict triggered unexpected launch'}

    # Windows allows reads but blocks atomic registry replacement while this handle is open.
    $registry="$test/artifacts/mcp/runs.json"
    $locked=[IO.File]::OpenRead($registry)
    try {
        $unregistered=Invoke-McpTool $client 'pfkit_run' @{scenario='token';saveId=$saveA;requestKey='locked'}
        if ($unregistered.ok -or $unregistered.error.code -ne 'internal_error') {throw 'Expected registry write failure'}
    } finally { $locked.Dispose() }
    $unregisteredDir=@(Get-ChildItem "$test/artifacts/scenario" -Directory | Where-Object {!(Test-Path "$($_.FullName)/registered")})
    if ($unregisteredDir.Count -ne 1) {throw 'Expected one unreleased runner'}
    $missingAttempt=Invoke-McpTool $client 'pfkit_report' @{runId=$mcpRun.data.runId;attempt=2}
    if ($missingAttempt.error.code -ne 'not_found') {throw 'Missing attempt reported as successful'}
    $externalId=[guid]::NewGuid().ToString('N')
    $externalDir=New-Item -ItemType Directory "$test/artifacts/scenario/$externalId"
    '{"status":"running"}' | Set-Content "$externalDir/index.json"
    $external=Invoke-McpTool $client 'pfkit_wait' @{runId=$externalId;timeoutSeconds=1}
    if (!$external.data.external -or !$external.data.timedOut -or $external.data.status -ne 'running') {
        throw 'External wait returned a false completion'
    }

    # A valid ZIP under the wrong hash must not be offered as indexed or start a runner.
    $wrongId='F'*64
    Copy-Item "$test/artifacts/saves/$saveB.zks" "$test/artifacts/saves/$wrongId.zks"
    $catalog=Invoke-McpTool $client 'pfkit_list'
    $badCopy=Invoke-McpTool $client 'pfkit_run' @{scenario='token';saveId=$wrongId}
    if (($catalog.data.saves | Where-Object id -eq $wrongId).status -ne 'invalid' -or
        $badCopy.error.code -ne 'invalid_save') {throw 'Mismatched save accepted'}

    # Lose stdio, reconnect while the second attempt is running, then release it.
    '' | Set-Content "$test/artifacts/RETRY"
    $request=@{scenario='token';saveId=$saveA;maxAttempts=2;requestKey='retry'}
    $retry=Invoke-McpTool $client 'pfkit_run' $request
    $rid=$retry.data.runId
    if (!$rid) { throw 'Retry failed to start' }
    $client.Proc.Kill()
    Stop-McpClient $client
    $client=Start-McpClient $test
    $null=Send-Mcp $client 'initialize' @{protocolVersion='2025-06-18'}
    $deadline=[datetime]::UtcNow.AddSeconds(30)
    while (!(Test-Path "$test/artifacts/scenario/$rid/attempt-2/build.log")) {
        if ([datetime]::UtcNow -gt $deadline) {throw 'Retry never started'}
        Start-Sleep -Milliseconds 100
    }
    $again=Invoke-McpTool $client 'pfkit_run' $request
    $pending=Invoke-McpTool $client 'pfkit_wait' @{runId=$rid;timeoutSeconds=1}
    $progress=Invoke-McpTool $client 'pfkit_report' @{runId=$rid}
    Remove-Item -LiteralPath "$test/artifacts/RETRY"
    if (!$again.data.reused -or $again.data.pid -ne $retry.data.pid -or !$pending.data.timedOut -or
        $progress.data.status -ne 'running' -or $progress.data.attemptCount -ne 2) {
        throw "Premature retry result: $($pending | ConvertTo-Json -Compress)"
    }
    $done=Invoke-McpTool $client 'pfkit_wait' @{runId=$rid;timeoutSeconds=30}
    $first=Invoke-McpTool $client 'pfkit_report' @{runId=$rid;attempt=1}
    $final=Invoke-McpTool $client 'pfkit_report' @{runId=$rid}
    if ($done.data.status -ne 'passed' -or $final.data.status -ne 'passed' -or $final.data.error -or
        $first.data.status -ne 'infrastructure_failed' -or $first.data.runStatus -ne 'passed') {throw 'Retry history lost'}

    # Slow mode: wait timeout != cancel, concurrent client gets busy, foreign owner gets forbidden on cancel, valid owner cancels cleanly
    '' | Set-Content "$test/artifacts/SLOW_MODE"
    $slow=Invoke-McpTool $client 'pfkit_run' @{scenario='token';saveId=$saveA;requestKey='slow-1';owner='alice'}
    if (!$slow.ok -or $slow.data.status -ne 'running') {throw 'Slow start failed'}
    $waitTimeout=Invoke-McpTool $client 'pfkit_wait' @{runId=$slow.data.runId;timeoutSeconds=1}
    if (!$waitTimeout.ok -or !$waitTimeout.data.timedOut -or $waitTimeout.data.status -ne 'running' -or $waitTimeout.data.cancelRequested) {
        throw "Wait timeout should not cancel: $($waitTimeout|ConvertTo-Json)"
    }

    # Second concurrent MCP client
    $client2=Start-McpClient $test
    try {
        $null=Send-Mcp $client2 'initialize' @{protocolVersion='2025-03-26'}
        $busy=Invoke-McpTool $client2 'pfkit_run' @{scenario='token';saveId=$saveB;requestKey='concurrent-2';owner='bob'}
        if ($busy.ok -or $busy.error.code -ne 'busy' -or $busy.error.details.activeRunId -ne $slow.data.runId) {
            throw "Expected busy for concurrent client: $($busy|ConvertTo-Json)"
        }
        $forbid=Invoke-McpTool $client2 'pfkit_cancel' @{runId=$slow.data.runId;owner='bob'}
        if ($forbid.ok -or $forbid.error.code -ne 'forbidden') {
            throw "Expected forbidden for foreign cancel: $($forbid|ConvertTo-Json)"
        }
        if (Test-Path "$test/artifacts/scenario/$($slow.data.runId)/CANCEL") {throw 'Foreign cancel created CANCEL marker'}
    } finally { Stop-McpClient $client2 }

    # Valid owner cancels cleanly via MCP, then compare with CLI cancel
    $cancelMcp=Invoke-McpTool $client 'pfkit_cancel' @{runId=$slow.data.runId;owner='alice'}
    if (!$cancelMcp.ok -or !$cancelMcp.data.cancelRequested) {throw 'Valid owner cancel failed'}
    $cancelWait=Invoke-McpTool $client 'pfkit_wait' @{runId=$slow.data.runId;timeoutSeconds=20}
    $cancelRep=Invoke-McpTool $client 'pfkit_report' @{runId=$slow.data.runId}
    if ($cancelWait.data.status -ne 'cancelled' -or $cancelRep.data.status -ne 'cancelled') {throw "MCP cancel did not complete: $($cancelWait|ConvertTo-Json)"}

    $slowCli=Invoke-CliTool $test 'pfkit_run' @{scenario='token';saveId=$saveA;requestKey='slow-cli-1';owner='alice'}
    $null=Invoke-CliTool $test 'pfkit_cancel' @{runId=$slowCli.data.runId;owner='alice'}
    $slowCliWait=Invoke-CliTool $test 'pfkit_wait' @{runId=$slowCli.data.runId;timeoutSeconds=20}
    $slowCliRep=Invoke-CliTool $test 'pfkit_report' @{runId=$slowCli.data.runId}
    if ($slowCliRep.data.status -ne 'cancelled' -or $slowCliRep.data.error -cne $cancelRep.data.error) {throw 'Cancel CLI vs MCP mismatch'}

    # Runner unexpected death is detected (never stays running forever)
    $dying=Invoke-McpTool $client 'pfkit_run' @{scenario='token';saveId=$saveA;requestKey='dying-1';owner='alice'}
    Stop-Process -Id $dying.data.pid -Force -ErrorAction SilentlyContinue
    Start-Sleep -Milliseconds 300
    $deadStatus=Invoke-McpTool $client 'pfkit_status' @{runId=$dying.data.runId}
    if (!$deadStatus.ok -or $deadStatus.data.run.status -ne 'infrastructure_failed' -or $deadStatus.data.activeRun) {
        throw "Runner death was not reconciled: $($deadStatus|ConvertTo-Json)"
    }
    # A pending CANCEL alone is not proof that the runner stopped cleanly.
    $crash=Invoke-McpTool $client 'pfkit_run' @{scenario='token';saveId=$saveA;requestKey='crash'}
    if (!$crash.ok) {throw 'Crash fixture failed to start'}
    Stop-Process -Id $crash.data.pid -Force
    Wait-Process -Id $crash.data.pid -Timeout 5 -ErrorAction SilentlyContinue
    '' | Set-Content "$test/artifacts/scenario/$($crash.data.runId)/CANCEL"
    $afterCrash=Invoke-McpTool $client 'pfkit_wait' @{runId=$crash.data.runId;timeoutSeconds=1}
    if (!$afterCrash.data.cancelRequested -or $afterCrash.data.status -ne 'infrastructure_failed' -or
        $afterCrash.data.error -ne 'runner_exited_unexpectedly') {throw 'Crash misreported as clean cancellation'}
    Remove-Item "$test/artifacts/SLOW_MODE" -Force

    # Bridge run.json lock blocks launch without spawning runner
    '{"key":"deadbeef"}' | Set-Content "$test/artifacts/bridge/run.json"
    $bridgeBusy=Invoke-McpTool $client 'pfkit_run' @{scenario='token';saveId=$saveA;requestKey='bridge-busy-1'}
    Remove-Item "$test/artifacts/bridge/run.json" -Force
    if ($bridgeBusy.ok -or $bridgeBusy.error.code -ne 'busy') {throw 'Bridge run.json did not block launch'}

    # Path & argument guards (unknown args, traversal, junction)
    $bad1=Invoke-McpTool $client 'pfkit_run' @{scenario='token';saveId=$saveA;extraArg=1}
    $bad2=Invoke-McpTool $client 'pfkit_run' @{scenario='nope';saveId=$saveA}
    $bad3=Invoke-McpTool $client 'pfkit_run' @{scenario='token';saveId='../outside'}
    $bad4=Invoke-McpTool $client 'pfkit_report' @{runId='../../secrets'}
    if ($bad1.error.code -ne 'invalid_arguments' -or $bad2.error.code -ne 'unknown_scenario' -or
        $bad3.error.code -ne 'path_violation' -or $bad4.error.code -ne 'path_violation') {throw 'Input/path guard failed'}

    # Junction guard on artifacts/saves
    $juncRepo=Join-Path $test 'junc-repo'
    $outside=Join-Path $test 'outside-saves'
    New-Item -ItemType Directory "$juncRepo/artifacts","$juncRepo/checks",$outside | Out-Null
    New-MinimalSave "$outside/$saveA.zks" 'Outside'
    New-Item -ItemType Junction -Path "$juncRepo/artifacts/saves" -Target $outside | Out-Null
    Copy-Item "$test/checks/RunToken.ps1" "$juncRepo/checks/"
    $juncRes=Invoke-CliTool $juncRepo 'pfkit_run' @{scenario='token';saveId=$saveA}
    if ($juncRes.ok -or $juncRes.error.code -ne 'path_violation') {throw "Junction not blocked: $($juncRes|ConvertTo-Json)"}

    Remove-Item -LiteralPath "$test/artifacts/saves/$saveA.zks"
    $recovered=Invoke-McpTool $client 'pfkit_run' $request
    if (!$recovered.data.reused -or $recovered.data.runId -ne $rid) {throw 'Replay depended on deleted save'}

    if (Test-Path "$($unregisteredDir[0].FullName)/index.json") {throw 'Runner launched despite failed registry write'}
    '{}' | Set-Content -LiteralPath $registry
    $blocked=Invoke-McpTool $client 'pfkit_run' @{scenario='token';saveId=$saveB}
    if ($blocked.error.code -ne 'invalid_registry' -or (Get-Content $registry -Raw).Trim() -ne '{}') {
        throw 'Invalid registry was silently replaced'
    }
} finally {
    Stop-McpClient $client
    if (Test-Path "$test/artifacts/bridge") {
        Get-ChildItem "$test/artifacts/bridge" -Directory | ForEach-Object {
            Remove-Item -LiteralPath "$env:LOCALAPPDATA/PathfinderToolkit/WotR/$($_.Name)" -Recurse -Force -ErrorAction SilentlyContinue
        }
    }
}
'PASS MCP/CLI parity, retry after disconnect, replay, conflict, busy, cancel, crashes, registry, save and path guards'

# 2. Read-only verification against real Stage 03 artifacts in this repository
$realClient=Start-McpClient $repo
try {
    $null=Send-Mcp $realClient 'initialize' @{protocolVersion='2025-03-26'}
    $st=Invoke-McpTool $realClient 'pfkit_status' @{}
    if (!$st.ok -or $st.data.bridgeActive) {throw 'Unexpected live bridge state'}
    $lst=Invoke-McpTool $realClient 'pfkit_list' @{limit=50;offset=0}
    if (!$lst.ok) {throw 'Failed to list saves'}
    $checked=0

    foreach ($case in @(
        @('fad98e14850c420a9bed6ae418c29288','passed',1,$null),
        @('e4dad693da1c46a8aaa7f063f8c81691','assertion_failed',2,1),
        @('65da9a2fdf05444d8bf24d46ca4e5df0','cancelled',1,$null)
    )) {
        if (!(Test-Path "$repo/artifacts/scenario/$($case[0])/index.json")) {continue}
        $mRep=Invoke-McpTool $realClient 'pfkit_report' @{runId=$case[0]}
        $cRep=Invoke-CliTool $repo 'pfkit_report' @{runId=$case[0]}
        $mJson=$mRep | ConvertTo-Json -Depth 12 -Compress
        $cJson=$cRep | ConvertTo-Json -Depth 12 -Compress
        if (!$mRep.ok -or $mRep.data.status -ne $case[1] -or $mRep.data.expected -ne $case[2] -or $mJson -cne $cJson) {
            throw "Real artifact parity mismatch for $($case[0])"
        }
        if ($null -ne $case[3] -and $mRep.data.actual -ne $case[3]) {throw "Real artifact actual mismatch for $($case[0])"}
        if ($mJson.Length -gt 8192) {throw "Report payload too large ($($mJson.Length) chars) for $($case[0])"}
        $checked++
    }
} finally {
    Stop-McpClient $realClient
}
"Checked $checked local Stage 03 reports for compactness and MCP/CLI parity"

# 3. Verify McpConfig.ps1 install, protocol verify, existing server preservation, and exact SHA256 restore on a temporary config
$cfgTest = Join-Path $repo "artifacts/mcp-tests/cfg-$([guid]::NewGuid().ToString('N'))"
New-Item -ItemType Directory "$cfgTest/backup" | Out-Null
$tmpCfg = Join-Path $cfgTest 'mcp_config.json'
'{"mcpServers":{"existing":{"command":"echo","args":["keep"]}}}' | Set-Content -LiteralPath $tmpCfg -Encoding utf8NoBOM
$origHash = (Get-FileHash -LiteralPath $tmpCfg).Hash
$installed = & "$PSScriptRoot/McpConfig.ps1" install -ConfigPath $tmpCfg -BackupDir "$cfgTest/backup" -McpDll $mcpDll
$parsedCfg = Get-Content -LiteralPath $tmpCfg -Raw | ConvertFrom-Json -AsHashtable
if ($installed.protocolVersion -ne '2025-03-26' -or $installed.tools.Count -ne $toolNames.Count -or
    (Compare-Object $toolNames $installed.tools) -or
    !$parsedCfg.mcpServers.Contains('existing') -or !$parsedCfg.mcpServers.Contains('pathfinder-toolkit')) {
    throw 'McpConfig install/verify did not preserve existing entry or protocol check failed'
}
$null = & "$PSScriptRoot/McpConfig.ps1" restore -ConfigPath $tmpCfg -BackupDir "$cfgTest/backup" -McpDll $mcpDll
if ((Get-FileHash -LiteralPath $tmpCfg).Hash -cne $origHash) { throw 'McpConfig restore hash mismatch' }
$otherCfg=Join-Path $cfgTest 'other.json'
'{"mcpServers":{}}' | Set-Content -LiteralPath $otherCfg
try {
    & "$PSScriptRoot/McpConfig.ps1" restore -ConfigPath $otherCfg -BackupDir "$cfgTest/backup"
    throw 'Unrelated backup accepted'
} catch { if ($_.Exception.Message -notlike 'Backup belongs*') { throw } }
$null = & "$PSScriptRoot/McpConfig.ps1" install -ConfigPath $tmpCfg -BackupDir "$cfgTest/backup" -McpDll $mcpDll
$parsedCfg.mcpServers.newServer=@{command='echo'}
$parsedCfg | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $tmpCfg
$changedHash=(Get-FileHash -LiteralPath $tmpCfg).Hash
foreach ($action in 'install','restore') {
    try {
        & "$PSScriptRoot/McpConfig.ps1" $action -ConfigPath $tmpCfg -BackupDir "$cfgTest/backup" -McpDll $mcpDll
        throw 'Newer configuration overwritten'
    } catch { if ($_.Exception.Message -notlike 'Config changed since backup*') { throw } }
    if ((Get-FileHash -LiteralPath $tmpCfg).Hash -cne $changedHash) { throw 'Config conflict changed file' }
}
'PASS McpConfig install, protocol verify, preservation, byte-exact restore and conflict guards'

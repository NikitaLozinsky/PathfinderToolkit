# Only read completed, local Bridge journals. Keep private data out of the release archive.
function Get-LogExceptions($Folder) {
    foreach ($file in 'Player.log','GameLogFull.txt','Log.txt') {
        $lines=[IO.File]::ReadAllLines("$Folder/$file")
        for ($i=0;$i -lt $lines.Length;$i++) {
            $line=$lines[$i]
            if ($line -match '^(?:\[[^\]]+\]\s*:?\s*)*(?:[\w.]*Exception\b|SAVINGERROR|\[?Pathfinder(?:Token|Bridge)\]?.*(?:\[Error\]|Exception))') {
                $message=$line -replace '^\[[\d.,]+ - ([^\]]+)\]', '[$1]'
                $frame=''
                for ($j=$i+1;$j -lt [Math]::Min($i+6,$lines.Length);$j++) {
                    $candidate=$lines[$j].Trim() -replace ' <[a-f0-9]+>:\d+',''
                    if (!$candidate) {break}
                    $frame=$candidate
                    if ($candidate -notmatch 'Owlcat\.Runtime\.Core\.Logging\.Logger\.Log') {break}
                }
                "$file $message $frame"
            }
        }
    }
}
function Get-SessionEvidence($Dir,$Phase,$InputId) {
    $key=Get-Content "$Dir/$Phase.key" -Raw
    $key=$key.Trim()
    if ($key -cnotmatch '^[a-f0-9]{32}$') {throw 'Invalid session key'}
    $folder="$(Split-Path $PSScriptRoot)/artifacts/bridge/$key"
    $session=Get-Content "$folder/run.json" -Raw|ConvertFrom-Json
    if ($session.key -ne $key -or $session.saveId -cne $InputId -or
        (Test-Path "$folder/changed.csv") -or
        (Get-Content "$folder/cloud-before.json" -Raw) -cne (Get-Content "$folder/cloud-after.json" -Raw)) {
        throw "Session or restoration mismatch $Phase"
    }
    if ((Get-FileHash "$env:LOCALAPPDATA/PathfinderToolkit/WotR/$key/Manual_1_PFKIT.zks").Hash -cne $InputId) {
        throw "Profile source changed $Phase"
    }
    $logs=@{}
    foreach ($file in 'events.jsonl','Log.txt','Player.log','GameLogFull.txt','delta.csv') {
        $logs[$file]=[IO.Path]::GetRelativePath($Dir,"$folder/$file").Replace('\','/')
        if (!(Test-Path "$Dir/$($logs[$file])")) {throw "Missing log $file"}
    }
    $exceptions=@(Get-LogExceptions $folder)
    [ordered]@{phase=$Phase;key=$key;pid=$session.process;input=$InputId;logs=$logs;exceptions=$exceptions}
}
function Export-TokenPackage($Dir,$Build) {
    $source="$(Split-Path $PSScriptRoot)/artifacts/token/$($Build.attempt)/package"
    $zip=[IO.Compression.ZipFile]::Open("$Dir/PathfinderToken.zip",'Create')
    try {
        foreach ($name in 'Info.json','PathfinderToken.dll') {
            [void][IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip,"$source/$name","PathfinderToken/$name")
        }
    } finally {$zip.Dispose()}
    $zip=[IO.Compression.ZipFile]::OpenRead("$Dir/PathfinderToken.zip")
    try {
        if ($zip.Entries.Count -ne 2) {throw 'Unexpected package entries'}
        foreach ($name in 'Info.json','PathfinderToken.dll') {
            $stream=$zip.GetEntry("PathfinderToken/$name").Open()
            try {$hash=(Get-FileHash -InputStream $stream).Hash} finally {$stream.Dispose()}
            $expected=if ($name -eq 'Info.json') {$Build.infoSha256} else {$Build.dllSha256}
            if ($hash -cne $expected) {throw "Archive mismatch $name"}
        }
    } finally {$zip.Dispose()}
}
function Test-NegativeCase($Observation) {
    $case=[ordered]@{expected=2;actual=$Observation.tokenCount;status='unexpected_pass'}
    try { Assert-TokenCount $Observation $case.expected }
    catch {
        if ($_.Exception.Message -cne 'ASSERT count expected=2 actual=1') {throw}
        $case.status='assertion_failed'
        $case.message=$_.Exception.Message
    }
    if ($case.status -eq 'unexpected_pass') {throw 'ASSERT negative case was accepted'}
    $case
}

function Complete-Scenario($Dir,$Report,$Build,$SourceId) {
    $result=(Get-Content "$Dir/result.id" -Raw).Trim()
    if ($result -cnotmatch '^[0-9A-F]{64}$' -or $result -eq $SourceId) {throw 'Invalid test result'}
    $Report.resultSave=$result
    $Report.sessions=@(
        Get-SessionEvidence $Dir control $SourceId
        Get-SessionEvidence $Dir grant $SourceId
        Get-SessionEvidence $Dir reload $result
    )
    if (($Report.sessions.key|Sort-Object -Unique).Count -ne 3) {throw 'Cold restart missing'}
    $Report.checks=@()
    foreach ($step in 'control','initial','granted','repeated','reload','persisted') {
        $r=Get-Content "$Dir/$step.json" -Raw|ConvertFrom-Json
        $count=if ($step -in 'control','initial') {0} else {1}
        $Report.checks+=[ordered]@{step=$step;expected=$count;actual=$r.tokenCount;stacks=$r.tokenStacks
            ru=$r.tokenRu;en=$r.tokenEn;locale=$r.tokenLocale;restored=$r.localeRestored;icon=$r.tokenIcon}
        Assert-TokenCount $r $count
        if ($step -eq 'control') {$locale=$r.tokenLocale}
        elseif ($r.tokenMvid -ne $Build.mvid -or $r.tokenLocale -ne $locale -or !$r.localeRestored) {
            throw "ASSERT locale or build changed $step"
        }
    }
    $Report.negative=Test-NegativeCase $r
    $Report.negative|ConvertTo-Json|Set-Content "$Dir/negative.json"
    $Report.newExceptions=@()
    foreach ($run in $Report.sessions[1..2]) {
        $background=[Collections.Generic.List[string]]::new()
        foreach ($line in $Report.sessions[0].exceptions) {$background.Add($line)}
        foreach ($line in $run.exceptions) {
            if (!$background.Remove($line)) {$Report.newExceptions+="$($run.phase) $line"}
        }
    }
    if ($Report.newExceptions.Count) {throw 'ASSERT new exceptions, see report.json'}
    if (!(Test-Path "$Dir/inventory.png")) {throw 'Missing screenshot'}
    Export-TokenPackage $Dir $Build
    $Report.packageHash=(Get-FileHash "$Dir/PathfinderToken.zip").Hash
}
function Write-ScenarioReport($Dir,$Report) {
    $Report|ConvertTo-Json -Depth 10|Set-Content "$Dir/report.json"
    $m=Get-Content "$Dir/report.json" -Raw|ConvertFrom-Json
    $lines=@("# PathfinderToken · $($m.status)",'', "Запуск $($m.id) · $($m.seconds) с · [JSON](report.json)",'')
    if ($m.validation) {
        $v=$m.validation
        $lines+="Профиль $($v.profile) v$($v.version) · шаг $($v.step) · очистка $($m.cleanup)"
        if ($m.build) {$lines+="DLL SHA-256 $($m.build.dllSha256) · MVID $($m.build.mvid)"}
        if ($v.static) {$lines+="[Статическая проверка](static.json) · $($v.static)"}
        foreach ($item in $v.sessions) {
            $lines+="[$($item.phase)]($($item.phase).logs.json) · новых групп $($item.newGroups) · MVID $($item.loadedMvid)"
        }
    }
    if ($m.plan) {$lines+="[План и исходники]($($m.plan))"}
    foreach ($phase in 'control','grant','reload') {
        $journal=$m."$($phase)Journal"
        if ($journal -and (Test-Path "$Dir/$journal/events.jsonl")) {$lines+="[$phase · события]($($journal)events.jsonl)"}
    }
    if ($m.error) {$lines+=$m.error}
    if ($m.checks) {
        $lines+=@('| Проверка | Ожидалось | Получено | Стопки | ruRU | enGB |','|---|---:|---:|---|---|---|')
        foreach ($c in $m.checks) {
            $lines+="| [$($c.step)]($($c.step).json) | $($c.expected) | $($c.actual) | $($c.stacks.Count) | $($c.ru -join ' · ') | $($c.en -join ' · ') |"
        }
    }
    if ($m.negative) {$lines+=@('',"[Отрицательная проверка](negative.json) · ожидалось $($m.negative.expected), получено $($m.negative.actual) · $($m.negative.status)")}
    if ($m.sessions) {
        $lines+=@('',"Новых исключений — $($m.newExceptions.Count).")
        foreach ($s in $m.sessions) {
            $links=foreach ($l in $s.logs.psobject.Properties) {"[$($l.Name)]($($l.Value))"}
            $lines+=@('',"**$($s.phase)** · PID $($s.pid) · исключений $($s.exceptions.Count) · $($links -join ' · ')")
        }
    }
    if ($m.packageHash) {$lines+=@('','[Тестовый пакет](PathfinderToken.zip) · Регистрация только в тестовом профиле.')}
    if (Test-Path "$Dir/inventory.png") {$lines+=@('','![Инвентарь](inventory.png)')}
    $lines|Set-Content "$Dir/report.md"
}

function Get-TokenDiagnostics($Report, [ValidateSet(1,2)][int]$Session=1) {
    $keys = @($Report.sessions[0].key, $Report.sessions[$Session].key)
    foreach ($key in $keys) {
        if ($key -cnotmatch '^[a-f0-9]{32}$') {throw 'Invalid session key'}
    }
    $root = Split-Path $PSScriptRoot
    $result = py -B "$root/src/Metadata/logcheck.py" WOTR "$root/artifacts/bridge/$($keys[1])" --baseline "$root/artifacts/bridge/$($keys[0])"
    if ($LASTEXITCODE) {throw 'Session diagnostics failed'}
    $result | ConvertFrom-Json -Depth 16
}

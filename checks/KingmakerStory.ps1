param(
    [Parameter(Mandatory)][ValidatePattern('^[A-F0-9]{64}\z')][string]$SaveId,
    [Parameter(Mandatory)][ValidateSet('Pair','Blocked','Varnhold','MissingDlc','Farewell','Flirt','Decline','SecretRefusal')][string]$Mode,
    [string]$CancelFile
)
$ErrorActionPreference='Stop'
. "$PSScriptRoot/KingmakerSession.ps1"
. "$PSScriptRoot/KingmakerWalk.ps1"
$dir=Join-Path (Split-Path $PSScriptRoot) "artifacts/kingmaker/story/$([guid]::NewGuid().ToString('N'))"
Assert-LocalFolder $dir
New-Item -ItemType Directory $dir|Out-Null
Write-Host "Evidence: $dir"
function Save-Evidence($Name,$Data) {
    $Data|ConvertTo-Json -Depth 16|Set-Content "$dir/$Name.json"
}
if ($Mode -eq 'Blocked') {
    $blocked=Invoke-KmSession $SaveId story -Play {Invoke-KmWalk Blocked}
    Save-Evidence blocked $blocked
    "PASS Kingmaker refusal $($blocked.key)"
    return
}
if ($Mode -in 'Varnhold','MissingDlc') {
    $source=Read-KmSlot "$kmLibrary/$SaveId.zks" -Campaign Varnhold -Story
    if ($source.id -cne $SaveId) {throw 'Varnhold source mismatch'}
    if ($Mode -eq 'MissingDlc') {
        # Only the test copy requires an impossible extra DLC. ListForSaves excludes DlcType.None.
        $test="$dir/negative.zks"
        [IO.File]::Copy("$kmLibrary/$SaveId.zks",$test)
        $zip=[IO.Compression.ZipFile]::Open($test,'Update')
        try {
            $header=Read-SlotJson $zip header.json 2097152
            $header.DLC=@($header.DLC)+@('None')
            $zip.GetEntry('header.json').Delete()
            $writer=[IO.StreamWriter]::new($zip.CreateEntry('header.json').Open())
            try {$writer.Write(($header|ConvertTo-Json -Depth 64 -Compress))} finally {$writer.Dispose()}
        } finally {$zip.Dispose()}
        $labId=[guid]::NewGuid().ToString('N')
        $kmLibrary=Join-Path (Split-Path $dir) "lab-$labId/copies"
        $testCopy=Import-KmSlot $test -Story -Campaign Varnhold
        if ($testCopy.id -ceq $SaveId) {throw 'No negative control'}
        $blocked=Invoke-KmSession $testCopy.id missingDlc -Campaign Varnhold -LabId $labId
        Save-Evidence missing $blocked
        "PASS Kingmaker missing DLC refused $($blocked.key)"
        return
    }
    $values='4c35ae51266457148b9ec33dd0bd73d4','9a0acf0266cf22d4b8ee50b97ed57401','4bb842c4dcffa5c4c8bcb834062cf46d'
    $answers='338bb9edd0de320499926e158b4094ed','ef3ad5e9c8b2a354986595ed280bef1a','3af16e4119c908646b03764fe1ab09d2','4591bfd8de357ca4c8691f1a82f5cca2'
    $probe={
        $state=Get-KmFacts ($values+$answers) ''
        foreach ($id in $answers) {
            if ($state.facts.$id -ne ($id -in $source.answers) -or $state.facts.$id -ne ($id -in $slot.answers)) {
                throw "DLC history mismatch $id"
            }
        }
        foreach ($id in $values) {
            if ($state.facts.$id -ne $source.flags[$id] -or $state.facts.$id -ne $slot.flags[$id]) {throw "DLC value mismatch $id"}
        }
        if ($source.hero -ne $slot.hero -or $source.area -ne $slot.area -or $slot.gameId -ne $source.gameId -or
            !($answers|Where-Object {$_ -in $slot.answers})) {throw 'Expected a Varnhold decision and same general'}
        $state
    }
    $r=Invoke-KmSession $SaveId story -Play $probe -WriteResult -Campaign Varnhold
    Save-Evidence varn $r
    $after=Invoke-KmSession $r.output story -Play $probe -Campaign Varnhold
    if ($r.pid -eq $after.pid) {throw 'No cold reload'}
    Save-Evidence varnCold $after
    "PASS Varnhold $($r.key) $($r.output) $($after.key)"
    return
}
$branches=@{}
$choices=if ($Mode -eq 'Pair') {'Farewell','Flirt'} else {$Mode}
foreach ($choice in $choices) {
    $r=Invoke-KmSession $SaveId story -Play {Invoke-KmWalk $choice} -WriteResult -Interrupt:($choice -eq 'Farewell')
    Save-Evidence $choice $r
    if ($choice -in 'Farewell','Flirt') {
        $after=Invoke-KmSession $r.output story -Play {Invoke-KmFollowup ($choice -eq 'Flirt')}
        Save-Evidence "$choice-reload" $after
        $branches[$choice]=@($r.key,$after.key)
    } else {
        $picked=@($r.observation.decisions.selected)
        $after=Invoke-KmSession $r.output story -Play {
            $state=Get-KmFacts ($walkCounter+$picked) ''
            if (@($walkCounter|Where-Object {$state.facts.$_ -ne -1 -or $slot.flags[$_] -ne -1}).Count -or
                @($picked|Where-Object {!$state.facts.$_ -or $_ -notin $slot.answers}).Count -or
                $walkSecret -in $slot.answers) {throw "Unconfirmed refusal after reload: $choice"}
            $state
        }
        if ($after.key -ceq $r.key -or $after.pid -eq $r.pid) {throw 'Expected a new process'}
        Save-Evidence "$choice-reload" $after
    }
}
if ($Mode -eq 'Pair') {
    $pair=Compare-KmWalk $SaveId $branches.Flirt[0] $branches.Flirt[1] $branches.Farewell[0] $branches.Farewell[1]
    Save-Evidence pair $pair
}
"PASS Kingmaker $Mode $dir"

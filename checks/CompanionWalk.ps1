# Inspect a real walk cycle on an isolated save. The coordinates default to the prologue cave.
param(
    [Parameter(Mandatory)][string]$SaveId,
    [Parameter(Mandatory)][string]$Package,
    [Parameter(Mandatory)][string]$ExpectedInstance,
    [string]$Manifest="$PSScriptRoot/../recipes/lantern/LanternWarden.companion.json",
    [float[]]$Target=@(117.6,39.6,148.0),
    [ValidateSet('walk')][string]$Step='walk'
)
$ErrorActionPreference='Stop'
$root=Split-Path $Manifest
$data=Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json
$assets=Get-Content -LiteralPath (Join-Path $root $data.assets) -Raw | ConvertFrom-Json
$config=Get-Content -LiteralPath "$Package/Compatibility.json" -Raw|ConvertFrom-Json
$part=$assets.wear | Where-Object socket -ceq 'skin' | Select-Object -First 1
if (!$part -or $Target.Count -ne 3) {throw 'Expected a worn skin and x,y,z'}
$name=$config.id+'_'+$part.model
& "$PSScriptRoot/CompanionRun.ps1" -SaveId $SaveId -Package $Package -Scenario {
    $actor=(Read-Game party_state).roster | Where-Object originalGuid -ceq $config.guids.Companion
    if (!$actor.travelling -or $actor.instance -cne $ExpectedInstance) {throw 'Wrong companion'}
    $actor.instance | Set-Content "$case/instance.id"
    Save-ModelPreview $actor @(0,90,180)
    $walk=Invoke-GameAction model_walk @{instance=$actor.instance;angle=140;x=$Target[0];y=$Target[1];z=$Target[2]}
    $walk | ConvertTo-Json -Depth 7 | Set-Content "$case/walk.json"
    if ($walk.frames.Count -lt 2 -or $walk.path.Count -lt 4 -or $walk.remaining -gt 0.6) {throw 'Insufficient movement'}
    $i=0
    $poses=foreach ($frame in $walk.frames) {
        foreach ($file in $frame.files) {
            Copy-Item -LiteralPath $file -Destination "$case/walk-$i$([IO.Path]::GetExtension($file))"
        }
        $shot=Get-Content -LiteralPath "$case/walk-$i.json" -Raw | ConvertFrom-Json
        $skin=$shot.rigs | Where-Object name -ceq $name
        $hosts=if ($part.replace) {$shot.hiddenRigs} else {$shot.rigs}
        $body=$hosts | Where-Object name -cne $name | Sort-Object {$_.bones.Count} -Descending | Select-Object -First 1
        if ($part.replace -and $body.name -cin $shot.meshes) {throw "Original skin still visible at $i"}
        $geo=$shot.geometry | Where-Object name -ceq $name
        if (!$shot.studio -or !$shot.clip -or $shot.instance -cne $ExpectedInstance -or $shot.visible -lt 1000 -or
            !$body -or !$skin -or !$geo -or $skin.root -cne $body.root -or $skin.bones.Count -lt 2 -or
            $geo.materials.supported -contains $false) {throw "Incomplete rig at $i"}
        foreach ($bone in $skin.bones) {
            $match=$body.bones | Where-Object name -ceq $bone.name
            if (@($match).Count -ne 1) {throw "Unmapped bone $($bone.name)"}
            foreach ($field in 'rest','live') {
                for ($j=0;$j -lt 3;$j++) {
                    if ([math]::Abs($bone.$field[$j]-$match.$field[$j]) -gt 0.001) {throw "Bone drift $($bone.name)"}
                }
            }
        }
        Write-Host "Pose $i clip=$($shot.clip) frame=$($shot.frame) bones=$($skin.bones.Count)"
        "$($skin.min -join ',')/$($skin.max -join ',')"
        $i++
    }
    if (@($poses | Sort-Object -Unique).Count -lt 2) {throw 'No deformation observed'}
}

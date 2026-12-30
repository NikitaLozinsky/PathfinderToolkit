# Launch ordinary WotR through Steam. The verifier has no bridge, network or command interface.
param(
    [Parameter(Mandatory)][string]$SaveId,
    [Parameter(Mandatory)][string]$Package,
    [string]$Manifest="$PSScriptRoot/../recipes/lantern/LanternWarden.companion.json",
    [ValidateSet('hire','reload')][string]$Step='hire',
    [switch]$CleanPlayer,
    [string]$PartnerPackage,
    [string]$ExpectedInstance
)
$ErrorActionPreference='Stop'
$data=Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json
$registry=Get-Content -LiteralPath (Join-Path (Split-Path $Manifest) $data.registry) -Raw | ConvertFrom-Json
$ids=@{}
foreach ($node in $registry.objects) {$ids[$node.key]=$node.guid}
if ((Get-Content -LiteralPath "$Package/Info.json" -Raw | ConvertFrom-Json).Id -cne $registry.owner -or
    ($Step -eq 'reload' -and !$ExpectedInstance)) {throw 'Wrong package or missing ID'}
$witness=@{step=$Step;unit=$ids.Companion;npc=$ids.MeetingNpc;dialog=$ids.Dialog;cue=$ids.Greeting;choice=$ids.Join;expected=$ExpectedInstance}
$packages=@($Package)
if ($PartnerPackage) {$packages+=$PartnerPackage}
& "$PSScriptRoot/CompanionRun.ps1" -SaveId $SaveId -Package $packages -CleanPlayer:$CleanPlayer -PlayerWitness $witness -Scenario {
    $proof.instance | Set-Content "$case/instance.id"
    Write-Host "Verified $Step with $($proof.instance) without Bridge"
    if ($Step -eq 'hire') {Import-GameCopy $proof.detail}
    elseif ($proof.instance -cne $ExpectedInstance) {throw 'Wrong identity'}
}

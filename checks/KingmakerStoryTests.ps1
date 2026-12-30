$ErrorActionPreference='Stop'
. "$PSScriptRoot/KingmakerWalk.ps1"
$f=@{$walkFlag=0;$walkStart=$false;$walkBlock=$false;$diskObjective='Completed'}
$s=@{facts=$f;activeZones=1;inside=$false;distance=10}
if ((Get-KmWalkEligibility $s) -ne 'unknown') {throw 'Missing counter is not proof of refusal'}
$f[$walkCounter[0]]=19
if ((Get-KmWalkEligibility $s) -ne 'waiting') {throw 'Threshold'}
$f[$walkCounter[0]]=20
if ((Get-KmWalkEligibility $s) -ne 'ready') {throw 'Unlocked zero flag or threshold'}
$s.activeZones=0
if ((Get-KmWalkEligibility $s) -ne 'waiting') {throw 'Inactive zone'}
$f[$walkCounter[0]]=-1
if ((Get-KmWalkEligibility $s) -ne 'blocked') {throw 'Locked romance'}
$context=@{active=$true;dialog=$walkDialog;cue='cue';lists=@($walkSecondList)}
$choice=$context+@{kind='choice';frame=3;answer=$walkFlirt;seq=3}
$event=@{frame=2;command='dialog_select';control=(($context+@{status='ok';answers=@(
    @{guid=$walkFlirt;available=$true},@{guid=$walkLeave;available=$true})})|ConvertTo-Json -Depth 5)}
$proof=Assert-KmChoice $choice $event $walkSecondList $walkFlirt $walkLeave
if ($proof.selected -ne $walkFlirt) {throw 'Pending choice'}
foreach ($negative in 'missing','wrongList','unavailable','visible','wrongBase') {
    try {
        switch ($negative) {
            missing {Assert-KmChoice @() $event $walkSecondList $walkFlirt $walkLeave}
            wrongList {Assert-KmChoice $choice $event $walkFirstList $walkFlirt $walkLeave}
            unavailable {Assert-KmChoice $choice $event $walkSecondList $walkFlirt $walkInvite}
            visible {Assert-KmChoice $choice $event $walkSecondList $walkFlirt $walkLeave -Hidden}
            wrongBase {
                $work=Join-Path (Split-Path $PSScriptRoot) "artifacts/save-tests/$([guid]::NewGuid().ToString('N'))"
                $a='1'*32;$b='2'*32
                foreach ($key in $a,$b) {
                    New-Item -ItemType Directory "$work/$key"|Out-Null
                    @{key=$key;saveId=('A'*64);kmStory=$true;kmCampaign='None';process=$key}|ConvertTo-Json|Set-Content "$work/$key/run.json"
                }
                Confirm-KmBranch ('B'*64) $a $b $true
            }
        }
        throw "Accepted invalid proof $negative"
    } catch {
        if ($_.Exception.Message -notmatch '^(Missing or wrong choice|Unconfirmed alternatives|Wrong base or reload)') {throw}
    }
}
'PASS Kingmaker walk, negative evidence and base substitution'

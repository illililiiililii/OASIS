# Offline radio trigger checks. No WinRT, playback, audio or USB required.
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot '..\tools\oasis92_sink.ps1')
function Test-OasisExample([double[]]$Values,[bool]$Expected){
    $items=@(foreach($v in $Values){
        $counter=[PSCustomObject]@{Current=$v}
        $counter | Add-Member -MemberType ScriptMethod -Name NextValue -Value {return $this.Current}
        $counter
    })
    if((Test-OasisRadioStream $items) -ne $Expected){throw 'Unexpected stream decision'}
}
Test-OasisExample @(0,0,1,0) $false
Test-OasisExample @(41725,0,1,0) $true
Test-OasisExample @(41725,0,2,0) $false
Test-OasisExample @(42000,1,1,0) $false
Test-OasisExample @(42000,0,1,1) $false
Test-OasisExample @(42000,0,1) $false
Test-OasisExample @(11999,0,1,0) $false
Test-OasisExample @(100001,0,1,0) $false
Test-OasisExample @([double]::NaN,0,1,0) $false
Test-OasisExample @([double]::PositiveInfinity,0,1,0) $false
if(Test-OasisRadioStream @()){throw 'Empty counters'}
Write-Output '11 radio checks passed'

# Windows PowerShell owner validation. No Bluetooth, USB or ADB calls.
$ErrorActionPreference='Stop'
. "$PSScriptRoot\..\tools\oasis93_owner.ps1"
$record=[pscustomobject]@{ProcessId=349;CommandLine='"C:\fixture\pythonw.exe" -B -W ignore tools/oasis90_drive.py bt-status'}
function Get-CimInstance {
    [CmdletBinding()]
    param([string]$ClassName,[string]$Filter)
    if ($ClassName -ne 'Win32_Process' -or $Filter -ne 'ProcessId=349'){throw 'unexpected process request'}
    return $record
}
$p=[pscustomobject]@{ProcessName='pythonw';Id=349;HasExited=$false;MainWindowTitle=''}
$script:checks=0
function Assert-OasisOwner93([bool]$open,[bool]$sound){
    if ((Test-OasisBtDesktop -Process $p) -ne $open -or
        (Test-OasisBtDesktop -Process $p -SoundOnly) -ne $sound){throw 'owner policy mismatch'}
    $script:checks+=2
}
$p.MainWindowTitle='OASIS 90 AA s BT a USB b PC50'
Assert-OasisOwner93 $true $true
$p.MainWindowTitle='OASIS 90 PC50 standby'
Assert-OasisOwner93 $true $false
$p.MainWindowTitle='OASIS 90 PC52 standby'
Assert-OasisOwner93 $true $false
$p.MainWindowTitle='OASIS 90 AA s BT a USB b PC52 active'
Assert-OasisOwner93 $true $true
$good=$record.CommandLine
foreach ($bad in @('bt-guide','bt-status extra','bt-status-test','enhanced')){
    $record.CommandLine=$good.Replace('bt-status',$bad)
    Assert-OasisOwner93 $false $false
}
$record.CommandLine=$good.Replace('tools/','some-tools/')
Assert-OasisOwner93 $false $false
$record.CommandLine='pythonw.exe -B "D:\fixture\tools\oasis90_drive.py" bt-status'
Assert-OasisOwner93 $true $true
$record.ProcessId=350
Assert-OasisOwner93 $false $false
$record.ProcessId=349
$p.HasExited=$true
Assert-OasisOwner93 $false $false
$p.HasExited=$false
$p.ProcessName='other'
Assert-OasisOwner93 $false $false
$p.ProcessName='pythonw'
$p.MainWindowTitle='OASIS 90 AA s BT a USB b PC520 active'
Assert-OasisOwner93 $false $false
Write-Output "receiver owner $checks passed"

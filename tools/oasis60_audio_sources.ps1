# Local Windows A2DP receiver preflight. Does not pair, connect, or change volume.
[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
if ($PSVersionTable.PSEdition -ne 'Desktop') {
    throw 'Run in Windows PowerShell 5.1 for Windows Runtime support.'
}
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$selector=[Windows.Media.Audio.AudioPlaybackConnection,Windows.Media.Audio,ContentType=WindowsRuntime]::GetDeviceSelector()
$di=[Windows.Devices.Enumeration.DeviceInformation,Windows.Devices.Enumeration,ContentType=WindowsRuntime]
function Wait-OasisAudioEnumeration($op,$typ){
 $asTask=([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {$_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and $_.GetGenericArguments().Count -eq 1})[0]
 $task=$asTask.MakeGenericMethod($typ).Invoke($null,@($op))
 if(!$task.Wait(8000)){throw 'timeout'}
 return $task.Result
}
$found=@(Wait-OasisAudioEnumeration ($di::FindAllAsync($selector)) ([Windows.Devices.Enumeration.DeviceInformationCollection,Windows.Devices.Enumeration,ContentType=WindowsRuntime]))
# DeviceInterface.Pairing is not the Bluetooth association endpoint.
# Correlate a local SNK interface with the paired classic device inventory.
# No device address or name leaves this process. Never infer authorization.
$classic=[Windows.Devices.Bluetooth.BluetoothDevice,Windows.Devices.Bluetooth,ContentType=WindowsRuntime]
$peers=@(Wait-OasisAudioEnumeration ($di::FindAllAsync($classic::GetDeviceSelectorFromPairingState($true))) ([Windows.Devices.Enumeration.DeviceInformationCollection,Windows.Devices.Enumeration,ContentType=WindowsRuntime]))
$matched=0
foreach($endpoint in $found){
    if(!$endpoint.IsEnabled -or $endpoint.Id -notmatch '&([0-9A-F]{12})_[0-9A-F]+#.*\\SNK$'){continue}
    $suffix=$Matches[1]
    $links=@($peers | Where-Object {
        $_.Id.Replace(':','').EndsWith($suffix,[StringComparison]::OrdinalIgnoreCase)
    })
    if($links.Count -eq 1){$matched++}
}
# A friendly name cannot establish which phone is authorized. Output aggregate counts only.
[pscustomobject]@{
    Enumerated = $found.Count
    UniquePairedClassicMatches = $matched
    Enabled = @($found | Where-Object { $_.IsEnabled }).Count
    EnabledAndPaired = @($found | Where-Object { $_.IsEnabled -and $_.Pairing.IsPaired }).Count
}

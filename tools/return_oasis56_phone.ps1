# Local test PC only, run once AFTER stopping the CE phone trial. No automatic loop.
[CmdletBinding()]
param([switch]$ReturnToMtp)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
$kit = Join-Path $PSScriptRoot '../../Workspace/work/renew-26-rear-nav-check/android-usb-tools'
$adb = Join-Path $kit 'adb.exe'
function Get-OasisMode56 {
    $devices = @(Get-PnpDevice -PresentOnly | Where-Object {
        $_.InstanceId -match '^USB\\VID_(18D1&PID_2D01|04E8&PID_6860)\\'
    })
    if ($devices.Count -ne 1 -or $devices[0].Status -ne 'OK' -or $devices[0].FriendlyName -notlike 'SAMSUNG*') {
        throw 'Expected one healthy Samsung USB parent'
    }
    if ($devices[0].InstanceId -like 'USB\VID_04E8*') { return 'normal' }
    return 'accessory'
}
$mode = Get-OasisMode56
if (!$ReturnToMtp -or $mode -eq 'normal') { $mode; return }
if (Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object {
    $_.CommandLine -match 'oasis\S*live\S*\.py|--samsung|--phone\b'
}) { throw 'Stop the guest test before switching mode' }
if ([Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners().Port -contains 5056) {
    throw 'Private ADB server port busy'
}
$pins = @{
    'adb.exe'='BAE5CE98846B19CAA74A34900850CAA8B21D01976932B2AD83BAEB5DE5651AEE'
    'AdbWinApi.dll'='ED20ABFB8B423029A2278D3947C1A1235774AFD1B0E0E08405591E6F1D237A49'
    'AdbWinUsbApi.dll'='AC658211AC7991CE581F4F2EFFF86358ABDCA8EB1BC0F38D7686CBF4215F7C1F'
}
foreach ($name in $pins.Keys) {
    if ((Get-FileHash -LiteralPath (Join-Path $kit $name)).Hash -ne $pins[$name]) { throw 'ADB kit mismatch' }
}
& $adb -P 5056 start-server
if ($LASTEXITCODE) { throw 'Private ADB server failed' }
try {
    Start-Sleep -Seconds 2
    $maker = & $adb -P 5056 -d shell getprop ro.product.manufacturer
    if ($LASTEXITCODE -or $maker -ne 'samsung') { throw 'Single authorized Samsung required' }
    $function = & $adb -P 5056 -d shell svc usb getFunctions 2>&1
    if ($LASTEXITCODE -or [string]$function -ne 'accessory') { throw 'Unexpected USB functions' }
    & $adb -P 5056 -d shell svc usb setFunctions mtp
    # adbd may disconnect before returning a command status. Verify enumeration.
    Start-Sleep -Seconds 4
} finally {
    & $adb -P 5056 kill-server
}
if ((Get-OasisMode56) -ne 'normal') { throw 'MTP not verified. Stop and request physical reconnection.' }
'normal'

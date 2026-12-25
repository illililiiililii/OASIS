# Local inventory only. No port opens, device reset, USB mode switch or user identifiers.
[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$legacy = & "$PSScriptRoot/oasis77_link.ps1" | ConvertFrom-Json
$nodes = @(Get-PnpDevice -PresentOnly)
$roots = @($nodes | Where-Object { $_.InstanceId -match '^USB\\VID_[0-9A-F]{4}&PID_[0-9A-F]{4}\\' })
$ftdi = @($roots | Where-Object { $_.InstanceId -like 'USB\VID_0403&*' })
$aoa = @($roots | Where-Object { $_.InstanceId -match '^USB\\VID_18D1&PID_2D0[0145]\\' })
$ports = @($nodes | Where-Object { $_.InstanceId -like 'FTDIBUS\*' -and $_.Class -eq 'Ports' })
[ordered]@{
    ce = $legacy
    ftdi_usb_candidates = $ftdi.Count
    ftdi_vcp_candidates = $ports.Count
    samsung_usb_candidates = @($roots | Where-Object { $_.InstanceId -like 'USB\VID_04E8&*' }).Count
    aoa_bulk_candidates = $aoa.Count
    removable_volumes = @(Get-Volume | Where-Object DriveType -eq Removable).Count
    connection_verified = $false
    installation = 'HOLD'
} | ConvertTo-Json -Depth 5

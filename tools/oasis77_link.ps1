# Passive PC inventory. No enumeration retries, USB resets, pairing, network or remote execution.
[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
$nodes=@(Get-PnpDevice -PresentOnly | Where-Object { $_.InstanceId -like 'USB\*' })
$services=@(Get-Service | Where-Object Name -in 'WcesComm','RapiMgr')
[ordered]@{
    connected_usb_nodes=$nodes.Count
    windows_ce_class=@($nodes | Where-Object { $_.Class -eq 'WCEUSBS' }).Count
    usb_network_candidates=@($nodes | Where-Object { $_.Class -eq 'Net' }).Count
    rndis_label_candidates=@($nodes | Where-Object { $_.Class -eq 'Net' -and $_.FriendlyName -match 'RNDIS|Remote NDIS' }).Count
    usb_serial_candidates=@($nodes | Where-Object { $_.Class -eq 'Ports' }).Count
    service_count=$services.Count
    running=@($services | Where-Object Status -eq 'Running').Count
    device_identity='not_established'
    remote_execution='HOLD'
} | ConvertTo-Json

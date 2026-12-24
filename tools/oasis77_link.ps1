# Passive PC inventory. No enumeration retries, USB resets, pairing, network or remote execution.
[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
$nodes=@(Get-PnpDevice -PresentOnly | Where-Object { $_.InstanceId -like 'USB\*' })
$services=@(Get-Service | Where-Object Name -in 'WcesComm','RapiMgr')
# Pinned .061 default.hv profiles. Count only device roots, not MI_XX
# children. Generic prototype IDs are not proof of origin or pairing.
$profiles=[ordered]@{}
foreach ($product in '00CE','0079','0301') {
    $match=@($nodes | Where-Object { $_.InstanceId -like "USB\VID_045E&PID_$product\*" })
    $profiles[$product]=[ordered]@{
        present=$match.Count
        ok=@($match | Where-Object Status -eq 'OK').Count
        ce=@($match | Where-Object Class -eq 'WCEUSBS').Count
        network=@($match | Where-Object Class -eq 'Net').Count
        ports=@($match | Where-Object Class -eq 'Ports').Count
    }
}
[ordered]@{
    factory_profile_candidates=$profiles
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

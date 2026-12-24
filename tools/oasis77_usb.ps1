# PC inspection only. Do not mount, format, repair, copy or launch anything from the medium.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidateSet('Gate0','SW')][string]$Profile,
    [Parameter(Mandatory)][ValidatePattern('^[A-Za-z]$')][string]$Letter
)
$ErrorActionPreference='Stop'
if (!$env:GD13MY_PYTHON) { throw 'Run Enter-GD13MY.ps1 first.' }
function Get-ReviewedMedia {
    $partition=Get-Partition -DriveLetter $Letter
    $disk=Get-Disk -Number $partition.DiskNumber
    $volume=Get-Volume -DriveLetter $Letter
    if ($disk.BusType -ne 'USB' -or $disk.PartitionStyle -ne 'MBR' -or
        $disk.NumberOfPartitions -ne 1 -or $disk.IsSystem -or $disk.IsBoot -or
        $disk.IsReadOnly -or $disk.IsOffline -or $partition.IsReadOnly -or
        $volume.FileSystem -ne 'FAT32' -or $volume.AllocationUnitSize -ne 32768 -or
        $volume.HealthStatus -ne 'Healthy' -or $volume.SizeRemaining -lt 4MB -or
        !$volume.UniqueId) { throw 'STOP: check USB geometry, health and workspace.' }
    return $volume.UniqueId
}
$identity=Get-ReviewedMedia
$root=$Letter+':\'
$program=Join-Path $PSScriptRoot 'oasis77_field.py'
& $env:GD13MY_PYTHON -B $program check $Profile $root
if ($LASTEXITCODE -ne 0 -or (Get-ReviewedMedia) -ne $identity) { throw 'STOP: USB check failed.' }
Write-Output 'PC media check only. Execution and installation HOLD.'

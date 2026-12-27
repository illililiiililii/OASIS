# Read-only inventory of a candidate diagnostic disk. Never mount or change partitions.
param([Parameter(Mandatory=$true)][ValidatePattern('^([D-Z]|SELFTEST)$')][string] $Letter)
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
if ($Letter -eq 'SELFTEST') {
    foreach ($cmd in 'Get-Partition','Get-Disk','Get-Volume') {
        if ((Get-Command $cmd).Source -ne 'Storage') {throw 'Storage module unavailable'}
    }
    'PowerShell 7 / Storage   OK'
    exit 0
}
$p = Get-Partition -DriveLetter $Letter
$d = Get-Disk -Number $p.DiskNumber
$v = Get-Volume -DriveLetter $Letter
if (@($d).Count -ne 1 -or @($p).Count -ne 1 -or @($v).Count -ne 1 -or
    $d.IsSystem -or $d.IsBoot -or $d.IsOffline -or $d.IsReadOnly -or
    $p.IsReadOnly -or $p.IsHidden -or $p.IsBoot -or $p.IsSystem -or
    $d.BusType -ne 'USB' -or $v.DriveType -ne 'Removable' -or
    $d.HealthStatus -ne 'Healthy' -or $v.HealthStatus -ne 'Healthy' -or
    $d.PartitionStyle -ne 'MBR' -or $d.NumberOfPartitions -ne 1 -or
    $p.MbrType -notin 11,12 -or $p.PartitionNumber -ne 1 -or
    $p.Offset -lt 512 -or $p.Offset % 512 -ne 0 -or $d.LogicalSectorSize -ne 512 -or
    $p.AccessPaths -notcontains $v.UniqueId -or $v.FileSystem -ne 'FAT32' -or
    $v.FileSystemLabel -cne 'OASISDIAG' -or $v.AllocationUnitSize -ne 32768 -or
    $v.SizeRemaining -lt 8MB -or $d.Size -gt 32GB -or $d.Size -lt 1GB) {
    throw 'Only an independent, healthy, removable OASISDIAG FAT32 volume is eligible'
}
@{serial=$d.SerialNumber.Trim();volume=$v.UniqueId;number=$d.Number;model=$d.FriendlyName.Trim()
  size=$d.Size;offset=$p.Offset;length=$p.Size;letter=$Letter} | ConvertTo-Json -Compress

# Build in a dedicated child shell. No global toolchain or environment changes.
param([Parameter(Mandatory)][ValidateRange(1,99)][int]$Number)
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
if ((Get-Location).Path -ne $repo -or [Environment]::GetCommandLineArgs() -notcontains '-File'){
    throw 'Use pwsh -NoProfile -File from the PC repository'
}
$local=Split-Path $repo
. (Join-Path $local 'Ops/Enter-GD13MY.ps1')
$dest=Join-Path $local "Workspace/astra92/pack96-$Number"
$vs='C:\Program Files\Microsoft Visual Studio\18\Community'
$zones=Get-CimInstance Win32_PerfFormattedData_Counters_ThermalZoneInformation
if ($zones | Where-Object {$_.ThrottleReasons -or ($_.PercentPassiveLimit -gt 0 -and $_.PercentPassiveLimit -lt 100)}) {
    throw 'Thermal management active'
}
if ((Get-PSDrive D).Free -lt 30GB -or (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory -lt 3500000){
    throw 'Build resource hold'
}
if (Test-Path -LiteralPath $dest){throw 'A fresh pack lab directory is required'}
$process=Get-Process -Id $PID
$process.PriorityClass='BelowNormal'
if($process.ProcessorAffinity.ToInt64() -eq 4095){$process.ProcessorAffinity=0xc0}
$env:VSCMD_SKIP_SENDTELEMETRY='1'
New-Item -Path $dest -ItemType Directory | Out-Null
Import-Module "$vs\Common7\Tools\Microsoft.VisualStudio.DevShell.dll"
Enter-VsDevShell -VsInstallPath $vs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64 -no_logo'
Set-Location -LiteralPath $dest
& cl.exe /nologo /O2 /MD /W4 /WX /LD /std:c11 /Brepro "$repo/tests/pc96_pack.c" /link /out:pack96.dll /Brepro
if($LASTEXITCODE){throw 'PC packing helper failed'}
(Get-FileHash pack96.dll).Hash

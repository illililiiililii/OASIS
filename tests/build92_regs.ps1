# Build in a dedicated child shell. No global toolchain or environment changes.
param([Parameter(Mandatory)][ValidateRange(1,99)][int]$Number)
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
if ((Get-Location).Path -ne $repo -or [Environment]::GetCommandLineArgs() -notcontains '-File'){
    throw 'Use pwsh -NoProfile -File from the PC repository'
}
$local=Split-Path $repo
. (Join-Path $local 'Ops/Enter-GD13MY.ps1')
$dest=Join-Path $local "Workspace/astra92/regs$Number"
$vs='C:\Program Files\Microsoft Visual Studio\18\Community'
$uc=Join-Path $env:LOCALAPPDATA 'i30-phase2-venv/Lib/site-packages/unicorn'
$py=Join-Path $env:LOCALAPPDATA 'Programs/Python/Python315'
$zones=Get-CimInstance Win32_PerfFormattedData_Counters_ThermalZoneInformation
if ($zones | Where-Object {$_.ThrottleReasons -or ($_.PercentPassiveLimit -gt 0 -and $_.PercentPassiveLimit -lt 100)}) {
    throw 'Thermal management active'
}
if ((Get-PSDrive D).Free -lt 30GB -or (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory -lt 3500000){
    throw 'Build resource hold'
}
if ((Test-Path $dest) -or
    (Get-FileHash "$uc/lib/unicorn.dll").Hash -ne '010D85DCE84B8F6FFAEC3D5420F1B5F7768F859EB831BE574C7DA23E656EE8F1' -or
    (Get-FileHash "$uc/include/unicorn/arm.h").Hash -ne '7746A8A6714DDFCE7036A3D41C4D26C59B3EDAF532458F8A8A35127EB61B0381' -or
    (Get-FileHash "$uc/include/unicorn/unicorn.h").Hash -ne '0414B3948A8BDD3F28451F7F2AE03B5C790D08EA93E6E02B2E4DB19A0DE49507'){
    throw 'Use a fresh directory and the pinned PC engine'
}
$process=Get-Process -Id $PID
$process.PriorityClass='BelowNormal'
if($process.ProcessorAffinity.ToInt64() -eq 4095){$process.ProcessorAffinity=0xf00}
$env:VSCMD_SKIP_SENDTELEMETRY='1'
New-Item -Path $dest -ItemType Directory | Out-Null
Import-Module "$vs\Common7\Tools\Microsoft.VisualStudio.DevShell.dll"
Enter-VsDevShell -VsInstallPath $vs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64 -no_logo'
Set-Location -LiteralPath $dest
# Link the existing loaded DLL, never embed a second static implementation.
"LIBRARY unicorn.dll","EXPORTS","uc_reg_read" | Set-Content -Encoding ascii 'read.def'
& lib.exe /nologo /def:read.def /machine:x64 /out:read.lib
if($LASTEXITCODE){throw 'Import library failed'}
& cl.exe /nologo /O2 /MD /W4 /WX /LD /std:c11 /Brepro "/I$uc/include" "/I$py/include" "$repo/tests/engine92_regs.c" read.lib /link "/LIBPATH:$py/libs" /out:scalar92.pyd /Brepro
if($LASTEXITCODE){throw 'Lab extension failed'}
(Get-FileHash scalar92.pyd).Hash

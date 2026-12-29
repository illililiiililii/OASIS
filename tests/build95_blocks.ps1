param([ValidateRange(1,99)][int]$Number=1)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
if ($MyInvocation.InvocationName -eq '.' -or [Environment]::GetCommandLineArgs() -notcontains '-File') {
    throw 'Run in a separate PowerShell process'
}
$repo=Split-Path $PSScriptRoot
$out=Join-Path (Split-Path $repo) "Workspace/astra92/engine/blocks$Number"
$vs='C:\Program Files\Microsoft Visual Studio\18\Community'
if ((Get-Location).Path -ne $repo -or (Test-Path -LiteralPath $out) -or (Get-PSDrive D).Free -lt 12GB) {
    throw 'Use a fresh build folder with sufficient space'
}
$process=Get-Process -Id $PID
$process.PriorityClass='BelowNormal'
$env:VSCMD_SKIP_SENDTELEMETRY='1'
Import-Module "$vs\Common7\Tools\Microsoft.VisualStudio.DevShell.dll"
Enter-VsDevShell -VsInstallPath $vs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64 -no_logo'
New-Item -ItemType Directory -Path $out | Out-Null
Push-Location -LiteralPath $out
try {
    & cl.exe /nologo /W4 /WX /MT /O2 /LD "$PSScriptRoot\blocks95.c" /link /Brepro /OUT:blocks95.dll
    if ($LASTEXITCODE) {throw 'Build failed'}
    Get-FileHash -LiteralPath "$out/blocks95.dll" | Select-Object -ExpandProperty Hash
} finally {Pop-Location}

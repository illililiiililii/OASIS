param([ValidateRange(1,99)][int]$Number=1)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
$area=Join-Path (Split-Path $repo) 'Workspace/astra92/engine'
$build=Join-Path $area "self$Number"
if((Get-Location).Path -ne $repo -or (Test-Path -LiteralPath $build) -or
   (Get-PSDrive D).Free -lt 30GB -or [Environment]::GetCommandLineArgs() -notcontains '-File'){
    throw 'Private fresh build on D required'
}
$vs='C:\Program Files\Microsoft Visual Studio\18\Community'
$env:TEMP=$env:TMP=(Resolve-Path ../Temp).Path
New-Item -ItemType Directory -Path $build | Out-Null
Import-Module "$vs\Common7\Tools\Microsoft.VisualStudio.DevShell.dll"
Enter-VsDevShell -VsInstallPath $vs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64 -no_logo'
Push-Location -LiteralPath $build
try {
    & cl.exe /nologo /LD /O2 /W4 /WX /std:c17 "$PSScriptRoot\self96.c" /link /OUT:self96.dll
    if($LASTEXITCODE){throw 'Compile failed'}
    (Get-FileHash -LiteralPath self96.dll).Hash
} finally {
    Pop-Location
}

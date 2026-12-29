# Build only the host-side reader. Keep source, output and intermediates separate.
[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
$home92=Split-Path (Split-Path $PSScriptRoot)
$source=Join-Path $PSScriptRoot 'pc92_walk.c'
$header=Join-Path $env:LOCALAPPDATA 'i30-phase2-venv\Lib\site-packages\unicorn\include'
$work=Join-Path $home92 'Workspace\astra92'
if(!(Test-Path -LiteralPath $work)){throw 'Missing local lab'}
$env:TEMP=Join-Path $home92 Temp
$env:TMP=$env:TEMP
$dev=Join-Path $env:ProgramFiles 'Microsoft Visual Studio\18\Community\Common7\Tools\Launch-VsDevShell.ps1'
& $dev -Arch amd64 -HostArch amd64 -SkipAutomaticLocation
$build=New-Item -ItemType Directory -Path (Join-Path $work ('walk-'+[guid]::NewGuid().ToString('N')))
Push-Location -LiteralPath $build.FullName
try {
    & cl.exe /nologo /std:c11 /O2 /W4 /WX /MT /LD /Brepro "/I$header" $source /Fewalk.dll /link /Brepro
    if($LASTEXITCODE){throw 'Desktop reader failed to build'}
    $bin=Get-Item -LiteralPath .\walk.dll
    $hash=(Get-FileHash -LiteralPath $bin.FullName).Hash.ToLowerInvariant()
    $path=Join-Path $work "walk-$hash.dll"
    if(!(Test-Path -LiteralPath $path)){Copy-Item -LiteralPath $bin.FullName -Destination $path}
    if((Get-FileHash -LiteralPath $path).Hash -ne $hash){throw 'Local output mismatch'}
    Write-Output $hash
} finally {Pop-Location}

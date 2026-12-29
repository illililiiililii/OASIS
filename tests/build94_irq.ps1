param([ValidatePattern('^b[0-9]{1,3}$')][string]$Build = 'b1')
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..").Path
$parent = (Resolve-Path "$root\..\Workspace\astra92").Path
$out = Join-Path $parent ("irq94" + $Build)
$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
$install = & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
$setup = Join-Path $install 'VC\Auxiliary\Build\vcvars64.bat'
if (!(Test-Path -LiteralPath $setup) -or (Test-Path -LiteralPath $out)) { throw 'Need VC x64 and an empty new location' }
New-Item -ItemType Directory -Path $out | Out-Null
Push-Location -LiteralPath $out
try {
    $env:TEMP = $out
    $env:TMP = $out
    $env:SETUP94 = $setup
    $env:SOURCE94 = Join-Path $PSScriptRoot 'irq94.c'
    & cmd.exe /d /c 'call "%SETUP94%" && cl /nologo /std:c11 /O2 /MT /W4 /WX /LD "%SOURCE94%" /link /Brepro /OUT:irq94.dll'
    if ($LASTEXITCODE) { throw 'native board comparison build failed' }
    Get-FileHash -LiteralPath $env:SOURCE94,"$out\irq94.dll" | Select-Object -ExpandProperty Hash
} finally {
    Pop-Location
}

# Development PC only. The interactive console never issues installer/return media.
param([switch]$SelfCheck)
$ErrorActionPreference='Stop'
$repo=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
if ($repo -ne 'D:\GD13MY-Dev-Interim\Repo'){throw 'Use the known PC repository only.'}
Push-Location -LiteralPath $repo
$prev=$env:PYTHONPATH
$previousHost87=$env:OASIS87_PWSH
try {
    $pwsh87=(Get-Process -Id $PID).Path
    if ($PSVersionTable.PSVersion.Major -lt 7 -or (Split-Path -Leaf $pwsh87) -ne 'pwsh.exe') {
        throw 'Use the verified PowerShell 7 console on the field PC.'
    }
    $env:OASIS87_PWSH=$pwsh87
    & $pwsh87 -NoProfile -NonInteractive -File (Join-Path $PSScriptRoot 'Get-OASIS87Disk.ps1') SELFTEST
    if ($LASTEXITCODE) {throw 'Storage shell unavailable. No media operation.'}
    . ..\Ops\Enter-GD13MY.ps1
    $env:PYTHONPATH=Join-Path $repo 'tools'
    if ($SelfCheck) {
        '12' | & $env:GD13MY_PYTHON -B -X utf8 tools/oasis87_visit.py
    } else {
        & $env:GD13MY_PYTHON -B -X utf8 tools/oasis87_visit.py
    }
    if ($LASTEXITCODE) {throw 'STOP. Keep all media and evidence.'}
}
finally {
    $env:OASIS87_PWSH=$previousHost87
    $env:PYTHONPATH=$prev
    Pop-Location
}

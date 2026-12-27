# Development PC only. The interactive console never issues installer/return media.
param([switch]$SelfCheck)
$ErrorActionPreference='Stop'
$repo=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
if ($repo -ne 'D:\GD13MY-Dev-Interim\Repo'){throw 'Use the known PC repository only.'}
Push-Location -LiteralPath $repo
$prev=$env:PYTHONPATH
try {
    . ..\Ops\Enter-GD13MY.ps1
    $env:PYTHONPATH=Join-Path $repo 'tools'
    if ($SelfCheck) {
        '0' | & $env:GD13MY_PYTHON -B -X utf8 tools/oasis87_visit.py
    } else {
        & $env:GD13MY_PYTHON -B -X utf8 tools/oasis87_visit.py
    }
    if ($LASTEXITCODE) {throw 'STOP. Keep all media and evidence.'}
}
finally {
    $env:PYTHONPATH=$prev
    Pop-Location
}

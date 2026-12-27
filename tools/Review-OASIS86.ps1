# Run from the development PC only. Never execute anything from removable media.
[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [ValidateSet('packages','chain','install-pre','install-post','return-pre','return-post','SW','AAC')]
    [string]$Stage,
    [string]$Copies, [string]$Sheet, [string]$SW, [string]$AAC,
    [switch]$Brief
)
$ErrorActionPreference = 'Stop'
$anchor = Get-Item -LiteralPath $PSScriptRoot
if ($anchor.Name -eq 'tools') {
    $repo = $anchor.Parent.FullName
} else {
    $repo = Join-Path $anchor.Parent.Parent.Parent.FullName 'Repo'
}
$repo = (Resolve-Path -LiteralPath $repo).Path
if ($repo -ne 'D:\GD13MY-Dev-Interim\Repo') { throw 'Use the pinned local development PC.' }
$values = @($Copies,$Sheet,$SW,$AAC)
foreach ($path in $values) {
    if ($path -and $path -notmatch '^[CD]:\\') { throw 'Use an absolute path to local PC copies.' }
}
Push-Location -LiteralPath $repo
try {
    . ..\Ops\Enter-GD13MY.ps1
    $oldPath = $env:PYTHONPATH
    try {
        $env:PYTHONPATH = Join-Path $repo 'tools'
        $params86 = @('-B','-X','utf8')
        if ($anchor.Name -ne 'tools') {
            $fieldRoot = Join-Path (Split-Path -Parent $repo) 'Workspace\astra86'
            if ($anchor.Parent.FullName -ne $fieldRoot) { throw 'STOP. Wrong operator folder.' }
            $check = 'import sys; from oasis86_offline import verify; print("PC reference files verified", verify(sys.argv[1]))'
            & $env:GD13MY_PYTHON @params86 -c $check $anchor.Name
            if ($LASTEXITCODE -ne 0) { throw 'STOP. PC reference set changed or missing.' }
        }
        if ($Stage -in @('SW','AAC')) {
            if (!$Copies -or $Sheet -or $SW -or $AAC) { throw 'Only -Copies is accepted here.' }
            $params86 += @('tools/oasis86_bench.py',$Stage.ToUpperInvariant(),$Copies)
        } else {
            $params86 += @('tools/oasis86_visit.py',$Stage.ToLowerInvariant())
            if ($Stage -eq 'packages') {
                if ($Copies -or $Sheet -or $SW -or $AAC) { throw 'No additional input for packages.' }
            } else {
                if (!$Copies) { throw 'Missing -Copies with local evidence.' }
                if ($Stage -eq 'chain' -and ($SW -or $AAC)) { throw 'Use -Copies and optional -Sheet for chain.' }
                $params86 += @('--gate',$Copies)
                if ($Sheet) { $params86 += @('--sheet',$Sheet) }
                if ($SW) { $params86 += @('--sw',$SW) }
                if ($AAC) { $params86 += @('--aac',$AAC) }
            }
        }
        if ($Brief) { $params86 += '--brief' }
        & $env:GD13MY_PYTHON @params86
        $rc = $LASTEXITCODE
        if ($rc -eq 3) { Write-Warning 'STOP. Review blockers. Keep the original evidence.' }
        elseif ($rc -eq 2) { Write-Warning 'REVIEW ONLY. No installation or vehicle authorization.' }
        elseif ($rc -ne 0) { throw 'STOP. Invalid evidence, missing dependency or unreadable data.' }
        else { Write-Host 'PC evidence checked. Vehicle installation remains on HOLD.' }
    } finally {
        $env:PYTHONPATH = $oldPath
    }
} finally {
    Pop-Location
}
exit $rc

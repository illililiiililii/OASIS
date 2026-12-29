# Standalone .061 PC synthetic trials. No USB selection, phone or user window actions.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidateSet('Sync','Direct','UY','Drain','DirectPair','SyncPair','DrainPair','DrainPairPage','DrainPairRows','DrainPairRowsIrq','DrainPairRowsPins','DrainPairRowsCombined','DrainPairRowsCombinedSources','DrainPairRowsCombinedSourcesFast','DrainPairRowsCombinedSourcesFastBus')][string]$Mode,
    [Parameter(Mandatory)][ValidateRange(1,999)][int]$Number,
    [switch]$VerifyOnly,
    [switch]$InheritCpu
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$repo=Split-Path $PSScriptRoot
$local=Split-Path $repo
. (Join-Path $local 'Ops/Enter-GD13MY.ps1')
if ((Get-Location).Path -ne $repo -or $PSVersionTable.PSVersion.Major -lt 7) {
    throw 'Run with pwsh in the reviewed local PC workspace.'
}
$env:PYTHONPATH+=";$repo/tests;$local/Workspace/astra89/numeric89"
$env:PYTHONUTF8='1'
$work=Join-Path $local 'Workspace/astra92'
$tag="mtls89p92videoPending$Mode$Number"
$ledger=Join-Path $local "Workspace/astra62/$tag"
$unit=Join-Path $work "p92videoPending$Mode$Number"
$lock=[Threading.Mutex]::new($false,'Local\OASIS92PCVirtualComparison')
$taken=$false
$process=Get-Process -Id $PID
$priority=$process.PriorityClass
$affinity=$process.ProcessorAffinity
function Confirm-OasisComparisonResources {
    $free=(Get-PSDrive D).Free
    $memory=(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory
    if ($free -lt 11GB -or $memory -lt 3500000) {throw 'Insufficient resources for isolated CE'}
    $zones=Get-CimInstance Win32_PerfFormattedData_Counters_ThermalZoneInformation -ErrorAction SilentlyContinue
    if ($zones | Where-Object {$_.ThrottleReasons -or ($_.PercentPassiveLimit -gt 0 -and $_.PercentPassiveLimit -lt 100)}) {
        throw 'Windows thermal management active'
    }
}
function Invoke-OasisComparisonStage([string]$Module,[string]$Name) {
    Confirm-OasisComparisonResources
    if (Test-Path -LiteralPath "$Name.out") {throw 'Existing observation'}
    if (Test-Path -LiteralPath "$Name.err") {throw 'Existing diagnostic'}
    Get-Date -Format o
    & $env:GD13MY_PYTHON -B -u -W ignore -m $Module $tag 1>"$Name.out" 2>"$Name.err"
    if ($LASTEXITCODE) {
        if ($Module -eq 'check92_play') { throw "CE trial failed. Preserve $Name.err" }
        $failed.Add($Module)
        Write-Warning "Stage $Module failed. Preserve $Name.err"
    }
}
try {
    try { $taken=$lock.WaitOne(0) } catch [Threading.AbandonedMutexException] { $taken=$true }
    if (!$taken) {throw 'A separate isolated CE comparison is active'}
    $process.PriorityClass='BelowNormal'
    # Local i5-1235U. Respect restricted affinity and use the original
    # four efficiency CPUs only after checking the Windows topology.
    if ($InheritCpu -or $Mode -in @('DrainPairRowsCombinedSourcesFast','DrainPairRowsCombinedSourcesFastBus')) {
        if ($Mode -notin @('DrainPairRowsCombinedSources','DrainPairRowsCombinedSourcesFast','DrainPairRowsCombinedSourcesFastBus') -or
            $affinity.ToInt64() -ne 0xfff) {
            throw 'InheritCpu is limited to the source comparison on the local full mask.'
        }
        Write-Output 'CPU allocation inherited, BelowNormal priority, no system setting changed.'
    } elseif ($affinity.ToInt64() -eq 0xfff) {
        # Windows can temporarily park a core. Never unpark or override it.
        $layout=@'
from oasis92_cores import CurrentDesktop, efficient_mask
from time import sleep
p=CurrentDesktop()
for i in range(21):
    if p.masks()!=(4095,4095):
        break
    if efficient_mask(p.topology(),4095)==4080:
        raise SystemExit(0)
    if i<20:
        sleep(1)
raise SystemExit(1)
'@
        & $env:GD13MY_PYTHON -B -c $layout
        if ($LASTEXITCODE) {throw 'Review the CPU layout before comparing with the saved baseline'}
        $process.ProcessorAffinity=0xf00
    }
    if (!$VerifyOnly) {
        Confirm-OasisComparisonResources
        if ((Test-Path -LiteralPath $ledger) -or (Test-Path -LiteralPath "$unit.out")) {throw 'Use a new observation number'}
        $progress=Join-Path $local 'Workspace/astra77/view.json'
        [ordered]@{
            tag=$tag
            task="90   ·   영상과 음악 동시 재생   /   $Mode $Number"
            result='가상폰 음악 66개와 영상 42장 · 안내 12개 및 재시작'
            next='전송·복호·화면·가상 음향 출력 대조'
            frame='lcd.png'
            live=$true
        } | ConvertTo-Json -Compress | Set-Content -LiteralPath $progress -Encoding utf8NoBOM
        Invoke-OasisComparisonStage 'check92_play' $unit
    }
    if (!(Test-Path -LiteralPath "$ledger/closed89.json")) {throw 'No complete CE record'}
    if ($VerifyOnly) { $unit+='-verify-'+[guid]::NewGuid().ToString('N') }
    $failed=[System.Collections.Generic.List[string]]::new()
    foreach ($part in 'bus','attenuation','chain','rounds','credit') {
        Invoke-OasisComparisonStage "check89_$part" "$unit-$part"
    }
    if (!$failed.Count -and $Mode -notin @('Sync','SyncPair')) {Invoke-OasisComparisonStage 'check92_uy' "$unit-result"}
    if ($failed.Count) {throw "Failed checks $($failed -join ', ')"}
    Get-Date -Format o
} finally {
    if ($taken) {$lock.ReleaseMutex()}
    $lock.Dispose()
    if ($process.ProcessorAffinity.ToInt64() -eq 0xf00) {$process.ProcessorAffinity=$affinity}
    if ($process.PriorityClass -eq 'BelowNormal') {$process.PriorityClass=$priority}
}

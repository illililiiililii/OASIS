param(
    [ValidateSet('reference','single','dispatch','cost','tlb','region','store','pages')][string]$Mode='reference',
    [ValidateRange(1,99)][int]$Number=1
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
if ($MyInvocation.InvocationName -eq '.' -or [Environment]::GetCommandLineArgs() -notcontains '-File') {
    throw 'Start this script in its own pwsh -NoProfile -File process.'
}
$repo=Split-Path $PSScriptRoot
$local=Split-Path $repo
$area=Join-Path $local 'Workspace/astra92/engine'
$tag="$Mode$Number"
$out=Join-Path $area $tag
$source=Join-Path $out 'unicorn-2.1.4/src'
$build=Join-Path $out 'build'
$vs='C:\Program Files\Microsoft Visual Studio\18\Community'
$cm="$vs\Common7\IDE\CommonExtensions\Microsoft\CMake"
$archive=Join-Path $area 'unicorn-2.1.4.tar.gz'
if((Get-Location).Path -ne $repo -or $PSVersionTable.PSVersion.Major -ne 7 -or
   (Test-Path -LiteralPath $out) -or (Get-FileHash -LiteralPath $archive).Hash -ne
   '00567a70e323f749b419cd86bee4f9115beab7ebba32194581c090cbb7c59cff'){
    throw 'Use a new isolated directory and the pinned PyPI Unicorn 2.1.4 source.'
}
. (Join-Path $local 'Ops/Enter-GD13MY.ps1')
$process=Get-Process -Id $PID
$process.PriorityClass='BelowNormal'
if($process.ProcessorAffinity.ToInt64() -eq 4095){$process.ProcessorAffinity=0xf00}
$zones=Get-CimInstance Win32_PerfFormattedData_Counters_ThermalZoneInformation
if ($zones | Where-Object {$_.ThrottleReasons -or ($_.PercentPassiveLimit -gt 0 -and $_.PercentPassiveLimit -lt 100)}) {
    throw 'Thermal management active'
}
if ((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory -lt 3500000) {
    throw 'Insufficient memory'
}
if (Get-CimInstance Win32_Process -Filter "name = 'python.exe'" |
        Where-Object {$_.CommandLine -match 'check92_(panel|play|idle|engine_panel)|check95_(tlb|region|cost|blocks)|check96_(store|rear|native|pages)'}) {
    throw 'Trial in progress'
}
if((Get-PSDrive D).Free -lt 30GB){throw 'Keep build space on D'}
$env:TEMP=$env:TMP=Join-Path $local 'Temp'
$env:VSCMD_SKIP_SENDTELEMETRY='1'
Get-Date -Format o
New-Item -ItemType Directory -Path $out | Out-Null
if($Mode -eq 'pages'){
    # New empty, local extraction directory only. Inherit NTFS compression.
    & "$env:WINDIR\System32\compact.exe" /C /Q $out
    if($LASTEXITCODE -or -not ((Get-Item -LiteralPath $out).Attributes -band [IO.FileAttributes]::Compressed)){
        throw 'Compressed private build directory required'
    }
}
$extract=@'
import pathlib,sys,tarfile
with tarfile.open(sys.argv[1]) as f:
    if sum(x.size for x in f)>120000000 or not all(
            (x.isfile() or x.isdir()) and pathlib.PurePosixPath(x.name).parts[0]=='unicorn-2.1.4'
            for x in f):
        raise ValueError('unexpected source layout')
    f.extractall(sys.argv[2],filter='data')
'@
& $env:GD13MY_PYTHON -I -B -c $extract $archive $out
if($LASTEXITCODE){throw 'Extraction failed'}
if($Mode -eq 'pages'){
    & $env:GD13MY_PYTHON -I -B tests/engine96_pages.py $source
    if($LASTEXITCODE){throw 'Page experiment source mismatch'}
    $env:CL='/Zi'
    $env:LINK='/DEBUG:FULL /OPT:REF /OPT:ICF /MAP'
}
if($Mode -eq 'store'){
    & $env:GD13MY_PYTHON -I -B tests/engine96_store.py $source
    if($LASTEXITCODE){throw 'Store experiment source mismatch'}
    $env:CL='/Zi'
    $env:LINK='/DEBUG:FULL /OPT:REF /OPT:ICF /MAP'
}
if($Mode -eq 'region'){
    & $env:GD13MY_PYTHON -I -B tests/engine95_region.py $source
    if($LASTEXITCODE){throw 'Region experiment source mismatch'}
}
if($Mode -eq 'tlb'){
    & $env:GD13MY_PYTHON -I -B tests/engine95_tlb.py $source
    if($LASTEXITCODE){throw 'TLB experiment source mismatch'}
}
if($Mode -eq 'cost'){
    & $env:GD13MY_PYTHON -I -B tests/engine95_cost.py $source
    if($LASTEXITCODE){throw 'Cost study source mismatch'}
}
if($Mode -eq 'dispatch'){
    & $env:GD13MY_PYTHON -I -B tests/engine92_dispatch.py $source
    if($LASTEXITCODE){throw 'Dispatch layout mismatch'}
}
if($Mode -eq 'single'){
    & $env:GD13MY_PYTHON -I -B tests/engine92_single.py $source
    if($LASTEXITCODE){throw 'Source mismatch'}
}
Import-Module "$vs\Common7\Tools\Microsoft.VisualStudio.DevShell.dll"
Enter-VsDevShell -VsInstallPath $vs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64 -no_logo'
$env:PATH="$cm\Ninja;$env:PATH"
$cmake="$cm\CMake\bin\cmake.exe"
& $cmake -S $source -B $build -G Ninja -DCMAKE_BUILD_TYPE=Release -DUNICORN_ARCH=arm -DUNICORN_BUILD_TESTS=OFF -DUNICORN_INSTALL=OFF -DUNICORN_LEGACY_STATIC_ARCHIVE=OFF -DBUILD_SHARED_LIBS=ON
if($LASTEXITCODE){throw 'CMake configure failed'}
& $cmake --build $build --target unicorn --parallel 1
if($LASTEXITCODE){throw 'Engine build failed'}
Get-FileHash -LiteralPath "$build/unicorn.dll"
Get-Date -Format o

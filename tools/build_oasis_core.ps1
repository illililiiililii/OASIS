# Build a separate interpreter from a pinned external checkout. No OEM code.
param([Parameter(Mandatory)][string]$Engine, [Parameter(Mandatory)][string]$Zig, [switch]$Stream23)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath $Engine).Path
if ((git -C $root rev-parse HEAD) -ne '7a7d9c98d9eb20e15dfa8b6c2876d25b42a74ec5' -or
    (git -C $root status --porcelain --untracked-files=no)) { throw 'Require pristine pinned tic6x-emu' }
$extra = @()
$out = Join-Path $root 'build/oasis8'
if ($Stream23) {
    $out = Join-Path $root 'build/oasis23'
    $extra = @((Join-Path $PSScriptRoot 'oasis_surface_watch.c'))
}
New-Item -Path $out -ItemType Directory -Force | Out-Null
$src = Get-Content -LiteralPath "$root/core/c6x_exec.c" -Raw
$line = 'c->pm_resume_at = enable + PM_REFILL;'
if (-not $src.Contains($line)) { throw 'Missing loop schedule' }
# Experimental CPU timing profile. Upstream PM_REFILL is six cycles.
$src.Replace($line, 'c->pm_resume_at = enable + PM_REFILL + 2;') |
    Set-Content -LiteralPath "$out/exec8.c" -Encoding utf8
Push-Location $root
try {
    & $Zig cc -O1 -std=gnu11 -Icore -ffp-contract=off -frounding-math -DC6X_ENABLE_JIT=0 -shared '-Wl,--export-all-symbols' core/c6x_decode.c core/c6x_core.c core/c6x_mem.c "$out/exec8.c" core/c6x_step.c core/c6x_jit_stub.c @extra -o "$out/libc6x.dll"
    if ($LASTEXITCODE) { throw 'Interpreter build failed' }
    Get-FileHash -LiteralPath "$out/libc6x.dll"
} finally { Pop-Location }

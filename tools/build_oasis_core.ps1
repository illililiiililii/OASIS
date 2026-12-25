# Build a separate interpreter from a pinned external checkout. No OEM code.
param([Parameter(Mandatory)][string]$Engine, [Parameter(Mandatory)][string]$Zig, [switch]$Stream23, [string]$ReadbackOut, [switch]$Loads80)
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
$mem='core/c6x_mem.c'
if ($ReadbackOut) {
    if (!$Stream23 -or !(Split-Path -IsAbsolute $ReadbackOut) -or (Test-Path $ReadbackOut)) { throw 'Use fresh absolute path with Stream23' }
    $out=$ReadbackOut
    New-Item -ItemType Directory -Path $out|Out-Null
    $mem=Join-Path $out 'mem36.c'
    $read='uint32_t mem_read(c6x_core *c, uint32_t a, unsigned n)'
    $write='void mem_write(c6x_core *c, uint32_t a, uint32_t v, unsigned n, int in_isr, uint32_t pc)'
    $text=(Get-Content "$root/core/c6x_mem.c" -Raw).Replace("`r","")
    foreach ($match in ($read,$write)) { if (!$text.Contains("$match`n{")) {throw 'unrecognized memory API'} }
    $text=$text.Replace("$read`n{","$read`n{ observe36_read(a,c6x_get_exec_pc(c));").Replace("$write`n{","$write`n{ observe36_store(a,v,pc);")
    Set-Content $mem -Value ((Get-Content "$PSScriptRoot/oasis36_readback.h" -Raw)+"`n"+$text) -Encoding utf8
}
New-Item -Path $out -ItemType Directory -Force | Out-Null
$src = Get-Content -LiteralPath "$root/core/c6x_exec.c" -Raw
if ($Loads80) {
    if (!$ReadbackOut) {throw 'Loads80 requires separate ReadbackOut'}
    $pred = 'if (in->cond_reg >= 0 && ((c->reg[in->cond_reg] == 0) != in->cond_z))'
    $before = 'int fop_run(c6x_core *c, const c6x_insn *in, uint32_t next_pc)'
    if (!$src.Contains($before) -or ([regex]::Matches($src,[regex]::Escape($pred))).Count -ne 2) {throw 'Unknown predicate sites'}
    $src = $src.Replace($before, (Get-Content "$PSScriptRoot/oasis80_load.h" -Raw)+"`n"+$before)
    $src = $src.Replace($pred, "if (in->handler == H_LOAD) load80(c, in);`n    "+$pred)
}
$line = 'c->pm_resume_at = enable + PM_REFILL;'
if (-not $src.Contains($line)) { throw 'Missing loop schedule' }
# Experimental CPU timing profile. Upstream PM_REFILL is six cycles.
$src.Replace($line, 'c->pm_resume_at = enable + PM_REFILL + 2;') |
    Set-Content -LiteralPath "$out/exec8.c" -Encoding utf8
Push-Location $root
try {
    & $Zig cc -O1 -std=gnu11 -Icore -ffp-contract=off -frounding-math -DC6X_ENABLE_JIT=0 -shared '-Wl,--export-all-symbols' core/c6x_decode.c core/c6x_core.c "$mem" "$out/exec8.c" core/c6x_step.c core/c6x_jit_stub.c @extra -o "$out/libc6x.dll"
    if ($LASTEXITCODE) { throw 'Interpreter build failed' }
    Get-FileHash -LiteralPath "$out/libc6x.dll"
} finally { Pop-Location }

# OASIS A003 • PC comparison only

No physical installation or DSP authorization. Preserve A002. The alpha label
is external to the stock version. See A003.json and A003-files.json for hashes.
The latter represents the 44 staged files, including the unmodified OEM tree.
Use the original LF serialization to compare the manifest digest.

## Display ownership

The A002 provider wrote 16 bytes of a 24-byte sentinel after revocation in
Lock, both on first show and refresh. Rebuilding the source removed the Lock
writes but still painted the destination color key on a loss in GetDCEx or
CreateSolidBrush. The fixed DLL rechecks immediately before FillRect. Neither
injection paints a key with that provider. The ARM test also checks cleanup and
reacquisition. A last check cannot atomically bind ownership across FillRect.
Real camera latency, LCD scanout and physical DMA are unmeasured.

Run tests/oasis_ddraw30.py with the two SDK builds in build/astra30-base and
build/astra30-fix and GD13MY_HOME_EXPORTS set to the .061 ROM export list.
See overlay.json. Shared APP assembly now checks patched and added providers,
including inactive ones. tools/oasis30_package.py requires the exact fix and
original archives. Use a new empty workspace. The 122-member pair retains
stock RBMedia_lit.gcf in place and changes only i30ddraw.dll relative to A002.
ARM checks in oem-gate.json accept the new manifest and select APP only.
A003-release.json is the initial unbound screen. See A003-bound.json after the PC trial. Absent trust material
prevents authenticated phone projection on this package. No lab secrets shipped.

## Recovery and space

Run tools/build_stock30.py arm1 then tests/oasis_stock30_arm.py. The standalone
CE ARM reader checks all 119 stock lengths and SHA-256 contents through retained
read-share handles and samples free space twice. Budget uses A002 rounded data
on the 512-byte profile. Exit 10 keeps HOLD. This is not a FAT geometry test,
a filesystem freeze, or an installer. It does not exclude extra files or protect
against subsequent writes. See stock-abi.json and stock-arm.json. All OS calls
in these ARM tests use doubles. The linker warns of mixed wchar_t widths for
newlib byte routines. The checker uses CE wide literals and no wide libc calls.

Terra ed945c9 distinguishes Launch25 AVNSysInit from Launch100 AutoStartUp.
Opening both partitions unsuccessfully did not stop the latter. Its earlier
partition attribute request may precede input sampling. The GIO branch
cannot be recommended as a read-only check. Loader process creation does not
prove a usable UI. Explorer fallback does not supply an independent verified
installer. No physical forced entry, protected rollback medium or flush contract.

tools/oasis30_recovery.py replays an earlier pinned ordered27 trace onto
private copy-on-write memory. The last observed FAT split at command 6779
left 173134 sectors different. Stopping halfway through rollback and comparing
again recovered the same full DiskA hash. See recovery-late.json. This needs an
independent full trusted source. It excludes torn sectors, media persistence,
other volumes and hardware. No device writer exists. This older trace is not
an A003 OEM result.

## DSP and audio

tests/oasis_lease27_arm.py now checks current VA, PA, lengths, locks, PFN shift
and every PFN again before submission. Seven new fault cases quarantine rather
than submit. The caller still needs real locked mappings, exclusive DMB/AA
ownership, cache publication, DMA and scanout fences and verified release.
Device policy remains blocked. No inference from synthetic completion.

Sol 3e6f2cb and Terra 0bd21a3 integrated as virtual-only guidance and music.
Run unittest on test_ce_audio_preemption, test_terra_ce_mix_wire,
test_terra_rear_wave, test_terra_pc_pcm_oracle, test_terra_shared_pcm_oracle,
test_guidance_build_guard and test_guidance_services with PYTHONPATH=tools;src;tests.
The first run included imported TestCase repetitions. With discovery fixed
and test_terra_duck_wire included, 40 distinct tests passed. The CE trial now
uses one-quarter signed media amplitude during real guidance frames only.
The host test in tests/oasis_host_render_loopback.py requires explicit playback
with --ce-wire --zig <zig.exe>. The CE projection loop received synthetic
650 Hz stereo and 1300 Hz mono inputs and produced a busy retry and an
accepted block at the mock driver. The exact 3840 bytes from ARM memory
matched the independent reference. WinMM played that block 12 times and
11 Windows output windows contained both tones. The quiet control had no
frames. See render.json. No microphone or physical speaker pressure measurement.
A003 excludes this virtual-only mixer.
The retained WaveOut buffers cannot be recycled while busy. Actual audible
stop, HFP, vehicle warnings, Bluetooth coexistence and cabin output remain open.

## Disposable OEM tests

tools/oasis30_cycle.py defaults to A002. Pass A003 for the separate comparison.
The roots Workspace/astra30/cycle and cycle-A003 are exclusive-create.
Use only with the pinned local inputs. The operator actions use recorded UI
input in WinCE. An install journal is never the substitute for executing the
installer. Each run uses an immutable stock backing and separate volatile writes.
Do not register a capacity profile until results are independently checked.

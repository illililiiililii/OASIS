# OASIS • A003 follow-up for AV111A5DG

Installation HOLD. Development files only. No A004, boot or vehicle writes.
Baseline 44da2c6. [Selected measured results](checks.json).
Run with project Python, PYTHONPATH set to tools, src and tests, and the project environment.
Local evidence is in Workspace/astra31. No keys, phone content or SDK binaries are included here.

## Recovery and read-only checks

The .061 boot path has two distinct stages. Launch25 is AVNSysInit.
Launch100 is AutoStartUp. Its 0x11d08 call to 0x11b90 can request partition
attributes at 0x11c70 before the 0x11894 GIO decision. Failure to open both
partitions does not prevent subsequent dispatch. A failed loader creation
can request Explorer. A running but stalled loader supplies no such guarantee.
The earlier empty APP case 13 used a ROM shell, manual input and a reader.
It allowed four settings sectors to change. The official emergency route
lost one sector of DiskA per observed cycle. Neither is qualified for recovery.
See [prior tests](../recovery29.md) and the independent ed945c9 startup boundary.

The CE 6.0 SDK field build in build/astra31-field6 has SHA-256
`e3440aa9aa5e12576a79d538471bcc07d1eb3a97d8bd60693792537dd446a59b`.
Use tools/build_ce_sdk_probes.py build --field-preflight with CE SDK,
CE tools and pinned ROM export evidence. Build-time header generation
checks the official pair and the A003 APP pair separately. The runtime
requires 84 MiB on DiskA and 8 MiB on DiskA3, samples all three volumes,
and requests retained read-only handles for all 119 stock files. It rejects a
staged uComH_New.up, an overlong model line and a pre-existing i30usb.dll.
It verifies sizes and SHA-256 and samples the inventory again. Missing
SHA-256 provider, file access, store or geometry evidence blocks approval.
Part01 mapping and ERROR_NO_MORE_ITEMS are conservative assumptions.
The WinCE APIs still need on-unit validation. The check neither locks the
whole store nor verifies future USB reads, FAT ownership, persistence or
absence of extra files. It cannot authorize an install. It is not registered
in OEM startup. tests/oasis_field31_arm.py and tests/oasis_snapshot31_arm.py
execute isolated production functions with substituted APIs, including a
synthetic hash provider. They exercise control flow only.

tools/oasis31_rollback.py uses A003 install and return traces with pinned
stock inputs. It uses private memory only. With ascending repair order,
at the second interruption both FATs matched even though 86,568 or 120,227
sectors still differed. The new order requires an existing split, checks
reserved bytes, restores data first, retains one original disagreement,
and verifies every other byte before restoring that last sector. After
a second interruption inside a sector (256 or 276 bytes), replanning from
contents and full-volume SHA-256 succeeded. Deliberately withholding one
repair blocks the last step. This requires a trusted full image and an
independent, offline, exclusively owned volume. It cannot prevent automatic
mounting, ensure flash ordering, recover an unknown device from a lab image,
or establish a physical boot route. Never write this model to a device.

## Audio and projection

Workspace/astra31/device31final-worker/i30usb.dll SHA-256
`649f01ae28e666289e060391abc47607c7a0b2262073ec2229d3293e77ab8d57`.
The device playback path retains one busy message, retries without blocking,
and yields after 250 ms. It rechecks the surface and focus before submitting
copied PCM. OS-owned audio can continue until returned. The separate trial
allows one correctly aligned in-flight packet per revoked credit without
writing, reopening or acknowledging it. A pending packet already consumed
that grant. No device advertising of guidance or alerts. No change to TLS,
Bluetooth defaults or microphone policy. ARM GNU emitted mixed wchar_t width
warnings for libc helper objects. Verify the complete deployment ABI separately.

Run unittest with test_ce_audio_preemption, test_terra_ce_mix_wire,
test_terra_duck_wire, test_terra_rear_wave, test_terra_pc_pcm_oracle,
test_terra_shared_pcm_oracle, test_guidance_build_guard and test_guidance_services.
41 passed. tests/oasis_host_render_loopback.py --ce-wire with the local Zig
compiler submitted twelve 20 ms synthetic blocks. The Windows render endpoint
contained both tones in 11 of 31 windows. No microphone, acoustic measurement,
phone music, HFP or cabin speaker proof.

tests/oasis_saf31_arm.py uses two original saf7730wav.dll ARM descriptor
fragments at 0xc08778c8 and 0xc08779a8 with synthetic pointers and callee-saved
state. It checks CEDDK calls and the literal destinations 0x48074008 and
0x49022008. The latter has a 0x4100 byte source displacement. Virtual SDMA
receives 4160 elements each. Halfway cancellation of either leaves the other
complete. Control, clock and sample format are modeled. No proof of the
physical route selected by WaveOut or warning priority.

A002 and A003 archive pairs were separately verified. Their 122 members differ
only in i30ddraw.dll. The identical USB DLL (06435408...c367c6) was run from
the A002 build with its ABI sidecar via oasis27_phone.Device, four pictures
per phase, one hide and existing private bench trust in memory. Prior AOA
bulk OUT timed out with 121. A physical replug into the same port followed by
normal AOA entry yielded authenticated discovery and eight presentation calls,
four distinct hashes and one synthetic hide/return. Local cancellation at
eight frames was observed. Graceful retirement was false. This was not a
complete A003 run, physical camera test, touch response or reconnect loop.

tools/emulate_ce_usb.py --device-build passed settings and owner checks.
Its legacy --projection harness failed on the unmodeled RenderPending event.
Use tools/measure_ce_pipeline.py with pinned ROM exports and local OpenSSL,
both DLL build directories, then --focus-probe --bt-mic-format --fragment.
The device metrics sink is debug output, so the bench now captures that path
without weakening frame assertions. Both runs passed 12 frames, six synthetic
input events, identical pixels and no playback queries on Bluetooth.
Short-read count zero means fragmentation was not exercised. No FPS claim.
Stock map, radio, media, DMB and manual vehicle buttons were not rerun.

## Remaining gates

* First obtain manufacturer service documentation for 96560-A5010GU,
  AV111A5DG, G51, and the exact board revision. With no update medium or
  switch attempts, have an authorized service bench establish whether the
  documented path is read-only before applying it. If attributes can change
  before input, stop. No safe on-unit entry or rollback instructions exist yet.
* On a sacrificial matching platform with independent recovery available,
  require stable power and a verified unit-specific backup. Validate recovery
  without APP and after a second interruption. Compare partition boundaries,
  protected ranges, both FATs, complete files, and cold boot. Stop on any
  mismatch. Use only the manufacturer's independently verified restoration
  route. Never continue an interrupted test on the user's unit.
* Keep software decoding. tests/oasis_lease27_arm.py now rechecks both spans
  on completion, including every page after revocation. Six lifecycles and
  18 quarantines passed. A physical writer fence, cache visibility, exclusive
  DMB ownership, allocator return and final DSS fetch are still unavailable.
* Before broader integration, independently verify warnings, HFP, Bluetooth,
  volume, safe mute and physical rear video with movement, display restoration
  and touch. Stop on stale images, missing warnings, or delayed release.
  Obtain a healthy alternative USB and qualify the entire approved package
  separately. No use of the rejected drive. Same-cable 121 remains deferred.

## Storage

C free 3.622 to 6.476 GiB. D free 28.498 to 40.248 GiB. Logical usage survey,
before and after samples and itemized operations are local in Workspace/astra31
(usage.json, before.json, after.json, install-cache.csv, compact.log, dedupe.log).
Removed 860 completed VS setup cache files (3,841,724,633 bytes). NTFS compressed
33 inactive test files with before/after hashes and linked nine identical MAP
segments between historical test builds only. Detach linked paths before any
in-place changes. No user data, application, game or backup removal. No personal
data backup needed. Existing capture expiry policy unchanged.

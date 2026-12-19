# OASIS A004 • GD13MY.KOR.SOP.00.061.A004

## Current integrated PC build

Vehicle HOLD. Use Workspace/astra32/A004-AV-PC-ONLY-HOLD. Keep earlier
A004 builds distinct by hash. [Candidate](av-candidate.json),
[package and write scope](av-audit.json), [WinCE sessions](av-guest.json),
[linked driver](av-linked.json). The 44-file manifest SHA-256 is
`a2ef91479a994123e792f22510ac80861b77976b8557d23b1433b18aae41ed8b`.
Do not copy this trial or a RAM credential overlay to vehicle media.

The USB driver now has four output slots for 20 ms PCM and three input
slots. The default build flag remains off. The A004-AV build explicitly
uses --playback-four along with --usb-guidance. Compared with WAKE this
adds 3872 bytes to the ARM playback owner and up to 20 ms of queued
audio. The ownership checks, timeout, reset and deferred close remain.
The previous 80 ms failure also occurred after peer pacing. A RAM-only
trace saw an already returned header when service resumed after the
busy deadline. This points to a delayed poll. It does not prove a
hardware underrun. The four-slot build handled the same burst.

The native display keeps up to two adjacent drag samples and reserves
release space during MOVE pressure. The earlier live-audio test missed
the 550,350 waypoint before reverse. With the change that point arrived
and the complete gesture passed. ARM checks exercise wrap, release and
reset. Timing variation and loss upstream remain possible.

### Installed-image evidence

The disposable stock guest followed the OEM menu with .061 checks.
Preparation touched DiskA and settings. APP application wrote 175675
sectors in DiskA only. Normal restore wrote 173395 sectors in DiskA
during application. No observed MBR or protected-area writes. No
format or partitioning. USB-free boots matched 123 and 119 files.
RBMedia_lit.gcf remained contiguous. The one extra directory cluster on
restore is accounted for. No physical power-cut guarantee follows.

The following subsequent boots used only pinned installed sectors,
temporary mutual TLS credentials and RAM preferences. The viewer uses
clock, calibration, NAVI and software GL assists. No substituted DLL in
any --av run. AA used h264bsd and GDI in these runs. Stock BT is the
default. DirectDraw remains available. The DSP block is intentional.
The PC DSP observer and integer FFmpeg are absent from this package.

| Run | Guest options after --av | ACKs | Mixed 10 ms windows at WODM / DMA / host capture | AA visible after reverse, guest ms |
|---|---|---:|---|---:|
| avbt | --auto-bt --strict | 19 | USB audio inactive | 1843 |
| av20 | defaults | 22 | 4 / 0 / 0 | 1882 |
| avguide | --guide-first | 22 | 4 / 0 / 0 | 1911 |
| av40 | --active-rear --blocks 2 --goodbye | 22 | 28 / 22 / 13 | 1843 |
| av80 | --blocks 4 | 22 | 44 / 36 / 37 | 1850 |

Windows overlap by half. Separate tones were detected even in the two
20 ms cases but sustained mixing is unproven. Each USB test included
music, a guide, a restarted music stream and a new phone focus request
after reverse. In av40 WODM reset and close occurred 72.75 and 72.85
guest ms after the reverse event. No further observed WODM write
between close and reverse release. The virtual rear capture reported
55 frames. These observations do not time first moving rear video or
last acoustic output. The new touch triggered a red image after blue.
The peer received its encrypted shutdown reply with cable present.
The listener and window closed, then a menu request succeeded. Other
runs used virtual detach. Concurrent restore precludes speed claims.

Build with tools/oasis32_av.py after the pinned mix5-worker build,
run tools/oasis30_cycle.py A004-av in a new scratch setup, then
tools/oasis32_audit.py --av. Review and pin the three new journals
before tools/oasis32_guest.py virtual-NEW --av. Use
tools/oasis32_view.py --av --check --phone --usb-audio for an offline
private fixture check. Never reuse an output directory. The local
scratch runs left about 31.86 GiB on D and 7.35 GiB on C. All earlier
candidates remain.

### Next device checks

1. Physically replug only the Samsung phone into the PC and unlock.
   Its old AOA instance had no fresh arrival. Confirm a new arrival,
   then run the checked viewer without --check. Verify real app list,
   dashboard and TMAP with a tap and drag. Test both exit and unplug.
   Stop on authentication failure, stale picture or lost touch.
2. With the user's endpoint at a quiet audible level run the host
   loopback with --av. The endpoint reported muted, so playback was
   skipped. This checks render routing, not cabin sound. Confirm A2DP,
   HFP and alert priority on matching hardware, including mute and a
   parked reverse transition. No dedicated notification sink was added.
3. Use only an approved spare for any future vehicle-side write. First
   confirm a documented manual CE route without any write request,
   access to removable media and DiskA, matching geometry, a verified
   stock backup, a healthy independent USB and stable power. Stop if
   these checks cannot be met. No speculative key combinations. The
   emergency path that shrinks the partition is excluded. For a damaged
   FAT use the offline recovery plan in the vehicle boundary below.
   Do not assume that an APP hang triggers the missing-loader fallback.
   Hold field installation pending separate user approval.

## Earlier WAKE PC build

Use Workspace/astra32/A004-WAKE-PC-ONLY-HOLD, identified by the
[archive hashes](wake-candidate.json). Its additional change over the first
A004 is the user-mode startup callback in uComH_New.exe. It observes the
opt-in after NAVI readiness. No automatic CLOCK input. The USB DLL is
identical in both. The installed default remains manual with stock BT.

The [second OEM cycle](wake-audit.json) ran through the .061 menu on
disposable WinCE, then a no-USB cold boot, ordinary OEM restore and another
no-USB cold boot. Preparation touched DiskA and settings. APP application
touched only DiskA (175675 sectors installing, 173395 restoring). Both
allocation tables agreed and the walk found zero orphan clusters. All
123 and 119 files matched respectively. /application retains one extra
owned directory cluster. Do not infer emergency recovery or durable writes.

[Guest records](wake-guest.json) use the three pinned install journals for
subsequent boots, with temporary TLS identity and RAM preferences. No test
DLL was substituted. Calibration, clock, NAVI and GL assists remain.
Use tools/oasis32_guest.py virtual-NEW --wake with unique names per run.

| Profile | Additional options | Evidence |
|---|---|---|
| wbt | --auto-bt --strict | 19 ACKs, no AA tap or menu injection, camera resume, virtual detach and menu. Post-run WAV reader failed on absent BT capture. Archived protocol and screen evidence was checked separately. Reader now requires a WAV only on USB. |
| wusb | none | Manual launch, 22 ACKs, virtual detach and stock menu. All four expected tones detected individually. |
| wbye2 | --goodbye | After reverse, a fresh contact and a phone focus request produced red and fresh audio. Peer requested encrypted shutdown, received its reply, listener and window retired, stock menu responded with cable connected. |
| w40 | --blocks 2 | 40 ms packets. Overlapping 10 ms windows with both synthetic tones at expected attenuation ratio numbered 27 at WODM, 21 at virtual DMA and 18 at host capture. |
| wburst, w80 | --blocks 4 | 80 ms stress failed twice. One guide credit and incomplete music. WODM reset and close preceded focus loss and reverse. |

The original shutdown probe incorrectly required DISPLAY_RELEASED. In
ce_aa_tls.c that string is emitted on a false projection return. The
corrected probe requires the reply plus listener and window teardown.
The menu is explicitly requested after teardown. Camera return to AA
took 1.85 to 1.89 guest seconds in the four completed sessions. These
are functional runs concurrent with restore, unsuitable for speed claims.

At 20 ms the final capture had separate tones without matching mixed
windows. The 40 ms result demonstrates some concurrent samples, not
continuous music. Neither the synthetic peer nor captured PCM proves
speaker output, HFP mixing, automatic player resume or real app behavior.
The phone identity check uses tools/oasis32_view.py --wake --check --phone
--usb-audio without opening USB. The existing AOA device had no new arrival.
Physical replug and low-volume host endpoint confirmation are outstanding.
No vehicle or physical installation media were used. D free space moved
from about 40.5 to 34.75 GiB with both packages and journals retained.
No user data or earlier builds were removed.

## First PC build

See [package](candidate.json), [write scope](audit.json), [linked ARM](linked.json),
[initial session](virtual-1.json) and [post-reverse session](virtual-2.json).
The fresh local path is Workspace/astra32/A004-PC-ONLY-HOLD. The attached
OEM metadata still says GD13MY.KOR.SOP.00.061. Relative to A003 the only
new installed file content is i30usb.dll. The A003 DirectDraw provider is
retained. The audio selection defaults to stock Bluetooth. USB selection
enables music on 4 and mono 16 kHz guidance on 6 when the WaveOut query
succeeds. The shared queue interpolates to 48 kHz and uses one quarter of
music amplitude during guidance. No separate notification sink was offered.
A timeout or loss of ownership cannot authorize freeing an OS-owned buffer.

The actual PE uses h264bsd and DirectDraw. The selected VID1 mode is blocked
before acquisition, including when software is available. No DSP observer,
FFmpeg or forced NEON. d24cf96 strengthens the separate ARM lease policy at
publication, scan end and release. The missing facts are a DMB-exclusive
allocator, physical writer completion, coherent cache visibility, proof of
last DSS fetch and confirmed unmap on cancellation. Mailbox success is
insufficient. No real DSP output or vehicle FPS was measured.

## What ran

* The OEM source has 44 files. Five changed, listed in audit.json. The
  installer and its MD5, BSP, MICOM and map payloads are unchanged. APP
  enabled, partitioning and format disabled. Official checks were retained.
* The disposable .061 guest used recorded UI input, staged virtual USB,
  calibration and software GL with an assisted NAVI start. Preparation
  changed DiskA and settings sectors. APP application changed DiskA only.
  No overlay writes were observed outside the partitions or in the reserved
  ranges checked by the observer. This excludes neither hidden physical
  controller effects nor model-specific installer behavior on a real unit.
* Both cold boots were without USB. All 123 candidate files, including the
  retained stock RBMedia_lit.gcf, and all 119 official files after ordinary
  restore were checked. Both FAT views agreed and the allocation walk
  accounted for the chains. The extra restored cluster belongs to the
  Application directory. No physical power-cut durability is inferred.
* The virtual guest starts from the actual install and cold-boot journals,
  with an ephemeral mutual TLS identity and audio preference in RAM. The DLL
  is hash checked before and after provisioning. No injection of a new DLL
  in virtual-1 or virtual-2. This tests a subsequent guest boot from the
  installed state. There is no private credential in the staged firmware.
* Virtual-2 entered through the menu and sent 22 frames with 22 ACKs.
  A tap changed the image from red to green. Reverse suppressed input. A
  new blue image appeared after release, then a new tap requested red.
  A separate phone focus request started 800 Hz audio after return. This
  does not demonstrate automatic resume by an actual player. The peer
  detached and the map menu returned. The camera focus timing does not
  measure the first moving rear pixel. The first two virtual trials ran
  alongside the separate ordinary restoration and are functional tests only.
* Both tones in separate windows cannot establish simultaneous output.
  The linked ARM test checks exact combined and restored samples, while
  the guest capture checks the emulated 44.1 kHz McBSP path resampled for
  the host. The endpoint preflight for audible playback reported unavailable
  or muted. The machine volume and mute were left alone.

## Reproduction

Use the project Python with PYTHONPATH set to tools, src and tests. Build
with tools/build_ce_usb.py using the .061 export table, BearSSL and h264bsd,
and these flags in addition to the compiler and source paths.

```
--device-build --runtime-acceleration --night-sensor --audio-playback --audio-capture
--aoa-manufacturer Hyundai --directdraw-output --neon-bgra-opt-in --video-worker --usb-guidance
```

The corrected ABI description in mix2-worker has the same PE SHA-256 as
mix-worker. GNU linker warnings about differing wchar_t sizes in helper
objects were observed. No claim of exhaustive ABI compatibility.
tools/oasis32_package.py requires a new destination. tools/oasis30_cycle.py
A004 requires a new cycle folder. Do not overwrite the archived trial.
tools/oasis32_audit.py reads its results. tools/oasis32_view.py --check
--phone --usb-audio verifies the existing snapshot and the private RAM-only
test mount without opening a phone connection. tools/oasis32_guest.py
virtual-NEW uses only a virtual phone. New OEM runs require deliberate
review of the three journal pins before reuse.

## Vehicle boundary

Hard-brick exposure from changing the boot chain is reduced by limiting
the update to APP. The official updater itself and MMC still carry risks.
An interrupted deletion, FAT split or stalled APP can leave a powered
unit without usable UI or camera. An automatic recovery feature is not a
requirement. The [manual fallback](../recovery29.md) reached Explorer and
a reader on DiskB with no APP in a disposable guest. No proof exists for
entry on AV111A5DG or a full manual recovery there. A loader that starts
then stalls may never invoke Explorer. The emergency path with observed
partition shrink remains unsuitable.

First identify a service-documented read-only entry on a matching spare,
with no update medium attached and no erase, format or repair request.
Stop at any write prompt or unexpected reset. Require evidence of actual
DiskA and removable-media access and a verified backup with matching
partition geometry before approving any destructive bench test. If the
filesystem is inconsistent, do not copy files onto it. Use offline service
recovery with the verified unit-specific backup. No guessed service input.
Vehicle installation still requires separate approval, a healthy qualified
medium, stable power, field credentials, working recovery and verification
of camera, DMB, calls, warnings, volume and real vehicle sound.

## Follow-up revisions

[Paired observations](comparison.json). The original package started manually
under Bluetooth preference and retained input, camera and map return. With
i30boot.opt present there was no automatic launch. The device manager lacked
the opt-in NAVI-ready callback. In a disposable RAM-only application revision
the existing startup helper is linked without the PC clock code and without
changing the process entry point. Its input is the stock UI manager plus the
verified prior UI differences. It accepts only the NAVI MAIN acknowledgment
with NAVI already current and no pending switch. The strict run omitted
NAVIMENU and projection input until video. It authenticated, received 19
frames and restored the display. No A2DP radio or HFP call was exercised.

[Second package](wake-candidate.json) keeps the same external A004 and OEM
.061 identifiers and the identical USB DLL. Identify the revision by hash.
The virtual-autobt-wake-strict-1 run is only a precursor on the first
package's in-memory image. Use tools/oasis32_wake.py and
tools/oasis30_cycle.py A004-wake with separate new destinations.

A different experimental change delays an overdue isolated music packet
while an active guidance stream is empty. Both ARM vectors first failed at
return 13 and passed with the new window. On WinCE, 10 ms spectral windows
with half overlap and the 400/1200 Hz amplitude ratio rose from 4 to 57 at
the driver boundary and from 0 to 4 on the virtual DMA path. The final
20 ms output detector found zero guidance windows in that experiment.
Neither package uses OASIS_MIX_WINDOW_TRIAL. These signatures are specific
to the synthetic input. No claim of sustained cabin mixing.

# CE USB media and guidance WaveOut trial

The isolated `--guidance-trial` build routes media (channel 4, stereo 48 kHz
S16LE) and guidance (channel 6, mono 16 kHz S16LE) through one projection
WaveOut lease. It leaves the normal build path intact. The build script and C
header reject a device build with this experiment enabled. No system alert
sink is advertised.

The projection worker owns one staged packet and one 20 ms PCM block per
stream. Each packet receives one channel-specific ACK when all PCM is queued.
This ACK records bounded receiver acceptance. The virtual CE mixer renders
media at 75% of its original sample amplitude only in frames containing
queued guidance. Both stereo samples use signed `sample * 3 / 4` rounded
toward zero before guidance is added and the result saturates to S16.
Guidance samples of zero still occupy timeline frames. The first frame after
the last queued guidance sample restores full media amplitude, including the
padding of a short guidance block. The worker gives the streams a 20 ms
coalescing interval and can zero-pad a short guidance tail after its deadline.
A busy WaveOut keeps the selected PCM queued. A channel STOP/CLOSE drops its
own pending packet and PCM. If no queued work remains, STOP discards the
stopped stream's presentation deadline too. Focus loss releases the lease and drops both
streams without returning credits for discarded pending packets. STOP cannot
withdraw PCM already accepted by WaveOut. A STOP received before the tail
deadline can discard a previously acknowledged short block.

The ARM test runs the actual CE projection dispatch against a scripted wire
and WaveOut double. It checks media/guidance ACK routing, full output blocks
sample by sample, saturation, tick wrap, a busy/retry sequence, independent
STOP/CLOSE, paced short-tail padding, preemption with a held credit, and
normal GOODBYE versus malformed guidance exit. Tests do not model concurrent
WinCE driver ownership changes after the last foreground check. Live AA
peer pacing, Bluetooth/HFP, OEM attenuation, speaker output, and stock
warning/reverse priority require separate evidence before promotion.

Run with the existing Phase 2 Python environment and pinned `aasdk.pb`:

```powershell
$env:PYTHONPATH = 'src;tools;tests'
python -B -m unittest test_ce_audio_preemption test_guidance_services test_guidance_resampler test_guidance_build_guard
```

Use the pinned compiler, ROM exports, BearSSL and h264bsd paths for an isolated
build:

```powershell
python -B tools/build_ce_usb.py --compiler $gcc --rom-exports $exports --bearssl-source $bearssl --h264-source $h264bsd --virtual-lcd-bench --audio-playback --guidance-trial $output
```

## Driver ownership and criteria for a standard build

The ARM ownership fixture runs the common mixer into the production
`ce_wave.c` playback backend with mocked WinMM calls. It fills every prepared
header, tests a different mixed frame against a busy driver-owned slot, and
compares every retained PCM sample. It then returns one slot and confirms
that the pending frame is submitted once. A single-channel STOP preserves
peer audio. A failed reset after global STOP keeps the queued header and its
PCM alive, blocks a second lease, and allows cleanup only once reset succeeds.
This models driver return codes and buffer ownership. A reset failure may
leave already submitted PCM playing on a real unit.

Focused reproduction in the same Python environment:

```powershell
python -B -m unittest test_ce_audio_preemption.AudioPreemption.test_wave_retries_pending_closes_without_acquiring_or_touching_active_leases
```

Keep the experiment out of the standard build until these boundaries are
verified:

1. On the authorized WinCE guest, capture PCM after the stock wave driver
   and verify real host playback while a phone sends overlapping media and
   guidance. Verify both directions of channel STOP/restart, short guidance
   followed immediately by STOP, and late packets after focus loss. The
   trial can currently fail the projection when it receives unfocused PCM.
2. Establish the OEM priority and attenuation policy, including the point
   at which warnings, HFP and rear-camera priority take effect. The current
   25% reduction is an experimental PCM policy. The driver's ownership after
   submission determines what can still be playing when the stock source takes over.
3. Establish what the WinCE driver does after reset or close failure,
   including delayed completion and process/DLL shutdown. Record the
   time from stock priority signal to release and resumed stock output.
   The ARM mock cannot determine those properties.
4. Check the gain policy and resource impact on the device, including
   scheduler timing, queue footprint, CPU time, and audible clipping. Keep
   the separate system-alert service unadvertised until its phone format,
   focus, channel and lifecycle are demonstrated.

The legacy isolated queue fixtures still exercise unity mode. The CE wire
fixture enables attenuation and verifies two separate short packets produce
six attenuated stereo frames, then restores media for the rest of the same
output block. It also covers busy retry, STOP before the tail deadline, and
media timing after discarding a solitary guidance tail. The separate sine
reference compares positive and negative samples, both stereo channels,
signed rounding and saturation. A guide packet arriving near a media deadline
can wait for a subsequent output block while its short-tail deadline matures.

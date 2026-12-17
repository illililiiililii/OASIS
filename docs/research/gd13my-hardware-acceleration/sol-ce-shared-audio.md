# CE USB media and guidance WaveOut trial

The isolated `--guidance-trial` build routes media (channel 4, stereo 48 kHz
S16LE) and guidance (channel 6, mono 16 kHz S16LE) through one projection
WaveOut lease. It leaves the normal build path intact. The build script and C
header reject a device build with this experiment enabled. No system alert
sink is advertised.

The projection worker owns one staged packet and one 20 ms PCM block per
stream. Each packet receives one channel-specific ACK when all PCM is queued.
This ACK records bounded receiver acceptance. The output uses unity mixing
with S16 saturation and no ducking. The worker gives the streams a 20 ms
coalescing interval and can zero-pad a short guidance tail after its deadline.
A busy WaveOut keeps the selected PCM queued. A channel STOP/CLOSE drops its
own pending packet and PCM. Focus loss releases the lease and drops both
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

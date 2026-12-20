"""Opt-in audible host check. Plays a quiet synthetic tone through WaveOut.

Captures only Windows render-endpoint spectral counts. Never opens a microphone,
changes endpoint controls, or qualifies actual CE audio or physical speakers.
"""
import argparse
import json
import math
from pathlib import Path
from queue import Queue
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread
import time

from i30_receiver.audio import AudioMixer, GUIDANCE, MUSIC, pcm_bytes
from i30_receiver.audio_win import IN_QUEUE, WavePlayback, wave_devices


def capture(exe, play=None):
    with subprocess.Popen([str(exe)], stdout=subprocess.PIPE, text=True, encoding='ascii') as proc:
        first_line = Queue()
        Thread(target=lambda: first_line.put(proc.stdout.readline()), daemon=True).start()
        try:
            line = first_line.get(timeout=6).strip()
            if line != 'READY':
                raise RuntimeError(line or f'Loopback could not start (exit {proc.poll()})')
            if play is not None:
                play()
            data, _ = proc.communicate(timeout=6)
            if proc.returncode != 0:
                raise RuntimeError(f'Loopback failed with exit {proc.returncode}')
            return json.loads(data)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()


def tone(fmt, frequency, amplitude):
    return pcm_bytes(round(amplitude * math.sin(2 * math.pi * frequency * i / fmt.rate))
                     for i in range(fmt.rate // 50) for _ in range(fmt.channels))


def play_tones(playback):
    mix = AudioMixer(WavePlayback(playback))
    music, guidance = tone(MUSIC, 650, 1200), tone(GUIDANCE, 1300, 900)
    try:
        mix.tick(0)
        mix.push('audio', music)
        mix.push('guidance', guidance)
        mix.tick(0)
        for block in range(1, 13):
            cutoff = time.monotonic() + 0.15
            while mix.open and not mix.output.ready():
                if time.monotonic() >= cutoff:
                    raise RuntimeError('WinMM output did not return a queued buffer')
                time.sleep(0.002)
            mix.tick(block * 0.020001)
            if block < 12:
                mix.push('audio', music)
                mix.push('guidance', guidance)
            time.sleep(0.02)
        while any(header.flags & IN_QUEUE for _, header in mix.output.buffers):
            if time.monotonic() >= cutoff:
                raise RuntimeError('WinMM output was not drained')
            time.sleep(0.002)
        if mix.blocks_written != 12:
            raise RuntimeError(f'Expected 12 submitted blocks; got {mix.blocks_written}')
        return mix.blocks_written
    finally:
        mix.close()


def play_ce_block(playback, block):
    # Render only the accepted synthetic CE output, no Python remix.
    return play_blocks(playback, [block] * 12)


def play_blocks(playback, blocks):
    output = WavePlayback(playback)
    output.start()
    try:
        for block in blocks:
            deadline = time.monotonic() + .25
            while not output.ready():
                if time.monotonic() >= deadline:
                    raise RuntimeError('Host buffer not returned')
                time.sleep(.002)
            output.write(block)
        deadline = time.monotonic() + 1
        while any(header.flags & IN_QUEUE for _, header in output.buffers):
            if time.monotonic() >= deadline:
                raise RuntimeError('Host buffer still queued')
            time.sleep(.002)
        return len(blocks)
    finally:
        output.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--zig', required=True, type=Path)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--utc', action='store_true')
    mode.add_argument('--a006', action='store_true')
    mode.add_argument('--a005', action='store_true')
    mode.add_argument('--av', action='store_true')
    mode.add_argument('--a004', action='store_true')
    mode.add_argument('--ce-wire', action='store_true')
    args = parser.parse_args()
    block = None
    if args.a004 or args.av or args.a005 or args.a006 or args.utc:
        from oasis32_linked import session
        block = session(tones=True, av=args.av, a005=args.a005, a006=args.a006, utc=args.utc)
    elif args.ce_wire:
        from test_terra_duck_wire import run_vector
        block = run_vector(650, 650, 1300, 1200, 900)
    outputs = [row for row in wave_devices() if row['direction'] == 'playback']
    if len(outputs) != 1 or 'realtek' not in outputs[0]['name'].casefold():
        raise SystemExit('Expected the single local Realtek speaker endpoint')
    with TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        executable = Path(temp) / 'host-loopback.exe'
        source = Path(__file__).with_name('oasis_host_render_loopback.cpp')
        subprocess.run([str(args.zig), 'c++', '-O2', str(source), '-lole32',
                        '-o', str(executable)], check=True)
        baseline = capture(executable)
        blocks = []
        if baseline['matching_windows']:
            raise SystemExit('Test tones already present before playback')
        device = outputs[0]['device']
        observed = capture(executable, lambda: blocks.append(
            play_ce_block(device, block) if block else play_tones(device)))
    from hashlib import sha256
    print(json.dumps({'ce_arm_block_sha256': sha256(block).hexdigest() if block else None,
                      'endpoint': outputs[0]['name'], 'submitted_20ms_blocks': blocks[0],
                      'quiet_control': baseline, 'output': observed, 'scope': 'WASAPI render loopback'},
                     ensure_ascii=False, indent=2))
    if (baseline['matching_windows'] or observed['matching_windows'] < 5 or
            not baseline['endpoint_settings_equal'] or not observed['endpoint_settings_equal']):
        raise SystemExit('Host render loopback evidence did not meet the acceptance checks')


if __name__ == '__main__':
    main()

"""Replay two short contiguous, untouched synthetic WinCE capture excerpts once each.
No microphone, volume changes, user recordings or frequency substitution.
"""
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import wave

from oasis_host_render_loopback import capture, play_blocks, wave_devices

SHA = '47f12633cd9aeff8f21d8cc7071bac5f6cbb6378cf4d62fcad025235e1ffe7d0'


def clips(path):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError('only the reviewed virtual-chain39-guide2 fixture is allowed')
    with wave.open(io.BytesIO(data)) as f:
        if f.getparams()[:3] != (2, 2, 48000):
            raise ValueError('unexpected format')
        for start in (341, 727):
            f.setpos(start * 960)
            blocks = [f.readframes(960) for _ in range(20)]
            if any(len(b) != 3840 for b in blocks):
                raise ValueError('short excerpt')
            yield blocks


def main(zig, wav):
    mix, resume = clips(Path(wav))
    outputs = [d for d in wave_devices() if d['direction'] == 'playback']
    if len(outputs) != 1 or 'realtek' not in outputs[0]['name'].casefold():
        raise SystemExit('expected single local Realtek endpoint')
    device = outputs[0]['device']
    with TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        exe = Path(tmp) / 'render.exe'
        source = Path(__file__).with_name('oasis_host_render_loopback.cpp')
        subprocess.run([zig, 'c++', '-O2', '-DOASIS_CHAIN39_CAPTURE', str(source),
                        '-lole32', '-o', str(exe)], check=True)
        quiet = capture(exe)
        print('quiet', json.dumps(quiet))
        if not quiet['endpoint_settings_equal'] or any(quiet['peak_' + f] > .0005
                                                       for f in ('400', '1200', '800')):
            raise SystemExit('inconclusive endpoint baseline')
        results = []
        for tag, blocks in [('mixed', mix), ('after-rear', resume)]:
            count = []
            stats = capture(exe, lambda: count.append(play_blocks(device, blocks)))
            print(tag, json.dumps(stats))
            if count != [20] or not stats['endpoint_settings_equal']:
                raise SystemExit('incomplete or changed endpoint')
            results.append(stats)
        if not results[0]['matching_windows'] or results[1]['peak_800'] < .004:
            raise SystemExit('missing render signature')


if __name__ == '__main__':
    main(*sys.argv[1:])

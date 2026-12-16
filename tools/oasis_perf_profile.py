"""Opt-in Python boundary profile for disposable virtual OASIS runs.

Run ONLY when the active real-phone/WinCE session is finished. This tool does
not provision images, ports or USB isolation. cProfile perturbs timings and
cannot resolve samples inside native Unicorn / C64x libraries.
"""
import argparse
import cProfile
import json
import os
from pathlib import Path
import pstats
import runpy
import sys
import time

TOOLS = Path(__file__).resolve().parent
ALLOWED = {'emulate_gd13my.py', 'oasis_aa_guest.py', 'oasis_stream_guest.py'}
p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--target', required=True, choices=sorted(ALLOWED))
p.add_argument('--output', required=True, type=Path)
p.add_argument('target_args', nargs=argparse.REMAINDER)
a = p.parse_args()
args = a.target_args[1:] if a.target_args[:1] == ['--'] else a.target_args
if any('phone' in x.lower() or 'usb' in x.lower() for x in args):
    p.error('phone/USB arguments are forbidden in this profiler')
if a.output.exists():
    p.error('refusing to overwrite profile output')
prof = cProfile.Profile(); wall = time.perf_counter(); cpu = time.process_time()
status = 'ok'; error = None
sys.argv = [str(TOOLS / a.target), *args]
sys.path.insert(0, str(TOOLS))
try:
    prof.enable()
    runpy.run_path(str(TOOLS / a.target), run_name='__main__')
except BaseException as ex:
    status = 'failed'; error = f'{type(ex).__name__}: {ex}'
    if isinstance(ex, (KeyboardInterrupt, SystemExit)) and getattr(ex, 'code', 1) in (None, 0):
        status, error = 'ok', None
finally:
    prof.disable()
    entries = []
    for (filename, lineno, name), (cc, nc, tt, ct, _) in pstats.Stats(prof).stats.items():
        entries.append({'function': name, 'file': os.path.basename(filename), 'line': lineno,
                        'calls': nc, 'primitive_calls': cc, 'self_s': tt, 'cumulative_s': ct})
    result = {'target': a.target, 'status': status, 'error': error,
              'wall_s': time.perf_counter()-wall, 'process_cpu_s': time.process_time()-cpu,
              'scope': 'Python deterministic profile; native internals unattributed; timings include profiler overhead',
              'top_self': sorted(entries, key=lambda x: x['self_s'], reverse=True)[:80],
              'top_cumulative': sorted(entries, key=lambda x: x['cumulative_s'], reverse=True)[:80]}
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with a.output.open('x', encoding='utf-8') as f: json.dump(result, f, indent=2)
if status != 'ok': sys.exit(1)

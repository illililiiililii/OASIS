"""Opt-in snapshot-reader experiment around the existing virtual DSP runner.

Use only for isolated PC tests; does not edit the viewer or claim physical DSP.
The real stream runner still validates LCD, ACK, IRQ and buffer ownership.
"""
import argparse
import json
import os
import sys
from pathlib import Path
from threading import Event, Thread

import psutil

parser = argparse.ArgumentParser()
parser.add_argument('--snapshot-metrics', type=Path, required=True)
parser.add_argument('--baseline', action='store_true', help='Use original read path with the same memory watch')
known, remaining = parser.parse_known_args()
if known.snapshot_metrics.exists():
    parser.error('metrics file already exists')
if psutil.disk_usage('D:/').free < 8 * 1024**3:
    parser.error('D: requires at least 8 GiB free')

import view_gd13my as viewer
import oasis_stream_guest as stream
from oasis_perf_snapshot import SnapshotReader

if psutil.virtual_memory().available < 512 * 1024**2:
    parser.error('available RAM below 512 MiB after imports')
own_pids = {os.getpid(), *(parent.pid for parent in psutil.Process().parents())}
for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        if proc.pid in own_pids:
            continue
        name = (proc.info['name'] or '').lower()
        command = ' '.join(proc.info['cmdline'] or []).lower()
        if name.startswith('python') and any(x in command for x in (
                'oasis_perf_boot.py', 'oasis_stream_guest.py', 'oasis_live_phone.py',
                'view_gd13my.py', 'emulate_gd13my.py', 'oasis_perf_stream_snapshot.py')):
            parser.error(f'another guest candidate is active: pid {proc.pid}')
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        continue

old_init = viewer.WindowedRun.__init__
instances = []
stop = Event()
min_available = [psutil.virtual_memory().available]
memory_abort = [False]


def watch_memory():
    while not stop.wait(1):
        available = psutil.virtual_memory().available
        min_available[0] = min(min_available[0], available)
        if available < 256 * 1024**2:
            memory_abort[0] = True
            for instance, _ in instances:
                instance.closing.set()
            return


def init_with_reader(self, *args, **kwargs):
    old_init(self, *args, **kwargs)
    if known.baseline:
        instances.append((self, None))
        return
    reader = SnapshotReader(self.cpu)
    capture = self.display.capture_rgb

    def cached_capture(read_ram, contains_ram):
        if getattr(read_ram, '__self__', None) is self.cpu:
            return capture(reader, contains_ram)
        return capture(read_ram, contains_ram)

    self.display.capture_rgb = cached_capture
    instances.append((self, reader))


viewer.WindowedRun.__init__ = init_with_reader
watcher = Thread(target=watch_memory, daemon=True)
watcher.start()
sys.argv = [str(Path(stream.__file__)), *remaining]
try:
    stream.main()
finally:
    stop.set()
    watcher.join()
    mem = psutil.Process().memory_info()
    result = {'scope': 'virtual guest, experimental reader or matching baseline; see stream.json for validation',
              'baseline': known.baseline,
              'host_min_available_bytes': min_available[0], 'host_memory_abort': memory_abort[0],
              'peak_rss_bytes': getattr(mem, 'peak_wset', None),
              'process_page_faults': getattr(mem, 'num_page_faults', None),
              'instances': [None if reader is None else
                            {'hits': reader.hits, 'misses': reader.misses, 'changes': reader.changes,
                             'fallbacks': reader.fallbacks, 'size_counts': dict(reader.size_counts)}
                            for _, reader in instances]}
    known.snapshot_metrics.parent.mkdir(parents=True, exist_ok=True)
    known.snapshot_metrics.write_text(json.dumps(result, indent=2), encoding='utf-8')
if memory_abort[0]:
    raise SystemExit('stopped: host memory below 256 MiB')

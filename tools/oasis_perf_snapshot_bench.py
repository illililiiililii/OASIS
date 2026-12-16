"""Check cached snapshot reads against actual Unicorn and LCD composition."""
import json
import statistics
import time
import gc
import weakref
from types import SimpleNamespace

from unicorn import Uc, UcError, UC_ARCH_ARM, UC_MODE_ARM

from gd13my_display import LcdDisplay, uyvy_rgb_software
from oasis_perf_snapshot import SnapshotReader, install_snapshot_reader


def main():
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    base, secondary, overlay, total = 0x100000, 0x300000, 0x400000, 0x400000
    cpu.mem_map(base, total)
    reader = SnapshotReader(cpu)
    cpu.mem_write(base, b'\x00\x01\x00\xff' * 1024)
    old = reader(base, 4096)
    if old != cpu.mem_read(base, 4096) or reader(base, 4096) is not old:
        raise AssertionError('initial or stable snapshot mismatch')
    cpu.mem_write(base + 2001, b'\x77')
    if reader(base, 4096) != cpu.mem_read(base, 4096) or old[2001] == 0x77:
        raise AssertionError('changed read or historical snapshot mutated')
    prior = reader(base, 4096)
    cpu.mem_unmap(base, 4096)
    cpu.mem_map(base, 4096)
    cpu.mem_write(base, b'\x31' * 4096)
    if reader(base, 4096) != cpu.mem_read(base, 4096) or prior == reader(base, 4096):
        raise AssertionError('same physical address reused with different contents')
    if reader(base, 2048) != cpu.mem_read(base, 2048) or reader(base, 4096) != cpu.mem_read(base, 4096):
        raise AssertionError('same address with changed lengths')
    for fn in (cpu.mem_read, reader):
        try:
            fn(0x900000, 32)
        except UcError:
            pass
        else:
            raise AssertionError('unmapped read must fail')
    cpu.mem_map(0x900000, 4096)
    cpu.mem_write(0x900000, b'\x59' * 32)
    if reader(0x900000, 32) != cpu.mem_read(0x900000, 32):
        raise AssertionError('reaccess after unmapped read')
    for offset in (0, 4096, 8192, 12288, 16384):
        if reader(base + offset, 64) != cpu.mem_read(base + offset, 64):
            raise AssertionError('bounded cache eviction mismatch')
    bounded = SnapshotReader(cpu, max_bytes=1024)
    if bounded(base, 1025) != cpu.mem_read(base, 1025) or bounded.fallbacks != 1:
        raise AssertionError('oversize fallback mismatch')
    padded_span = 479 * 3200 + 1600
    prior_padded = reader(base, padded_span)
    last = cpu.mem_read(base + padded_span - 1, 1)[0]
    cpu.mem_write(base + padded_span - 1, bytes((last ^ 0xff,)))
    changed_padded = reader(base, padded_span)
    if changed_padded != cpu.mem_read(base, padded_span) or changed_padded[-1] == prior_padded[-1]:
        raise AssertionError('last visible byte of padded framebuffer was missed')

    def contains(addr, size):
        return base <= addr and addr + size <= base + total

    def display(w, h, video=False, key=None, uyvy=False, alpha=None):
        d = LcdDisplay()
        geometry = ((h - 1) << 16) | (w - 1)
        d.active = (base, 0, geometry, 0x0d, 1, 1)
        if video:
            d.video = (secondary, 0, geometry, 0x0d, 1, 1)
        if uyvy:
            d.uyvy = ((overlay, 0, geometry, 0x17, 1, 1, geometry),)
            d.uyvy_converter = uyvy_rgb_software
        d.color_key = key
        d.global_alpha = alpha
        return d

    # Three layouts, unchanged reads, changes in either plane and cache reuse.
    layouts = ((False, None, False, None), (True, 0x100, False, None),
               (True, 0x7788, False, None), (False, None, True, None),
               (True, 0x100, True, None), (True, 0x100, True, (70, 200)))
    for video, key, uyvy, alpha in layouts:
        width, height = 16, 8
        cpu.mem_write(base, bytes(range(256)))
        cpu.mem_write(secondary, bytes(reversed(range(256))))
        cpu.mem_write(overlay, bytes((128, 40, 128, 60)) * 64)
        a, b = display(width, height, video, key, uyvy, alpha), display(width, height, video, key, uyvy, alpha)
        for i in range(12):
            address = (base, secondary, overlay)[i % 3]
            cpu.mem_write(address + (i * 13) % 256, bytes((i,)))
            baseline = a.capture_rgb(cpu.mem_read, contains)
            cached = b.capture_rgb(reader, contains)
            if baseline != cached:
                raise AssertionError((video, key, uyvy, alpha, i))
            if uyvy and cached[0].get('uyvy_planes') != 1:
                raise AssertionError('expected UYVY plane was not active')
            if video and key == 0x100 and b._last_scanout[3] is None:
                raise AssertionError('expected keyed backdrop was not active')
            if a.capture_rgb(cpu.mem_read, contains) != b.capture_rgb(reader, contains):
                raise AssertionError('stable layout mismatch')

    baseline = display(16, 8)
    run = SimpleNamespace(cpu=cpu, display=display(16, 8))
    from copy import copy
    installed = install_snapshot_reader(run, audit=True)
    probe = copy(run.display)
    probe.capture_rgb(cpu.mem_read, contains)
    if run.display._last_scanout is not None or installed.compared != 1:
        raise AssertionError('probe altered live display or skipped reference')
    del probe
    if run.display.capture_rgb(cpu.mem_read, contains) != baseline.capture_rgb(cpu.mem_read, contains):
        raise AssertionError('viewer installer output mismatch')
    if not installed.misses:
        raise AssertionError('viewer installer did not use snapshot reader')
    fallback = lambda address, length: cpu.mem_read(address, length)
    before = installed.hits + installed.misses
    run.display.capture_rgb(fallback, contains)
    if installed.hits + installed.misses != before:
        raise AssertionError('unrelated reader was unexpectedly replaced')
    display_ref = weakref.ref(run.display)
    del run
    gc.collect()
    if display_ref() is not None:
        raise AssertionError('viewer installer retained the closed display')

    width, height = 800, 480
    size = width * height * 2
    cpu.mem_write(base, b'\x12\x34' * (width * height))
    runs = []
    for _ in range(3):
        row = {}
        for label, read in (('baseline', cpu.mem_read), ('cached', reader)):
            d = display(width, height)
            d.capture_rgb(read, contains)
            start = time.perf_counter()
            for _ in range(100):
                d.capture_rgb(read, contains)
            row[label + '_unchanged_s'] = time.perf_counter() - start
            start = time.perf_counter()
            for i in range(8):
                cpu.mem_write(base + i, bytes((cpu.mem_read(base + i, 1)[0] ^ 0xff,)))
                d.capture_rgb(read, contains)
            row[label + '_changed_s'] = time.perf_counter() - start
        runs.append(row)
    print(json.dumps({'scope': 'Synthetic Unicorn RAM and LCD buffers, not guest FPS',
                      'layout_cases': len(layouts), 'pixels_each': [16, 8],
                      'unchanged_reads_per_trial': 100, 'changed_reads_per_trial': 8,
                      'runs': runs, 'hits': reader.hits, 'misses': reader.misses, 'changes': reader.changes,
                      'unchanged_median_baseline_s': statistics.median(x['baseline_unchanged_s'] for x in runs),
                      'unchanged_median_cached_s': statistics.median(x['cached_unchanged_s'] for x in runs)}, indent=2))


if __name__ == '__main__':
    main()

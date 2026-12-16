"""Check that copying an LCD display never updates the original display cache."""
from copy import copy
import json
from types import SimpleNamespace
from threading import Thread

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from gd13my_display import LcdDisplay
from oasis_perf_snapshot import install_snapshot_reader


def main():
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    base = 0x100000
    cpu.mem_map(base, 0x1000)
    cpu.mem_write(base, bytes(range(256)))
    geometry = ((8 - 1) << 16) | (16 - 1)
    display = LcdDisplay()
    display.active = (base, 0, geometry, 0x0d, 1, 1)
    reader = install_snapshot_reader(SimpleNamespace(cpu=cpu, display=display), audit=True)
    contains = lambda addr, size: base <= addr and addr + size <= base + 0x1000
    _, original_frame = display.capture_rgb(cpu.mem_read, contains)
    clone = copy(display)
    cpu.mem_write(base, b'\xff\xff')
    _, clone_frame = clone.capture_rgb(cpu.mem_read, contains)
    original_unchanged = display._last_capture[1] is original_frame
    clone_changed = clone_frame != original_frame
    clone_owns_result = clone._last_capture[1] is clone_frame
    before = reader.hits + reader.misses
    thread_result = []
    thread = Thread(target=lambda: thread_result.append(clone.capture_rgb(cpu.mem_read, contains)))
    thread.start()
    thread.join()
    other_thread_fell_back = reader.hits + reader.misses == before and thread_result[0][1] == clone_frame
    audit_compares = reader.compared >= 2
    result = {'scope': 'actual Unicorn memory, independent copied LCD state',
              'original_cache_unchanged': original_unchanged,
              'clone_frame_changed': clone_changed, 'clone_owns_result': clone_owns_result,
              'other_thread_fell_back': other_thread_fell_back, 'audit_compares': audit_compares}
    print(json.dumps(result, indent=2))
    if not all((original_unchanged, clone_changed, clone_owns_result, other_thread_fell_back, audit_compares)):
        raise SystemExit(1)


if __name__ == '__main__':
    main()

"""Exercise fe25087 FAT audit components on synthetic in-memory inputs only."""
import argparse
import json
import subprocess
import sys
import time
import tracemalloc
import types
from pathlib import Path
from struct import pack_into
from tempfile import TemporaryDirectory
from unittest.mock import patch


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--astra-repo', required=True, type=Path)
    p.add_argument('--output', required=True, type=Path)
    args = p.parse_args()
    sys.path.insert(0, str(args.astra_repo / 'tools'))
    source = subprocess.check_output(['git', '-C', str(args.astra_repo), 'show',
                                      'fe25087:tools/audit_gd13my_oem_app.py'])
    mod = types.ModuleType('pinned_audit')
    exec(compile(source, 'fe25087:tools/audit_gd13my_oem_app.py', 'exec'), mod.__dict__)
    from pyfatfs.PyFat import PyFat
    outcomes = []
    def run(name, expected, fn):
        tracemalloc.start()
        start = time.perf_counter()
        try:
            value = fn()
            outcome = 'accepted'
        except Exception as e:
            value, outcome = f'{type(e).__name__}: {e}', 'rejected'
        elapsed = (time.perf_counter()-start)*1000
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        outcomes.append(dict(case=name, expected=expected, outcome=outcome, result=value,
                             wall_ms=round(elapsed, 3), traced_peak_bytes=peak))
    def allocation(fat, head, size=512):
        disk = PyFat()
        disk.initialized, disk.fat_type, disk.fat = True, PyFat.FAT_TYPE_FAT32, fat
        entry = lambda cluster, length: types.SimpleNamespace(get_cluster=lambda: cluster,
                                      filesize=length, is_directory=lambda: False)
        disk.root_dir = entry(2, 0)
        fs = types.SimpleNamespace(fs=disk, walk=types.SimpleNamespace(dirs=lambda _: []),
                                   _get_dir_entry=lambda _: entry(head, size))
        try:
            return mod.verify_allocation(fs, ['/synthetic'], len(fat)-2)
        finally:
            disk.initialized = False
    end = 0x0fffffff
    run('contiguous', 'accepted', lambda: mod.av_layout([3, 4, 5]))
    run('fragmented', 'accepted_but_noncontiguous', lambda: mod.av_layout([3, 7, 8]))
    run('severely_fragmented_100000', 'accepted_but_noncontiguous',
        lambda: mod.av_layout(range(3, 200003, 2)))
    run('cycle', 'rejected', lambda: allocation([0, 0, end, 4, 3], 3))
    run('out_of_table_reference', 'rejected_expected', lambda: allocation([0, 0, end, 500], 3))
    run('overlong_chain_size_mismatch', 'rejected_expected',
        lambda: allocation([0, 0, end, 4, end], 3, size=1))
    sectors, reserved, fat_sectors = 67000, 32, 520
    volume = bytearray(sectors * 512)
    pack_into('<HBHB', volume, 11, 512, 1, reserved, 2)
    pack_into('<IIHHI', volume, 32, sectors, fat_sectors, 0, 0, 2)
    volume[510:512] = b'\x55\xaa'
    run('matching_fat_copies', 'accepted', lambda: mod.fat32_inventory(volume, 0))
    volume[(reserved + fat_sectors) * 512 + 12] = 1
    run('mismatched_fat_copies', 'detected', lambda: mod.fat32_inventory(volume, 0))
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / 'media').write_bytes(bytes(512))
        (root / 'disk').write_bytes(bytes(512))
        class Broken:
            def __init__(self, *_): pass
            def seek(self, *_): pass
            def read(self, *_): raise OSError('injected read failure')
        with patch.object(mod, 'ARCHIVE_NAMES', ()), patch.object(mod, 'app_files', lambda *_: []), \
             patch.object(mod, 'disk_partition_ranges', lambda _: [{'index': 0, 'lba': (2048, 2048)}]), \
             patch.object(mod, 'AppPartitionOverlay', Broken):
            run('injected_read_error', 'rejected', lambda: mod.audit(root/'media', root/'disk', root, []))
    with args.output.open('x', encoding='utf-8') as f:
        json.dump({'scope': 'component tests, not whole-image audit', 'cases': outcomes}, f, indent=2)
        f.write('\n')


if __name__ == '__main__':
    main()

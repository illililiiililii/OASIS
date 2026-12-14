"""Hold Windows read-only shares during .061 lab installs. Not a physical USB gate."""
from contextlib import contextmanager, ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path

from stage_gd13my_media import host_files

PINS = {
    'four': 'e5ab4578c99d91d520b8dbdc0301c576b8a456bd44e8ab6f0291dd8523e54167',
    'keep': 'b70d6ce2bfb3a7516a032eaa7b61d398f71d9af583ec831736137f5e102d1ad4',
    'return': 'a9c4978d7beb5eacc3d3d8aa6cdb8903bbc0cf0eae484045706c92148a9eb445',
    'official': '817f8e727c245fa673c2cb896b5576301b090d39e9d445adf6c946ed5c591838',
}


@contextmanager
def read_share(path):
    import ctypes as c
    from ctypes import wintypes as w

    kernel = c.WinDLL('kernel32', use_last_error=True)
    create = kernel.CreateFileW
    create.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.DWORD, w.DWORD, w.HANDLE]
    create.restype = w.HANDLE
    close = kernel.CloseHandle
    close.argtypes = [w.HANDLE]
    close.restype = w.BOOL
    # GENERIC_READ, FILE_SHARE_READ only, OPEN_EXISTING, ordinary files.
    handle = create(str(path), 0x80000000, 1, None, 3, 0x80, None)
    if handle == w.HANDLE(-1).value:
        raise c.WinError(c.get_last_error())
    try:
        yield
    finally:
        if not close(handle):
            raise c.WinError(c.get_last_error())


@contextmanager
def bind(root, pin):
    if os.name != 'nt' or root.resolve() != root or root.is_junction() or root.is_symlink():
        raise ValueError('Require absolute local Windows bench directory')
    manifest = root / 'manifest.json'
    if manifest.is_symlink():
        raise ValueError('Unexpected manifest link')
    with ExitStack() as held:
        held.enter_context(read_share(manifest))
        raw = manifest.read_bytes()
        if sha256(raw).hexdigest() != pin:
            raise ValueError('Wrong manifest')
        inventory = json.loads(raw)['files']
        files = host_files(root / 'USB')
        if files.keys() != inventory.keys():
            raise ValueError('Unexpected file set')
        for key, path in files.items():
            held.enter_context(read_share(path))
            if path.stat().st_size != inventory[key]['bytes']:
                raise ValueError('Unexpected length')
        # staged_usb_32k hashes every file through the final mappings before CE.
        yield
        if manifest.read_bytes() != raw or files != host_files(root / 'USB'):
            raise ValueError('Bench tree changed')


if __name__ == '__main__':
    import runpy
    import sys
    profile = sys.argv.pop(1)
    if any(sys.argv.count(i) != 1 for i in ('--volatile-writes', '--staged-usb', '--staged-usb-32k')):
        raise ValueError('Only the disposable 32 KiB OEM observer is supported')
    bundle = Path(sys.argv[sys.argv.index('--staged-usb') + 1])
    with bind(bundle, PINS[profile]):
        sys.argv[0] = str(Path(__file__).with_name('av9_observe.py'))
        runpy.run_path(sys.argv[0], run_name='__main__')

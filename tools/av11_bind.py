"""Hold Windows read-only shares during .061 lab installs. Not a physical USB gate."""
from contextlib import contextmanager, ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path

from stage_gd13my_media import digest, host_files

PINS = {
    'four': 'e5ab4578c99d91d520b8dbdc0301c576b8a456bd44e8ab6f0291dd8523e54167',
    'keep': 'b70d6ce2bfb3a7516a032eaa7b61d398f71d9af583ec831736137f5e102d1ad4',
    'return': 'a9c4978d7beb5eacc3d3d8aa6cdb8903bbc0cf0eae484045706c92148a9eb445',
    'official': '817f8e727c245fa673c2cb896b5576301b090d39e9d445adf6c946ed5c591838',
}


@contextmanager
def read_share(path, *, directory=False):
    import ctypes as c
    from ctypes import wintypes as w

    kernel = c.WinDLL('kernel32', use_last_error=True)
    create = kernel.CreateFileW
    create.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.DWORD, w.DWORD, w.HANDLE]
    create.restype = w.HANDLE
    close = kernel.CloseHandle
    close.argtypes = [w.HANDLE]
    close.restype = w.BOOL
    # For directories allow ordinary file creation, but deny rename/delete
    # on the directory itself while the observer resolves child paths.
    if directory:
        handle = create(str(path), 0x80, 3, None, 3, 0x02000000, None)
    else:
        handle = create(str(path), 0x80000000, 1, None, 3, 0x80, None)
    if handle == w.HANDLE(-1).value:
        raise c.WinError(c.get_last_error())
    try:
        yield
    finally:
        if not close(handle):
            raise c.WinError(c.get_last_error())


@contextmanager
def watch_tree(path):
    """Latch transient subtree changes. This observer cannot roll back writes."""
    import ctypes as c
    from ctypes import wintypes as w

    kernel = c.WinDLL('kernel32', use_last_error=True)
    start = kernel.FindFirstChangeNotificationW
    start.argtypes = [w.LPCWSTR, w.BOOL, w.DWORD]
    start.restype = w.HANDLE
    wait = kernel.WaitForSingleObject
    wait.argtypes = [w.HANDLE, w.DWORD]
    wait.restype = w.DWORD
    close = kernel.FindCloseChangeNotification
    close.argtypes = [w.HANDLE]
    close.restype = w.BOOL
    # File/directory names, attributes, size, last write. Reads are allowed.
    handle = start(str(path), True, 0x1f)
    if handle == w.HANDLE(-1).value:
        raise c.WinError(c.get_last_error())

    def check():
        result = wait(handle, 0)
        if result == 0xffffffff:
            raise c.WinError(c.get_last_error())
        if result != 258:  # Only WAIT_TIMEOUT means no notification.
            raise ValueError('Bench tree changed during observation')

    try:
        yield check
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
        tree = root / 'USB'
        def lock_folder(path):
            if path.is_symlink() or path.is_junction() or path.resolve(strict=True) != path:
                raise ValueError('Unexpected bench directory link')
            held.enter_context(read_share(path, directory=True))
            if path.resolve(strict=True) != path or not path.is_dir():
                raise ValueError('Bench directory changed')

        lock_folder(root)
        lock_folder(tree)
        check = held.enter_context(watch_tree(tree))
        held.enter_context(read_share(manifest))
        raw = manifest.read_bytes()
        if sha256(raw).hexdigest() != pin:
            raise ValueError('Wrong manifest')
        inventory = json.loads(raw)['files']
        files = host_files(tree)
        folders = {parent for path in files.values() for parent in path.parents
                   if tree in parent.parents}
        for folder in sorted(folders, key=lambda path: len(path.parts)):
            lock_folder(folder)
        if files.keys() != inventory.keys():
            raise ValueError('Unexpected file set')
        for key, path in files.items():
            held.enter_context(read_share(path))
            if path.stat().st_size != inventory[key]['bytes']:
                raise ValueError('Unexpected length')
        # Check independently of the later virtual FAT readback.
        if files != host_files(tree):
            raise ValueError('Bench tree changed')
        for key, path in files.items():
            if digest(path) != inventory[key]['sha256']:
                raise ValueError('Unexpected file hash')
        check()
        try:
            yield check
        finally:
            if manifest.read_bytes() != raw or files != host_files(tree):
                raise ValueError('Bench tree changed')
            check()


if __name__ == '__main__':
    import runpy
    import sys
    profile = sys.argv.pop(1)
    if any(sys.argv.count(i) != 1 for i in ('--volatile-writes', '--staged-usb', '--staged-usb-32k')):
        raise ValueError('Only the disposable 32 KiB OEM observer is supported')
    bundle = Path(sys.argv[sys.argv.index('--staged-usb') + 1])
    if any(arg.startswith('--staged-usb=') for arg in sys.argv):
        raise ValueError('Ambiguous USB argument')
    import gd13my_usb_32k as stage
    original = stage.staged_usb_32k
    with bind(bundle, PINS[profile]) as check:
        def guarded(source, selected, stack):
            if selected != bundle:
                raise ValueError('Wrong bundle')
            check()
            result = original(source, selected, stack)
            check()
            return result

        stage.staged_usb_32k = guarded
        sys.argv[0] = str(Path(__file__).with_name('av9_observe.py'))
        try:
            runpy.run_path(sys.argv[0], run_name='__main__')
        finally:
            stage.staged_usb_32k = original

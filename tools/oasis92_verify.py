"""Read-only PC kit verifier. Supply the SHA-256 of the index from a separate receipt."""
from hashlib import file_digest
from pathlib import Path
import json
import os
import re
import stat
import sys


def check(value):
    if not value:
        raise ValueError('invalid kit')


def info(p):
    s = p.lstat()
    check(not s.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT if os.name == 'nt' else not p.is_symlink())
    check(p.resolve(strict=True) == p)
    return s


def digest(p):
    start = info(p)
    check(stat.S_ISREG(start.st_mode))
    with p.open('rb') as stream:
        check(os.path.samestat(start, os.fstat(stream.fileno())))
        result = file_digest(stream, 'sha256').hexdigest()
    end = info(p)
    check(os.path.samestat(start, end) and start.st_size == end.st_size and start.st_mtime_ns == end.st_mtime_ns)
    return result


def inventory(root):
    for child in root.iterdir():
        s = info(child)
        if stat.S_ISDIR(s.st_mode):
            yield from inventory(child)
        else:
            check(stat.S_ISREG(s.st_mode))
            yield child


def verify(root, expected):
    if os.name == 'nt':
        from ctypes import windll
        check(re.fullmatch(r'[A-Za-z]:\\', root.anchor) and windll.kernel32.GetDriveTypeW(root.anchor) == 3)
    info(root)
    index = root/'SHA256.json'
    check(re.fullmatch('[0-9a-f]{64}', expected) and digest(index) == expected)
    rows = json.loads(index.read_bytes())
    check(digest(index) == expected and rows)
    entries = {p.relative_to(root).as_posix():p for p in inventory(root) if p != index}
    check(len(rows) == len(entries) == len({r['path'].casefold() for r in rows}))
    check({r['path'] for r in rows} == entries.keys())
    total = 0
    for r in rows:
        p = entries[r['path']]
        s = info(p)
        if s.st_nlink > 1:
            check(p.name.lower() in ('map.spd.000','map.spd.001','map.spd.002'))
            check(os.name == 'nt' and s.st_file_attributes & stat.FILE_ATTRIBUTE_READONLY)
        check(s.st_size == r['bytes'] and digest(p) == r['sha256'])
        total += s.st_size
    check({p for p in inventory(root)} == set(entries.values()) | {index} and digest(index) == expected)
    return len(rows),total


if __name__ == '__main__':
    try:
        pin, = sys.argv[1:]
        count, size = verify(Path(__file__).absolute().parent, pin.lower())
        print(f'PC file integrity OK: {count} files / {size} logical bytes. Installation HOLD.')
    except (OSError, ValueError, TypeError, KeyError, RuntimeError):
        sys.exit('STOP - use fixed local storage and the external index digest; verify file set and contents.')

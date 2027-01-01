"""Collect a pair of already copied OASIS43 logs on a fixed PC drive, never from a live device."""
import argparse
from pathlib import Path
import sys

from gates45_check import PHASE
from oasis61_field import _local, _read, LOG
from oasis86_bench import FILES

SOURCES = dict.fromkeys(PHASE, LOG) | FILES


def collect(folder, phase):
    if not __debug__ or phase not in SOURCES:
        raise ValueError('unknown stage')
    # Source is the A and B re-read of the same completed run, not two executions.
    root = _local(folder)
    name = SOURCES[phase]
    src = [_local(root/'incoming'/phase/k/'OASIS43')/name for k in ('A','B')]
    if src[0].samefile(src[1]):
        raise ValueError('need two separate reads')
    first, second = map(_read,src)
    if first != second or _read(src[0]) != first or _read(src[1]) != second:
        raise ValueError('unstable log')
    if not first.startswith(b'OASIS43 '+name[:-4].encode()+b' NEW\r\nBEGIN '+name[:-4].encode()+b' tick='):
        raise ValueError('wrong tool or unused media')
    if not first.endswith(b'\r\n') or b'\x00' in first or b'-----BEGIN' in first:
        raise ValueError('incomplete or unexpected log')
    target = root/phase
    target.mkdir()
    for side, data in zip(('A','B'),(first, second)):
        p = target/side
        p.mkdir()
        dest = _local(p)/name
        with dest.open('xb') as f:
            if f.write(data) != len(data):
                raise OSError('short write')
        if _read(dest) != data:
            raise ValueError('readback failed')
    return len(first)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('phase',choices=tuple(SOURCES))
    args = parser.parse_args()
    try:
        print('PC pair copied, bytes per file:',collect(args.folder,args.phase))
        print('Run the offline review. Installation HOLD.')
    except (ValueError, OSError, RuntimeError, KeyError):
        sys.exit('STOP - retain both original reads, check stage, fixed local path and destination.')

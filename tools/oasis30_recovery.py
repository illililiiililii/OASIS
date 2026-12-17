"""OASIS read-only ordered MMC audit, including power loss DURING rollback.

Scratch memory only. Bind the complete stock DiskA, not just the last healthy
FAT. Inputs must be pinned from an independently reviewed run. No block writes.
"""
from contextlib import ExitStack
from hashlib import sha256
import json
import mmap
from av11_bind import read_share
from oasis26_oem import STOCK, DISK_START_LBA, file_hash
from oasis27_analyze import analyze, records
from oasis27_post import apply
from oasis29_admission import STOCK_SHA
from oasis29_shadow import SIZE

BLOCK = 512
RESERVED = 3072
STEP = 128 * BLOCK


def summarize(source, changed):
    """Limit temporary data to two 64KiB reads. Check reserved area first."""
    different = 0
    for start in range(0, SIZE, STEP):
        lhs = source[start:start+STEP]
        rhs = changed[start:start+STEP]
        if len(lhs) != STEP or len(rhs) != STEP:
            raise ValueError('short volume')
        if lhs != rhs:
            if start < RESERVED*BLOCK:
                raise ValueError('changed reserved area')
            different += sum(lhs[i:i+BLOCK] != rhs[i:i+BLOCK] for i in range(0, STEP, BLOCK))
    return different


def undo(source, scratch, limit):
    # Never provide a writable file handle. The only caller uses ACCESS_COPY.
    changed = 0
    for start in range(RESERVED*BLOCK, SIZE, STEP):
        a, b = source[start:start+STEP], scratch[start:start+STEP]
        if a == b:
            continue
        for i in range(0, STEP, BLOCK):
            if a[i:i+BLOCK] == b[i:i+BLOCK]:
                continue
            if changed == limit:
                return changed
            scratch[start+i:start+i+BLOCK] = a[i:i+BLOCK]
            changed += 1
    return changed


def verify(folder, seeds, trace, journal):
    if not __debug__:
        raise ValueError('requires assertions')
    with ExitStack() as stack:
        pins = [(STOCK, STOCK_SHA), *seeds, (folder/'oem.mmc', trace), (folder/'writes.bin', journal)]
        for path, pin in pins:
            stack.enter_context(read_share(path))
            if file_hash(path) != pin:
                raise ValueError('unverified input')
        stats = analyze(folder, seeds)
        if stats['initial_diff'] or not stats['first']:
            raise ValueError('requires clean start and observed divergence')
        cut = stats['last'][-1][-1]
        file = stack.enter_context(STOCK.open('rb'))
        def volume(access):
            return stack.enter_context(mmap.mmap(file.fileno(), SIZE, access=access, offset=2048*BLOCK))
        source, scratch = volume(mmap.ACCESS_READ), volume(mmap.ACCESS_COPY)
        original = sha256(source).hexdigest()
        for path, _ in seeds:
            apply(scratch, path)
        with (folder/'oem.mmc').open('rb') as stream:
            for n, lba, data in records(stream):
                start = (lba-DISK_START_LBA-2048)*BLOCK
                if start < 0 or start+len(data) > SIZE:
                    raise ValueError('out of bounds')
                scratch[start:start+len(data)] = data
                if n == cut:
                    break
        assert scratch[3072*BLOCK:7680*BLOCK] != scratch[7680*BLOCK:12288*BLOCK]
        different = summarize(source, scratch)
        if different < 2:
            raise ValueError('no useful second interruption point')
        first = undo(source, scratch, different//2)
        # Drop progress knowledge and plan from the bytes that remain.
        left = summarize(source, scratch)
        assert first + left == different and first and left
        second = undo(source, scratch, left)
        assert second == left and not summarize(source, scratch)
        assert sha256(scratch).hexdigest() == original and file_hash(STOCK) == STOCK_SHA
        return dict(stats, interrupted_at=cut, rollback_interrupted_after=first,
                    rollback_replanned=second, stock_volume_sha256=original, physical_recovery=False)


if __name__ == '__main__':
    from oasis27_analyze import LAB, PREPARED
    print(json.dumps(verify(LAB, [PREPARED],
        'dcf1b70e9f400058ffd5af096732d4f4c3d2f5a963b04df3f83e74548847c136',
        '0d3e3e55512ad892a6ac8b9d7522233d395feb4891d0ee23c66214f1a7491409'), indent=2))

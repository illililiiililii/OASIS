"""Compare both actual ARM PE images on the same private, memory-only codec vectors."""
from pathlib import Path
import sys
from unicorn import UC_HOOK_BLOCK
from oasis50_compare import packets, wrap
from oasis50_dll import Library


def run(path, units):
    lib = Library(path)
    cpu = lib.cpu
    counter = [0]

    def block(cpu, pc, size, _):
        counter[0] += size // 4

    hook = cpu.hook_add(UC_HOOK_BLOCK, block)
    results = []
    counts = []
    for header, offset in ((True, 0), (False, 2)):
        assert lib.start(b'\x11\x90') == 0
        out = lib.buf + 4096 + offset
        for unit in units:
            au = wrap(unit) if header else unit
            cpu.mem_write(lib.buf, au)
            cpu.mem_write(out-16, b'X' * 4128)
            counter[0] = 0
            assert lib.call('step', lib.buf, len(au), int(header), out) == 4096
            counts.append(counter[0])
            window = cpu.mem_read(out-16, 4128)
            assert window[:16] == window[-16:] == b'X'*16
            results.append(bytes(window[16:-16]))
        assert lib.stop() == 0
    cpu.hook_del(hook)
    lib.detach()
    assert lib.committed == lib.reserved == 0
    print(path.parent.name, lib.image, lib.static, lib.high, counts, flush=True)
    return results, counts


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('requires assertions')
    from itertools import islice
    units = [bytes(p) for p in islice(packets(), 4)]
    (a, old), (b, new) = [run(Path(p), units) for p in sys.argv[1:]]
    assert a == b and any(any(p) for p in a)
    assert all(x > y for x, y in zip(old[:4],new[:4]))
    print('ARM block bytes / 4 saved per step', [x-y for x,y in zip(old,new,strict=True)])

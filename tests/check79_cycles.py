"""ARM decoder ownership regression only. No TLS, AudioFocus or host audio."""
import sys
from itertools import islice
from pathlib import Path
from oasis50_compare import wrap, packets
from oasis50_dll import Library


def cycles(path, units):
    lib = Library(path)
    reference = None
    for i in range(32):
        assert lib.start(b'\x11\x90') == 0
        assert lib.start(b'\x11\x90') == -1
        payload = wrap(units[0])
        for bad in (payload[:-1],payload*2):
            try:
                lib.decode(bad, True)
            except ValueError:
                continue
            raise AssertionError('bad header accepted')
        result = [lib.decode(wrap(u) if i%2 else u, bool(i%2)) for u in units]
        if reference is None:
            reference = result
        assert reference == result
        assert lib.stop() == lib.stop() == 0
        assert lib.call('used') == 0
    lib.detach()
    assert not lib.reserved and not lib.committed
    print(path.parent.name, '32 cycles, peak, high, final:',lib.peak,lib.high,lib.committed)
    return reference


if __name__=='__main__':
    if not __debug__:
        raise ValueError('requires assertions')
    units = [bytes(p) for p in islice(packets(),3)]
    a,b = [cycles(Path(p),units) for p in sys.argv[1:]]
    assert len(units)==3 and a==b and any(any(x) for x in a)

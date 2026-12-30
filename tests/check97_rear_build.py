"""Validate A010 resource ordering and the application table entirely in RAM."""
import json
from hashlib import sha256
from struct import unpack_from

import oasis88_package as package
from oasis91_rear import PRIORITY, MEDIA95, candidate, original, index_layout
from check89_artsize import pair
from check89_layout import av_order


def audit(assemble=False):
    if not __debug__:
        raise ValueError('verification required')
    assert tuple(av_order('media95')) == PRIORITY
    stock, enhanced = pair()
    data = candidate(enhanced)
    assert original(data) == enhanced
    for func, arg in ((candidate, stock), (candidate, data), (original, enhanced),
                      (candidate, enhanced[:-1]), (original, data[:-1]+bytes([data[-1]^1]))):
        try:
            func(arg)
        except ValueError:
            continue
        raise AssertionError('unexpected source accepted')
    for profile, old in [('base', False), ('full119', False), ('enhanced', True)]:
        try:
            package.payload(profile, None, None, rear89=old, rear91=True)
        except ValueError:
            continue
        raise AssertionError('unexpected variant')
    index, n, start, shots = index_layout(data)
    assert n == 675 and (index, n, start, shots) == index_layout(enhanced)
    def pos(blob, i):
        return start + unpack_from('<I', blob, index+20*i+16)[0]
    order = sorted(range(n), key=lambda i: pos(data, i))
    assert tuple(order[:86]) == PRIORITY
    cursor = start
    for i in order:
        assert cursor == pos(data, i)
        end = pos(enhanced, i+1) if i+1 < n else len(enhanced)
        record = enhanced[pos(enhanced, i):end]
        assert data[cursor:cursor+len(record)] == record
        if i in (178, 177, 674):
            assert stock[pos(stock, i):pos(stock, i)+len(record)] == record
        cursor += len(record)
    assert cursor == len(data) == len(enhanced)
    result = dict(physical=False, bytes=cursor, records=n, round_trip=True,
                  priority=len(PRIORITY), rejected=8, sha256=MEDIA95,
                  positions={i:[pos(enhanced,i), pos(data,i)] for i in (178,177,674)})
    if assemble:
        del data, enhanced, stock
        baseline = package.directory('enhanced')/'installed.json'
        assert package.digest(baseline) == package.PINS['enhanced'][1]
        expected = json.loads(baseline.read_bytes())
        assert package.digest(package.FOLLOW_DEST/'manifest.json') == package.FOLLOW_MANIFEST
        built, table = package.payload('enhanced', package.read(package.OEM/'GD13MY',package.OFFICIAL),
            package.read(package.FOLLOW_DEST/'USB/GD13MY',package.FOLLOW_PINS), rear91=True)
        assert len(table) == 125 and table == expected | {package.TARGET: MEDIA95}
        assert table[package.TARGET] != expected[package.TARGET]
        result.update(unchanged=124, archive_bytes=list(map(len,built)),
                      archive_hashes=[sha256(x).hexdigest() for x in built])
    return result


if __name__ == '__main__':
    import sys
    if sys.argv[1:] not in ([], ['--ram-table']):
        raise ValueError('no external input')
    print(json.dumps(audit(bool(sys.argv[1:])), indent=2))

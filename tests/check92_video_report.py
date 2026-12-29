"""Reconcile the same 42-picture acceptance path and preserve the UTC rejection."""
import json

from check89_attenuation import check as attenuation
from check92_report import stream, read, ROOT, OUT


def verify(tag):
    result = stream(tag)
    if result['host92']:
        assert result['host92']['frames'] == 42 and result['host92']['sessions'] == 1
        for name in ('bus','chain','gain','rounds','spans'):
            proof = read(OUT/f'{tag}-{name}.json')
            assert proof['tag'] == tag
            if name == 'gain':
                assert proof == attenuation(tag)
                result['shift11'] = [x['block'] for x in proof['shift11']]
            elif name == 'bus':
                assert proof['flow']['trace'] == result['digest']
            else:
                assert proof['digest' if name == 'chain' else 'source'] == result['digest']
        bus = read(OUT/f'{tag}-bus.json')
        for key in ('driver','bus'):
            route = bus[key]
            result[key] = {k:route[k] for k in ('found','missing','duplicates','out_of_order')}
        clock = read(ROOT/tag/'clock89.json')
        assert clock['discovery'] and not clock['terminal_time_error']
        result['idle_in'] = clock['idle_in']
        result['elapsed_utc_ms'] = clock['elapsed_utc_ms']
    return result


def summary():
    runs = [verify('mtls89p'+s) for s in ('901','92fault1','92video1','92videoPending3')]
    assert runs[2]['host92']['i420'] == runs[3]['host92']['i420']
    failed = 'mtls89p92video2'
    directory = ROOT/failed
    error = b'i30 CE TLS device UTC changed or expired during handshake.'
    log = (directory/'test.serial.log').read_bytes()
    assert error in log and not (directory/'closed89.json').exists()
    points = [list(map(int,row.split()[1:])) for row in
              (ROOT.parent/'astra92/p92video2.out').read_bytes().splitlines() if row.startswith(b'filetime89 ')]
    assert len(points) == 2 and points[1][0] == 2
    return dict(completed=runs, rejected=dict(tag=failed, reason=error.decode(),
                ticks=points[1][1], elapsed_ns=points[1][2], utc_ms=points[1][3]))


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('checks required')
    print(json.dumps(summary(), indent=2, allow_nan=False))

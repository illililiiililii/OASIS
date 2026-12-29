"""Check two real desktop reconnections, retaining no phone identifiers or content."""
from itertools import pairwise
import json

from check92_sink import projection, ROOT, FLOOR

WORK = ROOT.parent/'astra92'


def reconnect(n):
    data = [json.loads(raw) for raw in (WORK/f'sig{n}.out').read_bytes().splitlines()]
    assert all(0 < b['t'] - a['t'] < 2 for a,b in pairwise(data))
    assert all(s['streams'] == 1 and 0 <= s['peak'] <= 1 and 0 <= s['endpoint'] <= 1 for s in data)
    first = next(i for i,s in enumerate(data) if s['peak'] > FLOOR)
    assert first and all(not s['above_90dbfs'] and s['endpoint'] <= FLOOR for s in data[:first])
    assert all(s['above_90dbfs'] and min(s['endpoint'],s['peak']) > FLOOR for s in data[first:])
    trial = n-1
    follow = projection(trial)
    assert min(follow['pictures_by_poll']) > 0 and follow['touches'] and follow['next_change_ms']
    assert follow['audio']['states'] == {'concurrent':follow['audio']['samples']}
    result = dict(quiet_including_preroll=first, consecutive_service_and_endpoint=len(data)-first,
                  endpoint_max=round(max(s['endpoint'] for s in data),6), follow=follow)
    if n == 7:
        raw = (WORK/'guard7.out').read_bytes().splitlines()
        assert (WORK/'guardIdle.out').read_bytes().splitlines()[-1] == b'cancelled'
        trigger = [(int(t)/1000,int(count)) for line in raw if line.startswith(b'sample ')
                   for _,t,count in [line.split()]]
        assert [count for _,count in trigger] == [0]*(len(trigger)-3) + [1,2,3]
        assert raw[-2] == b'checking' and raw[-1].startswith(b'repair recovered ')
        assert trigger[-1][0] < data[first-1]['t'] < data[first]['t'] <= int(raw[-1].split()[2])/1000
        result.update(trigger_to_observed_peak_s=round(data[first]['t']-trigger[-1][0],3),
                      busy_to_observed_peak_s=round(data[first]['t']-trigger[-3][0],3))
    return result


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('checks required')
    print(json.dumps(dict(manual=reconnect(6), guarded=reconnect(7)), indent=2, allow_nan=False))

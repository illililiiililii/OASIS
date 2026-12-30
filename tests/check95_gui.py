"""Inspect GUI resource spans per sampling run. Missing time stays unobserved."""
from hashlib import sha256
import json
import sys

from check94_usage import WORK,calculate,ledger


def summarize(rows,guest):
    if not __debug__:
        raise ValueError('checks required')
    evidence=calculate(rows,guest)
    out={k:evidence[k] for k in ('observations','wall_s','max_probe_step','guest_rate','lcd_delta',
                                  'video_delta','ui_fps','main','levels')}
    out['guest_log_s']=[rows[0]['guest'],rows[-1]['guest']]
    extra=('gdi','user','private')
    masks={tuple(key in row[window] for key in extra)
           for row in rows for window in ('window','levels')}
    if masks not in ({(True,True,True)},{(False,False,False)}):
        raise ValueError('incomplete resource sample')
    out['extended']=all(next(iter(masks)))
    for key,window in (('main','window'),('levels','levels')):
        out[key]['endpoints']={}
        for field in ('handles','threads',*(extra if out['extended'] else ())):
            values=[row[window][field] for row in rows]
            # These two Tk processes both own visible windows.
            if any(type(v) is not int or v<=0 for v in values):
                raise ValueError('bad '+window+' '+field)
            out[key][field]=[min(values),max(values)]
            out[key]['endpoints'][field]=[values[0],values[-1]]
    return out


def study(index,number=17):
    assert type(index) is int and index>0 and type(number) is int and number>0
    path=WORK/f'windowStudy{index}.out'
    raw=path.read_bytes()
    assert raw.endswith(b'\n') and path.with_suffix('.err').stat().st_size==0
    return dict(sample=index,session=number,sha256=sha256(raw).hexdigest(),
                **summarize([json.loads(line) for line in raw.splitlines()],ledger(number)))


def report(*indices):
    data=[study(i) for i in indices or (8,9,10,12)]
    assert all(a['guest_log_s'][1]<b['guest_log_s'][0] for a,b in zip(data,data[1:]))
    return dict(observed_wall_s=round(sum(r['wall_s'] for r in data),3),windows=data)


if __name__=='__main__':
    print(json.dumps(report(*map(int,sys.argv[1:])),indent=2,allow_nan=False))

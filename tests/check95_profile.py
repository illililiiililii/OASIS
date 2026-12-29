"""Audit already collected aggregate stack counts. Never read local variable values."""
from collections import Counter,defaultdict
from hashlib import sha256
from statistics import median
import json
import re

from check92_whole import WORK,region
from check94_usage import calculate,ledger


def parse95(name='threadProfile95'):
    text=(WORK/(name+'.stacks')).read_text(encoding='utf8')
    stacks=defaultdict(Counter)
    for row in text.splitlines():
        trace,raw=row.rsplit(' ',1)
        frames=trace.split(';')
        if (len(frames)<2 or not re.fullmatch(r'tid:\d+',frames[0])
                or not raw.isdecimal() or int(raw)<=0):
            raise ValueError('invalid stack sample')
        names=tuple(s.rsplit(':',2)[-2] if ':' in s else s for s in frames[1:])
        stacks[frames[0]][names]+=int(raw)
    return stacks

def report():
    if not __debug__:
        raise ValueError('checks required')
    for tag in ('threadProfile95','windowProfile95','scan95a'):
        assert not (WORK/(tag+'.err')).stat().st_size
    log=(WORK/'threadProfile95.out').read_text(encoding='utf8')
    assert 'Captured 9,131 samples in 110.01 seconds' in log and 'Error rate: 27.30' in log
    stacks=parse95()
    assert len(stacks)==5 and {v.total() for v in stacks.values()}=={6638}
    main,=[v for v in stacks.values() if any('Uc.emu_start' in t for t in v)]
    ui,=[v for v in stacks.values() if any('Present.loop' in t for t in v)]
    assert ui is not main
    counts=Counter()
    for t,n in main.items():
        k=region(t)
        if 'PyUsb.devices' in t:
            assert k=='io' and 'PhonePort.poll' in t
            k='inventory'
        counts[k]+=n
    assert counts.total()==6638 and counts['inventory']==625
    iterator=sum(n for t,n in main.items() if '_LibUSB.enumerate_devices' in t)
    assert iterator==620
    timeline=[json.loads(x) for x in (WORK/'windowProfile95.out').read_bytes().splitlines()]
    data=ledger(16)
    assert len(timeline)==107 and all(data[r['guest']][2]==31 for r in timeline)
    windows=calculate(timeline,data)
    assert windows['guest_span_s']==125.56 and windows['lcd_delta']==windows['video_delta']==216
    s=json.loads((WORK/'scan95a.out').read_bytes())
    assert s['iterations_per_job']==600000 and ''.join(r['mode'] for r in s['rows'])=='ABBAABBA'*4
    for name,key in [('synchronous','A'),('background','B')]:
        rows=[r for r in s['rows'] if r['mode']==key]
        assert all(160<=r['ms']<250 and r['jobs']>0 for r in rows)
        jobs=sum(r['jobs'] for r in rows)
        assert s[name]==dict(samples=16,poll_ms=median(r['poll_ms'] for r in rows),jobs=jobs,
                            jobs_per_s=round(jobs*1000/sum(r['ms'] for r in rows),3),
                            cpu_ms=sum(r['cpu_ms']for r in rows))
    return dict(edition='PC52 retry94',blocking=False,mode='wall',hz=83,seconds=110.01,
                attempts=9131,successful=6638,missing=2493,threads=len(stacks),
                source_sha256=sha256((WORK/'threadProfile95.stacks').read_bytes()).hexdigest(),
                main_thread=[dict(region=k,n=n,pct=round(100*n/6638,3))for k,n in counts.most_common()],
                libusb_iterator=iterator,windows=windows,synthetic_arm=s)


if __name__=='__main__':
    print(json.dumps(report(),allow_nan=False,indent=2))

"""Account for the commanded reverse dwell without hiding it from the AA interval totals."""
from hashlib import sha256
from math import ceil,isfinite
import json

from check_a011_aa_rear import audit,ROOT,TAGS,REAR_R14,REAR_R15
from check_a011_controls import R14,R15


def windows(items):
    if len(items)!=42 or any(not it['ok'] or it['n']!=i for i,it in enumerate(items,1)):
        raise ValueError('require all 42 verified surfaces')
    ticks=[it['tick'] for it in items]
    if any(type(t) is not int or t<0 for t in ticks):
        raise ValueError('guest ticks required')
    gaps=[b-a for a,b in zip(ticks,ticks[1:])]
    if not min(gaps)>0:
        raise ValueError('nonmonotonic surface')
    def stats(values):
        ordered=sorted(values)
        return dict(intervals=len(values),ticks=sum(values),
                    guest_fps=round(len(values)*32768/sum(values),4),
                    p95_guest_ms=round(1000*ordered[ceil(.95*len(values))-1]/32768,3),
                    max_guest_ms=round(1000*max(values)/32768,3))
    return dict(all_including_reverse=stats(gaps),before=stats(gaps[:29]),
                reverse_crossing=stats(gaps[29:30]),after=stats(gaps[30:]),
                active_segments=stats(gaps[:29]+gaps[30:]))


def measure(version):
    if not __debug__ or version not in (R14,R15):
        raise ValueError('fixed installed projection required')
    number=REAR_R15 if version==R15 else REAR_R14
    root=ROOT/(TAGS[64]+number)
    capture=root/'closed89.json'
    assert capture.resolve(strict=True)==capture
    raw=capture.read_bytes()
    s=json.loads(raw)
    verified=audit(integrated=True,side93=version==R15)
    assert verified['closed']==sha256(raw).hexdigest() and verified['version']==version
    times=windows(s['surfaces'])
    assert times['reverse_crossing']['ticks']==verified['across_reverse_ticks']
    assert times['active_segments']['ticks']+times['reverse_crossing']['ticks']==times['all_including_reverse']['ticks']
    acks=sorted(a['ack_ms'] for a in s['ack'])
    assert len(acks)==42 and all(isfinite(a) and a>=0 for a in acks)
    assert s['cpu_ns']>0 and s['elapsed']>0
    return dict(proof=verified,video=times,host_ack_ms=dict(p95=acks[39],maximum=acks[-1]),
                resume_to_surface_guest_ms=round(verified['resume_to_surface_ticks']*1000/32768,3),
                host_cpu_seconds=round(s['cpu_ns']/1e9,3),host_wall_seconds=round(s['elapsed'],3))


def compare():
    return dict(physical=False,phone=False,release=False,independent_laboratory=True,
                stimulus='synthetic software H.264; 30, reverse hold, 12; not simultaneous music',
                baseline=measure(R14),installed=measure(R15))


if __name__=='__main__':
    print(json.dumps(compare(),indent=2,allow_nan=False))

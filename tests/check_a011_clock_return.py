"""One isolated R13 CE menu under real UTC. Preserve 2224 and the original screen verdict."""
from hashlib import sha256
import json
import sys
from check_a011_controls import R13,receipts,summary,rejected_clock
from check111_controls import ROOT,TAGS,Controls,main
from check194_route import frames,evidence
from check_a011_motion import timeline


def elapsed(clock):
    if (clock['tick_hz']!=32768 or clock['terminal_time_error'] is not False
            or clock['discovery'] is not True or len(clock['elapsed_utc_ms'])!=1):
        raise ValueError('no successful unmodified UTC comparison')
    samples=clock['samples']
    if len(samples)<2 or samples[0]!=[0,0,0,0]:
        raise ValueError('no first UTC sample')
    ticks,ns,utc,residual=samples[1]
    guest=clock['elapsed_utc_ms'][0][0]
    if (any(type(x)!=int for x in (guest,ticks,ns,utc,residual)) or min(ticks,ns)<=0
            or abs(ticks*1000-guest*32768)>32768 or utc%1000 or abs(utc*1000000-ns)>=1000000000
            or residual!=utc*32768-ticks*1000 or clock['elapsed_utc_ms']!=[[guest,utc]]
            or abs(guest-utc)>2000):
        raise ValueError('inconsistent UTC trace')
    return dict(ticks=ticks,wall_ns=ns,driver_ms=guest,utc_ms=utc,delta_ms=utc-guest)


def observe():
    number=rejected_clock(ROOT)
    folder=ROOT/(TAGS[64]+number)
    assert folder.resolve(strict=True)==folder
    clock=json.loads((folder/'clock89.json').read_bytes())
    measured=elapsed(clock)
    raw=(folder/'closed89.json').read_bytes()
    session=json.loads(raw)
    assert session['renderer']==summary(receipts(R13))
    assert not session['saf']['pending']
    assert not any(session['capture'].get(k,0) for k in ('reset_discard_bytes','queued_bytes',
                                                          'output_errors','dropped_source_frames'))
    ref=list(frames())
    assert len(ref)==42
    motion=timeline(R13,number,ref,session,clock,sha256(raw).hexdigest(),isolated_clock=True)
    return dict(physical=False,trial=number,prior='2224',prior_rejected=True,
                motion=motion,clock=measured,goodbye=session['goodbye'],
                same_session=session['navi']['same_session'],exit_seen=session['exit_seen'])


if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in (['--run'],['--audit'],['--screens']):
        raise ValueError('explicit R13 PC observation required')
    n=rejected_clock(ROOT)
    tag=TAGS[64]+n
    if sys.argv[1]=='--run':
        if (ROOT/tag).exists():raise ValueError('never reuse a recording')
        receipts(R13)
        main(tag,'retire','stages',guest=Controls,home=True,renderer=64,
             route170=True,worker194=True,menu_a011=True)
    print(json.dumps(evidence(n,menu_a011=True) if sys.argv[1]=='--screens' else observe(),
                     indent=2,allow_nan=False))

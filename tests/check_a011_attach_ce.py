"""R13 installed menu with the ARM-tested attach change in volatile CE memory only."""
from hashlib import sha256
import json
import sys

from check_a011_controls import ATTACH_R13,R13,rejected_clock,receipts,summary
from check_a011_clock_return import elapsed,frames,timeline
from check111_controls import ROOT,TAGS,Controls,main
from oasis_a011_receiver import DRAINED_ATTACH

TAG=TAGS[64]+ATTACH_R13


class Attach(Controls):
    def route_begin(self):
        if self.output.parent!=ROOT/TAG:raise ValueError('isolated attach trial required')
        super().route_begin()


def launch():
    if not __debug__ or sys.argv[1:]!=['--run'] or (ROOT/TAG).exists():
        raise ValueError('new volatile CE trial only')
    assert rejected_clock(ROOT)=='2226'
    receipts(R13)
    main(TAG,'retire','stages',guest=Attach,home=True,renderer=64,
         route170=True,worker194=True,menu_a011=True)


def examine():
    if not __debug__:raise ValueError('strict verification required')
    assert rejected_clock(ROOT)=='2226'
    path=ROOT/TAG
    def read(name):
        p=path/name
        assert p.resolve(strict=True)==p
        return p.read_bytes()
    raw=read('closed89.json')
    s=json.loads(raw)
    expected=dict(summary(receipts(R13)),ram_trial='attach-2229')
    assert s['renderer']==expected and s['stop']=='guest_stopped'
    clock=json.loads(read('clock89.json'))
    timing=elapsed(clock)
    assert s['navi']['returned'] and s['navi']['same_session'] and not s['saf']['pending']
    assert all(s[k] for k in ('tls','media','asc','exit_seen','goodbye','lcd','restart'))
    assert not any(s['capture'].get(k,0) for k in ('reset_discard_bytes','queued_bytes',
                                                  'output_errors','dropped_source_frames'))
    calls=s['wave_submissions']
    assert calls and all(r['result']==0 and r['end']>=r['begin'] for r in calls)
    assert any(r['nonzero'] for r in calls)
    refs=list(frames())
    assert len(refs)==42
    motion=timeline(R13,ATTACH_R13,refs,s,clock,sha256(raw).hexdigest(),attach=True)
    from check174_route import audit,compare,EXPECTED
    from check_a011_handoff import reference
    evidence=audit(ATTACH_R13,64)
    bar=compare(64,ATTACH_R13)
    assert bar['match'] and bar['footer']==EXPECTED and not bar['delta']['pixels']
    assert evidence['visits']==23 and not evidence['restore']['pixels']
    assert evidence['signal']['coincident']>0
    assert evidence['rgb']==reference('r13-2226-compare')['checks']['rgb']
    return dict(version=R13,ram_trial=ATTACH_R13,client=DRAINED_ATTACH,physical=False,
                signal=evidence['signal'],matched_screens=len(evidence['rgb']),visits=evidence['visits'],
                installed_driver=False,release=False,phone=False,clock=timing,motion=motion,
                ack=42,aac=66,guide=12,submissions=len(calls),nonzero=sum(r['nonzero'] for r in calls),
                same_session=True,goodbye=True,replug=False,prior_failure_injected=False)


if __name__=='__main__':
    if sys.argv[1:]==['--audit']:print(json.dumps(examine(),indent=2,allow_nan=False))
    else:
        from check_a011_attach_ce import launch as start
        start()

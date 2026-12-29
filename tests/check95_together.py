"""Live17 performance adjacent to the end of the independent instrumented PC50."""
from hashlib import sha256
import json

from check94_usage import calculate
from check92_pair import WORK,ledger


def report():
    if not __debug__:
        raise ValueError('assertions required')
    base=WORK/'windowStudy8'
    assert base.with_suffix('.err').stat().st_size==0
    raw=base.with_suffix('.out').read_bytes()
    rows=list(map(json.loads,raw.splitlines()))
    assert rows[-1]['wall']-rows[0]['wall']>=250 and rows[0]['guest']==2589.99
    guest=ledger(17)
    assert all(guest[r['guest']][2]==27 and guest[r['guest']][14:]==[0,0,2,0] for r in rows)
    # Use absolute times from this run only. Never infer an emulator boundary
    # from file timestamps after copying logs between machines.
    assert 0<1798587922.591-rows[0]['wall']<60
    def period(a,b):
        part=[r for r in rows if a<=r['wall']<=b]
        stats=calculate(part,guest)
        stats.update(guest_begin=part[0]['guest'],guest_end=part[-1]['guest'])
        return stats
    busy=period(rows[0]['wall'],1798587916.)
    solo=period(1798587936.,rows[-1]['wall'])
    return dict(source=sha256(raw).hexdigest(),edition='bt-navi95',active_usb=True,touch=27,
                overlapping_panel18=busy,after_panel18=solo)


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))

"""A011 regression. Reuse the same isolated receiver across independent ARM peers."""
import json
from unittest.mock import patch

from check_a011_prompt import Crossed,trial,checked,candidate
from check_a011_lease import FLAGS,AudioPreemption
from check_a011_bt import suite
from check_a011_close import trial as close
from oasis88_package import DOC


def reference(name):
    return json.loads((DOC/'oasis91'/('a011-'+name+'.json')).read_bytes())


def verify(*args):
    baseline=suite(*args)
    assert json.loads(json.dumps(baseline))==reference('bt-return')['r2']
    return verify_routes(baseline,*args)


def verify_routes(baseline,*args):
    endpoints=checked(lambda *a:close(*a,prior=False),*args)
    assert endpoints==reference('close')['after']['session']
    original=Crossed.send_video
    signals={}

    def snapshot(g,index):
        bits=sum(FLAGS[g.names[h-0x6200]] for h,v in g.signals189.items() if v)
        assert all(0<=h-0x6200<len(g.names) for h in g.signals189)
        assert bits&~18==137 and bool(bits&16)==g.wave_opened
        assert len(g.wave_slots)==16*g.wave_opened
        row=signals.setdefault(g.mode,[])
        assert index==len(row)
        row.append(bits)
        original(g,index)

    with patch.object(Crossed,'send_video',snapshot):
        result=checked(lambda *a:trial(*a,prior=False),*args)
    for mode,row in signals.items():
        # Bad guide messages precede the fifth video on the wire. This last
        # sample observes a send attempt, not an ACK for that picture.
        assert len(row)==result[mode]['video']+int(not result[mode]['retired'])
        assert all(x&2 for x in row[1:])
        assert [i for i,x in enumerate(row) if x&16]=={
            'ordered':[0,1,5,6,9,10],'crossed':[0,1,7,8,9,10]}.get(mode,[0,1]),(mode,row)
        row.append(0)
        AudioPreemption().run_arm('ce_a011_lease.c','-DA011_SAMPLES='+','.join(map(str,row)))
    return dict(signals=signals,bt_return=True,continued_video=result['crossed']['video'],
                closed=len(endpoints),pressure=baseline['pressure'],speaker_verified=False)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enabled checks required')
    from check_a011_source import pinned_r4
    with pinned_r4():
        print(json.dumps(candidate(verify),indent=2,allow_nan=False))

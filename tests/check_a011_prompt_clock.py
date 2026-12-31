"""Attribute elapsed model time at the first loss. Never change the tick source."""
from functools import partial
from hashlib import sha256
import json
import sys
from unittest.mock import patch
import check_a011_deadline as d


class Timeline(d.Moves):
    def setup(self,*args):
        self.steps=[]
        super().setup(*args)

    def __setattr__(self,name,value):
        if name=='ms' and self.__dict__.get('attempts') and self.session==12:
            base=self.attempts[0][2]
            if value!=self.ms:
                site=sys._getframe(1)
                assert value>self.ms
                self.steps.append([self.ms-base,value-self.ms,site.f_code.co_name,
                                   len(self.attempts),self.video_acks])
        super().__setattr__(name,value)


def compare(*args):
    tests=[]
    class Recorded(Timeline):
        def setup(self,*values):
            super().setup(*values)
            tests.append(self)
    with patch.object(d.audio,'Partial',Recorded):
        rows=d.audio.checked(partial(d.audio.run_matrix,matrix=((3,4),(3,5))),*args)
    reference=d.base.reference('r6-audio-deadline')['before']['cases']
    for r,g in zip(rows,tests,strict=True):
        base=g.attempts[0][2]
        ref=next(x for x in reference if (x['after'],x['refusals'])==(g.after,g.budget))
        r.update(g.metrics())
        assert all(r[key]==ref[key] for key in r.keys() & ref.keys())
        assert g.steps and g.steps[0][0]==0
        assert all(a[0]+a[1]==b[0] for a,b in zip(g.steps,g.steps[1:]))
        assert g.steps[-1][0]+g.steps[-1][1]>=250
        r['elapsed']=g.steps
        r['refused_ms']=[t-base for s,_,t in r.pop('refusal_times')]
        r['accepted_ms']=[t-base for _,t in g.submissions]
        del r['touches']
    return rows


if __name__=='__main__':
    if not __debug__ or sys.argv[1:]:raise ValueError('fixed boundary only')
    ref=d.base.reference('r6-audio-deadline')
    packets=tuple(d.audio.emu.stress_frames(30,180,motion=True))
    digest=sha256()
    for frame,_ in packets:
        digest.update(len(frame).to_bytes(4,'little'))
        digest.update(frame)
    assert digest.hexdigest()==ref['input_hash']
    with patch.object(d,'exercise',compare):
        out=d.run(False,packets)
    assert out['sizes']==ref['before']['sizes']
    print(json.dumps(dict(physical=False,installed=False,input_hash=ref['input_hash'],
                          clock=ref['clock'],**out),indent=2,allow_nan=False))

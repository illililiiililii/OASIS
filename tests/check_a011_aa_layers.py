"""Observe .061 renderer readiness across AA handoff without changing guest state."""
import json
import sys
from check_a011_aa_paint import Rear,ROOT,TAGS,Watch,main,R13,receipts,prior,diagnose
from check_a011_controls import LAYERS_R13
from check_a011_hold_snapshot import PINS
from check_a011_readback import DOC
from hashlib import sha256

TAG=TAGS[64]+LAYERS_R13


class LayerWatch(Watch):
    def log79(self,kind,**data):
        super().log79(kind,**data)
        row=self.log[-1]
        if kind=='producer':
            for key in ('painted','buffered','layers','count','flags'):
                row[key]=data[key]
            row['node_present']=bool(data['node'])
            row['camera_return']=data['lr']=='0x530d0'
        elif kind=='layer80':
            row['depth']=data['depth']


def baseline():
    prior()
    raw=(DOC/'oasis91/a011-r13-aa-paint2228.json').read_bytes().replace(b'\r\n',b'\n')
    assert sha256(raw).hexdigest()==PINS['aa-paint2228']
    r=json.loads(raw)
    assert r['trial']=='2228' and not r['route']['returned']
    return r


class Layers(Rear):
    recording=TAG

    def route_begin(self):
        super().route_begin()
        self.watch=LayerWatch(self)

    def route_end(self):
        result=super().route_end()
        data=dict(trial=LAYERS_R13,physical=False,draw=self.watch.log,loader=self.watch.gc89.report())
        with (self.output.parent/'rear-paint.json').open('x',encoding='ascii') as f:
            json.dump(data,f)
        return result


def launch():
    if not __debug__ or sys.argv[1:]!=['--run'] or (ROOT/TAG).exists():
        raise ValueError('single new virtual observation only')
    baseline()
    receipts(R13)
    main(TAG,'retire','stages',guest=Layers,home=True,renderer=64,route170=True,
         worker194=True,menu_a011=True)


if __name__=='__main__':
    if sys.argv[1:]==['--audit'] and __debug__:
        baseline()
        print(json.dumps(diagnose(layers=True),indent=2,allow_nan=False))
    else:
        from check_a011_aa_layers import launch as start
        start()

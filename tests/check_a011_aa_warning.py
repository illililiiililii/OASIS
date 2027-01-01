"""2231 isolated, volatile camera layer comparison. Keep the exact first eight and 64 checks."""
import json
import sys
from hashlib import sha256
from check_a011_aa_layers import LayerWatch,baseline,Rear,receipts,main,R13,ROOT,TAGS,diagnose,DOC
from check_a011_controls import WARNING_R14,DISPATCH_R14
from check_a011_r14_warning import PIN,DISPATCH_PIN

TAG=TAGS[64]+WARNING_R14


def evidence(*,dispatch=False):
    baseline()
    if dispatch:
        for suffix,pin in [('warning2231','6b736059050fb12a702678a654894c855e94d24ee5650ce6f68a3fb88f21b041'),
                           ('dispatch-arm','c6c5dc9d9c31963f560e416599ab503e4b3bd0a612dd9c843efefa561304f008')]:
            raw=(DOC/'oasis91'/('a011-r14-'+suffix+'.json')).read_bytes().replace(b'\r\n',b'\n')
            assert sha256(raw).hexdigest()==pin
            data=json.loads(raw)
            if suffix=='dispatch-arm':assert data['app']==DISPATCH_PIN and data['arm_cases']==132
            else:assert not data['route']['returned'] and data['trial']==WARNING_R14
    for name,pin in (('warning-arm','1aabc94531fd97eb28107aba90d2ee81a4c2b7c384ed235ba4f80098e5898d74'),
                     ('layers2230','83dba8efc1a62ef6194898d2683aa7a8c0b8ede41432c2a5d28ed6b4e6358790')):
        raw=(DOC/'oasis91'/('a011-r14-'+name+'.json')).read_bytes().replace(b'\r\n',b'\n')
        assert sha256(raw).hexdigest()==pin
        data=json.loads(raw)
        assert not data['physical'] and not data['release']
        if name=='warning-arm':
            assert data['arm_cases']==132 and data['app']==PIN
        else:
            assert data['trial']=='2230' and not data['route']['returned']
            assert data['transitions'][0]['keys']==384000


class WarningWatch(LayerWatch):
    def log79(self,kind,**data):
        super().log79(kind,**data)
        if data['pc']=='0x5314c' and kind=='producer':
            self.log[-1].update(status=data['args'][1],invalidate=data['args'][2])


class Warning(Rear):
    recording=TAG

    def route_begin(self):
        super().route_begin()
        self.watch=WarningWatch(self)

    def route_end(self):
        result=super().route_end()
        record=dict(trial=self.recording.removeprefix(TAGS[64]),physical=False,draw=self.watch.log,loader=self.watch.gc89.report())
        with (self.output.parent/'rear-paint.json').open('x',encoding='ascii') as f:
            json.dump(record,f)
        return result


class Dispatch(Warning):
    recording=TAGS[64]+DISPATCH_R14


def launch():
    dispatch=sys.argv[1:]==['--run-dispatch']
    cls=Dispatch if dispatch else Warning
    if not __debug__ or (not dispatch and sys.argv[1:]!=['--run']) or (ROOT/cls.recording).exists():
        raise ValueError('single new PC comparison only')
    evidence(dispatch=dispatch)
    receipts(R13)
    main(cls.recording,'retire','stages',guest=cls,home=True,renderer=64,route170=True,
         worker194=True,menu_a011=True)


if __name__=='__main__':
    if sys.argv[1:]==['--audit-dispatch'] and __debug__:
        evidence(dispatch=True)
        print(json.dumps(diagnose(warning=DISPATCH_R14),indent=2,allow_nan=False))
    elif sys.argv[1:]==['--audit'] and __debug__:
        evidence()
        print(json.dumps(diagnose(warning=True),indent=2,allow_nan=False))
    else:
        from check_a011_aa_warning import launch as start
        start()

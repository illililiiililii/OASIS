"""PC only. Overlap two callbacks for one composite AOA and verify terminal-event ownership."""
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from check_a011_attach_drain import kit,EnrolledUsb,emu,checksum,packaged,reference,a011_receiver,inspect


class Composite(EnrolledUsb):
    drain_fixture=True
    point=None
    rival=None
    other=None
    polls=0

    def __init__(self,path,state,case='adb-first'):
        super().__init__(path,case)
        self.events[41]='Version'
        self.state=state
        self.start=self.ms

    def CreateEventW(self,attrs,manual,initial,name,*rest):
        if self.text(name)!=self.owner_name:
            return super().CreateEventW(attrs,manual,initial,name,*rest)
        assert manual==1 and not attrs and not initial and not self.owner_handles
        if self.state.get('deny'):return 0
        self.event_error=183 if self.state['refs'] else 0
        self.state['refs']+=1
        self.owner_handles+=1
        return self.owner_token

    def CloseHandle(self,h,*args):
        if h!=self.owner_token:return super().CloseHandle(h,*args)
        assert self.owner_handles==1 and self.state['refs']>0
        self.owner_handles-=1
        self.state['refs']-=1
        return 1

    def inject(self,point):
        if point==self.point:
            self.point=None
            self.other=self.rival.attach()
            assert not self.rival.owner_handles

    def WaitForSingleObject(self,h,ms,*args):
        label=self.events.get(h)
        if label in ('Failure','Ready'):
            self.polls+=1
            self.inject('poll-'+label)
        return super().WaitForSingleObject(h,ms,*args)

    def open_pipe(self,*args):
        self.inject('pipe')
        return super().open_pipe(*args)

    def EventModify(self,h,*args):
        self.inject('send-'+self.events.get(h,''))
        return super().EventModify(h,*args)


def overlaps(path,owned,drained):
    state={'refs':0}
    points=['pipe','send-Switch','send-Version','send-Ready']
    if drained:points+=['poll-Failure','poll-Ready']
    rows=[]
    for point in points:
        for first in (0,1):
            main=Composite(path,state)
            peer=Composite(path,state)
            (main if first else peer).attach_interface+=28
            main.point=point
            main.rival=peer
            active=main.attach()
            assert main.point is None and not state['refs']
            assert active['accepted'] and active['opened']==[129,1] and len(active['inputs'])==1
            assert active['signals']==['Switch','Version','Ready'],active['signals']
            other=main.other
            assert other['accepted']==(not owned)
            assert other['signals']==([] if owned else active['signals'])
            assert other['opened']==([] if owned else [129,1])
            assert len(other['inputs'])==int(not owned) and not other['controls']
            assert peer.ms==peer.start and peer.polls==(2 if drained and not owned else 0)
            rows.append([point,first,len(other['inputs']),peer.polls])
    state['deny']=True
    denied=Composite(path,state).attach()
    assert denied['accepted']==(not owned)
    if owned:assert not any(denied[k] for k in ('signals','opened','inputs','controls'))
    state['deny']=False
    for case in ('second-pipe-fails','timeout','read-timeout'):
        failed=Composite(path,state,case).attach()
        assert failed['signals'][-1]=='Failure' and not state['refs']
        assert Composite(path,state).attach()['accepted'] and not state['refs']
    return dict(overlap=rows,duplicate_writes=sum(r[2] for r in rows),reentry=3,owner_handles=state['refs'])


def run():
    if not __debug__ or sys.argv[1:]:raise ValueError('isolated A011 receiver only')
    base=reference('r13-attach-drain')
    arm=dict(handoff=True,r7=True,r8=True,r9=True,swipe=True,retry=True,display_retry=True,
             retry_read=True,wave_open=True,version_return=True,version_event=True,
             switch_event=True,drain_event=True)
    name='i30usb.dll'
    marker=EnrolledUsb.owner_name.encode('utf-16le')
    with TemporaryDirectory(prefix='owner-r13-') as tmp, patch.object(emu,'FORMAT',Path(os.environ['GD13MY_HOME_EXPORTS'])):
        out=Path(tmp)
        (out/'abi.json').write_text(json.dumps({name:dict(aoa_manufacturer='Hyundai')}))
        rows={}
        for step in ('installed','drain','owned'):
            owned=step=='owned'
            if step=='installed':
                data=packaged()
                assert checksum(data)==base['baseline']
            else:
                modules,checks=a011_receiver(**arm,owned=owned)
                data=modules[name]
                assert not any(checks[k] for k in ('physical','installed','release'))
                assert len(checks['usb_cases'])==26 and checks['controls']==10
                assert checks['identity']=='A010 public binding'
                assert checks['composition']==base['sources']|{kit.CLIENT:kit.OWNED_ATTACH if owned else kit.DRAINED_ATTACH}
                assert {k for k,v in modules.items() if checksum(v)!=base['modules'][k]}==({name} if owned else set())
            assert data.count(marker)==int(owned)
            path=out/name
            path.write_bytes(data)
            assert path.read_bytes()==data
            rows[step]=dict(dll=checksum(data),size=len(data),**overlaps(path,owned,step!='installed'))
        with patch.object(EnrolledUsb,'owner_fixture',True),patch.object(EnrolledUsb,'drain_fixture',True):
            after,mixed=inspect(data,True)
            assert after==base['after'] and mixed==base['mixed']
    return dict(physical=False,installed=False,release=False,authenticated=False,
                model='two callbacks sharing a CE named event, no hardware timing',
                source=kit.OWNED_ATTACH,versions=rows,prior_cases=len(after),mixed=mixed)


if __name__=='__main__':print(json.dumps(run(),indent=2,allow_nan=False))

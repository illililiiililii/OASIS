"""Two compiled USB callbacks with shared, modeled CE named-event lifetime.
No actual USB or credentials. Not an AOA re-enumeration test.
"""
import os
from pathlib import Path
from hashlib import sha256
import json
import emulate_ce_usb as ce
from oasis27_phone import DRIVER, PIN
from oasis27_side import OUT


class Client(ce.UsbClient):
    def __init__(self,path,state,case='adb-first'):
        super().__init__(path,case)
        self.events.update({7:'Version',8:'AuthRequired'})
        self.state=state
        self.peer=None
        self.refs=0

    def CreateEventW(self,a,manual,initial,name,*rest):
        if self.text(name)!='I30.GD13MY.061.AccessoryOwner27':
            return super().CreateEventW(a,manual,initial,name,*rest)
        assert not a and manual==1 and not initial
        if self.state.get('deny'): return 0
        self.event_error=183 if self.state['refs'] else 0
        self.refs+=1
        self.state['refs']+=1
        return 250

    def CloseHandle(self,h,*rest):
        if h!=250: return super().CloseHandle(h,*rest)
        assert self.refs==1
        self.refs-=1
        self.state['refs']-=1
        return 1

    def open_pipe(self,*args):
        if self.peer is not None:
            rival,self.peer=self.peer,None
            self.reentrant=rival.attach()
            assert not rival.refs
        return super().open_pipe(*args)


def test(path,guard):
    state=dict(refs=0)
    overlaps=duplicates=reentry=0
    for i in range(12):
        a=Client(path,state)
        b=Client(path,state)
        # Different callback interfaces of a single AOA+ADB configuration.
        (a if i%2 else b).attach_interface+=28
        a.peer=b
        r=a.attach()
        assert r['accepted'] and r['opened']==[129,1] and not state['refs']
        assert a.signaled==['Switch','Version','AuthRequired','Ready']
        overlaps+=1
        duplicates+=len(b.wire_writes)
        assert a.reentrant['accepted']==(not guard)
        assert len(b.wire_writes)==(0 if guard else 1)
        if guard: assert not b.opened and not b.signaled
    state['deny']=True
    denied=Client(path,state).attach()
    assert denied['accepted']==(not guard)
    state['deny']=False
    for case in ('second-pipe-fails','timeout','read-timeout'):
        Client(path,state,case).attach()
        assert not state['refs']
        assert Client(path,state).attach()['accepted'] and not state['refs']
        reentry+=1
    return dict(dll=sha256(path.read_bytes()).hexdigest(),overlaps=overlaps,
                duplicate_version_writes=duplicates,clean_reentry=reentry)


if __name__=='__main__':
    if not __debug__ or sha256(DRIVER.read_bytes()).hexdigest()!=PIN: raise ValueError('Reference')
    ce.FORMAT=Path(os.environ['GD13MY_HOME_EXPORTS'])
    print(json.dumps([test(DRIVER,False),test(OUT/'owner27-worker/i30usb.dll',True)],indent=2))

"""Simulate a delayed CE Version event on a packaged receiver, without a USB device."""
from check_a011_usb_return import (Listener,TemporaryDirectory,patch,Path,os,emu,checksum,
                                  folder,record,read,app_files,PREFIX,INPUT12,R12,json,sys,exercise)
from check_a011_pair import a011_receiver,verify_handoff,sizing12
from check_a011_handoff import reference
from check_a011_return_limit import boundary
import oasis_a011_receiver as kit


class Publish(Listener):
    point=None
    cancelled=False
    label=41

    def __init__(self,path):
        super().__init__(path,'version')
        self.events[self.label]='Version'

    def wait_at(self,handle,point):
        if handle==self.label and point==self.point:
            self.point=None
            if self.delay_ms=='stop':
                self.cancelled=True
            else:
                self.Sleep(self.delay_ms)

    def CreateEventW(self,*args):
        handle=super().CreateEventW(*args)
        self.wait_at(handle,'open')
        return handle

    def EventModify(self,handle,*args):
        result=super().EventModify(handle,*args)
        self.wait_at(handle,'notify')
        return result

    def CloseHandle(self,handle,*args):
        result=super().CloseHandle(handle,*args)
        self.wait_at(handle,'close')
        return result

    def WaitForSingleObject(self,handle,*args):
        result=super().WaitForSingleObject(handle,*args)
        return 0 if self.cancelled and handle==3 else result

    def one(self,point,delay):
        self.cancelled=False
        self.point=point
        self.delay_ms=delay
        row=self.attempt('version',0x2d00)
        assert self.point is None and row['claimed'] and row['closed']==2
        assert row['sent']==1 and row['pipes']==[129,1] and row['wait_ms']==(0 if delay=='stop' else delay)
        return row['events']


def matrix(path):
    rows=[]
    for initial in (0,0xfffffc00):
        client=Publish(path)
        for point in ('open','notify','close'):
            for delay in (2999,3000,3001,'stop'):
                client.ms+=(initial-client.ms)&0xffffffff
                signals=client.one(point,delay)
                fresh=client.one(None,0)
                assert fresh==['Switch','Version','Ready']
                rows.append([initial,point,delay,signals,fresh[-1]])
    return rows


class Split(Listener):
    """Split elapsed time between the IN callback and an optional CE listener."""
    def __init__(self,path,present):
        super().__init__(path,'version')
        if present:self.events[41]='Version'

    def close_transfer(self,transfer,*args):
        result=super().close_transfer(transfer,*args)
        if transfer==self.blocked:
            self.Sleep(self.usb_ms)
            self.usb_ms=None
        return result

    def CreateEventW(self,attrs,manual,initial,name,*args):
        handle=super().CreateEventW(attrs,manual,initial,name,*args)
        if self.text(name).split('.')[-1]=='Version':
            assert self.usb_ms is None and handle in (1,41)
            self.Sleep(self.event_ms)
            self.event_ms=None
        return handle

    def split(self,usb,event):
        self.usb_ms,self.event_ms=usb,event
        row=self.attempt('version',0x2d00)
        assert self.usb_ms is self.event_ms is None
        assert row['sent']==1 and row['claimed'] and row['wait_ms']==usb+event
        assert row['pipes']==[129,1] and row['closed']==2
        return row['events']


def combined(path,guarded):
    rows=[]
    for present in (False,True):
        ready=['Switch']+(['Version'] if present else [])+['Ready']
        client=Split(path,present)
        for initial in (0,0xfffffc00):
            for event in (99,100,101):
                client.ms+=(initial-client.ms)&0xffffffff
                events=client.split(2900,event)
                fresh=client.split(0,0)
                assert events==(['Switch','Failure'] if guarded and event>=100 else ready),events
                assert fresh==ready
                rows.append([initial,present,2900,event,events,fresh[-1]])
    return rows


def payload():
    src=folder('enhanced',R12)
    assert src.resolve(strict=True)==src
    pair=read(src/'USB/GD13MY',tuple(record('enhanced',R12)['archive']))
    raw,=[b for k,b in app_files(*pair) if k.casefold()==PREFIX+'i30usb.dll']
    assert checksum(raw)==INPUT12
    return raw


def measure(raw,regression=False):
    with TemporaryDirectory(prefix='version-event-') as tmp, \
         patch.object(emu,'FORMAT',Path(os.environ['GD13MY_HOME_EXPORTS'])):
        path=Path(tmp)/'i30usb.dll'
        with path.open('xb') as out:out.write(raw)
        assert path.read_bytes()==raw
        path.with_name('abi.json').write_text(json.dumps({path.name:dict(aoa_manufacturer='Hyundai')}))
        if regression:
            assert boundary(path,True)==reference('r11-usb-limit')['after']
            stored=reference('r11-usb-return')
            assert all(stored[k]==v for k,v in exercise(path).items())
        return matrix(path),combined(path,regression)


def compare():
    modules,checks=a011_receiver(handoff=True,r7=True,r8=True,r9=True,swipe=True,retry=True,
                                 display_retry=True,retry_read=True,wave_open=True,version_return=True,
                                 version_event=True)
    assert checks['identity']=='A010 public binding' and not any(checks[k] for k in ('physical','installed','release'))
    assert len(checks['usb_cases'])==26 and checks['controls']==10
    assert checks['composition']==sizing12()['sources']|{kit.CLIENT:kit.GUARDED_VERSION}
    verify_handoff(modules['i30nav.dll'],R12)
    hashes={k:checksum(v) for k,v in modules.items()}
    original=reference('r11-usb-limit')['modules']
    assert hashes.keys()==original.keys() and {k for k in hashes if hashes[k]!=original[k]}=={'i30usb.dll'}
    before,split_before=measure(payload())
    after,split_after=measure(modules['i30usb.dll'],True)
    assert len(before)==len(after)==24
    ready=['Switch','Version','Ready']
    for old,new in zip(before,after):
        start,point,delay,signals,fresh=new
        assert old==[start,point,delay,ready,'Ready'] and fresh=='Ready'
        expected=['Switch','Failure'] if point=='open' else ['Switch','Version','Failure']
        assert signals==(ready if delay==2999 else expected),new
    return dict(physical=False,installed=False,release=False,authenticated_session=False,
                baseline=INPUT12,modules=hashes,sizes=checks['sizes'],sources=checks['composition'],
                usb=26,controls=10,columns=['start_u32','callback','blocked_ms_or_stop','events','next_attach'],
                before=before,after=after,split_columns=['start_u32','listener','usb_ms','event_ms','events','next_attach'],
                split_before=split_before,split_after=split_after)


if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in ([],['--compare']):raise ValueError('fixed isolated receiver only')
    print(json.dumps(compare() if sys.argv[1:] else measure(payload())[0],indent=2,allow_nan=False))

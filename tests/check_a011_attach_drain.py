"""Offline ARM only. Model a listener that has not consumed the last terminal event."""
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

import oasis_a011_receiver as kit
from check_a011_usb_return import Listener,EnrolledUsb,emu,checksum,reconnect
from check_a011_switch_event import measure,packaged
from check_a011_version_event import a011_receiver,reference,sizing12,measure as version
from test_a011_switch_listener import timeouts


class Delayed(Listener):
    def __init__(self,path):
        super().__init__(path,'version')
        self.events[41]='Version'
        self.reset_at={}
        self.history=[]
        self.failure=None

    def CreateEventW(self,*args):
        h=super().CreateEventW(*args)
        if self.events.get(h) in ('Failure','Ready'):
            if self.failure=='missing':self.event_error=0
            if self.failure=='open':self.Sleep(3000)
        return h

    def CloseHandle(self,h,*args):
        result=super().CloseHandle(h,*args)
        if self.events.get(h) in ('Failure','Ready'):
            if self.failure=='close':self.Sleep(3000)
            if self.failure=='uncertain':return 0
        return result

    def WaitForSingleObject(self,h,ms,*args):
        label=self.events.get(h)
        if label in ('Failure','Ready'):
            assert ms==0 and self.events_open[h]==1
            if self.failure=='query':return 0xffffffff
            if label in self.reset_at:
                if self.ms<self.reset_at[label]:return 0
                del self.reset_at[label]
                self.history.append('consumed '+label)
            return 258
        if h==3 and ms:
            assert 0<ms<=10 and self.reset_at
            if self.failure=='cancel':return 0
            if self.failure=='wait':return 0xffffffff
            self.Sleep(ms)
            return 258
        return super().WaitForSingleObject(h,ms,*args)

    def close_transfer(self,transfer,*args):
        result=super().close_transfer(transfer,*args)
        if transfer==self.blocked and self.close_delay:
            self.Sleep(self.close_delay)
            self.close_delay=0
        return result

    def EventModify(self,h,cmd,*args):
        assert cmd==3, 'driver must not clear a listener event'
        self.history.append(self.events[h])
        return super().EventModify(h,cmd,*args)


def case(path,start,prior,delay=0,fault=None,guarded=True,close=0):
    client=Delayed(path)
    client.ms+=(start-client.ms)&0xffffffff
    client.reset_at={k:client.ms+n for k,n in prior.items()}
    client.failure=fault
    client.close_delay=close
    row=client.attempt('version',0x2d00,delay)
    expected=0 if not guarded or fault else min(3000,((max(prior.values())+9)//10)*10)
    if fault in ('open','close'):expected=3000
    if fault or expected>=3000:
        assert not row['events'] and not row['claimed'] and not row['sent'] and not row['pipes']
        assert not row['closed'] and row['wait_ms']==expected,(fault,row)
    else:
        assert row['claimed'] and row['sent']==1 and row['pipes']==[129,1]
        if guarded:assert not client.reset_at and client.history[:len(prior)]==['consumed '+x for x in prior]
        # The Version stage polls bulk completion at 10ms. The close
        # callback has no sampling quantization and tests the exact edge.
        polled=10*((delay+9)//10)
        assert client.close_delay==0
        if polled+close+expected>=3000:
            assert row['events']==['Switch','Failure'] and row['wait_ms']==(3000 if not close else expected+close)
        else:
            assert row['events']==['Switch','Version','Ready'] and row['wait_ms']==expected+polled+close,row
    seen=client.history.copy()
    client.reset_at.clear()
    client.failure=None
    follow=client.attempt('version',0x2d00)
    assert follow['claimed'] and follow['events']==['Switch','Version','Ready'] and follow['closed']==2
    return dict(start=start,prior=prior,reply=delay,close=close,fault=fault,observed=seen,wait=row['wait_ms'],
                claimed=row['claimed'],events=row['events'],fresh=follow['events'][-1])


def inspect(raw,guarded):
    with TemporaryDirectory(prefix='drain-') as tmp, patch.object(emu,'FORMAT',Path(os.environ['GD13MY_HOME_EXPORTS'])):
        path=Path(tmp)/'i30usb.dll'
        with path.open('xb') as f:f.write(raw)
        assert path.read_bytes()==raw
        path.with_name('abi.json').write_text(json.dumps({path.name:dict(aoa_manufacturer='Hyundai')}))
        if not guarded:
            return [case(path,0,{name:30},guarded=False) for name in ('Failure','Ready')]
        rows=[]
        for start in (0,0xfffffc00):
            for name in ('Failure','Ready'):
                for delay in (1,30,2990,3000,3001):
                    rows.append(case(path,start,{name:delay}))
            for delay in (90,91,99,100,101):
                rows.append(case(path,start,{'Failure':1500,'Ready':2900},delay))
            for close in (99,100,101):
                rows.append(case(path,start,{'Failure':1500,'Ready':2900},close=close))
            for fault in ('open','close','missing','uncertain','cancel','wait','query'):
                rows.append(case(path,start,{} if fault in ('close','uncertain') else {'Failure':30},fault=fault))
        return rows,reconnect(path)


def compare():
    if not __debug__ or sys.argv[1:]:raise ValueError('fixed offline ARM receiver only')
    previous=reference('r13-switch-event')
    modules,checks=a011_receiver(handoff=True,r7=True,r8=True,r9=True,swipe=True,retry=True,
                    display_retry=True,retry_read=True,wave_open=True,version_return=True,
                    version_event=True,switch_event=True,drain_event=True)
    assert checks['identity']=='A010 public binding' and not any(checks[k] for k in ('physical','installed','release'))
    assert len(checks['usb_cases'])==26 and checks['controls']==10
    assert checks['composition']==sizing12()['sources']|{kit.CLIENT:kit.DRAINED_ATTACH}
    hashes={k:checksum(v) for k,v in modules.items()}
    assert {k for k,v in hashes.items() if v!=previous['modules'][k]}=={'i30usb.dll'}
    raw=modules['i30usb.dll']
    original=packaged()
    old=inspect(original,False)
    prior_version=version(original,True)
    with patch.object(EnrolledUsb,'drain_fixture',True):
        new,mixed=inspect(raw,True)
        assert len(old)==2 and len(new)==50 and len(timeouts('after'))==16
        assert measure(raw)==previous['after'] and measure(raw,extra=True)==previous['optional_after']
        assert prior_version==version(raw,True)
    return dict(physical=False,installed=False,release=False,authenticated_session=False,
                comparison='R13 pre-existing result vs isolated guard before accessory handoff',
                baseline=checksum(original),modules=hashes,sources=checks['composition'],sizes=checks['sizes'],
                usb=26,controls=10,switch=40,optional=10,version=24,split=12,old=old,after=new,mixed=mixed)


if __name__=='__main__':print(json.dumps(compare(),indent=2,allow_nan=False))

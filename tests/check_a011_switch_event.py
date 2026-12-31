"""ARM-only AOA switch progress and cancellation at the last identity and START boundary."""
from check_a011_usb_return import (Listener,TemporaryDirectory,patch,Path,os,emu,checksum,
                                  folder,record,read,app_files,PREFIX,json,sys)
from check_a011_pair import R13,INPUT13


class Switch(Listener):
    injection=None
    cancelled=False

    def stall(self,point):
        if self.injection==point:
            self.injection=None
            if self.delay_ms=='stop':
                self.cancelled=True
            else:
                self.Sleep(self.delay_ms)

    def close_transfer(self,transfer,*args):
        result=super().close_transfer(transfer,*args)
        if len(self.vendor_calls)-self.control_offset==5:self.stall('identity')
        if len(self.vendor_calls)-self.control_offset==6:self.stall('started')
        return result

    def CreateEventW(self,attrs,manual,initial,name,*args):
        result=super().CreateEventW(attrs,manual,initial,name,*args)
        if self.events.get(result)=='Switch':self.stall('open')
        return result

    def EventModify(self,handle,*args):
        result=super().EventModify(handle,*args)
        if self.events.get(handle)=='Switch':self.stall('notify')
        return result

    def CloseHandle(self,handle,*args):
        result=super().CloseHandle(handle,*args)
        if self.events.get(handle)=='Switch':self.stall('close')
        return result

    def WaitForSingleObject(self,handle,*args):
        result=super().WaitForSingleObject(handle,*args)
        return 0 if self.cancelled and handle==3 else result

    def one(self,point,delay):
        assert not any(self.events_open.values()) and not self.transfers and not self.pipes
        self.control_offset=len(self.vendor_calls)
        closed=self.calls['close_transfer']
        self.cancelled=False
        self.injection=point
        self.delay_ms=delay
        signals=len(self.signaled)
        start=self.ms
        r=self.attach()
        assert self.injection is None and not any(self.events_open.values()) and not self.allocations
        assert not r['opened'] and not r['inputs']
        sent=r['controls'][self.control_offset:]
        assert self.ms-start==(0 if delay=='stop' else delay)
        assert sent[:5]==[51,52,52,52,52] and sent[5:] in ([],[53]),(point,delay,sent)
        assert r['closed_transfers']-closed==len(sent)
        return [r['signals'][signals:],len(sent)==6,r['accepted']]


class OptionalNotice(Switch):
    missing=None
    stop_on_failure=False

    def CreateEventW(self,*args):
        handle=super().CreateEventW(*args)
        label=self.events.get(handle)
        if self.missing is not None and label==self.missing:
            self.event_error=0  # Created by the driver, no pre-existing listener.
        if self.stop_on_failure and label=='Failure':
            self.cancelled=True
        return handle


def optional(path):
    client=OptionalNotice(path,'switch')
    rows=[]
    for initial in (0,0xfffffc00):
        for missing,stop,point,delay,expected in (
                ('Switch',False,'identity',2999,[[],True,True]),
                ('Switch',False,'identity',3000,[['Failure'],False,False]),
                ('Failure',False,'open',3000,[[],False,False]),
                (None,True,'open',3000,[[],False,False]),
                (None,True,'notify',3000,[['Switch'],False,False])):
            client.ms+=(initial-client.ms)&0xffffffff
            client.missing=missing
            client.stop_on_failure=stop
            row=client.one(point,delay)
            assert row==expected and client.cancelled==stop
            client.missing=None
            client.stop_on_failure=False
            assert client.one(None,0)==[['Switch'],True,True]
            rows.append([initial,missing,stop,point,delay,*row])
    return rows


def packaged():
    src=folder('enhanced',R13)
    assert src.resolve(strict=True)==src
    pair=read(src/'USB/GD13MY',tuple(record('enhanced',R13)['archive']))
    raw,=[b for k,b in app_files(*pair) if k.casefold()==PREFIX+'i30usb.dll']
    assert checksum(raw)==INPUT13
    return raw


def measure(raw,extra=False):
    rows=[]
    with TemporaryDirectory(prefix='switch-event-') as tmp, \
         patch.object(emu,'FORMAT',Path(os.environ['GD13MY_HOME_EXPORTS'])):
        path=Path(tmp)/'i30usb.dll'
        with path.open('xb') as out:out.write(raw)
        assert path.read_bytes()==raw
        path.with_name('abi.json').write_text(json.dumps({path.name:dict(aoa_manufacturer='Hyundai')}))
        if extra:return optional(path)
        for initial in (0,0xfffffc00):
            client=Switch(path,'switch')
            for point in ('identity','open','notify','close','started'):
                for delay in (2999,3000,3001,'stop'):
                    client.ms+=(initial-client.ms)&0xffffffff
                    row=client.one(point,delay)
                    fresh=client.one(None,0)
                    assert fresh==[['Switch'],True,True]
                    rows.append([initial,point,delay,*row])
    return rows

def compare():
    from check_a011_version_event import a011_receiver,kit,sizing12,measure as version
    modules,checks=a011_receiver(handoff=True,r7=True,r8=True,r9=True,swipe=True,retry=True,
                                 display_retry=True,retry_read=True,wave_open=True,version_return=True,
                                 version_event=True,switch_event=True)
    assert checks['identity']=='A010 public binding' and not any(checks[k] for k in ('physical','installed','release'))
    assert len(checks['usb_cases'])==26 and checks['controls']==10
    assert checks['composition']==sizing12()['sources']|{kit.CLIENT:kit.GUARDED_SWITCH}
    original=packaged()
    revised=modules['i30usb.dll']
    baseline=record('enhanced',R13)['files']
    hashes={k:checksum(v) for k,v in modules.items()}
    assert {k for k,v in hashes.items() if v!=baseline[PREFIX+k]}=={'i30usb.dll'}
    before,after=measure(original),measure(revised)
    assert len(before)==len(after)==40
    for old,new in zip(before,after):
        initial,point,delay,signals,sent,claimed=old
        assert signals==([] if point=='identity' and delay=='stop' else ['Switch'])
        assert sent==(point=='started' or delay==2999) and claimed==(sent and delay!='stop')
        expected=signals
        if not sent:
            expected=[] if point in ('identity','open') else ['Switch']
            if delay!='stop':expected=expected+['Failure']
        assert new==[initial,point,delay,expected,sent,claimed],(old,new)
    assert version(original,True)==version(revised,True)
    return dict(physical=False,installed=False,release=False,authenticated_session=False,
                baseline=INPUT13,modules=hashes,sizes=checks['sizes'],sources=checks['composition'],
                usb=26,controls=10,version_callbacks=24,combined_callbacks=12,
                columns=['start_u32','callback','blocked_ms_or_stop','events','sent_start','claimed'],
                before=before,after=after,fresh_followups_per_build=len(after),
                optional_columns=['start_u32','missing','stop_during_failure_open','callback','ms','events','sent_start','claimed'],
                optional_after=measure(revised,extra=True))


if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in ([],['--compare']):raise ValueError('isolated only')
    print(json.dumps(compare() if sys.argv[1:] else measure(packaged()),indent=2,allow_nan=False))

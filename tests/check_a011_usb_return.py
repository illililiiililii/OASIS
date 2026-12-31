"""Installed-package USB callbacks on one ARM instance. No host USB access or identity enrollment."""
from collections import Counter
import json
import os
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from check188_worker import EnrolledUsb,emu
from check_a011_readback import record
from check_a011_pair import R11,R12,R13,INPUT12,INPUT13,PROFILES,read,folder,app_files,PREFIX,checksum,INPUT11


class Listener(EnrolledUsb):
    def __init__(self,path,case):
        super().__init__(path,case)
        self.events_open=Counter()
        self.delay=0
        self.blocked=None

    def CreateEventW(self,*args):
        handle=super().CreateEventW(*args)
        if handle:self.events_open[handle]+=1
        return handle

    def CloseHandle(self,handle,*args):
        assert self.events_open[handle]>0
        self.events_open[handle]-=1
        return super().CloseHandle(handle,*args)

    def bulk(self,pipe,*args):
        transfer=super().bulk(pipe,*args)
        if pipe==self.expected_input and transfer:
            self.blocked=transfer
            self.ready_at=self.ms+self.delay
        return transfer

    def complete(self,transfer,*args):
        if transfer==self.blocked and self.ms<self.ready_at:return 0
        return super().complete(transfer,*args)

    def attempt(self,case,pid,delay=0):
        # Re-enumerate the emulated peer without reloading or editing the DLL.
        assert not self.pipes and not self.transfers and not any(self.events_open.values())
        self.case=case
        self.cpu.mem_write(self.device+4+10,struct.pack('<H',pid))
        self.delay=delay
        self.version_header_sent=self.version_body_sent=False
        start=self.ms
        sent=len(self.wire_writes)
        opened=len(self.opened)
        signals=len(self.signaled)
        closed=self.calls['close_transfer']
        r=self.attach()
        assert not any(self.events_open.values()) and not self.allocations
        assert not self.pipes and not self.transfers and not r['controls']
        return dict(pid=hex(pid),case=case,reply_ms=delay,wait_ms=self.ms-start,
                    claimed=r['accepted'],events=r['signals'][signals:],
                    sent=len(r['inputs'])-sent,pipes=r['opened'][opened:],
                    closed=r['closed_transfers']-closed)


def exercise(path):
    client=Listener(path,'version')
    rows=[]
    for case,pid,delay in (
            ('version',0x2d02,0),('version',0x2d03,0),
            ('version',0x2d00,0),('version-disconnect',0x2d00,0),
            ('version',0x2d00,100),('version',0x2d00,2900),
            ('version',0x2d00,3200),('version',0x2d00,0),
            ('version',0x2d00,8500),('version',0x2d00,0)):
        row=client.attempt(case,pid,delay)
        if pid in (0x2d02,0x2d03):
            assert not row['claimed'] and not row['events'] and not row['pipes'] and not row['sent']
        else:
            assert row['claimed'] and row['pipes']==[129,1] and row['sent']==1
            failure=case=='version-disconnect' or delay>=3000
            assert row['events']==['Switch','Failure' if failure else 'Ready'],row
            if delay>=3000:assert 3000<=row['wait_ms']<3010,row
            elif delay:assert delay<=row['wait_ms']<delay+10,row
        rows.append(row)
    # These are fresh callbacks at later uptime. There is no listener or dongle boot model.
    late=Listener(path,'version')
    late.ms=12000
    later=late.attempt('version',0x2d00)
    assert later==rows[2]
    foreign=Listener(path,'switch')
    foreign.cpu.mem_write(foreign.device+4+8,struct.pack('<HH',0x1234,0x6860))
    other=foreign.attach()
    assert not other['accepted'] and not other['controls'] and not other['opened']
    assert not any(foreign.events_open.values())
    return dict(rows=rows,late_callback_uptime_ms=12000,late_callback=later,
                unrelated_switch_requests=0,remaining_events=sum(client.events_open.values()))


def reconnect(path):
    """One loaded DLL across disconnect, timeout, excluded peers and clean returns."""
    client=Listener(path,'version')
    result=Counter()
    for _ in range(16):
        for case,pid,ms,events,closed in (
                ('version-disconnect',0x2d00,0,['Switch','Failure'],1),
                ('version',0x2d02,0,[],0),
                ('version',0x2d00,0,['Switch','Ready'],2),
                ('version',0x2d00,3200,['Switch','Failure'],2),
                ('version',0x2d03,0,[],0),
                ('version',0x2d00,100,['Switch','Ready'],2)):
            row=client.attempt(case,pid,ms)
            assert row['events']==events and row['closed']==closed
            assert row['sent']==int(bool(events)) and row['claimed']==bool(events)
            assert row['pipes']==([129,1] if events else [])
            assert row['wait_ms']==min(3000,ms)
            result[case if not events else ('timeout' if ms>=3000 else
                   'returned' if events[-1]=='Ready' else 'disconnect')]+=1
    assert result==dict(version=32,disconnect=16,returned=32,timeout=16)
    return dict(excluded=result['version'],disconnect=result['disconnect'],timeout=result['timeout'],
                next_ready=result['returned'],remaining_events=sum(client.events_open.values()),
                remaining_transfers=len(client.transfers),remaining_allocations=len(client.allocations),
                remaining_pipes=len(client.pipes))


def profile_test(profile,version):
    if not __debug__ or version not in (R11,R12,R13):raise ValueError('isolated USB only')
    expected={R11:INPUT11,R12:INPUT12,R13:INPUT13}[version]
    spec=record(profile,version)
    root=folder(profile,version)
    assert root.resolve(strict=True)==root
    pair=read(root/'USB/GD13MY',tuple(spec['archive']))
    key=PREFIX+'i30usb.dll'
    data,=[b for k,b in app_files(*pair) if k.casefold()==key]
    assert checksum(data)==spec['files'][key]==expected
    fields=(b'Hyundai',b'Android Auto',b'i30 GD13MY USB test',b'1.0')
    assert data.count(b''.join(field.ljust(36,b'\0') for field in fields))==1
    with TemporaryDirectory(prefix='usb-return-') as tmp, \
         patch.object(emu,'FORMAT',Path(os.environ['GD13MY_HOME_EXPORTS'])):
        path=Path(tmp)/'i30usb.dll'
        path.write_bytes(data)
        path.with_name('abi.json').write_text(json.dumps({path.name:dict(
            aoa_manufacturer='Hyundai',aoa_model='Android Auto',aoa_version='1.0')}))
        assert checksum(path.read_bytes())==expected
        with patch.object(emu,'UsbClient',EnrolledUsb):
            standard=emu.verify_usb_client(path)
        assert len(standard)==26
        result=exercise(path)
        if version in (R12,R13):
            from check_a011_return_limit import boundary
            from check_a011_handoff import reference
            saved=reference('r11-usb-limit')
            if version==R12:
                assert saved['modules'][path.name]==expected
            else:
                from check_a011_pair import sizing13
                from check_a011_version_event import matrix,combined
                assert sizing13()['modules'][path.name]==expected
            stored=reference('r11-usb-return')
            assert all(stored[k]==v for k,v in result.items())
            result['deadlines']=boundary(path,True)
            assert result['deadlines']==saved['after']
            result['columns']=saved['columns']
            if version==R13:
                baseline=reference('r12-version-event')
                assert matrix(path)==baseline['after']
                assert combined(path,True)==baseline['split_after']
                result['version_events']=len(baseline['after'])
                result['split_events']=len(baseline['split_after'])
                result['mixed']=reconnect(path)
    return dict(version=version,receiver=expected,physical=False,authenticated_session=False,
                hardware_adapter_verified=False,standard=len(standard),**result)


def run():
    if not __debug__ or sys.argv[1:] not in ([],['--r12'],['--r13']):raise ValueError('fixed packages only')
    if not sys.argv[1:]:return profile_test('enhanced',R11)
    version=R13 if sys.argv[1]=='--r13' else R12
    base,enhanced=[profile_test(p,version) for p in PROFILES]
    assert base==enhanced
    return dict(profiles=PROFILES,**enhanced)


if __name__=='__main__':
    print(json.dumps(run(),indent=2,allow_nan=False))

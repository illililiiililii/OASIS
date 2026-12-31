"""Compare pinned R11 and the composed return check in isolated USB callbacks."""
from check_a011_usb_return import (Listener,TemporaryDirectory,patch,Path,os,emu,checksum,
                                  folder,record,read,app_files,PREFIX,INPUT11,R11,json,sys,exercise)
from check_a011_pair import a011_receiver,verify_handoff
from check_a011_handoff import reference
from oasis_a011_receiver import CLIENT


class Blocking(Listener):
    delay_at=None

    def stall(self,where,transfer):
        if self.delay_at==where and self.blocked==transfer:
            self.Sleep(self.pause)
            self.delay_at=None

    def status(self,transfer,*args):
        result=super().status(transfer,*args)
        self.stall('status',transfer)
        return result

    def close_transfer(self,transfer,*args):
        result=super().close_transfer(transfer,*args)
        self.stall('close',transfer)
        return result


def boundary(path,checked):
    rows=[]
    for initial in (0,0xfffffc00):
        job=Blocking(path,'version')
        for point in ('status','close'):
            for delay in (2999,3000,3001):
                # Advance only the mock device uptime. The production clock
                # arithmetic, gate, and three-second budget are unchanged.
                job.ms+=((initial-job.ms)&0xffffffff)
                job.delay_at=point
                job.pause=delay
                event=job.attempt('version',0x2d00)
                assert job.delay_at is None and event['wait_ms']==delay
                assert event['claimed'] and event['closed']==2 and event['pipes']==[129,1]
                outcome='Failure' if checked and delay>=3000 else 'Ready'
                assert event['events']==['Switch',outcome],event
                fresh=job.attempt('version',0x2d00)
                assert fresh['events']==['Switch','Ready'] and fresh['wait_ms']==0 and fresh['closed']==2
                rows.append([initial,point,delay,outcome,fresh['events'][-1]])
    return rows


def run():
    if not __debug__ or sys.argv[1:]:raise ValueError('isolated receiver comparison only')
    baseline=reference('r11-route-open')
    modules,checks=a011_receiver(handoff=True,r7=True,r8=True,r9=True,swipe=True,retry=True,
                                 display_retry=True,retry_read=True,wave_open=True,version_return=True)
    assert checks['identity']=='A010 public binding' and not any(checks[k] for k in ('physical','installed','release'))
    assert len(checks['usb_cases'])==26 and checks['controls']==10
    assert checks['composition']==baseline['sources']|{CLIENT:checks['composition'][CLIENT]}
    verify_handoff(modules['i30nav.dll'],R11)
    hashes={k:checksum(b) for k,b in modules.items()}
    assert hashes.keys()==baseline['modules'].keys()
    assert {k for k,v in hashes.items() if baseline['modules'][k]!=v}=={'i30usb.dll'}
    src=folder('enhanced',R11)
    assert src.resolve(strict=True)==src
    pair=read(src/'USB/GD13MY',tuple(record('enhanced',R11)['archive']))
    old,=[b for k,b in app_files(*pair) if k.casefold()==PREFIX+'i30usb.dll']
    assert checksum(old)==INPUT11
    trial=modules['i30usb.dll']
    stored=reference('r11-usb-return')
    results=[]
    with TemporaryDirectory(prefix='return-check-') as tmp, \
         patch.object(emu,'FORMAT',Path(os.environ['GD13MY_HOME_EXPORTS'])):
        for enabled,data in ((False,old),(True,trial)):
            path=Path(tmp)/('trial' if enabled else 'original')/'i30usb.dll'
            path.parent.mkdir()
            with path.open('xb') as out:out.write(data)
            assert path.read_bytes()==data
            path.with_name('abi.json').write_text(json.dumps({path.name:dict(aoa_manufacturer='Hyundai')}))
            assert all(stored[k]==v for k,v in exercise(path).items())
            results.append(boundary(path,enabled))
    return dict(physical=False,installed=False,release=False,authenticated_session=False,
                baseline=INPUT11,modules=hashes,sizes=checks['sizes'],sources=checks['composition'],
                usb=26,controls=10,columns=['start_u32','callback','blocked_ms','status','next_attach'],
                before=results[0],after=results[1])


if __name__=='__main__':
    print(json.dumps(run(),indent=2,allow_nan=False))

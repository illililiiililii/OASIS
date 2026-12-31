"""Run Home transport taps against the .061 AV listener, no external calls."""
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
import sys

import pefile

from check_a011_radio import R11,blobs,home,tap


def trial(blob,nav):
    pe=pefile.PE(data=blob)
    names={v:k for k,v in home.rom_exports(Path(home.EXPORTS)).items()}
    imports={names[i.ordinal]:i.address for i in pe.DIRECTORY_ENTRY_IMPORT[-1].imports}
    results={}
    for dev,source,context in [('USB',0xad,0x220),('iPod',0xa5,0x320)]:
        for cmd in (1,2,4):
            for event in ('stable','owner','panel','newer','projection','rear','drive','expired','source','detach','pause'):
                a=home.AvBridgeArmTests('runTest')
                a.pe,a.imports=pe,imports
                a.setUp()
                for symbol in ('lSoundGetBasicStatusReceived','lSoundGetMuteValue','lSoundSendMuteToggleCode'):
                    a.fake[symbol]=0
                def sample():
                    a.source=source
                    a.usb_status=2
                    a.ipod_playback=a.ipod_status_received=1
                    a.ipod_connection=2
                    a.sample(0,[0]*6)
                def calls():
                    assert not a.display_requests and not a.seek and not a.presets
                    queue=a.usb_seek if dev=='USB' else a.ipod_seek
                    toggle=a.usb_toggle if dev=='USB' else a.ipod_toggle
                    assert not (a.ipod_seek or a.ipod_toggle if dev=='USB' else a.usb_seek or a.usb_toggle)
                    if cmd==4:
                        assert not queue and toggle in (0,1)
                        return toggle
                    direction=-1 if cmd==1 else 1
                    assert not toggle and (not queue or queue==([(direction,(1,0))] if dev=='USB' else [direction]))
                    return len(queue)
                sample()
                fired=[]
                def exchange():
                    address=a.cpu.reg_read(home.UC_ARM_REG_R0)
                    prior=a.exchange()
                    if address==home.STACK+16 and prior==cmd:
                        fired.append(cmd)
                        if event=='owner':a.cpu.mem_write(home.STACK+8,pack('<I',home.PANEL+1))
                        if event=='panel':a.testing_clock=True
                        if event=='newer':a.command(home.PANEL,a.tick,cmd,context)
                        if event=='projection':a.projecting=True
                        if event=='rear':a.camera=True
                        if event=='drive':a.drive=1
                        if event=='expired':a.tick+=1501
                        if event=='source':a.source=0xb8
                        if event=='detach':a.usb_status=a.ipod_connection=0
                        if event=='pause':a.usb_status,a.ipod_playback=3,2
                    return prior
                a.routes['InterlockedExchange']=exchange
                tap(a,nav,names,cmd,context)
                a.wake_listener(home.PANEL)
                assert fired==[cmd] and home.word(a.cpu,home.STACK+16)==(cmd if event=='newer' else 0)
                results[f'{dev}:{cmd}:{event}']=calls()
                a.usb_seek.clear()
                a.ipod_seek.clear()
                a.ipod_toggle=a.usb_toggle=0
                a.routes['InterlockedExchange']=a.exchange
                a.projecting=a.camera=a.testing_clock=False
                a.drive=0
                a.cpu.mem_write(home.STACK+8,pack('<I',home.PANEL))
                if event=='newer':
                    a.wake_listener(home.PANEL)
                    assert calls()==1
                    a.usb_seek.clear()
                    a.ipod_seek.clear()
                    a.ipod_toggle=a.usb_toggle=0
                a.tick+=200
                sample()
                assert calls()==0
                tap(a,nav,names,cmd,context)
                a.wake_listener(home.PANEL)
                assert calls()==1,(dev,cmd,event)
    return dict(sha256=sha256(blob).hexdigest(),size=len(blob),calls=results,fresh=len(results))


if __name__=='__main__':
    if not __debug__ or sys.argv[1:]:raise ValueError('isolated ARM only')
    old,new,nav,_=blobs(R11)
    panel=pefile.PE(data=nav)
    before=trial(old,panel)
    after=trial(new,panel)
    assert before['fresh']==after['fresh']==66
    assert before['sha256']=='3621f8d558d21290362164a16250803040d3490307566bed498cbf2b2df725e8'
    for key,value in after['calls'].items():
        dev,cmd,event=key.split(':')
        assert value==int(event=='stable'),(key,value)
        assert before['calls'][key]==int(event in ('stable','owner','panel','newer') or
                        (dev=='iPod' and cmd!='4' and event=='pause')),key
    assert sum(before['calls'].values())==26 and sum(after['calls'].values())==6
    print(json.dumps(dict(version=R11,physical=False,installed=False,nav=sha256(nav).hexdigest(),
                          gestures=264,baseline=before,candidate=after),indent=2))

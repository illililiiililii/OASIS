"""R11 enhanced Home button to stock AV display dispatch. In-memory ARM only."""
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
import sys

import pefile

from check_a011_radio import R11,blobs,home,tap,exercise,BT,trial as radio


def trial(blob,nav):
    pe=pefile.PE(data=blob)
    names={v:k for k,v in home.rom_exports(Path(home.EXPORTS)).items()}
    imports={names[i.ordinal]:i.address for i in pe.DIRECTORY_ENTRY_IMPORT[-1].imports}
    calls={}
    for name,source,context in [('FM',1,0x810000),('DMB',0xb8,0x100),
                                ('USB',0xad,0x220),('BT',0xc9,0x520|(7<<22))]:
        events=('stable','edge','wrap','source','drive','camera','owner','panel','projection',
                'expired','superseded','late_owner')
        events+={'FM':('band',),'USB':('detached','late_detach'),'BT':('reconnected','refresh','writing')}.get(name,())
        for event in events:
            a=home.AvBridgeArmTests('runTest')
            a.pe,a.imports=pe,imports
            a.setUp()
            for symbol in ('lSoundGetBasicStatusReceived','lSoundGetMuteValue','lSoundSendMuteToggleCode'):
                a.fake[symbol]=0
            def sample():
                a.source=source
                a.usb_status=2
                a.band=0x81
                if name=='BT':
                    a.cpu.mem_write(home.STACK+160,pack('<5I',2,0,a.tick,32,7))
                a.sample(9450,[9450,9670,0,0,0,0])
            if event=='wrap':a.tick=0xffffff00
            sample()
            fired=[]
            late=[]
            def driving():
                if fired and not late and event.startswith('late_'):
                    late.append(event)
                    if event=='late_owner':a.cpu.mem_write(home.STACK+8,pack('<I',home.PANEL+1))
                    if event=='late_detach':a.usb_status=0
                return a.drive
            a.routes['lSystemGetDriveState']=driving
            def exchange():
                address=a.cpu.reg_read(home.UC_ARM_REG_R0)
                prior=a.exchange()
                if address==home.STACK+16 and prior==3:
                    fired.append(event)
                    if event=='source':a.source=0xa1
                    if event=='band':a.band=0x82
                    if event=='drive':a.drive=1
                    if event=='owner':a.cpu.mem_write(home.STACK+8,pack('<I',home.PANEL+1))
                    if event=='panel':a.testing_clock=True
                    if event=='projection':a.projecting=True
                    if event=='camera':a.camera=True
                    if event=='expired':a.tick+=1501
                    if event=='edge':a.tick+=1500
                    if event=='superseded':a.command(home.PANEL,a.tick,3,context)
                    if event=='wrap':a.tick=100
                    if event=='detached':a.usb_status=0
                    if event=='refresh':a.cpu.mem_write(home.STACK+160,pack('<5I',4,0,a.tick,32,7))
                    if event=='writing':a.cpu.mem_write(home.STACK+160,pack('<I',3))
                    if event=='reconnected':a.cpu.mem_write(home.STACK+160,pack('<5I',4,0,a.tick,32,8))
                return prior
            a.routes['InterlockedExchange']=exchange
            tap(a,nav,names,3,context)
            a.wake_listener(home.PANEL)
            assert late==([event] if event.startswith('late_') else [])
            assert fired==[event] and home.word(a.cpu,home.STACK+16)==(3 if event=='superseded' else 0)
            assert a.display_requests in ([],[3]) and not a.seek and not a.usb_seek
            calls[name+':'+event]=len(a.display_requests)
            a.display_requests.clear()
            a.routes['InterlockedExchange']=a.exchange
            a.camera=a.projecting=a.testing_clock=False
            a.drive=0
            a.cpu.mem_write(home.STACK+8,pack('<I',home.PANEL))
            if event=='superseded':
                a.wake_listener(home.PANEL)
                assert a.display_requests==[3]
                a.display_requests.clear()
            a.tick+=200
            sample()
            assert not a.display_requests
            tap(a,nav,names,3,context)
            a.wake_listener(home.PANEL)
            assert a.display_requests==[3],(name,event)
    return dict(sha256=sha256(blob).hexdigest(),size=len(blob),calls=calls,fresh=len(calls))


if __name__=='__main__':
    if not __debug__ or sys.argv[1:]:raise ValueError('offline ARM only')
    old,new,nav,bt=blobs(R11)
    panel=pefile.PE(data=nav)
    before=trial(old,panel)
    assert before['sha256']=='3621f8d558d21290362164a16250803040d3490307566bed498cbf2b2df725e8'
    after=trial(new,panel)
    assert before['fresh']==after['fresh']==54
    expected={'stable','edge','wrap','refresh'}
    for key,value in after['calls'].items():
        source,event=key.split(':')
        assert value==int(event in expected),(key,value)
        assert before['calls'][key]==int(event in expected|{'owner','panel','superseded','band','reconnected','late_owner','writing'}
                                         or (event=='projection' and source!='USB')),key
    assert sum(before['calls'].values())==35 and sum(after['calls'].values())==13
    radio_result=radio(new,panel)
    assert radio_result['fresh']==36 and radio_result['sha256']==after['sha256']
    for key,value in radio_result['calls'].items():
        assert value==int(key.split(':')[1] in ('stable','edge','wrap'))
    modules={home.NAVI_EXE.casefold():nav,home.AV_EXE.casefold():new,BT:bt}
    checks=[exercise(modules,touch) for touch in (False,True)]
    assert len(checks[0]['checks'])==9 and len(checks[1]['handoffs'])==3
    print(json.dumps(dict(version=R11,physical=False,installed=False,nav=sha256(nav).hexdigest(),
                          open_gestures=216,baseline=before,candidate=after,
                          radio=radio_result,media=checks),indent=2))

"""Inject a media transition when the enhanced AV listener consumes a Home command.
All device calls terminate in the in-memory ARM fixture.
"""
import json
from hashlib import sha256
from pathlib import Path
from struct import pack
import sys

import pefile
from check_a011_readback import R9,R11,folder,record,read,hashes,app_files
from check_a011_bt_owner import home,BT
from check_a011_bt_pair import exercise
from test_map_route65 import RouteFixture
from media17_lab import (ROOT,ARCHIVE_NAMES,HOME_SOURCE_SHA,patch_av,
                         reflow_radio,reflow_radio_grid)


def blobs(version=R9,*,pc_rear14=False):
    if pc_rear14 and version!=R9:raise ValueError('require the R13 radio91 composition')
    if version not in (R9,R11):raise ValueError('pinned AV inputs only')
    spec=record('enhanced',version)
    dest=folder('enhanced',version)
    pair=read(dest/'USB/GD13MY',tuple(spec['archive']))
    actual=hashes(pair)
    assert all(actual[k]==v for k,v in spec['files'].items())
    inventory=(dest/'installed.json').read_bytes()
    assert sha256(inventory).hexdigest()==spec['pins'][1]
    full=json.loads(inventory)
    assert len(full)==125 and all(full[k]==v for k,v in actual.items())
    modules=dict(app_files(*pair))
    current=modules[home.AV_EXE]
    original=tuple((ROOT/'build/native-faces-lcd/app/GD13MY'/n).read_bytes() for n in ARCHIVE_NAMES)
    assert tuple(sha256(b).hexdigest() for b in original)==HOME_SOURCE_SHA
    stock=dict(app_files(*original))[home.AV_EXE]
    def build(enabled):
        code=patch_av(stock,Path(home.COMPILER),home.rom_exports(Path(home.EXPORTS)),
                      media_lab=True,bt_lab=True,open79=True,intent83=True,recheck83=True,
                      guard84=True,media85=True,rear81=True,radio91=enabled or version==R11,
                      open92=enabled and version==R11,pc_rear14=enabled and pc_rear14)
        return reflow_radio_grid(reflow_radio(code))
    assert build(False)==current
    bt,=(b for k,b in modules.items() if k.casefold()==BT)
    return current,build(True),modules[home.NAVI_EXE],bt


def tap(a,nav,names,cmd,context=0x810000):
    f=RouteFixture('runTest')
    f.pe=nav
    f.home_api=tuple(names[x.ordinal] for x in f.pe.DIRECTORY_ENTRY_IMPORT[-1].imports)
    f.setUp()
    f.visible=f.map_bounds=True
    f.hit=f.renderer_parent=home.MAP
    f.renderer=home.RENDER
    f.cpu.mem_write(f.state+104,pack('<I',1))
    f.cpu.mem_write(f.state+186,bytes([1]))
    home.HomeArmTests.active(f)
    f.tick=a.tick
    base=home.STACK+0x400
    f.cpu.mem_write(base,bytes(a.cpu.mem_read(home.STACK,328)))
    f.cpu.mem_write(f.state+48,pack('<II',base,home.word(f.cpu,base+4)))
    f.cpu.mem_write(f.state+24,pack('<I',home.word(f.cpu,base)))
    x,y={1:(470,316),2:(740,316),3:(605,178),4:(600,316),6:(510,248)}[cmd]
    for msg in (0x201,0x202):
        f.msg(msg,x,y,window=home.PANEL)
    assert f.av_requests==[(home.word(f.cpu,base+20),0x8052,home.PANEL)],(x,y,f.av_requests)
    assert home.word(f.cpu,base+16)==cmd and home.word(f.cpu,base+12)==a.tick
    assert home.word(f.cpu,base+156)==context
    a.cpu.mem_write(home.STACK,bytes(f.cpu.mem_read(base,328)))


def trial(blob,nav):
    pe=pefile.PE(data=blob)
    names={v:k for k,v in home.rom_exports(Path(home.EXPORTS)).items()}
    imports={names[i.ordinal]:i.address for i in pe.DIRECTORY_ENTRY_IMPORT[-1].imports}
    results={}
    for cmd in (1,2,6):
        expected=[1] if cmd==6 else [-1 if cmd==1 else 1]
        events=('stable','source','band','drive','owner','projection','camera','expired','edge','superseded','wrap')
        for event in events+(('removed','retuned','missing') if cmd==6 else ()):
            a=home.AvBridgeArmTests('runTest')
            a.pe,a.imports=pe,imports
            a.setUp()
            for name in ('lSoundGetBasicStatusReceived','lSoundGetMuteValue','lSoundSendMuteToggleCode'):
                a.fake[name]=0
            a.source=1
            def sample():
                a.sample(9450,[9450,9670,0,0,0,0])
            sample()
            fired=[]
            def exchange():
                address=a.cpu.reg_read(home.UC_ARM_REG_R0)
                prior=a.exchange()
                if address==home.STACK+16 and prior==cmd:
                    fired.append(event)
                    if event=='source':a.source=0xad
                    if event=='band':a.band=0x82
                    if event=='drive':a.drive=1
                    if event=='owner':a.cpu.mem_write(home.STACK+8,pack('<I',home.PANEL+1))
                    if event=='projection':a.projecting=True
                    if event=='camera':a.camera=True
                    if event=='removed':a.cpu.mem_write(home.STACK+0x204,bytes(4))
                    if event=='retuned':a.cpu.mem_write(home.STACK+0x204,pack('<I',9960))
                    if event=='missing':a.routes['lRadioGetPresetPointer']=lambda:0
                    if event=='expired':a.tick+=1501
                    if event=='edge':a.tick+=1500
                    if event=='superseded':a.command(home.PANEL,a.tick,5)
                    if event=='wrap':a.tick=100
                return prior
            if event=='wrap':a.tick=0xffffff00
            a.routes['InterlockedExchange']=exchange
            tap(a,nav,names,cmd)
            a.wake_listener(home.PANEL)
            assert fired==[event] and home.word(a.cpu,home.STACK+16)==(5 if event=='superseded' else 0)
            assert not (a.seek if cmd==6 else a.presets)
            calls=a.presets if cmd==6 else a.seek
            assert not calls or calls==expected
            results[f'{cmd}:{event}']=len(calls)
            calls.clear()
            a.routes['InterlockedExchange']=a.exchange
            a.routes['lRadioGetPresetPointer']=lambda:home.STACK+0x200
            a.drive,a.source,a.band=0,1,0x81
            a.projecting=a.camera=False
            a.cpu.mem_write(home.STACK+8,pack('<I',home.PANEL))
            if event=='superseded':
                a.wake_listener(home.PANEL)
                assert a.presets==[0] and not a.seek
                a.presets.clear()
            sample()
            assert not calls
            a.tick+=200
            tap(a,nav,names,cmd)
            a.wake_listener(home.PANEL)
            assert calls==expected,(cmd,event,calls)
    return dict(sha256=sha256(blob).hexdigest(),size=len(blob),calls=results,fresh=len(results))


if __name__=='__main__':
    if not __debug__ or sys.argv[1:]:raise ValueError('isolated ARM only')
    old,new,nav,bt=blobs()
    panel=pefile.PE(data=nav)
    before=trial(old,panel)
    assert before['sha256']=='3401f40158a9af2e9b9091646a721104e477cd5bf20f806a859fdb95e81a8097'
    after=trial(new,panel)
    assert before['fresh']==after['fresh']==36
    for key,value in after['calls'].items():
        cmd,event=key.split(':')
        assert value==int(event in ('stable','edge','wrap')),(key,value)
        assert before['calls'][key]==int(event not in ('camera','expired') and
                                         (cmd=='6' or event not in ('source','drive'))),key
    modules={home.NAVI_EXE.casefold():nav,home.AV_EXE.casefold():new,BT:bt}
    checks=[exercise(modules,touch) for touch in (False,True)]
    assert len(checks[0]['checks'])==9 and len(checks[1]['handoffs'])==3
    print(json.dumps(dict(physical=False,installed=False,nav=sha256(nav).hexdigest(),
                          bt=sha256(bt).hexdigest(),radio_taps=144,R9=before,candidate=after,
                          candidate_media=checks),indent=2))

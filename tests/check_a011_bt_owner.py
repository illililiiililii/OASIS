"""Replay a change in Home ownership inside a BT window query on ARM.
The enhanced BT executable comes from the R7 package. The AV peer is
the existing two-process fixture. All outbound button pairs stop in RAM.
"""
from hashlib import sha256
import json
from pathlib import Path
from struct import pack

import pefile
from check_a011_readback import R7,folder,record,read,hashes,app_files
from test_oasis_bt_home import BluetoothArm,home
from media17_lab import patch_bluetooth_lab,ROOT,ARCHIVE_NAMES,HOME_SOURCE_SHA

BT='/application/bt/bthabigp.exe'


def blobs():
    spec=record('enhanced',R7)
    pair=read(folder('enhanced',R7)/'USB/GD13MY',tuple(spec['archive']))
    actual=hashes(pair)
    assert all(actual[k]==v for k,v in spec['files'].items())
    current,=(b for k,b in app_files(*pair) if k.casefold()==BT)
    original=tuple((ROOT/'build/native-faces-lcd/app/GD13MY'/n).read_bytes() for n in ARCHIVE_NAMES)
    assert tuple(sha256(b).hexdigest() for b in original)==HOME_SOURCE_SHA
    stock,=(b for k,b in app_files(*original) if k.casefold()==BT)
    candidate=patch_bluetooth_lab(stock,Path(home.COMPILER),home.rom_exports(Path(home.EXPORTS)),
                                  bt61=True,bt85=True)
    return current,candidate


def trial(blob):
    pe=pefile.PE(data=blob)
    keys=[]
    for cmd in (4,1,2):
        for off,value in ((4,0x224),(8,0)):
            t=BluetoothArm('runTest')
            t.bt=pe
            t.setUp()
            t.command(cmd)
            t.replace_at_foreground=off,value
            t.poll()
            assert t.replace_at_foreground is None
            assert home.word(t.a.cpu,home.STACK+164)==0
            keys.append(t.keys.copy())
            t.keys.clear()
            t.a.cpu.mem_write(home.STACK+8,pack('<I',home.PANEL))
            t.poll()
            assert not t.keys
            t.command(4)
            t.poll()
            assert len(t.keys)==2 and t.keys[0][0] in (5,6) and t.keys[1]==(t.keys[0][0],0)
            assert t.keys[0][1]==1
    return dict(sha256=sha256(blob).hexdigest(),size=len(blob),stale=keys,fresh=6)


def run():
    if not __debug__:raise ValueError('ARM bench assertions required')
    current,candidate=blobs()
    BluetoothArm.setUpClass()
    before,after=trial(current),trial(candidate)
    assert before['stale']==[[(k,1),(k,0)] for k in (6,6,4,4,8,8)]
    assert after['stale']==[[] for _ in range(6)]
    return dict(physical=False,installed=False,peer='AV fixture',source=R7,
                scenarios=['play-pause','previous','next'],changes=['USB','owner gone'],
                before=before,after=after)


if __name__=='__main__':print(json.dumps(run(),indent=2))

"""Identify the OEM menu branch. Do not publish UART contents or treat menu entry as a restore."""
from hashlib import sha256
import json
from pathlib import Path
import re
from check89_stock_return import WORK,RETURN,FOLDERS,COLD,commands,digest
from oasis88_package import DOC

NORMAL=['STU01','GMP04','NMN01','NMN02','NMN04_3']
STALE=['STU01','GMP04','NMN01','NMN06_1','GMP04','SMP04']


def pathproof(path,success):
    p=path/'oem.serial.log'
    assert p.resolve()==p and p.is_file()
    with p.open('rb') as stream:
        text=stream.read(1200000)
    chain=['STU01']
    for entry in re.finditer(rb'::ShotChange \(SHOT_(\w+) -> SHOT_(\w+)\)',text):
        if len(chain)==len(NORMAL if success else STALE):break
        assert entry[1].decode()==chain[-1]
        chain.append(entry[2].decode())
    assert chain==(NORMAL if success else STALE),chain
    start=b'CIsGen20CheckReadyUpgrade::onEntry'
    check=b'CIsGen20CheckReadyUpgrade::onHandleCheckMedia'
    if success:
        assert 0<text.find(start)<text.find(check)
        end=text.index(check)+len(check)
        assert b'::OnMapLButtonUp' not in text[:end]
    else:
        key=b' -> SHOT_SMP04)'
        end=text.index(key)+len(key)
        assert start not in text[:end] and check not in text[:end]
        assert b'::OnMapLButtonUp' in text[:end]
    return dict(shots=chain,prefix=end,prefix_sha256=sha256(text[:end]).hexdigest(),
                upgrade_checked=success)


def report():
    assert __debug__ and digest(WORK/'install-cold.json')==COLD
    inputs=[]
    for folder in (WORK,RETURN):
        p=folder/'consent.json'
        assert p.resolve()==p
        playback=json.loads(p.read_bytes())
        assert playback==commands(*FOLDERS,historical=folder==WORK)
        inputs.append(playback['ui_commands'])
    assert [a['ticks'] for a in inputs[0]]==[b['ticks'] for b in inputs[1]]
    changed=[i for i,(x,y) in enumerate(zip(*inputs)) if x!=y]
    assert changed==[4,5,6]
    result=dict(checkpoint=COLD,physical=False,completed_restore=False,
                requested_ticks=[x['ticks'] for x in inputs[0]],
                changed=[dict(index=i,before=inputs[0][i]['command'],after=inputs[1][i]['command']) for i in changed],
                stock=pathproof(WORK/'install-prepared',True),
                stale=pathproof(WORK/'restore-prepared',False),
                corrected=pathproof(RETURN/'restore-prepared',True))
    raw=(json.dumps(result,indent=2)+'\n').encode()
    record=DOC/'oasis89'/'factory89-route.json'
    if record.exists():assert record.read_bytes()==raw
    else:
        with record.open('xb') as f:f.write(raw)
    print('stock menu entry only',changed,result['corrected']['shots'])


if __name__=='__main__':
    if not __debug__:raise ValueError('assertions required')
    report()

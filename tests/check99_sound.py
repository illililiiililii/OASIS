"""Read-only .061 SOUND evidence. Synthetic receive arguments, no hardware APIs."""
import csv
from hashlib import sha256
import json
from check96_vehicle import INDEX,SCOPE
from oasis53_arm import Arm,stock,TMP

LIB='DiskA/Application/Av/LibSound.dll'
FIELDS=('VolumeValue','BTVolume','NaviVolume','FaderValue','BalanceValue',
        'MuteValue','BassValue','MiddleValue','TrebleValue','SoundAuthority')


def run():
    if not __debug__:
        raise ValueError('checked comparisons required')
    files=stock()
    mods=json.loads((INDEX/'symbols.json').read_bytes())['modules']
    inventory={r['path']:r['sha256'] for r in csv.DictReader(
        SCOPE.read_text(encoding='utf8').splitlines(),delimiter='\t')}
    assert len(mods)==399 and all(m['sha256']==inventory[k] for k,m in mods.items())
    assert sha256(files['LibSound.dll']).hexdigest()==inventory[LIB]
    consumers={}
    for suffix in (*FIELDS,'EQData','VariableEQ'):
        symbol='lSoundGet'+suffix
        ordinal,=[i for i,(_,s) in mods[LIB]['exports'].items() if s==symbol]
        consumers[suffix]=sorted(p for p,m in mods.items() if any(
            dll.lower()=='libsound.dll' and str(sym) in (ordinal,symbol)
            for dll,sym in m['imports'].values()))
    assert all('DiskA/Application/Av/GDdmedia.exe' in consumers[k]
               for k in ('FaderValue','BalanceValue','EQData','VolumeValue','MuteValue'))
    rows=[]
    for amp in (0,1):
        a=Arm(files,'LibSound.dll')
        # Logging stub only. An unexpected service or transport call fails the run.
        a.handlers['lCommRetailMsg']=lambda *_:0
        a.put(0x104078,TMP+256)
        a.put(0x10407c,TMP+272)
        def snapshot():
            return {key:a.run('lSoundGet'+key) for key in FIELDS}
        def received(tag,payload):
            a.rx('lSoundHandleReceivedProtocol',tag,payload)
            return snapshot()
        base=[12,0,amp<<7,8,12,0,9,10,11,0,0,0]
        origin=received(0x59,base)
        assert a.run('ISoundGetAmpType')==amp
        changed={}
        for index,key in ((3,'FaderValue'),(4,'BalanceValue'),(6,'BassValue'),
                          (7,'MiddleValue'),(8,'TrebleValue')):
            assert origin[key]==base[index]
            for value in (8,9,10,11,12):
                other=base.copy()
                other[index]=value
                assert received(0x59,other)==dict(origin,**{key:value})
                assert received(0x59,base)==origin
            changed[key]=index
        saved=[origin['FaderValue'],origin['BalanceValue']]
        # Arbitrary report values, not directions or settings intended for a car.
        for fb in ([10,12],[10,9],[8,9],saved):
            assert received(0xb5,fb)==dict(origin,FaderValue=fb[0],BalanceValue=fb[1])
        assert snapshot()==origin
        assert set(a.calls)=={'lCommRetailMsg'}
        rows.append(dict(amp=amp,fields=changed,variations=25,position_reports=4,
                         original=saved,readback_equal=True))
    return dict(physical=False,synthetic_rx=True,transmissions=0,lib=inventory[LIB],
                imports=consumers,profiles=rows)


if __name__=='__main__':
    print(json.dumps(run(),indent=2))

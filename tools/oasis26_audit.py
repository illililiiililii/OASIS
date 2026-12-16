"""OASIS PC integration checks. No device access or private frame export."""
from hashlib import sha256
from pathlib import Path
from statistics import median
import json
import re
from oasis26_package import LAB, ROOT, WORK, ABI, TARGET
from stage_gd13my_media import digest
from av10_keep import load, hashes, REF, OEM, PINS, OFFICIAL


def historical():
    source=WORK/'astra-dsp/live06/live.jsonl'
    pin=digest(source)
    assert pin=='2d8bbab13fe1b02472d0b82f97214c94ee4334ada38c4f6e857de60ac179c02a'
    frames=[]
    with source.open('r') as fp:
        for line in fp:
            item=json.loads(line)
            if item['event']=='ack':
                lcd=item['lcd']
                assert lcd['visible'] and lcd['vid']==2 and lcd['overlays']==1
                assert lcd['plane_sha256']==item['packed_sha256'] and item['output_pa']!=lcd['plane_pa']
                assert item['submit']<=item['reply']<=item['irq_ack']<=item['retired']<=item['ticks']
                assert item['size']==item['consumed']>0 and item['fenced'] and not item['missing']
                assert item['ack']==item['seq']==item['pictures']==len(frames)+2
                assert item['verified']==len(frames)+1
                assert not frames or frames[-1]['ticks']<=item['submit']
                frames.append(item)
    assert item['event']=='end' and item['released'] and item['reason']=='unexpected release'
    assert item['retired']==len(frames)+1==4937
    assert item['received']==item['acknowledged']==item['irq26']==4943
    span=frames[-1]['t']-frames[0]['t']
    assert 3600<=span<7200 and pin==digest(source)
    return dict(source=pin,span=round(span,4),picture_acks=len(frames),end=item['reason'],
                observed_hz=round((len(frames)-1)/span,4),
                median_interval_ms=median(r['interval_ms'] for r in frames[1:]),
                max_interval_ms=max(r['interval_ms'] for r in frames[1:]),
                min_guest_available=min(r['guest_available_bytes'] for r in frames if 'guest_available_bytes' in r))


def package():
    assert digest(LAB/'release-worker/abi.json')==ABI
    assert digest(ROOT/'manifest.json')=='ce652a2ad5b8d085eb69ffb69071ba448f0b0d7002e0e839adbdd1b709000e74'
    files=json.loads((ROOT/'manifest.json').read_bytes())['files']
    pair=load(ROOT/'archive')
    for name,data in zip(('app.hdr','app.spd.000'),pair,strict=True):
        assert sha256(data).hexdigest()==files['gd13my/'+name]['sha256']
    actual=hashes(pair)
    del pair
    for path,pins in ((OEM/'GD13MY',OFFICIAL),(REF,PINS)):
        pair=load(path)
        assert tuple(sha256(x).hexdigest() for x in pair)==pins
        if path==REF:
            prior=hashes(pair)
        else:
            stock=hashes(pair)
        del pair
    assert len(actual)==122 and TARGET not in actual
    actual[TARGET]=stock[TARGET]
    assert actual==json.loads((ROOT/'installed.json').read_bytes())
    assert actual.keys()==prior.keys()
    changed={k:v for k,v in actual.items() if prior[k]!=v}
    assert set(changed)<={TARGET}|{'/application/navi/'+f for f in ('i30usb.dll','i30aa.exe','i30nav.dll')}
    return dict(official=len(stock),installed=len(actual),delta_from_rc5=changed)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    print(json.dumps(historical()),flush=True)
    print(json.dumps(package()),flush=True)

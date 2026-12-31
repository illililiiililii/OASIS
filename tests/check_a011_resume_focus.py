"""Correlate the closed 2214 return failure with foreground changes, without a new boot."""
from ast import literal_eval
from hashlib import sha256
from pathlib import Path
import json
import sys

from check111_controls import ROOT,TAGS

PINS={
    '2194':('enhanced','b23fc22578e9618679027e8ee52d7ee7704692fad6a1f05209e38016b0af61ca',
            'd3b2aa528b192663eda79f2881e3152d5c2a5954eb4e2283495656491946ad1e'),
    '2204':('head','283df61253975896a611cf7195e601039e230c09423b82b6d064479199ca1123',
            '92b3ca45e70452acb981aeac594d64ffc4a75f5b7a8dbe3467bfbe49087c42e1'),
    '2214':('mix','7540c3ffeb8cec0dcec941694721c25d9106d68afa116a431810634abcd3c935',
            'a47147bed18e59efe51f35fcaa0c3d61d7bb4bd312768066464879598df40b3f')}
RESUMED=b'i30 CE projection resumed on its authorized surface.'
YIELDED=b'i30 CE projection yielded to the stock display.'


def pin(p,digest):
    assert p.resolve(strict=True)==p
    raw=p.read_bytes()
    assert sha256(raw).hexdigest()==digest
    return raw


def compare(output,serial):
    lines=output.decode('utf8').splitlines()
    keys=[literal_eval(x[6:]) for x in lines if x.startswith('key89 ')]
    granted,=[r for r in keys if r['name']=='granted']
    assert (granted['parks'],granted['returns'],granted['video'],granted['focus'])==(1,1,30,[1,2,1])
    start=granted['tick']
    samples={}
    changes=[]
    for line in lines:
        if line.startswith('state89 '):
            parts=line.split()
            if int(parts[1])<start:continue
            assert len(parts)==13 and parts[6:9]==['1','1','1']
            samples.setdefault(int(parts[9]),int(parts[1])-start)
        if line.startswith('route89 '):
            _,tick,data=line.split(' ',2)
            if int(tick)<start:continue
            record=literal_eval(data)
            assert record[2:4]==(1,1)
            focus=record[-1]
            if changes and changes[-1][1]==focus:continue
            if changes:assert focus[:-1]==changes[-1][1]
            changes.append([int(tick)-start,focus])
    assert changes and changes[0]==[0,[1,2,1]]
    assert 0<samples[31]<samples[32]
    assert serial.count(b'O62 resume')==serial.count(b'O62 park')==1
    tail=serial.split(b'O62 resume')[1].splitlines()
    moves=[1 if s==RESUMED else 2 for s in tail if s in (RESUMED,YIELDED)]
    assert moves==[f[-1] for t,f in changes]
    return dict(grant=start,focus_after_grant=changes,first_two_ack_observations=[samples[31],samples[32]],
                ack_gap_ticks=samples[32]-samples[31],reported_back=any(k['name']=='back' for k in keys))


def run():
    log=Path(__file__).resolve().parents[2]/'Workspace/astra92'
    rows={}
    for n,(prefix,console,serial) in PINS.items():
        base=log/f'a011-r12-{prefix}-controls-{n}'
        folder=ROOT/(TAGS[64]+n)
        row=compare(pin(base.with_suffix('.out'),console),pin(folder/'test.serial.log',serial))
        row.update(output=console,uart=serial)
        if n=='2214':
            err=pin(base.with_suffix('.err'),'fb0d6ed54d78da1b3d090b1a826e371959efcbd76709369cb93673e5d1122ec9')
            assert b"assert p.timing[30]['keyframe'] and all(r['ok'] for r in p.surfaces[30:])" in err
            assert err.rstrip().endswith(b'AssertionError') and not row['reported_back']
            assert not (folder/'closed89.json').exists()
            changes=row['focus_after_grant']
            assert changes[-1][1]==[1,2,1,2,1]
            a,b=row['first_two_ack_observations']
            assert changes[1][0]==a<changes[2][0]<b
            row['extra_native_ticks']=changes[2][0]-changes[1][0]
        else:
            r=json.loads((folder/'closed89.json').read_bytes())
            assert r['tls'] and r['goodbye'] and r['navi']['same_session'] and row['reported_back']
            assert row['focus_after_grant']==[[0,[1,2,1]]]
            assert r['ack'][30]['keyframe'] and len(r['surfaces'])==42 and all(z['ok'] for z in r['surfaces'])
        rows[n]=row
    return dict(physical=False,release=False,synthetic=True,ticks_per_second=32768,
                scope='published state samples, no packet or pixel timestamps inferred',cases=rows)


if __name__=='__main__':
    if not __debug__ or sys.argv[1:]:raise ValueError('fixed failed trial and controls only')
    print(json.dumps(run(),indent=2))

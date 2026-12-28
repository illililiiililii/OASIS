"""Replay stored first-full decisions against their original .061 primary hashes."""
from hashlib import sha256
import json
from check89_camera import ROOT,DOC,complete,STOCK_PRIMARY,STOCK_KEY_PIXELS

OUT=DOC/'oasis89'
PROFILES=('base26 basic26 cursorA cursorB cuts deltaFirst26 enh26 fast26 gc89boot gc89factory '
          'gc89front gc89hold20 gc89origin gc89ref gc89rollback gc89trial hot26 linear '
          'normalB26 normalE26 normalR26 pack26 shift20 stock26').split()


def verify(tag):
    evidence=json.loads((OUT/(tag+'.json')).read_bytes())
    src=(ROOT/tag/'rear86.jsonl').read_bytes()
    if tag in ('compare89cursorA','compare89cursorB'):
        evidence.update(hash=evidence['front'],changes=[evidence['full']],
                        request=json.loads(src.splitlines()[0])['ticks'])
    assert sha256(src).hexdigest()==evidence['hash']
    rows=[m for m in map(json.loads,src.splitlines()) if m['event']=='camera75']
    assert 2*evidence['pairs']==len(rows)
    first=next(x for x in rows if x['primary565']==STOCK_PRIMARY and x['keys']==STOCK_KEY_PIXELS and
               x['number']==x['expected']==x['video_number'])
    marked=next(x for x in evidence['changes'] if complete(x))
    assert (first['seq'],first['edge'],first['tick75']-evidence['request'])==(
            marked['seq'],marked['edge'],marked['tick'])
    for k,v in [('keys',360776),('warning',8004),('guide',15217),('count_match',False)]:
        assert not complete(dict(marked,**{k:v}))
    assert evidence['full']==marked
    before=evidence
    if tag=='compare89gc89hold20':
        before=json.loads((OUT/'before-primary'/(tag+'.json')).read_bytes())
        assert before|{'full':marked}==evidence and before['full']['keys']==312777
        assert before['first8']=='FAIL incomplete stock camera foreground'
    return dict(source=evidence['hash'],old=before['full']['tick'],
                actual=marked['tick'],seq=marked['seq'],verdict=evidence['first8'])


if __name__=='__main__':
    if not __debug__:raise ValueError('assertions required')
    report={tag:verify('compare89'+tag) for tag in PROFILES}
    drift={k for k,v in report.items() if v['old']!=v['actual']}
    assert drift=={'gc89hold20'}
    path=OUT/'primary89-first.json'
    blob=(json.dumps(report,indent=2)+'\n').encode()
    if path.exists():assert path.read_bytes()==blob
    else:
        with path.open('xb') as fd:fd.write(blob)
    print(len(report),drift,report['gc89hold20'])

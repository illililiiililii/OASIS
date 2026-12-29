"""Recheck the PC entry experiment from scalar, PCM and screen ledgers."""
import json
from statistics import median

from check92_rejoin import rejoin, ROOT, read


def report():
    bench=read(ROOT.parent/'astra92/entry1.json')
    assert (bench['entries'],bench['order'])==(16384,'ABBAABBA')
    for i,key in enumerate(('reference','entry')):
        group=bench[key]
        assert len(group)==4 and min(x['cpu_ms'] for x in group)>0
        assert median(x['us'] for x in group)==bench['median_us'][i]
    runs=[rejoin('mtls89p92videoPending'+s) for s in ('4','Entry1')]
    assert runs[0]['host92']['i420']==runs[1]['host92']['i420']
    for r in runs:
        assert read(ROOT/r['tag']/'closed89.json')['kind']=='retire'
        assert r['host92']['frames']==r['identical_au_and_surfaces']==42
    return dict(component=bench,stream=runs)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('checks required')
    print(json.dumps(report(),indent=2,allow_nan=False))

"""Cross-check all PC52 settings screens in unclaimed standby before and after the trial."""
import json

from PIL import Image, ImageChops
from check92_status import ROOT,verify


def compare():
    if not __debug__:
        raise ValueError('checks required')
    records=[]
    for n in (1,2):
        rows=(ROOT/f'statusStudy{n}.out').read_text().splitlines()
        assert not (ROOT/f'statusStudy{n}.err').stat().st_size
        assert rows[-1]=='user power off volatile'
        rear=[x for x in rows if x.startswith('rear94 ')]
        assert len(rear)==n-1
        if rear:
            assert rear[0].split()[:2]==['rear94','115646'] and float(rear[0].split()[2])>0
        assert not any(x.startswith(('phone92','A2DP91')) for x in rows)
        samples=[list(map(float,x.split()[1:])) for x in rows if x.startswith('live90 ')]
        assert samples and all(x[10:14]==[0,0,0,0] and x[-1]==0 for x in samples)
        records.append(verify(ROOT/f'status{n}'))
    changes=[]
    for a,b in zip(*(d['visits'] for d in records),strict=True):
        tag=a['tag']
        assert tag==b['tag'] and a['touch_delta']==b['touch_delta'] and a['body']==b['body']
        with Image.open(ROOT/'status1'/(tag+'.png')) as ref, Image.open(ROOT/'status2'/(tag+'.png')) as alt:
            diff=ImageChops.difference(ref,alt)
            box=diff.getbbox()
            pixels=sum(p!=(0,0,0) for p in diff.getdata())
        assert (not pixels)==(a['frame']==b['frame'])
        assert box is None or box[3]<=80
        changes.append(dict(tag=tag,body=b['body'],touch=b['touch_delta'],pixels=pixels,box=box))
    return dict(source='independent PC52 standby',real_phone=False,guide_audio_test=False,
                ready_s=[r['ready_s'] for r in records],rear_placement_s=float(rear[0].split()[2]),
                observations=changes)


if __name__=='__main__':
    print(json.dumps(compare(),indent=2,allow_nan=False))

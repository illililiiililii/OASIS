"""Compare the seven complete PC50 frames and the timing of each visible control."""
import json
import sys
from PIL import ImageChops
from check92_panel_report import audit, read_image, ROOT, STEPS


def report(number):
    base,trial=audit('2'),audit(number)
    proof=json.loads((ROOT/('panel'+number)/'compact92.json').read_bytes())
    assert proof['source']==trial['source'] and int(number)>2
    assert proof['groups']==1 and proof['imports']==53 and proof['swaps']>=proof['ready']>=0
    assert 22 in proof['ordinals']
    result=panels(base,trial)
    return dict(first=result['first'],compact=result['second'],proof=proof,changes=result['changes'])


def panels(base,trial):
    numbers=[str(r['panel']) for r in (base,trial)]
    changes=[]
    for i,name in enumerate(STEPS):
        images=[read_image(ROOT/('panel'+n)/f'{i}-{name}.png') for n in numbers]
        diff=ImageChops.difference(*images)
        raw=diff.tobytes()
        changed=sum(any(raw[i:i+3]) for i in range(0,len(raw),3))
        assert (changed==0)==(base['runs'][i]['sha256']==trial['runs'][i]['sha256'])
        rect=diff.getbbox()
        changes.append(dict(step=i,name=name,changed=changed,bounds=rect))
    def timings(data):
        rows=data['runs']
        return dict(source=data['source'],number=data['panel'],boot=data['boot'],start_to_ready=data['ready_s'],
            input_to_change_ms=[r['first'][0] for r in rows[1:]],
            input_to_target_ms=[r['target'][0] for r in rows[1:]],
            guest_ticks_32768=[r['target'][1] for r in rows[1:]],
            controls_cpu_s=round(sum(r['cpu_s'] for r in rows[1:]),4))
    return dict(first=timings(base),second=timings(trial),changes=changes)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('checks required')
    print(json.dumps(report(*sys.argv[1:]),indent=2,allow_nan=False))

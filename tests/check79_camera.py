"""Fault-inject a local key79a replay. No CE modification or capture."""
from copy import deepcopy
from pathlib import Path
from sys import argv
import json
from PIL import Image
from oasis79_order import order, read, drain


def verify(folder):
    records = read(folder)
    result = order(*records)
    if result['composition'].get('incomplete') is not True or result['composition']['masked_edges']!=128:
        raise ValueError('expected interrupted key79a, not a clean shutdown')
    compare_idle(folder, ('before15','before21','lcd'))
    for i in range(6):
        a,b,c = deepcopy(records)
        if i==0: del b[-1]
        if i==1: del b[-5]
        if i==2: b[8]['pa']+=829440
        if i==3: del a[-2]
        if i==4: c[1]['expected']+=1
        if i==5: c[-1]['isp']['frames']+=1
        try:
            order(a,b,c)
        except ValueError:
            continue
        raise AssertionError('mutation accepted: %d'%i)
    print('6 corruptions rejected; 3 idle pages match; acquisition NOT PASSED')


def compare_idle(folder, names):
    idle = Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis78/idle.png'
    for name in names:
        with Image.open(folder/(name+'.png')) as pic, Image.open(idle) as ref:
            if pic.size!=ref.size or pic.convert('RGB').tobytes()!=ref.convert('RGB').tobytes():
                raise ValueError('idle settings not restored: '+name)


def verify19(folder):
    ddi,rows=([json.loads(s) for s in (folder/(name+'.jsonl')).read_text().splitlines()]
              for name in ('ddi76','camera78'))
    result=drain(ddi,rows)
    if (rows[-1]['event']!='end' or result['stores']!=553 or result['late']!=7 or
            result['composition']['masked_edges']!=16 or
            result['composition']['first_eight']!='missing acquisition evidence'):
        raise ValueError('unexpected src79a record')
    compare_idle(folder, ('before15','before21','before22','lcd'))
    for i in range(5):
        b,c=deepcopy((ddi,rows))
        if i==0: c[-1]['isp']['active']=True
        if i==1: c[-1]['isp']['irq']-=1
        if i==2: c[-2]['isp']['irq']+=1
        if i==3: b[0]['invalid']=True
        if i==4: c[-1]['ticks']=b[-1]['tick']-1
        try:
            drain(b,c)
        except ValueError:
            continue
        raise AssertionError('invalid stop accepted: %d'%i)
    print('5 corruptions rejected; 4 idle pages match; acquisition NOT PASSED')


def verify20(folder):
    records=read(folder)
    result=order(*records)
    if (result['copy']['base_va']!='0xd65b0000' or result['stores']!=183 or
            result['late']!=3 or result['composition']['first_seq']!=6 or
            result['composition']['first_eight']['numbers']!=[5,6]):
        raise ValueError('unexpected copy79b record')
    compare_idle(folder, ('before15','before21','before22','lcd'))
    for i in range(8):
        a,b,c=deepcopy(records)
        tap=next(r for r in a if r['kind']=='source')
        if i==0: tap['match']=False
        if i==1: tap['dest']+=8
        if i==2: tap['va']=hex(int(tap['va'],16)+4096)
        if i==3: tap['pa']+=8
        if i==4: a.remove(tap)
        if i==5: del c[-4:-2]
        if i==6: del c[-1]
        if i==7: del c[-3]
        try:
            order(a,b,c)
        except ValueError:
            continue
        raise AssertionError('altered source accepted: %d'%i)
    print('8 corruptions rejected; 4 idle pages match; LCD visible from frame 6')


if __name__=='__main__':
    verify(Path(argv[1]))
    if len(argv)>2:
        verify19(Path(argv[2]))
    if len(argv)>3:
        verify20(Path(argv[3]))

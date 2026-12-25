"""Fault-inject a local key79a replay. No CE modification or capture."""
from copy import deepcopy
from pathlib import Path
from sys import argv
from PIL import Image
from oasis79_order import order, read


def verify(folder):
    records = read(folder)
    result = order(*records)
    if result['composition'].get('incomplete') is not True or result['composition']['masked_edges']!=128:
        raise ValueError('expected interrupted key79a, not a clean shutdown')
    idle = Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis78/idle.png'
    for name in ('before15','before21','lcd'):
        with Image.open(folder/(name+'.png')) as pic, Image.open(idle) as ref:
            if pic.size!=ref.size or pic.convert('RGB').tobytes()!=ref.convert('RGB').tobytes():
                raise ValueError('idle settings not restored: '+name)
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


if __name__=='__main__':
    verify(Path(argv[1]))

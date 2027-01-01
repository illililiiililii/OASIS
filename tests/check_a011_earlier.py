"""Unmodified stock and R13 menu images, fixed 20M reverse. Never relabel as ignition or 26M."""
from hashlib import sha256
import json
import sys

from check89_sync import EARLY13
from check96_matched import audit,steps,ROOT
from check_a011_camera import milestones
from check_a011_rear_set import return_pixels
from check_a011_wait import DOC

STOCK='EarlierR13Stock20'


def check(row,key):
    profile=EARLY13[key][0]
    if (not __debug__ or row['key']!=key or row['physical'] is not False or
            row['profile']!=profile or row['files']!=(125 if profile in ('a011r13-enhanced','a011r14-enhanced') else 119) or
            [(name,at) for name,at,_ in row['inputs']]!=steps(key) or
            any(not 0<=tick-at<100000 for _,at,tick in row['inputs'])):
        raise ValueError('wrong early contact or image')


def measure(key):
    if key not in EARLY13:raise ValueError('fixed 20M recordings only')
    row=audit(key)
    check(row,key)
    events=milestones(row)
    assert events['first8']==row['first8'] and events['black_dma']==row['black_dma']
    folder=ROOT/('rear96'+key)/('compare89sync'+key)
    raw=(folder/'rear86.jsonl').read_bytes()
    assert sha256(raw).hexdigest()==row['trace']
    fields=[f for f in map(json.loads,raw.splitlines()) if f['event']=='camera75']
    assert len(fields)==row['pairs']*2>=16
    partial=[[r['seq'],r['edge']] for r in fields if r['keys'] not in (0,360777,384000)]
    empty=[[r['seq'],r['edge']] for r in fields if r['keys']==384000]
    delta=None
    if key!=STOCK:
        prior=json.loads((DOC/'a011-r13-earlier-stock.json').read_bytes())
        base=prior['observation']
        check(base,STOCK)
        assert prior['release'] is False and prior['events']==milestones(base)
        assert return_pixels(base)==prior['return_pixels']
        if base['full'] and row['full']:
            assert base['record674']['sha256']==row['record674']['sha256']
            if row['map_ready']==base['map_ready'] and row['full']['during'] and base['full']['during']:
                delta=row['full']['tick']-base['full']['tick']
    return dict(physical=False,release=False,ignition=False,observation=row,events=events,
                partial=partial,uncovered=empty,return_pixels=return_pixels(row),
                delta_full_same_ready=delta)


def copy_window(key):
    """Reuse the recorded verdict and inspect only the last primary copy."""
    from array import array
    from check96_copy_window import stock85,window
    if not __debug__ or key not in EARLY13:raise ValueError('verified 20M input required')
    rev='R14' if key.startswith('EarlierR14') else 'R13'
    name=dict(zip(('Earlier'+rev+n+'20' for n in ('Stock','Enhanced','Undo')),
                  ('stock','enhanced','undo'),strict=True))[key]
    report=(DOC/('a011-'+rev.lower()+'-earlier-'+name+'.json')).read_bytes()
    observation=json.loads(report)
    row=observation['observation']
    check(row,key)
    assert observation['events']==milestones(row) and observation['release'] is False
    folder=ROOT/('rear96'+key)/('compare89sync'+key)
    assert folder.resolve(strict=True)==folder
    raw=(folder/'rear86.jsonl').read_bytes()
    assert sha256(raw).hexdigest()==row['trace']
    assert sha256((folder/'input89.json').read_bytes()).hexdigest()==row['context']
    rows=list(map(json.loads,raw.splitlines()))
    assert rows[0]['ticks']==row['inputs'][2][2]
    pixels=stock85()
    positions=[i for i,v in enumerate(array('H',pixels)) if v==0xf818]
    assert len(positions)==360777
    detail=window(folder,row,pixels,positions,rows,rows[0]['ticks'])
    assert detail['verdict']==row['first8']
    assert observation['partial']==[[r['seq'],r['edge']] for r in rows
                                    if r['event']=='camera75' and 0<r['keys']<360777]
    return dict(key=key,report=sha256(report).hexdigest(),release=False,physical=False,copy=detail)


if __name__=='__main__':
    if sys.argv[1:2]==['--copy']:result=[copy_window(key) for key in sys.argv[2:]]
    else:result=measure(*sys.argv[1:])
    print(json.dumps(result,indent=2,allow_nan=False))

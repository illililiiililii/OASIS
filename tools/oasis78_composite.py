"""Compare CE primary, raw camera and composed LCD, retaining the eight-pair verdict."""
from hashlib import sha256
import json
from pathlib import Path
from oasis75_camera import acquisition

BLACK = sha256(bytes(800*480*3)).hexdigest()


def classify(row):
    if row['video_number']!=row['expected'] or row['video']==BLACK:
        raise ValueError('camera source unverified')
    if row['alpha']!=[255,255] or row['key'] is None or row['keys'] is None:
        raise ValueError('unverified composition')
    if row['number'] is None:
        if row['keys']==0 and row['base']==row['rgb']==BLACK:
            return 'masked'
        if (0<row['keys']<800*480 and row['base']!=BLACK and
                row['rgb'] not in (row['base'],BLACK)):
            return 'unverified transition'
        raise ValueError('unknown LCD')
    if (row['number']!=row['expected'] or not 0<row['keys']<=800*480 or
            row['base']==row['rgb'] or row['rgb']==BLACK):
        raise ValueError('unverified numbered LCD')
    return 'visible'


def explain(rows):
    if [r['event'] for r in rows if r['event']!='camera75']!=['capture74','clear','end']:
        raise ValueError('session boundary')
    clear,end=rows[-2:]
    if (clear['event']!='clear' or end['event']!='end' or clear['numbers']<2 or
            end['isp']['active'] or end['isp']['on'] or end['isp']['rejected'] or
            end['isp']['frames']!=end['isp']['irq'] or end['isp']['frames']<clear['isp']['frames']):
        raise ValueError('release not shown')
    result=dict(after_clear=end['isp']['frames']-clear['isp']['frames'],
                observed_numbers=clear['numbers'],first_eight='unverified')
    for label,trace in [('first_eight',[r for r in rows if r.get('seq',0)<=8]),('extended',rows)]:
        try:
            result[label]=acquisition(trace)[0]
        except ValueError as exc:
            if str(exc) not in ('missing acquisition evidence','unverified LCD'):
                raise
            if trace[-3].get('edge')!='w1c' or trace[-3]['seq']<8:
                raise ValueError('truncated observation') from exc
            result[label]=str(exc)
    edges=rows[1:-2]
    from oasis74_camera import capturing
    if not edges or len(edges)%2:
        raise ValueError('missing pair')
    if clear['isp']['frames']<len(edges)//2 or not edges[-1]['ticks']<=clear['ticks']<=end['ticks']:
        raise ValueError('invalid release boundary')
    for i,r in enumerate(edges):
        state=r['isp']
        if (r['seq']!=i//2+1 or r['edge']!=('dma','w1c')[i%2] or
                r['asserted']!=(i%2==0) or r['status']!=(256,0)[i%2] or
                state['frames']!=i//2+1 or state['irq']!=(i+1)//2 or state['rejected'] or
                r['dma']!=edges[0]['dma'] or r['primary']!=edges[0]['primary'] or
                r['key']!=edges[0]['key'] or r['tick75']!=r['ticks'] or
                r['epoch']!=rows[0]['epoch'] or
                not capturing(int(r['dma']['address'],16),state,r['planes']) or
                i and r['ticks']<edges[i-1]['ticks'] or
                i%2 and r['expected']!=edges[i-1]['expected']):
            raise ValueError('inconsistent observation')
    kinds=[classify(r) for r in edges]
    first=kinds.index('visible') if 'visible' in kinds else len(edges)
    result.update(masked_edges=kinds.count('masked'),observed_edges=len(edges),
                  unverified_edges=kinds.count('unverified transition'))
    if first<len(edges):
        r=edges[first]
        result.update(first_seq=r['seq'],first_number=r['number'],first_edge=r['edge'],first_keys=r['keys'],
                      elapsed_ticks=r['ticks']-edges[0]['ticks'])
    return result


if __name__=='__main__':
    import sys
    data=Path(sys.argv[1]).read_text(encoding='ascii')
    report=explain(json.loads(data) if data.startswith('[') else [json.loads(s) for s in data.splitlines()])
    print(json.dumps(report))
    sys.exit(0 if all(isinstance(report[k],dict) for k in ('first_eight','extended')) else 2)

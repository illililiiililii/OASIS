"""Match the observer's phase boundaries with the separate full CE A/V proof."""
from hashlib import sha256
import json
import sys

from check92_tail import examine
from check92_report import ROOT,read
from check92_uy import reference


def compare(name):
    if not __debug__ or not name.isascii() or not name.isalnum() or not name.startswith(
            ('DrainPairRowsIrq','DrainPairRowsPins')):
        raise ValueError('instrumented virtual guest required')
    tag='mtls89p92videoPending'+name
    directory=ROOT/tag
    raw=(directory/'irq92.json').read_bytes()
    phases=json.loads(raw)
    assert set(phases)=={'setup','video'}
    for data in phases.values():
        span=data['wall_ns']
        assert 0<data['source_ns']<=data['irq_wall_ns']<=span
        assert 0<data['empty']<data['source_calls']<=data['irq_calls']
        assert 0<=data['active']<=data['irq_calls']-data['source_calls']
        assert 0<data['routed_sample_count']==(data['source_calls']+250)//251
        assert max(data['routed_counts'].values())<=data['routed_sample_count']
        assert data['ticks']>0 and data['units']>0
        data.update(rate=round(data['ticks']*1e9/(32768*span),5),
                    irq_pct=round(data['irq_wall_ns']*100/span,3),
                    sources_pct=round(data['source_ns']*100/span,3),
                    us_per_source_scan=round(data['source_ns']/(1000*data['source_calls']),3))
    if name.startswith('DrainPairRowsPins'):
        from check92_pins import EXT
        assert read(directory/'pin92.json')=={'extension':EXT}
    else:
        assert not (directory/'pin92.json').exists()
    d=read(directory/'closed89.json')
    assert sum(p['ticks'] for p in phases.values())==d['end']
    proof=examine(name,reference())
    return dict(irq_sha256=sha256(raw).hexdigest(),phases=phases,proof=proof)


if __name__=='__main__':
    print(json.dumps(compare(*sys.argv[1:]),indent=2,allow_nan=False))

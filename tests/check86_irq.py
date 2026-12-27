"""Summarize a PC .061 release with raw ISP status. Does not certify first display."""
from pathlib import Path
import json
from oasis79_order import drain, capture_timing
from oasis76_lifetime import require


def release(ddi,rows,*,timing_only=False):
    require(rows[-1]['event']=='end' and rows[-1].get('returned') is True,'no completed return')
    checked=capture_timing(ddi,rows) if timing_only else drain(ddi,rows)
    stores=[r for r in ddi if r['op']=='store']
    irqs=[r for r in ddi if r['op']=='irq-clear']
    frees=[r for r in ddi if r['op']=='release']
    require(len(frees)==3 and len({r['node'] for r in frees})==3,'three distinct releases required')
    require(all('status' in r and 'enable' in r for r in stores+irqs),'raw trace required')
    require(checked['last']<=irqs[-1]['tick']<=checked['stop'],'unconfirmed final interrupt')
    return dict(checked,last_irq=irqs[-1]['tick'],release_ticks=[r['tick'] for r in frees],
                first_store=stores[0]['pa'],status_at_exit=rows[-1]['status'],
                max_dma_to_w1c=max(i['tick']-s['tick'] for s,i in zip(stores,irqs,strict=True)),
                unit='CE virtual tick',scope='ISP capture only, not DSP retirement, scanout or physical DMA')


if __name__=='__main__':
    import sys
    print(json.dumps(release(*[[json.loads(line) for line in
        (Path(sys.argv[1])/f).read_bytes().splitlines()] for f in ('ddi76.jsonl','rear86.jsonl')]),indent=2))

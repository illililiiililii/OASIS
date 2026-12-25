"""Join a single PC capture with first output writes. Never replaces acquisition()."""
import json
from pathlib import Path
from oasis76_lifetime import BASE, LIMIT, CAM, SIZE, Capture, require
from oasis78_composite import classify, explain


def drain(ddi, rows):
    # The host may have stopped after the last PCR observation and before
    # the final settings step. Never invent an end event or pass acquisition.
    complete = rows[-1]['event']=='end'
    clear_row = rows[-2] if complete else rows[-1]
    require(rows[0]['event']=='capture74' and clear_row['event']=='clear', 'boundaries')
    fields = rows[1:-2] if complete else rows[1:-1]
    require(len(fields)>=16 and len(fields)%2==0, 'incomplete pair')
    states = [classify(r) for r in fields]
    summary = explain(rows) if complete else dict(
        incomplete=True, first_eight='NOT PASSED', masked_edges=states.count('masked'),
        observed_edges=len(fields), observed_numbers=clear_row['numbers'])
    bus, live = Capture(), {}
    first = last = clear = release = None
    prev = rows[0]['ticks']
    base_offsets = {}
    edges = []
    for item in ddi:
        op, tick = item['op'], item['tick']
        require(not item.get("invalid") and tick>=prev, 'nonmonotone DDI')
        prev = tick
        if op=='alloc':
            a, node = item['pa'], item['node']
            require(node not in live and item['shape']==CAM and item['length']==SIZE
                    and BASE+3200*480<=a<=LIMIT-SIZE and item['used']==1
                    and all(a>=y or a+SIZE<=x for x,y,s in live.values()), 'bad allocation')
            live[node] = a,a+SIZE,CAM
            base_offsets[node] = item['offset']
        elif op=='release':
            a,b,_ = live.pop(item['node'])
            require(item['length']==b-a and item['used']==1 and
                    item['offset']==base_offsets.pop(item['node']), 'release extent')
            bus.release(a)
            release = release or tick
        elif op in ('ba0','slots'):
            require(len(live)==3 and item['pa']==BASE+3200*480 and
                    {v[0] for v in live.values()}=={item['pa']+i*SIZE for i in range(3)},
                    'unexpected base')
        else:
            require(op in ('address','pcr','store','irq-clear'), 'unknown DDI event')
            if op=='pcr' and bus.on and not item['on']:
                require(bus.n==bus.irq, 'incomplete at stop')
                clear = tick
            bus.bus(item,live)
            if op in ('store','irq-clear'):
                edges.append(item)
            if op=='store':
                require(item['pa']==BASE+3200*480, 'retargeted')
                first = first or tick
                last = tick
    require(not live and not bus.on and bus.n==bus.irq>0, 'drain')
    require(len(edges)>=len(fields), 'missing edge')
    for i,r in enumerate(fields):
        e = edges[i]
        require(r['event']=='camera75' and r['seq']==e['frames']==i//2+1 and
                r['edge']==('dma','w1c')[i%2] and r['ticks']==e['tick'] and
                r['status']==(256,0)[i%2] and r['isp']['address']==e['pa'] and
                r['expected']==fields[i//2*2]['expected'], 'edge mismatch')
    boundary=clear_row['ticks']
    require(clear_row['isp']['frames']==
            sum(e['op']=='store' and e['tick']<=boundary for e in edges)
            and clear_row['isp']['irq']==
            sum(e['op']=='irq-clear' and e['tick']<=boundary for e in edges), 'tail boundary')
    require(first and last and release and clear and
            first < boundary < last <= clear <= release, 'unexpected DMA order')
    if complete:
        state=rows[-1]['isp']
        require(rows[-1]['ticks']>=prev and not state['on'] and not state['active'] and
                state['frames']==state['irq']==bus.n and not state['rejected'], 'incomplete end')
    return dict(composition=summary, first=first, last=last,
                late=bus.n-clear_row['isp']['frames'], stores=bus.n, irq=bus.irq,
                stop=clear, first_release=release)


def order(gfx, ddi, rows):
    result=drain(ddi,rows)
    clear_row=rows[-2] if rows[-1]['event']=='end' else rows[-1]
    require(gfx[0]['kind']=='arm' and gfx[-1]['kind']=='off', 'incomplete taps')
    def pick(key):
        sample = [r for r in gfx if r['kind']=='write' and r['key']==key and r['zero']!=key]
        require([r['row'] for r in sample]==[4,92,240,409], 'unknown write pattern')
        return sample
    zero, key = pick(False), pick(True)
    require(gfx[0]['tick']<=rows[0]['ticks'] and clear_row['ticks']==gfx[-1]['tick']
            and clear_row['isp']['frames']==gfx[-1]['frame'], 'tap boundary')
    require(zero[-1]['tick'] < result['first'] < key[0]['tick'] <= key[-1]['tick'] <
            gfx[-1]['tick'], 'unexpected order')
    return dict(result, zero=zero, key=key)


def read(folder):
    return [[json.loads(s) for s in (folder/(name+'.jsonl')).read_text().splitlines()]
            for name in ('gfx79','ddi76','camera78')]


if __name__=='__main__':
    import sys
    result = order(*read(Path(sys.argv[1])))
    print(json.dumps(result,indent=2))
    if result['composition'].get('incomplete'):
        sys.exit(2)

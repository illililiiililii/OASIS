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
    require(fields and len(fields)%2==0, 'incomplete pair')
    # FirstField stops only on W1C when the second distinct LCD number
    # has arrived. Never use a short trace to waive acquisition or end.
    if len(fields)<16:
        visible={r['number'] for r in fields[:-2] if r['number'] is not None}
        require(complete and len(visible)==1 and fields[-1]['number'] not in visible
                and fields[-1]['number'] is not None and
                fields[-2]['number']==fields[-1]['number'], 'incomplete pair')
    states = [classify(r) for r in fields]
    # Preserve a failed media79a acquisition while separately checking
    # allocation, stores, IRQ and retirement. Never synthesize missing pairs.
    summary = dict(incomplete=True, first_eight='NOT PASSED',
                   masked_edges=states.count('masked'), observed_edges=len(fields),
                   observed_numbers=clear_row['numbers'])
    if complete:
        try:
            summary = explain(rows)
        except ValueError as exc:
            if (str(exc)!='truncated observation' or len(fields)>=16
                    or 'unverified transition' not in states):
                raise
            summary.update(first_eight=str(exc),unverified_edges=states.count('unverified transition'))
    return dict(composition=summary,**_trace_bus(ddi,rows,fields,clear_row,complete))


def capture_timing(ddi,rows):
    """Timing alone, even where the independent LCD acquisition verdict failed."""
    require(len(rows)>=19 and rows[0]['event']=='capture74' and rows[-2]['event']=='clear'
            and rows[-1]['event']=='end' and len(rows[1:-2])%2==0,'incomplete trace')
    return _trace_bus(ddi,rows,rows[1:-2],rows[-2],True)


def _trace_bus(ddi,rows,fields,clear_row,complete):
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
        if bus.raw:
            require(rows[-1].get('status')==0, 'uncleared status at exit')
        require(rows[-1]['ticks']>=prev and not state['on'] and not state['active'] and
                state['frames']==state['irq']==bus.n and not state['rejected'], 'incomplete end')
    return dict(first=first, last=last,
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
    if any(r['kind']=='source' for r in gfx):
        result['copy']=copy_source(gfx,key,rows)
    return dict(result, zero=zero, key=key)


def copy_source(gfx,key,rows):
    # A previous full-screen refresh may copy a different surface before
    # the black fill. Only the immediately preceding store names its source.
    taps=[]
    for i,r in enumerate(gfx):
        if r['kind']!='source':
            continue
        writer=gfx[i-1]
        require(i and writer['kind']=='write' and writer['pc']=='0xc08ea168'
                and all(writer[k]==r[k] for k in ('row','tick','frame','lr'))
                and r['match'] is True, 'unpaired copy')
        if writer['key']:
            taps.append(r)
    require(len(taps)==4, 'missing copy')
    origin=None
    for writer,r in zip(key,taps):
        y=r['row']
        require(all(writer[k]==r[k] for k in ('row','tick','frame','lr')) and
                writer['pc']=='0xc08ea168' and r['lr']=='0xc08ea13c' and
                writer['size']==8 and r['match'] is True and r['pa'] is not None
                and 0x80000000<=r['pa']<=BASE-8 and r['pa']%8==0 and
                0<=r['offset']<=56 and r['offset']%8==0 and
                r['dest']+r['offset']==BASE+3200*y+160,'copy mismatch')
        addr=int(r['va'],16)+r['offset']
        if origin is None:
            origin=addr-1600*y-160
        require(addr==origin+1600*y+160 and (addr^r['pa'])&4095==0,'copy pitch')
    visible=next((r for r in rows if r['event']=='camera75' and r['number'] is not None),None)
    if visible:
        require(taps[-1]['tick']<visible['ticks'] and taps[-1]['frame']<visible['seq'],
                'copy and visible edge overlap')
    return dict(base_va=hex(origin),sample_pa=[hex(r['pa']) for r in taps],
                first=taps[0]['tick'],last=taps[-1]['tick'],
                before_frame=taps[-1]['frame']+1)


def read(folder):
    return [[json.loads(s) for s in (folder/(name+'.jsonl')).read_text().splitlines()]
            for name in ('gfx79','ddi76','camera78')]


if __name__=='__main__':
    import sys
    result = order(*read(Path(sys.argv[1])))
    print(json.dumps(result,indent=2))
    verdict = result['composition']
    if verdict.get('incomplete') or not all(isinstance(verdict[k],dict)
                                            for k in ('first_eight','extended')):
        sys.exit(2)

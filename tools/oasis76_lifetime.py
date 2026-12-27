"""PC evidence only. Cross-check guest DDI epochs against independent ISP and LCD traces."""
import json
from pathlib import Path

from oasis75_camera import acquisition

BASE, LIMIT = 0x84000000, 0x84800000
AA = [11, 2, 800, 480, 800, 480]
CAM = [11, 2, 720, 576, 720, 576]
SIZE = 1440 * 576


def require(ok, message):
    if not ok:
        raise ValueError(message)


class Capture:
    """Check the ISP programming and the trace *after* reverse deassertion too."""
    def __init__(self):
        self.n = self.irq = self.addr = self.on = 0
        self.raw = None

    def bus(self, item, live):
        addr, op = item['pa'], item['op']
        observed = 'status' in item
        if self.raw is None:
            self.raw = observed
        require(self.raw==observed==('enable' in item), 'partial IRQ observation')
        if observed:
            # Raw W1C status after the edge. A matching frame counter alone
            # cannot prove the interrupt was enabled or cleared.
            status,enable=item['status'],item['enable']
            require(all(type(x) is int and 0<=x<=0xffffffff for x in (status,enable)),
                    'invalid IRQ register')
            if item['on'] or op in ('store','irq-clear'):
                require(enable & 0x100,'masked frame interrupt')
            require(status==(0x100 if op=='store' else 0), 'unexpected ISP status')
        if op == 'address':
            require(not self.on and self.irq==self.n, 'retarget during capture')
            self.addr = addr
        if op == 'pcr' and not self.on and not item['on'] and not addr:
            # ResetBank clears the address between sessions. This cannot arm a DMA.
            require(self.irq==self.n, 'reset before completion')
            self.addr = 0
        if op == 'pcr':
            self.on = item['on']
        require(self.addr == addr and self.on == item['on'], 'missed programming')
        if self.on or op in ('store', 'irq-clear'):
            require((addr,addr+SIZE,CAM) in live.values(), 'unleased camera DMA')
        if op == 'store':
            require(self.on and self.n == self.irq, 'overwrite before IRQ')
            dma = item['dma']
            require((int(dma['address'],16),dma['pitch'],dma['height'],dma['field_lines'],
                     dma['field_offset']) == (addr,1440,576,288,'0x249'), 'store geometry')
            self.n += 1
        if op == 'irq-clear':
            require(self.irq+1 == self.n, 'spurious completion')
            self.irq += 1
        require((self.n,self.irq)==(item['frames'],item['irq']), 'ISP counters')

    def release(self, addr):
        if addr == self.addr:
            require(not self.on and self.irq == self.n, 'early return')


def audit(entries, events):
    images = acquisition(events)
    live, output = {}, []
    base_va = last = None
    bus = Capture()
    it = iter(entries)
    entry = next(it, None)
    for event in events:
        kind = event['event']
        tick = event.get('tick75', event['ticks'])
        while entry and entry['tick'] <= tick:
            item, entry = entry, next(it, None)
            require(not item.get('invalid') and (last is None or item['tick'] >= last), 'DDI order')
            last = item['tick']
            op = item['op']
            if op in ('address','pcr','store','irq-clear'):
                if op == 'pcr' and not item['on'] and bus.on:
                    require(bus.n==bus.irq, 'unfinished DMA before capture stop')
                bus.bus(item,live)
                if op=='store':
                    require(output and hex(item['pa'])==output[-1]['base'], 'unobserved slot')
                    output[-1]['count'] += 1
                    if 'clear' in output[-1]:
                        output[-1]['tail'] += 1
            elif op == 'alloc':
                node, pa, n = item['node'], item['pa'], item['length']
                shape = item['shape']
                require(shape in (AA, CAM, [6, 2, 1600, 480, 1600, 480]), 'unknown geometry')
                require(n == shape[1]*shape[2]*shape[3] and BASE <= pa < pa+n <= LIMIT, 'extent')
                if base_va is None:
                    require(pa == BASE, 'missing primary')
                    base_va = item['offset']
                require(item['offset']-base_va == pa-BASE and item['used']==1, 'alias or padding')
                require(node not in live and all(pa+n <= a or b <= pa for a,b,_ in live.values()),
                        'overlapping allocations')
                live[node] = pa, pa+n, shape
            elif op == 'release':
                require(item['node'] in live and item['used']==1, 'unpaired release')
                a,b,_ = live.pop(item['node'])
                bus.release(a)
                require(item['length'] == b-a and item['offset']-base_va == a-BASE, 'release mismatch')
            else:
                require(op in ('ba0','slots') and (item['pitch'],item['height']) == (1440,576),
                        'camera geometry')
                addresses = {a for a,b,s in live.values() if s==CAM}
                require(item['pa'] in addresses and not any(s==AA for a,b,s in live.values()),
                        'BA0 not exclusively camera')
                if op == 'slots':
                    slots = [item['pa']+i*SIZE for i in range(4)]
                    require(slots == item['slots'] and set(slots[:3]) == addresses, 'camera layout')
                    output.append(dict(base=hex(item['pa']), unowned=hex(slots[3]), samples=0, count=0, tail=0))
        if kind in ('capture74','camera75') and event['isp']['active']:
            isp = event['isp']
            addr = isp['address']
            require(output and isp['pitch']==1440 and isp['rejected']==0 and
                    (addr,addr+SIZE,CAM) in live.values(), 'ISP outside current camera surface')
            require(not any(s==AA for a,b,s in live.values()), 'live AA while camera active')
            require(hex(addr)==output[-1]['base'], 'unexpected camera rotation')
            require(0 <= isp['frames']-isp['irq'] <= 1, 'IRQ backlog')
            require(isp['frames'] <= bus.n, 'missing DMA record')
            output[-1]['samples'] += 1
            if kind == 'camera75':
                require(event['video_number']==event['expected'] and event['video']==event['rgb']
                        and event['keys']==800*480, 'first LCD differs from camera')
            if event.get('edge')=='clear':
                # Deassertion is a request, not a return. Require the in-flight
                # completion before any next store or release in the ordered bus log.
                require(isp['frames']==bus.n and isp['irq']<=bus.irq, 'unmatched request')
                output[-1]['pending_at_clear'] = isp['frames']-isp['irq']
                output[-1]['clear'] = isp['frames']
    require(entry is None and len(live)==1 and next(iter(live.values()))[0]==BASE, 'DDI not balanced')
    require(len(images)==len(output) and all(x.get('count',0)>0 for x in output), 'missing epoch')
    require(not bus.on and bus.n == bus.irq and all('clear' in x for x in output), 'incomplete ISP stop')
    end = events[-1]
    require(end['event']=='end' and end['released'] and end['reason']=='authenticated local exit'
            and end['irq26']==end['received']==end['acknowledged'] and end['retired']==end['pictures'],
            'incomplete shutdown')
    return output


if __name__ == '__main__':
    import sys
    def read(name):
        return [json.loads(x) for x in (Path(sys.argv[1])/name).read_bytes().splitlines()]
    print(audit(read('ddi76.jsonl'),read('events.jsonl')))

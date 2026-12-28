"""Prefix growth microbenchmark on a fixed local, synthetic CE UART recording."""
from hashlib import sha256
from statistics import median
from time import perf_counter_ns
import json
from check89_camera import ROOT,DOC
from oasis89_preview import Preview,TailPreview


def benchmark():
    if not __debug__:raise ValueError('assertions required')
    path=ROOT/'compare89syncPublishFast'/'uart.bin'
    assert path.resolve()==path
    uart=path.read_bytes()
    pin=sha256(uart).hexdigest()
    assert pin=='a0bab946d1efbee4a73b7b12f0bb299b1a113ba5917105c3290f776031af2a0c'
    n=256
    stops=[len(uart)*i//n for i in range(1,n+1)]
    def once(kind):
        p=kind()
        begin=perf_counter_ns()
        block=bytearray()
        values=[]
        for end in stops:
            block.extend(uart[len(block):end])
            values.append(p.observe(block))
        ns=perf_counter_ns()-begin
        assert p.stream==uart and p.uart_total==n and not p.uart_hits
        if kind is TailPreview:
            assert p.appends==n-1 and p.prefix_bytes==sum(stops[:-1])
        return values,ns
    control=once(Preview)[0]
    assert control==once(TailPreview)[0]
    series={k.__name__:[] for k in (Preview,TailPreview)}
    for i in range(6):
        for kind in ((Preview,TailPreview) if not i%2 else (TailPreview,Preview)):
            values,ns=once(kind)
            assert values==control
            series[kind.__name__].append(ns)
    return dict(physical=False,source=pin,size=len(uart),samples=n,step='floor(size*i/256)',
                compared=n*6,times_ns=series,median_ns={k:median(v) for k,v in series.items()})


if __name__=='__main__':
    path=DOC/'oasis89'/'tailpreview89.json'
    if path.exists():raise ValueError('preserve the prior benchmark')
    r=benchmark()
    with path.open('x') as f:json.dump(r,f,indent=2);f.write('\n')
    print(r['median_ns'])

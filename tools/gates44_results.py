"""Read a copied, complete OASIS 44 SW log. No device access."""
from hashlib import sha256
import json
from pathlib import Path
import sys

INPUT='2bb742952207486ba873f9b15bf781ef568e8d2835de84bb069664399c540b50'
# Ordered triplets, first GOP, from the fixed reference-checked 800x480 fixture.
PIXELS='0754e9ee0108dbc0aa891669db7ac013043c36546256633fd3a8b4a5e0101c53'


def parse(raw):
    if not __debug__:raise ValueError('validation requires assertions')
    lines=iter(raw.decode('ascii').splitlines())

    def read(prefix,token=''):
        row=next(lines)
        assert row.startswith(prefix+' ') and token in row and 'FAIL' not in row
        d={}
        for pair in row.split():
            if '=' not in pair:continue
            name,value=pair.split('=')
            assert name not in d
            d[name]=int(value) if value.isdecimal() and not (prefix=='FRAME' and name in ('i420','uyvy','rgb565')) else value
        return d

    assert next(lines)=='OASIS43 sw_decode_bench NEW'
    read('BEGIN sw_decode_bench')
    meta=read('SW44')
    assert meta['input']==INPUT and meta['display']=='not_opened'
    hz,n=meta['hz'],meta['gops']
    assert hz>0 and (n,meta['runs']) in [(1,4),(20,2),(150,2)]
    read('BEFORE_ALLOC')
    sessions=[]
    for run,codec in enumerate(('H264BSD','FFMPEG','FFMPEG','H264BSD')[:meta['runs']]):
        assert read(codec,' OPEN ')['run']==run
        pixels=[]
        for i in range(12):
            row=read('FRAME')
            assert row['i']==i
            pixels.append(row['i420']+' uyvy='+row['uyvy']+' rgb565='+row['rgb565'])
        assert sha256('|'.join(pixels).encode()).hexdigest()==PIXELS
        gops=[read('GOP',' CRC_OK ') for _ in range(n)]
        assert [x['frames'] for x in gops]==list(range(12,12*n+1,12))
        end=read(codec,' CLOSED ')
        assert end['run']==run and end['frames']==12*n and end['heap_before']==end['heap_after']
        for k in ('dec','uyvy','rgb'):
            seq=[x[k] for x in gops]
            assert seq==sorted(seq) and seq[-1]==end[k]>0
            ticks=end[k]+(0 if k=='dec' else end['dec'])
            assert end[('decode' if k=='dec' else k)+'_mfps']==12000*n*hz//ticks
        heap=[x['heap'] for x in gops]
        assert max(heap)<=end['heap_peak_sample']
        sessions.append(dict(codec=codec,summary=end,gop_heap_range=[min(heap),max(heap)],
                             gop_heap_delta=heap[-1]-heap[0],
                             ms_per_frame={k:round(end[k]*1000/(12*n*hz),3) for k in ('dec','uyvy','rgb')}))
    read('END OK')
    assert not list(lines)
    return dict(log_sha256=sha256(raw).hexdigest(),header=meta,sessions=sessions)


if __name__=='__main__':
    print(json.dumps(parse(Path(sys.argv[1]).read_bytes()),indent=2))

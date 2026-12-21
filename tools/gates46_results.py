"""Read a copied, complete OASIS 46 SW log. No device access."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from gates44_results import INPUT,PIXELS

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
    meta=read('SW46')
    assert meta['input']==INPUT and meta['display']=='not_opened'
    hz,n=meta['hz'],meta['gops']
    assert hz>0 and n in (1,20,150) and meta['runs']==2
    keys={5:('uy0','rgb0'),10:('uy1','rgb1'),15:('uy0','uy1','rgb0','rgb1')}[meta['mask']]
    def verify(row):
        assert {k for k in row if k in ('uy0','uy1','rgb0','rgb1')}==set(keys)
        return row
    read('BEFORE_ALLOC')
    ready=read('READY',' INIT ')
    assert ready['lut_bytes']==6144
    sessions=[]
    for run,codec in enumerate(('H264BSD','FFMPEG')):
        assert read(codec,' OPEN ')['run']==run
        pixels=[]
        first=[]
        for i in range(12):
            row=verify(read('FRAME',' CRC_OK'))
            first.append(row)
            assert row['i']==i
            pixels.append(row['i420']+' uyvy='+row['uyvy']+' rgb565='+row['rgb565'])
        assert sha256('|'.join(pixels).encode()).hexdigest()==PIXELS
        gops=[verify(read('GOP',' CRC_OK ')) for _ in range(n)]
        assert [x['frames'] for x in gops]==list(range(12,12*n+1,12))
        end=verify(read(codec,' CLOSED '))
        assert end['run']==run and end['frames']==12*n and end['heap_before']==end['heap_after']
        for k in ('dec',*keys):
            seq=[x[k] for x in gops]
            assert sum(x[k] for x in first)==seq[0]
            assert seq==sorted(seq) and seq[-1]==end[k]>0
            ticks=end[k]+(0 if k=='dec' else end['dec'])
            assert end[('decode' if k=='dec' else k)+'_mfps']==12000*n*hz//ticks
        heap=[x['heap'] for x in gops]
        assert max(heap)<=end['heap_peak_sample']<=end['arena_peak']<=8*1024*1024
        assert end['free_min']<=min(x['free'] for x in gops) and end['wall_ms']>0
        sessions.append(dict(codec=codec,summary=end,gop_heap_range=[min(heap),max(heap)],
                             gop_heap_delta=heap[-1]-heap[0],
                             ms_per_frame={k:round(end[k]*1000/(12*n*hz),3) for k in ('dec',*keys)}))
    read('END OK')
    assert not list(lines)
    return dict(log_sha256=sha256(raw).hexdigest(),header=meta,init_ticks=ready["init_ticks"],sessions=sessions)


if __name__=='__main__':
    print(json.dumps(parse(Path(sys.argv[1]).read_bytes()),indent=2))

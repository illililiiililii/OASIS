"""Summarize COPIES of Gate 43 logs on a PC. No input is an authorization."""
import json
from pathlib import Path
import re
import sys
from hashlib import sha256


def fields(line):
    return {key:int(value) for key,value in re.findall(r'(\w+)=(\d+)(?: |$)',line)}


def bench(lines):
    spec,=[line for line in lines if line.startswith('SW43 input=')]
    assert spec.split()[1]=='input=2bb742952207486ba873f9b15bf781ef568e8d2835de84bb069664399c540b50'
    hz,n=[fields(spec)[k] for k in ('hz','pairs')]
    assert hz>0 and n in (2,150)
    frames=[line for line in lines if line.startswith('FRAME ')]
    assert len(frames)==24 and [fields(line)['i'] for line in frames]==list(range(12))*2
    assert [r.split(' yuv=')[1] for r in frames[:12]]==[r.split(' yuv=')[1] for r in frames[12:]]
    names=('H264BSD','FFMPEG')
    stats={k:[] for k in names}
    passes=[line for line in lines if ' CRC_OK ' in line]
    assert len(passes)==2*n
    for i,line in enumerate(passes):
        name=names[(i//2+i%2)%2]
        v=fields(line)
        assert line.startswith(name+' ') and v['frames']==12 and v['pass']==i//2
        assert v['heap_before']==v['heap_after'] and v['arena_peak']<=8388608
        assert v['dec'] and v['convert'] and v['wall_ms']
        assert v['combined_mfps']==12000*hz//(v['dec']+v['convert'])
        assert v['decode_mfps']==12000*hz//v['dec']
        stats[name].append(v)
    result={}
    for k,rows in stats.items():
        dec=sum(v['dec'] for v in rows)
        conv=sum(v['convert'] for v in rows)
        span=sum(v['wall_ms'] for v in rows)
        cpu=sum(v.get('thread_100ns',0) for v in rows)
        frames=12*n
        result[k]=dict(frames=frames,decode_ms_per_frame=round(1000*dec/hz/frames,3),
            conversion_ms_per_frame=round(1000*conv/hz/frames,3),decode_fps=round(hz*frames/dec,3),
            combined_fps=round(hz*frames/(dec+conv),3),sampled_heap_peak=max(v['heap_peak_sample'] for v in rows),
            min_available=min(v['free_min'] for v in rows),thread_percent_including_crc=(
                round(cpu/(span*100),2) if all('thread_100ns' in v for v in rows) else None))
    return result


def summarize(path):
    assert 0<path.stat().st_size<=1048576
    return summarize_bytes(path.read_bytes())


def summarize_bytes(data):
    assert 0<len(data)<=1048576
    lines=data.decode('ascii').splitlines()
    tag,name,ticket=lines[0].split()
    assert (tag,ticket)==('OASIS43','NEW') and lines[1].startswith('BEGIN '+name+' tick=')
    assert data.endswith(b'\r\n') and not any(r.startswith('FAIL ') for r in lines)
    assert re.fullmatch(r'END (OK|PARTIAL) tick=\d+',lines[-1])
    status=lines[-1].split()[1]
    report=dict(tool=name,sha256=sha256(data).hexdigest(),status=status)
    if name=='gate0_probe':
        a,=[fields(s) for s in lines if s.startswith('APP_SUMMARY ')]
        entries=[s for s in lines if s.startswith('APP ')]
        assert len(entries)==a['files'] and all(re.search(' sha256=[0-9a-f]{64}$',s) for s in entries)
        assert status=='PARTIAL' or entries
        report.update(app=a,explorer_seen=any('explorer_seen=1' in s for s in lines))
    elif name=='sw_decode_bench':
        assert status=='OK'
        report['stats']=bench(lines)
    elif name=='stock_dmb_dsp_probe':
        assert status=='OK' and lines[-2].startswith('DRY_ONLY opened=0 submitted=0 dma=none')
        assert sum('guards=ok pixels=not_tested' in line for line in lines)==2
        assert any('pfn_missing=blocked ambiguous=quarantine' in line for line in lines)
        report.update(live=False)
    else:raise ValueError('unexpected program')
    return report


if __name__=='__main__':
    if not __debug__ or len(sys.argv)<2:raise ValueError('supply copied log paths and enable assertions')
    print(json.dumps([summarize(Path(p)) for p in sys.argv[1:]],indent=2))

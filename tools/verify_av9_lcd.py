"""Measure .061 LCD camera scanout separately from driver-ready UART."""
import json
from hashlib import sha256
from pathlib import Path
from PIL import Image
from av9_lcd import camera_number
from summarize_av8 import summarize


def verify(folder):
    out = summarize(folder)
    trace, = folder.glob('*.av8.jsonl')
    rows = [json.loads(s) for s in trace.read_bytes().splitlines()]
    on, off = [r for r in rows if r['kind']=='queued' and r['key']=='reverse']
    frames = [r for r in rows if r['kind']=='scanout']
    if len(frames)!=2:
        raise ValueError('Two distinct camera images required')
    out['lcd'] = []
    last = on['host']
    for i,row in enumerate(frames,1):
        file = trace.with_name(trace.name.replace('.av8.jsonl',f'.rear{i}.png'))
        with Image.open(file) as image:
            number = camera_number(image.convert('RGB'))
        if number is None or number!=row['frame'] or not last < row['captured'] <= row['host'] < off['host']:
            raise ValueError('LCD number/timestamp mismatch')
        last = row['captured']
        out['lcd'].append(dict(number=number,changed=row['changed'],ticks=row['ticks']-on['ticks'],
                               host_s=round(last-on['host'],4),sha256=sha256(file.read_bytes()).hexdigest()))
    delta = (frames[1]['frame']-frames[0]['frame'])%300
    if not 0<delta<150 or frames[1]['changed']<=frames[0]['changed']:
        raise ValueError('Frozen or reversed frame sequence')
    spans = [r for r in rows if r['kind']=='extent' and r['host']>=on['host'] and r['host']<=off['host']]
    out['extent_records'] = len(spans)
    out['max_extent_s'] = round(max((r['elapsed'] for r in spans),default=0),4)
    return out


if __name__=='__main__':
    import sys
    print(json.dumps(verify(Path(sys.argv[1])),indent=2))

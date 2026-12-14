"""Classify one controlled error/delay trace. Missing LCD evidence never passes."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from PIL import Image
from av9_lcd import camera_number


def read(folder, suffix):
    file, = folder.glob('*.'+suffix+'.jsonl')
    return [json.loads(row) for row in file.read_bytes().splitlines()]


def report(folder):
    events = read(folder,'av8')
    def of(kind):
        return [row for row in events if row['kind']==kind]

    start, = of('rb-read')
    on,off = [row for row in of('queued') if row['key']=='reverse']
    if not on['pressed'] or off['pressed'] or not start['ticks']<on['ticks']<off['ticks']:
        raise ValueError('No distinct reverse interval after first resource read')
    if (start['sector'],start['count'])!=(160247,1):
        raise ValueError('Different RB read')
    mode = start['mode']
    if mode=='short':
        status, = of('short-result')
        if status['status'] & 0x108000 != 0x108000:
            raise ValueError('Missing DTO/ERRI')
    elif mode=='delay':
        done, = of('release')
        if done['sector']!=start['sector'] or done['ticks']-start['ticks']<65536 or of('cancelled'):
            raise ValueError('Missed deferred completion')
    else:
        raise ValueError('Fault run required')
    samples = [r for r in read(folder,'rear') if on['ticks']<=r['ticks']<=off['ticks']]
    if len(samples)<2:
        raise ValueError('Insufficient heartbeat')
    def image(i):
        f, = folder.glob('*.'+i+'.png')
        with Image.open(f) as im:
            im = im.convert('RGB')
            if im.size!=(800,480):
                raise ValueError('Wrong display')
            return sha256(im.tobytes()).hexdigest(),camera_number(im)
    scans = [image('scan'+str(i))[0] for i in range(3)]
    pictures = []
    for i,row in enumerate(of('scanout'),1):
        fingerprint,number = image('rear'+str(i))
        if number is None or number!=row['frame'] or not on['host']<row['captured']<=row['host']<off['host']:
            raise ValueError('Inconsistent frame evidence')
        pictures.append(dict(frame=number,host_s=row['captured']-on['host'],ticks=row['ticks']-on['ticks'],
                             sha256=fingerprint))
    return dict(mode=mode,retries=len(of('retry')),scan_rgb=scans,reverse_s=off['host']-on['host'],
                uart_delta=off['uart']-on['uart'],irq_delta=samples[-1]['irqs']-samples[0]['irqs'],
                lcd=pictures,two_frames=len({p['frame'] for p in pictures})==2)


if __name__=='__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder',type=Path)
    result = report(ap.parse_args().folder)
    print(json.dumps(result,indent=2))
    raise SystemExit(0 if result['two_frames'] else 2)

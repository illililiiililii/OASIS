"""Summarize local CE probes without exporting raw firmware or RAM."""
import json
from pathlib import Path
from zlib import crc32

ROOT = Path(__file__).resolve().parents[1]


def surfaces(directory, scenario):
    # Only local synthetic navigation captures. Exclude clocks and moving map.
    from PIL import Image
    ref = ROOT/'docs/research/gd13my-hardware-acceleration/oasis65'
    def pixels(path,box):
        with Image.open(path) as image:
            if image.size!=(800,480): raise ValueError('unexpected display mode')
            return image.convert('RGB').crop(box).tobytes()
    boxes={'map':(104,9,179,60),'home':(406,370,790,468)}
    files={'map':'after.png','home':'home.png'}
    keys={key:pixels(ref/files[key],box) for key,box in boxes.items()}
    targets={
        'tab64g':{33:'map',34:'home',35:'map',36:'home'},
        'back65':{33:'map',34:'home',37:'home',38:'map',39:'home'},
        'idle65':{33:'map',34:'home',37:'home',38:'map',39:'home',41:'home'},
    }
    if scenario=='chime66':
        targets[scenario]={i+24:v for i,v in targets['idle65'].items()}
    checks={}
    for seq,expected in targets[scenario].items():
        path=directory/('before%02d.png'%seq)
        checks[seq]=pixels(path,boxes[expected])==keys[expected]
    if not all(checks.values()):
        raise ValueError('LCD owner mismatch: '+str(checks))
    return checks


def analyze(directory):
    def read(suffix):
        return [json.loads(s) for s in (directory/('test.'+suffix)).read_text().splitlines()]
    frames = read('timeline')
    dispatch = read('dispatch.jsonl')
    navigation = read('nav56.jsonl')
    # Match the whole captured PNG, independent of whether the plane is enabled.
    black = crc32((ROOT/'docs/research/gd13my-hardware-acceleration/oasis64/black.png').read_bytes())
    events = []
    for prev, edge in zip(frames,frames[1:]):
        if not prev['screen'][3] or edge['screen'][3]:
            continue
        following = []
        for sample in frames:
            if sample['t'] < edge['t']: continue
            if sample['screen'][3]: break
            following.append(sample)
        def first_change():
            return next((s for s in following if s['screen'][0]!=black),None)
        changed = first_change()
        edge_t = edge['t']
        def sample(frame):
            if not frame: return None
            return {k:frame[k] for k in ('t','host','cpu','irq','micom','frames','screen','jobs','waits','timer') if k in frame}
        messages = [r for r in dispatch if edge_t-65536<=r['ticks']<=edge_t+196608]
        events.append(dict(before=sample(prev),off=sample(edge),matches_black=edge['screen'][0]==black,
                     next_nonblack=sample(changed),delta=changed['t']-edge_t if changed else None,
                     copy=[[r['ticks'],r.get('route56'),r.get('window'),r['pc']] for r in messages
                           if r['pc'] in ('0x1bc98','0x1bc9c')],
                     handoff=[[r['t'],r['tid'],r['route']] for r in navigation
                              if r['action']=='copy' and edge_t-65536<=r['t']<=edge_t+196608]))
    if not events or frames[-1]['screen'][3]:
        raise ValueError('no complete handoff')
    return dict(releases=events, final=sample(frames[-1]),
                nav_returns=[[r['t'],r['start'],r['tid']] for r in navigation
                             if r['action']=='wait' and r['caller']=='0x143418'])


if __name__=='__main__':
    import sys
    print(json.dumps({Path(d).name:analyze(Path(d)) for d in sys.argv[1:]},indent=2))

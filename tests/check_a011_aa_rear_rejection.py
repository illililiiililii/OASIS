"""Reconstruct only the rejected 2227 trial. No launch, retries or passing verdict."""
from hashlib import sha256
import json
import sys
from check_a011_aa_rear import (ROOT,TAG,R13,REAR_R13,summary,receipts,assess,
                                STOCK_KEY_PIXELS,STOCK_PRIMARY)
from check_a011_clock_return import elapsed

PINS={
    'aa-rear.jsonl':'736fa355852c041b40f4c1809729e99f315cbfd77e5161af9ab9a0489d68ec28',
    'clock89.json':'e5072c3c38ceb879a74e1e4c22866c14eca0349829d5ea91a88f33222d8e4527',
    'closed89.json':'1af0089be7ea2c4c921c4fd65b021e60f5ff1e7720a6389eba4ebbe23cb8fb8f'
}


def foreground(rows):
    camera=assess(rows)
    if any(camera[n]!=dict(ok=False,reason='stock 23223-pixel foreground mismatch')
           for n in ('8','64')):
        raise ValueError('not the rejected 2227 foreground')
    empty=sha256((0xf818).to_bytes(2,'little')*384000).hexdigest()
    ticks=[]
    for index,row in enumerate(rows[1:-1]):
        frame,edge=divmod(index,2)
        if (row['seq']!=frame+1 or row['edge']!=('dma','w1c')[edge] or
                row['expected']!=frame or row['number']!=frame or row['video_number']!=frame or
                row['asserted']!=bool(1-edge) or row['status']!=(0 if edge else 256) or
                row['key']!=0xf818 or row['keys']!=(STOCK_KEY_PIXELS if frame else 384000) or
                row['primary565']!=(STOCK_PRIMARY if frame else empty)):
            raise ValueError('not an isolated first-pair omission')
        ticks.append(row['tick75']-rows[0]['ticks'])
    if ticks!=sorted(ticks) or ticks[2]<=ticks[1]:raise ValueError('bad ordering')
    return dict(windows=camera,first_video=ticks[0],last_missing=ticks[1],first_complete=ticks[2],
                between_samples=ticks[2]-ticks[0],missing_pixels=384000-STOCK_KEY_PIXELS,
                missing_pairs=[1],complete_pairs=63)


def inspect():
    from check194_route import frames
    from PIL import Image
    if not __debug__ or REAR_R13!='2227':raise ValueError('fixed failure only')
    root=ROOT/TAG
    def read(name):
        path=root/name
        assert path.resolve(strict=True)==path
        raw=path.read_bytes()
        assert sha256(raw).hexdigest()==PINS[name]
        return raw
    rows=list(map(json.loads,read('aa-rear.jsonl').splitlines()))
    result=foreground(rows)
    clock=elapsed(json.loads(read('clock89.json')))
    session=json.loads(read('closed89.json'))
    assert session['renderer']==summary(receipts(R13))
    assert session['stop']=='guest_stopped' and session['video']==session['frames']==42
    assert session['guide']==12 and session['audio_sent']==66 and not session['saf']['pending']
    assert all(session[k] for k in ('tls','asc','media','restart','exit_seen','goodbye','lcd'))
    assert not any(session['capture'].get(k,0) for k in ('reset_discard_bytes','queued_bytes',
                                                        'output_errors','dropped_source_frames'))
    link=session['navi']
    assert link['camera']==result['windows'] and link['returned'] is False
    assert link['same_session'] and link['aa_return'] and link['focus']==[1,2,1]
    events=link['events']
    assert [r['name'] for r in events]==['home','before','camera','released','back']
    assert [r['video'] for r in events]==[0,30,30,30,42]
    assert events[1]['tick']==rows[0]['ticks'] and events[2]['tick']==rows[-1]['ticks']
    for event in events:
        path=root/('nav-'+event['name']+'.png')
        assert path.resolve(strict=True)==path
        with Image.open(path) as frame:
            assert frame.mode=='RGB' and frame.size==(800,480)
            assert sha256(b'P6\n800 480\n255\n'+frame.tobytes()).hexdigest()==event['image']
    assert len(session['ack'])==42
    for ack,surface,(wire,screen) in zip(session['ack'],session['surfaces'],frames(),strict=True):
        assert ack['h264_sha256']==wire and surface['sha256']==screen and surface['ok']
    return dict(version=R13,trial=REAR_R13,release=False,physical=False,phone=False,passed=False,
                hashes=PINS,hz=32768,clock=clock,foreground=result,route=link,exact_565=42,ack=42,
                audio_units=66,guide_acks=12,simultaneous_audio=False,goodbye=True,exit_seen=True)


if __name__=='__main__':
    if sys.argv[1:]:raise ValueError('no alternative files')
    print(json.dumps(inspect(),indent=2,allow_nan=False))

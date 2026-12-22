"""Offline checks for the sanitized OASIS 54 PC evidence. No USB or CE writes."""
from pathlib import Path
import json
from hashlib import sha256
from PIL import Image

HERE = Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis54'


def main():
    if not __debug__:
        raise SystemExit('assertions required')
    report = json.loads((HERE/'compact54.json').read_text(encoding='utf-8'))
    au = report['startup_au_pending_mask_tick_wave_ack']
    assert [s[0] for s in au] == list(range(1,13))
    assert max(s[1] for s in au) == 1
    events = report['events']
    low, high = [e for e in events if e[2:5]==[1,4,0]]
    assert (low[9],high[9]) == (32,352)
    seconds = (high[9]-low[9])*1024/48000
    print('320 AU, guest/host rate %.2f%% / %.2f%%, video DATA +%d' % (
        100*seconds*32768/(high[1]-low[1]), 100*seconds*1000/(high[0]-low[0]), high[8]-low[8]))
    native = [e for e in events if e[2:6]==[2,3,32776,2]]
    stops = [e for e in events if e[2:5]==[1,3,32770]]
    assert len(native)==len(stops)==2
    for grant,stop in zip(native,stops):
        assert grant[1]<stop[1]
        data = [e for e in events if grant[1]<e[1]<stop[1] and e[2:5]==[1,3,0]]
        assert [r[8] for r in data] == list(range(grant[8]+1,stop[8]+1))
        print('NATIVE through STOP, late video DATA', [r[8] for r in data])
    target = [e for e in events if e[2:6]==[2,3,32776,1]][-1]
    sent,reply = [e for e in events if e[2:5] in ([2,0,15],[1,0,16])]
    assert stops[-1][1]<target[1]<sent[1]<reply[1] and sent[8]>target[8]
    print('grant to local exit %.3f guest sec, reply %d host ms' %
          ((sent[1]-target[1])/32768,reply[0]-sent[0]))
    home = json.loads((HERE/'home54.json').read_text(encoding='utf-8'))
    lcd = home['lcd_rgb_sha256']
    assert home['log'][-1]=='stop guest_stopped (True, 8, 8, 6, 0, 0)'
    assert lcd['return9']==lcd['closed9']==lcd['start9']
    for i in range(5):
        assert lcd[f'c9{i}']!=lcd['start9']==lcd[f'h9{i}']
    captures = dict(home='start9',quick='settings9',fm='fm9',wait54='aa9',
                    rear='c90',before='before',favourites='favourites')
    captures['fm-next']='fmnext9'
    for name,ref in captures.items():
        with Image.open(HERE/(name+'.png')) as frame:
            assert frame.size == (800,480)
            assert sha256(frame.convert('RGB').tobytes()).hexdigest()==lcd[ref]
    with Image.open(HERE/'fm.png') as a, Image.open(HERE/'fm-next.png') as b:
        box=(432,148,670,228)
        assert a.crop(box).tobytes()!=b.crop(box).tobytes()
    print('8 CE captures and 5 recorded camera return hashes verified')


if __name__=='__main__':
    main()

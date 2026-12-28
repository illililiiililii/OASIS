"""Summarize rejected PC Home runs without bypassing the full return gate."""
from hashlib import sha256
from pathlib import Path
import json,sys
from PIL import Image
from check89_renderer import PROFILES, profile_id, PIN
from check89_map_report import ROOT, DOC, HEADER, unconnected, map_match
from check89_pilot import marker


def rejection(tag):
    if not __debug__ or profile_id(tag) not in (48,49) or not tag.isalnum():
        raise ValueError('PC48 or PC49 only')
    p=ROOT/tag
    assert p.resolve()==p
    def read(name):
        file=p/name
        assert file.resolve()==file
        return file.read_bytes()
    c=json.loads(read('closed89.json'))
    _,digest,extra=PROFILES[profile_id(tag)]
    assert c['renderer']==dict(physical=False,source=PIN,trial=digest,extra_sectors=extra)
    assert sha256(read('stages64.bin')).hexdigest()==c['stage_sha']
    video=c['surfaces']
    assert len(video)==c['video']==len(c['ack'])
    assert [x['n'] for x in video]==list(range(1,len(video)+1))
    bad=[{k:v for k,v in s.items() if k!='ns'} for s in video if not s['ok']]
    assert bad
    images={}
    for event in c['navi']['events']:
        name=event['name']
        assert name in ('home','before','map','map-home','home-aa','second','granted','back')
        with Image.open(p/('nav-'+name+'.png')) as im:
            assert im.mode=='RGB' and im.size==(800,480)
            frame=HEADER+im.tobytes()
            assert sha256(frame).hexdigest()==event['image']
            if name in ('map','second','map-home'):images[name]=map_match(im,unconnected())
            if name in ('before','back'):images[name]=marker(frame,(event['video']-1)*11)['ok']
    n=bad[0]['n']
    stored=p/f'bad-marker{n}.png'
    if stored.exists():
        with Image.open(stored) as im:
            assert im.mode=='RGB' and im.size==(800,480)
            raw=HEADER+im.tobytes()
            assert sha256(raw).hexdigest()==bad[0]['sha256'] and not marker(raw,bad[0]['x'])['ok']
    return dict(tag=tag,physical=False,accepted=False,failure='LCD marker mismatch',
                retained=stored.exists(),trial=c['renderer'],bad=bad,stage=c['stage_sha'],
                route=c['navi'],video=len(video),goodbye=c['goodbye'],exit_seen=c['exit_seen'],
                audio=c['audio_sent'],guide=c['guide'],images=images)


if __name__=='__main__':
    for tag in sys.argv[1:]:
        rec=rejection(tag)
        data=(json.dumps(rec,indent=2)+'\n').encode()
        path=DOC/'oasis89'/(tag+'-rejected.json')
        if path.exists():assert path.read_bytes()==data
        else:
            with path.open('xb') as f:f.write(data)
        print(tag,rec['failure'],[s['n'] for s in rec['bad']],rec['images'])

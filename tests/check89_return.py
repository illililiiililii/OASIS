"""Re-check the actual post-NAVI frame, restart and shutdown of PC render trials."""
import json
import sys
from PIL import Image
from check89_map_report import ROOT, DOC, validate, sha256, map_match, HEADER, unconnected
from check89_renderer import EXPECTED, PIN, home_target
from check89_pilot import marker


def read_trial(tag):
    if not __debug__ or not tag.startswith('mtls89render') or not tag.isalnum():
        raise ValueError('PC renderer evidence only')
    path=ROOT/tag
    assert path.resolve()==path
    def read(name):
        p=path/name
        assert p.resolve()==p
        return p.read_bytes()
    c=json.loads(read('closed89.json'))
    o=c['navi']
    assert c['renderer']==dict(physical=False,source=PIN,trial=EXPECTED,extra_sectors=1)
    assert sha256(read('stages64.bin')).hexdigest()==c['stage_sha']
    touch=tag.startswith('mtls89renderTouch')
    assert validate(o,c,json.loads(read('clock89.json')),touch=touch)
    images={}
    for event in o['events']:
        name=event['name']
        with Image.open(path/('nav-'+name+'.png')) as im:
            assert im.size==(800,480) and im.mode=='RGB'
            assert sha256(HEADER+im.tobytes()).hexdigest()==event['image']
            images[name]=im.copy()
    for name in ('map','map-home' if touch else 'second'):
        assert map_match(images[name],unconnected())
    if touch:assert home_target(images['home-aa'],images['home'])
    for name,n in [('before',29),('back',41)]:
        assert marker(HEADER+images[name].tobytes(),n*11)['ok']
    return dict(tag=tag,physical=False,proof=c['renderer'],touch=touch,
                stage=c['stage_sha'],video=c['video'],guide=c['guide'],music=c['audio_sent'],
                goodbye=c['goodbye'],exit_seen=c['exit_seen'],route=o)


if __name__=='__main__':
    for tag in sys.argv[1:]:
        rec=read_trial(tag)
        p=DOC/'oasis89'/(tag+'-return.json')
        b=(json.dumps(rec,indent=2)+'\n').encode()
        if p.exists():assert p.read_bytes()==b
        else:
            with p.open('xb') as stream:stream.write(b)
        print(tag,rec['route']['returned'],rec['route']['counts'])

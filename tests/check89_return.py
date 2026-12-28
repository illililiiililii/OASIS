"""Re-check the actual post-NAVI frame, restart and shutdown of PC render trials."""
import json
import sys
from PIL import Image
from check89_map_report import ROOT, DOC, validate, sha256, map_match, HEADER, unconnected
from check89_renderer import EXPECTED, OFFSET, PIN, home_target
from check89_pilot import marker


def read_trial(tag,*,failed=False):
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
    sibling=tag.startswith(('mtls89renderTouchOffset','mtls89renderKeysOffset'))
    expected=OFFSET if sibling else EXPECTED
    assert c['renderer']==dict(physical=False,source=PIN,trial=expected,extra_sectors=1)
    assert sha256(read('stages64.bin')).hexdigest()==c['stage_sha']
    touch=tag.startswith('mtls89renderTouch')
    result=validate(o,c,json.loads(read('clock89.json')),touch=touch)
    assert result is (not failed)
    images={}
    for event in o['events']:
        name=event['name']
        with Image.open(path/('nav-'+name+'.png')) as im:
            assert im.size==(800,480) and im.mode=='RGB'
            assert sha256(HEADER+im.tobytes()).hexdigest()==event['image']
            images[name]=im.copy()
    if failed:
        from check89_navikey import distinct
        assert not touch
        with Image.open(path/'nav-incomplete.png') as im:
            assert im.size==(800,480) and im.mode=='RGB'
            assert not map_match(im,unconnected())
            delta=distinct(im,unconnected())
            assert delta['entry_changed'] and not delta['other_pixels']
            digest=sha256(HEADER+im.tobytes()).hexdigest()
        assert marker(HEADER+images['before'].tobytes(),29*11)['ok']
        rec=dict(tag=tag,physical=False,proof=c['renderer'],stage=c['stage_sha'],
                 video=c['video'],goodbye=c['goodbye'],exit_seen=c['exit_seen'],
                 route=o,failed='missing-Home',delta=delta,screen=digest)
        if tag.startswith('mtls89renderSplit'):
            split=json.loads(read('split89.json'))
            assert split['trial']==expected and split['physical'] is False
            assert split['tick']==c['end'] and split['failure']=='no-confirmed-map-within-8s'
            assert split['counts']
            rec['checks']=split
        return rec
    for name in ('map','map-home' if touch else 'second'):
        assert map_match(images[name],unconnected())
    if touch:assert home_target(images['home-aa'],images['home'])
    for name,n in [('before',29),('back',41)]:
        assert marker(HEADER+images[name].tobytes(),n*11)['ok']
    return dict(tag=tag,physical=False,proof=c['renderer'],touch=touch,
                stage=c['stage_sha'],video=c['video'],guide=c['guide'],music=c['audio_sent'],
                goodbye=c['goodbye'],exit_seen=c['exit_seen'],route=o)


if __name__=='__main__':
    failed=sys.argv[1:2]==['--missing-home']
    for tag in sys.argv[2 if failed else 1:]:
        rec=read_trial(tag,failed=failed)
        p=DOC/'oasis89'/(tag+('-failed.json' if failed else '-return.json'))
        b=(json.dumps(rec,indent=2)+'\n').encode()
        if p.exists():assert p.read_bytes()==b
        else:
            with p.open('xb') as stream:stream.write(b)
        print(tag,rec['route']['returned'],rec['route']['counts'])

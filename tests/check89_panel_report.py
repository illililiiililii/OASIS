"""Audit unconnected CE Home observations, leaving both timing and settings failures visible."""
from hashlib import sha256
import json,re,sys
from PIL import Image
from check89_navikey import HEADER
from check89_renderer import PIN,PROFILES,unconnected
from check89_maphome import ROOT,PREF,map_match
from check89_mediapanel import home_matches,HOME,STATION,historical,station,CARD
from oasis88_package import DOC


def collect(tag):
    if not __debug__ or not re.fullmatch(r'alone89map(?:Station(?:AV)?|Samples)[1-5]',tag):
        raise ValueError('isolated Home proof only')
    root=ROOT/tag
    assert root.resolve()==root
    def read(name):
        path=root/name
        assert path.resolve()==path
        return path.read_bytes()
    obs=json.loads(read('panel89.json'))
    sample=tag.startswith('alone89mapSamples')
    _,digest,extra=PROFILES[51 if sample else 50]
    assert obs['tag']==tag and not obs['physical'] and not obs['phone'] and not obs['marker']
    assert obs['proof']==dict(physical=False,source=PIN,trial=digest,extra_sectors=extra)
    config=json.loads(read('settings89.json'))
    assert config==obs['settings'] and config['before']==PREF
    assert bool(config['different'])==(config['after']!=PREF)
    mode=obs.get('display_mode')
    if mode is None:
        assert tag=='alone89mapStation4'
        mode=3
    assert mode in (2,3)
    if obs['ready'] is None:
        required='sample' if sample else 'initial'
        assert obs['failed']=='missing '+required and obs['phase']==required
        assert obs['events'][-1]['tick']>32_000_000
    else:assert obs['ready']>0
    if 'assisted' in obs:
        assert obs['assisted']==(tag in ('alone89mapStation5','alone89mapSamples2'))
    if mode==3:
        assert tag=='alone89mapStation4' or tag.startswith('alone89mapStationAV')
        assert obs['position']>=16_800_000
    else:
        assert not tag.startswith('alone89mapStationAV') and obs['position'] is None
    if 'offsets' in config:
        assert len(config['offsets'])==min(32,config['different'])
        assert config['offsets']==sorted(set(config['offsets']))
        assert all(0<=i<config['size'] for i in config['offsets'])
    if obs['late'] is not None:assert obs['late']>=obs['ready']+16*32768
    ref=historical('oasis87/home40.png',HOME)
    dial=historical('oasis88/enhanced-fm.png',STATION)
    full=unconnected()
    ev=obs['events']
    assert all(a['tick']<b['tick'] for a,b in zip(ev,ev[1:]))
    assert ev and ev[-1]['tick']<=obs['end']
    names=[e['name'] for e in ev]
    fm=['open-fm','station','full-map','return-home','station-restored']
    if 'navi-map' in names:fm.insert(2,'navi-map')
    actions=dict(zip(['open-fm','station','navi-map','full-map','return-home','station-restored'],
                     [[750,112],'navigation',[142,34],[200,438],[142,34],None],strict=True))
    assert len(set(names))==len(names)
    hashes={}
    cards={}
    for event in ev:
        k=event['name']
        assert k in ('timeout',*fm,'sample0','sample1','sample2','sample3')
        file=k+'.png'
        raw=read(file)
        hashes[file]=sha256(raw).hexdigest()
        with Image.open(root/file) as im:
            assert im.mode=='RGB' and im.size==(800,480)
            assert sha256(HEADER+im.tobytes()).hexdigest()==event['image']
            if k=='timeout':
                assert obs['failed'] and event['action'] is None
                continue
            assert event['action']==actions.get(k)
            if k=='station':
                assert station(im,dial)
            elif k in ('navi-map','return-home'):
                assert map_match(im,full)
            else:
                assert home_matches(im,ref)
                cards[k]=sha256(im.crop(CARD).tobytes()).hexdigest()
                if sample:
                    assert k.startswith('sample') and event['action'] is None
                else:assert im.crop(CARD)==ref.crop(CARD)
    completed=obs['phase']=='end'
    if completed:
        assert obs['stop']=='guest_stopped' and not obs['failed']
        if sample:
            assert sorted(names)==['sample'+str(i) for i in range(4)]
            assert len(set(cards.values()))==4 and all(e['enter']>e['leave'] for e in ev)
        else:
            assert names==fm
            if 'navi-map' in names:
                assert [(e['enter'],e['leave']) for e in ev]==[(1,0),(1,1),(1,1),(2,1),(2,2),(3,2)]
            assert len(set(cards.values()))==1
            assert ev[1]['tick']-ev[0]['tick']>=32768
            assert all(b['tick']-a['tick']>=16384 for a,b in zip(ev[1:],ev[2:]))
    else:assert names[-1]=='timeout' and obs['failed']
    settings_ok=config['size']==8118 and config['different']==0 and config['after']==PREF
    on_time=(obs['ready'] is not None and obs['late'] is None and
             0<=ev[0]['tick']-obs['ready']<16*32768)
    all_ok=completed and on_time and settings_ok
    return dict(tag=tag,panel=obs,settings_ok=settings_ok,complete=completed,
                passed=all_ok,initial_within_16s=on_time,images=hashes,cards=cards)


if __name__=='__main__':
    for tag in sys.argv[1:]:
        report=collect(tag)
        path=DOC/'oasis89'/(tag+'.json')
        data=(json.dumps(report,indent=2)+'\n').encode()
        if path.exists():assert path.read_bytes()==data
        else:
            with path.open('xb') as f:f.write(data)
        print(tag,report['passed'],report['complete'],report['settings_ok'],
              report['panel']['late'],list(report['images']))

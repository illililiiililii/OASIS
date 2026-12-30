"""Link normal-menu cold rollback journals to the stock and A010 rear controls."""
from hashlib import sha256
from PIL import Image, ImageChops
import json
import sys
from check96_acquisition import DOC, ROOT
from check96_matched import PREF, STEPS
from check89_cycle import source
from check89_live import chain


def linked(key, profile, files, pins):
    tag = 'Matched96'+key+'26'
    observation = json.loads((DOC/('rear96'+tag+'.json')).read_bytes())
    assert observation['key']==tag and not observation['physical']
    assert observation['files']==len(files) and observation['profile']==profile
    assert observation['dispatcher']==files['/application/av/gddmedia.exe'].hex()
    folder = ROOT/('rear96'+tag)/('compare89sync'+tag)
    data = (folder/'input89.json').read_bytes()
    assert sha256(data).hexdigest()==observation['context']
    meta = json.loads(data)
    assert meta['mode']=='original' and meta['layout_proof'] is None
    assert meta['pins']==pins and meta['preference']==PREF and meta['at']==26000000
    assert meta['profile']==profile and meta['runs']==observation['runs']
    assert [(k,t) for k,t,_ in observation['inputs']]==STEPS
    assert observation['map_ready'] and observation['returned']
    assert all(sha256((folder/(name+'.png')).read_bytes()).hexdigest()==pin
               for name,pin in observation['screens'].items())
    assert sha256((folder/'rear86.jsonl').read_bytes()).hexdigest()==observation['trace']
    return observation


def summarize(kind):
    if not __debug__ or kind not in ('base','enhanced'):
        raise ValueError('original A010 only')
    prior = json.loads((DOC.parent/'oasis89'/('normal-'+kind+'.json')).read_bytes())
    journals, receipt = source(kind)
    pins = [h for _,h in journals]
    assert prior['kind']==kind and prior['prefs']==PREF and pins==prior['pins']
    assert len(pins)==7 and 'synthetic_marker' not in receipt
    seed, stock = chain('stock')
    installed, app = chain(kind)
    rollback, restored = chain('normal'+kind)
    assert installed==journals[:4] and rollback==journals and seed==journals[:1]
    assert stock==restored and len(stock)==119 and len(app)==125
    phases = ('install-prepared','install-applied','install-cold',
              'restore-prepared','restore-applied','restore-cold')
    for i,name in enumerate(phases,1):
        info = prior[name]
        assert info['pin']==pins[i] and info['app_count']==(125 if i in (2,3,4) else 119)
        assert info['marker']==('01' if name.endswith('prepared') else None)
        assert info['settings_count']==18 and info['changed_from_user_snapshot']==['/drfish/ergpsres.log']
    tail = prior['tail']
    steps = tail['steps']
    assert tail['journal']==pins[5]
    assert [r['cmd'] for r in steps]==list(range(tail['deleted']+1,tail['deleted']+22))
    assert [r['owner'] for r in steps]==['marker']*2+['manager_backup_directory']+['manager_backup']*18
    for a,b in [(steps[0],steps[1]),*zip(steps[3::2],steps[4::2],strict=True)]:
        assert (a['copy'],b['copy'])==(0,1) and b['sector']-a['sector']==4608
        assert all(a[key]==b[key] for key in ('first','last','count'))
    label = kind.capitalize()
    a = linked('Stock','stock',stock,pins[:1])
    b = linked('A010'+label,kind,app,pins[:4])
    c = linked('A010Undo'+label,'normal'+kind,restored,pins)
    assert c['dispatcher']==a['dispatcher'] and len(c['runs'])==prior['rb']['breaks']+1
    for obs in (a,b,c):
        if obs['record674']:
            assert obs['record674']['sha256']==a['record674']['sha256']
    def summarize_rear(v):
        return dict(key=v['key'],runs=len(v['runs']),black=v['black_dma'],first8=v['first8'],
                    first=v['first'],full=v['full'],returned=v['returned'])
    def picture(v, name):
        key = v['key']
        path = ROOT/('rear96'+key)/('compare89sync'+key)/(name+'.png')
        with Image.open(path) as im:
            assert im.mode=='RGB' and im.size==(800,480)
            return im.copy()
    differences = {}
    for name in a['screens']:
        delta = ImageChops.difference(picture(a,name),picture(c,name))
        pixels = delta.tobytes()
        count = sum(bool(r|g|b) for r,g,b in zip(pixels[::3],pixels[1::3],pixels[2::3],strict=True))
        differences[name] = dict(box=delta.getbbox(),pixels=count)
    return dict(physical=False, reinstalled=False, kind=kind, journal=pins[-1],differences=differences,
                stock_files=len(restored), phases=len(phases), tail_writes=len(steps), settings=18,changed=['/drfish/ergpsres.log'],
                stock=summarize_rear(a),installed=summarize_rear(b),restored=summarize_rear(c),
                equal_after_restore={k:a['screens'][k]==c['screens'][k] for k in a['screens']})


if __name__=='__main__':
    print(json.dumps(summarize(*sys.argv[1:]),indent=2))

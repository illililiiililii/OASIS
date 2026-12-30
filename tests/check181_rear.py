"""Cold reverse at the PC52 desktop contact on PC64 + media95 + opaque notice."""
from pathlib import Path
from unittest.mock import patch
import json
import sys

import check89_live as live
import check89_seek as seek
import check89_sync as scenarios
import check93_cam93 as cam
from check89_renderer import FOOTER,NAV,install
from check94_camera import STEPS,digest,explain,complete
from check178_dmb import apply,PINS,MEDIA95,SOURCE89

KEY='Desktop95Media26'
TAG='compare89sync'+KEY
ROOT=Path(__file__).resolve().parents[2]/'Workspace/astra92'
CONTROL=ROOT/('rear96'+KEY)/TAG


def overlay(image,parts,sectors,app,mode,proof):
    assert mode=='media95' and proof==dict(mode=mode,sectors=149463,
                                        source=SOURCE89,result=MEDIA95,untouched=124)
    assert app[cam.TARGET].hex()==MEDIA95 and len(app)==125
    revised,files=apply(image,parts,sectors,MEDIA95)
    assert files==app|{cam.TARGET:bytes.fromhex(PINS[MEDIA95])}
    count=sum(sectors.get(k)!=value for k,value in revised.items())
    assert count==12
    sectors.update(revised)
    renderer=install(image,parts,sectors,files,profile=64)
    assert not renderer['physical'] and renderer['trial']==FOOTER[1]
    return (proof|dict(notice178=MEDIA95,notice_sectors=count,result=PINS[MEDIA95],
                       renderer=renderer),files|{NAV:bytes.fromhex(FOOTER[1])})


def audit(folder,*,original_notice=False):
    meta=json.loads((folder/'input89.json').read_bytes())
    old=json.loads((CONTROL/'input89.json').read_bytes())
    assert meta.keys()==old.keys() and [k for k in meta if meta[k]!=old[k]]==['layout_proof']
    layout=meta['layout_proof']
    if original_notice:
        assert folder.parent.name.startswith('rear187')
        assert layout==old['layout_proof']|{'renderer':layout['renderer']}
        assert layout['result']==MEDIA95 and 'notice178' not in layout
    else:
        assert layout['notice178']==MEDIA95 and layout['result']==PINS[MEDIA95]
    assert layout['renderer']['trial']==FOOTER[1] and not meta['physical']
    result={}
    for name,path in [('pc52',CONTROL),('pc64',folder)]:
        detail=explain(path)
        finish=detail['completion']
        assert finish['navi_ready_at_R'] and detail['returned'] and detail['pairs']>=8
        assert [(key,target) for key,target,_ in finish['operator89']]==STEPS
        assert all(0<=t-at<100000 for _,at,t in finish['operator89'])
        assert set(finish['screenshots'])=={'consent','map','camera','back','after'}
        for label,pin in finish['screenshots'].items():
            assert digest(path/(label+'.png'))==pin
        with patch.object(seek,'ROOT',path.parent):
            traced=seek.match_trace(path,detail)
        row=traced['records'][674]
        assert row['length']==768081 and row['observed_sectors']==row['last']-row['first']+1
        first,full=detail['first_image'],detail['full']
        assert first and full and complete(full) and first['tick']<=full['tick']
        result[name]=dict(sha256=detail['hash'],first8=detail['first8'],pairs=detail['pairs'],
                          first=first,full=full,first_s=round(first['tick']/32768,6),
                          full_s=round(full['tick']/32768,6),returned=detail['returned'],
                          camera=row['sha256'],fat_reads=traced['fat_reads'],screens=finish['screenshots'],
                          cpu_s=finish['cpu_ns']/1e9,wall_s=finish['wall_ns']/1e9)
    assert result['pc52']['camera']==result['pc64']['camera']
    return dict(physical=False,layout=layout,steps=STEPS,**result)


if __name__=='__main__':
    from oasis92_preference import LocalThread
    n,=sys.argv[1:]
    if not (__debug__ and n.isdecimal() and n.isascii() and n.startswith('181') and
            LocalThread().masks()==(0xf00,4095) and scenarios.contact(KEY)==STEPS[0][1]):
        raise ValueError('dedicated camera trace required')
    dest=ROOT/('rear'+n)
    assert dest.resolve()==dest and CONTROL.resolve(strict=True)==CONTROL
    dest.mkdir()
    with patch.object(cam,'overlay',overlay),patch.object(live,'ROOT',dest):
        scenarios.main(KEY)
    result=audit(dest/TAG)
    with (dest/'rear181.json').open('x') as f:
        json.dump(result,f,indent=2)
    print('verified181',n,result['pc64']['first8'],flush=True)

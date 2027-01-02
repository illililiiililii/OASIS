"""Read back full RGB frames and independently compare their non-clock regions."""
import json
from hashlib import sha256
from PIL import Image
from check_oasis94_panel import ROOT,PERSIST,STEPS,RESTORE,HEADER


def digest(data):
    return sha256(data).hexdigest()


def visit(folder,steps):
    assert folder.resolve(strict=True)==folder
    items=[json.loads(s) for s in (folder/'visit.jsonl').read_bytes().splitlines()]
    assert len(items)==len(steps)
    result={}
    for row,(name,point) in zip(items,steps,strict=True):
        path=folder/(name+'.png')
        assert path.resolve(strict=True)==path and row['page']==name and name not in result
        with Image.open(path) as im:
            assert im.mode=='RGB' and im.size==(800,480)
            raw=im.tobytes()
        assert row['frame']==digest(HEADER+raw)
        assert row['body']==digest(raw[80*2400:])
        assert row['touch']==(7 if isinstance(point,tuple) else 0)
        result[name]=dict(row,png=digest(path.read_bytes()))
    return result


def verify():
    if not __debug__:raise ValueError('assertions required')
    assert digest((ROOT/'panel-47ce7fdb.pc').read_bytes())==PERSIST
    control=visit(ROOT/'panel1/first',STEPS)
    failed=visit(ROOT/'panel1/restart',RESTORE[:7])
    a=visit(ROOT/'persistent1/first',STEPS)
    b=visit(ROOT/'persistent1/restart',RESTORE)
    assert all(a[k]['body']==control[k]['body'] for k in a)
    assert all(a[k]['body']==b[k]['body'] for k,_ in STEPS[:6])
    assert len({a[k]['body'] for k in ('automatic','software','dsp','fast','routes','chime')})==6
    assert a['fast']['body']==a['readback']['body']==b['reboot']['body']
    assert failed['reboot']['body']==a['automatic']['body']==b['default-check']['body']
    assert b['default-check']['body']==b['default-rate']['body']!=b['default-video']['body']
    assert b['startup-tab']['body']==a['start']['body']
    assert len({b[k]['body'] for k in ('startup-tab','audio-tab','shortcut-tab','backup-tab','default-check')})==5
    assert a['other4']['body']==a['other-exit']['body']==b['other-exit']['body']
    return dict(navigation=PERSIST,release=False,physical=False,installed=False,
                older_control_lost_preference=True,preference_restored=True,
                reset_by_user=True,dsp_active=False,first=a,restart=b)


if __name__=='__main__':
    print(json.dumps(verify(),indent=2))

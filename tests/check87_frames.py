"""Reconstruct the .061 test frames and keep the first-eight verdict separate."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from check86_layers import reconstruction, release, acquisition, require
from check85_composite import match85,stock85
from oasis75_camera import STOCK_PRIMARY

TYPE2='abaf1b3da808198cc283ed24c8daf83f89a672e4bcb9d61e649be7696bd7de55'
TYPE2_A009='99c0b38879f17c1036997b59be56edc63ae74a334f22b85f6f83b32c7e5b5f13'


def layers(rows):
    try:
        return reconstruction(rows)
    except ValueError as e:
        if str(e)!='no exact foreground reconstruction':
            raise
    # A partial *copy* has opaque stock pixels inside the prefix. It is
    # distinct from partial clear. Reconstruct only, never grant acquisition.
    raw=stock85()
    require(sha256(raw).hexdigest()==STOCK_PRIMARY,'stock plane drift')
    early=match85(rows,raw)
    for pos,obs in enumerate(early,1):
        n=obs['rows']*800+obs['column']
        expected=raw[:2*n]+bytes(len(raw)-2*n)
        require(sha256(expected).hexdigest()==rows[pos]['primary565'],'wrong primary prefix')
    tail=reconstruction([rows[0],*rows[17:]])
    require(all(r['primary565']==STOCK_PRIMARY for r in rows[17:-2]),'late display loss')
    first=next(r['seq'] for r in rows[1:-2] if r['primary565']==STOCK_PRIMARY)
    return dict(edges=tail['edges']+len(early),first_full_warning=first,
                partial=[e for e in early if 0<e['rows']*800+e['column']<384000])


def profile(path):
    ev=json.loads((path/'evidence.json').read_bytes())
    require(ev['unchanged'] and ev['assisted_boot'] is False and ev['physical'] is False,'wrong run')
    screen=ev['screenshots']
    for name,pin in screen.items():
        require(sha256((path/(name+'.png')).read_bytes()).hexdigest()==pin,'changed image')
    raw=(path/'rear86.jsonl').read_bytes()
    rows=list(map(json.loads,raw.splitlines()))
    ddi=list(map(json.loads,(path/'ddi76.jsonl').read_bytes().splitlines()))
    require(len(rows)>=19 and rows[-2]['event']=='clear','incomplete frame record')
    out=dict(evidence=ev,timing=release(ddi,rows,timing_only=True),sha256=sha256(raw).hexdigest(),
             same_after_reverse=screen['map']==screen['back'],**layers(rows))
    if path.name in ('compare87cutcamera','compare87cutcameraR'):
        # Interrupted disk run: different protocol, no Settings action.
        installed=path.name=='compare87cutcamera'
        key='compare87app' if installed else 'compare87confirm'
        ledger=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis87/screens.json'
        ref=json.loads(ledger.read_bytes())[key]['evidence']['screenshots']['map']
        cut=json.loads((path/'cut.json').read_bytes())
        require(cut['evidence']==sha256((path/'evidence.json').read_bytes()).hexdigest(),'wrong cut')
        require(cut['mode']==ev['mode']==('installed' if installed else 'after')
                and cut['pending']==21 and cut['app_exact_without_up']==(123 if installed else 119)
                and cut['settings']==ev['sha256'] and cut['up_before'] and cut['up_after']
                and cut['media_writes'][:2]==[0,0] and not cut['install_request'],'cut state changed')
        require(screen['map']==screen['back']==screen['settled']==ref,'different map after power cut')
        out['interrupted']=cut
    elif ev['mode'] not in ('enhanced','map39','map43','map44','station','rejoin','icon41','icon42','icon43'):
        ref={'before':TYPE2,'after':TYPE2,'installed':TYPE2_A009}
        require(screen['setting']==ref[ev['mode']],'type2 screenshot not recognized')
    for name,r in [('first8',rows[:17]+rows[-2:]),('extended',rows)]:
        try:
            result,=acquisition(r)
            result['numbers']=len(result['numbers'])
            out[name]=result
        except ValueError as e:
            if str(e) not in ('missing acquisition evidence','unverified LCD','incomplete stock camera foreground'):
                raise
            out[name]='FAIL '+str(e)
    return out


if __name__=='__main__':
    print(json.dumps({Path(path).name:profile(Path(path)) for path in sys.argv[1:]},indent=2))

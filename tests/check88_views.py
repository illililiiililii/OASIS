"""Unassisted .061 screenshots, independent of the assisted installation menu checks."""
from hashlib import sha256
import json
from pathlib import Path
from check88_live import ROOT, PREF, HOME
from oasis88_package import DOC

ROUTE=('consent','map','back','radio','menu','setting','type2')
FILES={'base':'livebase2','enhanced':'uienh','retain118':'visitb','full119':'visite'}


def verified(tag):
    f=ROOT/('compare88'+tag)
    result=json.loads((f/'evidence.json').read_bytes())
    assert not result['assisted_boot'] and not result['physical'] and result['settings']==PREF
    for name,digest in result['screenshots'].items():
        data=(f/(name+'.png')).read_bytes()
        assert data[16:24]==bytes.fromhex('00000320000001e0') and sha256(data).hexdigest()==digest
    return result


def compare():
    if not __debug__:raise ValueError('assertions required')
    results={}
    trial=json.loads((DOC/'oasis88/cycle88.json').read_bytes())
    for name,tag,kind,before in [('base','paired','base','87app'),('enhanced','user','enhanced','87station'),
                                  ('retain118','visitb','base','87before'),('full119','visit','enhanced','87before')]:
        record=verified(tag)
        mode='restore' if record['phase']=='branch-cold' else 'install'
        phase='applied' if record['phase']=='install-applied' else 'cold'
        assert record['last']==trial[kind+'_'+mode][phase]['pin'] and record['kind']==kind
        keys=('consent','menu','setting','other4','connection','station','refresh','station2') if name=='enhanced' else ROUTE
        shots=record['screenshots']
        ref=ROOT/('compare'+before)
        for key in keys:
            assert shots[key]==sha256((ref/(key+'.png')).read_bytes()).hexdigest(),(tag,key)
        if name=='enhanced':
            assert shots['station']==shots['refresh']==shots['station2'] and shots['map']!=shots['back']
        log=(HOME/(FILES[name]+'.out')).read_text(encoding='utf8').splitlines()
        samples=[line.split() for line in log if line.startswith('ram ')]
        visits={x[1]:int(x[2]) for x in (line.split() for line in log if line.startswith('visit '))}
        assert len(visits)==record['steps'] and 0<len(samples)
        numbers=[int(row[-1]) for row in samples if visits['map']<=int(row[1])<=visits.get('type2',visits.get('station2'))]
        assert numbers and min(numbers)>0
        results[name]=dict(overlay=record['last'],arm_journal_phase=record['phase'],reference=before,
                           identical=list(keys),steps=visits,free_ram_sample_min_B=min(numbers),
                           hashes={k:shots[k] for k in visits})
        print(name,len(visits),len(keys),min(numbers))
    return results


if __name__=='__main__':
    payload=(json.dumps(compare(),indent=2)+'\n').encode()
    dest=DOC/'oasis88/screens.json'
    if dest.exists():
        assert dest.read_bytes()==payload
    else:
        with dest.open('xb') as stream:stream.write(payload)

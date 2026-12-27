"""Re-open actual A010 journals and compare all four pairs to their live receipts."""
from hashlib import sha256
import json
from check88_live import paths, expected
from check88_cycle import (SEED, SEED_READY, PARTNERS, HOME, observe, PREF,
                           check_step, lab, baseline)
from oasis88_package import DOC


def numeric(folder,name,key):
    items=[x[key] for x in map(json.loads,(folder/name).read_bytes().splitlines())
           if x.get(key) is not None]
    assert items and all(type(v) is int and v>0 for v in items)
    return dict(samples=len(items),minimum=min(items),last=items[-1])


def verify():
    if not __debug__: raise RuntimeError('assertions required')
    stock={p:bytes.fromhex(i['sha256']) for p,i in baseline()['stock_app'].items()}
    prior,seed=observe([SEED],stock)
    assert len(stock)==119 and seed['type2'] and not seed['marker']
    out=dict(seed=seed,install_marker_source=SEED_READY[1],type2_sha256=PREF,
             limit='PC stock Type 2 seed. Restore fixture forks after apply, not after cold. No field release.')
    for kind,partner in PARTNERS.items():
        for restore in (False,True):
            js=paths(kind,'branch-cold' if restore else 'install-cold')
            target=expected(partner if restore else kind)
            label='restore' if restore else 'install'
            run=js[-1][0].parent.parent
            receipt=json.loads((run/(label+'-cold.json')).read_bytes())
            count=119 if restore else 125
            assert len(target)==count
            item=dict(source=run.name,app_files=count)
            if restore:
                assert stock==target and js[:-3]==paths(kind,'install-applied')
                _,marker=observe(js[:-2],expected(kind),True)
                assert marker==receipt['synthetic_marker']
                item['fixture']=marker
            for phase,chain in [('applied',js[:-1]),('cold',js)]:
                p=chain[-1][0].parent
                check=check_step(p,chain,target,prior,phase)
                original=receipt[p.name].copy()
                disk=original.pop('raw')
                assert check==original and check['settings_count']==18
                assert check['changed_from_user_snapshot']==['/drfish/ergpsres.log']
                assert disk['members']==count and disk==receipt[label+'-applied']['raw']
                if phase=='applied':
                    check['available_ram_B']=numeric(p,'progress.jsonl','guest_available_bytes')
                    item.update(volume_sha256=disk['volume_sha256'],
                                rbmedia_breaks=disk['resources']['/application/av/rbmedia_lit.gcf']['breaks'])
                else:
                    check['free_store_B']=numeric(p,'root-store.jsonl','root_store_free_bytes')
                item[phase]=check
                print(run.name,p.name,check['app_count'],flush=True)
            out[kind+'_'+label]=item
    return out


if __name__=='__main__':
    raw=(json.dumps(verify(),indent=2)+'\n').encode()
    dest=DOC/'oasis88/cycle88.json'
    if dest.exists():
        assert dest.read_bytes()==raw
    else:
        with dest.open('xb') as stream:
            stream.write(raw)
    print('PASS',sha256(raw).hexdigest())

"""Read back the local HOLD bundles. Derive pinned, edition-specific APP expectations."""
import json
from hashlib import sha256
from oasis88_package import directory, PROFILES, OWNED, PARTNERS, PINS, lab, DOC, digest, check_ini, TARGET
from gates45_check import baseline
from gates45_package import members
from oasis86_recovery import fault_matrix
from build_gd13my_bench_metadata import verify_inventory


def audit():
    ref=baseline()
    stock=ref['stock_app']
    data={}
    for key in PROFILES:
        p=directory(key)
        manifest,installed=PINS[key]
        assert digest(p/'installed.json')==installed
        lab.MANIFEST[p]=manifest
        with lab.bind(p,manifest):
            lab.verify_stage(p)
            model=p/'USB/GD13MY'
            check_ini(model/'install.ini',key not in PARTNERS)
            meta={n:(model/n).read_bytes() for n in ('install.ini','install.crc')}
            meta['i30_2013.ver']=(model.parent/'i30_2013.ver').read_bytes()
            verify_inventory(lab.OEM,model,meta)
            files=members(p/'USB')
        installed_files=dict(files)
        if key in ('base','retain118'):
            assert TARGET not in files
            installed_files[TARGET]=stock[TARGET]
        assert {k:v['sha256'] for k,v in installed_files.items()}==json.loads((p/'installed.json').read_bytes())
        assert all(v['bytes']>0 for v in installed_files.values())
        if key in PARTNERS:
            assert installed_files.keys()-stock.keys()==OWNED and len(installed_files)==125
            assert (installed_files[TARGET]==stock[TARGET])==(key=='base')
            before=stock
            removed=set()
        else:
            assert installed_files==stock
            before=data[next(k for k in PARTNERS if PARTNERS[k]==key)]['inventory']
            removed=OWNED
        total=sum(v['bytes'] for v in installed_files.values())
        data[key]=dict(manifest=manifest,installed=installed,members=len(files),bytes=total,
                       archive_bytes=sum((model/n).stat().st_size for n in ('APP.hdr','APP.spd.000')),
                       cases=fault_matrix(before,installed_files,files,removed),
                       changed_from_a009=sorted(n for n,v in installed_files.items() if ref['a009_app'].get(n)!=v),
                       inventory=installed_files)
        print(key,len(files),total,data[key]['cases'],flush=True)
    assert all(data['base']['inventory'][p]==data['enhanced']['inventory'][p] for p in OWNED)
    return data


if __name__=='__main__':
    if not __debug__: raise ValueError('assertions required')
    payload=(json.dumps(audit(),sort_keys=True,indent=2)+'\n').encode()
    path=DOC/'oasis88/profiles.json'
    if path.exists():
        assert path.read_bytes()==payload
    else:
        with path.open('xb') as f: f.write(payload)
    print('profiles',sha256(payload).hexdigest())

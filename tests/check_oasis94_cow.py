"""Exact R16.1 file set on a volatile copy of the R15 menu install. Never a menu receipt."""
from hashlib import sha256
import json
from check_oasis93_stage import HOME
from check_a011_r14 import NAV
from check175_budget import UI

CANDIDATE=HOME.parent/'astra94/panel-47ce7fdb.pc'
PERSIST='47ce7fdb31bf6702c3d96a9f7901e7690fca57196c2289ca17c5a6e21237e806'
INVENTORY='20d40de355cd654001c604553964e4caf133dd106aaf6897411e210b462ab637'
KEY='Ram94Persist26'


def expected():
    return dict(mode='R16.1-ram-only',source=UI,result=PERSIST,installed_inventory=INVENTORY,
                extra_sectors=3,untouched=125,normal_install=False)


def check_meta(meta,folder):
    assert folder==HOME.parent/'astra92'/('rear96'+KEY)/('compare89sync'+KEY)
    assert meta['profile']=='a011r15-enhanced' and meta['files']==126
    assert meta['mode']=='original' and meta['physical'] is False and meta['layout_proof']==expected()


def overlay(image,parts,sectors,app):
    from check89_layout import describe
    from check89_live import mount,read_files
    from check_oasis93_side import SIDE,MEDIA
    assert __debug__ and app[NAV].hex()==UI and app[SIDE].hex()==MEDIA
    assert CANDIDATE.resolve(strict=True)==CANDIDATE
    data=CANDIDATE.read_bytes()
    assert sha256(data).hexdigest()==PERSIST and len(data)==6207488
    target=app|{NAV:bytes.fromhex(PERSIST)}
    pin=json.dumps({k:v.hex() for k,v in target.items()},sort_keys=True,indent=2).encode()
    assert len(target)==126 and sha256(pin).hexdigest()==INVENTORY
    def chain(fs,name):
        return list(fs.fs.get_cluster_chain(fs._get_dir_entry(name).get_cluster()))
    with mount(image,parts,sectors,0) as fs:
        assert read_files(fs)==app
        names={s.casefold():s for s in fs.walk.files('/')}
        path=names[NAV]
        before=chain(fs,path)
        resource=describe(fs)[0]
        side=chain(fs,names[SIDE])
    copy=sectors.copy()
    with mount(image,parts,copy,0,True) as fs:
        with fs.openbin(path,'r+') as f:assert f.write(data)==len(data)
    with mount(image,parts,copy,0) as fs:
        assert read_files(fs)==target and describe(fs)[0]==resource
        assert chain(fs,names[SIDE])==side
        grown=chain(fs,path)
        assert grown[:-3]==before and len(set(grown))==len(grown)==len(data)//512
    sectors.update(copy)
    return expected(),target

"""Cross-check the existing A009 retained return against APP-return45 without installing."""
from pathlib import Path
import json
from gates45_package import members,config,changes,derive,host_files,META,verify_inventory,RB
from gates45_check import baseline
from oasis40_cycle import lab,FOLLOW_RESTORE,FOLLOW_ROOT


def compare():
    assert __debug__
    data=baseline()
    files=data['rollback']
    stock=data['stock_app']
    back=lab.BACK
    with lab.bind(back,lab.MANIFEST[back]) as check:
        root=back/'USB'
        paths=host_files(root)
        profile=json.loads((back/'manifest.json').read_bytes())['files']
        diff=changes(files,profile)
        assert set(diff)=={'gd13my/app.hdr','gd13my/app.spd.000','gd13my/install.crc','i30_2013.ver'}
        derived=derive(lab.OEM,root/'GD13MY',retained_return=True)
        assert {Path(k).name:paths[k].read_bytes() for k in META}==derived
        verify_inventory(lab.OEM,root/'GD13MY',derived)
        config(paths['gd13my/install.ini'],True)
        entries=members(root)
        assert len(entries)==118 and RB not in entries and entries|{RB:stock[RB]}==stock
        check()
    for name,pin in zip(('prepared','applied','cold'),FOLLOW_RESTORE,strict=True):
        assert lab.file_hash(FOLLOW_ROOT/('cycle-A009/restore-'+name)/'writes.bin')==pin
    return dict(manifest=lab.MANIFEST[back],ini=profile['gd13my/install.ini'],
                delta_from_return45=diff,stock_files_in_archive=len(entries),
                retained={RB:stock[RB]},prior_restore=list(FOLLOW_RESTORE))


if __name__=='__main__':
    if not __debug__:raise ValueError()
    print(json.dumps(compare(),indent=2))

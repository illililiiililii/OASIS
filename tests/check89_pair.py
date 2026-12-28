"""Build a matched, strictly preconditioned 12/6 pair in a closed PC workspace."""
from hashlib import sha256
import json
from check89_factory import build, NAV, GCF, LCS, RSC, DOC
from check89_minimal import AFTER, SHORT, DEST
from oasis89_basic import stock_consent
from oasis89_delta import (_select, CHANGES, OWNED, MANAGER, BASE89, OFFICIAL, OEM, read, directory,
                           hashes, app_files, identify, digest, subset, HOME)

CHANGED=CHANGES-{LCS,RSC}


def pair():
    if not __debug__:raise ValueError('assertions required')
    original=read(OEM/'GD13MY',OFFICIAL)
    prev=read(directory('base')/'USB/GD13MY',BASE89)
    delta=read(DEST/'USB/GD13MY',SHORT)
    assert digest(DEST/'installed.json')==AFTER
    installed=json.loads((DEST/'installed.json').read_bytes())
    def manager(part):
        one,=[v for n,v in app_files(*part) if n.casefold()==MANAGER]
        return one
    assert identify(subset(prev,stock_consent(manager(original),manager(prev))))==SHORT
    stock=hashes(original)
    assert len(stock)==119 and stock|hashes(delta)==installed
    base,swap=build()
    record=json.loads((DOC/'oasis89/factory89arm.json').read_bytes())
    for step,items in (('before',base),('after',swap)):
        assert record[step]=={k:[len(v),sha256(v).hexdigest()] for k,v in items.items()}
    changed={k:sha256(v).hexdigest() for k,v in swap.items()}
    candidate=installed|changed
    assert len(candidate)==125 and {k for k in stock if candidate[k]!=stock[k]}==CHANGED
    partial=_select(delta,CHANGED|OWNED,{k:swap[k] for k in (NAV,GCF)})
    undo=_select(original,CHANGED,{})
    assert set(hashes(partial))==CHANGED|OWNED and stock|hashes(partial)==candidate
    assert set(hashes(undo))==CHANGED and {k:v for k,v in (candidate|hashes(undo)).items()
                                          if k not in OWNED}==stock
    return ((partial,candidate),(undo,stock))


ARCHIVES=(('11a44cf74e4e0c1d979889e1fa55f93d1e82452fa63ad862eed91f551c15309f',
           'a086afa2daf6015cff46f1e772f11a370e6c9fb41073b05077c06de1677b37bb'),
          ('ee1b0745ba1dd6d43cdd21bc68463c94a567a39c246d79a257ee47aabd76a658',
           'af27acdb3db62c03e87182d0c1d9db25835c5c743340898d756e832098511515'))
FOLDERS=tuple(HOME/('A010-factory'+n+'pc-PC-HOLD') for n in ('12','6'))


def stage(*,enhanced=False):
    if enhanced=='priority':
        from check89_priority import UP,PIN,only_install
        pins,folders,recipe,undo=(PIN,),(UP,),only_install,None
    elif enhanced=='compact':
        from check89_slim import UP,PIN,only_install
        pins,folders,recipe,undo=(PIN,),(UP,),only_install,None
    elif enhanced:
        from check89_candidate import ARCHIVES as pins, FOLDERS as folders, partial as recipe
        undo='select12pc'
    else:
        pins,folders,recipe,undo=ARCHIVES,FOLDERS,pair,'factory6pc'
    from oasis88_package import (ARCHIVE_NAMES, stage_install, inventory, verify_copy,
                                 disk_usage, derive, check_ini, load)
    for dest in folders:
        if (not __debug__ or dest.resolve()!=dest or dest.exists() or
                disk_usage(HOME).free<=15<<30):raise ValueError('fresh private workspace required')
    source=inventory(OEM)
    for i,(archive,expected) in enumerate(recipe()):
        dest=folders[i]
        assert identify(archive)==pins[i] and disk_usage(HOME).free>14<<30
        dest.mkdir()
        out=dest/'archive'
        out.mkdir()
        for name,blob in zip(ARCHIVE_NAMES,archive,strict=True):
            (out/name).write_bytes(blob)
        opts={'a010_return':undo if i else None}
        for name,blob in derive(OEM,out,**opts).items():
            (out/name).write_bytes(blob)
        check_ini(out/'install.ini',bool(i))
        usb=dest/'USB'
        usb.mkdir()
        report=stage_install(usb,OEM,source,out,dest,pc_maps88=directory('full119')/'USB/COMMON',**opts)
        assert len(report)==verify_copy(usb,report)==44
        assert identify(load(usb/'GD13MY'))==pins[i]
        for key,value in [('manifest',dict(files=report)),('installed',expected)]:
            with (dest/(key+'.json')).open('xb') as f:
                f.write(json.dumps(value,sort_keys=True,indent=2).encode())
        print(i,[digest(dest/(n+'.json')) for n in ('manifest','installed')],flush=True)


if __name__=='__main__':
    import sys
    if sys.argv[1:]==['--pc-pair']:stage()
    elif not sys.argv[1:]:
        for p,manifest in pair():
            print(identify(p),list(map(len,p)),len(manifest))
    else:raise ValueError('no arbitrary source, profile or output')

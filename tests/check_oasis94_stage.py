"""Fixed PC-only R16 CE pair. No physical output, external directory or device option."""
import json,sys
from check_oasis94_build import UP,BACK,RUN,PANEL,VERSION,NAV,DRIVER,PIN,build,identify
from check_oasis93_stage import (HOME,OEM,OFFICIAL,inventory,directory,ARCHIVE_NAMES,derive,
                                 stage_install,verify_copy,create,check_tree,read,hashes,OWN)
from check_oasis93_stage import PINS as ORIGINAL,receipt as prior

PINS=[('eb0a52f8a6e80e630519ddd27ee08cab16ba29c60a6acdf6d16cee4b4969adbe',
       'ed263a9890ed3a20a240c6e6321be4f0e368fc512117628a93cdc128fedd0452'), ORIGINAL[1]]


def receipt():
    return prior()|dict(version=VERSION,rollback=BACK.name,pins=['8de9b2ac1cad52c12b14e3c9441c21aba2b5f317754bee48a8e7fee51ac13ee5','20d40de355cd654001c604553964e4caf133dd106aaf6897411e210b462ab637'])


def readback():
    return checked(UP,BACK,receipt,PANEL)


def checked(UP,BACK,receipt,PANEL):
    stock=hashes(read(OEM/'GD13MY',OFFICIAL))
    up,pins=check_tree(UP)
    back,undo=check_tree(BACK)
    data=receipt()
    assert pins==data['pins'] and undo==data['rollback_pins']
    target=stock|up
    assert len(stock)==119 and len(target)==126 and len(back)==11 and len(up)==18
    assert up[NAV]==PANEL and up[DRIVER]==PIN
    assert target==json.loads((UP/'installed.json').read_bytes())
    assert stock==json.loads((BACK/'installed.json').read_bytes())
    assert set(target)-set(stock)==OWN and set(up)-OWN==set(back)
    assert {k:v for k,v in (target|back).items() if k not in OWN}==stock
    return stock,target,data


def stage():
    return stage_pair(UP,BACK,RUN,build,PINS,receipt,'r16side11pc')


def stage_pair(UP,BACK,RUN,build,PINS,receipt,rollback,*,resume_install=False):
    if not __debug__ or UP.exists()!=resume_install or RUN.exists():
        raise ValueError('empty fixed workspace required')
    if BACK.exists():
        # An already staged rollback can only be reused byte-for-byte.
        _,checked=check_tree(BACK)
        if checked!=receipt()['rollback_pins']:raise ValueError('rollback differs')
    install,undo,stock,target,capacity=build()
    assert [identify(install),identify(undo)]==PINS
    assert capacity=={'install':{'peak':323427,'margin':4251},'restore':{'peak':323402,'margin':4276}}
    if resume_install:
        checked_delta,checked_pins=check_tree(UP)
        assert checked_pins==receipt()['pins'] and checked_delta==hashes(install)
        assert stock|checked_delta==target and not BACK.exists()
    sources=inventory(OEM)
    refs=directory('full119')/'USB/COMMON'
    for root,pair,expected in [(UP,install,target),(BACK,undo,stock)]:
        if root==UP and resume_install:continue
        if root==BACK and BACK.exists():
            assert hashes(read(BACK/'USB/GD13MY',PINS[1]))==hashes(pair)
            continue
        create(root)
        files=root/'archive'
        files.mkdir()
        for name,value in zip(ARCHIVE_NAMES,pair,strict=True):
            (files/name).write_bytes(value)
        opts=dict(a010_return=rollback if root==BACK else None)
        for name,value in derive(OEM,files,**opts).items():
            (files/name).write_bytes(value)
        usb=root/'USB'
        usb.mkdir()
        info=stage_install(usb,OEM,sources,files,root,pc_maps88=refs,**opts)
        assert len(info)==verify_copy(usb,info)==44
        for name,value in [('installed',expected),('manifest',{'files':info})]:
            with (root/(name+'.json')).open('xb') as out:
                out.write(json.dumps(value,sort_keys=True,indent=2).encode())
        delta,pins=check_tree(root)
        assert stock|delta==expected and pins==receipt()['pins' if root==UP else 'rollback_pins']
        print(root.name,pins,flush=True)


if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in ([],['--stage-pc-hold']):raise ValueError('PC only')
    if sys.argv[1:]:
        stage()
        print(readback()[-1])
    else:print(readback()[-1])

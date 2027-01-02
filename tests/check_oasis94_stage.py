"""Fixed PC-only R16 CE pair. No physical output, external directory or device option."""
import json,sys
from check_oasis94_build import UP,BACK,RUN,PANEL,VERSION,NAV,DRIVER,PIN,build,identify
from check_oasis93_stage import (HOME,OEM,OFFICIAL,inventory,directory,ARCHIVE_NAMES,derive,
                                 stage_install,verify_copy,create,check_tree,read,hashes,OWN)
from check_oasis93_stage import PINS as ORIGINAL,receipt as prior

PINS=[('ff3157821f5b6b5aafef0b26b53a883b3afe2fc527e028edf3a9e8891d7eb0e0',
       'ceb9e9415e7b9bbedc2b4c8db9fc871333556c387918feb150fc04a12e64eed2'), ORIGINAL[1]]


def receipt():
    return prior()|dict(version=VERSION,rollback=BACK.name,pins=['103321a57de6dc809b9d89634dc907f04a6d81f9f606ff5e80e13e2d0be27e40','89b7ef7379f1985abd29f97cf775c0b8ee73c51c39808804e73a278d2a70136b'])


def readback():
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
    if not __debug__ or any(root.exists() for root in (UP,BACK,RUN)):
        raise ValueError('empty R16 workspace required')
    install,undo,stock,target,capacity=build()
    assert [identify(install),identify(undo)]==PINS
    assert capacity=={'install':{'peak':323427,'margin':4251},'restore':{'peak':323402,'margin':4276}}
    sources=inventory(OEM)
    refs=directory('full119')/'USB/COMMON'
    for root,pair,expected in [(UP,install,target),(BACK,undo,stock)]:
        create(root)
        files=root/'archive'
        files.mkdir()
        for name,value in zip(ARCHIVE_NAMES,pair,strict=True):
            (files/name).write_bytes(value)
        opts=dict(a010_return='r16side11pc' if root==BACK else None)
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
    if sys.argv[1:]:stage()
    else:print(readback()[-1])

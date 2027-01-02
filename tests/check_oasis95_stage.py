"""R17 integrates the R16.2 panel. Only matched private PC staging is supported."""
import json,sys
from hashlib import sha256
from check_oasis93_stage import HOME, OEM, OFFICIAL, check_tree, read, hashes, OWN
from check_oasis94_stage import PINS as PRIOR, receipt as previous, readback as prior, NAV, DRIVER, PIN
from check_oasis93_side import identify, sizes, budget, TARGET
from check108_profile import build_profile

VERSION='A011-R17'
UP=HOME/(VERSION+'-enhanced-PC-HOLD')
BACK=HOME/(VERSION+'-restore11-PC-HOLD')
RUN=HOME/(VERSION+'-enhanced-cycle1')
PANEL='a21a3ff6f76e7b5d2e1743403c0480ed8c6434a6cf53ea6e50c62ca9c8d0594f'
PINS=[('7a457eebd86d3bbf0ecb542fc998394c41d0da28c277c28abe5d3c16534f13b9',
       '1761513f2a6c859b718a5586843c174cd6647d34d37fb45c66f9085f333ccbb3'),PRIOR[1]]


def receipt():
    return previous()|dict(version=VERSION,rollback=BACK.name,pins=[
        'aeaf2de056fe9bf8d9f5132ec3e66d8600a429f034ca0fd3d7cb62ef3365aebb',
        'ba4d7d8f63d5cd555234ea90dc794e184f9422adf6a0f4c6d7175e2311589b67'])


def build():
    from check_oasis94_stage import BACK as undo16
    stock,old,_=prior()
    archive=HOME.parent/'astra94/R16.2-PC-APP-only'
    assert archive.resolve(strict=True)==archive
    install=read(archive,PINS[0])
    undo=read(undo16/'USB/GD13MY',PINS[1])
    assert [identify(install),identify(undo)]==PINS
    delta=hashes(install)
    image=build_profile(67)
    assert len(image)==6207488 and sha256(image).hexdigest()==delta[NAV]==PANEL
    assert '웰컴 · 굿바이 소리'.encode('utf-16le') not in image
    target=stock|delta
    assert target==old|{NAV:PANEL} and old[NAV]!=PANEL and target[DRIVER]==PIN
    assert len(delta)==18 and TARGET not in delta and set(delta)==set(hashes(undo))|OWN
    assert {k:v for k,v in (target|hashes(undo)).items() if k not in OWN}==stock
    base=sizes(read(OEM/'GD13MY',OFFICIAL))
    write=sizes(install)
    live={k:v for k,v in (base|write).items() if k not in OWN}
    assert sum(write[k] for k in OWN)==receipt()['owned_clusters']
    return install,undo,stock,target,dict(install=budget(base,write),restore=budget(live,sizes(undo)))


def readback():
    from check_oasis94_stage import checked
    return checked(UP,BACK,receipt,PANEL)


if __name__=='__main__':
    from check_oasis94_stage import stage_pair
    if not __debug__ or sys.argv[1:] not in ([],['--stage-pc-hold'],['--resume-verified-install']):raise ValueError('PC only')
    if sys.argv[1:]:
        stage_pair(UP,BACK,RUN,build,PINS,receipt,'r17side11pc',
                   resume_install=sys.argv[1]=='--resume-verified-install')
    print(json.dumps(readback()[-1]))

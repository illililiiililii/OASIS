"""PC52 camera controls. One disconnected volatile CE overlay per full run."""
from hashlib import sha256
import sys

from check89_layout import TARGET,describe,hot,MEDIA95
from check89_live import chain,lab,config,mount,PREF,read_files,read_sectors,v
from check89_renderer import install,NAV,STATUS_PIN
from check89_sync import STATUS93,main
from oasis89_hot import REORDERED89,SOURCE89

BOOT='9608dcb4b2f7ef07562099a13a85a05b79a9dbe1b11ad223ff96998b3e309a4d'
PINS={'original':SOURCE89,'hot':REORDERED89,'boot':BOOT,'media95':MEDIA95}


def overlay(image,parts,sectors,app,mode,proof):
    if not __debug__ or mode not in PINS or len(app)!=125 or app[TARGET].hex()!=PINS[mode]:
        raise ValueError('expected PC52 enhanced camera fixture')
    if mode=='original':
        assert proof is None
        proof=dict(mode=mode,source=SOURCE89,result=SOURCE89,sectors=0,untouched=len(app))
    else:
        assert proof['mode']==mode and proof['source']==SOURCE89 and proof['result']==PINS[mode]
        assert proof['sectors']>0 and proof['untouched']==124
    assert sha256(config(image,parts,sectors)).hexdigest()==PREF
    installed=install(image,parts,sectors,app,profile=52)
    assert installed['physical'] is False and installed['trial']==STATUS_PIN
    return proof|dict(renderer=installed),app|{NAV:bytes.fromhex(STATUS_PIN)}


def preflight():
    if not __debug__ or lab.disk_usage(lab.WORK).free<11<<30:
        raise ValueError('isolated disk and checks required')
    journals,app=chain('enhanced')
    with lab.hold(lab.STOCK,lab.MEDIA,journals),lab.MEDIA.open('rb') as media,lab.STOCK.open('rb') as stock:
        image=v.AppPartitionOverlay(media,stock)
        parts,seed=read_sectors(image,journals)
        with mount(image,parts,seed,0) as fs:
            assert read_files(fs)==app
            rb=describe(fs)
        original=None
        for mode in PINS:
            if mode=='original':
                sectors,proof,files=seed.copy(),None,app
            else:
                sectors,proof,files=hot(image,parts,seed,app,mode=mode)
            proof,files=overlay(image,parts,sectors,files,mode,proof)
            with mount(image,parts,sectors,0) as fs:
                assert read_files(fs)==files and describe(fs)==rb
            assert files==app|{NAV:bytes.fromhex(STATUS_PIN),TARGET:bytes.fromhex(PINS[mode])}
            assert sha256(config(image,parts,sectors)).hexdigest()==PREF
            if original is None:
                original=sectors
            else:
                # Only the resource's data sectors may differ. The PC52
                # append uses the same seven clusters in every control.
                from check89_layout import DATA
                first=parts[0]['lba'][0]+DATA-2
                allowed={first+c for c in rb[0]}
                changed={s for s in original.keys()|sectors.keys() if original.get(s)!=sectors.get(s)}
                assert changed<=allowed and len(changed)==proof['sectors']
            print(mode,proof['sectors'],len(files),flush=True)
            del sectors
        with mount(image,parts,seed,0) as fs:
            assert read_files(fs)==app and describe(fs)==rb


if __name__=='__main__':
    label,=sys.argv[1:]
    if label=='preflight':
        preflight()
    elif label in STATUS93:
        main(label)
    else:
        raise ValueError('unknown PC52 trace')

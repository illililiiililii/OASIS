"""In-memory selective .061 inventory rehearsal. No installation or output tree."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from check101_select import (REPLACED, OWNED, TARGET, OEM, OFFICIAL, read, hashes, app_files,
                             load, digest, charge, sizes, archive, _stream_table, PINS,
                             directory, FLOOR, LIMIT, STOCK, SOURCE89)
from check89_minimal import DEST, SHORT, CHANGES, MANIFEST, AFTER, verify
from check158_device import ROOT, build
from oasis91_runtime import review_sw, SYMBOLS, require_sw

DOC = ROOT/'docs/research/gd13my-hardware-acceleration/oasis91'
LIMITED = LIMIT-2-FLOOR


def budget(have, changes):
    try:
        peak = charge(have, changes)
    except ValueError as e:
        assert len(e.args)==2 and e.args[0]=='original FAT budget exceeded'
        peak = e.args[1]
        assert peak>LIMITED
    return dict(peak=peak,margin=LIMITED-peak)


def simulate(profile,work,original,stock):
    enhanced = profile=='enhanced'
    assert enhanced or profile=='base'
    root=directory(profile)
    assert root.resolve()==root
    assert tuple(digest(root/n) for n in ('manifest.json','installed.json'))==PINS[profile]
    full=json.loads((root/'installed.json').read_bytes())
    assert len(stock)==119 and stock[TARGET]==STOCK and len(full)==125 and full.keys()-stock.keys()==OWNED
    if enhanced:
        container=load(root/'USB/GD13MY')
        assert hashes(container)==full and full[TARGET]==SOURCE89
        keep=REPLACED-{TARGET}
        expected=full|{TARGET:STOCK}
        baseline=json.loads((DOC/'rear101-select.json').read_bytes())
    else:
        assert DEST.resolve()==DEST
        assert tuple(digest(DEST/n) for n in ('manifest.json','installed.json'))==(MANIFEST,AFTER)
        container=read(DEST/'USB/GD13MY',SHORT)
        keep=CHANGES
        expected=json.loads((DEST/'installed.json').read_bytes())
        verify(hashes(container),expected,stock,full)
    assert {k for k in stock if stock[k]!=expected[k]}==keep
    selection=keep|OWNED
    before=_stream_table(container,selection,{})
    back=_stream_table(original,keep,{})
    assert stock|hashes(before)==expected and hashes(back)=={k:stock[k] for k in keep}
    if enhanced:
        for pair,k in ((before,'install'),(back,'rollback')):
            assert json.loads(json.dumps(archive(pair)))==baseline[k]
    # Temporary ABI builds only, no identity material and no PC panel.
    reference='wave168-device.json' if enhanced else 'camera162-device.json'
    pins=json.loads((DOC/reference).read_bytes())['files']
    files,_,_,cases=build(work, False, route_status=enhanced)
    assert files==pins and len(cases)==26 and len(files)==3
    patches={}
    for name,meta in files.items():
        blob=(work/'out'/name).read_bytes()
        assert len(blob)==meta['bytes'] and sha256(blob).hexdigest()==meta['sha256']
        patches['/application/navi/'+name]=blob
    assert patches.keys()<OWNED
    forward=_stream_table(container,selection,patches)
    changes=hashes(forward)
    assert changes.keys()==selection and TARGET not in changes and TARGET not in keep
    modules={k.rsplit('/',1)[1].lower():blob for k,blob in app_files(*forward) if k.casefold() in OWNED}
    providers={k:modules[k] for k in SYMBOLS}
    prior_driver,=[b for k,b in app_files(*before) if k.casefold()=='/application/navi/i30usb.dll']
    assert require_sw(prior_driver,providers)['required']==9
    codec_check=review_sw(modules['i30usb.dll'],providers)
    assert not codec_check['matched'] and codec_check['missing']
    installed=stock|changes
    assert installed==expected|{p:sha256(b).hexdigest() for p,b in patches.items()}
    assert installed.keys()==expected.keys() and installed[TARGET]==stock[TARGET]
    assert {k:v for k,v in (installed|hashes(back)).items() if k not in OWNED}==stock
    old,prior,update,restore=map(sizes,(original,before,forward,back))
    present=old|update
    retained={k:v for k,v in present.items() if k not in OWNED}
    assert len(present)==125 and len(retained)==119 and len(update)==len(keep)+6
    assert all(present[k]==old[k] for k in stock if k not in keep)
    report=dict(install=budget(old,update),before_release=budget(present,{}),
                no_release=budget(present,restore),conditional_restore=budget(retained,restore))
    if enhanced:
        assert budget(old|prior,restore)['peak']==baseline['no_release_peak']
    return dict(reference=reference,codec_check=codec_check,rewritten=[len(update),len(restore)],
                retained=len(stock.keys()-selection),media_untouched=True,
                installed_inventory=len(installed),restored_inventory=len(stock),
                old_bytes=sum(map(len,before)),install=archive(forward),rollback=archive(back),
                changed_clusters={k.rsplit('/',1)[1]:[prior[k],update[k]] for k in sorted(patches)},
                stages=report,release_proven=False,admission=False)


def run():
    if not __debug__:
        raise ValueError('checks required')
    original=read(OEM/'GD13MY',OFFICIAL)
    stock=hashes(original)
    with TemporaryDirectory() as folder:
        return dict(physical=False,installed=False,virtual_ce=False,release=False,limit=LIMITED,
                    archive_only=True,identity_bound=False,atlas_included=False,
                    profiles={k:simulate(k,Path(folder)/k,original,stock) for k in ('base','enhanced')})


if __name__=='__main__':
    print(json.dumps(run(),indent=2))

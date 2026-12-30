"""Selective archive size/rollback rehearsal only. Never persist an install image or lab identity."""
from hashlib import sha256
import json
from check169_inventory import (read,OEM,OFFICIAL,hashes,load,directory,digest,PINS,TARGET,
                                 REPLACED,OWNED,STOCK,SOURCE89,DEST,MANIFEST,AFTER,SHORT,
                                 verify,CHANGES,_stream_table,app_files,SYMBOLS,require_sw,
                                 budget,sizes,archive,LIMITED)
from check172_build import DIR,PIN
from check172_route import NEW
from check89_renderer import FOOTER,NAV
from oasis91_runtime import interface

AAC='/application/navi/i30lc50.dll'
UI='a89b543d6bd077a197dfa5cb1d70494de752076f1950e40b960b516ff93bb058'


def model(enhanced,original,stock):
    profile='enhanced' if enhanced else 'base'
    root=directory(profile)
    assert root.resolve()==root
    assert tuple(digest(root/n) for n in ('manifest.json','installed.json'))==PINS[profile]
    full=json.loads((root/'installed.json').read_bytes())
    assert len(stock)==119 and len(full)==125 and full.keys()-stock.keys()==OWNED
    assert full[AAC]==PIN and stock[TARGET]==STOCK
    if enhanced:
        source=load(root/'USB/GD13MY')
        assert hashes(source)==full and full[TARGET]==SOURCE89
        keep=REPLACED-{TARGET}
        expected=full|{TARGET:STOCK}
    else:
        assert DEST.resolve()==DEST and tuple(digest(DEST/n) for n in ('manifest.json','installed.json'))==(MANIFEST,AFTER)
        source=read(DEST/'USB/GD13MY',SHORT)
        keep=CHANGES
        expected=json.loads((DEST/'installed.json').read_bytes())
        verify(hashes(source),expected,stock,full)
    selected=keep|OWNED
    before=_stream_table(source,selected,{})
    back=_stream_table(original,keep,{})
    assert stock|hashes(before)==expected and {k for k in stock if expected[k]!=stock[k]}==keep
    prior={k.rsplit('/',1)[1].lower():b for k,b in app_files(*before) if k.casefold() in OWNED}
    assert require_sw(prior['i30usb.dll'],{k:prior[k] for k in SYMBOLS})['required']==9
    aac=(DIR/'i30lc50.dll').read_bytes()
    assert sha256(aac).hexdigest()==NEW
    interface(aac,SYMBOLS['i30lc50.dll'])
    patches={AAC:aac}
    if enhanced:
        # No FAT comparison trailer in the archive size measurement.
        padded=FOOTER[0].read_bytes()
        assert sha256(padded).hexdigest()==FOOTER[1] and NAV in keep
        raw=padded[:6205952]
        assert not any(padded[len(raw):]) and sha256(raw).hexdigest()==UI
        patches[NAV]=raw
    pair=_stream_table(source,selected,patches)
    changed=hashes(pair)
    assert changed.keys()==selected and TARGET not in selected
    assert {k for k in changed if changed[k]!=expected[k]}==patches.keys()
    assert all(changed[k]==sha256(b).hexdigest() for k,b in patches.items())
    installed=stock|changed
    assert len(installed)==125 and installed[TARGET]==STOCK
    assert hashes(back)=={k:stock[k] for k in keep}
    assert {k:v for k,v in (installed|hashes(back)).items() if k not in OWNED}==stock
    old,prior,update,restore=map(sizes,(original,before,pair,back))
    present=old|update
    retained={k:v for k,v in present.items() if k not in OWNED}
    return dict(updated={k:[prior[k],update[k]] for k in patches},rewritten=[len(update),len(restore)],
                archive_delta=sum(map(len,pair))-sum(map(len,before)),install=archive(pair),
                rollback=archive(back),installed=len(installed),restored=len(stock),media_retained=True,
                stages=dict(install=budget(old,update),before_release=budget(present,{}),
                            no_release=budget(present,restore),conditional_restore=budget(retained,restore)))


if __name__=='__main__':
    if not __debug__:
        raise ValueError('verified PC inventory required')
    original=read(OEM/'GD13MY',OFFICIAL)
    stock=hashes(original)
    print(json.dumps(dict(physical=False,installed=False,release=False,archive_only=True,
                          driver='unchanged A010 reference',limit=LIMITED,
                          base=model(False,original,stock),enhanced=model(True,original,stock)),indent=2))

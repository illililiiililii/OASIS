"""Copy small operator references to a fresh PC-only folder. Not a USB writer."""
import json
from pathlib import Path
from hashlib import sha256
import re
from oasis86_visit import template, PHASE
from oasis61_field import _local,_regular
from oasis77_field import WORK

DOC=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis86'
FILES=('FIELD.md','OPERATOR.md','RECOVERY.md','ENTRY.md','AAC.md','gate-details.png',
       'aac-details.png','shell.png','programs.png','device.png','options.png',
       'returned-map.png','returned-menu.png','info.png','packages.json','faults.json','aac.json',
       'guest.json','fm-map.png','fm-device.png','sw-details.png','returned-fm.png',
       'returned-rear.png','return86.json','front86.json','gate-result.png',
       'outage.json','outage-base.png','outage-nav.png','outage-manager.png',
       'outage-after-panel.png','outage-desktop.png','outage-programs.png','outage-shell.png')


def make(tag='Field86'):
    from oasis86_sheet import render
    if not re.fullmatch('Field86[a-z0-9]*',tag):
        raise ValueError('fresh local folder required')
    path=_local(WORK/'astra86')/tag
    path.mkdir()
    pins={}
    for p in [DOC/f for f in FILES]+[Path(__file__).with_name('Review-OASIS86.ps1')]:
        _regular(p)
        data=p.read_bytes()
        if p.suffix=='.md':
            # Preserve document links locally. Point historical cross-references
            # back at the read-only repository, not at sibling project folders.
            def link(match):
                source=(DOC/match[1]).resolve(strict=True)
                source.relative_to(DOC.parents[3])
                return ']('+source.as_uri()+')'
            text=re.sub(r'\]\((\.\./[^)]+)\)',link,data.decode('utf-8'))
            data=text.replace("astra86\\Field86'",f"astra86\\{tag}'").encode('utf-8-sig')
        destination=path/p.name
        with destination.open('xb') as out:
            if out.write(data)!=len(data):
                raise OSError('short copy')
        if destination.read_bytes()!=data:
            raise OSError('operator copy mismatch')
        pins[p.name]=sha256(data).hexdigest()
    page=path/'00-CHECK.html'
    rendered=render()
    with page.open('xb') as out:
        if out.write(rendered)!=len(rendered):
            raise OSError('worksheet copy')
    if page.read_bytes()!=rendered:
        raise OSError('worksheet verification')
    pins[page.name]=sha256(rendered).hexdigest()
    for stage in PHASE:
        doc=path/(stage+'.json')
        with doc.open('x',encoding='utf-8') as out:
            json.dump(template(stage),out,indent=2)
    for n,src in [('01-START.txt','FIELD.md'),('02-REVIEW.txt','OPERATOR.md')]:
        data=(path/src).read_bytes()
        with (path/n).open('xb') as out:
            out.write(data)
        pins[n]=sha256(data).hexdigest()
    with (path/'local-files.json').open('x',encoding='utf-8') as out:
        json.dump(pins,out,indent=2,sort_keys=True)
    return path


if __name__=='__main__':
    print(make())

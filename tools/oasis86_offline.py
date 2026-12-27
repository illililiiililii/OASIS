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
       'outage-after-panel.png','outage-desktop.png','outage-programs.png','outage-shell.png',
       'type1.png','type2.png','a009-menu.png','a009-type2.png','settings.json')


def contents(tag):
    from oasis86_sheet import render
    if not re.fullmatch('Field86[a-z0-9]*',tag):
        raise ValueError('fresh local folder required')
    copies={}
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
            data=text.replace("astra86\\Field86ready'",f"astra86\\{tag}'").encode('utf-8-sig')
        copies[p.name]=data
    copies['00-CHECK.html']=render()
    for stage in PHASE:
        copies[stage+'.json']=json.dumps(template(stage),indent=2).encode('ascii')
    for n,src in [('01-START.txt','FIELD.md'),('02-REVIEW.txt','OPERATOR.md')]:
        copies[n]=copies[src]
    pins={n:sha256(data).hexdigest() for n,data in copies.items()}
    copies['local-files.json']=json.dumps(pins,indent=2,sort_keys=True).encode('ascii')
    return copies


def verify(tag):
    # Never trust a new local-files.json supplied beside changed scripts.
    copies=contents(tag)
    path=_local(WORK/'astra86'/tag)
    if {p.name for p in path.iterdir()}!=set(copies):
        raise ValueError('unexpected operator file set')
    for name,data in copies.items():
        p=path/name
        if _regular(p).st_size!=len(data) or p.read_bytes()!=data:
            raise ValueError('operator file differs from PC reference: '+name)
    return len(copies)


def make(tag='Field86ready'):
    copies=contents(tag)
    path=_local(WORK/'astra86')/tag
    path.mkdir()
    for name,data in copies.items():
        destination=path/name
        with destination.open('xb') as out:
            if out.write(data)!=len(data):
                raise OSError('short copy')
    verify(tag)
    return path


if __name__=='__main__':
    print(make())

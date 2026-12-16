"""Check the stock installer API trace against every member of the staged APP."""
from pathlib import Path
import argparse
import json
from collections import Counter
from audit_gd13my_oem_app import ARCHIVE_NAMES, app_files


def verify(trace, archive, *, side=False):
    if not __debug__:
        raise ValueError('Assertions required')
    entries = [(p.casefold(),len(b)) for p,b in app_files(*[(archive/f).read_bytes() for f in ARCHIVE_NAMES])]
    rows=[json.loads(line) for line in trace.read_bytes().splitlines()]
    api=[r for r in rows if 'kind' in r]
    assert [r['api'] for r in api]==list(range(1,len(api)+1))
    assert not any(r['kind']=='missing' for r in api)
    created=[r for r in api if r['kind']=='create' and r['lr']=='0x1569c']
    assert [r['path'][6:].casefold() for r in created]==[p for p,_ in entries]
    counts=Counter()
    selected=[]
    for (path,length),create in zip(entries,created):
        index=create['api']
        prev=api[index-2]
        deleted=prev['kind']=='delete' and prev['lr']=='0x15658' and prev['path']==create['path']
        if deleted:
            counts['delete']+=1
        else:
            assert (side and path=='/application/navi/oasnavigui_lit.gcf') or path in ('/application/ucomh_new.exe', *('/application/navi/'+s for s in
                ('i30aa.exe','i30ddraw.dll','i30usb.dll','i30nav.dll')))
        writes=[]
        for event in api[index:]:
            if event['kind']=='create' and event['lr']=='0x14ca4':
                continue
            if event['kind']!='write' or event['lr']!='0x1c0d8':
                break
            writes.append(event['bytes'])
        counts['bytes']+=sum(writes)
        assert sum(writes)==length, (path,length,writes)
        if length<1024*1024:
            continue
        alloc=[r for r in rows if 'allocated' in r and index<=r['api']<=index+len(writes) and r['allocated']]
        freed=sum(r['freed'] for r in rows if 'freed' in r and r['api']==index-1)
        selected.append(dict(path=path,delete=index-1 if deleted else None,create=index,size=length,writes=len(writes),
                             freed=freed,allocated=sum(r['allocated'] for r in alloc),
                             first=alloc[0]['first'][0] if alloc else None,
                             last=alloc[-1]['last'][0] if alloc else None))
    return dict(members=len(entries),bytes=counts['bytes'],deleted=counts['delete'],large=selected)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('trace',type=Path)
    p.add_argument('archive',type=Path)
    a=p.parse_args()
    print(json.dumps(verify(a.trace,a.archive),indent=2))

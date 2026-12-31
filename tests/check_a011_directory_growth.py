"""Account for the extra allocation after an R12 or R13 menu cycle. Read-only."""
from hashlib import sha256
from io import BytesIO
import json
import sys

from av9_inventory import snapshot,PyFatBytesIOFS
from check_a011_cycle import ORDER,lab,read_disk,check
from check_a011_lineage import read_receipt,audit_start,verify_origin,R13_RETURN

COLD={
    'base':'f877e6c1aa3f84f46f1661526e898d39743adee4b2c2badcb2cd2b52aad0fa8a',
    'enhanced':'21d56970bf5bb673325e1e3405ca784e81328c24adb411a61a78b6683d13ba26',
}


def inventory(journals,stage,stock,target,expected=None):
    with lab.hold(lab.STOCK,lab.MEDIA,journals):
        disk=read_disk(journals)
    raw=snapshot(disk,stage,stock,target)
    if expected is not None:assert json.loads(json.dumps(raw))==expected
    assert disk[13]==1 and len(disk)==524288*512
    with PyFatBytesIOFS(BytesIO(disk)) as fs:
        counts={}
        for path in ['/']+list(fs.walk.dirs('/')):
            head=2 if path=='/' else fs._get_dir_entry(path).get_cluster()
            chain=list(fs.fs.get_cluster_chain(head))
            assert path.casefold() not in counts and chain
            counts[path.casefold()]=chain
        files=sum((fs._get_dir_entry(p).filesize+511)//512 for p in fs.walk.files('/'))
    size=sum(map(len,counts.values()))
    assert files+size==raw['owned']
    return dict(files=files,directories=size,owned=raw['owned'],members=raw['members']),counts


def quantify(rows):
    (before,start),(installed,during),(after,end)=rows
    assert start.keys()==during.keys()==end.keys()
    assert before['members']==after['members']==119 and installed['members']==125
    assert before['files']==after['files']
    changes={k:[start[k],during[k],end[k]] for k in sorted(start) if not start[k]==during[k]==end[k]}
    delta=sum(len(c)-len(a) for a,b,c in changes.values())
    assert after['owned']-before['owned']==delta==after['directories']-before['directories']
    return dict(seed=before,installed=installed,restored=after,changed_directories=changes,
                directory_delta_bytes=delta*512)


def run():
    if not __debug__ or sys.argv[1:] not in ([],['--r13'],['--r13','cycle2']):
        raise ValueError('pinned PC cycles only')
    version='A011-R13' if sys.argv[1:] else 'A011-R12'
    cycle='cycle2' if len(sys.argv)==3 else 'cycle1'
    pins={'enhanced':R13_RETURN} if sys.argv[1:] else COLD
    results={}
    seed=None
    original=None
    for profile,pin in pins.items():
        root,base,proof,initial=audit_start(profile,version,cycle)
        receipt,digest=read_receipt(root,'restore-cold',profile,version)
        verify_origin(receipt,proof)
        if proof:
            from check_a011_restore_receipt import summarize
            audit=summarize(profile,version,cycle)
            assert audit['receipt']==digest and audit['first_return']['receipt']==pin
        else:
            assert digest==pin
        stock,target=({p:bytes.fromhex(v) for p,v in mapping.items()} for mapping in check(profile,version))
        if seed is None:
            original=stock
            seed=inventory(base,'rollback' if proof else 'initial',stock,target,initial)
        assert original==stock
        rows=[seed]
        for side,label in [('install','apply'),('restore','rollback')]:
            phase=side+'-cold'
            row=receipt[phase]
            assert not row['overlay_sectors'][0] and row['raw']==receipt[side+'-applied']['raw']
            journals=base+[(root/p/'writes.bin',receipt[p]['pin']) for p in ORDER[:ORDER.index(phase)+1]]
            assert all(p.resolve(strict=True)==p for p,_ in journals)
            rows.append(inventory(journals,label,stock,target,row['raw']))
        results[profile]=quantify(rows)
    if cycle=='cycle2':
        assert results['enhanced']['directory_delta_bytes']==audit['allocation_delta']
        return dict(physical=False,cycle=2,version=version,receipts={'enhanced':digest},
                    first_return=proof,profiles=results,normal_menu=audit)
    return dict(physical=False,cycle=1,version=version,receipts=pins,profiles=results)


if __name__=='__main__':
    print(json.dumps(run(),indent=2))

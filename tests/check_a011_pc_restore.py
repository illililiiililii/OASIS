"""A011 PC-only independent rollback copies. Never select an external path."""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys

from check_a011_archive import member,reread
from check_a011_delivery import (ROOT,ROLES,HOME,R10,R11,R12,R13,CHECKSUMS,APP,record,review,inputs,
                                 _local,_regular)


def reserve(folder,remaining):
    if remaining<0 or shutil.disk_usage(folder).free < (16<<30)+remaining:
        raise ValueError('PC archive storage hold')


def stream(source,destination,key,expected):
    """Allow only authenticated source map aliases. Every output must stand alone."""
    _local(source.parent)
    _local(destination.parent)
    info=member(source,key,True)
    if info.st_size!=expected['bytes']:
        raise ValueError('source length changed')
    digest=sha256()
    with source.open('rb') as src,destination.open('xb') as dst:
        if not os.path.samestat(info,os.fstat(src.fileno())):
            raise ValueError('source replaced')
        copied=0
        while data:=src.read(1024*1024):
            copied+=len(data)
            if copied>info.st_size or dst.write(data)!=len(data):
                raise ValueError('unexpected write size')
            digest.update(data)
        dst.flush()
        os.fsync(dst.fileno())
        after=member(source,key,True)
        if (not os.path.samestat(after,info) or after.st_mtime_ns!=info.st_mtime_ns
                or copied!=info.st_size or digest.hexdigest()!=expected['sha256']):
            raise ValueError('source mismatch')
    if _regular(destination).st_size!=copied:
        raise ValueError('destination mismatch')


def verify(folder,specs):
    folder=_local(folder)
    if {p.name for p in folder.iterdir()}!=set(specs):
        raise ValueError('unexpected restore roles')
    report={}
    for edition,spec in specs.items():
        report[edition]=verify_role(_local(folder/edition),spec)
    return report


def verify_role(item,spec):
    _,files,listing,_=spec
    if {p.name for p in item.iterdir()}!={'USB',CHECKSUMS}:
        raise ValueError('unexpected archive member')
    inventory=item/CHECKSUMS
    if _regular(inventory).st_size!=len(listing) or inventory.read_bytes()!=listing:
        raise ValueError('wrong edition list')
    if reread(item/'USB',files)!=listing:
        raise ValueError('role payload mismatch')
    return dict(files=len(files),bytes=sum(x['bytes'] for x in files.values()),
                        list_sha256=sha256(listing).hexdigest())


def build(folder,specs):
    _local(folder.parent)
    # Leave headroom for directory records and any final NTFS clusters.
    left=sum(sum(v['bytes'] for v in files.values())+len(listing)
             for _,files,listing,_ in specs.values())+(8<<20)
    reserve(folder.parent,left)
    folder.mkdir()
    for edition,(src,files,listing,paths) in specs.items():
        dest=folder/edition
        dest.mkdir()
        usb=dest/'USB'
        usb.mkdir()
        if set(paths)!=set(files):
            raise ValueError('incomplete input list')
        for key,(path,pin) in paths.items():
            if (Path(path).is_absolute() or ':' in path or '\\' in path or
                    any(x in ('','.','..') for x in path.split('/')) or
                    path.casefold()!=key or pin!=files[key]['sha256']):
                raise ValueError('invalid path or hash')
            reserve(folder,left)
            target=usb/path
            target.parent.mkdir(exist_ok=True,parents=True)
            stream(src/path,target,key,files[key])
            left-=files[key]['bytes']
        with (dest/CHECKSUMS).open('xb') as out:
            out.write(listing)
            out.flush()
            os.fsync(out.fileno())
        left-=len(listing)
    reserve(folder,left)
    return verify(folder,specs)


def specifications(version=R10):
    if (not __debug__ or os.name!='nt' or
            _local(ROOT)!=Path(__file__).resolve().parents[2]/'Workspace/astra92/PC-Packages'):
        raise ValueError('fixed PC workspace required')
    if version not in (R10,R11,R12,R13):raise ValueError('pinned lists only')
    prior=review(r10=version==R10,r11=version==R11,r12=version==R12,r13=version==R13)
    assert not prior['release'] and not prior['physical']
    specs={}
    for edition in ('enhanced','base'):
        role=ROLES[2]+'/'+edition
        paths,pin,total,_=inputs(role,edition,version,True)
        data=record(edition,version)
        root=_local(HOME/data['rollback'])
        manifest=root/'manifest.json'
        _regular(manifest)
        raw=manifest.read_bytes()
        assert sha256(raw).hexdigest()==data['rollback_pins'][0]
        files=json.loads(raw)['files']
        assert sum(x['bytes'] for x in files.values())==total
        listing=ROOT.parent/(version+'-inventory-PC-HOLD')/role/CHECKSUMS
        _regular(listing)
        content=listing.read_bytes()
        assert sha256(content).hexdigest()==pin
        specs[edition]=(_local(root/'USB'),files,content,paths)
    a,b=[s[1] for s in specs.values()]
    assert a.keys()==b.keys() and {k for k in a if a[k]!=b[k]}==APP
    return specs


def run(mode,version=R10):
    if mode not in ('verify','prepare'):raise ValueError('unknown operation')
    if version!=R10 and mode!='verify':raise ValueError('verify a later edition without writing')
    specs=specifications(version)
    final=ROOT/ROLES[2]
    if mode=='prepare':
        stage=ROOT.parent/'A011-R10-restore-checking-PC-HOLD'
        if os.path.lexists(final) or os.path.lexists(stage):
            raise ValueError('prior copy exists, never replace')
        before=build(stage,specs)
        _local(ROOT)
        _local(stage)
        # Same fixed NTFS volume. Windows rename refuses an occupied destination.
        stage.rename(final)
    result=verify(final,specs)
    if mode=='prepare' and before!=result:raise ValueError('reread changed')
    return dict(version=version,physical=False,release=False,installed=False,
                independent=True,role=ROLES[2],checked=result)


if __name__=='__main__':
    allowed={('verify',):R10,('prepare',):R10,('verify','--r11'):R11,('verify','--r12'):R12,('verify','--r13'):R13}
    if tuple(sys.argv[1:]) not in allowed:raise ValueError('PC only')
    print(json.dumps(run(sys.argv[1],allowed[tuple(sys.argv[1:])]),indent=2,allow_nan=False))

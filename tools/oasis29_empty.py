"""Make a disposable no-APP fixture from a verified, read-only compact snapshot."""
from av10_keep import OEM, OFFICIAL, hashes, load
from oasis26_oem import STOCK, WORK, file_hash, disk_usage
from audit_gd13my_oem_app import verify_raw_chains
from pyfatfs.PyFatFS import PyFatFS
from hashlib import sha256
from shutil import copyfileobj
import json

PIN='a975ae598b23b0d9071b303fe5c323e4fc13816d4a08597c63badb1cfc1aa197'
BASE=WORK/'oasis29'
OFFSET=2048*512


def empty(path):
    if not __debug__ or BASE.resolve()!=BASE or path.parent!=BASE or disk_usage(BASE).free<10*1024**3:
        raise ValueError('Isolated local file required')
    pair=load(OEM/'GD13MY')
    assert tuple(sha256(blob).hexdigest() for blob in pair)==OFFICIAL
    stock=hashes(pair)
    assert file_hash(STOCK)==PIN and len(stock)==119
    with STOCK.open('rb') as source,path.open('xb') as out:
        copyfileobj(source,out)
    assert file_hash(path)==PIN
    with PyFatFS(str(path),offset=OFFSET) as fs:
        names=list(fs.walk.files('/'))
        assert len(names)==119 and {n.casefold() for n in names}==stock.keys()
        for name in names:
            assert sha256(fs.readbytes(name)).hexdigest()==stock[name.casefold()]
        dirs=list(fs.walk.dirs('/'))
        for name in reversed(names):
            fs.remove(name)
        for d in sorted(dirs,key=lambda d:d.count('/'),reverse=True):
            fs.removedir(d)
    with PyFatFS(str(path),offset=OFFSET,read_only=True) as fs:
        assert not list(fs.walk.files('/')) and not list(fs.walk.dirs('/'))
    with path.open('rb') as test, STOCK.open('rb') as source:
        assert test.read(OFFSET)==source.read(OFFSET)
        volume=test.read()
        count=verify_raw_chains(volume,512000)
        assert count==1
    assert file_hash(STOCK)==PIN
    return dict(original=PIN,removed=len(names),remaining=0,owned=count,
                partition=sha256(volume).hexdigest(),disk=file_hash(path))


if __name__=='__main__':
    print(json.dumps(empty(BASE/'bare29.img'),indent=2))

"""OASIS shadow restore experiment with closed, pinned PC26 traces. No device."""
from oasis29_shadow import digest, simulate, seal, SIZE, SECTOR
from oasis29_empty import STOCK, PIN, OEM, load, hashes, OFFICIAL, OFFSET, file_hash
from oasis29_provenance import LAB, PREPARED, read_doc, records, apply, json, DISK_START_LBA
from av9_inventory import snapshot

TRACE=LAB/'oem.mmc'
START=DISK_START_LBA+2048


def rejected(current,backup,kw,why):
    try:
        simulate(current,backup,**kw)
    except ValueError as exc:
        assert why in str(exc),exc
        return str(exc)
    raise AssertionError('Unsafe acceptance')


def probe():
    assert file_hash(STOCK)==PIN and file_hash(TRACE)==read_doc('old')['trace']
    assert file_hash(PREPARED[0])==PREPARED[1]
    with STOCK.open('rb') as f:
        f.seek(OFFSET)
        original=f.read()
    assert len(original)==SIZE
    pair=load(OEM/'GD13MY')
    assert tuple(digest(x).hex() for x in pair)==OFFICIAL
    expected={p:bytes.fromhex(h) for p,h in hashes(pair).items()}
    del pair
    assert len(expected)==119
    check=snapshot(original,'initial',expected,expected)
    initial=digest(original)
    disk=bytearray(original)
    apply(disk,PREPARED[0])
    footprint={i for i in range(SIZE//512) if disk[i*512:(i+1)*512]!=original[i*512:(i+1)*512]}
    prep=len(footprint)
    partial=None
    with TRACE.open('rb') as f:
        for n,lba,block in records(f):
            start=lba-START
            assert 3072<=start<start+len(block)//512<=SIZE//512
            footprint.update(range(start,start+len(block)//512))
            if n>3555 and len(block)>512 and partial is None:
                partial=(n,start,len(block)//1024)
    assert n==6780 and partial
    # Offline oracle footprint is known only after collecting the full trace.
    backup=seal(original,footprint)
    nsectors=len(footprint)
    kw=dict(backup_sha=digest(backup),original_sha=initial)
    result=dict(verified_files=check['members'],owned=check['owned'],original=initial.hex(),
                prep=prep,footprint=nsectors,bytes=len(backup),hash=kw['backup_sha'].hex(),
                partial=partial,tests=[],settings_included=False)
    del original,footprint
    with TRACE.open('rb') as f:
        for n,lba,block in records(f):
            pos=(lba-START)*SECTOR
            written=partial[2]*512 if n==partial[0] else len(block)
            disk[pos:pos+written]=block[:written]
            if n not in (3147,3554,3555,partial[0],6779,6780):
                continue
            current=bytes(disk)
            disk[pos:pos+len(block)]=block
            kw.update(source_sha=digest(current))
            test=dict(command=n,source=kw['source_sha'].hex(),repeat=[])
            for cut in ([1,nsectors//2,nsectors-1] if n==3555 else [nsectors//2]):
                ok,interrupted=simulate(current,backup,**kw,stop_after=cut)
                assert not ok
                restart=dict(kw,source_sha=digest(interrupted))
                ok,recovered=simulate(interrupted,backup,**restart)
                assert ok and digest(recovered)==initial
                test['repeat'].append([cut,restart['source_sha'].hex()])
                del recovered,interrupted
            if n==3555:
                bad=backup[:-1]+bytes([backup[-1]^1])
                result['refusals']=[rejected(current,bad,kw,'checkpoint'),
                                   rejected(current,backup[:-516],kw,'checkpoint'),
                                   rejected(current,backup,dict(kw,source_sha=initial),'snapshot'),
                                   rejected(current,backup,dict(kw,original_sha=kw['source_sha']),'plan')]
                del bad
            result['tests'].append(test)
            del current
    assert file_hash(TRACE)==read_doc('old')['trace'] and file_hash(STOCK)==PIN
    return result


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    print(json.dumps(probe(),indent=2))

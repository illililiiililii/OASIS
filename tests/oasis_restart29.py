"""OASIS offline restart with an independently pinned clean DiskA. No modified image is saved."""
import argparse
from pathlib import Path
from struct import pack
from tempfile import TemporaryDirectory

from oasis29_shadow import plan, simulate, digest, KEY, SECTOR, SIZE
from oasis29_provenance import DOC, RUN, PINS, LAB, PREPARED, CASES, read_doc, apply, json
from oasis29_empty import STOCK, PIN, OFFSET, file_hash
from oasis26_oem import MEDIA
from audit_gd13my_oem_app import verify_raw_chains
from audit_gd13my_fat16_recovery import audit_geometry
from verify_gd13my_oem_media import DISK_START_LBA

PINNED=bytes.fromhex('f9adfafa29ceb4b35027e522b1919ffcaba3ddf75942b374096f6b440464b022')


def restart(original,current,cut,pin,journal=None):
    kw=dict(original_sha=PINNED,source_sha=pin)
    backup=plan(original,current,**kw)
    stride=KEY.size+SECTOR
    count=len(backup)//stride
    assert count
    lid=count//2 if cut else None
    ok,result=simulate(current,backup,backup_sha=digest(backup),
                       stop_after=lid,**kw)
    assert ok!=cut
    if journal is not None:
        # Export only the simulated writes, never an MBR record or a disk image.
        with journal.open('xb') as output:
            for offset in range(0, (lid if cut else count)*stride, stride):
                index,=KEY.unpack_from(backup,offset)
                output.write(pack('<I',DISK_START_LBA+OFFSET//SECTOR+index))
                output.write(backup[offset+KEY.size:offset+stride])
    return result,count


def probe(original,name,chain,journals=(None,None)):
    state=bytearray(original)
    for path,pin in chain:
        assert file_hash(path)==pin
        apply(state,path)
        assert file_hash(path)==pin
    current=bytes(state)
    del state
    try:
        verify_raw_chains(current,512000)
    except ValueError as e:
        reason=str(e)
    else:
        raise AssertionError('Expected damaged fixture')
    fault=digest(current).hex()
    fixture,=[r for r in json.loads((DOC.parent/'oasis29/restart.json').read_bytes()) if r['case']==name]
    first,retry=journals
    interrupted,count=restart(original,current,True,bytes.fromhex(fixture['before']),first)
    del current
    result,remaining=restart(original,interrupted,False,bytes.fromhex(fixture["interrupted"]),retry)
    assert count-count//2==remaining and result==original
    assert not plan(original,result,original_sha=PINNED,source_sha=PINNED)
    assert verify_raw_chains(result,512000)==322418
    return dict(case=name,issue=reason,before=fault,sectors=count,
                interrupted=digest(interrupted).hex(),remaining=remaining,output=digest(result).hex())


def run(require_preserved_geometry=False):
    assert file_hash(STOCK)==PIN
    with STOCK.open('rb') as f:
        f.seek(OFFSET)
        original=f.read()
    assert len(original)==SIZE and digest(original)==PINNED
    try:
        bad=b'x'+original[1:]
        plan(original,bad,original_sha=PINNED,source_sha=digest(bad))
    except ValueError as e:
        assert 'reserved' in str(e)
        del bad
    else:
        raise AssertionError('Changed reserved area accepted')
    seeds=[(RUN/k/'writes.bin',v) for k,v in PINS]
    cases={'3555':[PREPARED,(LAB/'cut-3555.bin',read_doc('post3555')['cut_hash'])],
           'full27C':seeds[:2],
           'recut8':seeds+[(RUN/CASES[1][0]/'cut-8.bin',read_doc('recut')['cut'])],
           'rollback27C':seeds+[(RUN/CASES[1][0]/'writes.bin',CASES[1][1]),
                                 (RUN/(CASES[1][0]+'-cold')/'writes.bin',CASES[1][2])]}
    if not require_preserved_geometry:
        return [probe(original,name,chain) for name,chain in cases.items()]
    with TemporaryDirectory(prefix='pc-recovery-geometry-', dir=RUN.parent) as folder:
        journals=tuple(Path(folder)/name for name in ('plan-1.bin','plan-2.bin'))
        result=probe(original,'recut8',cases['recut8'],journals)
        report=audit_geometry(MEDIA,journals,require_preserved_geometry=True,disk=STOCK)
        assert report['total_partition_bytes_lost']==0
        return dict(recovery=result,geometry=report,journal_sha256=[file_hash(path) for path in journals])


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--require-preserved-geometry',action='store_true',
                        help='Run recut8 and audit both simulated write sets against the original layout')
    print(json.dumps(run(parser.parse_args().require_preserved_geometry),indent=2))

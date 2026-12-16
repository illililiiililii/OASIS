"""OASIS offline restart with an independently pinned clean DiskA. No modified image is saved."""
from oasis29_shadow import plan, simulate, digest, SIZE
from oasis29_provenance import DOC, RUN, PINS, LAB, PREPARED, CASES, read_doc, apply, json
from oasis29_empty import STOCK, PIN, OFFSET, file_hash
from audit_gd13my_oem_app import verify_raw_chains

PINNED=bytes.fromhex('f9adfafa29ceb4b35027e522b1919ffcaba3ddf75942b374096f6b440464b022')


def restart(original,current,cut,pin):
    kw=dict(original_sha=PINNED,source_sha=pin)
    backup=plan(original,current,**kw)
    count=len(backup)//516
    assert count
    lid=count//2 if cut else None
    ok,result=simulate(current,backup,backup_sha=digest(backup),
                       stop_after=lid,**kw)
    assert ok!=cut
    return result,count


def probe(original,name,chain):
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
    interrupted,count=restart(original,current,True,bytes.fromhex(fixture['before']))
    del current
    result,remaining=restart(original,interrupted,False,bytes.fromhex(fixture["interrupted"]))
    assert count-count//2==remaining and result==original
    assert not plan(original,result,original_sha=PINNED,source_sha=PINNED)
    assert verify_raw_chains(result,512000)==322418
    return dict(case=name,issue=reason,before=fault,sectors=count,
                interrupted=digest(interrupted).hex(),remaining=remaining,output=digest(result).hex())


def run():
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
    return [probe(original,name,chain) for name,chain in cases.items()]


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    print(json.dumps(run(),indent=2))

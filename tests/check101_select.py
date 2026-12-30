"""RAM-only .061 selective archive rehearsal. No output package or device writes."""
import json

from check89_candidate import (REPLACED, OWNED, TARGET, OEM, OFFICIAL, read, hashes,
                               app_files, load, digest, identify, charge)
from oasis88_package import directory, PINS
from oasis89_delta import _stream_table
from oasis29_interlock import LIMIT, FLOOR
from check89_early import audit, DOC
from oasis58_av import STOCK
from oasis89_hot import SOURCE89


def sizes(pair):
    return {name.casefold():(len(data)+511)//512 for name,data in app_files(*pair)}


def archive(pair):
    return dict(header_payload_sha256=identify(pair),bytes=list(map(len,pair)))


def rehearse():
    root = directory('enhanced')
    assert __debug__ and root.resolve()==root
    assert tuple(digest(root/k) for k in ('manifest.json','installed.json'))==PINS['enhanced']
    original = read(OEM/'GD13MY',OFFICIAL)
    candidate = load(root/'USB/GD13MY')
    stock,full = map(hashes,(original,candidate))
    assert full==json.loads((root/'installed.json').read_bytes())
    assert len(stock)==119 and len(full)==125 and full.keys()-stock.keys()==OWNED
    assert {k for k in stock if stock[k]!=full[k]}==REPLACED
    assert stock[TARGET]==STOCK and full[TARGET]==SOURCE89
    keep = REPLACED-{TARGET}
    forward = _stream_table(candidate,keep|OWNED,{})
    back = _stream_table(original,keep,{})
    up,down = map(hashes,(forward,back))
    current = stock|up
    assert len(up)==17 and len(down)==11 and up.keys()==keep|OWNED and down.keys()==keep
    assert current==full|{TARGET:STOCK} and len(stock.keys()-up.keys())==108
    assert {k:v for k,v in (current|down).items() if k not in OWNED}==stock
    old,write,restore = map(sizes,(original,forward,back))
    present = old|write
    assert present==sizes(candidate)|{TARGET:old[TARGET]}
    # Retain every owned file through rollback for the admission bound.
    # Charge the data and code separately over this entire interval.
    limit = LIMIT-2-FLOOR
    try:
        charge(present,restore)
    except ValueError as error:
        assert error.args==('original FAT budget exceeded',329089)
        rejected = error.args[1]
    else:
        raise AssertionError('unexpected admission without release proof')
    proof = audit('enhanced')
    assert proof==json.loads((DOC/'oasis89/release-enhanced.json').read_bytes())
    assert proof['until']==113 and {k:v['clusters'] for k,v in proof['events'].items()}=={
        k:present[k] for k in OWNED}
    # This is evidence from the original full A010 only. New traces must
    # independently pass Release before applying any conditional budget.
    retained = {k:v for k,v in present.items() if k not in OWNED}
    peak = dict(install=charge(old,write),before_release=charge(present,{}),
                conditional_restore=charge(retained,restore))
    return dict(physical=False,installed=False,virtual_ce=False,archive_only=True,
                retained=len(stock.keys()-up.keys()),media_sha256=STOCK,
                installed_inventory=len(current),restored_inventory=len(stock),
                install=archive(forward),rollback=archive(back),
                rewritten=[len(up),len(down)],limit=limit,peak_without_overlay=peak,
                accepted=False,no_release_peak=rejected,no_release_shortfall=rejected-limit,
                reference_only=proof['trace'],released_at=proof['until'],
                released_clusters=sum(present[k] for k in OWNED),
                available_clusters=limit-max(peak.values()))


if __name__=='__main__':
    print(json.dumps(rehearse(),indent=2))

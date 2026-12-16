"""OASIS recovery: healthy FAT can accompany a missing APP or invalid loader."""
from oasis_restart29 import PINNED, restart, plan, digest, verify_raw_chains, json
from oasis29_empty import file_hash, BASE, STOCK, PIN, OFFSET, OEM, hashes, load, OFFICIAL
from av9_inventory import snapshot

EMPTY=bytes.fromhex('e35907aa4b07414626b9da84b05b3a3677f70a67074538b7f38dd15f0cbb38a7')
FAULT=bytes.fromhex('706b5df46ebabfbe3ea02b24ceec7f9301f47173f2649529b8a3b7c5a36db1fb')


def case(original,pin,expected):
    if pin==EMPTY:
        blank=BASE/'bare29.img'
        assert file_hash(blank)=='0c652fd58ab9e8822fc3749e43fa6e56fc9e1b93dda2b724493252caec972f1f'
        with blank.open('rb') as f:
            f.seek(OFFSET)
            damaged=f.read()
    else:
        pos=(12288+1509-2)*512
        damaged=original[:pos]+bytes([original[pos]^1])+original[pos+1:]
    assert digest(damaged)==pin
    before=verify_raw_chains(damaged,512000)
    try:
        snapshot(damaged,'initial',expected,expected)
    except ValueError as error:
        why=str(error)
        assert ('Incomplete APP' in why if pin==EMPTY else 'ucomh_new.exe' in why.lower())
    else:
        raise AssertionError('Missing APP check')
    try:
        plan(original,damaged,original_sha=PINNED,source_sha=FAULT if pin==EMPTY else EMPTY)
    except ValueError as error:
        assert 'Untrusted' in str(error)
    else:
        raise AssertionError('Swapped fixture')
    result,count=restart(original,damaged,False,pin)
    del damaged
    assert result==original
    after=snapshot(result,'initial',expected,expected)
    assert after['members']==119 and after['owned']==322418
    return dict(source=pin.hex(),owned=before,rejection=why,sectors=count,
                sha256=after['volume_sha256'],files=after['members'],swap_rejected=True)


if __name__=='__main__':
    if not __debug__ or file_hash(STOCK)!=PIN:
        raise ValueError('Pinned stock and assertions required')
    pair=load(OEM/'GD13MY')
    assert tuple(digest(x).hex() for x in pair)==OFFICIAL
    expected={p:bytes.fromhex(h) for p,h in hashes(pair).items()}
    del pair
    with STOCK.open('rb') as f:
        f.seek(OFFSET)
        original=f.read()
    print(json.dumps([case(original,p,expected) for p in (EMPTY,FAULT)],indent=2))

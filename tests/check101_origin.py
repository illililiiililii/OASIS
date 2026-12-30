"""Offline controls for inventory equality, cluster permutation and malformed input."""
import json

from oasis101_origin import ORIGIN, TARGET, stock, compare_origin


def run():
    if not __debug__:
        raise ValueError('checks required')
    original=stock()
    exact=list(ORIGIN)
    assert compare_origin(original,exact)['comparable']
    altered=original.copy()
    other=next(k for k in original if k!=TARGET)
    altered[other]=bytes(32)
    assert altered[other]!=original[other]
    mismatch=compare_origin(altered,exact)
    assert mismatch['preserves_factory_position'] and not mismatch['comparable']
    permuted=exact.copy()
    permuted[0],permuted[-1]=permuted[-1],permuted[0]
    diff=compare_origin(original,permuted)
    assert diff['same_offset']==len(exact)-2 and not diff['comparable']
    shifted=compare_origin(original,[c+1 for c in exact])
    assert shifted['same_offset']==0 and not shifted['comparable']
    cases=[(original,exact[:-1]),(original,[exact[1]]+exact[1:]),
           (original,[True]+exact[1:]),(original,[512002]+exact[1:]),
           (original,[1]+exact[1:]),(original|{other:b''},exact),
           ({other:original[other]},exact)]
    for payload,allocation in cases:
        try:
            compare_origin(payload,allocation)
        except ValueError:
            continue
        raise AssertionError('malformed comparison input')
    return dict(physical=False,exact=1,noncomparable=3,invalid=len(cases))


if __name__=='__main__':
    print(json.dumps(run(),indent=2))

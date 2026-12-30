"""Classify a verified .061 virtual APP snapshot for the factory-layout comparison.

The caller has already validated both FATs, all file hashes, links, and ownership.
This function is not an installation authorization or a field device policy.
"""
from gates46_resume import stock
from oasis88_package import TARGET
from oasis58_av import STOCK

ORIGIN = range(14812,167579)


def compare_origin(files,chain):
    if not __debug__ or type(files)!=dict or type(chain) not in (list,tuple):
        raise ValueError('checked APP snapshot required')
    original=stock()
    if (len(original)!=119 or original[TARGET].hex()!=STOCK or
        len(chain)!=len(ORIGIN) or any(type(c)!=int or not 2<=c<512002 for c in chain) or
        len(set(chain))!=len(chain) or TARGET not in files or
        any(type(h)!=bytes or len(h)!=32 for h in files.values())):
        raise ValueError('unverified factory comparison')
    matched=sum(a==b for a,b in zip(ORIGIN,chain,strict=True))
    return dict(factory_files=files==original,stock_bytes=files[TARGET]==original[TARGET],
                same_offset=matched,preserves_factory_position=(
                    files[TARGET]==original[TARGET] and matched==len(ORIGIN)),
                comparable=files==original and matched==len(ORIGIN))

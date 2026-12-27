"""Rebuild PC44 byte-for-byte and keep PC45 strictly outside of A010."""
from hashlib import sha256
from pathlib import Path
import json
import media17_lab
from oasis88_package import DOC


def build(variant):
    return {p.casefold():v for p,v in media17_lab.build(
        bluetooth=True,home54=True,home55=True,native55=True,home56=True,home58=True,
        home59=True,home60=True,home61=True,home62=True,home63=True,map64=True,map65=variant).items()}


if __name__=='__main__':
    if not __debug__: raise ValueError('assertions required')
    reference=json.loads((DOC/'oasis87/ui-diff.json').read_bytes())['PC44']
    old=build(44)
    assert len(old)==3 and all(sha256(b).hexdigest()==reference[p]['after'] for p,b in old.items())
    new=build(45)
    nav='/application/navi/gddnavi.exe'
    assert new.keys()==old.keys() and [k for k in new if new[k]!=old[k]]==[nav]
    print('PC44 unchanged; PC45',len(old[nav]),len(new[nav]),sha256(new[nav]).hexdigest())

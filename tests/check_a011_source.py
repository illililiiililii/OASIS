"""Freeze the R4 observer source even while the next receiver is under test."""
from contextlib import contextmanager
from hashlib import sha256
import subprocess
from unittest.mock import patch

from check_a011_pair import PROJECTION_PIN,R4
from check188_worker import ROOT,ce

UNIT='src/ce/ce_aa_projection.c'


def r4_source():
    path=ROOT/UNIT
    if not __debug__ or path.resolve(strict=True)!=path:
        raise ValueError('fixed source required')
    src=path.read_bytes().replace(b'\r\n',b'\n')
    pin=sha256(src).hexdigest()
    if pin!=PROJECTION_PIN[R4]:
        if pin!=PROJECTION_PIN.get('A011-R5'):
            raise ValueError('unknown receiver source')
        src=subprocess.check_output(['git','show','1872fa79:'+UNIT],cwd=ROOT).replace(b'\r\n',b'\n')
    assert sha256(src).hexdigest()==PROJECTION_PIN[R4]
    return src


@contextmanager
def pinned_r4():
    """Only replace the copied translation unit inside the private test build."""
    source=r4_source()
    build=ce.build
    def original(*args,**kwargs):
        path=ce.ROOT/UNIT
        if ce.ROOT==ROOT or not ce.ROOT.name.startswith('receiver188-') or path.resolve(strict=True)!=path:
            raise ValueError('private receiver directory required')
        if path.stat().st_nlink!=1 or path.samefile(ROOT/UNIT):
            raise ValueError('linked receiver source')
        assert path.read_bytes()==(ROOT/UNIT).read_bytes()
        path.write_bytes(source)
        assert path.read_bytes()==source
        return build(*args,**kwargs)
    with patch.object(ce,'build',original):
        yield


def installed_r4(profile):
    from check194_extent import checked_receiver,checked_image
    from check205_route import candidate
    if profile!='Route205Packet':raise ValueError('R4 split receiver only')
    def build(callback):
        with pinned_r4():
            return candidate(callback)
    return checked_receiver(build,lambda raw:checked_image(raw,252416,207872))

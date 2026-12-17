"""Compare shipped A002, source control and fixed overlay using the CE ARM ABI."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
from hashlib import sha256
import emulate_ce_usb as ce
from verify_ce_ddraw_output import DirectDraw, SURFACE, check_key_acquisition, require_revocation, verify
from build_gd13my_app_archive import assemble
from build_stock30 import app_files, load, HOLD, PINS


def compare(path, baseline):
    lock_changes=[]
    for shown in (False,True):
        a=DirectDraw(path)
        if shown:
            assert a.present_status()==1
        a.cpu.mem_write(SURFACE,b'Z'*24)
        a.revoke_on_lock=True
        assert a.present_status()==0
        lock_changes.append(sum(v!=90 for v in a.cpu.mem_read(SURFACE,24)))
        assert not a.objects and a.calls['unlock']==1+int(shown)
    if not baseline:
        assert lock_changes==[0,0]
        verify(path)
    outcomes={stage:check_key_acquisition(path,stage) for stage in ('dc','brush')}
    assert set(outcomes.values())=={int(baseline)}
    data=path.read_bytes()
    try:
        require_revocation(data,ce.FORMAT)
    except ValueError as exc:
        assert baseline and ('Key painted' in str(exc) or 'lifecycle' in str(exc)),exc
    else:
        assert not baseline
    return dict(sha256=sha256(data).hexdigest(),revoked_paints=outcomes,lock_changes=lock_changes)


if __name__=='__main__':
    if not __debug__: raise RuntimeError('Assertions required')
    ce.FORMAT=Path(os.environ['GD13MY_HOME_EXPORTS'])
    blobs=load(HOLD/'USB/GD13MY')
    assert tuple(sha256(b).hexdigest() for b in blobs)==PINS
    dll,=(b for p,b in app_files(*blobs) if p.casefold()=='/application/navi/i30ddraw.dll')
    for name in ('/Application/NAVI/i30ddraw.dll', r'\Application\NAVI\I30DDRAW.BAK'):
        for patch in (False, True):
            change = {name: dll}
            try:
                assemble(b'', b'', change if patch else {}, change if patch else {}, {} if patch else change)
            except ValueError as exc:
                assert 'lifecycle' in str(exc), exc
            else:
                raise AssertionError('Unqualified provider passed assembly')
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'i30ddraw.dll'
        path.write_bytes(dll)
        report={'A002':compare(path,True)}
    for n in ('base','fix'):
        report[n]=compare(Path('build')/('astra30-'+n)/'i30ddraw.dll',n=='base')
    print(json.dumps(report,indent=2))

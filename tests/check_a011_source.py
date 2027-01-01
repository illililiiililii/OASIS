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


def installed_r7(profile,*,exercise=None):
    from check_a011_pair import R7
    return _installed(profile,R7,exercise)


def installed_r8(profile,*,exercise=None):
    from check_a011_pair import R8
    return _installed(profile,R8,exercise)


def installed_r9(profile,*,exercise=None):
    from check_a011_pair import R9
    return _installed(profile,R9,exercise)


def installed_r10(profile,*,exercise=None):
    from check_a011_pair import R10
    return _installed(profile,R10,exercise)


def installed_r11(profile,*,exercise=None):
    from check_a011_pair import R11
    return _installed(profile,R11,exercise)


def installed_r12(profile,*,exercise=None):
    from check_a011_pair import R12
    return _installed(profile,R12,exercise)


def installed_r14(profile,*,exercise=None):
    from check_a011_pair import R14
    return _installed(profile,R14,exercise)


def checked_r14(raw):
    import pefile
    from check_a011_wave_boundary import verify_owned
    from oasis50_audio import AudioMonitor
    if not __debug__ or len(raw)!=254976:raise ValueError('isolated R14 required')
    with pefile.PE(data=raw) as pe:
        assert verify_owned(pe)[0]==0x21368
    monitor=AudioMonitor(raw,owned_lab=True)
    assert (monitor.lr,monitor.marker)==(0x3c8c,0x530c)


def installed_r13(profile,*,exercise=None):
    from check_a011_pair import R13
    return _installed(profile,R13,exercise)


def attached_r13(profile):
    from check_a011_pair import R13
    return _installed(profile,R13,None,attach=True)


def checked_attach(raw):
    import pefile
    from check_a011_wave_boundary import verify_attach
    from oasis50_audio import AudioMonitor
    if not __debug__ or len(raw)!=254976:raise ValueError('isolated attach required')
    with pefile.PE(data=raw) as pe:
        assert verify_attach(pe)[0]==0x21318
    monitor=AudioMonitor(raw,attach_lab=True)
    assert (monitor.lr,monitor.marker)==(0x3c3c,0x52bc)


def checked_r13(raw):
    import pefile
    from check_a011_wave_boundary import verify_r13
    from oasis50_audio import AudioMonitor
    if not __debug__ or len(raw)!=254976:raise ValueError('isolated R13 required')
    with pefile.PE(data=raw) as pe:
        assert verify_r13(pe)[0]==0x21190
    monitor=AudioMonitor(raw,r13_lab=True)
    assert (monitor.lr,monitor.marker)==(0x3ab4,0x5134)


def drained_r12(profile):
    from check_a011_pair import R12
    return _installed(profile,R12,None,drained=True)


def checked_drained(raw):
    import pefile
    from check_a011_wave_boundary import verify,DRAINED_CALL
    from oasis50_audio import AudioMonitor
    if not __debug__ or len(raw)!=254976:raise ValueError('isolated first music build required')
    with pefile.PE(data=raw) as pe:
        assert not pe.OPTIONAL_HEADER.DATA_DIRECTORY[4].Size
        assert verify(pe,drained=True)[0]==DRAINED_CALL
    monitor=AudioMonitor(raw,drained_trial=True)
    assert (monitor.lr,monitor.marker)==(0x3a4c,0x50cc)


def mix_r12(profile):
    from check_a011_pair import R12
    return _installed(profile,R12,None,full_mix=True)


def checked_mix(raw):
    import pefile
    from check_a011_wave_boundary import MixBoundary
    from oasis50_audio import AudioMonitor
    if not __debug__ or len(raw)!=254976:raise ValueError('isolated full mix build required')
    with pefile.PE(data=raw) as pe:
        assert not pe.OPTIONAL_HEADER.DATA_DIRECTORY[4].Size
        assert MixBoundary(pe,None).call==0x211f4
    monitor=AudioMonitor(raw,full_mix_trial=True)
    assert (monitor.lr,monitor.marker)==(0x3a4c,0x50cc)


def _installed(profile,version,exercise,*,drained=False,full_mix=False,attach=False):
    """Isolated RAM receiver. Match the actual composition and display to this revision."""
    from check194_extent import checked_receiver,checked_image
    from check188_worker import _build,certificates
    from check_a011_pair import verify_handoff,R7,R8,R9,R10,R11,R12,R13,R14
    owned=version==R14
    from check_a011_readback import record,REVISIONS,DOC
    import json
    if not __debug__ or profile!='Route205Packet' or version not in (R7,R8,R9,R10,R11,R12,R13,R14):
        raise ValueError('R7 through R13 split receiver only')
    if attach and (version!=R13 or exercise is not None):raise ValueError('R13 attach only')
    if drained and full_mix:raise ValueError('cannot combine receiver trials')
    if (drained or full_mix) and version!=R12:raise ValueError('R12 laboratory base only')
    def build(callback):
        record('enhanced',version)
        source=(DOC/'oasis91'/(version+'.json')).read_bytes().replace(b'\r\n',b'\n')
        assert sha256(source).hexdigest()==REVISIONS[version]
        fixed=json.loads(source)['receiver']
        if attach:
            from oasis_a011_receiver import CLIENT,DRAINED_ATTACH
            assert CLIENT in fixed['composition'] and fixed['composition'][CLIENT]!=DRAINED_ATTACH
            fixed['composition'][CLIENT]=DRAINED_ATTACH
        if drained:
            from oasis_a011_receiver import UNIT,DRAINED_PROJECTION
            assert fixed['sizes']['i30usb.dll']==254464 and UNIT in fixed['composition']
            fixed['composition'][UNIT]=DRAINED_PROJECTION
            fixed['sizes']['i30usb.dll']=254976
        if full_mix:
            from oasis_a011_receiver import QUEUE,MIX_COMPOSED
            assert fixed['sizes']['i30usb.dll']==254464 and QUEUE not in fixed['composition']
            fixed['composition'][QUEUE]=MIX_COMPOSED
            fixed['sizes']['i30usb.dll']=254976
        public,ctx,files=certificates()
        def inspect(path):
            verify_handoff((path.parent/'i30nav.dll').read_bytes(),version)
            session=callback(path,files,ctx)
            if exercise is not None:
                exercise(path,files,ctx)
            return session
        test=_build(public,True,True,True,True,False,inspect,handoff=True,r7=True,
                    r8=version in (R8,R9,R10,R11,R12,R13,R14),r9=version in (R9,R10,R11,R12,R13,R14),
                    swipe=version in (R10,R11,R12,R13,R14),retry=version in (R10,R11,R12,R13,R14),
                    display_retry=version in (R11,R12,R13,R14),retry_read=version in (R11,R12,R13,R14),
                    wave_open=version in (R12,R13,R14),version_return=version in (R12,R13,R14),
                    media_head=drained,full_mix=full_mix,version_event=version in (R13,R14),
                    switch_event=attach or owned,drain_event=attach or owned,owned=owned)
        for key in ('composition','sizes','usb_cases','controls','sw','imports','route'):
            assert test[key]==fixed[key],key
        return test
    if full_mix:return checked_receiver(build,checked_mix)
    if drained:return checked_receiver(build,checked_drained)
    if owned:return checked_receiver(build,checked_r14)
    if attach:return checked_receiver(build,checked_attach)
    if version==R13:return checked_receiver(build,checked_r13)
    geometry=(254464,209920) if version in (R10,R11,R12) else (253440,208896) if version in (R8,R9) else (252928,208384)
    return checked_receiver(build,lambda raw:checked_image(raw,*geometry,r12=version==R12))

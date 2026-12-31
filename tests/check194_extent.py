"""PC64 RAM-only application overlay. Never persist the synthetic enrollment."""
from contextlib import contextmanager
import ssl
import pefile
from check193_long import baseline
from check89_clockarm import compare_site
from oasis50_audio import AudioMonitor


@contextmanager
def isolated(profile):
    if not __debug__ or profile!='worker194':
        raise ValueError('isolated mixed ARM profile required')
    with checked_receiver(baseline,verify) as items:
        yield items


@contextmanager
def checked_receiver(build,validate):
    def temporary(path,files,ctx):
        raw=path.read_bytes()
        assert ctx.verify_mode==ssl.CERT_REQUIRED and b'CarService' in raw
        assert not any(v in raw for v in files.values())
        assert all(n.encode('utf-16le') not in raw for n in ('VID1:', 'VID23.PC','Swap58.PC'))
        assert 'OASIS.96.MusicBT.GuideUSB'.encode('utf-16le') in raw
        return ctx,files,raw
    result=build(temporary)
    ctx,files,raw=result.pop('session')
    try:
        assert result['sw']==dict(matched=True,missing=[],providers=2,required=9)
        assert len(result['usb_cases'])==26 and result['controls']==10
        assert not any(result[k] for k in ('physical','installed','release'))
        validate(raw)
        print('isolated receiver verified',len(raw),flush=True)
        yield ctx,files,raw
    finally:
        files.clear()


def verify(raw):
    checked_image(raw,250368,205824)


def checked_image(raw,expected,code_size,*,r12=False):
    if r12 and (expected,code_size)!=(254464,209920):raise ValueError('R12 geometry required')
    assert len(raw)==expected
    # The paired R10 receiver crosses a PE page, not a larger FAT block.
    image_size=274432 if (expected,code_size)==(254464,209920) else 270336
    with pefile.PE(data=raw) as pe:
        assert pe.FILE_HEADER.Machine==450 and pe.OPTIONAL_HEADER.Subsystem==9
        assert pe.OPTIONAL_HEADER.SizeOfImage==image_size and not pe.get_overlay()
        assert [s.SizeOfRawData for s in pe.sections]==[code_size,39936,512,512,512,2048]
        assert not pe.OPTIONAL_HEADER.DATA_DIRECTORY[4].Size
        assert compare_site(pe,worker194=True,r12=r12)[0]==(0x554c if r12 else 0x5534)
    monitor=AudioMonitor(raw)
    assert (monitor.lr,monitor.marker)==((0x3a4c,0x50cc) if r12 else (0x3a34,0x50b4))


def retain(fs,dest,dll,original):
    verify(dll)
    return checked_chain(fs,dest,dll,original,8192)


def checked_chain(fs,dest,dll,original,padding):
    from check89_layout import describe
    assert len(original)==len(dll)+padding
    assert len(original)==258560 and fs.readbytes(dest)==original
    resources=describe(fs)[0]
    def chain():
        return list(fs.fs.get_cluster_chain(fs._get_dir_entry(dest).get_cluster()))
    before=chain()
    assert len(before)==len(set(before))==505
    # Reuse the original chain for this RAM comparison. No test trailer
    # in an installation package. No part of the previous image survives.
    padded=dll+bytes(len(original)-len(dll))
    with pefile.PE(data=dll) as a,pefile.PE(data=padded) as b:
        assert b.get_overlay()==bytes(padding)
        assert a.get_memory_mapped_image()==b.get_memory_mapped_image()
    with fs.openbin(dest,'r+') as stream:
        assert stream.write(padded)==len(original)
    assert chain()==before and describe(fs)[0]==resources and fs.readbytes(dest)==padded
    return padded,dict(preserved=len(before),bytes=len(dll),padding=padding,physical=False)

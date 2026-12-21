"""Exercise the temporary AA DLL and real scalar PE with gated CE API doubles."""
import json
import ssl
import os
import sys
import pefile
from hashlib import sha256
from pathlib import Path
from unicorn.arm_const import UC_ARM_REG_C1_C0_2, UC_ARM_REG_FPEXC
from build_ff10 import OUT,WORK
from measure_ce_ffmpeg import Trial, Overlay, ce, test_identity, reference

DEC=WORK/'accel9-ce/probe3/i30sf9.dll'
DD=Path('build/accel6-recheck/i30ddraw.dll')
BASE=0x34000000


def scalar(cpu):
    cpu.reg_write(UC_ARM_REG_C1_C0_2,0)
    cpu.reg_write(UC_ARM_REG_FPEXC,0)


class Surface(Overlay):
    def push(self,raw,packed,neon):
        # Native packet copy is scalar. Planar conversion has no NEON callback.
        super().push(raw,packed,packed)


class Native(Trial):
    loaded = False
    ff10_guard = None

    def finish_frame(self,index):
        return super().finish_frame(max(index-2,0) if self.mode=='split' else index)

    def GetFileAttributesW(self,path,*args):
        if self.mode=='gdi-control' and self.text(path).endswith('i30ddraw.dll'):
            return 0xffffffff
        return super().GetFileAttributesW(path,*args)

    def LoadLibraryW(self,ptr,*_):
        assert self.text(ptr)==r'\DiskA\Application\NAVI\i30sf9.dll'
        assert not self.loaded
        self.loaded = self.mode not in ('missing','gdi-control')
        return BASE if self.loaded else 0

    def GetProcAddressW(self,handle,ptr,*_):
        assert handle==BASE and self.loaded
        key=self.text(ptr)
        if self.mode=='bad-first' and key=='decoder_step':
            return self.hook('FirstFailure')
        return 0 if key=='decoder_close' and self.mode=='symbol' else self.table10[key]

    def FirstFailure(self,*_):
        return 0xffffffff

    def FreeLibrary(self,handle,*_):
        assert handle==BASE and self.loaded
        self.loaded=False
        return 1

    def InterlockedCompareExchange(self,ptr,val,cmp,*_):
        guard = self.base <= ptr < self.base+self.pe.OPTIONAL_HEADER.SizeOfImage
        if guard and self.mode=='busy':
            return 1
        old=self.word(ptr)
        if old==cmp:
            self.put(ptr,val)
            if guard:
                self.ff10_guard=ptr
        return old

    def InterlockedExchange(self,ptr,val,*_):
        old=self.word(ptr)
        self.put(ptr,val)
        return old

    def IsProcessorFeaturePresent(self,*_):
        raise AssertionError('Unexpected feature query')

    def mount(self, codec=DEC):
        scalar(self.cpu)
        if codec!=DEC:
            assert codec==WORK/'astra48/pressure/i30sf48.dll'
            assert sha256(codec.read_bytes()).hexdigest()=='e864de269f7b881f045a3889091dcbe7d534ed09309957566d6559363db472f4'
        else:
            assert sha256(DEC.read_bytes()).hexdigest()=='7195abcaf2ba82e7b1680b2d8632a4a02cdf8b1d67ad112231633bc3ae2fade0'
        pe=pefile.PE(data=codec.read_bytes())
        image=pe.get_memory_mapped_image(ImageBase=BASE)
        self.cpu.mem_map(BASE,pe.OPTIONAL_HEADER.SizeOfImage)
        self.cpu.mem_write(BASE,bytes(image))
        names={e['ordinal']:e['name'] for e in json.loads(ce.FORMAT.read_bytes())['modules']['coredll.dll']['exports']}
        for e in pe.DIRECTORY_ENTRY_IMPORT[0].imports:
            self.put(BASE+e.address-pe.OPTIONAL_HEADER.ImageBase,self.hook(names[e.ordinal]))
        self.table10={s.name.decode():BASE+s.address for s in pe.DIRECTORY_ENTRY_EXPORT.symbols}
        self.entry=BASE+pe.OPTIONAL_HEADER.AddressOfEntryPoint-self.base
        assert self.run(self.entry,(BASE,1,0))==1


def run(build,mode,peer,files,frames,refs):
    packed = mode in ('ff','revoke')
    if mode=='split':
        assert [frames[0][i]&31 for i in (4,31,38)]==[7,8,6]
        frames=[frames[0][:27],frames[0][27:35],frames[0][35:]]+frames[1:]
    guest = Native(build/'i30usb.dll',files,peer,frames,False,False)
    guest.mode, guest.hashes, guest.cpu_frames = mode, [], []
    guest.overlay = Surface(DD,build)
    scalar(guest.overlay.t.cpu)
    guest.on_frame=guest.finish_frame
    guest.mount()
    guest.attach()
    assert guest.run(guest.entry,(BASE,0,0))==1
    log=[s for s in guest.debug if s.startswith('FF10:')]
    n=len(frames)
    assert guest.authenticated and guest.closed_gracefully and guest.input_bound and not guest.task
    assert [e[:3] for e in guest.touch_reports]==list(guest.gesture)
    assert guest.video_acks==len(guest.cpu_frames)==n and guest.projected==len(refs)-int(guest.revoke)
    if guest.revoke:
        refs=refs[:5]+refs[6:]
    if mode in ('no-provider','gdi-control'):
        assert not guest.hashes and not guest.overlay.hashes
    else:
        assert guest.hashes==[a[int(packed)] for a in refs]
        assert guest.overlay.hashes==[a[1] for a in refs]
    assert not guest.overlay.t.objects and not guest.allocations and not guest.loaded and not guest.attempts
    if mode!='busy':
        assert guest.ff10_guard and guest.word(guest.ff10_guard)==0
    if mode=='bad-first':
        assert 'FF10: first fallback' in log and 'FF10: first 800x480' not in log and 'FF10: closed' in log
    elif mode in ('busy','missing','symbol','no-arena','gdi-control'):
        assert 'FF10: open fallback' in log and 'FF10: first 800x480' not in log,log
    else:
        assert 'FF10: opened scalar' in log and 'FF10: first 800x480' in log and 'FF10: closed' in log,log
        if mode=='no-provider':
            assert 'FF10: GDI fallback' in log
        else:
            assert 'FF10: DD accepted '+('UYVY' if packed else 'I420') in log
        if mode=='split':
            assert log.count('FF10: buffered params')==2
    print(json.dumps(dict(mode=mode,driver=sha256((build/'i30usb.dll').read_bytes()).hexdigest(),log=log,
                          ack=n,shown=len(refs),peak=guest.peak_bytes,wall=sum(guest.frame_times))),flush=True)
    return guest.pixels.hexdigest()


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    ce.FORMAT=Path(os.environ['GD13MY_HOME_EXPORTS'])
    frames=[p for p,_ in ce.stress_frames(30,12,motion=True)]
    refs=reference(frames)
    with test_identity(Path('C:/Program Files/Git/mingw64/bin/openssl.exe')) as (cert,key,peer):
        pem=cert.read_bytes()
        pin=sha256(ssl.PEM_cert_to_DER_cert(pem.decode())).hexdigest().encode()
        files={'i30-aare.opt':b'1\n','i30-aare-ca.pem':pem,'i30-aare-client.pem':pem,
               'i30-aare-client-key.pem':key.read_bytes(),'i30-aare-peer-sha256.txt':pin+b'\r\n',
               'i30-aa-accel.opt':b'D'}
        gdi={}
        for case in sys.argv[1:] or ('planar','ff','no-arena','missing','symbol','busy','revoke-planar','revoke','split','gdi-control','no-provider','bad-first'):
            variant='packed' if case in ('ff','revoke') else 'planar'
            gdi[case]=run(OUT/variant/'isolated-field-diagnostic-batch',case,peer,files,frames,refs)
        if 'no-provider' in gdi and 'gdi-control' in gdi:
            assert gdi['no-provider']==gdi['gdi-control']
            print('GDI match',gdi['no-provider'])

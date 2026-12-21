"""Gate47 ARM PE regression. Fail on any unmodeled DD slot or file open."""
import sys
from pathlib import Path
from gates43_arm import Gate,p
from gates47_media import PINS,validate,ROOT

class Probe(Gate):
    error = 18
    credential = False
    released = False

    def GetFileAttributesW(self,path,*_):
        assert self.utf16(path)==r'\DiskA\install.a'
        self.error = 5 if self.fault=='unknown' else 2
        return 32 if self.fault=='present' else 0xffffffff

    def GetLastError(self,*_):
        return self.error

    def GetStoreInformation(self,addr,*_):
        self.write32(addr,1048576)
        self.write32(addr+4,946176)
        return 1

    def GetSystemMemoryDivision(self,a,b,c,*_):
        return 0

    def CeGetThreadQuantum(self,h,*_):
        assert h==65
        return 75

    def FindFirstFileW(self,path,data,*args):
        key=self.utf16(path)
        if key==r'\DiskA\Application\*':
            return super().FindFirstFileW(path,data,*args)
        assert key in (r'\DiskA\Shared\*',r'\DiskA\model.bin')
        self.write32(data+32,3)
        self.w(data+40,'shared.dll' if key.endswith('*') else 'Model.bin')
        return 9

    def CreateFileW(self,path,access,share,security,creation,flags,template):
        if self.utf16(path) in (r'\DiskA\Shared\shared.dll',r'\DiskA\model.bin'):
            assert access==0x80000000 and creation==3 and share==1
            self.w(0x1000000,r'\DiskA\Application\test.bin')
            path=0x1000000
        return super().CreateFileW(path,access,share,security,creation,flags,template)

    def FindNextFileW(self,h,data,*_):
        if not self.credential:
            self.w(data+40,'test.PEm')
            self.credential=True
            return 1
        self.error=18
        return 0

    def LoadLibraryW(self,path,*args):
        if self.path.stem=='gate0_probe':
            return super().LoadLibraryW(path,*args)
        assert self.utf16(path)==r'\Windows\ddraw.dll' and b'BEFORE_DDRAW_LOAD' in self.disk
        return 13

    def DirectDrawCreate(self,a,b,c,*_):
        assert a==c==0 and b'BEFORE_DDRAW_CREATE' in self.disk
        if self.fault=='create':return -1
        self.write32(b,0x1000000)
        self.write32(0x1000000,0x1000100)
        for i,name in [(2,'Release'),(9,'GetCaps'),(10,'GetDisplayMode'),(11,'GetFourCCCodes')]:
            addr=p.SHIMS+0x800+4*i
            self.shims[addr]=name
            self.write32(0x1000100+i*4,addr)
        return 0

    def GetCaps(self,d,caps,hel,*_):
        assert d==0x1000000 and not hel and self.read32(caps)==128
        self.write32(caps+20,65 if self.fault=='many' else 1)
        return 0

    def GetDisplayMode(self,d,mode,*_):
        assert self.read32(mode)==108
        self.write32(mode+80,16)
        return 0

    def GetFourCCCodes(self,d,n,buf,*_):
        assert self.read32(n)==64
        self.write32(n,1)
        self.write32(buf,0x59565955)
        return 0

    def Release(self,*_):
        assert b'BEFORE_RELEASE' in self.disk
        self.released=True
        return 0

    def waveOutGetNumDevs(self,*_):
        assert b'BEFORE_WAVE_COUNT' in self.disk
        return 17 if self.fault=='many' else 1

    def waveOutGetDevCaps(self,i,ptr,size,*_):
        assert size==84 and i==0 and b'BEFORE_WAVE_CAPS' in self.disk
        self.w(ptr+8,'testAudio')
        return 0


def main(folder):
    for name in PINS:
        base=folder/name/'USB'
        validate(base,name)
        exe=base/'OASIS43'/(name+'.exe')
        for mode,rc in [('internal',80),('nonusb',80),('alias',80),('missing',81),('used',82),
                        ('short',91),('flush',91),('readback',91),('unknown',20),('present',20)]:
            log=Probe(exe,mode).run_gate(rc)
            assert b'BEFORE_' not in log
        probe=Probe(exe,'normal')
        out=probe.run_gate(0)
        if name=='gate0_probe':
            assert b'CREDENTIAL_NAME \\DiskA\\Application\\test.PEm' in out
            assert b'files=3 bytes=9' in out and b'probe_quantum_ms=75' in out
            assert b'END PARTIAL' in Probe(exe,'truncated').run_gate(1)
        else:
            over=Probe(exe,'many')
            over.run_gate(1)
            if name=='ddraw_caps':
                assert probe.released and over.released and b'59565955' in out
                Probe(exe,'create').run_gate(1)
            else:
                assert b'testAudio' in out


if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    main(ROOT/sys.argv[1])

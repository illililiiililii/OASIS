"""Exercise the standalone EXE, including actual PCM guards and CE API failures."""
import sys
from pathlib import Path
from gates43_arm import Gate, ROOT


class AAC(Gate):
    reserved=False
    committed=0
    def VirtualAlloc(self,p,n,flags,prot,*_):
        assert prot==4
        if flags==0x2000:
            assert p==0 and n==4<<20 and not self.reserved
            self.reserved=True
            return 0x1000000
        assert self.reserved and flags==0x1000 and p==0x1000000+self.committed
        assert n>0 and n%65536==0 and n+self.committed<=4<<20
        self.committed+=n
        return p

    def VirtualFree(self,p,n,op,*_):
        assert self.reserved and (p,n,op)==(0x1000000,0,0x8000)
        if self.fault=='release':
            return 0
        self.reserved=False
        return 1

    def GetLastError(self,*_):
        return 5 if self.fault=='unknown' else 2

    def GetFileAttributesW(self,path,*_):
        s=self.utf16(path)
        assert s in (ROOT+'STOP',r'\DiskA\install.a')
        if (s==ROOT+'STOP' and self.fault=='stop') or (s.endswith('install.a') and self.fault=='marker'):
            return 0x20
        return 0xffffffff


def check(exe):
    if not __debug__:
        raise RuntimeError('enable checks')
    for mode,rc in [('internal',80),('nonusb',80),('alias',80),('missing',81),('used',82),
                    ('short',91),('flush',91),('readback',91),('low',20),('marker',20),
                    ('unknown',20),('stop',20),('release',20),('normal',0)]:
        machine=AAC(exe,mode)
        out=machine.run_gate(rc)
        if mode not in ('release','normal'):
            assert not machine.reserved and machine.committed==0
        elif mode=='release':
            assert out.count(b'PCM_OK')==2 and b'FAIL arena' in out and b'END OK' not in out
        else:
            assert out.count(b'PCM_OK')==2 and out.count(b'STOP_OK')==2
            assert b'RELEASE_OK' in out and not machine.reserved
            print('committed',machine.committed)
            return out


if __name__=='__main__':
    check(Path(sys.argv[1]))

"""Stop the actual CE export at its first map lookup. No USB, device, or UI."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from emulate_ce_usb import Machine


class Gate(Machine):
    def OutputDebugStringW(self,message,*_):
        assert self.seen and self.text(message)
        return 0

    def GetTickCount(self,*_):
        return 2345

    def InterlockedCompareExchange(self,addr,new,old,*_):
        assert old==new==0
        return self.word(addr)

    def GetFileAttributesW(self,path,*_):
        name = self.text(path)
        if name==r'\DiskA\i30-aa-safe.opt':
            self.queried=True
            return self.attrs
        if name==r'\DiskA\i30boot.opt':
            return 0x80
        raise AssertionError(name)

    def GetLastError(self,*_):
        assert self.queried
        return self.error

    def GetWindowThreadProcessId(self,window,*_):
        assert window==42
        self.seen=True
        return 0


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Assertions required')
    for entry in (b'I30AutoStartProjection',b'I30ToggleProjection'):
        for attr,error,allowed in ((-1,2,True),(-1,3,False),(-1,5,False),(-1,0,False),
                                   (0x10,2,False),(0x80,2,False)):
            vm=Gate(Path(sys.argv[1]),rom_evidence=Path(sys.argv[2]))
            vm.attrs,vm.error=attr,error
            vm.queried=vm.seen=False
            rva,=[s.address for s in vm.pe.DIRECTORY_ENTRY_EXPORT.symbols if s.name==entry]
            result=vm.run(rva,(42,))
            assert result==0 and vm.queried and vm.seen==allowed,(entry,attr,error,vm.seen)
        print(entry.decode(),'6 gate cases OK')

"""Build and exercise a no-credentials ARM CE storage persistence probe."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import subprocess
from build_ce_minimal import import_assembly, native_sections, pe_image
from inspect_ce_pe import inspect, rom_exports
from oasis_a011_device_contract import ROM_PIN
from emulate_ce_usb import Machine, RAM, MARK
from unicorn.arm_const import UC_ARM_REG_PC
from unicorn.arm_const import UC_ARM_REG_R0

ROOT=Path(__file__).resolve().parents[1]
ROM=Path(os.environ['GD13MY_HOME_EXPORTS'])
API=('CreateFileW','CloseHandle','ReadFile','WriteFile','FlushFileBuffers','GetLastError',
     'LocalFree','CryptProtectData','CryptUnprotectData','MessageBoxW','ExitThread','GetModuleFileNameW')
MEDIA=r'\DiskB\OasisStorage'


class Storage(Machine):
    def __init__(self,exe,stored=None,*,mount=MEDIA,provider=True):
        super().__init__(exe,rom_evidence=ROM)
        self.mount=mount
        self.stored=stored
        self.provider=provider
        self.live={}
        self.written=0

    def GetModuleFileNameW(self,handle,buf,size,*args):
        name=self.mount+r'\Probe.exe'
        self.cpu.mem_write(buf,(name+'\0').encode('utf-16le'))
        return len(name)

    def CreateFileW(self,path,access,share,security,mode,*args):
        assert self.text(path)==MEDIA+r'\OASIS-Storage-Test.bin'
        if mode==3:
            return 4 if self.stored is not None else -1
        assert mode==1 and self.stored is None
        return 5

    def GetLastError(self,*args): return 2
    def FlushFileBuffers(self,*args): return 1

    def WriteFile(self,h,buf,size,count,*args):
        assert h==5 and self.stored is None
        self.stored=bytes(self.cpu.mem_read(buf,size))
        self.written+=1
        self.put(count,size)
        return 1

    def ReadFile(self,h,buf,size,count,*args):
        assert h==4 and size>=len(self.stored)
        self.cpu.mem_write(buf,self.stored)
        self.put(count,len(self.stored))
        return 1

    def blob(self,ptr):
        return bytes(self.cpu.mem_read(self.word(ptr+4),self.word(ptr)))

    def output(self,ptr,data):
        assert not self.word(ptr) and not self.word(ptr+4)
        addr=RAM+256*len(self.live)
        self.cpu.mem_write(addr,data)
        self.live[addr]=data
        self.put(ptr,len(data))
        self.put(ptr+4,addr)
        return 1

    def CryptProtectData(self,src,desc,tag,res,prompt,flag,dst):
        assert not (desc or res or prompt) and flag==1
        return self.output(dst,b'test'+self.blob(tag)+self.blob(src)) if self.provider else 0

    def CryptUnprotectData(self,src,desc,tag,res,prompt,flag,dst):
        assert not (desc or res or prompt) and flag==1
        raw=self.blob(src)
        if not self.provider or not raw.startswith(b'test'+self.blob(tag)):return 0
        return self.output(dst,raw[36:])

    def LocalFree(self,ptr,*args):
        self.live.pop(ptr)
        return 0

    def MessageBoxW(self,*args):return 1

    def ExitThread(self,result,*args):
        self.cpu.reg_write(UC_ARM_REG_R0,result)
        self.cpu.reg_write(UC_ARM_REG_PC,MARK)

    def verify(self,expected,writes=0):
        assert self.run(self.pe.OPTIONAL_HEADER.AddressOfEntryPoint)==expected
        assert not self.live and self.written==writes
        return self.stored


def build():
    if not __debug__ or sha256(ROM.read_bytes()).hexdigest()!=ROM_PIN:raise ValueError('wrong .061 ROM')
    exports=rom_exports(ROM)
    src=ROOT/'src/ce'
    with TemporaryDirectory() as d:
        asm=Path(d)/'imports.S'
        asm.write_text(import_assembly(exports,API),encoding='ascii')
        elf=Path(d)/'probe.elf'
        exe=Path(d)/'Probe.exe'
        subprocess.run([os.environ['GD13MY_HOME_CC'],'-march=armv4t','-marm','-Os','-Wall','-Wextra',
            '-Werror','-fshort-wchar','-ffreestanding','-fno-stack-protector','-fno-unwind-tables',
            '-fno-asynchronous-unwind-tables','-nostdlib','-static',f'-I{src}',f'-Wl,-T,{src/"ce_minimal.ld"}',
            '-o',elf,src/'gates/ce_protection_probe.c',asm,'-lc','-lgcc'],check=True,cwd=d)
        raw=pe_image(*native_sections(elf),api=API)
        exe.write_bytes(raw)
        assert [i['name'] for i in inspect(exe,exports)['imports']]==list(API)
        canary=Storage(exe).verify(1,1)
        Storage(exe,canary).verify(2)
        Storage(exe,b'bad').verify(3)
        Storage(exe,canary,provider=False).verify(3)
        Storage(exe,provider=False).verify(0)
        Storage(exe,mount=r'\DiskA\OasisStorage').verify(0)
        dest=ROOT.parent/'Workspace/astra96/OasisStorage'
        assert dest.resolve()==dest
        dest.mkdir(exist_ok=True)
        out=dest/exe.name
        if not out.exists():
            with out.open('xb') as f:f.write(raw)
        assert out.read_bytes()==raw
        print('6 simulated ARM cases',len(raw),sha256(raw).hexdigest())


if __name__=='__main__':build()

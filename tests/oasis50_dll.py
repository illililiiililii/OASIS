"""PC-only relocation, imports and lifecycle checks on the actual AAC DLL."""
import json
import os
import struct
from pathlib import Path
import pefile
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM,UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0
from oasis50_fixed import Fixed


class Library(Fixed):
    def __init__(self,path):
        self.cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
        self.cpu.mem_map(self.buf,0x101000)
        self.bind(path,self.cpu)
        assert self.call('entry',self.base,1,0)==1

    def bind(self,path,cpu):
        self.cpu=cpu
        base=0x36000000
        cpu.mem_map(0x37000000,4096)
        self.peak=self.committed=self.reserved=self.high=0
        self.image=path.stat().st_size
        with pefile.PE(data=path.read_bytes()) as pe:
            self.static=pe.OPTIONAL_HEADER.SizeOfImage
            self.cpu.mem_map(base,self.static)
            self.cpu.mem_write(base,bytes(pe.get_memory_mapped_image(ImageBase=base)))
            self.sym={s.name.decode():base+s.address for s in pe.DIRECTORY_ENTRY_EXPORT.symbols}
            self.sym['entry50']=base+pe.OPTIONAL_HEADER.AddressOfEntryPoint
            mod,=pe.DIRECTORY_ENTRY_IMPORT
            assert mod.dll.lower()==b'coredll.dll'
            rom=json.loads(Path(os.environ['GD13MY_HOME_EXPORTS']).read_bytes())
            names={e['ordinal']:e['name'] for e in rom['modules']['coredll.dll']['exports']}
            assert {names[e.ordinal] for e in mod.imports}=={'VirtualAlloc','VirtualFree'}
            for i,e in enumerate(mod.imports):
                pc=0x37000000+i*4
                self.cpu.mem_write(base+e.address-pe.OPTIONAL_HEADER.ImageBase,struct.pack('<I',pc))
                self.cpu.mem_write(pc,bytes.fromhex('1eff2fe1'))
                self.cpu.hook_add(UC_HOOK_CODE,self.memory,names[e.ordinal],begin=pc,end=pc)
        self.base=base

    def memory(self,cpu,pc,size,name):
        p,n,op,prot=(cpu.reg_read(UC_ARM_REG_R0+i) for i in range(4))
        a=0x39000000
        if name=='VirtualFree':
            assert self.reserved and (p,n,op)==(a,0,0x8000)
            if self.committed:
                cpu.mem_unmap(a,self.committed)
            self.reserved=self.committed=0
            val=1
        elif op==0x2000:
            assert (p,n,prot)==(0,4194304,4) and not self.reserved
            self.reserved=n
            val=a
        else:
            assert op==4096 and prot==4 and p==a+self.committed and n and n%65536==0
            self.committed+=n
            assert self.committed<=self.reserved
            self.high=max(self.high,self.committed)
            cpu.mem_map(p,n)
            val=p
        cpu.reg_write(UC_ARM_REG_R0,val)

    def detach(self):
        assert self.call('entry',self.base,0,0)==1 and not self.reserved

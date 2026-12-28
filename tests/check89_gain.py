"""Observe complete calls of the ROM stereo resampler in the synthetic lab only."""
from hashlib import sha256
from struct import unpack_from
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R4, UC_ARM_REG_R9, UC_ARM_REG_R5, UC_ARM_REG_R3
from oasis40_saf import TEXT,guest_bytes,inspect_rom,module_details,translate


class Gain:
    def __init__(self,machine):
        rom,read=inspect_rom(machine.image,include_reader=True)
        driver,=[r for r in rom['contents'] if r['name']=='saf7730wav.dll']
        sec,=[s for s in module_details(driver,read)['sections'] if int(s['rva'],16)==0x1000]
        pos=int(sec['stored_va'],16)
        assert __debug__ and sha256(read(pos,sec['size'])[0]).hexdigest()==TEXT
        self.machine=machine
        self.now=machine.clock_ticks
        self.base=int(sec['runtime_va'],16)-0x1000
        self.physical=pos-int(rom['address_alias_delta'],16)-0x1000
        self.transitions=[]
        self.rows=[]
        self.active={}
        for rva in (0x3848,0x3894,0x38ac,0x4628,0x4a8c):
            pc=self.base+rva
            machine.cpu.hook_add(UC_HOOK_CODE,self.edge,begin=pc,end=pc)

    def edge(self,cpu,pc,size,ctx):
        mapping=translate(cpu,pc)
        if mapping is None or mapping.physical!=self.physical+pc-self.base:return
        offset=pc-self.base
        if offset<0x4628:
            owner=cpu.reg_read(UC_ARM_REG_R5)
            state=guest_bytes(self.machine,owner,0x78)
            assert state and len(self.transitions)<8192
            val=cpu.reg_read(UC_ARM_REG_R0 if offset==0x38ac else UC_ARM_REG_R3)
            flag=lambda off:int(bool(unpack_from('<I',state,off)[0]))
            self.transitions.append([self.now(),offset,owner,val,flag(0x10),flag(0x3c),flag(0x44),
                                     unpack_from('<I',state,0x6c)[0]])
            return
        enter=pc==self.base+0x4628
        obj=cpu.reg_read(UC_ARM_REG_R0 if enter else UC_ARM_REG_R4)
        ptr=cpu.reg_read(UC_ARM_REG_R1 if enter else UC_ARM_REG_R9)
        block=guest_bytes(self.machine,obj,0xa0)
        assert block and len(self.rows)<4096
        # No sample-level logging or guest writes. Keep thread interleavings visible.
        field=lambda off:unpack_from('<I',block,off)[0]
        frame=[self.now(),int(enter),obj,ptr,field(0x44),int(bool(field(0x10))),
                          field(0x60),field(0x64),field(0x68),field(0x6c),field(0x70),
                          unpack_from('<i',block,0x74)[0],field(0x78),field(0x84)]
        if enter:
            assert obj not in self.active
            self.active[obj]=frame
        else:
            before=self.active.pop(obj)
            # Only synthetic playback arrays already consumed/produced by the driver.
            for field_index in (4,3):
                lo=before[field_index]
                n=frame[field_index]-lo
                assert 0<=n<=8320 and n%4==0
                data=guest_bytes(self.machine,lo,n) if n else b''
                assert data is not None
                frame.extend((n,sha256(data).hexdigest(),max(map(abs,memoryview(data).cast('h')),default=0)))
        self.rows.append(frame)

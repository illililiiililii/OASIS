"""Observe the .061 rear manager without changing guest MMIO, code or input."""
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_SP, UC_ARM_REG_LR
from oasis79_copy import Copy, pa, launch

# GDdmedia shares these virtual addresses with unrelated CE processes.
PINS={
    0x530c0:'10402de90040a0e12c0094e5', 0x530d0:'0130a0e3303084e50000a0e3',
    0x53104:'04e02de500e0a0e1183092e5', 0x53128:'6b96001b0000a0e304f09de4',
    0x78cb0:'f04f2de914d04de20180a0e1', 0x14648:'1c3094e5853193e7000053e3',
    0x536d0:'0dc0a0e170582de918b08de2', 0x5370c:'b11dffeb283094e50060a0e3',
    0x1ae58:'3a8d01eb08d08de23080bde8', 0x5377c:'b6ffffeb303094e5081094e5',
    0x5369c:'1b9700eb18309fe5003093e5', 0x53794:'199900eb0500a0e118d04be2',
    0x79c24:'361f00eb0040a0e10410a0e1', 0x79c34:'1dfcffeb0410a0e10600a0e1',
    0x79c40:'fb1e00eb7080bde810402de9', 0x53798:'0500a0e118d04be270a89de8',
}


class Media(Copy):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        self.samples79=0
        for pc in PINS:
            self.cpu.hook_add(UC_HOOK_CODE,self.media79,begin=pc,end=pc)

    def issue65(self):
        super().issue65()
        if getattr(self,'reverse64',False) and self.rear_camera.frame_observer is not None:
            # FirstField may have two valid numbers despite a partial plane
            # earlier. Keep all eight pairs even then, without delaying input.
            self.rear_camera.frame_observer.minimum_pairs=8

    def media79(self,c,pc,size,ctx):
        if not getattr(self,'reverse64',False) or self.samples79>=64:
            return
        ptr=pa(c,pc)
        if ptr is None or not self.contains_ram(ptr,12) or bytes(c.mem_read(ptr,12)).hex()!=PINS[pc]:
            return
        self.samples79+=1
        args=[c.reg_read(UC_ARM_REG_R0+i) for i in range(4)]
        if pc in (0x1ae58,0x5369c):
            sp=c.reg_read(UC_ARM_REG_SP)
            for j in range(2):
                phys=pa(c,sp+4*j)
                if phys is None or not self.contains_ram(phys,4):
                    return
                args.append(int.from_bytes(c.mem_read(phys,4),'little'))
        self.log79('media',pc=hex(pc),lr=hex(c.reg_read(UC_ARM_REG_LR)),args=args)


if __name__=='__main__':
    launch(Media)

"""Identify the caller of a native re-arm without issuing or rescheduling any touch."""
from hashlib import sha256
import sys
import pefile
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R1,
                              UC_ARM_REG_R4, UC_ARM_REG_R5)
from gd13my_arm import instruction
from oasis85_route import Route85, home, phone, STEPS84, RESUME
from check89_live import lab, ROOT

STOCK='9bd1cc489d56ae93f0c169e58111a9f94e5a8f297e2c03169253f73d76152056'


def sites():
    raw=lab.NAV.read_bytes()
    if sha256(raw).hexdigest()!=STOCK:raise ValueError('unexpected stock NAV')
    i=pefile.PE(data=raw,fast_load=True)
    probes=(0xa0bd8,0xa0bfc,0xa0c70,0x119cf4,0x119d5c,0xab724)
    return {pc:int.from_bytes(i.get_data(pc-i.OPTIONAL_HEADER.ImageBase,4),'little') for pc in probes}


class Trace(Route85):
    after_release85=True

    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        owners={}
        def watch(cpu,pc,size,word):
            if (self.sequence65<12 or size!=4 or instruction(cpu,0x283f74)!=0x327050
                    or instruction(cpu,pc)!=word):
                return
            obj=cpu.reg_read(UC_ARM_REG_R0 if pc in (0xa0bd8,0x119cf4) else UC_ARM_REG_R5)
            arg=cpu.reg_read(UC_ARM_REG_R1 if pc==0xa0bd8 else UC_ARM_REG_R4)
            lr=cpu.reg_read(UC_ARM_REG_LR)
            pointer=lambda base,k:instruction(cpu,base+k) if base and not base&3 else None
            if pc==0xa0bd8:
                values=[arg,pointer(obj,0x14),pointer(obj,0x6f8)]
            elif pc==0x119cf4:
                values=[pointer(obj,0x7d60)]
            else:
                values=[]
            # No user strings or raw object pointers in the journal.
            print('cause89',self.sequence65,self.clock_ticks(),hex(pc),hex(lr),
                  owners.setdefault(obj,len(owners)+1),*values,flush=True)
        for pc,word in sites().items():
            self.cpu.hook_add(UC_HOOK_CODE,watch,word,begin=pc,end=pc)


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2:
        raise ValueError('isolated menu only')
    tag=sys.argv[1]
    versions={'ready85menupaint87cause89':44,'ready85repaint87tracecause89':43}
    version=next((v for key,v in versions.items() if tag.startswith(key)),None)
    if not tag.isascii() or not tag.isalnum() or version is None or (ROOT/tag).exists():
        raise ValueError('new offline PC43 or PC44 tag required')
    Trace.observe87=version==43
    sites()
    STEPS84[14]=(*STEPS84[14][:3],0)
    STEPS84[16]=((6,110,328,307),RESUME,'89 148',0)
    STEPS84[17]=((17,15,92,55),STEPS84[13][1],'53 32',1050000)
    home.Home=Trace
    sys.argv[1:]=['--menu80',tag]
    phone.main(audio50='claim56',offline55=tag,map65=version)

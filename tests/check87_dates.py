"""Isolated .061 simulation only. Contrast the stock time-zone argument in volatile RAM."""
from unittest.mock import patch
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_SP
from gd13my_arm import translate
from check87_time import hooks,panel
from emulate_gd13my import TIMER_HZ


class Dates(panel.Observe):
    corrected=False
    local_fixture=False

    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        if self.local_fixture:
            # A calendar source in KST on the virtual guest clock, independent
            # of host speed. Never feed this fixture to a TLS or vehicle test.
            import time
            epoch=int(time.time())
            start=self.clock_ticks()
            self.eps.now=lambda:epoch+(self.clock_ticks()-start)/TIMER_HZ
            self.eps.offset=9*3600
            self.log87('local_fixture',[epoch,start,TIMER_HZ,self.eps.offset])
        hooks(self)
        def before(cpu,pc,size,data):
            # Reject any other module mapping, ABI, date buffer or repeated call.
            loc=translate(cpu,pc)
            if not loc or loc.physical is None or not self.contains_ram(loc.physical,4):
                return
            def word(at):
                return int.from_bytes(cpu.mem_read(at,4),'little')
            if word(loc.physical)!=0xeb07ebcf:  # .061 BL 0x284258 from 0x89314
                return
            arg=cpu.reg_read(UC_ARM_REG_R0)
            if self.corrected or arg!=cpu.reg_read(UC_ARM_REG_SP)+0x2c or arg&3:
                raise ValueError('unexpected clock call')
            base=translate(cpu,arg)
            if (not base or base.physical is None or (arg&4095)+172>4096 or not self.contains_ram(base.physical,172)
                    or word(base.physical)!=(-540&0xffffffff)):
                raise ValueError('unverified clock argument')
            # No DST in KST. Leave the stock bias, standard name, CE validation
            # and real setter intact. No TLS connection and no physical media.
            for at in (0x44,0x98):
                cpu.mem_write(base.physical+at,bytes(20))
            self.log87('date_control','zeroed two transitions and seasonal bias fields only')
            self.corrected=True
        self.cpu.hook_add(UC_HOOK_CODE,before,begin=0x89314,end=0x89314)

    def operator_input(self):
        if self.shell and not self.corrected:
            self.closing.set()
            raise ValueError('did not observe exact setter')
        super().operator_input()


if __name__=='__main__':
    import sys
    if not __debug__ or sys.argv[2:] not in ([],['--local-fixture']) or len(sys.argv)<2:
        raise ValueError('fresh virtual tag required')
    Dates.local_fixture=bool(sys.argv[2:])
    with patch.object(panel,'Observe',Dates):
        panel.run(sys.argv[1],clock=True,gate=True)

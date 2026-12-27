"""Trace .061 message paths in a disposable CE guest. No call injection."""
import sys
from unicorn import UC_HOOK_BLOCK, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R3
from gd13my_arm import instruction
from oasis84_menu import Guidance84, home, phone, STEPS84, STAR

RESUME='a0e613c26b12e115e12921d0192f36ac502050efd06fa70750842e97696999c8'


class Route85(Guidance84):
    current85=None
    after_release85=False
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        if self.observe87:
            observe87(self)
        self.path85=[]
        self.owner85={}
        self.released85=set()
        from unicorn.arm_const import UC_ARM_REG_R2, UC_ARM_REG_R10
        def gate(c,pc,size,_):
            if self.sequence65<12 or size!=4 or instruction(c,0x283f74)!=0x327050:
                return
            if pc in (0x119cf4,0x119d68):
                value=hex(c.reg_read(UC_ARM_REG_LR))
            elif pc==0xab9a8:
                value=c.reg_read(UC_ARM_REG_R10)
            elif pc in (0x119d60,0x119dd8):
                value=int(bool(c.reg_read(UC_ARM_REG_R0)))
            else:
                value=c.reg_read(UC_ARM_REG_R2)
            if pc in (0x119cf4,0x119d68):
                self.released85.discard(self.sequence65)
            if pc==0xab724:
                self.released85.add(self.sequence65)
            print('gate85',self.sequence65,self.clock_ticks(),hex(pc),value,flush=True)
        for pc in (0x119cf4,0x119d68,0x119d2c,0x119da4,0x119d5c,0x119dd4,
                   0x119d60,0x119dd8,0xab724,0xab9a8,0xab9d0):
            self.cpu.hook_add(UC_HOOK_CODE,gate,begin=pc,end=pc)
        self.cpu.hook_add(UC_HOOK_BLOCK,self.block85,begin=0xab8d8,end=0xac300)
        for pc in (0xab8dc,0x1016f0,0x101718,0x1f4dc,0x89430,0x2cf1f4):
            self.cpu.hook_add(UC_HOOK_CODE,self.point85,begin=pc,end=pc)

    def save(self,name):
        # Separate readiness trial only. Keep capturing the display, including
        # blocked intervals. Never consume, repeat or re-time a submitted tap.
        seq=getattr(self,'sequence65',None)
        if (self.after_release85 and name=='lcd' and seq in (14,16)
                and seq not in self.released85):
            return super(Guidance84,self).save(name)
        return super().save(name)

    def issue65(self):
        # End only after the final native map has been captured by the test.
        super().issue65()
        if self.sequence65==18 and len(self.plan)==1 and self.plan[0][1]=='end':
            self.plan=[(min(self.plan[0][0],self.clock_ticks()+1500000),'end')]

    observe87=False

    def point85(self,c,pc,size,_):
        if self.sequence65<14 or size!=4 or instruction(c,0x283f74)!=0x327050:
            return
        if pc==0xab8dc:
            kind=c.reg_read(UC_ARM_REG_R3)
            if kind in (0x201,0x202):
                self.current85=(self.sequence65,kind,self.clock_ticks())
                self.path85=[]
        if not self.current85:
            return
        if pc==0x2cf1f4:
            print('path85',*self.current85,self.clock_ticks(),self.path85,flush=True)
            self.current85=None
        elif pc!=0xab8dc:
            arg=c.reg_read(UC_ARM_REG_R0)
            print('point85',*self.current85,self.clock_ticks(),hex(pc),
                  hex(c.reg_read(UC_ARM_REG_LR)),self.owner85.setdefault(arg,len(self.owner85)),flush=True)

    def block85(self,c,pc,size,_):
        if self.current85 and len(self.path85)<128:
            self.path85.append(hex(pc))


def observe87(guest):
    """PC43 only. Compare native dispatch owner and map child without changing either."""
    from unicorn.arm_const import UC_ARM_REG_R9
    last=None
    def probe(c,pc,size,_):
        nonlocal last
        if guest.sequence65<11 or size!=4 or instruction(c,0x283f74)!=0x327050:
            return
        msg=c.reg_read(UC_ARM_REG_R9)
        target,kind=(instruction(c,msg+x) for x in (0,4))
        # PC43 home_state entry, entry_owner, entry_tick and four entry bytes.
        entry,owner,tick,bits=(instruction(c,0xdf932c+x) for x in (72,76,84,184))
        if None in (target,kind,entry,owner,tick,bits):
            return
        key=entry,owner,tick,bits
        if key!=last or kind in (15,0x201,0x202,0x215):
            print('observe',guest.clock_ticks(),guest.sequence65,hex(pc),hex(kind),
                  target==entry,target==owner,hex(entry),hex(owner),tick,bits.to_bytes(4,'little').hex(),flush=True)
            last=key
    for x in (0xab8d8,0xab8dc):
        guest.cpu.hook_add(UC_HOOK_CODE,probe,begin=x,end=x)


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2 or not sys.argv[1].isascii() or not sys.argv[1].isalnum():
        raise ValueError('new PC tag required')
    tag=sys.argv[1]
    # One independent resume attempt. Do not synthesize another tap on failure.
    Route85.after_release85=tag.startswith('ready85')
    delay=0 if Route85.after_release85 else 350000 if tag.startswith('early85') else 600000
    STEPS84[14]=(*STEPS84[14][:3],delay)
    STEPS84[16]=((6,110,328,307),RESUME,'89 148',delay)
    STEPS84[17]=((17,15,92,55),STAR,'53 32',1050000)
    home.Home=Route85
    sys.argv[1:]=['--menu80',tag]
    version=39 if tag.startswith('ready85post86') else 37 if tag.startswith('ready85guard') else 22
    if tag.startswith('ready85expose87'):
        version=42
    if tag.startswith('ready85repaint87'):
        version=43
        Route85.observe87=tag.startswith('ready85repaint87trace')
    if tag.startswith('ready85menupaint87'):
        version=44
    phone.main(audio50='claim56',offline55=tag,map65=version)

"""Trace the camera lead and window call at observed CE user-mode boundaries."""
import sys
from collections import Counter
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_LR

from oasis83_window import Window83, SITES, PINS, launch, owner_token

# coredll .061 ARM veneers. Classify the message only, never log payloads.
MESSAGES = {0x40024d20: ('CallWindowProc', UC_ARM_REG_R2),
            0x40024d54: ('SendMessage', UC_ARM_REG_R1),
            0x40025038: ('DefWindowProc', UC_ARM_REG_R1)}
ALLOWED = {1,2,3,5,6,7,8,10,15,20,24,28,32,36,70,71,129,130,131,132,133,134,
           256,257,269,270,271,273,275,512,513,514,641,642}

class Dispatch84(Window83):
    profile84=False
    exact84=False

    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        if self.exact84:
            from unicorn import UC_HOOK_CODE
            # One fixed callsite. Match BL and return by thread and stack.
            for pc in (0x40078c04,0x40078c08,0x40077a5c,0x40077a20):
                self.cpu.hook_add(UC_HOOK_CODE,self.char84,begin=pc,end=pc)

    def char84(self,c,pc,size,ctx):
        if not self.phase83:
            return
        from unicorn.arm_const import UC_ARM_REG_SP
        token=owner_token(c)
        key=token,c.reg_read(UC_ARM_REG_SP)
        if pc==0x40078c04:
            if key in self.live84 or not token:
                raise ValueError('ambiguous CRT frame')
            self.live84[key]=self.clock_units
            self.char_counts84['entered']+=1
        elif pc==0x40078c08:
            start=self.live84.pop(key,None)
            if start is None:
                self.char_counts84['outside']+=1
                return
            delta=self.clock_units-start
            self.char_counts84['returned']+=1
            self.char_counts84['elapsed']+=delta
            self.char_counts84['max']=max(self.char_counts84['max'],delta)
        else:
            self.char_counts84['spill_site' if pc==0x40077a5c else 'buffer_site']+=1
    ordinal83=True
    exports83=set()

    def add78(self,event,**data):
        super().add78(event,**data)
        if self.profile84 and event=='camera75' and data['seq']<=8:
            if tuple(data['primary'])!=(0x84000000,800,480,3200,1534400):
                raise ValueError('unexpected rear primary geometry')
            # Observe exact physical pixels, not the LCD with only UYVY removed.
            from hashlib import sha256
            memory=self.cpu.mem_read(0x84000000,1534400)
            packed=b''.join(memory[y:y+1600] for y in range(0,len(memory),3200))
            self.log79('primary84',seq=data['seq'],edge=data['edge'],sha=sha256(packed).hexdigest(),
                       filled=sum(1 for y in range(0,len(packed),1600) if any(packed[y:y+1600])))

    def split83(self,phase):
        if self.phase83 and self.exact84:
            self.log79('chars84',stage=self.phase83,counts=self.char_counts84,
                       pending=len(self.live84))
        self.live84={}
        self.char_counts84=Counter()
        if self.phase83:
            self.log79('dispatch84', stage=self.phase83, events=self.calls84,
                       overflow=self.overflow84, edges=self.edges84.most_common(60))
            if self.profile84:
                self.log79('profile84',stage=self.phase83,frequency=self.frequency84.most_common(48),
                           times=self.times84.most_common(48),returns=self.returns84.most_common(32))
        super().split83(phase)
        self.frequency84=Counter()
        self.times84=Counter()
        self.returns84=Counter()
        self.open84={}
        self.calls84=[]
        self.overflow84=0
        self.edges84=Counter()
        self.last84={}

    def service_block(self,cpu,address,size,data):
        if self.phase83:
            token=owner_token(cpu) or '?'
            pc=self.last84.get(token,0)
            self.last84[token]=address
            if 0x10000<=address<0x40000000 and pc>=0x40000000:
                self.edges84[(token,hex(pc),hex(address),hex(cpu.reg_read(UC_ARM_REG_LR)))]+=1
            if self.profile84:
                if pc>=0x80000000 and 0x40000000<=address<0x80000000:
                    self.returns84[(token,hex(address),hex(cpu.reg_read(UC_ARM_REG_LR)))]+=1
                # Only the outer observed interval; no double credit for nested CRT.
                active=self.open84.get(token)
                if active and active[0]==address:
                    self.times84[(token,hex(active[1]),hex(address))]+=self.clock_units-active[2]
                    del self.open84[token]
                if address in (0x40026bd4,0x4005ab6c,0x4005ab8c,0x4005abb8,0x4005abe8,
                               0x4005b030,0x4005b050,0x4005b07c,0x4005b0ac,0x40065ce0,
                               0x40065d24,0x4005af0c,0x40077860,0x40024dec,0x40024d20):
                    lr=cpu.reg_read(UC_ARM_REG_LR)
                    self.frequency84[(token,hex(address),hex(lr))]+=1
                    self.open84.setdefault(token,(lr,address,self.clock_units))
            if address in MESSAGES:
                name,reg=MESSAGES[address]
                code=cpu.reg_read(reg)
                if len(self.calls84)<96:
                    handle=cpu.reg_read(UC_ARM_REG_R1 if reg==UC_ARM_REG_R2 else UC_ARM_REG_R0)
                    self.calls84.append([self.clock_units-self.start83,token,name,hex(handle),
                                         code if code in ALLOWED else None,hex(cpu.reg_read(UC_ARM_REG_LR))])
                else:
                    self.overflow84+=1
        super().service_block(cpu,address,size,data)

if __name__=='__main__':
    from check80_rear_owner import load
    base,image=load()
    SITES[0x78d38]='c12200ebc7d800ea000053e3'
    for site in (0x534e0,0x5350c,0x5351c,0x26c24,0x26c28,0x53520,0x53554):
        PINS[site]=image[site-base:site-base+12].hex()
    Dispatch84.exact84=sys.argv[-1].startswith('exact84')
    Dispatch84.profile84=Dispatch84.exact84 or sys.argv[-1].startswith('profile84')
    launch(Dispatch84,map65=27)

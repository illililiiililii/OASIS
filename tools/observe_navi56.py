"""Passive .061 GDdNavi IAT and WNDPROC probes, phone-free pre-map trial."""
from collections import Counter
import json
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_SP
from gd13my_arm import instruction
from observe_ce_dispatch import owner_token


# VA of import thunk literal -> IAT VA and label, checked against .061.
IMPORTS = {0x283f74:(0x327050,"register"), 0x283f84:(0x327054,"create"),
           0x2cf140:(0x327384,"wait"), 0x2cf200:(0x3273b4,"get"),
           0x283ed4:(0x327028,"sleep"), 0x283e94:(0x327018,"send")}


class Navigator:
    def __init__(self,g):
        self.g=g
        self.procs=set()
        self.returns=set()
        self.inflight={}
        self.ids={}
        self.windows={}
        self.counts=Counter()
        # .061 COREDLL!RegisterClassW includes classes registered from a DLL.
        g.cpu.hook_add(UC_HOOK_CODE,self.register,begin=0x40050f60,end=0x40050f60)
        for end in IMPORTS:
            g.cpu.hook_add(UC_HOOK_CODE,self.entry,begin=end-12,end=end-12)

    def note(self,**row):
        with self.g.output.with_suffix('.nav56.jsonl').open('a') as f:
            print(json.dumps(dict(t=self.g.clock_ticks(),**row)),file=f)

    def identity(self,cpu):
        owner=owner_token(cpu)
        if owner is None:return
        return self.ids.setdefault(owner,len(self.ids)+1)

    def register(self,cpu,pc,size,_):
        arg=cpu.reg_read(UC_ARM_REG_R0)
        if not arg or arg%4:return
        proc=instruction(cpu,arg+4)
        if proc and 0x10000<=proc<0x80000000 and proc%4==0 and proc not in self.procs and len(self.procs)<512:
            self.procs.add(proc)
            cpu.hook_add(UC_HOOK_CODE,self.receive,begin=proc,end=proc)

    def entry(self,cpu,pc,size,_):
        slot,name=IMPORTS[pc+12]
        if size!=4 or instruction(cpu,pc+12)!=slot or instruction(cpu,pc+8)!=0xe12fff1c:return
        tid=self.identity(cpu)
        if tid is None:return
        lr=cpu.reg_read(UC_ARM_REG_LR)
        arg=cpu.reg_read(UC_ARM_REG_R0)
        if name=="register":
            proc=instruction(cpu,arg+4)
            if proc and 0x10000<=proc<0x310000 and proc%4==0 and proc not in self.procs:
                self.procs.add(proc)
                cpu.hook_add(UC_HOOK_CODE,self.receive,begin=proc,end=proc)
                self.note(action=name,tid=tid,proc=hex(proc))
            return
        if not (0x10000<=lr<0x310000 and lr%4==0):return
        if lr not in self.returns:
            if len(self.returns)>=256:return
            self.returns.add(lr)
            cpu.hook_add(UC_HOOK_CODE,self.back,begin=lr,end=lr)
        self.counts[tid]+=1
        duration=arg if name=="sleep" else cpu.reg_read(UC_ARM_REG_R1) if name=="wait" else None
        self.inflight[tid,lr,cpu.reg_read(UC_ARM_REG_SP)]=(self.g.clock_ticks(),name,duration)

    def back(self,cpu,pc,size,_):
        tid=self.identity(cpu)
        pending=self.inflight.pop((tid,pc,cpu.reg_read(UC_ARM_REG_SP)),None)
        if not pending:return
        start,name,duration=pending
        if name=="create":
            hwnd=cpu.reg_read(UC_ARM_REG_R0)
            if hwnd:self.windows[hwnd]=tid
        if self.g.clock_ticks()-start>=32768:
            self.note(action=name,tid=tid,caller=hex(pc-4),start=start,ms=duration)

    def receive(self,cpu,pc,size,_):
        if cpu.reg_read(UC_ARM_REG_R1)!=0x4a:return
        hwnd=cpu.reg_read(UC_ARM_REG_R0)
        if hwnd in self.g.window_numbers:
            self.note(action="copy",tid=self.identity(cpu),created=self.windows.get(hwnd),
                      nav=instruction(cpu,0x283f74)==0x327050,proc=hex(pc),win=self.g.window_numbers[hwnd],route=self.g.route56.get(hwnd))

"""Read-only CPU probe of a disposable .061 CE guest. Keep original LCD gates."""
import json
import struct
import sys
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP
from gd13my_arm import cp15,translate,word
from oasis78_rear import Rear78,home,phone,acquisition
from oasis78_composite import explain
from oasis76_ddi import attach

BASE=0x84000000
PITCH=3200


def aliases(run):
    """Include XN pages. Only aligned mappings independently verified at both ends."""
    c=run.cpu
    ctl=cp15(c,2,2)
    split=ctl&7
    if not cp15(c,1)&1 or ctl&(1<<31):return
    cut=4096>>split
    tables=[] if ctl&16 else [(0,cut,cp15(c,2)&~((1<<(14-split))-1))]
    if split and not ctl&32:tables.append((cut,4096,cp15(c,2,1)&~16383))
    for first,last,base in tables:
        if not run.contains_ram(base+4*first,4*(last-first)):continue
        for i,(l1,) in enumerate(struct.iter_unpack('<I',c.mem_read(base+4*first,4*(last-first))),first):
            if l1&3==2 and l1&0xfff00000==BASE:
                yield i<<20
            if l1&3==1 and run.contains_ram(l1&~1023,1024):
                for j,(pte,) in enumerate(struct.iter_unpack('<I',c.mem_read(l1&~1023,1024))):
                    if pte&2 and pte&~4095==BASE:yield i<<20|j<<12


def pa(c,va):
    obj=translate(c,va)
    return obj.physical if obj else None


class Probe(Rear78):
    def log79(self,kind,**kw):
        row=dict(kind=kind,tick=self.clock_ticks(),frame=self.rear_camera.frames,**kw)
        with (self.output.parent/'gfx79.jsonl').open('a',encoding='ascii') as f:
            print(json.dumps(row),file=f)

    def begin79(self):
        self.seen=set()
        self.hooks=[]
        self.prev79=None
        cpu=self.cpu
        bases={BASE}|set(aliases(self))
        self.log79('arm',aliases=sorted(bases),active=self.display.active)
        for base in bases:
            for row in (4,92,240,409):
                addr=base+row*PITCH+160
                expected=BASE+row*PITCH+160
                if base!=BASE and pa(cpu,addr)!=expected:continue
                hook=cpu.hook_add(UC_HOOK_MEM_WRITE,self.write79,(row,expected),begin=addr,end=addr+15)
                self.hooks.append(hook)
        attach(self,self.output.parent)

    def write79(self,c,kind,addr,size,value,ctx):
        row,expected=ctx
        where=pa(c,addr)
        if addr!=expected and not (where and expected<=where<expected+16):return
        pc=c.reg_read(UC_ARM_REG_PC)
        lr=c.reg_read(UC_ARM_REG_LR)
        key=any((value>>(i*8))&65535==0xf818 for i in range(0,size-1,2))
        event=(pc,lr,row,key,not value)
        if event in self.seen or len(self.seen)>=64:return
        self.seen.add(event)
        sp=c.reg_read(UC_ARM_REG_SP)
        codes=[]
        for j in range(96):
            p=pa(c,sp+4*j)
            if p is None or not self.contains_ram(p,4):break
            addr0=word(c,p)
            if addr0%4 or addr0<0x10000:continue
            ret=pa(c,addr0-4)
            if ret and self.contains_ram(ret,4):
                ins=word(c,ret)
                if ins&0x0f000000==0x0b000000 or ins&0x0ffffff0==0x012fff30:
                    codes.append(hex(addr0))
        self.log79('write',pc=hex(pc),lr=hex(lr),pa=pa(c,pc),row=row,key=key,
                   zero=not value,size=size,stack=codes[:14])

    def issue65(self):
        if (self.output.parent/'input').exists():return
        op=self.plan[0][1]
        if op=='rear':self.begin79()
        if op=='clear':
            for h in self.hooks:self.cpu.hook_del(h)
            self.log79('off',events=len(self.seen))
        super().issue65()

    def write_mmio(self,cpu,offset,size,value,target):
        result=super().write_mmio(cpu,offset,size,value,target)
        if getattr(self,'reverse64',False) and target[0]==0x48050000 and offset==0x440:
            sig=(self.display.active,self.display.uyvy,self.display.color_key,self.display.global_alpha)
            if sig!=self.prev79:
                self.log79('latch',pc=hex(cpu.reg_read(UC_ARM_REG_PC)),state=sig)
                self.prev79=sig
        return result


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2 or not sys.argv[1].isascii() or not sys.argv[1].isalnum():
        raise ValueError('new offline run name required')
    tag=sys.argv[1]
    home.Home=Probe
    sys.argv[1:]=['--preview66',tag]
    phone.main(audio50='claim56',offline55=tag,map65=18)
    folder=home.lab.WORK/'astra62'/tag
    rows=[json.loads(s) for s in (folder/'camera78.jsonl').read_text().splitlines()]
    print(explain(rows))
    acquisition([r for r in rows if r.get('seq',0)<=8])
    acquisition(rows)

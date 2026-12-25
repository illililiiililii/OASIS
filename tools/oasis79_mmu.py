"""Order .061 page table, ledger and MMU register accesses in isolated RAM."""
from unicorn import UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MEM_READ
from oasis76_bridge import sandbox, DSP, OUTPUT, EXIT, REGS, put, word, ret
from gates45_dsp import UC_HOOK_CODE, UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_LR


def trace(length, stuck=False):
    if not __debug__ or length not in (768000,770048):
        raise ValueError('scratch sizes only')
    cpu,root,leaf,counts,bank,req,out=sandbox()
    events=[]
    def memory(c,kind,a,n,value,_):
        if root<=a<leaf+16384:
            events.append('table')
        elif counts<=a<counts+64:
            events.append('count')
        else:
            offset=a-bank
            if n!=4 or offset!=0x60:raise ValueError('unexpected register')
            action='read' if kind==UC_MEM_READ else 'write'
            events.append((action,hex(c.reg_read(UC_ARM_REG_PC)),offset,
                           word(c,a) if action=='read' else value))
    def ledger(c,pc,n,_):
        events.append('ledger')
        ret(c,0)
    def fault(c,pc,n,_):
        # Ignore one simulated register write. Never change program control flow.
        if stuck:put(c,bank+0x60,0)
    cpu.hook_add(UC_HOOK_MEM_WRITE,memory,begin=root,end=leaf+16383)
    cpu.hook_add(UC_HOOK_MEM_WRITE,memory,begin=counts,end=counts+63)
    cpu.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,memory,begin=bank,end=bank+127)
    cpu.hook_add(UC_HOOK_CODE,ledger,begin=0x102569b4,end=0x102569b4)
    cpu.hook_add(UC_HOOK_CODE,fault,begin=0x10258578,end=0x10258578)
    def invoke(pc,size):
        events.clear()
        put(cpu,bank+0x60,0)
        for i,arg in enumerate([0,OUTPUT,DSP,size,0]):put(cpu,req+4*i,arg)
        for r,arg in zip(REGS,(0,req,out,0)):cpu.reg_write(r,arg)
        cpu.reg_write(UC_ARM_REG_SP,0x2000fff0)
        cpu.reg_write(UC_ARM_REG_LR,EXIT)
        cpu.emu_start(pc,EXIT,count=50000)
        if cpu.reg_read(UC_ARM_REG_PC)!=EXIT:raise ValueError('incomplete')
        def pos(label):
            return 1+max((i for i,e in enumerate(events) if e==label),default=-1)
        return dict(size=size,ok=cpu.reg_read(REGS[0]),events=len(events),
                    last_table=pos('table'),last_count=pos('count'),ledger=pos('ledger'),
                    accesses=[[i+1,*e] for i,e in enumerate(events) if isinstance(e,tuple)],
                    scratch=word(cpu,bank+0x60),entries=sum(word(cpu,counts+i*4) for i in range(16)))
    setup=invoke(0x10256174,length)
    # Two separate scratch calls for observation only. A failed or unproven
    # transaction never returns this scratch pool to another owner.
    undo=invoke(0x102561b8,setup['entries']*4096)
    return dict(stuck=stuck,setup=setup,undo=undo,physical_release=False)


if __name__=='__main__':
    import json
    print(json.dumps([trace(n,f) for n in (768000,770048) for f in (False,True)],indent=2))

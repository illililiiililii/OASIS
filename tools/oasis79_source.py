"""Trace .061 DDI sources in a disposable, offline profile 19 CE guest."""
import json
import sys
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_SP, UC_ARM_REG_LR
from oasis79_key import Rear78, home, phone, pa, word, acquisition, explain, BASE, PITCH
from oasis76_ddi import attach


class Source(Rear78):
    def entry79(self, c, pc, size, user):
        if self.count79>=128:
            return
        dst,stride,src,pitch = [c.reg_read(UC_ARM_REG_R0+i) for i in range(4)]
        ptr = pa(c,dst)
        if ptr is None or not BASE<=ptr<BASE+480*PITCH:
            return
        sp=c.reg_read(UC_ARM_REG_SP)
        def stack(off):
            t=pa(c,sp+off)
            if t is not None and self.contains_ram(t,4):return word(c,t)
        fill=pc==0xc08e9fcc
        width=pitch*2 if fill else stack(0)
        height=stack(0 if fill else 4)
        sample=[]
        if not fill and width and height and 0<width<=3200 and 0<height<=480:
            for y in (0,height//2,height-1):
                for x in (0,width//4*2,width-2):
                    va=(src+y*pitch+x)&0xffffffff
                    srcpa=pa(c,va)
                    if srcpa is not None and self.contains_ram(srcpa,2) and not srcpa%2:
                        pixel=int.from_bytes(c.mem_read(srcpa,2),'little')
                        sample.append([y,x,hex(srcpa),pixel==0xf818,pixel==0])
        self.count79+=1
        row=dict(t=self.clock_ticks(),frame=self.rear_camera.frames,fill=fill,
                 lr=hex(c.reg_read(UC_ARM_REG_LR)),dst=hex(ptr),stride=stride,
                 zero=fill and not (src&65535),key=fill and src&65535==0xf818,
                 shape=[width,height],src=None if fill else hex(src),pitch=None if fill else pitch,
                 samples=sample)
        with (self.output.parent/'source79.jsonl').open('a',encoding='ascii') as f:
            print(json.dumps(row),file=f)

    def issue65(self):
        if (self.output.parent/'input').exists():return
        op=self.plan[0][1]
        if op=='rear':
            self.count79=0
            attach(self,self.output.parent)
            self.handles79=[self.cpu.hook_add(UC_HOOK_CODE,self.entry79,begin=pc,end=pc)
                            for pc in (0xc08e9fcc,0xc08ea0e8)]
        if op=='clear':
            for h in self.handles79:self.cpu.hook_del(h)
        super().issue65()
        if op=='rear':
            # Only the original eight diagnostic pairs. No delay or changes
            # to camera clock, input schedule or LCD success criteria.
            probe=self.rear_camera.frame_observer
            if probe.base or probe.seen:raise ValueError('late observer')
            self.rear_camera.frame_observer=type(probe)(probe.run)


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2 or not sys.argv[1].isascii() or not sys.argv[1].isalnum():
        raise ValueError('fresh offline tag required')
    tag=sys.argv[1]
    home.Home=Source
    sys.argv[1:]=['--preview66',tag]
    phone.main(audio50='claim56',offline55=tag,map65=19)
    folder=home.lab.WORK/'astra62'/tag
    rows=[json.loads(s) for s in (folder/'camera78.jsonl').read_text().splitlines()]
    print(explain(rows))
    acquisition(rows)

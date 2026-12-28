"""Read-only CE loader evidence. Follow relocated GDdmedia -> HMI -> gFile IATs."""
from struct import pack,unpack_from
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_SP
from oasis53_arm import REG
from oasis79_copy import pa
from observe_ce_dispatch import owner_token
from oasis89_native_gcf import index_layout


class Observer:
    def __init__(self,guest,data):
        self.g=guest
        self.rows=[]
        self.bad=0
        self.base=None
        self.frames={}
        ix,n,_,_=index_layout(data)
        self.guid={data[ix+i*20:ix+i*20+16]:i for i in range(n)}
        assert len(self.guid)==n==675
        self.types={i:data[unpack_from('<I',data,24)[0]+unpack_from('<I',data,ix+i*20+16)[0]+2]
                    for i in range(n)}
        for pc,(pin,iat,rva) in {
                0x14e40:('34309fe50600a0e1',0x9f258,0x2594),
                0x11d20:('74309fe50810a0e1',0x9f234,0x2700),
                0x7e394:('64309fe50710a0e1',0x9f250,0x2ef4)}.items():
            guest.cpu.hook_add(UC_HOOK_CODE,self.find,(bytes.fromhex(pin),iat,rva),begin=pc,end=pc)

    def read(self,va,n):
        if va is None or va<0x10000 or va>0x7fffffff-n:return None
        c=self.g.cpu
        p=pa(c,va)
        if p is None or not self.g.contains_ram(p,n) or pa(c,va+n-1)!=p+n-1:return None
        return bytes(c.mem_read(p,n))

    def word(self,addr):
        b=self.read(addr,4)
        return int.from_bytes(b,'little') if b else 0

    def find(self,c,pc,size,ctx):
        if self.base is not None:return
        pin,iat,rva=ctx
        if self.read(pc,len(pin))!=pin:return
        hmi=self.word(iat)-rva
        gf=self.word(hmi+0x9120)-0x4e04
        if min(hmi,gf)<0x10000 or (hmi|gf)&4095:
            self.bad+=1
            return
        self.base=gf
        self.rows.append(('bind',self.g.clock_ticks(),hex(pc),hex(hmi),hex(gf)))
        for r in [0x4e04,0x4f14,0x4f18,0x4fb8,0x4fdc,0x500c,0x33e8,0x33fc,0x511c]:
            c.hook_add(UC_HOOK_CODE,self.observe,r,begin=gf+r,end=gf+r)

    def observe(self,c,pc,size,r):
        tid=owner_token(c)
        if tid is None:return
        now=self.g.clock_ticks()
        if r==0x4e04:
            if self.read(pc,8)!=bytes.fromhex('0dc0a0e10f002de9'):return
            key=pack('<4I',*[c.reg_read(reg) for reg in REG[1:]],self.word(c.reg_read(UC_ARM_REG_SP)))
            if key not in self.guid:return
            i=self.guid[key]
            if tid in self.frames or len(self.rows)>4000:raise RuntimeError('unexpected loader nesting or count')
            self.frames[tid]=[i,self.types[i],now,[]]
        elif tid in self.frames:
            item=self.frames[tid]
            rc=c.reg_read(REG[0])
            if r==0x511c:
                self.rows.append(item+[now,c.reg_read(REG[0])])
                del self.frames[tid]
            else:
                code=int(bool(rc)) if r==0x33e8 else rc if r in (0x500c,0x4f18,0x4fb8) else None
                item[3].append([hex(r),now,code])

    def report(self):
        return dict(version=2,bound=bool(self.base),skipped=self.bad,active=len(self.frames),events=self.rows)

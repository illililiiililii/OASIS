"""Execute the pinned synchronous .061 gcLoadResource and DIB path.
GDI, core file API, mutex, allocator and cache table search/insert are boundaries.
No DLL is loaded into Windows and no output graphic is written.
"""
from collections import Counter
from hashlib import sha256
from statistics import median
from struct import pack,unpack_from
import json
import sys
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_SP
from check89_format import build,HMI,GFILE,ZLIB
from oasis53_arm import Arm,TMP,REG,END
from oasis89_native_gcf import LIMIT,index_layout,bitmap_layout,resources
from oasis88_package import DOC

PACK='da5fd728214f8297e30243b04c3f10940aa5e6fb48ad00c0e9fada6c5e886e33'
POOL=0x4000000
DIB=0x4400000
STACK=TMP+0x3fff0


class Pool:
    def __init__(self,arm):
        self.a=arm
        self.u=arm.u
        self.u.mem_map(POOL,0x200000)
        self.live={}
        self.high=0
        self.fail=False
        arm.handlers.update({'coredll.dll#1041':self.alloc,'coredll.dll#1018':self.free,
                             'coredll.dll#1346':self.calloc,'coredll.dll#1044':self.copy,
                             'coredll.dll#1047':self.fill})

    def alloc(self,n,*_):
        if self.fail and n==LIMIT:return 0
        p=(max([POOL+16]+[a+l+32 for a,l in self.live.items()])+15)&~15
        assert 0<n<=LIMIT and p+n+16<POOL+0x200000
        self.u.mem_write(p-16,b'<'*16)
        self.u.mem_write(p+n,b'>'*16)
        self.live[p]=n
        self.high=max(self.high,sum(self.live.values()))
        return p

    def calloc(self,n,size,*_):
        p=self.alloc(n*size)
        self.u.mem_write(p,bytes(n*size))
        return p

    def free(self,p,*_):
        if p:
            n=self.live.pop(p)
            assert self.u.mem_read(p-16,16)==b'<'*16 and self.u.mem_read(p+n,16)==b'>'*16
        return 0

    def copy(self,d,s,n,*_):
        assert n<=LIMIT
        self.u.mem_write(d,bytes(self.u.mem_read(s,n)))
        return d

    def fill(self,d,c,n,*_):
        assert n<=LIMIT
        self.u.mem_write(d,bytes([c&255])*n)
        return d


class Reader(Pool):
    def __init__(self,files):
        super().__init__(Arm(files,'gFile.dll'))
        self.z=Pool(Arm(files,'zlibce600.dll'))
        self.z.u.mem_map(DIB,0x200000)
        self.u.mem_map(DIB-4096,0x100000)
        self.a.handlers.update({'mutexTake':self.take,'mutexGive':self.give,
                                'GetMyTime':self.now,'uncompress':self.inflate,
                                'coredll.dll#90':self.dib,'coredll.dll#1120':self.read,
                                'coredll.dll#1130':self.seek})
        for pc in (0x106374,0x106284):
            self.u.hook_add(UC_HOOK_CODE,self.cache,begin=pc,end=pc)
        self.taken=False

    def cache(self,u,pc,size,ctx):
        sp=u.reg_read(UC_ARM_REG_SP)
        key=pack('<4I',*[u.reg_read(r) for r in REG[1:]],self.a.get(sp))
        assert self.taken and key==self.key and u.reg_read(REG[0])==TMP+0x104
        dest=self.a.get(sp+4)
        if pc==0x106374:
            self.a.put(dest,self.rel)
            rc=self.item
        else:
            assert self.item==0 and dest in self.live and self.live[dest]==27
            self.item=dest
            rc=0
        u.reg_write(REG[0],rc)
        u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))

    def now(self,p,*_):
        self.a.put(p,1234)
        return 1

    def take(self,p,t,*_):
        assert not self.taken and p==TMP+4 and t==5000
        self.taken=True
        return 1

    def give(self,p,*_):
        assert self.taken and p==TMP+4
        self.taken=False
        return 1

    def seek(self,h,d,mode,*_):
        assert self.taken and h==33 and mode in (0,1)
        self.cur=d+(self.cur if mode else 0)
        return 0

    def read(self,p,n,count,h):
        assert h==33 and count==1 and self.taken
        raw=self.source[self.cur:self.cur+n]
        assert len(raw)==n
        if self.fault=='short' and n>4:
            self.u.mem_write(p,bytes(n))
            self.u.mem_write(p,raw[:-2])
            return 0
        self.u.mem_write(p,raw)
        self.cur+=n
        return 1

    def inflate(self,d,length,s,n):
        assert self.taken and self.a.get(length)==LIMIT and self.live[d]==LIMIT and self.live[s]==n
        z=self.z
        raw=bytes(self.u.mem_read(s,n))
        if self.fault=='crc':
            raw=raw[:-1]+bytes([raw[-1]^1])
        z.u.mem_write(DIB,raw)
        z.a.put(TMP,LIMIT)
        # Full DIBs are up to 768,070 bytes. Do not change the common 32 KiB
        # harness or OMAP clocks. Bound this standalone zlib call by image size.
        z.u.reg_write(UC_ARM_REG_SP,STACK)
        z.u.reg_write(UC_ARM_REG_LR,END)
        for reg,arg in zip(REG,(DIB+LIMIT,TMP,DIB,n),strict=True):
            z.u.reg_write(reg,arg)
        z.u.emu_start(z.a.api['uncompress'],END,count=5_000_000+64*len(self.bmp))
        assert not z.a.fault and z.u.reg_read(UC_ARM_REG_PC)==END
        rc=z.u.reg_read(REG[0])
        if rc>>31:rc-=1<<32
        assert not z.live
        self.zstatus=rc
        actual=z.a.get(TMP)
        self.a.put(length,actual)
        if not rc:
            assert 0<actual<=LIMIT
            self.u.mem_write(d,bytes(z.u.mem_read(DIB+LIMIT,actual)))
        return rc

    def dib(self,dc,info,usage,dest):
        assert self.taken and not dc and not usage and self.live[info]==60
        header=bytes(self.u.mem_read(info,60))
        assert header==self.bmp[14:74]
        if self.fault=='gdi':return 0
        self.a.put(dest,DIB)
        self.rendered+=1
        return 0x1234

    def run(self,source,i,old,fault=None):
        start,record=old
        lo,hi,*_=bitmap_layout(record,0)
        self.bmp=record[11:]
        ix,_,head,_=index_layout(source)
        self.key=source[ix+20*i:ix+20*i+16]
        self.rel=unpack_from('<I',source,ix+20*i+16)[0]
        self.source=source
        self.fault=fault
        self.fail=fault=='oom'
        self.cur=self.item=self.rendered=self.high=0
        self.zstatus=None
        assert not self.live and not self.taken
        self.u.mem_write(DIB-1,b'!'+bytes(hi-lo)+b'!')
        for off,val in ((0,0x2002),(8,33),(0x28,1<<16),(0x30,head),(0x44,TMP+0x100),(0x80,0)):
            self.a.put(TMP+off,val)
        guid=unpack_from('<4I',self.key)
        def load():
            self.a.put(STACK,guid[-1])
            self.a.put(STACK+4,TMP+0x80)
            rc=self.a.run('gcLoadResource',TMP,*guid[:3])
            assert not self.taken and not self.z.live
            return rc
        rc=load()
        if fault and fault!='gdi':
            assert rc==-6 and not self.item and not self.live and not self.rendered
        else:
            assert rc==0 and self.item and self.a.get(TMP+0x80)==self.item+2
            assert self.live=={self.item:27}
            before=self.a.calls.copy()
            handle=unpack_from('<I',self.u.mem_read(self.item+7,4))[0]
            if fault=='gdi':
                assert not self.rendered and handle==0
            else:
                assert self.rendered==1 and handle==0x1234
                assert self.u.mem_read(DIB-1,hi-lo+2)==b'!'+record[lo:hi]+b'!'
                assert load()==0 and self.rendered==1 and not (self.a.calls-before)['coredll.dll#1120']
            self.free(self.item)
        return [rc,self.zstatus,self.rendered,self.high]


def main(full):
    files,theme,source,changes=build()
    assert sha256(source).hexdigest()==PACK
    _,old=resources(theme)
    reader=Reader(files)
    selection=sorted(changes,key=lambda k:len(old[k][1]))
    ids=selection if full else [selection[0],selection[len(selection)//2],selection[-1]]
    peaks=[]
    for i in ids:
        result=reader.run(source,i,old[i])
        assert result[:3]==[0,0,1]
        peaks.append(result[-1])
        if len(peaks)%100==0:print('verified',len(peaks),flush=True)
    key=selection[len(selection)//2]
    faults={f:reader.run(source,key,old[key],f) for f in ['crc','oom','short','gdi']}
    print(len(ids),max(peaks),faults)
    if full:
        report=dict(sha=PACK,size=len(source),gfile=GFILE,hmi=HMI,zlib=ZLIB,records=len(ids),
                    max_live=max(peaks),zlib_high=reader.z.high,fault_id=key,faults=faults,
                    gfile_calls=reader.a.calls,zlib_calls=reader.z.a.calls)
        with (DOC/'oasis89/native89-arm.json').open('x',encoding='utf8',newline='\n') as f:
            json.dump(report,f,indent=2)
            f.write('\n')


if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in ([],['--all']):raise ValueError('unexpected arguments')
    main(bool(sys.argv[1:]))

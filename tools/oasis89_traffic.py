"""Observe ranges touched by real .061 descriptors in the PC C64x+ replay, never issue DMA."""
from collections import Counter
from oasis36_ownership import Ownership
from oasis_surface import START, LIMIT, ARENA

BANKS=((ARENA,START,'pool'),(START,LIMIT,'surface'),(0x10f04000,0x10f10000,'l1d'))


def bank(addr,width,rows,stride):
    if not 0<width<=65535 or not 1<=rows<=4096 or width*rows>0x400000 or not -32768<=stride<=32767:
        raise ValueError('invalid EDMA geometry')
    tail=addr+(rows-1)*stride
    first=min(addr,tail)
    last=max(addr,tail)+width
    for lo,hi,region in BANKS:
        if lo<=first<last<=hi:
            return region,first,last
    # A transfer crossing a lease boundary must not be attributed to a single owner.
    raise ValueError('unclassified or split EDMA lease',hex(first),hex(last))


class Traffic(Ownership):
    def start(self,cmd):
        super().start(cmd)
        self.by_path=Counter()
        self.limits={}
        self.flags=Counter()
        self.next_transfer=None

    def descriptor(self,ch,opt,cfg,src,dst,a,b,si,di,pc):
        if self.next_transfer is not None:
            raise ValueError('unpaired QDMA descriptor')
        super().descriptor(ch,opt,cfg,src,dst,a,b,si,di,pc)
        self.next_transfer=ch,a*b
        if a==0:
            self.flags['zero_width']+=1
            return
        names=[]
        for action,addr,stride in [('read',src,si),('write',dst,di)]:
            name,lo,hi=bank(addr,a,b,stride)
            key=name+'_'+action
            prev=self.limits.get(key,(lo,hi))
            self.limits[key]=(min(lo,prev[0]),max(hi,prev[1]))
            names.append(name)
        self.by_path['_to_'.join(names)]+=a*b
        self.flags['descriptors']+=1
        self.flags['intermediate_enabled']+=int(bool(opt&(1<<21)))
        self.flags['final_enabled']+=int(bool(opt&(1<<20)))
        self.flags['normal_nonposted_final']+=int(bool(opt&(1<<20)) and not opt&2048 and bool(cfg&256))

    def transfer(self,channel,before,size):
        if self.next_transfer!=(channel,size):
            raise ValueError('byte count or QDMA channel mismatch')
        super().transfer(channel,before,size)
        self.next_transfer=None

    def at_reply(self,cfg,lib,pa):
        super().at_reply(cfg,lib,pa)
        if self.next_transfer or sum(self.by_path.values())!=sum(c['bytes'] for c in self.channels):
            raise ValueError('incomplete QDMA bytes at reply')
        self.logs[-1]['traffic89']=dict(bytes=self.by_path,ranges=self.limits,flags=self.flags)

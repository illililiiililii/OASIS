"""Read-only preconditions of the first PC camera paint, not a presentation shortcut."""
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0 as R,UC_ARM_REG_SP as SP
from observe_ce_dispatch import owner_token
from check89_path import AV,APP,FILL
from struct import unpack

CALL=0x530cc
RETURN=0x530d0
SITES={CALL:'f79600eb0130a0e3303084e5',0x78d38:FILL,0x790e0:'fb2100eb0b10a0e10500a0e1',
       RETURN:'0130a0e3303084e50000a0e3'}
COUNTS=(0x6c,0x74,0x7c,0x84,0x8c,0x94,0x9c,0xa4,0xac,0xbc,0xc4)


class Paint:
    def __init__(self,g,app):
        pins=SITES
        if app[APP].hex()!=AV:
            from check89_paint import DIGEST
            if app[APP].hex() not in DIGEST:raise ValueError('unknown enhanced AV')
            if app[APP].hex()==DIGEST[1]:
                pins=SITES|{CALL:'cb7701eb'+SITES[CALL][8:]}
            # Pin the same passive call sites on both control and direct runs.
            for address in (0xb1288,0xb128c,0xb129c,0xb12a4,0xb12ac,0xb12c4):
                g.cpu.hook_add(UC_HOOK_CODE,self.edge,begin=address,end=address)
        self.g=g
        self.frames=[]
        self.edges=0
        self.closed=False
        self.tid=None
        for pc,pin in pins.items():
            g.cpu.hook_add(UC_HOOK_CODE,self.observe,bytes.fromhex(pin),begin=pc,end=pc)

    def edge(self,c,pc,size,ctx):
        if self.closed or not self.frames or self.tid!=owner_token(c):return
        self.edges+=1
        if size!=4 or self.edges>6:raise RuntimeError('unexpected copy sequence')
        # This is the context of a known 530cc in the validated PE. Pin the
        # relative call, stack and arguments while the owner is on this thread.
        record=self.frames[0]
        assert self.g.owner80==record['owner'] and c.reg_read(SP)==record['stack']-64
        self.g.log79('direct89',pc=hex(pc),r0=c.reg_read(R),temp=c.reg_read(R+4),
                     dest=c.reg_read(R+7),renderer=c.reg_read(R+6),sp=c.reg_read(SP))

    def observe(self,c,pc,size,pin):
        g=self.g
        if self.closed or not getattr(g,'reverse64',False) or not g.owner80:return
        read=g.gc89.read
        if read(pc,len(pin))!=pin:return
        thread=owner_token(c)
        if thread is None:return
        owner=g.owner80
        word=g.gc89.word
        renderer=word(owner+44)
        if not renderer:return
        if pc in (CALL,RETURN):
            if c.reg_read(R+4)!=owner:return
        elif c.reg_read(R+4)!=renderer:return
        if pc==CALL:
            if self.tid is not None:raise RuntimeError('nested camera paint')
            self.tid=thread
        if self.tid!=thread:return
        def words(address,n):
            # Crossing virtual pages does not imply contiguous physical RAM.
            head=min(n,0x1000-(address&0xfff))
            a=read(address,head)
            b=read(address+head,n-head) if n>head else b''
            if a is None or b is None:raise ValueError('unreadable current paint')
            return list(unpack('<'+'I'*(n//4),a+b))
        body=words(renderer,0xc8)
        group=body[0x68//4]
        node=words(group,0x60)
        handle=read(node[8]+5,4) if node[8] else None
        dc=c.reg_read(R+1) if pc==CALL else c.reg_read(R+8) if pc!=RETURN else None
        self.frames.append(dict(pc=hex(pc),tick=g.clock_ticks(),thread=thread,owner=owner,
            renderer=renderer,painted=word(owner+0x30),stack=c.reg_read(SP),dc=dc,
            brush=body[6],rect=body[7:11],size=body[11:13],buffered=body[13],
            groups=body[17:20],counts=[body[i//4] for i in COUNTS],offset=body[25],
            group=group,flags=node[1],index=node[2],item=node[4:8],key=node[10],
            bitmap=node[8],handle=int.from_bytes(handle,'little') if handle else None,x=word(node[14]),frame=node[12],extra=node[15],cleanup=node[23]))
        if pc==RETURN:self.closed=True
        if len(self.frames)>8:raise RuntimeError('unexpected paint sequence')

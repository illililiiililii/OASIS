"""Offline coupled .061 VID/DSP ARM controls. Simulated hardware, events and replies."""
from pathlib import Path
from hashlib import sha256
import argparse
from struct import pack_into, unpack, unpack_from

import pefile
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_PC

from verify_gd13my_bridge10 import Bridge, load, SHARED
from verify_gd13my_cap11 import Capability, response
from verify_gd13my_vid10 import (BASE, REQUEST, DEVICE, INIT, DECODE, CLEAN,
                                 FAIL, LOW, HIGH)

ABI = [(0xa00,4,60,0),(0xb00,96,224,1),(0xb01,300,220,1),
       (0x802,224,12,1),(0x803,64,48,1)]

# Entire queue and mailbox are private Unicorn RAM. This is not a target address.
QUEUE, MAIL = 0x30005000, 0x30005200


class Ring(Bridge):
    expected_cpu = SHARED
    expected_alias = 0x1000

    def __init__(self,code):
        super().__init__(code)
        self.results=[]
        self.posts=[]
        self.put(QUEUE+4,2)
        self.put(QUEUE+12,MAIL)
        self.put(QUEUE+16,1<<16,12,0x90,0,0x90,0,0xa8)

    def hook(self,c,pc,size,user):
        site=pc-BASE
        if site==0x256f2c:
            assert c.reg_read(UC_ARM_REG_R0)==QUEUE
            assert bytes(c.mem_read(self.expected_cpu,len(self.payload)))==self.payload
            return
        if 0x25893c<=site<=0x258950:
            if site==0x258948:
                assert c.reg_read(UC_ARM_REG_R0+3)==MAIL+0x44
                self.posts.append(c.reg_read(UC_ARM_REG_R0+2))
            return
        if site==0x25634c:
            self.results.append(c.reg_read(UC_ARM_REG_R0))
        super().hook(c,pc,size,user)


class Handshake(Ring):
    """Stock handshake and shared allocation. Hardware setup is not emulated."""
    def start(self,ack,*,pool=True,prior=False):
        from verify_gd13my_bridge10 import STOP, SP
        self.ack=ack
        self.polls=0
        self.retries=0
        self.final_error=False
        self.allocations=0
        self.starting=True
        self.put(BASE+0x25a290,SHARED if prior else 0,0x1000 if prior else 0)
        self.put(BASE+0x25a174,MAIL+0x100)
        self.put(BASE+0x25a2f8,MAIL+0x200)
        self.put(MAIL+0x158,0x100)
        self.put(QUEUE+0x34,SHARED-8 if pool else 0,QUEUE-SHARED+0x1000)
        self.put(SHARED-8,0x410,0)
        c=self.c
        c.reg_write(UC_ARM_REG_R0+1,MAIL+0x200)
        c.reg_write(UC_ARM_REG_SP,SP)
        c.reg_write(UC_ARM_REG_LR,STOP)
        c.emu_start(BASE+0x25625c,STOP,count=40000)
        assert c.reg_read(UC_ARM_REG_PC)==STOP and c.reg_read(UC_ARM_REG_SP)==SP
        self.starting=False
        return c.reg_read(UC_ARM_REG_R0)

    def hook(self,c,pc,size,user):
        if not self.starting:
            return super().hook(c,pc,size,user)
        site=pc-BASE
        a=c.reg_read(UC_ARM_REG_R0)
        v=0
        if site==0x258a50:
            if a==10000:
                self.polls+=1
                assert self.word(MAIL+0xa00)==0xabcd5678
                if self.polls==self.ack:
                    self.put(MAIL+0xa04,0x5a5a7c7c)
        elif site==0x258b40:
            if a==BASE+0x254c00:
                self.retries+=1
            else:
                assert a==BASE+0x254ce8
                self.final_error=True
        elif site==0x258fa4:
            assert c.reg_read(UC_ARM_REG_R0+2)==48
            c.mem_write(a,bytes(48))
        elif site in (0x256adc,0x256b8c,0x2573a8,0x257470,0x257530,0x257200):
            v=1
        else:
            if site==0x257064:
                self.allocations+=1
            return
        c.reg_write(UC_ARM_REG_R0,v)
        c.reg_write(UC_ARM_REG_PC,c.reg_read(UC_ARM_REG_LR))


class Pipe(Capability):
    def __init__(self,code,dsp,body,fault,at):
        self.trace=[]
        self.slot=1
        self.body=body
        self.fault=fault
        self.at=at
        super().__init__(code)
        self.bridge=Ring(dsp)
        self.set(BASE+0xf0bc,DEVICE+0x400)
        self.set(DEVICE+0x400,0x999)

    def hook(self,c,pc,size,user):
        if pc!=BASE+0xe144:
            return super().hook(c,pc,size,user)
        a,b,d,n=[c.reg_read(UC_ARM_REG_R0+i) for i in range(4)]
        sp=c.reg_read(UC_ARM_REG_SP)
        assert a==0x999 and b==0x228080 and n==12 and self.word(sp+4)==12
        tx,ts,slot=unpack('<3I',c.mem_read(d,12))
        rx,rs,other=unpack('<3I',c.mem_read(self.word(sp),12))
        data=bytes(c.mem_read(tx,ts))
        cmd=unpack_from('<H',data)[0]
        assert slot==other and ABI[len(self.trace)][:3]==(cmd,ts,rs)
        assert slot==self.slot*ABI[len(self.trace)][3]
        self.trace.append(data)
        fault=self.fault if cmd==self.at else None
        answer=bytearray(rs)
        if cmd==0xa00:
            answer[:]=self.body
            if fault=='feature':
                pack_into('<I',answer,12,0)
        if cmd==0xb00:
            pack_into('<II5I',answer,16,1,0,1,HIGH-LOW+1 if fault=='pool' else 4096,128,0,0)
        if cmd==0x803:
            pack_into('<II',answer,20,0x1122,0x12345678)
        if fault=='status':
            pack_into('<I',answer,4,0x65)
        bridge=self.bridge
        before=len(bridge.posts)
        if fault is None and not bridge.word(BASE+0x25a290):
            fault='not-allocated'
        if fault in ('full','stale-full'):
            bridge.put(QUEUE+0x24,2)
        if fault=='missing':
            bridge.put(BASE+0x25a290,0)
        wait={'full':258,'timeout':258,'cancel':0,'missing':258,'not-allocated':258}.get(fault,1)
        tag=cmd if fault=='clear' else 0x4fff if fault=='other' else cmd|0x4000
        ok,reply=bridge.transaction(data,bytes(c.mem_read(rx,rs)),slot,
                                    bytes(answer) if wait==1 else None,tag,wait,rs//2)
        if fault in ('full','stale-full'):
            assert len(bridge.posts)==before and bridge.results[-1]==8
            bridge.put(QUEUE+0x24,0)  # model subsequent drain of pre-existing entries
        elif fault in ('missing','not-allocated'):
            assert len(bridge.posts)==before and len(bridge.results)==before
        else:
            assert len(bridge.posts)==before+1 and bridge.results[-1]==0
            entry=QUEUE+0x90+12*(before%2)
            assert unpack('<III',bridge.c.mem_read(entry,12))==(cmd,ts//2,bridge.expected_alias)
            bridge.put(QUEUE+0x24,0)  # model consumer
        c.mem_write(rx,reply)
        c.reg_write(UC_ARM_REG_R0,ok)
        c.reg_write(UC_ARM_REG_PC,c.reg_read(UC_ARM_REG_LR))


class Boot(Pipe):
    def __init__(self,*args):
        self.boot=[]
        super().__init__(*args)

    def hook(self,c,pc,size,user):
        site=pc-BASE
        a,b,d,n=[c.reg_read(UC_ARM_REG_R0+i) for i in range(4)]
        value=0
        if site in (0xe668,0xe628) and a in (0x1c,0x6f8):
            value=self.cursor
            self.cursor+=(a+15)&~15
            self.alloc[value]=a
        elif site==0xe094:
            pass  # InitializeCriticalSection in isolated single-threaded fixture
        elif site==0xe174:
            assert bytes(c.mem_read(a,12)).decode('utf-16le').rstrip(chr(0))=='DSP1:'
            value=0xffffffff if self.fault=='open' else 0x999
        elif site==0xe144 and b!=0x228080:
            assert a==0x999
            assert b in (0x228004,0x228040,0x228068)
            if b==0x228004:
                params=(self.word(d),)
            elif b==0x228040:
                params=()
            else:
                params=unpack('<5I',c.mem_read(d,20))
            self.boot.append((b,params))
            value=int(self.at!=len(self.boot))
        else:
            super().hook(c,pc,size,user)
            return
        c.reg_write(UC_ARM_REG_R0,value)
        c.reg_write(UC_ARM_REG_PC,c.reg_read(UC_ARM_REG_LR))


def peer(root,dis):
    # Specific C64x+ operations, without DSP execution.
    from verify_gd13my_dsp7 import payload,disassemble
    base=0x83d76940
    raw=payload((root/'dsp_bridge.dll').read_bytes())[base]
    lines=disassemble(dis,raw,base,0x83d99220,0x83d992f4)
    op={int(line[:8],16):line[9:] for line in lines}
    def constant(pc,reg):
        lo,hi=op[pc].split(),op[pc+4].split()
        assert lo[0]=='mvk' and hi[0]=='mvkh'
        assert lo[-1].endswith(','+reg) and hi[-1].endswith(','+reg)
        return int(hi[-1].split(',')[0]) | (int(lo[-1].split(',')[0]) & 0xffff)
    assert constant(0x83d9922c,'a3')==0x83c00800
    assert constant(0x83d99264,'b10')==0xabcd5678
    assert constant(0x83d99294,'a4')==0x5a5a7c7c
    for suffix,text in {
        0x34:'stw .D2T1 a3,*+b15(4)',0x40:'stw .D2T2 b5,*+b4(4)',
        0x84:'ldw .D2T2 *+b15(4),b4',0x88:'ldw .D2T2 *+b4(0),b4',
        0x8c:'cmpeq .L2 b4,b10,b0',0x90:'[!b0] bnop .S2 0x83d9926c,5',
        0x92:'ldw .D2T1 *+b15(4),a3',0xa4:'stw .D1T1 a4,*+a3(4)'
    }.items():
        assert op[0x83d99200+suffix]==text
    print('C64x+ handshake operands matched')


def verify(root,dis,exports):
    raw=(root/'videodev.dll').read_bytes()
    assert sha256(raw).hexdigest()=='8ea6bc31284d8225680ff0dad537e037df2126f7bdf05de490739c7771787ebf'
    code=pefile.PE(data=raw).get_memory_mapped_image()
    dsp=load(root,exports)
    body=response(root,dis)
    peer(root,dis)
    assert unpack_from('<II',dsp,0x25a290)==(0,0)
    for ack,pool,prior in [(n,True,False) for n in (1,101,102,303,304,None)]+[
            (1,False,False),(None,True,True)]:
        connected=ack is not None and ack<=303
        h=Handshake(dsp)
        assert h.start(ack,pool=pool,prior=prior)==(connected and pool)
        assert h.polls==(ack if connected else 303)
        assert h.retries==((ack-1)//101 if connected else 3)
        assert h.final_error!=connected and h.allocations==int(connected)
        mapped=(connected and pool) or prior
        assert h.word(BASE+0x25a290)==(SHARED if mapped else 0)
        f=Pipe(code,dsp,body,None,None)
        f.bridge=h
        assert f.io(INIT)==((1,0) if mapped else (0,FAIL))
        assert len(f.trace)==(4 if mapped else 1)
        assert h.waits==([10000]*4 if mapped else [])
        print('alive',ack,'pool',pool,'prior',prior,'allocations',h.allocations,
              'mapping present',mapped,'waits',len(h.waits))

    startup=[(0x228004,(1,)),(0x228040,()),(0x228040,()),(0x228004,(0,)),
             (0x228068,(0,HIGH,HIGH,0x600000,0x44)),
             (0x228068,(0,LOW,LOW,HIGH-LOW,0x44))]
    for index,expected in enumerate([0,0,1,1,1,0,0,1]):
        f=Boot(code,dsp,body,'open' if index==0 else None,index)
        assert f.run(0xacc8)==expected
        assert f.boot==startup[:index if not expected else 6]
        if expected:
            assert f.io(INIT)==(1,0)
            assert len(f.trace)==4
        print('startup',index,expected,'calls',len(f.boot))

    def cycle(fault,at,width=800,height=480,slot=1):
        f=Pipe(code,dsp,body,fault,at)
        f.set(REQUEST,6,0,width,height,0,width,height,2*width)
        f.slot=slot
        if slot>1:
            # Only make earlier table cells look occupied; no live decoder or DMB.
            f.set(DEVICE+0x4c,*([1]*(slot-1)))
        if fault=='invalid':
            f.set(DEVICE+0x400,0xffffffff)
        def check_surface():
            assert [f.word(REQUEST+i) for i in (0,8,12,20,24,28,0x74,0x18c)] == [
                6,width,height,width,height,2*width,slot,0]
        result=f.io(INIT)
        if result==(1,0):
            check_surface()
            assert len(f.trace)==4
            f.set(REQUEST+0x20,0x33000000,0,4096,0x34000000)
            result=f.io(DECODE)

        accepted=fault in (None,'other','status','stale-full')
        expected=(1,0) if accepted else (0,0x80004001 if fault=='feature' else FAIL)
        assert result==expected,(fault,at,result)
        n=5 if accepted else 0 if fault=='invalid' else 1+[r[0] for r in ABI].index(at)
        assert len(f.trace)==n
        assert len(f.bridge.waits)==n-(fault=='missing') and set(f.bridge.waits)<={10000}
        assert f.bridge.posts==[0]*(n-(fault in ('full','stale-full','missing')))
        assert f.active()==list(range(1,slot+1)) and f.used()==([(slot,4096)] if n>=3 else [])
        if accepted:
            check_surface()
            # The existing isolated translator maps both virtual bases 1:1.
            assert [f.word(REQUEST+i) for i in (32,36,44,48)] == [
                0x33000000,0x33000000,0x34000000,0x34000000]
            cap,query,bind,init,decode=f.trace
            assert cap==bytes.fromhex('000a0400')
            assert unpack_from('<11I',query,4)==(6,2,slot,width,height,width,height,width,height,1,5)
            assert unpack_from('<I',bind,12)==(slot,)
            assert unpack_from('<3I',bind,56)==(4096,128,LOW)
            assert unpack_from('<3I',init,8)==(slot,width,height)
            assert unpack_from('<4I',decode,4)==(0x34000000,0,0x33000000,4096)
            assert unpack_from('<H',decode,42)==(slot,)
            assert unpack_from('<I',decode,44)==(2*width,)
            assert f.word(REQUEST+4)==(0x65 if fault=='status' and at==0x803 else 0)
            assert (f.word(REQUEST+0x38),f.word(REQUEST+0x3c))==(0x12345678,0x1122)
        assert f.io(CLEAN)==(1,0xdededede)
        if accepted:
            check_surface()
        f.close()
        assert f.active()==list(range(1,slot)) and not f.used() and not f.events and not f.word(DEVICE+4)
        return n

    for w,h in [(320,240),(352,288),(640,360),(720,480),(800,480)]:
        cycle(None,None,w,h)
        print(w,h,'full ARM chain, synthetic 4096-byte row and replies')
    for slot in range(2,17):
        cycle(None,None,slot=slot)
    print('slots 2..16, same transfer queue 0')
    for fault in ('missing','full','timeout','cancel','clear','other','status','stale-full'):
        print(fault,'transaction counts',[cycle(fault,cmd) for cmd,_,_,_ in ABI])
    for fault,at in [('invalid',None),('feature',0xa00),('pool',0xb00)]:
        print(fault,'transaction count',cycle(fault,at))


def verify_guest(folder):
    """Verify only the specific failed CAP observed on the .061 virtual-phone run."""
    import json

    uart=(folder/'virtual-phone.serial.log').read_bytes()
    observed=(folder/'virtual-phone.dsp15.jsonl').read_bytes()
    rows=[json.loads(row) for row in observed.splitlines()]
    assert rows[0]['event']=='probe'
    assert not any(row['event'] in ('unmatched','truncated','unreadable') for row in rows)
    assert all(a['ticks']<=b['ticks'] for a,b in zip(rows,rows[1:]))
    vid=[r for r in rows if r.get('module')=='videodev.dll' and r['event']!='bound']
    at,=[i for i,r in enumerate(vid) if r.get('op')=='0x220808']
    assert at>=4
    for i in (at-4,at-2):
        assert vid[i]['op']=='0x220800' and vid[i+1]['event']=='exit' and vid[i+1]['ok']
    assert [row['event'] for row in vid[at:at+9]]==[
        'io','start','slot','handle','submit','transport-result','cap-result','init-result','exit']
    assert vid[at]['size']==556 and vid[at+3]['invalid'] is False
    cap=vid[at+4]
    assert tuple(cap[k] for k in ('cmd','tx','rx','slot','rx_slot'))==('0xa00',4,60,0,0)
    assert [r['result'] for r in vid[at+5:at+8]]==['0x0','0x80004005','0x80004005']
    assert vid[at+8]['ok'] is False
    assert not any(r.get('op')=='0x22080c' or r['event']=='submit' for r in vid[at+9:])
    assert uart.count(b'DSP timeout trying again.')==3
    pos=0
    for cue in (b'ARM11 timed out waiting for DSP alive',b'i30 CE H.264 video stream started.',
                b'DSP_RunCmd RESTARTED after DSP fault',b'DSP_RunCmd RDRV_DSP_SPEC_SetArmCmd fail',
                b'CBridgeInterface::RunCmd RUNCMD failed',b'i30 DSP buffers quarantined.',
                b'FF10: opened scalar',b'FF10: first 800x480',b'FF10: DD accepted I420'):
        pos=uart.index(cue,pos)+len(cue)
    bridge=[r for r in rows if r.get('module')=='dsp_bridge.dll' and
            cap['ticks']<=r['ticks']<=vid[at+5]['ticks']]
    print(folder,'CAP rejected, INIT ticks',vid[at+8]['ticks']-vid[at]['ticks'],
          'alias samples',cap.get('shared_by_alias'),'bridge observations',bridge)
    print('sha256 probe',sha256(observed).hexdigest(),'uart',sha256(uart).hexdigest())


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('root','dis','exports'):
        p.add_argument(key,type=Path)
    if not __debug__:
        p.error('Assertions required')
    p.add_argument('--guest',type=Path,action='append',default=[])
    args=p.parse_args()
    verify(args.root,args.dis,args.exports)
    for folder in args.guest:
        verify_guest(folder)

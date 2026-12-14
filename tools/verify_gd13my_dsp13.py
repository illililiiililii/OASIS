"""Offline .061 DMB descriptors and DDI display-base tests, no physical MMIO."""
import argparse
from hashlib import sha256
from pathlib import Path
from struct import pack, unpack
import json
import pefile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP
from verify_gd13my_dsp_mapping import inspect_rom, module_details, read_members
from build_gd13my_diska import app_files

DDI = 0xc08e0000
OBJ, CTRL, REGS, SURF, TABLE, FRONT, DRAW = (0x20000000+n*4096 for n in range(7))
SP, STOP, STUB = OBJ+0xf000, OBJ+0xe000, OBJ+0xd000
CTX = 0xc091ee10
FORMAT = 0x20008000
FRAME = 0x24000000


def create(base,code):
    c = Uc(UC_ARCH_ARM,UC_MODE_ARM)
    c.mem_map(base,(len(code)+4095)&~4095)
    c.mem_write(base,code)
    c.mem_map(OBJ,0x10000)
    return c


def word(c,addr):
    return unpack('<I',c.mem_read(addr,4))[0]


def put(c,a,*values):
    c.mem_write(a,pack('<%dI'%len(values),*values))


def call(c,pc,*args,end=STOP):
    for i,arg in enumerate(args[:4]):
        c.reg_write(UC_ARM_REG_R0+i,arg)
    put(c,SP,*args[4:])
    c.reg_write(UC_ARM_REG_SP,SP)
    c.reg_write(UC_ARM_REG_LR,STOP)
    c.emu_start(pc,end,count=5000)
    assert c.reg_read(UC_ARM_REG_PC)==end
    return c.reg_read(UC_ARM_REG_R0)


def result(c,value=0):
    c.reg_write(UC_ARM_REG_R0,value)
    c.reg_write(UC_ARM_REG_PC,c.reg_read(UC_ARM_REG_LR))


def ddi(directory,symbols):
    hdr = (directory/'BSP.hdr').read_bytes()
    streams = read_members(hdr,(directory/'BSP.spd.000').read_bytes())
    kernel, = (raw for _,_,raw,e,_ in streams if e['name']=='kernel')
    assert sha256(kernel).hexdigest()=='272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e'
    rom,reader = inspect_rom(kernel,include_reader=True)
    entry, = (x for x in rom['contents'] if x['name'].lower()=='ddi.dll')
    s = module_details(entry,reader)['sections'][0]
    base = int(s['runtime_va'],16)
    code = reader(int(s['stored_va'],16),s['stored_bytes'])[0]
    assert sha256(code).hexdigest()=='31ac66962b357d37dd1803c33b3b2c5ffb57b77d68671f58185c68b7ea3cd2e0'
    c = create(base,code)
    modules = json.loads(symbols.read_bytes())['modules']
    assert word(c,DDI+0x2ce54)==DDI+0x3100c
    assert modules['NK/module/ddi.dll']['imports'][str(0x3100c)]==['CEDDK.dll',22]
    assert modules['NK/module/ceddk.dll']['exports']['22'][1]=='StallExecution'
    c.mem_map(0xc091e000,4096)
    entries = {}
    for n in range(9):
        tag = bytes(c.mem_read(DDI+0x29b8+20*n,4))
        c.mem_write(FORMAT,pack('<II4s',32,4,tag)+bytes(20))
        put(c,FORMAT+32,0,0)
        rc = call(c,DDI+0x11a6c,0,0,FORMAT,FORMAT+32,FORMAT+36)
        entries[tag] = (hex(rc),word(c,FORMAT+36),word(c,FORMAT+32))
    print('FourCC',entries)
    assert entries[b'UYVY'][:2]==('0x0',11)
    assert entries[b'YUY2'][:2]==('0x0',12)
    assert all(entries[x][0]=='0x88760218' for x in (b'I420',b'NV12'))
    locks,stalls,changes,queries,inner = [],[],[],[],[]

    def hook(c,pc,size,user):
        a,b,d = [c.reg_read(UC_ARM_REG_R0+i) for i in range(3)]
        if pc==DDI+0x2cef8:
            locks.append(a)
        elif pc==DDI+0x2cf08:
            assert locks.pop()==a
        elif pc==DDI+0x2ce48:
            assert a==10 and len(locks)==2
            stalls.append(a)
            if len(stalls)==clear_after:
                put(c,REGS+0x40,0)
        elif pc==STUB:
            assert (a,b,d)==(SURF,0,0) and len(locks)==2
            queries.append(a)
            return result(c,FRAME)
        elif pc==DDI+0xe3e0:
            inner.append(a)
            return
        else:
            return
        result(c)

    def write(c,kind,addr,size,value,user):
        assert size==4 and len(locks)==2
        changes.append((addr-REGS,value))

    c.hook_add(UC_HOOK_CODE,hook)
    c.hook_add(UC_HOOK_MEM_WRITE,write,begin=REGS,end=REGS+0xfff)
    put(c,OBJ+0xb0,CTRL)
    put(c,CTRL+8,REGS)
    put(c,SURF,TABLE)
    put(c,TABLE+0x14,STUB)
    put(c,FRONT+0x80,17)
    records = 0
    for layer,base_addr in enumerate((0x80,0xbc,0x14c)):
        for target in (0,1):
            for state,enabled,owner,clear_after in [
                (0,1,17,0),(2,1,17,0),(3,1,17,0),(4,1,17,0),
                (0,0,17,0),(0,1,18,0),(0,1,17,1),(0,1,17,30),(0,1,17,None)]:
                for log in (stalls,queries,changes,inner):
                    log.clear()
                put(c,OBJ+0xb8,0,0,0)
                put(c,OBJ+0xb8+4*layer,FRONT)
                put(c,DRAW+0x7c,SURF,owner)
                put(c,CTRL+0x14,state)
                ctx = CTX+28*layer
                put(c,ctx,enabled,target,0,0,0)
                go = 0x20<<target
                put(c,REGS+0x40,0 if clear_after==0 else go)
                assert call(c,DDI+0x7908,OBJ,DRAW)==0 and not locks
                if state<=2 and enabled and owner==17:
                    assert len(stalls)==(30 if clear_after is None else clear_after)
                    assert changes==[(base_addr,FRAME),(base_addr+4,FRAME),(0x40,go)]
                    assert len(queries)==2 and word(c,ctx+8)==SURF
                    assert inner==[int(clear_after!=30)]
                else:
                    assert not (stalls or queries or changes or inner or word(c,ctx+8))
                records += 1
    # Deliberately synthetic duplicate +0x80 tags. Test whether a first match
    # ends selection or allows another enabled plane to update as well.
    for log in (stalls,queries,changes,inner):
        log.clear()
    clear_after = 1
    put(c,OBJ+0xb8,FRONT,FRONT+256,FRONT+512)
    put(c,DRAW+0x7c,SURF,17)
    put(c,REGS+0x40,0)
    for i in range(3):
        put(c,FRONT+256*i+0x80,17 if i else 18)
        put(c,CTX+28*i,1,0,0,0,0)
    assert call(c,DDI+0x7908,OBJ,DRAW)==0 and not locks
    assert changes==[(0xbc,FRAME),(0xc0,FRAME),(0x40,32),
                     (0x14c,FRAME),(0x150,FRAME),(0x40,32)]
    assert stalls==[10] and len(queries)==4
    print(records,'DDI cases plus duplicate surface tag')
    return entries


def dmb(directory,entries):
    hdr = (directory/'APP.hdr').read_bytes()
    raw, = (raw for path,raw in app_files(hdr,(directory/'APP.spd.000').read_bytes())
            if path.lower().endswith('/gddtdmb.exe'))
    assert sha256(raw).hexdigest()=='ef49d83e77d0430510b85d38656550449b144383c1dfaca6faffeedb885d023f'
    c = create(0x10000,pefile.PE(data=raw).get_memory_mapped_image())
    events = []
    video,request,surface = 0x272710,0xb11c90,0x79a848

    def hook(c,pc,size,user):
        a,b,d,n = [c.reg_read(UC_ARM_REG_R0+i) for i in range(4)]
        if pc==0x469c0:
            c.mem_write(a,bytes([b])*d)
        elif pc==0x469d0:
            c.mem_write(a,bytes(c.mem_read(b,d)))
        elif pc==STUB:
            assert (a,b,d,n)==(SURF,0,surface,8) and word(c,d)==108
            events.append('lock')
            if failed:
                return result(c,0x80004005)
            put(c,d+0x10,2*width)
            put(c,d+0x20,FRAME)
        elif pc==STUB+4:
            assert a==SURF and b==0
            events.append('unlock')
        elif pc==0x46150:
            assert a==0x42
            out = word(c,c.reg_read(UC_ARM_REG_SP))
            if b==0x220800:
                assert d==0xb12030 and n==12 and word(c,d+8)==153600
                events.append('alloc')
                if failed:
                    put(c,out,0x80004005)
                    return result(c,0)
                put(c,d,FRAME,0x30000000)
            else:
                assert (b,d,n)==(0x22080c,request,556)
                events.append(('decode',word(c,d+0x2c),word(c,d+0x1c)))
            put(c,out,0)
            return result(c,1)
        elif pc not in (0x45fa0,0x46230,0x46220):
            return
        result(c)

    c.hook_add(UC_HOOK_CODE,hook)
    put(c,SURF,TABLE)
    put(c,TABLE+0x4c,STUB)
    put(c,TABLE+0x68,STUB+4)
    put(c,0xb12010,SURF)
    put(c,0x77b3b8,0x42)
    put(c,0xe7348,30,4)
    put(c,0xb11f6c,0)
    put(c,0x1015f4,0)
    # Start after successful DirectDraw caps, with source and alignment values.
    for width,height in [(320,240),(352,288),(720,480),(800,480),(801,480)]:
        put(c,video,0,6,width,height)
        put(c,0x1015f4,0)
        call(c,0x57310,end=0x57388)
        assert c.reg_read(UC_ARM_REG_R0+7)==width&~15
        assert c.reg_read(UC_ARM_REG_R0+9)==height
        for reg,val in [(5,video),(7,width&~15),(9,height),(10,0xb12004)]:
            c.reg_write(UC_ARM_REG_R0+reg,val)
        put(c,SP+0xcc,0)
        call(c,0x5748c,end=0x57548)
        descriptor = bytes(c.mem_read(SP+8,108))
        tag = descriptor[0x4c:0x50]
        assert tag==b'UYVY' and entries[tag][:2]==('0x0',11)
        assert unpack('<7I',descriptor[:28])==(108,0x1027,height,width&~15,0,0,2)
        assert word(c,SP+0x6c)==0x14
        if width%16:
            continue
        for alternate in (0,1):
            for failed in (False,True):
                put(c,0xb11f68,alternate)
                put(c,0xb12030,0,0,0)
                put(c,request,6,0,width,height)
                events.clear()
                c.reg_write(UC_ARM_REG_R0+7,surface)
                c.reg_write(UC_ARM_REG_R0+11,OBJ+0xa000)
                put(c,OBJ+0xa000-0xf8,0x25000000,0,512)
                call(c,0x5b8c4,surface,end=0x5ba48)
                pitch = 640 if alternate else 2*width
                addr = 0 if failed else FRAME
                if failed and not alternate:
                    pitch = 0
                expected = ['alloc' if alternate else 'lock',('decode',addr,pitch)]
                if not alternate:
                    expected.append('unlock')
                assert events==expected,events
                allowed = fits(addr,pitch,153600 if alternate else 2*width*height,width,height)
                assert allowed==bool(not failed and (not alternate or width==320))
                print(width,height,events,'fits',allowed)


def fits(address,pitch,length,width,height):
    """Conservative offline packed UYVY range check, not proof of ownership."""
    return (0<address<2**32 and width>0 and width%2==0 and height>0
            and pitch>=width*2 and pitch*height<=length and address+length<=2**32)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('symbols',type=Path)
    if not __debug__:
        parser.error('Requires assertions')
    args = parser.parse_args()
    assert not fits(0xffff0000,1600,768000,800,480)
    assert not fits(FRAME,1600,767999,800,480)
    assert not fits(FRAME,1602,800000,801,480)
    assert not fits(FRAME,1599,768000,800,480)
    dmb(args.directory,ddi(args.directory,args.symbols))


if __name__=='__main__':
    main()

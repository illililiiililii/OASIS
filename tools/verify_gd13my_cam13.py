"""Execute .061 LibVideo camera init and camera.dll polling, with synthetic CE APIs."""
import argparse
from hashlib import sha256
from pathlib import Path
from struct import pack, unpack, unpack_from
import json
import pefile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_SP

from build_gd13my_diska import app_files
from verify_gd13my_dsp_mapping import inspect_rom, module_details, read_members

BASE = 0xc0880000
OBJ,LOCK,API,SP = 0x20000000,0x20001000,0x20002000,0x2000f000
NTSC,ALT,PAL,BAD = (13,0,0x69),(13,0,0xe9),(0x4d,0,0xed),(0,0,0)


def verify(directory,symbols):
    streams = read_members((directory/'BSP.hdr').read_bytes(),(directory/'BSP.spd.000').read_bytes())
    kernel, = (raw for _,_,raw,e,_ in streams if e['name']=='kernel')
    assert sha256(kernel).hexdigest()=='272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e'
    rom,reader = inspect_rom(kernel,include_reader=True)
    entry, = (x for x in rom['contents'] if x['name'].lower()=='camera.dll')
    s = module_details(entry,reader)['sections'][0]
    code = reader(int(s['stored_va'],16),s['stored_bytes'])[0]
    assert sha256(code).hexdigest()=='853b2cb10ed5d01befbdccb6908220fa5a026dbd16e81b66a8fd423cfd20a016'
    stock = app_files((directory/'APP.hdr').read_bytes(),(directory/'APP.spd.000').read_bytes())
    video, = (raw for path,raw in stock if path.lower().endswith('/libvideo.dll'))
    assert sha256(video).hexdigest()=='9a68a11ee3ce40442d38073164745cf82bbc318d898a1ecf8596d081533b3f5c'
    lib = pefile.PE(data=video)
    modules = json.loads(symbols.read_bytes())['modules']
    exports = {Path(n).name.lower():v['exports'] for n,v in modules.items()
               if n.lower().endswith(('coredll.dll','ceddk.dll'))}
    iat = modules['NK/module/camera.dll']['imports']
    for addr,name in [(0x494c,'I2CWrite'),(0x497c,'I2CRead'),(0x4b1c,'Sleep')]:
        ptr = unpack_from('<I',code,addr-0x1000+12)[0]
        dll,num = iat[str(ptr-BASE)]
        assert exports[dll.lower()][str(num)][1]==name
    image = lib.get_memory_mapped_image()
    ce = {i.address:exports['coredll.dll'].get(str(i.ordinal),[None,None])[1]
          for dll in lib.DIRECTORY_ENTRY_IMPORT if dll.dll.lower()==b'coredll.dll'
          for i in dll.imports}
    for addr,name in [(0x5a10,'GetTickCount'),(0x5a90,'DeviceIoControl'),(0x5a70,'Sleep')]:
        assert ce[unpack_from('<I',image,addr+12)[0]]==name

    c = Uc(UC_ARCH_ARM,UC_MODE_ARM)
    c.mem_map(BASE+0x1000,0x5000)
    c.mem_write(BASE+0x1000,code)
    c.mem_map(0x100000,0xe000)
    c.mem_write(0x100000,image)
    c.mem_map(OBJ,0x10000)

    def put(addr,*values):
        c.mem_write(addr,pack('<%dI'%len(values),*values))

    def word(addr):
        return unpack('<I',c.mem_read(addr,4))[0]

    put(0x10b0d0,API)
    put(BASE+0x50bc,2)
    put(BASE+0x5294,0x53)
    put(API+0x100,0x80,API+4,API+8)
    put(OBJ+0x8c,0x42)
    put(OBJ+0x64,1)
    sleeps,writes,reads,logs,polls,ticks = [],[],[],[],[],[]
    guard = []

    def hook(c,pc,size,user):
        if 0x101f68<=pc<0x1021dc:
            return
        a,b,d,n = (c.reg_read(UC_ARM_REG_R0+i) for i in range(4))
        value = 0
        if pc==0x105a90:
            if b==0x1010438:
                assert (a,d,n)==(0x42,0,0)
                assert unpack('<4I',c.mem_read(SP,16))==(SP+16,1,0,0)
            else:
                assert (a,b,d,n)==(0x42,0x1010408,OBJ+0x90,1)
                assert not guard
                assert unpack('<4I',c.mem_read(SP,16))==(LOCK+24,4,0,0)
            c.reg_write(UC_ARM_REG_PC,BASE+0x2774)
            return
        if pc==API:
            logs.append((b,d))
        elif pc==0x105a70:
            assert a==4
            sleeps.append(a)
        elif pc==0x105a10:
            ticks.append(sum(sleeps))
            value = ticks[-1]
        elif pc==0x105a00:
            guard.append(a)
        elif pc==0x1059f0:
            assert guard.pop()==a==LOCK
        elif pc in (0x105a80,API+4,API+8):
            pass
        elif pc==BASE+0x1da0:
            value = API+0x100
        elif pc==BASE+0x4b1c:
            sleeps.append(a)
        elif pc==BASE+0x494c:
            writes.append(b)
            value = int(len(writes)!=write_error)
        elif pc==BASE+0x497c:
            assert (a,n)==(0x53,1)
            step,field = divmod(len(reads),3)
            assert b==(0x10,0x12,0x13)[field]
            reads.append(b)
            sample = samples[step]
            if sample is not None:
                c.mem_write(d,bytes([sample[field]]))
                value = 1
        elif pc==BASE+0x49fc:
            if a==BASE+0x1bc4:
                polls.append((b,d,n,word(c.reg_read(UC_ARM_REG_SP))))
        elif pc in (BASE+0x496c,BASE+0x49bc,BASE+0x499c):
            value = 1
        else:
            return
        c.reg_write(UC_ARM_REG_R0,value)
        c.reg_write(UC_ARM_REG_PC,c.reg_read(UC_ARM_REG_LR))

    c.hook_add(UC_HOOK_CODE,hook)
    tests = [
        ('NTSC',[NTSC]*3,0,510,0,2),
        ('variant',[ALT]*3,0,510,0,2),
        ('PAL',[PAL]*3,0,510,1,2),
        ('mixed',[NTSC,ALT,PAL],0,510,1,2),
        ('restart',[NTSC,NTSC,BAD]+[NTSC]*3,0,540,0,5),
        ('late',[BAD]*47+[PAL]*3,0,980,1,49),
        ('exhaust',[BAD]*50,0,990,None,50),
        ('last-only',[BAD]*49+[NTSC],0,990,0,50),
        ('stale',[NTSC,None,None],0,510,0,2),
        ('early write error',[],1,40,None,None),
        ('final write error',[NTSC]*3,12,510,0,2),
    ]
    for label,samples,write_error,delay,expected,index in tests:
        for state in (sleeps,writes,reads,logs,polls,ticks):
            state.clear()
        c.mem_write(SP-0x1000,bytes(0x1000))
        put(OBJ+0x6c,0,0)
        put(OBJ+0x90,int(label=='PAL'))
        put(LOCK+24,0xa5a5a5a5)
        for reg,v in [(5,OBJ),(8,0),(10,LOCK),(11,0)]:
            c.reg_write(UC_ARM_REG_R0+reg,v)
        c.reg_write(UC_ARM_REG_SP,SP)
        c.emu_start(0x101f68,0x102058,count=40000)
        assert c.reg_read(UC_ARM_REG_PC)==0x102058 and c.reg_read(UC_ARM_REG_SP)==SP
        assert logs[-1]==(0x1078b0,delay) and ticks==[0,delay] and not guard
        assert word(OBJ+0xe4)==int(expected is not None)
        assert word(LOCK+24)==(0xa5a5a5a5 if expected is None else 0xa5a5a500|expected)
        assert len(reads)==len(samples)*3 and len(writes)==(1 if index is None else 12)
        if index is not None:
            assert sleeps==[5,15,20,100,350]+[10]*index
            assert len(polls)==1 and polls[0][0]==index
        print(label, 'CAM index',index,'requested ms',delay,'reads',len(reads),'format',expected)

    for state,initial,present in [(13,0,1),(0,13,0),(0x4b,0,0),(None,0,0),(None,13,1)]:
        samples = [(state,0,0) if state is not None else None]
        for log in (sleeps,reads,logs,ticks):
            log.clear()
        put(OBJ+0xe4,1)
        put(SP+16,initial)
        for reg,v in [(5,OBJ),(8,0),(10,LOCK),(11,0)]:
            c.reg_write(UC_ARM_REG_R0+reg,v)
        c.reg_write(UC_ARM_REG_SP,SP)
        c.emu_start(0x102058,0x1021dc,count=5000)
        assert c.reg_read(UC_ARM_REG_PC)==0x1021dc and reads==[0x10]
        assert c.reg_read(UC_ARM_REG_R0+6)==present and sleeps==[4]
        assert logs[-1][1]==present
        print('state, prior byte, test result',state,initial,present)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('symbols',type=Path)
    if not __debug__:
        parser.error('Requires assertions')
    args = parser.parse_args()
    verify(args.directory,args.symbols)

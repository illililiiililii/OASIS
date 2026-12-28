"""Isolate the native .061 My Menu timeout and DOWN; never write an input flag in CE."""
import json
from hashlib import sha256
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from struct import pack,unpack
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM,UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_R5,UC_ARM_REG_R8,UC_ARM_REG_R10,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_LR
from check89_route import sites,pefile,lab,ROOT
from check87_route import digest,check,ICON,LOST,trace,race
from check89_extent import OUT


def model():
    sites()
    pe=pefile.PE(str(lab.NAV))
    base=pe.OPTIONAL_HEADER.ImageBase
    imports={i.address:i.ordinal for lib in pe.DIRECTORY_ENTRY_IMPORT
             if lib.dll.lower()==b'coredll.dll' for i in lib.imports}
    sym=json.loads((lab.WORK/'stock-accel/symbols.json').read_bytes())
    exports=sym['modules']['NK/module/coredll.dll']['exports']
    guest=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    guest.mem_map(base,(pe.OPTIONAL_HEADER.SizeOfImage+4095)&~4095)
    guest.mem_write(base,pe.get_memory_mapped_image())
    word=lambda addr:unpack('<I',guest.mem_read(addr,4))[0]
    def set32(addr,value):guest.mem_write(addr,pack('<I',value))
    for stub,name in [(0x2840d8,'KillTimer'),(0x2840f8,'SetTimer')]:
        assert exports[str(imports[word(stub+12)])][1]==name
    obj,parent,layers,root,gate,sink,other=range(0x20000000,0x20070000,0x10000)
    guest.mem_map(obj,0x100000)
    for addr,value in [(obj+0x9ac,parent),(obj+0x9b0,layers),(obj+0x14,12),
        (parent+12,sink),(word(0xa0bf8+0x29c),root),(root+16,gate),(gate+0x3a0,sink),
        (other+0x49574,gate)]:
        set32(addr,value)
    calls=[]
    def trap(c,addr,size,unused):
        if addr in (0xb5930,0x2840d8,0x2840f8,0x11038):
            if addr in (0x2840d8,0x2840f8):
                calls.append((addr,c.reg_read(UC_ARM_REG_R1),c.reg_read(UC_ARM_REG_R2) if addr==0x2840f8 else 0))
            c.reg_write(UC_ARM_REG_R0,1)
            c.reg_write(UC_ARM_REG_PC,c.reg_read(UC_ARM_REG_LR))
        elif addr in (0x941b0,0x947bc,0xa0c00,0xa0ddc,0xab9d8,0xab8b0):
            c.emu_stop()
    guest.hook_add(UC_HOOK_CODE,trap)
    flag=layers+0x37498
    def execute(pc,purpose=0):
        guest.reg_write(UC_ARM_REG_SP,obj+0xfe000)
        guest.reg_write(UC_ARM_REG_R5,purpose)
        guest.reg_write(UC_ARM_REG_R10,obj)
        guest.reg_write(UC_ARM_REG_R8,other)
        guest.emu_start(pc,0,count=260)
        return guest.reg_read(UC_ARM_REG_PC)
    assert execute(0xa0d9c,obj)==0xa0ddc
    assert calls==[(0x2840d8,0x2744,0),(0x2840f8,0x2744,5000)]
    results=[]
    for timer,visible,expect in [(0x2735,1,0x941b0),(0x2744,0,0x947bc),(0x2744,1,0xa0c00)]:
        calls.clear()
        set32(flag,visible)
        assert not word(gate+0x7d60)
        assert execute(0x9412c,timer)==expect
        before=word(gate+0x7d60)
        stop=execute(0xab994)
        after=word(gate+0x7d60)
        if expect==0xa0c00:
            assert calls==[(0x2840d8,0x2744,0),(0x2840d8,0x2735,0),(0x2840f8,0x2735,50)]
            assert (before,after,stop)==(10,9,0xab8b0)
        else:
            assert (before,after,stop)==(0,0,0xab9d8)
        results.append([hex(timer),visible,before,after,hex(stop)])
    return results


def observed(profile,suffix):
    wd=ROOT/('ready85'+profile+'cause89'+suffix)
    file=lab.WORK/('astra89/cause89'+suffix+'.out')
    data=file.read_text('utf8')
    with redirect_stdout(StringIO()) as proof:
        check(wd,file)
        for n in (15,17):trace(data,n,False)
    restored=int(proof.getvalue().splitlines()[0].split()[-1])
    assert restored==3227
    icons=[digest(wd,i) for i in range(15,20)]
    assert all(x in (ICON,LOST) for x in icons)
    rows=[x.split() for x in data.splitlines() if x.startswith('cause89 ')]
    calls=[(int(x[1]),int(x[2]),x[4],int(x[6])) for x in rows if x[3]=='0xa0bd8']
    assert [(n,lr,k) for n,t,lr,k in calls]==[(14,'0xcc67c',1),(15,'0x95608',0),
        (16,'0xcc67c',1),(17,'0x95608',0),(18,'0xcc67c',1),(18,'0x941ac',0)]
    return dict(tag=wd.name,log=sha256(file.read_bytes()).hexdigest(),restored=restored,
                icon=[x==ICON for x in icons],entries=calls)


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    result=dict(ARM=model(),pc43=observed('repaint87trace','b'),pc44=observed('menupaint87','a'),previous=race())
    assert result['pc43']['icon']==[True]+[False]*4 and all(result['pc44']['icon'])
    out=OUT/'menu89.json'
    blob=(json.dumps(result,indent=2)+'\n').encode()
    if out.exists():assert out.read_bytes()==blob
    else:
        with out.open('xb') as f:f.write(blob)
    print(result['ARM'],result['pc44']['restored'],result['pc44']['icon'])

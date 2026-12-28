"""Actual .061 normal APP preamble, in RAM. CString and WinCE calls are models.
No APP archive parser, media, live device, instruction patches or external path input.
"""
from hashlib import sha256
from struct import pack,unpack
import json,sys
import pefile
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM,UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0 as R,UC_ARM_REG_SP as SP,UC_ARM_REG_PC as PC,UC_ARM_REG_LR as LR
from oasis26_oem import OEM
from oasis88_package import DOC

PIN='cfe2ea0e84f2bc4fce518315e7e432a89321e2935bc413b0bcaef6774735272a'
UP='/DiskA/application/UComH_new.up'
APP='/DiskA/application/UComH_new.exe'
IMPORTS={0x38514:11,0x38554:163,0x38544:165,0x384b4:516,0x38664:169,0x38754:166}
S=0x800000
END=S+0x1000


def image():
    exe=(OEM/'install.exe').read_bytes()
    if not __debug__ or sha256(exe).hexdigest()!=PIN:raise ValueError('unrecognized .061 installer')
    with pefile.PE(data=exe) as pe:
        assert pe.OPTIONAL_HEADER.ImageBase==0x10000
        blob=pe.get_memory_mapped_image()
        table={x.address:x.ordinal for d in pe.DIRECTORY_ENTRY_IMPORT if d.dll.lower()==b'coredll.dll'
               for x in d.imports}
        for pc,ordinal in IMPORTS.items():
            stub=blob[pc-0x10000:pc+16-0x10000]
            assert stub[:12]==bytes.fromhex('04c09fe500c09ce51cff2fe1')
            assert table[unpack('<I',stub[12:])[0]]==ordinal
        return blob


def trial(blob,*,exe=True,backup=False,fault='',mode=0):
    if not __debug__ or mode not in (0,1,2) or fault not in ('','attribute','delete','move','inspect'):
        raise ValueError('unsupported preamble model')
    cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    cpu.mem_map(0x10000,0x5b000)
    cpu.mem_write(0x10000,blob)
    cpu.mem_map(S,0x10000)
    cpu.mem_write(0x59cfc,pack('<I',mode))
    files={}
    if exe:files[APP]='current'
    if backup:files[UP]='previous'
    calls=[]
    alloc=[]
    outcome=[]

    def peek(p):
        return unpack('<I',cpu.mem_read(p,4))[0]

    def text(p):
        return bytes(cpu.mem_read(p,192)).decode('utf-16le','replace').split('\0')[0]

    def string(slot,data):
        addr=S+0x2000+len(alloc)*256
        assert len(data)<94 and len(alloc)<24
        cpu.mem_write(addr,(data+'\0').encode('utf-16le'))
        cpu.mem_write(slot,pack('<I',addr))
        alloc.append(addr)
        return slot

    def step(c,pc,size,unused):
        def done(v):
            c.reg_write(R,v&0xffffffff)
            c.reg_write(PC,c.reg_read(LR))
        a,b,d=[c.reg_read(R+i) for i in range(3)]
        if pc==0x12b18:
            done(string(a,text(b)))
        elif pc in (0x13f10,0x13e40):
            done(string(a,text(peek(b))+text(d if pc==0x13f10 else peek(d))))
        elif pc==0x38514:
            assert a+4 in alloc
            done(1)  # modeled live reference; no MFC destructor
        elif pc==0x38754:
            assert text(a)==UP
            calls.append('inspect')
            done(0x20 if UP in files and fault!='inspect' else -1)
        elif pc==0x38664:
            assert text(a)==UP and b==0x80 and UP in files
            calls.append('attribute')
            done(fault!='attribute')
        elif pc==0x38544:
            assert text(a)==UP and UP in files
            calls.append('delete')
            if fault!='delete':del files[UP]
            done(fault!='delete')
        elif pc==0x38554:
            assert (text(a),text(b))==(APP,UP)
            calls.append('move')
            ok=APP in files and UP not in files and fault!='move'
            if ok:files[UP]=files.pop(APP)
            done(ok)
        elif pc==0x384b4:
            done(5 if APP in files else 2)
        elif pc in (0x1b89c,0x12720):done(0)  # logging only
        elif pc==0x13270:
            assert [text(peek(p)) for p in (b,d)]==['app','format']
            calls.append('format-query')
            outcome.append('next')
            c.emu_stop()
        elif pc==0x143e8:
            # Do not execute the emergency operation.
            outcome.append('emergency-entry')
            c.emu_stop()
        elif pc==0x147fc:
            assert a==0
            outcome.append('rejected')
        elif pc==0x39990:
            c.emu_stop()
        elif not (0x13ff4<=pc<=0x14324 or 0x143b0<=pc<0x14444 or 0x147f4<=pc<=0x147fc or
                  0x44a00<=pc<=0x44a40 or 0x195a0<=pc<=0x195b4):
            raise ValueError('unexpected branch '+hex(pc))
    cpu.hook_add(UC_HOOK_CODE,step)
    for entry in [0x44a00,0x44a28,0x143b0]:
        cpu.reg_write(SP,S+0xe000)
        cpu.reg_write(R,S+0x400)
        cpu.reg_write(LR,END)
        cpu.emu_start(entry,END,count=400)
        assert cpu.reg_read(SP)==S+0xe000 or outcome in (['next'],['emergency-entry'])
    assert len(outcome)==1
    return dict(mode=mode,exe=exe,backup=backup,fault=fault,calls=calls,exit=outcome[0],
                manager=files.get(APP),retained=files.get(UP))


def battery():
    blob=image()
    cases=[]
    # No installer state from one execution is reused by the next.
    for mode in (0,2):
        for exe,up,fault,expect,calls in (
            (True,False,'',(None,'current','next'),'inspect move format-query'),
            (False,False,'',(None,None,'rejected'),'inspect move'),
            (True,True,'',(None,'current','next'),'inspect attribute delete move format-query'),
            (False,True,'',(None,None,'rejected'),'inspect attribute delete move'),
            (True,True,'move',('current',None,'rejected'),'inspect attribute delete move'),
            (True,True,'inspect',('current','previous','rejected'),'inspect move'),
            (True,True,'attribute',('current','previous','rejected'),'inspect attribute'),
            (True,True,'delete',('current','previous','rejected'),'inspect attribute delete'),
            (True,False,'move',('current',None,'rejected'),'inspect move')):
            case=trial(blob,mode=mode,exe=exe,backup=up,fault=fault)
            assert (case['manager'],case['retained'],case['exit'])==expect
            assert case['calls']==calls.split()
            cases.append(case)
    guard=trial(blob,mode=1)
    assert guard['exit']=='emergency-entry' and not guard['calls']
    return dict(installer=PIN,pc_only=True,observations=cases,excluded=guard)


if __name__=='__main__':
    if sys.argv[1:]:raise ValueError('no path arguments')
    doc=battery()
    dst=DOC/'oasis89'/'backup89-arm.json'
    raw=(json.dumps(doc,indent=2)+'\n').encode()
    if dst.exists():assert dst.read_bytes()==raw
    else:
        with dst.open('xb') as f:f.write(raw)
    print(len(doc['observations']),'normal, emergency excluded')

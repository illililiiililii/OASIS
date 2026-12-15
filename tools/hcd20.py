"""OASIS offline ARM probe. No OS device, power or USB operations."""
import json
import struct
from hashlib import sha256
from pathlib import Path

import pefile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R3,
                               UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_LR)
from inspect_ce import inspect_rom
from ce9_stage_probe import PyFatFS

ROOT = Path('D:/GD13MY-Dev-Interim/Workspace')
BASE = 0xc08c0000
OBJ = 0x20000000
STOP = OBJ+0x1000
CALLS = {0x35f8:'object', 0x109b0:'debug', 0x109a0:'create', 0x10850:'signal',
         0x10880:'close', 0x10990:'sleep', 0x10860:'free'}


def probe(code, base, entry, command, fail):
    uc = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    uc.mem_map(base, 0x20000)
    uc.mem_write(base+0x1000, code)
    uc.mem_map(OBJ, 0x10000)
    uc.mem_write(OBJ, struct.pack('<III', 42, OBJ+256, OBJ+512))
    uc.mem_write(OBJ+44, struct.pack('<I', 99))
    uc.reg_write(UC_ARM_REG_SP, OBJ+0xf000)
    uc.reg_write(UC_ARM_REG_LR, STOP)
    uc.reg_write(UC_ARM_REG_R0, OBJ)
    uc.reg_write(UC_ARM_REG_R1, command)
    events = []
    hooks = {BASE+r:name for r,name in CALLS.items()} if base == BASE else {}
    hooks.update({OBJ+256:'off', OBJ+512:'on'})

    def step(cpu, addr, size, _):
        name = hooks.get(addr)
        if not name:
            return
        a, b = cpu.reg_read(UC_ARM_REG_R0), cpu.reg_read(UC_ARM_REG_R1)
        if name == 'create':
            assert bytes(cpu.mem_read(cpu.reg_read(UC_ARM_REG_R3),24)).decode('utf-16le') == 'EXT_USB_Off\0'
        if name != 'debug':
            events.append([name,a,b] if name in ('on','off','signal') else [name,a] if name in ('close','sleep','free') else [name])
        result = {'object':OBJ,'create':88}.get(name,1)
        cpu.reg_write(UC_ARM_REG_R0, 0 if fail==name else result)
        cpu.reg_write(UC_ARM_REG_PC,cpu.reg_read(UC_ARM_REG_LR))

    uc.hook_add(UC_HOOK_CODE,step)
    uc.emu_start(base+entry, STOP, count=300)
    assert uc.reg_read(UC_ARM_REG_PC)==STOP
    return dict(fail=fail, result=uc.reg_read(UC_ARM_REG_R0), events=events)


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    with PyFatFS(str(ROOT/'accel11-usb/contiguous/phone.img'),offset=1048576,read_only=True) as fs:
        data=fs.readbytes('/Application/Av/LibUSB.dll')
    assert sha256(data).hexdigest()=='ee79d6f73e93c8682d68541bed66ee4f8ff8c082fe8b4c183e45aa68cca6d87a'
    pe=pefile.PE(data=data)
    entry, = [s.address for s in pe.DIRECTORY_ENTRY_EXPORT.symbols if s.name==b'lUSBResetUSB']
    assert entry==0x9e08
    app=probe(pe.get_memory_mapped_image()[4096:65536],0x100000,entry,0,None)
    assert not app['events'] and app['result']==0
    image=Path('D:/gd13my-h264-neon/firmware/extracted/GD13MY/BSP/0002dfc7_kernel').read_bytes()
    assert sha256(image).hexdigest()=='272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e'
    _, read=inspect_rom(image,include_reader=True)
    code=read(0x84ce0000,67004)[0]
    control=probe(code,BASE,0xae64,0,None)
    assert control['result']==0 and not control['events']
    cases=[probe(code,BASE,0xae64,0x22228f,f) for f in (None,'off','create','signal','on')]
    for case in cases:
        h=0 if case['fail']=='create' else 88
        assert case['result']==1 and case['events']==[
            ['object'],['off',42,59],['create'],['signal',h,3],['close',h],
            ['sleep',3500],['on',42,59],['close',99],['free',OBJ]]
    print(json.dumps(dict(app=app,control=control,synthetic=cases)))


if __name__=='__main__':
    main()

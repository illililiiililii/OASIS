"""OASIS .061 loader lifetime probe. Real ARM control flow, modeled callees."""
import json
from hashlib import sha256
from struct import pack, unpack_from

import pefile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP

from oasis27_side import ROOT, EXE, OLD, app_files, load
from oasis27_delta import FINAL


def probe(image, base, target, fault):
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.mem_map(base, (len(image)+4095) & ~4095)
    cpu.mem_write(base, image)
    obj, path, stack, end = 0x1900000, 0x1901000, 0x1920000, 0x192ff00
    cpu.mem_map(obj, 0x30000)
    name = 'nfdNaviGui_lit.gcf'.encode('utf-16le')
    cpu.mem_write(path, name)
    live = {}
    events = []
    cache = 0
    serial = 0

    def hook(u, pc, size, data):
        nonlocal serial, cache
        if 0x297804 <= pc <= 0x297b64:
            return
        a,b,c,d = [u.reg_read(UC_ARM_REG_R0+i) for i in range(4)]
        result = 1
        if pc == 0x298dc0:
            result = cache
            events.append('hit' if cache else 'miss')
        elif pc == 0x283ee8:
            assert (a,b,c,d) == (path,0x80000000,3,0)
            assert unpack_from('<III',u.mem_read(u.reg_read(UC_ARM_REG_SP),12)) == (3,128,0)
            serial += 1
            assert not live
            result = serial
            live[result] = 0
            events.append(f'open {result}')
        elif pc == 0x283f18:
            del live[a]
            events.append(f'close {a}')
        elif pc == 0x2842a8:
            offset = live[a]
            n = c - int((a == 1 and fault == 'short_header') or
                        (a == 2 and fault == 'short_index'))
            assert offset+n <= len(target)
            u.mem_write(b,target[offset:offset+n])
            u.mem_write(d,pack('<I',n))
            live[a] += n
            events.append(f'read {a} {offset} {n}')
        elif pc == 0x2cf264:
            assert a in live and c == d == 0
            live[a] = result = b
        elif pc == 0x284744:
            result = obj if b == 80 else obj+0x3000
            assert a*b <= 0x10000
        elif pc == 0x2cf3d4:
            result = len(name)//2
        elif pc == 0x2844f4:
            result = obj+0x1500
        elif pc == 0x2cf3c4:
            u.mem_write(a,name)
            result = a
        elif pc == 0x2cf384:
            u.mem_write(a,bytes(u.mem_read(b,c)))
            result = a
        elif pc in (0x284594,0x298e7c):
            result = obj+0x2000
            u.mem_write(result,pack('<II',result+4,0x300000))
        elif pc == 0x298e0c:
            assert b == obj
            cache = b
            events.append('publish')
        elif pc not in (0x298e24,0x298e34,0x28446c,0x2d01cc,0x284ac8,
                        0x284af0,0x298ff8,0x298f84,0x2844e4,0x300000):
            raise AssertionError(hex(pc))
        u.reg_write(UC_ARM_REG_R0,result)
        u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))

    cpu.hook_add(UC_HOOK_CODE,hook)
    for call in range(1 if fault else 2):
        cpu.reg_write(UC_ARM_REG_R0,path)
        cpu.reg_write(UC_ARM_REG_SP,stack)
        cpu.reg_write(UC_ARM_REG_LR,end)
        cpu.emu_start(0x297844,end,count=1000)
        assert cpu.reg_read(UC_ARM_REG_PC) == end
        assert cpu.reg_read(UC_ARM_REG_R0) == (0 if fault else obj)
        if not fault:
            assert unpack_from('<IH',cpu.mem_read(obj+8,6)) == (2,call+1)
    assert list(live) == {'short_header':[1],'short_index':[],None:[2]}[fault]
    assert serial == (1 if fault == 'short_header' else 2)
    assert bool(cache) == (not fault)
    return dict(events=events, remaining=list(live))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    files = {p.lower():b for p,b in app_files(*load(ROOT/'archive')) if p.lower() in (EXE, OLD)}
    assert sha256(files[EXE]).hexdigest() == '7720bd3b575142e5c6b1be95cf918e903af6ac4d5e4cf1007f57b09a7b0a5485'
    assert sha256(files[OLD]).hexdigest() == FINAL
    pe = pefile.PE(data=files[EXE])
    print(json.dumps({f or 'success':probe(pe.get_memory_mapped_image(),pe.OPTIONAL_HEADER.ImageBase,
                                           files[OLD],f) for f in (None,'short_header','short_index')},indent=2))

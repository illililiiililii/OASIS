"""Read-only .061 LibMMCodec admission continuation. Synthetic CE and file helpers."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, unpack, unpack_from

import pefile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP
from build_gd13my_diska import app_files

OBJ = 0x5fd998
MEDIA = 0x238590
MESSAGE = 0x710000
STACK = 0x720000


def verify(directory, exports):
    data = next(d for n, d in app_files((directory/'APP.hdr').read_bytes(),
                                       (directory/'APP.spd.000').read_bytes())
                if n.lower().endswith('/libmmcodec.dll'))
    assert sha256(data).hexdigest() == 'b152e2238304acd3aa2dae947a17872ec3cff7165995faa87f802d09543bbfc2'
    pe = pefile.PE(data=data)
    code = pe.get_memory_mapped_image()
    assert pe.OPTIONAL_HEADER.ImageBase == 0x100000
    symbols = {s.name: s.address+0x100000 for s in pe.DIRECTORY_ENTRY_EXPORT.symbols}
    assert symbols[b'lmmCodecDRMResponse'] == 0x116788
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.mem_map(0x100000, pe.OPTIONAL_HEADER.SizeOfImage)
    cpu.mem_write(0x100000, code)
    cpu.mem_map(MESSAGE, 0x20000)
    word = lambda addr: unpack('<I', cpu.mem_read(addr,4))[0]
    store = lambda addr,v: cpu.mem_write(addr,pack('<I',v))
    reg = lambda n: cpu.reg_read(UC_ARM_REG_R0+n)
    setreg = lambda n,v: cpu.reg_write(UC_ARM_REG_R0+n,v)
    assert word(0x116794) == OBJ and word(0x1051b0) == MEDIA+8
    rom = json.loads(exports.read_bytes())['modules']['coredll.dll']['exports']
    names = {s['ordinal']:s['name'] for s in rom}
    dll, = [d for d in pe.DIRECTORY_ENTRY_IMPORT if d.dll.lower()==b'coredll.dll']
    imports = {i.address:names[i.ordinal] for i in dll.imports if i.ordinal in names}
    sites = {0x126528:'NKDbgPrintfW',0x1265a8:'Sleep',0x1268d8:'KillTimer',
             0x1268c8:'PostMessageW',0x126638:'CreateFileW',0x126628:'GetFileSize',0x126518:'CloseHandle'}
    for addr,name in sites.items():
        assert imports[word(addr+12)] == name
    helpers = {0x17e118:'__utod',0x17e11c:'__muld',0x17e120:'__dtou',0x17e114:'__rt_udiv'}
    for index,(iat,name) in enumerate(helpers.items()):
        assert imports[iat] == name
        stub = MESSAGE + 0x100 + 4*index
        store(iat,stub)
        sites[stub] = name

    def real(n):
        return unpack('<d',pack('<II',reg(n),reg(n+1)))[0]

    def put_real(x):
        lo,hi = unpack('<II',pack('<d',x))
        setreg(0,lo)
        setreg(1,hi)

    def on_instruction(c,pc,size,_):
        if pc in (0x1087c4,0x1070e0):
            result['exit'] = pc
            c.emu_stop()
            return
        if pc == 0x10514c:
            result['rate'] = reg(1)
            return
        if pc not in sites:
            return
        name = sites[pc]
        if name == 'PostMessageW':
            event = reg(3)
            assert [reg(i) for i in range(3)] == [0xaa,0xbb,0]
            assert (word(MESSAGE),word(MESSAGE+4),word(MESSAGE+8)) == (event,0,0)
            assert word(OBJ+0x2a8) == event
            events.append(event)
            setreg(0,1)
        elif name == 'Sleep':
            assert reg(0)==10
            result['polls'] += 1
            if result['polls'] >= 4:
                result['exit'] = 'waiting'
                c.emu_stop()
                return
            if response is not None:
                setreg(0,response)
                c.reg_write(UC_ARM_REG_PC, symbols[b'lmmCodecDRMResponse'])
                return
        elif name == 'KillTimer':
            assert reg(1)==0x2694
        elif name == 'CreateFileW':
            result['opened'] = True
            setreg(0,0xffffffff if length is None else 0x55)
        elif name == 'GetFileSize':
            assert length is not None and reg(0)==0x55
            store(reg(1),length>>32)
            setreg(0,length & 0xffffffff)
        elif name == 'CloseHandle':
            assert reg(0)==0x55
            result['closed'] = True
        elif name == '__utod':
            assert reg(0)==length
            put_real(float(reg(0)))
        elif name == '__muld':
            assert real(2)==0.008
            put_real(real(0)*real(2))
        elif name == '__dtou':
            setreg(0,int(real(0)))
        elif name == '__rt_udiv':
            assert reg(0)==duration//1000 and reg(1)==int(length*.008)
            setreg(0,reg(1)//reg(0))
        c.reg_write(UC_ARM_REG_PC,c.reg_read(UC_ARM_REG_LR))

    cpu.hook_add(UC_HOOK_CODE,on_instruction)
    length = duration = response = result = events = None

    def run(video, audio, width, *, reply=1, n=125000, ms=1000, audio_rate=0, notify=True):
        nonlocal length,duration,response,result,events
        length,duration,response = n,ms,reply
        result,events = dict(polls=0),[]
        cpu.mem_write(OBJ,bytes(0x300))
        cpu.mem_write(MEDIA,bytes(0xb0))
        cpu.mem_write(OBJ+8,pack('<II',0xaa if notify else 0,0xbb))
        store(OBJ+0x2c,MESSAGE)
        cpu.mem_write(MEDIA+12,pack('<III',video,width,480))
        store(MEDIA+0x30,audio)
        store(MEDIA+0xa8,ms)
        store(MEDIA+0x68,audio_rate)
        setreg(5,OBJ)
        setreg(6,MEDIA)
        cpu.reg_write(UC_ARM_REG_SP,STACK)
        cpu.emu_start(0x106ea8,0,count=600)
        assert 'exit' in result and cpu.reg_read(UC_ARM_REG_SP)==STACK
        return result,tuple(events)

    counts = Counter()
    for v in range(1,256):
        for a in (0,1,0x3e,0x40):
            for w in (720,800):
                info, posted = run(v,a,w)
                tags = []
                if v in (5,15,16):
                    tags.append(21)
                elif a==0x40:
                    tags.append(20)
                elif v in (6,9,17):
                    tags.append(21)
                elif v not in range(10,15) and a==0x3e:
                    tags.append(20)
                else:
                    if v not in range(10,15) and not a:
                        tags.append(20)
                    if w>720:
                        tags.append(22)
                passes = w==720 and (not tags or (tags==[20] and a==0))
                assert posted==tuple(tags) and info['exit']==(0x1070e0 if passes else 0x1087c4)
                assert info['polls']==int(not passes)
                counts[(posted,passes)] += 1
    print('synthetic matrix',counts)
    for reply in (0,1,2,3,4,None):
        for notify in (True,False):
            info,posted = run(6,1,720,reply=reply,notify=notify)
            assert info['exit']==(0x1087c4 if reply in (1,2,3) else 'waiting')
            assert posted==((21,) if notify else ())
    print('12 event cases')
    for n,ms,rate,expected in ((262624,1000,0,2100),(262625,1000,0,2101),
                               (262625,1999,0,2101),(262625,2000,0,1050),
                               (262625,1000,125,2100),(262625,1000,262750,0xffffffff),
                               (1<<32,1000,0,None),(None,1000,0,None),(1000,999,0,None)):
        info,_ = run(1,1,720,n=n,ms=ms,audio_rate=rate)
        assert info.get('rate')==expected,info
        assert info['exit']==(0x1070e0 if expected is not None and expected<=2100 else 0x1087c4)
        assert bool(info.get('closed'))==(n is not None)
    for v in range(10,15):
        info,_ = run(v,1,720,n=None)
        assert info['exit']==0x1070e0 and 'opened' not in info
    print('14 bitrate cases')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('exports',type=Path)
    if not __debug__:
        p.error('Requires assertions')
    args = p.parse_args()
    verify(args.directory,args.exports)

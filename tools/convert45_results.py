"""Check paired guest timings, execute actual A009 RGB565 on the fixture and compare strided ARM kernels."""
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import median
from struct import pack,unpack
import sys
from zlib import crc32

import av
from capstone import Cs,CS_ARCH_ARM,CS_MODE_ARM
from elftools.elf.elffile import ELFFile
import pefile
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_PC
from build_ce_ffmpeg9 import ce,decoder,planar_bytes
from build_gates43 import WORK
from gates44_results import INPUT

ARM=Cs(CS_ARCH_ARM,CS_MODE_ARM)


def summarize(data):
    lines=data.decode('ascii').splitlines()
    assert lines[:1]==['OASIS43 sw_decode_bench NEW'] and len(lines)==29
    assert re.fullmatch(r'END OK tick=\d+',lines[-1])
    assert lines[2].startswith('PAIR45 input='+INPUT+' hz=32768 BEGIN ')
    assert all('FAIL' not in line for line in lines)
    stats=[]
    for ff in range(2):
        entries=[]
        for i in range(12):
            row=lines[4+ff*12+i]
            assert row.startswith(f'PAIR ff={ff} i={i} ') and ' CRC_OK ' in row
            entries.append({k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',row)})
        stats.append(dict(codec=['h264bsd','FFmpeg'][ff],ticks=entries,
            median_ms={k:round(median(e[k] for e in entries)*1000/32768,3)
                       for k in ('uy0','uy1','rgb0','rgb1')},
            mean_ms={k:round(sum(e[k] for e in entries)*1000/(32768*12),3)
                     for k in ('uy0','uy1','rgb0','rgb1')}))
    return dict(input=INPUT,hz=32768,init_ticks=int(lines[3].split()[0].split('=')[1]),
                sha256=sha256(data).hexdigest(),paired=stats)


def machine():
    q=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    q.mem_map(0x10000,0x300000)
    q.mem_map(0x400000,0x200000)
    return q


def run(q,entry,args):
    for n,x in enumerate(args[:4]):q.reg_write(UC_ARM_REG_R0+n,x)
    q.mem_write(0x5ff000,b''.join(pack('<I',v) for v in args[4:]))
    q.reg_write(UC_ARM_REG_SP,0x5ff000)
    q.reg_write(UC_ARM_REG_LR,0x5ff800)
    q.emu_start(entry,0x5ff800,timeout=30000000)
    assert q.reg_read(UC_ARM_REG_PC)==0x5ff800


def audit(bundle):
    dll=WORK/'astra42/candidate-worker/i30usb.dll'
    assert sha256(dll.read_bytes()).hexdigest()=='b86f2fb6192cd0a665a10045db74da08578f56d9dd04113292add94f8b82717c'
    p=pefile.PE(str(dll))
    a=machine()
    a.mem_write(p.OPTIONAL_HEADER.ImageBase,p.get_memory_mapped_image())
    abi=json.loads((dll.parent/'abi.json').read_bytes())['i30usb.dll']
    addr=p.OPTIONAL_HEADER.ImageBase+abi['video_profile_rvas']['i30_yuv420_to_rgb565']
    assert addr==0x164d8
    guest=machine()
    with (bundle/'compare45.elf').open('rb') as h:
        elf=ELFFile(h)
        syms={v.name:(v.entry.st_value,v.entry.st_size) for v in elf.get_section_by_name('.symtab').iter_symbols()}
        for name in ('.text','.data','.rdata'):
            sec=elf.get_section_by_name(name)
            guest.mem_write(sec['sh_addr'],sec.data())
    lut=bytearray()
    for shift,offset in [(3,11),(2,5),(3,0)]:
        for i in range(1024):
            lut+=pack('<H',(max(0,min(255,i-320))>>shift)<<offset)
    guest.mem_write(syms['lut'][0],bytes(lut))
    crc=unpack('<12I',guest.mem_read(syms['rgb_crc'][0],48))
    dst=syms['packed'][0]
    d=decoder()
    rows=[]
    for i,(au,_) in enumerate(ce.stress_frames(30,12,motion=True)):
        f,=d.decode(av.Packet(au))
        raw=planar_bytes(f)
        a.mem_write(0x400000,raw)
        run(a,addr,[800,480,0x400000,0x400000+384000,0x400000+480000,0x500000])
        rgb=bytes(a.mem_read(0x500000,768000))
        assert crc32(rgb)==crc[i]
        rows.append(f'{crc[i]:08x}')
        if i!=0:continue
        strides=[832,416,448]
        for base,off,n,pitch in zip([0x400000,0x470000,0x490000],[0,384000,480000],[800,400,400],strides):
            guest.mem_write(base,b''.join(raw[j:j+n]+b'\xa5'*(pitch-n) for j in range(off,off+n*(480 if n==800 else 240),n)))
        guest.mem_write(0x4c0000,pack('<8I',800,480,0x400000,0x470000,0x490000,*strides))
        for old,new in [('old_yuv','new_yuv'),('rgb565','new_rgb')]:
            run(guest,syms[old][0],[0x4c0000])
            ref=bytes(guest.mem_read(dst,768000))
            if new=='new_rgb':assert ref==rgb
            guest.mem_write(dst,b'\xa5'*768000)
            run(guest,syms[new][0],[0x4c0000])
            assert bytes(guest.mem_read(dst,768000))==ref
    functions={}
    for key in ['A009','rgb565','old_yuv','new_rgb','new_yuv']:
        start,n=(addr,0x65e4-0x64d8) if key=='A009' else syms[key]
        image=(a if key=='A009' else guest).mem_read(start,n)
        ops=[i.mnemonic for i in ARM.disasm(bytes(image),start)]
        assert not any(k in ('bl','blx','udiv','sdiv') or k.startswith('v') for k in ops)
        functions[key]=dict(bytes=n,mul_mla_sites=sum(k in ('mul','mla') for k in ops))
    return dict(A009_rgb_crc=rows,padded_plane_strides=strides,kernels=functions)


if __name__=='__main__':
    if not __debug__:raise ValueError()
    result=summarize(Path(sys.argv[2]).read_bytes())
    result.update(audit(Path(sys.argv[1])))
    print(json.dumps(result,indent=2))

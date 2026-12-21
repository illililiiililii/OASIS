"""Run the candidate CSC dispatcher on ARM, independent of live display APIs."""
import os
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
import re
import struct
from zlib import crc32

import av
from build_ce_ffmpeg9 import ce,decoder,planar_bytes
from elftools.elf.elffile import ELFFile
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1

C=r'''
#include "experiments/video47.h"
int dispatch(unsigned *p,unsigned kind){
    Frame47 frame;
    Tables45 table;
    if(!planes47(&frame,p))return 0;
    if(!kind)init45(&table);
    return convert47(&frame,&table,800,480,(uint8_t*)p[8],p[9],kind);
}
'''
if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    cpu.mem_map(0x10000,0x400000)
    with TemporaryDirectory() as t:
        obj=Path(t)/'planes.elf'
        run([os.environ['GD13MY_HOME_CC'],'-x','c','-','-O3','-marm','-mcpu=arm926ej-s',
             '-ffreestanding','-fno-strict-aliasing','-Isrc/ce','-nostartfiles','-Wl,-e,dispatch',
             '-Wl,-Ttext,0x10000','-o',obj],input=C.encode(),check=True)
        with obj.open('rb') as f:
            elf=ELFFile(f)
            for seg in elf.iter_segments():
                if seg['p_type']=='PT_LOAD' and seg['p_filesz']:
                    cpu.mem_write(seg['p_vaddr'],seg.data())
            start=elf.header['e_entry']
    par=[800,480,0x40001,0xc0002,0xe0003,837,411,415,0x100004,768000]
    def call(params,kind):
        cpu.mem_write(0x30000,struct.pack('<10I',*params))
        for reg,val in ((UC_ARM_REG_LR,0x20000),(UC_ARM_REG_SP,0x300000),(UC_ARM_REG_R0,0x30000),(UC_ARM_REG_R1,kind)):
            cpu.reg_write(reg,val)
        cpu.emu_start(start,0x20000,count=60000000)
        assert cpu.reg_read(UC_ARM_REG_PC)==0x20000
        return cpu.reg_read(UC_ARM_REG_R0)
    log=Path('docs/research/gd13my-hardware-acceleration/oasis46/sw46.txt').read_text()
    refs=re.findall(r'uyvy=([0-9a-f]{8}) rgb565=([0-9a-f]{8}) CRC_OK',log)
    codec=decoder()
    for i,(au,_) in enumerate(ce.stress_frames(30,12,motion=True)):
        f,=codec.decode(av.Packet(au))
        raw=planar_bytes(f)
        at=0
        for j,width in enumerate((800,400,400)):
            for y in range(480 if not j else 240):
                cpu.mem_write(par[2+j]+y*par[5+j],raw[at:at+width])
                at+=width
        for kind in (0,1):
            cpu.mem_write(par[8]-4,b'head'+bytes(par[9])+b'tail')
            assert call(par,kind)==1
            data=cpu.mem_read(par[8]-4,par[9]+8)
            assert data[:4]==b'head' and data[-4:]==b'tail'
            assert crc32(data[4:-4])==int(refs[i][1-kind],16)
    assert i==11
    for index,bad in [(0,799),(1,481),(2,0),(3,0xfffffff0),(5,799),(6,4097),(7,399),(8,0x100005),(9,767999)]:
        params=par.copy()
        params[index]=bad
        for kind in (0,1):assert not call(params,kind)
    print('24 padded-plane CRCs and guards, 18 rejected contracts')

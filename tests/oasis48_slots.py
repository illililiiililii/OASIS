"""Count executed ARM instructions for receive only and exercise full/wrap/stop."""
import os
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from elftools.elf.elffile import ELFFile
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM,UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_PC,UC_ARM_REG_R0

SOURCE=r'''
#define OASIS_A009
#define OASIS_MEDIA_BURST
#include "experiments/ce_guidance_channels.h"
static I30TrialChannels c;
static uint8_t wires[2][16384];
static uint8_t *slot[2];
static unsigned acks;
static int ack(void *ctx,unsigned stream,uint32_t session) {
    if (stream || session!=10)return 0;
    acks++;
    return 1;
}
#define CHECK(x) do { if(!(x))return __LINE__; } while(0)
int setup(void){
    i30_trial_channels_init(&c);
    for(unsigned i=0;i<2;i++){
        slot[i]=wires[i];
        CHECK(!i30_trial_channels_start(&c,i,10+i));
    }
#ifdef OASIS_DEV48
    c.receiving=slot;
#endif
    return 0;
}
int receive(void){
    return i30_trial_channels_receive(&c,0,10,slot[0]+10,8192);
}
int verify(void){
    CHECK(c.pending[0]==1);
    CHECK(!i30_trial_channels_stop(&c,1));
    CHECK(!i30_trial_channels_start(&c,0,10));
    for(unsigned i=0;i<4;i++){
        slot[0][10]=i+1;
        CHECK(!i30_trial_channels_receive(&c,0,10,slot[0]+10,4));
    }
    uint8_t *before=slot[0];
    CHECK(i30_trial_channels_receive(&c,0,10,before+10,4)==-1 && slot[0]==before);
    CHECK(!i30_trial_channels_receive(&c,1,11,slot[1]+10,640));
    CHECK(i30_trial_channels_pump(&c,0,ack,0)==1);
    CHECK(i30_trial_channels_receive(&c,0,9,before+10,4)==-1 && slot[0]==before);
#ifdef OASIS_DEV48
    CHECK(i30_trial_channels_receive(&c,0,10,before+8,4)==-1 && slot[0]==before);
    CHECK(i30_trial_channels_receive(&c,0,10,before+10,16376)==-1 && slot[0]==before);
#endif
    slot[0][10]=5;
    CHECK(!i30_trial_channels_receive(&c,0,10,slot[0]+10,4));
    for(unsigned i=0;i<4;i++)CHECK(i30_trial_channels_pump(&c,0,ack,0)==1);
    CHECK(acks==5 && c.pending[1]==1 && c.audio.queue.used[0]==20);
    for(unsigned i=0;i<5;i++)CHECK(c.audio.queue.pcm[0][4*i]==i+1);
    CHECK(!i30_trial_channels_stop(&c,3));
    CHECK(!c.pending[0] && !c.pending[1] && !c.audio.queue.used[0]);
    CHECK(!i30_trial_channels_start(&c,0,10));
    CHECK(!i30_trial_channels_receive(&c,0,10,slot[0]+10,4));
    CHECK(i30_trial_channels_pump(&c,0,ack,0)==1 && acks==6);
    return 0;
}
'''


def exercise(new):
    cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    cpu.mem_map(0x10000,0x400000)
    with TemporaryDirectory() as t:
        obj=Path(t)/'slots.elf'
        run([os.environ['GD13MY_HOME_CC'],'-x','c','-','-Os','-marm','-mcpu=arm926ej-s',
             '-ffreestanding','-Isrc/ce','-nostartfiles','-Wl,-e,setup','-Wl,-Ttext,0x10000',
             '-o',obj],input=(('#define OASIS_DEV48\n' if new else '')+SOURCE).encode(),check=True)
        with obj.open('rb') as f:
            elf=ELFFile(f)
            for seg in elf.iter_segments():
                if seg['p_type']=='PT_LOAD' and seg['p_filesz']:
                    cpu.mem_write(seg['p_vaddr'],seg.data())
            symbols={s.name:s['st_value'] for s in elf.get_section_by_name('.symtab').iter_symbols()}
    count=0
    def tick(*_):
        nonlocal count
        count+=1
    def call(name):
        cpu.reg_write(UC_ARM_REG_LR,0x400000)
        cpu.reg_write(UC_ARM_REG_SP,0x3f0000)
        cpu.emu_start(symbols[name],0x400000,count=500000)
        assert cpu.reg_read(UC_ARM_REG_PC)==0x400000
        assert cpu.reg_read(UC_ARM_REG_R0)==0,(name,cpu.reg_read(UC_ARM_REG_R0))
    call('setup')
    hook=cpu.hook_add(UC_HOOK_CODE,tick)
    call('receive')
    cpu.hook_del(hook)
    call('verify')
    return count


if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    old,new=exercise(False),exercise(True)
    assert 0<new<old
    print('8192-byte ARM receive fixture',old,new,'wrap / reject / restart OK')

"""Compile the unmodified CE queue_touch body for isolated Cortex-A8 sequence tests."""
import argparse,hashlib,json,re,subprocess,tempfile
from pathlib import Path
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_PC
p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--cc',type=Path,required=True);a=p.parse_args()
f=a.repo/'src/ce/ce_aa_native_display.cpp';raw=f.read_bytes();expected=subprocess.check_output(['git','-C',str(a.repo),'show','b1e1700:src/ce/ce_aa_native_display.cpp']);assert raw.replace(b'\r\n',b'\n')==expected.replace(b'\r\n',b'\n')
s=raw.decode('utf-8-sig');m=re.search(r'void queue_touch\(Projection \*state, uint32_t message, int32_t detail\)\s*\{.*?\n\}',s,re.S);assert m
prefix='''#include <stdint.h>\nconstexpr unsigned I30_VIDEO_WIDTH=800,I30_VIDEO_HEIGHT=480;\nconstexpr unsigned I30_TOUCH_DOWN=2,I30_TOUCH_UP=3,I30_TOUCH_MOVE=4;\nconstexpr uint32_t wm_lbuttondown=0x201,wm_lbuttonup=0x202;\n#define I30_TOUCH_ACTION(sample) ((sample)>>19)\nstruct Projection{bool touch_pressed,touch_reset; unsigned touch_head,touch_count;uint32_t touch_position,touches[32];};\nvoid reset_touch(Projection*s){s->touch_head=s->touch_count=0;s->touch_pressed=false;s->touch_reset=true;}\n'''
suffix='''\nextern "C" uint32_t probe(unsigned mode){Projection s={};uint32_t d=0x201,u=0x202;int32_t pt=(240<<16)|400;queue_touch(&s,d,pt); if(mode==0)queue_touch(&s,d,pt);queue_touch(&s,u,pt);if(mode==0)queue_touch(&s,u,pt);if(mode==1){queue_touch(&s,d,pt);queue_touch(&s,u,pt);} uint32_t result=s.touch_count;for(unsigned i=0;i<s.touch_count&&i<4;i++)result|=I30_TOUCH_ACTION(s.touches[i])<<(8+4*i);return result;}\n'''
with tempfile.TemporaryDirectory() as tmp:
 t=Path(tmp);src=t/'probe.cpp';elf=t/'probe.elf';binary=t/'probe.bin';src.write_text(prefix+m.group()+suffix,encoding='utf-8')
 subprocess.run([str(a.cc),'-marm','-mcpu=cortex-a8','-Os','-ffreestanding','-fno-exceptions','-fno-rtti','-fno-stack-protector','-nostdlib','-Wl,-Ttext=0x10000,-e,probe',str(src),'-o',str(elf),'-lc','-lgcc'],check=True)
 obj=a.cc.with_name('arm-none-eabi-objcopy.exe');nm=a.cc.with_name('arm-none-eabi-nm.exe');subprocess.run([str(obj),'-O','binary',str(elf),str(binary)],check=True)
 symbols={q[2]:int(q[0],16) for line in subprocess.check_output([str(nm),str(elf)],text=True).splitlines() if len(q:=line.split())==3}
 image=binary.read_bytes()
c=Uc(UC_ARCH_ARM,UC_MODE_ARM);c.mem_map(0x10000,0x20000);c.mem_write(0x10000,image);c.mem_map(0x30000,0x10000)
rows=[]
for mode,description,expected_actions in [(0,'down down up up',[2,3]),(1,'down up down up',[2,3,2,3]),(2,'down up',[2,3])]:
 c.reg_write(UC_ARM_REG_SP,0x3f000);c.reg_write(UC_ARM_REG_LR,0x2fff0);c.reg_write(UC_ARM_REG_R0,mode);c.emu_start(symbols['probe'],0x2fff0,count=100000);assert c.reg_read(UC_ARM_REG_PC)==0x2fff0
 value=c.reg_read(UC_ARM_REG_R0);actions=[(value>>(8+4*i))&15 for i in range(value&255)];assert actions==expected_actions
 rows.append({'messages':description,'queued_actions':actions})
print(json.dumps({'source_sha256':hashlib.sha256(raw).hexdigest(),'scope':'actual queue_touch body compiled ARM; synthetic CE messages, not full route or physical touch', 'cases':rows},indent=2))



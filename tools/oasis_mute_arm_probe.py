"""OASIS stock LibSound and LibDMB isolated ARM contracts, no device I/O."""
import argparse,hashlib,json,struct
from pathlib import Path
import pefile
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM,UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_SP
p=argparse.ArgumentParser();p.add_argument('--sound',type=Path,required=True);p.add_argument('--dmb',type=Path,required=True);a=p.parse_args()
def openlib(path,expected):
 raw=path.read_bytes();h=hashlib.sha256(raw).hexdigest();assert h==expected
 pe=pefile.PE(data=raw);image=pe.get_memory_mapped_image();c=Uc(UC_ARCH_ARM,UC_MODE_ARM);c.mem_map(0x100000,(len(image)+4095)&~4095);c.mem_write(0x100000,image);c.mem_map(0x20000000,0x10000);return pe,c,h
def get(c,addr):return struct.unpack('<I',c.mem_read(addr,4))[0]
def run(c,entry,*args):
 for i,n in enumerate(args):c.reg_write(UC_ARM_REG_R0+i,n)
 c.reg_write(UC_ARM_REG_SP,0x2000f000);c.reg_write(UC_ARM_REG_LR,0x2000e000);c.emu_start(entry,0x2000e000,count=500)
pe,c,h=openlib(a.sound,'fab98f28e1852ecd66930951f746075a663aa028c488fd3947ffc802200c9a79')
sends=[]
def sound_hook(cpu,pc,size,user):
 if pc==0x101a58:
  sp=cpu.reg_read(UC_ARM_REG_SP);sends.append({'class':hex(cpu.reg_read(UC_ARM_REG_R0)),'command':hex(cpu.reg_read(UC_ARM_REG_R1)),'length':cpu.reg_read(UC_ARM_REG_R2),'payload':bytes(cpu.mem_read(sp,1)).hex()});cpu.reg_write(UC_ARM_REG_PC,0x101a5c)
c.hook_add(UC_HOOK_CODE,sound_hook)
for entry,arg in [(0x101370,0),(0x101380,0),(0x1013a0,0),(0x101360,7)]:run(c,entry,arg)
assert sends==[{'class':'0xd0','command':'0xa2','length':1,'payload':f'{x:02x}'} for x in (1,0,255,7)]
obj=struct.unpack('<I',pe.get_data(0x11dc,4))[0];assert obj==0x104060
states=[]
for raw in (0,1,2,0x99,3):
 c.mem_write(obj+0x2c,struct.pack('<I',0x12345678));run(c,0x10163c,obj,raw);internal=get(c,obj+0x2c);run(c,0x1011d0);assert c.reg_read(UC_ARM_REG_R0)==internal
 states.append({'input':hex(raw),'getter':hex(internal)})
assert [x['getter'] for x in states]==['0xfffffffe','0xffffffff','0xfffffffe','0xfffffffd','0x12345678']
pe,c,dhash=openlib(a.dmb,'0751a3324f51ad9bea07f4eb0895e0bc75a992372065f403b0afca510370b148')
obj=struct.unpack('<I',pe.get_data(0x1268,4))[0];out=[]
def dmb_hook(cpu,pc,size,user):
 if pc==0x101cb4:
  ptr=cpu.reg_read(UC_ARM_REG_R2);out.append({'command':hex(cpu.reg_read(UC_ARM_REG_R0)),'length':cpu.reg_read(UC_ARM_REG_R1),'payload':bytes(cpu.mem_read(ptr,2)).hex()});cpu.reg_write(UC_ARM_REG_PC,0x101cb8)
c.hook_add(UC_HOOK_CODE,dmb_hook)
for mode,value in [(4,0),(4,1),(4,2),(3,1)]:
 c.mem_write(obj+4,struct.pack('<I',mode));prior=len(out);run(c,0x10125c,value);stored=get(c,obj+0x48)
 assert stored==value
 if mode==4:assert out[-1]=={'command':'0x13','length':2,'payload':f'01{int(value==1):02x}'}
 else:assert len(out)==prior
result={'scope':'isolated OEM ARM; communication callbacks intercepted before real I/O','libsound_sha256':h,'sound_commands_on_off_toggle_raw7':sends,'sound_status_byte_to_getter':states,'libdmb_sha256':dhash,'dmb_mode4_commands_0_1_2':out,'dmb_mode3_issued_command':False,'warning':'argument meanings and effect on guidance/phone/audio ownership require separate system evidence'}
print(json.dumps(result,indent=2))

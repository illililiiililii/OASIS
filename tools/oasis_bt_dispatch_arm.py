"""OASIS stock Bluetooth C9 dispatcher fragments; no guest or Bluetooth device."""
import argparse,hashlib,json,struct
from pathlib import Path
import pefile
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM,UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_R4,UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_SP
p=argparse.ArgumentParser();p.add_argument('--exe',type=Path,required=True);a=p.parse_args();raw=a.exe.read_bytes();h=hashlib.sha256(raw).hexdigest();assert h=='a6dbaf2ed67a989ca0d11040b5752fa4824056102f9efb01833df66ef9e56aa4'
pe=pefile.PE(data=raw);assert pe.OPTIONAL_HEADER.ImageBase==0x10000
image=pe.get_memory_mapped_image();cases=[]
for cls,cmd in [(0xc9,0x41),(0xc9,0xa0),(0xc9,0xa1),(0xc9,0x5e),(0xc9,0xfc),(0xc9,0xfd),(0xc9,0xfe),(0xe0,0x41),(0xd0,0x41),(0xd4,0x41),(0x99,0x41)]:
 c=Uc(UC_ARCH_ARM,UC_MODE_ARM);c.mem_map(0x10000,(len(image)+4095)&~4095);c.mem_write(0x10000,image);c.mem_map(0x20000000,0x10000)
 obj,sp=0x20000000,0x20008000;c.mem_write(sp,bytes((cls,1,cmd))+bytes(525));c.mem_write(sp+0x204,struct.pack('<I',0x12345678))
 for off in (0x24,0x28,0x2c,0x30,0x34,0x38):c.mem_write(obj+off,struct.pack('<I',0x20002000+off*4))
 c.reg_write(UC_ARM_REG_R4,obj);c.reg_write(UC_ARM_REG_SP,sp);seen=[]
 def hook(cpu,pc,size,user):
  if 0x20002000<=pc<0x20003000:
   off=(pc-0x20002000)//4;seen.append({'callback_offset':hex(off),'command':hex(cpu.reg_read(UC_ARM_REG_R0)),'packet_pointer_matches':cpu.reg_read(UC_ARM_REG_R1)==sp,'extra':hex(cpu.reg_read(UC_ARM_REG_R2))});cpu.reg_write(UC_ARM_REG_PC,cpu.reg_read(UC_ARM_REG_LR))
  elif pc==0x87168:cpu.emu_stop()
 c.hook_add(UC_HOOK_CODE,hook);c.emu_start(0x87048,0,count=100);assert c.reg_read(UC_ARM_REG_PC)==0x87168
 expected=({0x5e:0x2c,0xfc:0x34,0xfd:0x34,0xfe:0x34}.get(cmd,0x28) if cls==0xc9 else {0xe0:0x24,0xd0:0x30,0xd4:0x38}.get(cls))
 assert (not seen if expected is None else len(seen)==1 and seen[0]['callback_offset']==hex(expected) and seen[0]['command']==hex(cmd) and seen[0]['packet_pointer_matches'])
 cases.append({'class':hex(cls),'opcode':hex(cmd),'callback':seen})
constructed=[]
for entry,want in [(0x61358,bytes.fromhex('c9 01 41')),(0x61444,bytes.fromhex('c9 01 a0')),(0x61490,bytes.fromhex('c9 01 a1'))]:
 c=Uc(UC_ARCH_ARM,UC_MODE_ARM);c.mem_map(0x10000,(len(image)+4095)&~4095);c.mem_write(0x10000,image);c.mem_map(0x20000000,0x10000)
 obj=0x20000000;c.reg_write(UC_ARM_REG_R0,obj);c.reg_write(UC_ARM_REG_SP,0x2000f000);c.reg_write(UC_ARM_REG_LR,0x2000e000)
 def build_hook(cpu,pc,size,user):
  if pc==0x5a210:
   dest=cpu.reg_read(UC_ARM_REG_R0);length=cpu.reg_read(UC_ARM_REG_R2);assert length==0x208;cpu.mem_write(dest,bytes(length));cpu.reg_write(UC_ARM_REG_PC,cpu.reg_read(UC_ARM_REG_LR))
  elif pc==0x5a400:
   data=bytes(cpu.mem_read(cpu.reg_read(UC_ARM_REG_R0),4));cpu.reg_write(UC_ARM_REG_R0,data.index(0));cpu.reg_write(UC_ARM_REG_PC,cpu.reg_read(UC_ARM_REG_LR))
  elif pc==0x738e0:cpu.emu_stop()
 c.hook_add(UC_HOOK_CODE,build_hook);c.emu_start(entry,0,count=500);assert c.reg_read(UC_ARM_REG_PC)==0x738e0
 packet=bytes(c.mem_read(obj+0x18,3));assert packet==want
 constructed.append({'entry':hex(entry),'constructed_prefix':packet.hex(),'scope':'reached send routine, transport not run'})
print(json.dumps({'constructed':constructed,'sha256':h,'scope':'isolated stock ARM fragment and private callbacks; no real transport, no asserted opcode semantics','cases':cases},indent=2))

"""OASIS isolated stock LibSystem source validation/store. No device/guest I/O."""
import argparse,hashlib,json
from pathlib import Path
from struct import pack,unpack
import pefile
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM,UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R5,UC_ARM_REG_R8,UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_SP
p=argparse.ArgumentParser();p.add_argument('--lib',type=Path,required=True);a=p.parse_args()
raw=a.lib.read_bytes();h=hashlib.sha256(raw).hexdigest();assert h=='7821aa8c5d2f058004f46fbd3be3011e1322d0ec5fd25fe5d1bf0b61c7280e6b'
pe=pefile.PE(data=raw);assert pe.OPTIONAL_HEADER.ImageBase==0x100000
image=pe.get_memory_mapped_image();state=0x20000000;data=state+0x1000;sp=state+0xf000

def setup(source):
 c=Uc(UC_ARCH_ARM,UC_MODE_ARM);c.mem_map(0x100000,(len(image)+4095)&~4095);c.mem_write(0x100000,image);c.mem_map(state,0x10000);c.mem_write(data,bytes([source]));c.mem_write(state+8,pack('<I',0xffffffff));c.reg_write(UC_ARM_REG_R5,state);c.reg_write(UC_ARM_REG_R8,data);c.reg_write(UC_ARM_REG_SP,sp);return c
# Execute the stock constructor up through its first sentinel assignment.
c=setup(0);c.reg_write(UC_ARM_REG_R0,state);c.emu_start(0x101540,0x101560,count=20)
initial=unpack('<I',c.mem_read(state+8,4))[0];assert initial==0xffffffff
# Export reads the state object at its literal, not the Home bridge's own state.
for marker in (0xffffffff,0x81):
 c.mem_write(0x108134,pack('<I',marker));c.reg_write(UC_ARM_REG_LR,0x1011d8);c.emu_start(0x1011c8,0x1011d8,count=10);assert c.reg_read(UC_ARM_REG_R0)==marker
# Execute stock system dispatcher until its 0x14 handler call.
dispatch=[]
for message in (bytes.fromhex('e0 05 14 00 00 00 00'),bytes.fromhex('e0 02 14 81')):
 c=setup(0);c.mem_write(data,message);c.reg_write(UC_ARM_REG_R0,state);c.reg_write(UC_ARM_REG_R0+1,data)
 def stop_dispatch(cpu,pc,size,u):
  if pc==0x10323c:cpu.emu_stop()
 c.hook_add(UC_HOOK_CODE,stop_dispatch);c.emu_start(0x103458,0,count=100)
 assert c.reg_read(UC_ARM_REG_PC)==0x10323c
 n=c.reg_read(UC_ARM_REG_R0+1);ptr=c.reg_read(UC_ARM_REG_R0+2);first=bytes(c.mem_read(ptr,1))[0]
 assert n==message[1] and first==message[3]
 dispatch.append({'message':message.hex(),'handler':'0x10323c','length':n,'first_source':hex(first)})
rows=[]
for value in (0,0x41,0x42,0x70,0x71,0x81,0xb8,0xc9,0xca,0xff):
 c=setup(value)
 def stop(cpu,pc,size,u):
  if pc in (0x1032a0,0x103430): cpu.emu_stop()
 c.hook_add(UC_HOOK_CODE,stop);c.emu_start(0x103284,0,count=100)
 pc=c.reg_read(UC_ARM_REG_PC);assert pc in (0x1032a0,0x103430)
 rows.append({'input':hex(value),'entry':'valid_dispatch' if pc==0x1032a0 else 'skip'})
assert [(x['input'],x['entry']) for x in rows if x['entry']=='valid_dispatch']==[(hex(v),'valid_dispatch') for v in (0x42,0x71,0x81,0xb8,0xc9)]
stores=[]
for result in (0,1,0xffffffff):
 c=setup(0x81)
 def hooks(cpu,pc,size,u):
  if pc==0x103188:cpu.reg_write(UC_ARM_REG_R0,result);cpu.reg_write(UC_ARM_REG_PC,cpu.reg_read(UC_ARM_REG_LR))
  elif pc==0x1033cc:cpu.reg_write(UC_ARM_REG_PC,0x1033d4)
  elif pc in (0x103430,0x1033e0):cpu.emu_stop()
 c.hook_add(UC_HOOK_CODE,hooks);c.emu_start(0x1033a0,0,count=100)
 pc=c.reg_read(UC_ARM_REG_PC);value=unpack('<I',c.mem_read(state+8,4))[0]
 assert value==(0x81 if result==1 else 0xffffffff),(result,hex(pc),hex(value))
 stores.append({'stub_mode_start_result':hex(result),'stored_source':hex(value),'stop_pc':hex(pc)})
print(json.dumps({'sha256':h,'scope':'isolated ARM fragments; mode-start callback is a synthetic return, no guest or device','constructor_source':hex(initial),'getter_literal_object':'0x10812c','dispatcher':dispatch,'guard':rows,'changed_source_store':stores},indent=2))

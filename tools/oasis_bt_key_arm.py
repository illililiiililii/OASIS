"""Capture stock btHAbigP switch 4/5 output in isolated ARM; no device I/O."""
import argparse,hashlib,json,struct
from pathlib import Path
import pefile
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM,UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R4,UC_ARM_REG_R5,UC_ARM_REG_R10,UC_ARM_REG_R11,UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_SP
p=argparse.ArgumentParser();p.add_argument('--exe',type=Path,required=True);a=p.parse_args();raw=a.exe.read_bytes();h=hashlib.sha256(raw).hexdigest();assert h=='a6dbaf2ed67a989ca0d11040b5752fa4824056102f9efb01833df66ef9e56aa4'
im=pefile.PE(data=raw).get_memory_mapped_image();rows=[]
for action in (4,5):
 c=Uc(UC_ARCH_ARM,UC_MODE_ARM);c.mem_map(0x10000,(len(im)+4095)&~4095);c.mem_write(0x10000,im);c.mem_map(0x20000000,0x10000)
 obj,sp=0x20000000,0x2000e000;c.mem_write(obj+0x2bac,struct.pack('<I',0x20005000));c.mem_write(0x20005000,struct.pack('<I',0x12345678))
 for reg,value in ((UC_ARM_REG_R4,action),(UC_ARM_REG_R5,obj),(UC_ARM_REG_R10,1),(UC_ARM_REG_R11,0),(UC_ARM_REG_SP,sp)):c.reg_write(reg,value)
 trace=[]
 def hook(cpu,pc,size,user):
  if pc==0x7d7e8:
   s=cpu.reg_read(UC_ARM_REG_SP);x,y=struct.unpack('<II',cpu.mem_read(s,8));trace.append({'selector':hex(cpu.reg_read(UC_ARM_REG_R0+2)),'argc':cpu.reg_read(UC_ARM_REG_R0+3),'word0':x,'word1':y})
   if len(trace)==2:cpu.emu_stop()
   else:cpu.reg_write(UC_ARM_REG_PC,cpu.reg_read(UC_ARM_REG_LR))
 c.hook_add(UC_HOOK_CODE,hook);c.emu_start(0x67238,0,count=500);assert len(trace)==2
 assert [t['word0'] for t in trace]==[8 if action==4 else 4]*2 and [t['word1'] for t in trace]==[1,0] and all(t['selector']=='0x34' and t['argc']==2 for t in trace)
 rows.append({'internal_action':action,'calls':trace})
print(json.dumps({'sha256':h,'scope':'stock ARM switch slice with synthetic object; calls intercepted, direction semantics not established','cases':rows},indent=2))

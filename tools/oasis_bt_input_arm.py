"""Run stock btHAbigP input branches in isolated ARM, with calls intercepted."""
import argparse, hashlib, json, struct
from pathlib import Path
import pefile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import *
p = argparse.ArgumentParser(); p.add_argument('--exe', type=Path, required=True); args = p.parse_args()
raw = args.exe.read_bytes(); digest = hashlib.sha256(raw).hexdigest()
assert digest == 'a6dbaf2ed67a989ca0d11040b5752fa4824056102f9efb01833df66ef9e56aa4'
im = pefile.PE(data=raw).get_memory_mapped_image()
def run(entry, value, guard=1):
    c = Uc(UC_ARCH_ARM, UC_MODE_ARM); c.mem_map(0x10000, (len(im)+4095)&~4095); c.mem_write(0x10000, im); c.mem_map(0x20000000, 0x10000)
    obj, base, packet = 0x20000000, 0x20001000, 0x20008000
    for offset in (0x834, 0x10): c.mem_write(obj+offset, struct.pack('<I', base))
    c.mem_write(base+0x2bc4, struct.pack('<I', 0x20006000)); c.mem_write(packet+3, bytes([value]))
    for reg, val in ((UC_ARM_REG_R0,obj),(UC_ARM_REG_R1,value),(UC_ARM_REG_R2,packet),(UC_ARM_REG_SP,0x2000e000),(UC_ARM_REG_LR,0x2000d000)): c.reg_write(reg,val)
    calls=[]
    def hook(cpu, pc, size, data):
        if pc == 0x73e24:
            cpu.reg_write(UC_ARM_REG_R0, guard); cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
        elif pc == 0x67124:
            calls.append({'action':cpu.reg_read(UC_ARM_REG_R2),'arg3':cpu.reg_read(UC_ARM_REG_R3)}); cpu.emu_stop()
        elif pc in (0x2000d000,0x74414): cpu.emu_stop()
    c.hook_add(UC_HOOK_CODE,hook); c.emu_start(entry,0,count=200)
    return {'entry':hex(entry),'input':value,'guard_result':guard if entry==0x31b78 else None,'calls':calls}
cases=[run(0x31b78,1),run(0x31b78,2),run(0x31b78,0),run(0x31b78,1,0),run(0x743e0,0),run(0x743e0,1),run(0x743e0,2)]
assert [x['calls'][0]['action'] if x['calls'] else None for x in cases] == [5,4,None,None,5,4,None]
print(json.dumps({'sha256':digest,'scope':'isolated ARM branches, synthetic state and intercepted calls; input and PKEV direction meanings unproven','cases':cases},indent=2))

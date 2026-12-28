"""Distinguish the .061 camera wake, lock, W1C and InterruptDone. Offline only."""
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0
from check89_stall import Stall,live,json,sys
from gd13my_arm import instruction
from check89_live import ROM,lab
from phase1_rom import inspect_rom,module_details
from hashlib import sha256
import struct
from pathlib import Path
BASE=0xc0880000
rom,reader=inspect_rom(ROM.read_bytes(),include_reader=True)
entry,=(x for x in rom['contents'] if x['name'].lower()=='camera.dll')
s=module_details(entry,reader)['sections'][0]
code=reader(int(s['stored_va'],16),s['stored_bytes'])[0]
assert sha256(code).hexdigest()=='853b2cb10ed5d01befbdccb6908220fa5a026dbd16e81b66a8fd423cfd20a016'
modules=json.loads((lab.WORK/'stock-accel/symbols.json').read_bytes())['modules']
exports={Path(n).name.lower():v['exports'] for n,v in modules.items() if n.lower().endswith(('coredll.dll','ceddk.dll'))}
iat=modules['NK/module/camera.dll']['imports']
def target(pc):
 ptr=struct.unpack_from('<I',code,pc-0x1000+12)[0]
 dll,num=iat[str(ptr-BASE)]
 return exports[dll.lower()][str(num)][1]


SITES=(0x20a8,0x20ac,0x20dc,0x20e0,0x20ec,0x20f0,0x20f4,0x20fc,0x2100)


def verify():
    for caller,offset,api in ((0x20a8,0x49ec,'WaitForSingleObject'),(0x20dc,0x4a3c,'EnterCriticalSection'),
                              (0x20ec,0x4a2c,'LeaveCriticalSection'),(0x20fc,0x4a1c,'InterruptDone')):
        word=struct.unpack_from('<I',code,caller-4096)[0]
        assert word>>24==0xeb and caller+8+4*(word&0xffffff)==offset and target(offset)==api
    assert struct.unpack_from('<I',code,0x10f4)[0]==0xe5835010


class Ist(Stall):
    def bind(self,trace):
        super().bind(trace)
        self.interval89=[]
        def seen(cpu,pc,size,word):
            if not hasattr(self,'stall89') or size!=4 or instruction(cpu,pc)!=word:
                return
            if len(self.interval89)>16000:raise ValueError('long camera IST')
            camera=self.rear_camera
            self.interval89.append([self.clock_ticks(),pc-BASE,camera.frames,camera.completed_irqs,
                 self.irq_counts[24],cpu.reg_read(UC_ARM_REG_R0) if pc==BASE+0x20ac else None])
        for pc in SITES:
            self.cpu.hook_add(UC_HOOK_CODE,seen,struct.unpack_from('<I',code,pc-4096)[0],begin=BASE+pc,end=BASE+pc)

    def capture(self,op):
        super().capture(op)
        if op=='end':
            with (self.output.parent/'ist89.json').open('x') as f:json.dump(self.interval89,f)
            print('IST edges',len(self.interval89),flush=True)


if __name__=='__main__':
    verify()
    if not __debug__ or len(sys.argv)!=2 or not sys.argv[1].startswith('compare89ist') or not sys.argv[1].isalnum():
        raise ValueError('new isolated tag')
    live.Origin89=Ist
    live.run('visit','early89','20','trace',sys.argv[1])

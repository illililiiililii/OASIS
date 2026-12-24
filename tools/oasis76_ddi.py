"""PC-only observation of .061 DDI surface lifetimes. Never touch real MMIO."""
import json

from gd13my_arm import translate, word
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0

# Addresses in the pinned .061 XIP, after the PA store, before heap free,
# after the camera reads BA0 and after it constructs the four descriptors.
ALLOC = (0xc08ef654, 0xc08ef750)
RELEASE = 0xc08f0f28
CAM = 0xc088299c
TABLE = 0xc0884890


def attach(run, folder):
    path = folder / "ddi76.jsonl"
    with path.open("x"):
        pass
    left = 512

    def note(cpu, pc, size, unused):
        nonlocal left
        if not left:
            return
        left -= 1

        def get(addr):
            t = translate(cpu, addr)
            if not t or t.physical is None or not run.contains_ram(t.physical, 4):
                raise ValueError("invalid guest RAM")
            return word(cpu, t.physical)

        def reg(i):
            return cpu.reg_read(UC_ARM_REG_R0+i)

        row = dict(pc=hex(pc), tick=run.clock_ticks())
        try:
            if pc in ALLOC:
                obj = reg(4)
                node = get(obj+40)
                row.update(op='alloc', node=node, pa=get(obj+44),
                           shape=[get(obj+i) for i in (4,8,16,20,48,52)])
            elif pc == RELEASE:
                node = reg(0)
                row.update(op='release', node=node)
            else:
                obj = 0xc0885110
                row.update(op='ba0' if pc == CAM else 'slots', pa=get(obj+164),
                           height=get(obj+148), pitch=get(obj+112))
                if pc == TABLE:
                    row['slots'] = [get(obj+196+i*12) for i in range(4)]
            if pc in (*ALLOC, RELEASE):
                row.update(offset=get(node+8), length=get(node+12), used=get(node+16))
        except ValueError:
            row['invalid'] = True
        with path.open('a') as f:
            print(json.dumps(row), file=f)

    for pc in (*ALLOC, RELEASE, CAM, TABLE):
        run.cpu.hook_add(UC_HOOK_CODE, note, begin=pc, end=pc)

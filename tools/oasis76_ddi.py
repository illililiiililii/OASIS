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


def attach(run, folder, *, observe_status=False):
    path = folder / "ddi76.jsonl"
    with path.open("x"):
        pass
    left = 8192

    def store(row):
        nonlocal left
        if left <= 0:
            return
        left -= 1
        with path.open('a') as f:
            print(json.dumps(row if left else dict(op='truncated', tick=row['tick'])), file=f)

    isp = run.rear_camera

    def bus(edge):
        status=({'status':isp.read(isp.IRQ_STATUS,4),
                 'enable':isp.read(isp.IRQ_ENABLE,4)} if observe_status else {})
        store(dict(op=edge, tick=run.clock_ticks(), pa=isp.read(isp.ADDRESS,4),
                   on=bool(isp.read(isp.PCR,4)&isp.CAPTURE_ON), frames=isp.frames,
                   irq=isp.completed_irqs, dma=isp.last_dma if edge=='store' else None,**status))

    isp.bus_observer = bus

    def note(cpu, pc, size, unused):
        nonlocal left
        if not left:
            return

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
                row.update(offset=get(node+8), length=get(node+12), used=get(node+16), pad=get(node+20))
        except ValueError:
            row['invalid'] = True
        store(row)

    for pc in (*ALLOC, RELEASE, CAM, TABLE):
        run.cpu.hook_add(UC_HOOK_CODE, note, begin=pc, end=pc)

"""Exercise the PC MUSB comparison switch without USB device access."""
from gd13my_musb import HostMusb, DMA_INTR
from gd13my_mmio import OmapIntc
from random import Random
from statistics import median
from time import perf_counter_ns
from types import SimpleNamespace
import json


def check():
    bus=HostMusb(None)
    chip=OmapIntc({92:bus,93:SimpleNamespace(irq_pending=bus.dma_irq_pending)})
    chip.write(0xc8,4,3<<28)
    assert chip.routes_irq(92) and chip.routes_irq(93)
    def replay():
        state=bytes(bus.data)
        bus.packed_irq89=False
        demand=(bus.irq_pending(),chip.pending(),chip.read(0xd8,4))
        bus.packed_irq89=True
        assert demand==(bus.irq_pending(),chip.pending(),chip.read(0xd8,4))
        assert bytes(bus.data)==state
    rng=Random(89)
    for n in range(40000):
        bus.data[2:12]=rng.randbytes(10)
        bus.data[DMA_INTR]=n&1
        replay()
    for status,enabled,width in [(2,6,16),(4,8,16),(10,11,8)]:
        for i in range(width):
            bus.data[2:12]=bytes(10)
            bus.data[status+i//8]=1<<(i%8)
            replay()
            assert not bus.irq_pending()
            bus.data[enabled+i//8]=1<<(i%8)
            replay()
            assert bus.irq_pending()
    bus.data[2:12]=bytes(10)
    bus.data[DMA_INTR]=1
    assert chip.pending()==[93]
    def bench(flags):
        bus.data[2:12]=flags
        results=[[],[]]
        for i in range(10):
            for enabled in (i&1,1-(i&1)):
                bus.packed_irq89=bool(enabled)
                start=perf_counter_ns()
                found=sum(bus.irq_pending() for _ in range(25000))
                elapsed=perf_counter_ns()-start
                assert found==(25000 if any(flags) else 0)
                results[enabled].append(elapsed/25000)
        return [round(median(samples),1) for samples in results]
    return dict(differential=40080,ns_inactive=bench(bytes(10)),ns_active=bench(bytes([255])*10))


if __name__=='__main__':
    if not __debug__:raise RuntimeError('checks required')
    print(json.dumps(check(),indent=2))

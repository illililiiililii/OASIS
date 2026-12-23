"""Read-only .061 camera acquisition chronology. Never changes the rear verdict."""
from oasis68_planes import overlay_geometry73


def state(isp):
    return dict(lock=isp.decoder.locked, clock=bool(isp.read(isp.CTRL, 4) & isp.CCDC_CLOCK),
                write=bool(isp.read(isp.SYN_MODE, 4) & isp.CAPTURE_WRITE),
                on=bool(isp.read(isp.PCR, 4) & isp.CAPTURE_ON),
                address=isp.read(isp.ADDRESS, 4), pitch=isp.read(isp.STRIDE, 4) & 65535,
                active=isp.started is not None, frames=isp.frames,
                rejected=isp.rejected, irq=isp.completed_irqs)


def observe(run, edge=None):
    tick = run.clock_ticks()
    if not edge and tick < getattr(run, "next74", 0):
        return
    run.next74 = tick + 256
    if edge == "request":
        run.samples74 = 0
    snapshot = state(run.rear_camera), overlay_geometry73(run.display, run.contains_ram)
    if not edge and (snapshot == getattr(run, "last74", None) or run.samples74 >= 128):
        return
    run.samples74 += 1
    run.last74 = snapshot
    run.record("capture74", edge=edge, isp=snapshot[0], planes=snapshot[1],
               irq37=run.irq_counts.get(37, 0), epoch=run.starts)

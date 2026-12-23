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
    if hasattr(run, "pending74"):
        pa, base, irq = run.pending74
        if snapshot[0]["frames"] > base and snapshot[0]["address"] != pa:
            run.stop_trial("camera address mismatch")
            return
        if acquired(run.pending74, *snapshot):
            del run.pending74
            edge = edge or "acquired"
    if not edge and (snapshot == getattr(run, "last74", None) or run.samples74 >= 128):
        return
    run.samples74 += 1
    run.last74 = snapshot
    run.record("capture74", edge=edge, isp=snapshot[0], planes=snapshot[1],
               irq37=run.irq_counts.get(37, 0), epoch=run.starts)


def setup_plane(planes):
    """Only the full .061 acquisition surface, before its active-area crop."""
    if len(planes) != 1:
        return None
    v = planes[0]
    pa = v["pa"]
    if (v["vid"] == 2 and pa and not pa % 32 and v["dest"] == [0, 0, 800, 480]
            and v["stride"] == 1440 and v["source"] == [720, 480]
            and v["span"] == 691200):
        return pa


def acquired(pending, isp, planes):
    pa, frames, irq = pending
    return (isp["frames"] > frames and isp["irq"] > irq and isp["address"] == pa
            and isp["pitch"] == 1440 and isp["active"] and isp["lock"]
            and isp["on"] and isp["write"] and isp["clock"]
            and planes == [dict(vid=2, pa=pa, dest=[0, 0, 800, 480],
                                source=[700, 476], stride=1440, span=685400)])


def pre_capture(run, lcd):
    if (not getattr(run, "manual_rear72", False) or not run.notarget61
            or run.phase57 != "rear" or lcd["overlays"] != 1 or "vid" in lcd):
        return False
    cam = state(run.rear_camera)
    if (cam["frames"] != run.first_cam57 or cam["active"] or cam["on"]
            or cam["clock"] or cam["write"] or not cam["lock"]):
        return False
    pa = setup_plane(overlay_geometry73(run.display, run.contains_ram))
    witness = (pa, cam["frames"], cam["irq"])
    if not pa or getattr(run, "pending74", witness) != witness:
        return False
    run.pending74 = witness
    observe(run, "preroll")
    return True

"""Read-only .061 acquisition evidence. A setup surface is never a camera frame."""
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
    if edge == "request":
        run.initial74 = snapshot[0]
        run.raw74 = None
    if setup_plane(snapshot[1]) and snapshot[0]["frames"] == run.initial74["frames"]:
        run.raw74 = setup_plane(snapshot[1])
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
    return isp["frames"] > frames and isp["irq"] > irq and capturing(pa, isp, planes)


def capturing(pa, isp, planes):
    return (isp["address"] == pa
            and isp["pitch"] == 1440 and isp["active"] and isp["lock"]
            and isp["on"] and isp["write"] and isp["clock"]
            and planes == [dict(vid=2, pa=pa, dest=[0, 0, 800, 480],
                                source=[700, 476], stride=1440, span=685400)])


def setup_witness(initial, raw, cam, planes):
    if not initial or not cam["lock"] or cam["rejected"] != initial["rejected"]:
        return None
    frames, irq = initial["frames"], initial["irq"]
    if cam["irq"] != irq:
        return None
    if cam["frames"] == frames and not (cam["active"] or cam["on"]):
        pa = setup_plane(planes)
        cold = not (cam["clock"] or cam["write"])
        # Second reversal in gain74h: PCR disabled, previous IRQ retired,
        # clock and write configuration retained on exactly the same buffer.
        warm = (frames > 0 and frames == irq and not (initial["active"] or initial["on"])
                and initial["clock"] and initial["write"] and cam["clock"] and cam["write"]
                and initial["address"] == cam["address"] == pa
                and initial["pitch"] == cam["pitch"] == 1440)
        if pa and (cold or warm):
            return pa, frames, irq
    # The first written field may still be behind the opaque primary.
    # Require the preceding full-size acquisition plane at this same address.
    if raw and cam["frames"] == frames + 1 and capturing(raw, cam, planes):
        return raw, frames, irq
    return None


def pre_capture(run, lcd):
    if (not getattr(run, "manual_rear72", False) or not run.notarget61
            or run.phase57 != "rear" or lcd["overlays"] != 1 or "vid" in lcd):
        return False
    cam = state(run.rear_camera)
    witness = setup_witness(run.initial74, run.raw74, cam,
                            overlay_geometry73(run.display, run.contains_ram))
    if not witness or getattr(run, "pending74", witness) != witness:
        return False
    run.pending74 = witness
    observe(run, "preroll")
    return True

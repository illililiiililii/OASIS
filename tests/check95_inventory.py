"""PC timing only. Read the OS device list without opening or claiming any USB interface."""
from contextlib import ExitStack
import json
from statistics import median
from time import monotonic,sleep,process_time
from unittest.mock import patch

from gd13my_usb_pc import libusb_path
from i30_receiver.usb_pc import PyUsb
from test_inventory95 import configured,Inventory
from test_engine92 import engine,BASE,UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_PC


def measure():
    if not __debug__:
        raise ValueError('checks required')
    backend=PyUsb(libusb_path())
    def active():
        candidates=[r for r in backend.inventory if r.port=='1-1']
        if (len(candidates)!=1 or candidates[0].mass_storage or
                (candidates[0].vendor,candidates[0].product)!=(0x18d1,0x2d01)):
            raise ValueError('passive comparison unavailable')
        return candidates[0]
    # The controller, cable and link are all test doubles. No raw USB I/O.
    def forbidden(*a,**kw):
        raise AssertionError('OS inventory only')
    with ExitStack() as stack:
        for op in ('open_accessory','active_configuration','get_device','control','dispose'):
            stack.enter_context(patch.object(backend,op,forbidden))
        backend.devices()
        device=active()
        p=configured(backend)
        p.device=device
        w=Inventory(p)
        stack.callback(w.close)
        u=engine()
        loops=600000
        def work():
            u.reg_write(UC_ARM_REG_R0,loops)
            u.reg_write(UC_ARM_REG_R1,0)
            u.emu_start(BASE,BASE+12)
            assert (u.reg_read(UC_ARM_REG_PC),u.reg_read(UC_ARM_REG_R0),u.reg_read(UC_ARM_REG_R1))==(BASE+12,0,loops)
        work()
        rows=[]
        for kind in 'ABBAABBA'*4:
            p.inventory_worker=w if kind=='B' else None
            # Each independent press of poll is exactly one due observation.
            try:
                p.next_poll=0
                t=monotonic()
                cpu=process_time()
                assert not p.poll() and w.pending==(kind=='B')
                first=monotonic()
                jobs=0
                while monotonic()-t<.160 or w.pending:
                    work()
                    jobs+=1
                    if w.pending and (w.ready() or monotonic()>=p.next_poll):
                        assert not p.poll() and not w.pending
                    assert monotonic()-t<1
                end=monotonic()
                assert p.device==active()==device and p.controller.connected
                rows.append(dict(mode=kind,jobs=jobs,ms=round((end-t)*1000,3),
                                 poll_ms=round((first-t)*1000,3),cpu_ms=round((process_time()-cpu)*1000,3)))
                sleep(max(0,.25-(monotonic()-t)))
            finally:
                p.inventory_worker=w
    def stats(kind):
        selected=[r for r in rows if r['mode']==kind]
        total=sum(r['ms'] for r in selected)
        jobs=sum(r['jobs'] for r in selected)
        return dict(samples=len(selected),poll_ms=median(r['poll_ms'] for r in selected),
                    jobs=jobs,jobs_per_s=round(1000*jobs/total,3),
                    cpu_ms=sum(r['cpu_ms'] for r in selected))
    return dict(units='three ARM instructions per iteration',iterations_per_job=loops,
                synchronous=stats('A'),background=stats('B'),rows=rows)


if __name__=='__main__':
    print(json.dumps(measure(),indent=2,allow_nan=False))

"""Stock .061 virtual baseline. No OASIS, phone, USB, dial or pairing."""
from hashlib import sha256
import os
from queue import SimpleQueue
import sys
from threading import Event
from time import monotonic

import verify_gd13my_virtual_phone as v
from oasis32_view import ROM,lab
from gd13my_display import scanout_png


class Panel(v.WindowedRun):
    phase=0
    due=None

    def flush_serial(self):
        self.uart.drain_diagnostics()

    def publish_frame(self):
        super().publish_frame()
        t=self.clock_ticks()
        if self.due is None:
            pt=v.navigation_consent_point(self.display,self.uart.output)
            if pt is None:return
            for _ in range(10):self.pointer.put((*pt,True))
            self.pointer.put((*pt,False))
            self.due=max(t+32768*40,17_000_000)
            print('consent',t,flush=True)
        if t<self.due or self.closing.is_set():return
        op=['phone','radio','phone','media','end'][self.phase]
        _,frame=self.display.capture_rgb(self.cpu.mem_read,self.contains_ram)
        frame=frame[-1152000:]
        (self.root/f'before-{self.phase}-{op}.png').write_bytes(scanout_png(800,480,b'P6\n800 480\n255\n'+frame))
        print('before',op,t,round(monotonic()-self.began,2),sha256(frame).hexdigest(),
              self.bluetooth.status(),len(self.uart.output),flush=True)
        (self.root/'uart').write_bytes(bytes(self.uart.output))
        if op=='end':
            self.closing.set()
            return
        for press in (True,False):
            self.micom.panel_source(op,press)
        self.phase+=1
        self.due=t+32768*14


def main(root):
    if not __debug__ or lab.disk_usage(lab.WORK).free<10*1024**3:raise ValueError()
    root.mkdir()
    assert lab.file_hash(lab.STOCK)=='a975ae598b23b0d9071b303fe5c323e4fc13816d4a08597c63badb1cfc1aa197'
    assert lab.file_hash(ROM)=='272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e'
    assert lab.file_hash(lab.CLOCK)=='de47267a41d852c35871f4c6b45e0b4e4789f7e4c1915a2f584126e0540656e5'
    os.environ['GD13MY_CLOCK_DLL']=str(lab.CLOCK)
    v.kernel.VIRTUAL_CPU_UNITS_PER_SECOND=4500000
    v.verify_stock(v.NAVIGATION,lab.NAV.read_bytes())
    with lab.MEDIA.open('rb') as m,lab.STOCK.open('rb') as a:
        image=v.AppPartitionOverlay(m,a)
        first=lab.DISK_START_LBA
        card=v.ReadOnlyHsMmc(image,first_lba=first,writable_lbas=(first,first+lab.MEDIA.stat().st_size//512))
        s=Panel(ROM.read_bytes(),card,v.IgnoreViewerMessages(),SimpleQueue(),Event(),Event(),
                root/'live',auto_calibrate=True,display_mode=2,virtual_camera=True,
                virtual_radio=True,virtual_bluetooth=True,virtual_dmb=True,dmb_connected=False,
                assist_navi_start=True,assist_touch_calibration=True)
        s.root=root
        s.began=monotonic()
        s.stock_renderer=v.GuestGL(s,lab.NAV)
        try:
            print(s.run_window(600)['stop'])
        finally:
            s.stock_renderer.close()
            (root/'uart').write_bytes(bytes(s.uart.output))
        assert s.phase==4


if __name__=='__main__':
    if len(sys.argv)!=2 or not sys.argv[1].isalnum():raise ValueError()
    main(lab.WORK/'astra43'/sys.argv[1])

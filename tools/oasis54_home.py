"""Observe the real .061 CE LCD. Local copy-on-write, no identity, phone or OEM writer."""
import os
import sys
from time import monotonic
from queue import SimpleQueue
from threading import Event
from pathlib import Path
from hashlib import sha256
from PIL import Image
from oasis47_phone import lab, v, ROM, PINS, installed, Partition, seed, PyFatBytesIOFS


class Home(v.WindowedRun):
    consent = last = 0
    summary_period = .35
    stages = None
    ready = 0
    request = None

    def flush_serial(self):
        self.uart.drain_diagnostics()

    def save(self, name):
        _, pixels = self.display.capture_rgb(self.cpu.mem_read,self.contains_ram)
        if pixels and len(pixels)>=1152000:
            tmp=self.output.parent/'writing.png'
            image=Image.frombytes('RGB',(800,480),bytes(pixels[-1152000:]))
            if name=='lcd' and getattr(self,'camera64',None):
                from av9_lcd import camera_number
                number=camera_number(image)
                if self.reverse64 and number is not None:
                    self.camera64[-1].add(number)
                self.return64=not self.reverse64 and number is None and bool(image.getbbox())
            if name=='lcd' and getattr(self,'preview89',None):
                self.preview89.save(pixels,image,tmp)
            else:
                image.save(tmp)
            if getattr(self,'strict_publication89',False):
                from oasis89_preview import publish
                self.replace_retries89+=publish(tmp,self.output.parent/(name+'.png'))
                return
            try:
                tmp.replace(self.output.parent/(name+'.png'))
            except PermissionError:  # A viewer can hold the previous complete frame.
                pass

    def tap(self, x, y):
        for _ in range(12):
            self.pointer.put((x,y,True))
        self.pointer.put((x,y,False))

    def publish_frame(self):
        super().publish_frame()
        if getattr(self,"early",None): self.early.observe(self)
        now = monotonic()
        u = self.uart.output
        if not self.consent:
            point = v.navigation_consent_point(self.display,u)
            if point and (not getattr(self,'early',None) or self.early.accept_consent(self)):
                print('consent',self.clock_ticks(),flush=True)
                self.tap(*point)
                self.consent=now
        if now < self.last+self.summary_period:
            return
        self.last=now
        preview=getattr(self,'preview89',None)
        if preview:
            counters,marks,samples=preview.observe(u)
            stages=(self.navigation_ready,*counters)
        else:
            stages=(self.navigation_ready,u.count(b'I30_HOME enter'),u.count(b'I30_HOME leave'),
                    u.count(b'I30_HOME stock display preemption'),u.count(b'I30_HOME release failed'),
                    u.count(b'FAULT:'))
        if self.navigation_ready and now>=getattr(self,'sample_at',0):
            self.sample_at=now+3
            if getattr(self,'watch58',False):
                print('source58',self.clock_ticks(),len(self.micom.uart.input),
                      self.micom.sequence,self.rear_camera.frames,flush=True)
            print('ram', self.clock_ticks(), stages[1:4], v.sample_free_pages(self).get('guest_available_bytes'),flush=True)
            if self.gnss is not None:
                print('map63', self.gnss.transmitted, self.vehicle_sensors.report(), flush=True)
        if hasattr(self,'medium'):
            snapshot=(self.medium.configuration,len(self.medium.overlay),self.medium.commands['2a'])
            if getattr(self,'usb_state',None)!=snapshot:
                print('storage',snapshot,flush=True)
                self.usb_state=snapshot
        import re
        if sys.argv[1:2] in (['--map63'],['--backup63'],['--backup64']) and len(u)>getattr(self,'checked63',0):
            # Only report faults, never dump serial payloads or names from the phone.
            for line in u[getattr(self,'checked63',0):].splitlines():
                match=re.search(rb'O63 (shot|owner|display|geometry|created|refused|exposed|occluded|hidden|revoked|vacant|foreign|render|child)',line)
                if match:
                    print('entry63',self.clock_ticks(),match[1].decode(),flush=True)
                if b'Exception' in line and b'GDDNAVI' in line.upper():
                    print('diag63',self.clock_ticks(),line[:180],flush=True)
            self.checked63=len(u)
        if sys.argv[1:2] in (['--backup63'],['--backup64']):
            # Disambiguate a running CE clock, actual camera frames and the
            # stock display-manager response. Do not gate or emulate inputs.
            view=(self.rear_camera.started is not None,self.rear_camera.frames,
                  u.count(b'ShowRearView==> ON'),u.count(b'ShowRearView==> OFF'),
                  u.count(b'WM_COPYDATA'),u.count(b'Exception'))
            if getattr(self,'view64',None)!=view:
                self.view64=view
                print('view64',self.clock_ticks(),view,flush=True)
        if not preview:
            marks=tuple(u.count(b'O55 '+key) for key in (b'down',b'up',b'request',b'opened',b'cancelled',b'no owner',b'priority'))
        if any(marks) and getattr(self,'marks',None)!=marks:
            print('settings events',marks,flush=True)
            self.marks=marks
        if not preview:
            samples=re.findall(rb'O54 D[0-9]{4} B[0-9]{4}',u)
        if samples and len(samples)!=getattr(self,'draws',0):
            self.draws=len(samples)
            print('draw',self.draws,samples[-1].decode(),flush=True)
        if self.stages!=stages:
            self.stages=stages
            print('stage',self.clock_ticks(),stages,flush=True)
        if self.navigation_ready and not self.ready:
            self.ready=now
        self.operator_input()
        if self.ready or self.consent:
            self.save('lcd')

    def service_idle_touch(self,timeout):
        # A frame publisher cannot ingest PC input while the guest sleeps.
        # Reuse the normal touch/IRQ paths, never synthesize a wakeup.
        self.operator_input()
        if self.irq_controller.pending():
            return
        return super().service_idle_touch(timeout)

    def operator_input(self):
        cmd=self.output.parent/'input'
        args=None
        if cmd.exists():
            args=cmd.read_text(encoding='ascii').split()
            cmd.unlink()
            if not args:
                return
            if args==['replay58']:
                from oasis58_source import SourceTrial
                self.replay58=SourceTrial
                return
        elif getattr(self,'replay58',None) and self.navigation_ready:
            if isinstance(self.replay58,type):
                self.replay58=self.replay58(self.clock_ticks())
            args=self.replay58.step(self)
        if args:
            print('op',args,self.clock_ticks(),flush=True)
            if args==['end']:
                self.closing.set()
            elif not self.navigation_ready and args not in (['rear'],['clear']):
                print('ignored before navigation_ready',flush=True)
            elif args[0]=='fix63' and self.gnss is not None and len(args)==5:
                from gd13my_gnss import GnssFix
                fix=GnssFix(*map(float,args[1:]))
                self.gnss.update(self.gps_uart, True, fix)
            elif args==['nofix63'] and self.gnss is not None:
                from gd13my_gnss import GnssFix
                self.gnss.update(self.gps_uart, False, GnssFix())
            elif args==['menu']:
                self.menu_button.set()
            elif args==['clock']:
                self.micom.panel_clock()
            elif args in (['radio'],['dmb'],['probe-ipod58']):
                # A5 selects iPod, not a generic USB/media key. Negative control only.
                self.watch58=True
                for down in (True,False):
                    self.micom.panel_source('media' if args[0]=='probe-ipod58' else args[0],down)
            elif args==['nav']:
                self.micom.request_display('navigation')
            elif args in (['rear'],['clear']):
                if sys.argv[1:2] in (['--backup63'],['--backup64']):
                    self.reverse64=args[0]=='rear'
                    if self.reverse64:
                        if not hasattr(self,'camera64'): self.camera64=[]
                        self.camera64.append(set())
                self.micom.report_rear_view(args[0]=='rear')
            elif len(args)==3 and args[0]=='tap':
                x,y=map(int,args[1:])
                if 0<=x<800 and 0<=y<480:
                    self.tap(x,y)



def main(tag, candidate,early=False, *, stock59=False, direct59=False, stock65=False):
    if not __debug__ or not tag.isalnum() or not tag.isascii() or lab.disk_usage(lab.WORK).free<10*1024**3:
        raise ValueError('local PC test only')
    output=lab.WORK/('astra56' if early in ('stock','base56') else 'astra54')/tag
    if stock59:
        assert not candidate and not early
        output=lab.WORK/'astra59'/tag
    output.mkdir(exist_ok=False)
    os.environ['GD13MY_CLOCK_DLL']=str(lab.CLOCK)
    assert all(lab.file_hash(p)==PINS[p] for p in (ROM,lab.CLOCK))
    v.kernel.VIRTUAL_CPU_UNITS_PER_SECOND=4500000
    v.verify_stock(v.NAVIGATION,lab.NAV.read_bytes())
    journals=() if stock59 or early=='stock' else installed(a009=True,service=True)
    with lab.hold(lab.STOCK,lab.MEDIA,journals),lab.MEDIA.open('rb') as m,lab.STOCK.open('rb') as a:
        image=v.AppPartitionOverlay(m,a)
        first=lab.DISK_START_LBA
        card=v.ReadOnlyHsMmc(image,first_lba=first,writable_lbas=(first,first+lab.MEDIA.stat().st_size//512))
        sectors={} if stock59 or early=='stock' else seed(image,journals,False,False,a009=True,service=True)
        image.seek(0)
        lba=lab.disk_partition_ranges(image.read(512))[0]['lba']
        if candidate:
            import media17_lab
            nav=media17_lab.NAVI_EXE
            changes=media17_lab.build(bluetooth=True,home54=True)
            module='/Application/NAVI/i30nav.dll'
            changes[module]=(lab.WORK/'astra54/trial-audio50-owner54-dev49-worker/i30nav.dll').read_bytes()
            assert sha256(changes[module]).hexdigest()=='470bce46e346ae893f1a68c4fd60505171bd817220bd24cd42ee274162f50ace'
            pins={nav:'7720bd3b575142e5c6b1be95cf918e903af6ac4d5e4cf1007f57b09a7b0a5485',
                  module:'ccd0388ca0af2c7a61b0027830f5a5cca4364047514fe2d0e223529764cac216',
                  '/Application/Av/GDdmedia.exe':'965bab6a208f0d9fab95b851d6ff4deb9686c60399e02c8df01d2abd0911533e',
                  '/Application/BT/btHAbigP.exe':'a6dbaf2ed67a989ca0d11040b5752fa4824056102f9efb01833df66ef9e56aa4'}
            assert changes.keys()==pins.keys()
            with PyFatBytesIOFS(Partition(image,lba,sectors,True)) as fs:
                for path,blob in changes.items():
                    assert sha256(fs.readbytes(path)).hexdigest()==pins[path]
                    fs.remove(path)  # only the COW journal, avoid pyfatfs truncation
                    fs.writebytes(path,blob)
            with PyFatBytesIOFS(Partition(image,lba,sectors)) as fs:
                for path,blob in changes.items():
                    assert fs.readbytes(path)==blob
                    print('volatile',path,len(blob),sha256(blob).hexdigest(),flush=True)
        card.initial_sectors=sectors
        return run_card(card,output,early,observe59=stock59 and not stock65,direct59=direct59)


def run_card(card,output,early=False,medium=None,*,observe59=False,direct59=False):
    cls=Home
    if early or observe59:
        from observe_ce_dispatch import watch
        cls=watch(Home,nav56=observe59 or output.parent.name=="astra56")
    g=cls(ROM.read_bytes(),card,v.IgnoreViewerMessages(),SimpleQueue(),Event(),Event(),output/'test',
           musb=medium.controller if medium else None,
           virtual_gps=sys.argv[1:2]==['--map63'],
           auto_calibrate=True,display_mode=2,virtual_bluetooth=True,virtual_camera=True,
           virtual_radio=True,virtual_dmb=True,dmb_connected=False,
           assist_navi_start=True,assist_touch_calibration=True)
    if observe59:
        from oasis58_source import SourceTrial, Direct59
        g.replay58=Direct59 if direct59 else SourceTrial
        g.watch58=True
    if early:
        from oasis55_early import Early
        g.early=Early(early=="before")
        from oasis_fat_extent_trace import ExtentTrace
        g.extents=ExtentTrace(g.cpu,g.clock_ticks)
        g.extents.attach()
    if medium:
        medium.attach_on_stock_startup(g.cpu)
        g.medium=medium
    g.stock_renderer=v.GuestGL(g,lab.NAV)
    try:
        result=g.run_window(600)
        print('stop',result['stop'],g.stages)
        if early: g.early.verify(g)
        if getattr(g,'camera64',None):
            print('backup64 numbered LCD frames',list(map(len,g.camera64)),flush=True)
            if (g.reverse64 or not getattr(g,'return64',False) or g.rear_camera.started is not None or
                    any(len(group)<2 for group in g.camera64) or any(g.stages[4:])):
                raise RuntimeError('unconfirmed reverse capture or release during settings test')
        if getattr(g,'replay58',None) and not getattr(g,'replay_ok58',False):
            raise RuntimeError('incomplete source trial or missing numbered reverse frames')
        if result['stop']=='guest_error':
            print('pc,lr,count',result['pc'],result['stop_context']['lr'],result['exception_count'])
            raise RuntimeError('CE guest stopped unexpectedly')
    finally:
        g.stock_renderer.close()


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1] in ('--stock59','--direct59'):
        main(sys.argv[2],False,stock59=True,direct59=sys.argv[1]=="--direct59")
        raise SystemExit(0)
    if len(sys.argv)!=3 or sys.argv[1] not in ('--baseline','--home54','--early55','--early-stock56','--early-base56','--early-base55','--early-before55'):
        raise ValueError('choose a known profile and a fresh local run name')
    main(sys.argv[2],sys.argv[1] in ('--home54','--early55','--early-before55'),
         'base56' if sys.argv[1]=='--early-base56' else 'stock' if sys.argv[1]=='--early-stock56' else 'before' if sys.argv[1]=='--early-before55' else sys.argv[1].startswith('--early'))

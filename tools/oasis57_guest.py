"""Full .061 PC guest with a volatile A009 overlay and stock C64x+ firmware.
Use --decoder sw for the current AAC worker or dsp for the synchronous VID1 trial.
No target build or writable storage backend. Only use reviewed local artifacts.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from queue import SimpleQueue
import os
import sys
from tempfile import TemporaryDirectory
from threading import Event

from oasis_live_phone import Run, Samsung, screen, v, BASE, WORK, install_phone_event_guard, install_test_filetime
from oasis47_phone import ROM, installed, seed, lab, Partition, PyFatBytesIOFS, PINS, CODEC
DIGEST = '4e70275cd88034a63710cf863b663fb29d863811bf717b35a9bd2e70b9f665ae'
from oasis40_package import DD, DLL, NEW
from verify_ce_ddraw_output import require_revocation

ROOT = WORK/'astra57'
B = ROOT/'dsp/stream23/isolated-field-diagnostic-batch'
USB = 'bc3215c2d440efea32f77f503765a59acccd0f62adcdfdd06d07e75828311775'
NAV = '8a180bd3e7ebbcb76d80fd40fc8d65dc67a0601838f7cbe1f2d018f34bcbe35c'
ENGINE = '56809a211e809c175ba442ae83ca6bbcefc7ef67825d7d003aa48ec27cc06f5a'

def guest(args, *, fusion=None):
    if not __debug__ or lab.disk_usage(WORK).free < 10*1024**3:
        raise ValueError("require checks and 10 GiB free")
    args.lib = WORK/'astra-dsp/tic6x-emu/build/oasis23/libc6x.dll'
    args.bridge = BASE/'ti-codec-static/rom/dsp_bridge.dll'
    args.stream23 = True
    args.soak_seconds = 0
    args.ticks = 86400*32768
    scratch = fusion.ROOT if fusion else ROOT
    args.output = scratch/args.name
    files = {B/'i30usb.dll':USB,B/'i30nav.dll':NAV,CODEC:PINS[CODEC],
             DD:NEW[DLL]}
    if fusion:
        files = {CODEC:PINS[CODEC], DD:NEW[DLL], **fusion.PINS}
    blobs = {path.name:path.read_bytes() for path in files}
    for path,key in files.items():
        assert sha256(blobs[path.name]).hexdigest()==key
    for path,key in ((ROM,PINS[ROM]),(lab.CLOCK,PINS[lab.CLOCK]),
                     (args.lib,ENGINE),(args.bridge,DIGEST)):
        assert lab.file_hash(path)==key, path
    require_revocation(blobs['i30ddraw.dll'], Path(os.environ['GD13MY_HOME_EXPORTS']))
    blobs['VID23.PC'] = b'PC23'
    if fusion:
        fusion.prepare(args, blobs)
    journals = installed(a009=True,service=True)
    os.environ['GD13MY_CLOCK_DLL'] = str(lab.CLOCK)
    v.verify_stock(v.NAVIGATION,lab.NAV.read_bytes())
    v.kernel.VIRTUAL_CPU_UNITS_PER_SECOND = 4500000

    with (lab.hold(lab.STOCK,lab.MEDIA,journals),lab.MEDIA.open('rb') as m,
          lab.STOCK.open('rb') as a,TemporaryDirectory(dir=scratch) as t):
        image = v.AppPartitionOverlay(m,a)
        first = lab.DISK_START_LBA
        card = v.ReadOnlyHsMmc(image,first_lba=first,writable_lbas=(first,first+lab.MEDIA.stat().st_size//512))
        sectors = seed(image,journals,True,bool(fusion),a009=True,service=True)
        image.seek(0)
        parts=lab.disk_partition_ranges(image.read(512))
        def mount(index, write=False):
            return PyFatBytesIOFS(Partition(image,parts[index]['lba'],sectors,write))
        accel = b'D' if fusion and args.first == 'sw' else b'X'
        with mount(2,True) as fs:
            assert not fs.exists('/i30-aa-accel.opt')
            fs.writebytes('/i30-aa-accel.opt',accel)
        enhanced=getattr(args,'enhanced',False)
        if enhanced:
            from oasis59_product import install_preview, verify_preview
            preview=install_preview(image,parts[0]['lba'],sectors,getattr(args,'product61',None) or 'home59',
                                    paired83=getattr(args,'paired83',False),
                                    paired84=getattr(args,'paired84',False),
                                    media85=getattr(args,'borrow85',False),
                                    join85=getattr(args,'join85',False),
                                    post86=getattr(args,'post86',False),
                                    expose87=getattr(args,'expose87',False),
                                    menupaint87=getattr(args,'menupaint87',False))
        with mount(0,True) as fs:
            root='/Application/NAVI/'
            for name,data in blobs.items():
                path=root+name
                if name in ('i30usb.dll','i30nav.dll'):
                    fs.remove(path)
                elif fs.exists(path):
                    assert name=='i30ddraw.dll' and fs.readbytes(path)==data
                    continue
                fs.writebytes(path,data)
        with mount(0) as fs:
            if enhanced:
                verify_preview(fs,preview)
            for name,data in blobs.items():
                assert fs.readbytes(root+name)==data
        with mount(2) as fs:
            assert fs.readbytes('/i30-aa-accel.opt')==accel
        print("PC VID1 image verified",flush=True)
        if args.preflight:
            return
        args.output.mkdir()
        card.initial_sectors=sectors

        with (args.output/'events.jsonl').open('x') as log:
            (fusion.launch if fusion else launch)(args,card,Path(t),log)


BLACK = sha256(bytes(800*480*3)).hexdigest()


def stock_fm57(frame):
    # Exact stock FM body below the changing time and status header.
    return bool(frame and len(frame)>=1152000 and
        sha256(bytes(frame[-972000:])).hexdigest() ==
        '60c9dce2d1f5c5a41151dd85682f77d274528d482bb5956d1c55775951e9f4da')


class Interruptions(Run):
    """Exercise stock owners. Count only fresh, fully verified scanout."""
    fm_body = staticmethod(stock_fm57)
    phase57 = 'aa'
    aa57_count = 0
    fm_verified57 = False
    unresolved57 = 0

    def transition57(self):
        # An acknowledged frame during an explicit stock request may be
        # fenced and retired while the display shows only opaque black.
        # Require matching plane provenance and count it separately.
        if self.phase57 not in ('rear','fm','dmb') or not self.authenticated or not self.observed:
            return False
        pics = self.options.pictures
        if len(pics) != self.observed+1:
            return False
        pic = pics[-1]
        tick = self.clock_ticks()
        if not (self.previous_ack_tick <= pic['submit'] <= pic['reply'] <=
                pic.get('irq_ack',-1) <= pic.get('released',-1) <= tick and
                pic['seq'] == self.observed-self.stream_base+1 and pic['fenced'] and
                not (pic['status'] or pic['missing'] or pic['outside']) and
                pic['size'] == pic['consumed']):
            return False
        lcd = screen(self,pic)
        if lcd['visible']:
            return False
        label = 'blank-transition'
        if lcd.get('lcd_rgb') == BLACK:
            if lcd['overlays'] and (lcd.get('vid') != 2 or
                    lcd.get('plane_sha256') != self.prior_plane57):
                from oasis74_camera import pre_capture
                if not pre_capture(self, lcd):
                    return False
                label = 'rear-preroll-transition'
        elif (lcd.get('vid') == 2 and lcd.get('plane_sha256') == self.prior_plane57
                and lcd.get('lcd_rgb') and lcd['lcd_rgb'] == getattr(self,'prior_rgb58',None)):
            # Exact previous verified LCD and plane, never new AA or camera.
            label = 'held-transition'
        elif self.phase57 == 'rear' and 'vid' not in lcd:
            # Recognize the emulator's actual numbered test pattern, not
            # just an enabled overlay, and never treat it as an AA sample.
            from oasis_aa_safety import SafetyMixin
            number = SafetyMixin.safety_number(self)
            if number is None or self.rear_camera.frames <= self.first_cam57:
                return False
            self.camera57.add(number)
            label = 'camera-transition'
        elif self.phase57 == 'fm' and self.covered_fm74(lcd):
            self.paint_pending73 = True
            label = 'fm-covered-transition'
        elif self.phase57 in ('fm','dmb') and (not lcd['overlays'] or
                lcd.get('plane_sha256') == self.prior_plane57):
            _, frame = self.display.capture_rgb(self.cpu.mem_read, self.contains_ram)
            from oasis68_planes import fm_paint73, pending_fm74
            if (self.stock_dmb58(frame) if self.phase57=='dmb' else self.fm_body(frame)):
                label = self.phase57+'-transition'
            elif fm_paint73(self, lcd, frame):
                self.paint_pending73 = True
                label = 'fm-paint-transition'
            elif pending_fm74(self, lcd, frame):
                self.paint_pending73 = True
                label = 'fm-header-transition'
            else:
                # Preserve failure, but allow stock to finish painting so
                # the following NAVI return can be diagnosed separately.
                self.unresolved57 += 1
                label = 'unverified-transition'
        else:
            return False
        self.acks += 1
        self.observed += 1
        self.previous_ack_tick = tick
        self.record(label,owner=self.phase57,seq=pic['seq'],
                    retired=pic['released'],planes=lcd['overlays'])
        return True

    def covered_fm74(self, lcd):
        from oasis68_planes import TRANSITION72
        return (getattr(self, "fm_cycle67", False)
                and self.rear_camera.started is None
                and getattr(self, "base_fm74", None) == lcd.get("lcd_rgb") == TRANSITION72
                and lcd.get("overlays") == 1 and lcd.get("vid") == 2
                and lcd.get("dsp_matches_plane") is True and lcd.get("plane_matches_lcd") is False)

    last_start57 = -1

    def sample(self):
        # .061 INIT restarts the token sequence at one. The CE receiver
        # also acknowledges the SPS/PPS before submitting its first IDR.
        start = self.uart.output.rfind(b'i30 CE H.264 video stream started.')
        if start > self.last_start57:
            self.last_start57 = start
            if self.observed:
                proof = self.options.surface
                if (self.phase57 not in ('back','return') or proof.active or proof.pending
                        or proof.published is not None or proof.retired != self.observed
                        or len(self.options.pictures) != self.observed):
                    self.stop_trial('unclean stream boundary')
                    return
                self.stream_base = self.observed
                self.record('restart', base=self.stream_base)
        elif self.observed and len(self.options.pictures)==self.observed:
            self.stop_trial('no picture outside START')
            return
        if self.transition57():
            return
        before = self.verified
        super().sample()
        if self.verified != before:
            self.prior_plane57 = self.options.pictures[-1]['packed_sha256']
        if self.reason or self.verified < self.aa57_count + 4:
            return
        if self.phase57 not in ('aa','back'):
            return
        if self.args.fm_only:
            self.phase57 = 'quiet'
            self.deadline57 = self.clock_ticks()+3*32768
            return
        self.request57()

    def request57(self):
        self.aa57_count = self.verified
        if self.phase57 == 'aa':
            self.phase57 = 'rear'
            self.camera57 = set()
            self.first_cam57 = self.rear_camera.frames
            self.micom.report_rear_view(True)
        else:
            return self.source57(getattr(self.args,'dmb58',False))
        self.deadline57_source()

    def source57(self, dmb):
        self.phase57 = 'dmb' if dmb else 'fm'
        for down in (True, False):
            self.micom.panel_source('dmb' if dmb else 'radio', down)
        self.deadline57_source()

    def deadline57_source(self):
        self.record(self.phase57)
        self.check57_at = self.clock_ticks() + 32768
        self.until57 = self.check57_at + 3*32768

    def poll_devices(self, cpu):
        super().poll_devices(cpu)
        if not self.reason and self.phase57 == 'quiet':
            tick = self.clock_ticks()
            if (tick-self.previous_ack_tick >= 16384 or tick >= self.deadline57 or
                    self.verified >= self.args.frames-5):
                self.request57()
            return
        if self.reason or self.phase57 not in ('rear', 'fm', 'dmb'):
            return
        tick = self.clock_ticks()
        if tick < self.check57_at:
            return
        self.check57_at = tick + 8192
        if self.phase57 == 'rear':
            from oasis_aa_safety import SafetyMixin
            number = SafetyMixin.safety_number(self)
            if number is not None:
                self.camera57.add(number)
            if tick >= self.until57:
                self.micom.report_rear_view(False)
                self.record('clear', numbers=len(self.camera57))
                self.phase57 = 'back'
                self.aa57_count = self.verified
                if len(self.camera57) < 2:
                    self.stop_trial('camera visibility')
        elif tick >= self.until57:
            result, pixels = self.display.capture_rgb(self.cpu.mem_read, self.contains_ram)
            source=self.phase57
            self.phase57 = 'return'
            self.aa57_count = self.verified
            if source=='dmb':
                self.dmb_verified58 = self.stock_dmb58(pixels)
                self.record('nav', planes=result.get('uyvy_planes'), dmb=self.dmb_verified58,
                            unresolved=self.unresolved57)
            else:
                self.fm_verified57 = self.fm_body(pixels)
                if hasattr(self, 'fm_header74'):
                    from oasis68_planes import fm_parts74
                    header, body = fm_parts74(pixels)
                    complete = self.fm_verified57 and not result.get('uyvy_planes')
                    self.record('fm-header-check74', header=header, body=body, complete=complete)
                    if not complete or self.fm_header74 != header:
                        self.stop_trial('FM header not confirmed')
                        return
                    del self.fm_header74
                self.record('nav', planes=result.get('uyvy_planes'), fm=self.fm_verified57,
                            unresolved=self.unresolved57)
            if getattr(self,'fm_cycle67',False):
                self.fm_cycle67 = False
                if self.fm_verified57 and getattr(self,'pending68',None):
                    # No later video ACK is guaranteed after the FM switch.
                    from oasis68_planes import finish
                    finish(self,pixels)
                if getattr(self, 'paint_pending73', False):
                    if not self.fm_verified57 or result.get('uyvy_planes'):
                        self.stop_trial('incomplete FM paint')
                        return
                    self.paint_pending73 = False
                if not self.fm_verified57 or self.unresolved57:
                    self.stop_trial('unverified FM cycle')
                    return
            self.micom.request_display('navigation')


def launch(args,card,tmp,log):
    phone = Samsung()
    try:
        trial = Interruptions if args.interruptions else Run
        run=trial(ROM.read_bytes(),card,v.IgnoreViewerMessages(),SimpleQueue(),Event(),Event(),
            tmp/'trial',phone_port=phone,display_mode=2,auto_calibrate=True,
            assist_navi_start=True,assist_touch_calibration=True,usb_clock_units=64000000,
            virtual_bluetooth=True,virtual_radio=True,virtual_dmb=True,dmb_connected=False,virtual_camera=True)
        run.monitor(args,log)
        install_phone_event_guard(run)
        install_test_filetime(run,guest_hz=v.GUEST_TICKS_PER_SECOND)
        run.attach_dsp(args)
        try:
            run.stock_renderer=v.GuestGL(run,lab.NAV)
            try:
                result=run.run_window(950+20*args.frames)
            finally:
                run.stock_renderer.close()
        finally:
            run.close_dsp()
        run.record('end',reason=run.reason,stop=result['stop'],released=run.released,
                   irq26=run.irq_counts.get(26,0),received=run.received,
                   acknowledged=run.acknowledged,retired=run.options.surface.retired)
        assert run.reason=='target' and run.verified==args.frames and run.released
        assert result['stop']!='guest_error' and run.received==run.acknowledged
        if args.interruptions:
            assert run.phase57=="return" and run.verified>run.aa57_count
            assert run.fm_verified57 and not run.unresolved57, "incomplete FM scanout audit"
        assert run.observed==run.options.surface.retired==len(run.options.pictures)
    finally:
        phone.shutdown()


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--decoder',choices=['sw','dsp'],default='sw')
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument('--samsung',action='store_true')
    group.add_argument('--preflight',action='store_true')
    p.add_argument('--audio',choices=['retire56','focus57'],help='SW only, default retire56')
    p.add_argument('--name',default='first')
    p.add_argument('--frames',type=int,default=12)
    p.add_argument('--interruptions',action='store_true',help='request rear then FM, requiring fresh AA scanout after both')
    p.add_argument('--fm-only',action='store_true',help='isolate FM return from the rear test')
    args=p.parse_args()
    if args.decoder=='dsp' and args.audio:
        p.error('DSP stream23 does not use the AAC worker')
    if args.fm_only:
        args.interruptions=True
    if args.interruptions and (args.decoder!='dsp' or args.frames<12):
        p.error('interruptions require --decoder dsp and at least 12 pictures')
    if not args.name.isascii() or not args.name.isalnum() or not 2<=args.frames<=256:
        p.error('require an alphanumeric trial name and 2..256 pictures')
    if args.decoder=='sw':
        import runpy
        sys.argv=[sys.argv[0],'--preflight' if args.preflight else '--samsung',args.audio or 'retire56']
        runpy.run_module("oasis50_live" if args.preflight else "oasis57_motion",run_name="__main__")
    else:
        guest(args)

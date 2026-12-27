"""Enrolled PC-only .061 guest. One Samsung connection, no persistent disk."""
from argparse import ArgumentParser
from copy import copy
from hashlib import sha256
import sys
from time import monotonic
from threading import Event
from queue import SimpleQueue

import oasis57_guest as g
from oasis47_phone import Trial
from oasis49_observe import attach_playback
from oasis50_audio import AudioMonitor, Wire
from oasis42_observe import Bulk
from oasis_live_phone import Run, screen, v, AUTH

ROOT = g.WORK/'astra58'
BUILD = ROOT/'pc3/stream23/isolated-field-diagnostic-batch'
PINS = {
    BUILD/'i30usb.dll':'4cffa565b55ba772f4337cbb221440cbc0ba041ff0e8fe78d172e5faedacf7da',
    BUILD/'i30nav.dll':'de2b660c529f15e4b5e07628cb9f5a68b440e8d8f7c610341173841007248927',
    g.WORK/'astra50/prepared/i30lc50.dll':'a4368089f10f1573046e8ef1a26c09db4cc9b27b942b6e7685948f6d620ab6a0'
}


def prepare(args, blobs):
    args.metrics = AudioMonitor(blobs['i30usb.dll'])
    if getattr(args,'stage64',None):
        from oasis64_stages import Stages
        args.stages64 = Stages(args.metrics)
    if args.enhanced or args.tail59 or args.reclaim59 or args.return59 or args.prompt59:
        from collections import deque
        args.metrics.lines = deque(maxlen=32768)
    if args.swap:
        blobs['Swap58.PC'] = b'PC58'


def watch_tx(port):
    """Only completed bulk writes. Never copy or save encrypted bodies."""
    tx = Wire()
    invoke = port.backend.invoke
    def sample(fn,*args,**kwargs):
        done = invoke(fn,*args,**kwargs)
        if getattr(fn,'__name__','') == 'write' and not tx.failed:
            try:
                tx.feed(memoryview(args[1])[:done])
            except (IndexError, TypeError, ValueError, BufferError):
                tx.failed = True
        return done
    port.backend.invoke = sample
    return tx


def music_window(stats, prior, target):
    """Require fresh decoded + submitted audio within a single uninterrupted run."""
    generation = tuple(stats[k] for k in ('music_start','music_stop','full_loss',
                                        'temporary_loss','lc_rejoin','lc_unload'))
    frames = stats['lc_frames']
    wave = stats['wave_nonzero']
    if prior is None or prior[0]!=generation:
        prior = generation,frames,wave
    return prior, bool(generation[0] and frames-prior[1]>=target and wave>prior[2]
                       and not stats['music_ack_failed'])


def local_exit59(serial, stats):
    """The phone response and UI release must belong to this one local exit."""
    from oasis_live_phone import RELEASE
    # DISPLAY_RELEASED is emitted only on !graceful in ce_aa_tls.c.
    # UI teardown may precede transport cleanup on another thread.
    sent=b'OASIS local GOODBYE sent.'
    reply=b'OASIS authenticated GOODBYE reply.'
    if RELEASE in serial or any(serial.count(m)!=1 for m in (
            AUTH,sent,reply,v.MANUAL_DESTROYED,v.LISTENER_STOPPED)):
        return False
    return (serial.index(AUTH)<serial.index(sent)<serial.index(reply)<serial.index(v.LISTENER_STOPPED)
            and serial.index(AUTH)<serial.index(v.MANUAL_DESTROYED)
            and stats.get('exit_touch_poll',0)+stats.get('exit_service',0)>0)


class Fusion(g.Interruptions):
    music58 = None
    dmb_verified58 = False

    @staticmethod
    def stock_dmb58(frame):
        # Below the variable status bar. No simulated tuner or TV payload.
        return bool(frame and len(frame)>=1152000 and
                    sha256(bytes(frame[-960000:])).hexdigest() ==
                    '9917a619a435a9f853b98759d24244ee6b37e75380bc645c371c007fe5878ca2')

    observe = Trial.observe
    report_media = Trial.report_media
    operator58 = None

    def poll_devices(self, cpu):
        super().poll_devices(cpu)
        if (self.operator58 and not self.first and not self.reason
                and getattr(self.args, 'ddi76', False) and self.navigation_ready):
            # Allow an explicit snapshot of the native launcher before AA.
            # No input injection, retry or change to the automatic entry path.
            ctl = self.operator58
            if monotonic() >= getattr(self, 'peek76', 0):
                self.peek76 = monotonic()+1
                action = ctl.path/'input'
                if action.exists():
                    ctl.poll(self, snapshot_only=True)
        if self.operator58 and self.first and not self.reason:
            self.operator58.poll(self)
            if self.phase57 == 'fm' and getattr(self.args, 'stage64', None) == 'late71':
                from oasis68_planes import observe_fm73
                observe_fm73(self)
            if self.manual_rear72:
                from oasis74_camera import observe
                observe(self)

    def request57(self):
        if (self.phase57 == 'aa' and self.args.interruptions and
                getattr(self.args, 'stage64', None) == 'late71'):
            from oasis74_camera import observe
            from oasis75_camera import FirstField
            observe(self, "request")
            self.rear_camera.frame_observer = FirstField(self)
        if self.phase57 == 'aa' and self.args.after_music:
            self.record('music-trigger', frames=self.monitor.stats['lc_frames'])
        super().request57()

    starts = frames58 = 0
    sw58 = 0
    next58 = 0
    prior_plane57 = prior_rgb58 = None

    manual_rear72 = False

    def observe_rear72(self, entering):
        # Manual controls still own both MICOM edges at their original ticks.
        # Route only a valid transition through the existing numbered LCD check.
        if getattr(self.args, 'stage64', None) != 'late71' or self.args.interruptions:
            return
        if entering:
            if self.phase57 not in ('aa','return','back') or self.rear_camera.started is not None:
                self.record('rear72-conflict', phase=self.phase57)
                return
            from oasis74_camera import observe
            from oasis75_camera import FirstField
            observe(self, "request")
            self.rear_camera.frame_observer = FirstField(self)
            self.manual_rear72 = True
            self.phase57 = 'rear'
            self.camera57 = set()
            self.first_cam57 = self.rear_camera.frames
            self.aa57_count = self.verified
            self.deadline57_source()
        elif self.manual_rear72:
            from oasis74_camera import observe
            self.rear_camera.frame_observer = None
            observe(self, "clear")
            if hasattr(self, "pending74"):
                self.stop_trial("unconfirmed camera DMA")
                return
            self.manual_rear72 = False
            self.record('clear', numbers=len(self.camera57))
            self.phase57 = 'back'
            self.aa57_count = self.verified
            if len(self.camera57) < 2:
                self.stop_trial('camera visibility')

    def record(self, event, **data):
        if event == 'clear' and getattr(self.args, 'stage64', None) == 'late71':
            self.rear_camera.frame_observer = None
        if event == 'nav' and 'dmb' in data and getattr(self.args, 'stage64', None) == 'late71':
            from oasis68_planes import overlay_geometry73
            # The stock renderer omits uyvy_planes on a primary-only LCD.
            # Require a separate live register check, never treat missing as zero.
            data['geometry75'] = overlay_geometry73(self.display, self.contains_ram)
            if (data['dmb'] is True and data['planes'] in (None, 0)
                    and not data['geometry75'] and data.get('unresolved') == 0):
                data['planes'] = 0
                self.paint_dmb75 = False
            else:
                self.stop_trial('incomplete DMB handoff')
        if event == 'fm-header-transition':
            from oasis68_planes import FM_BODY74
            data.update(header=self.fm_header74, body=FM_BODY74)
        if event == 'fm':
            self.next_fm73 = 0
            self.strip73 = None
        if (getattr(self.args,'stage64',None)=='late71' and
                event in ('ack','camera-transition','blank-transition','held-transition',
                          'fm-transition','fm-paint-transition','fm-covered-transition',
                          'rear-preroll-transition','fm-header-transition','dmb-transition','unverified-transition')):
            data.update(epoch72=self.starts, phase72=self.phase57,
                        no_target72=bool(getattr(self,'notarget61',False)),
                        issued72=self.rear_camera.frames)
            if event != 'ack' and self.options.pictures:
                # A lost target during presentation differs from entering
                # without one. These counters never authorize a transition.
                data['boundary81']=getattr(self,'boundary81',None)
                pic=self.options.pictures[-1]
                data.update(lcd72=screen(self,pic),submit72=pic['submit'],
                            reply72=pic['reply'],irq72=pic['irq_ack'])
        if event in ('ack','sw58') and data['lcd']['visible']:
            self.prior_rgb58 = data['lcd']['lcd_rgb']
        super().record(event, **data)

    def sample(self):
        serial = self.uart.output
        starts = serial.count(b'F58 X start') + serial.count(b'F58 D start')
        if starts != self.starts:
            proof = self.options.surface
            if (starts != self.starts+1 or serial.count(AUTH) != 1 or
                    self.observed and (proof.active or proof.pending or proof.published is not None
                    or proof.retired != self.observed or len(self.options.pictures) != self.observed)):
                self.stop_trial('dirty START')
                return
            self.starts = starts
            # A manual display action can produce another START while the
            # automatic test awaits four pictures. Don't pool these epochs.
            self.epoch_base58 = self.verified
            self.prior_rgb58 = self.prior_plane57 = None
            self.stream_base = self.observed
            self.mode58 = 'sw' if serial.rfind(b'F58 D start') > serial.rfind(b'F58 X start') else 'dsp'
            self.record('start58', decoder=self.mode58, stream=starts, base=self.observed)
        pictures = len(self.options.pictures)
        if getattr(self.args,'stage64',None)=='late71' and pictures==self.observed+1:
            from oasis72_owner import ack_boundary
            boundary=ack_boundary(self)
            if boundary <= self.options.pictures[-1]['submit'] < self.previous_ack_tick:
                self.record('ack-boundary72',seq=self.options.pictures[-1]['seq'],
                            sent=boundary,poll=self.previous_ack_tick,
                            submit=self.options.pictures[-1]['submit'])
                self.previous_ack_tick=boundary
        count = serial.count(b'O61 DSP no target')
        previous_nulls=getattr(self,'nulls61',0)
        self.notarget61 = count==previous_nulls+1
        self.nulls61 = count
        frames = serial.count(b'F58 D frame') + serial.count(b'F58 X frame')
        self.notarget61 = self.notarget61 and frames==self.frames58
        if getattr(self.args,'stage64',None)=='late71' and self.phase57 in ('fm','dmb','rear'):
            lost=serial.count(b'O61 lost target')
            self.boundary81=dict(no_target=count, delta=count-previous_nulls,
                                 lost=lost, frame_delta=frames-self.frames58,
                                 pictures=pictures-self.observed,
                                 strip_ready=getattr(self,'strip73',None) is not None)
        else:
            self.boundary81=None
        if pictures != self.observed:
            if self.mode58 != 'dsp':
                self.stop_trial('DSP outside ownership')
                return
            if not self.transition57():
                Run.sample(self)
                if self.reason and getattr(self.args, 'stage64', None) == 'late71':
                    # The original failure has already stopped the trial. A camera
                    # overlay can hide AA even when the overlay count is nonzero.
                    from av9_lcd import camera_number, lcd_pixels
                    info, frame = self.display.capture_rgb(self.cpu.mem_read, self.contains_ram)
                    number = digest = fm_body = dmb_body = None
                    if frame and len(frame)>=1152000 and (info['width'],info['height'])==(800,480):
                        digest = sha256(frame[-1152000:]).hexdigest()
                        number = camera_number(lcd_pixels((800,480),frame))
                        fm_body = self.fm_body(frame)
                        dmb_body = type(self).stock_dmb58(frame)
                    if self.manual_rear72:
                        from oasis74_camera import observe
                        observe(self, "failure")
                    from oasis68_planes import overlay_geometry73
                    self.record('failure71', lcd_rgb=digest, numbered=number,
                                geometry73=overlay_geometry73(self.display, self.contains_ram),
                                camera_active=self.rear_camera.started is not None,
                                issued=self.rear_camera.frames, no_target=bool(getattr(self,'notarget61',False)),
                                fm_body=fm_body, dmb_body=dmb_body,
                                slots=len(self.display.uyvy), overlays=info.get('uyvy_planes'))
                if getattr(self.args,'product61',None) and (self.reason or
                        getattr(self,'primary_epoch61',0)!=self.starts):
                    # Keep the original verdict. Never count an unowned frame.
                    layer=copy(self.display)
                    layer.uyvy=[]
                    _, primary=layer.capture_rgb(self.cpu.mem_read,self.contains_ram)
                    if primary and len(primary)>=1152000:
                        from PIL import Image
                        rgb=bytes(primary[-1152000:])
                        digest=sha256(rgb).hexdigest()
                        box=Image.frombytes('RGB',(800,480),rgb).getbbox()
                        self.record('primary61',at_failure=bool(self.reason),primary=digest,
                                    matches_first=digest==getattr(self,'primary61',None),
                                    nonblack=box,phase=self.phase57)
                        if not self.reason:
                            self.primary_epoch61=self.starts
                            self.primary61=digest
                            if getattr(self,'sync67',None):
                                from oasis68_planes import lines
                                self.rows68=lines(rgb)
                                self.pending68=[]
                                self.fm_strips72={}
                self.prior_plane57 = self.options.pictures[-1]['packed_sha256']
        elif frames > self.frames58:
            self.acks += 1
            lcd = screen(self, {'packed_sha256':None})
            plane = lcd.get('plane_sha256')
            if (not plane and self.args.trace_primary61 and self.authenticated and
                    self.phase57 in ('rear','fm','dmb') and self.mode58=='sw' and
                    self.sw58 and frames==self.frames58+1 and self.unresolved57<4 and
                    lcd.get('overlays')==0 and not lcd['visible'] and lcd.get('lcd_rgb') and
                    lcd['lcd_rgb']==getattr(self,'primary61',None) and
                    b'FF10: DD accepted I420' in serial):
                # Observation only. This remains a failed trial at teardown.
                self.unresolved57+=1
                self.frames58=frames
                self.previous_ack_tick=self.clock_ticks()
                self.record('unverified-sw',lcd=lcd,owner=self.phase57,prior_primary=True)
                return
            if (not self.authenticated or self.mode58 != 'sw' or frames != self.frames58+1
                    or not plane or b'FF10: DD accepted I420' not in serial):
                self.record('unverified-sw', lcd=lcd)
                self.stop_trial('software path')
                return
            lcd = screen(self, {'packed_sha256':plane})
            if not lcd['visible']:
                self.stop_trial('SW LCD composition')
                return
            self.prior_plane57 = plane
            self.sw58 += 1
            self.verified += 1
            self.previous_ack_tick = self.clock_ticks()
            self.last_progress = monotonic()
            self.first = self.first or self.last_progress
            self.record('sw58', lcd=lcd)
            if self.verified >= self.args.frames:
                self.stop_trial('target')
        else:
            self.acks += 1
            self.record('no-picture', waits=serial.count(b'F58 wait IDR'))
        self.frames58 = frames
        if (self.args.after_music and self.phase57 == 'return'
                and self.verified>=max(self.aa57_count,self.epoch_base58)+4):
            self.stop_trial('cycle')
        if (self.args.interruptions and not self.reason and self.phase57 in ('aa','back')
                and (not self.args.after_music or self.phase57=='back')
                and self.verified >= max(self.aa57_count,self.epoch_base58)+4):
            self.request57()

    def check_trial(self):
        super().check_trial()
        if (self.args.manual_exit and not self.reason and self.verified>=4
                and v.LISTENER_STOPPED in self.uart.output
                and local_exit59(self.uart.output,self.monitor.stats)):
            self.released=True
            if getattr(self.args, 'stage64', None) == 'late71':
                from oasis72_owner import account_stop
                account_stop(self, final=True)
                pics = self.options.pictures
                if self.observed < len(pics):
                    # Keep scalar failure evidence, never credit a missing job.
                    p = pics[-1]
                    self.record('stop-unresolved73', sent=self.sent72,
                                observed=self.observed, retired=self.options.surface.retired,
                                poll=self.previous_ack_tick, send=self.current_send72,
                                prior_release=pics[self.observed-1].get('released') if self.observed else None,
                                job={k:p.get(k) for k in ('seq','submit','reply','irq_ack',
                                     'released','fenced','missing','outside','size','consumed','status')})
            self.stop_trial('authenticated local exit')
            return
        if monotonic() > self.next58:
            self.next58 = monotonic()+6
            w = self.monitor.wire
            s = self.monitor.stats
            tx = self.tx58
            if getattr(self.args, 'ddi76', False) and not self.authenticated:
                pre = (self.consent_tap_sent, self.navigation_ready, self.menu_requested,
                       self.menu_retried, self.projection_tap_sent,
                       self.uart.output.count(b'CShotMngr::CreateShot(24)'),
                       self.uart.output.count(b'FAULT:'))
                if pre != getattr(self, 'pre76', None):
                    self.pre76 = pre
                    self.record('boot76', flags=pre)
                # No device strings, packet bodies or additional USB requests.
                port = self.phone_port
                bridge = (self.uart.output.count(b'i30 USB attach ready. Connect Samsung phone.'),
                          port.next_poll != float('inf'), port.seen_samsung,
                          port.switch_requested is not None, port.device is not None,
                          port.link is not None, port.version_retries,
                          bool(port.last_status and '실패' in port.last_status))
                if bridge != getattr(self, 'bridge80', None):
                    self.bridge80 = bridge
                    self.record('bridge80', flags=bridge)
            if getattr(self.args,'product61',None) in ('home62','home63'):
                serial=self.uart.output
                report=(serial.count(b'O62 park'),serial.count(b'O62 resume'),serial.count(b'OnHardKey_NAVIMENU'),
                        serial.count(b'I30_HOME enter'),serial.count(b'I30_HOME leave'),
                        *(serial.count(b'O62 '+why) for why in b'busy absent thread owner stock tpeg shot declined'.split()))
                if report!=getattr(self,'route62',None):
                    self.route62=report
                    self.record('route62',counts=report)
            self.record('progress58', events=len(self.monitor.lines),
                        usb=[w.read_calls,w.full512,w.large_reads,tx.read_calls],
                        activity=[s['touch_down'],s['touch_up'],s['temporary_loss'],s['lc_rejoin']],
                        observed_limit=self.monitor.lines.maxlen,
                        video=[w.fragments[3],int(3 in w.open_channels),tx.counts[3],
                               int(tx.failed),s['rx_ch3'],s['video_ack_failed']],
                        resources=v.sample_free_pages(self), wire=[w.counts[3],w.counts[4],w.total,w.left,int(w.failed)],
                        media=[s[k] for k in ('video_data','video_ack_sent','lc_frames','music_ack_sent',
                               'wave_nonzero','guide_data','lc_congestion_loss')])
            if self.args.after_music and self.phase57=='aa' and not self.reason:
                self.music58, ready = music_window(s,self.music58,self.args.after_music)
                if self.verified>=4 and ready:
                    self.request57()
            if (self.args.output/'STOP').exists():
                self.stop_trial('operator')

    def inspect_dmb59(self, frame):
        if self.args.inspect_dmb and frame and len(frame)>=1152000:
            # Like the operator's screen action, save ONLY to the private
            # local run directory. No frame or title in the evidence JSON.
            from PIL import Image
            out=self.args.output/'controls'
            path=out/('source.png' if self.phase57=='dmb' else 'handoff.png')
            if not path.exists():
                Image.frombytes('RGB',(800,480),bytes(frame[-1152000:])).save(path)
                self.record('source-sample',sha256=sha256(frame[-1152000:]).hexdigest())
        return type(self).stock_dmb58(frame)

    def trace_primary61(self):
        """Continue to collect ownership and teardown evidence after a *failed* LCD test."""
        if (not getattr(self.args,'trace_primary61',False) or not self.authenticated
                or not self.observed
                or len(self.options.pictures)!=self.observed+1):
            return False
        pic=self.options.pictures[-1]
        tick=self.clock_ticks()
        if not (self.previous_ack_tick <= pic['submit'] <= pic['reply'] <=
                pic.get('irq_ack',-1) <= pic.get('released',-1) <= tick and
                pic['seq']==self.observed-self.stream_base+1 and pic['fenced']
                and not (pic['status'] or pic['missing'] or pic['outside'])
                and pic['size']==pic['consumed']):
            return False
        lcd=screen(self,pic)
        if lcd['visible'] or lcd['overlays']!=0 or not lcd.get('lcd_rgb'):
            return False
        matches=(getattr(self,'primary_epoch61',0)==self.starts
                 and lcd['lcd_rgb']==getattr(self,'primary61',None))
        hidden=matches and getattr(self,'notarget61',False)
        map_proof={}
        if getattr(self.args,'idle62',False) and not matches:
            from oasis62_map import parked_map
            serial=self.uart.output
            park,back=b'O62 park',b'O62 resume'
            map_proof=dict(digest=lcd['lcd_rgb'],no_target=bool(self.notarget61),
                           overlays=lcd['overlays'],visible=lcd['visible'],
                           parks=serial.count(park),resumes=serial.count(back),
                           last_park=serial.rfind(park),last_resume=serial.rfind(back),
                           epoch=getattr(self,'primary_epoch61',0)==self.starts)
            if parked_map(**map_proof):
                self.acks+=1
                self.observed+=1
                self.previous_ack_tick=tick
                self.record('map62-transition',seq=pic['seq'],proof=map_proof,
                            retired=pic['released'],irq_ack=pic['irq_ack'],submit=pic['submit'],reply=pic['reply'])
                return True
        if not hidden and getattr(self.args,'stage64',None) in ('ring66','ringbase66','admit68','peer70','split70','late71'):
            # Manual radio operations don't set phase57. Compare the actual
            # scanout independently. Never grant a picture, change the phase,
            # save pixels, or forgive even the final failed sample.
            from av9_lcd import camera_number, lcd_pixels
            info, frame=self.display.capture_rgb(self.cpu.mem_read,self.contains_ram)
            if (frame and (info['width'],info['height'])==(800,480)
                    and sha256(frame[-1152000:]).hexdigest()==lcd['lcd_rgb']):
                self.record('owner66',seq=pic['seq'],phase=self.phase57,
                            fm=self.fm_body(frame),
                            numbered=camera_number(lcd_pixels((800,480),frame)),
                            camera_active=self.rear_camera.started is not None,
                            issued=self.rear_camera.frames,
                            no_target=bool(self.notarget61),
                            previous=lcd['lcd_rgb']==getattr(self,'prior_rgb58',None))
        if not hidden:
            if self.unresolved57>=4:
                return False
            self.unresolved57+=1
        self.acks+=1
        self.observed+=1
        self.previous_ack_tick=tick
        self.record('no-target61' if hidden else 'unverified-primary61',owner=self.phase57,seq=pic['seq'],
                    matches_start=matches,primary=lcd['lcd_rgb'],no_target=getattr(self,'notarget61',None),proof=map_proof,
                    retired=pic['released'], releases=self.uart.output.count(b'O61 release'))
        return True

    def transition57(self):
        if self.phase57 in ('fm','dmb'):
            # Compare the actual composite against the primary-only image without
            # ever touching the guest's registers. No screenshots retained.
            layer = copy(self.display)
            layer.uyvy = []
            def digest(d):
                _, rgb = d.capture_rgb(self.cpu.mem_read,self.contains_ram)
                return sha256(rgb[-1152000:]).hexdigest() if rgb else None
            primary=digest(layer)
            _, rgb=self.display.capture_rgb(self.cpu.mem_read,self.contains_ram)
            lcd=sha256(rgb[-1152000:]).hexdigest() if rgb else None
            self.base_fm74 = primary
            self.record('layers', primary=primary, lcd=lcd)
            # Like FM, check ownership before the generic stock-screen matcher.
            # A single previous base is never a DMB frame. Require independent
            # stock confirmation at the original NAVI deadline.
            if (self.phase57 == 'dmb' and getattr(self.args, 'stage64', None) == 'late71'
                    and self.args.dmb58 and self.args.interruptions
                    and not getattr(self, 'paint_dmb75', False)
                    and self.rear_camera.started is None and self.notarget61
                    and getattr(self, 'primary_epoch61', None) == self.starts
                    and primary and primary == lcd == self.primary61
                    and self.trace_primary61()):
                self.paint_dmb75 = True
                return True
            if (self.phase57=='fm' and getattr(self,'fm_cycle67',False)
                    and getattr(self,'rows68',None) and primary==lcd and rgb):
                from oasis68_planes import lines, finish
                if self.fm_body(rgb):
                    finish(self,rgb)
                elif len(self.pending68)<4:
                    from oasis68_planes import fm_strip
                    self.pending68.append((self.observed+1,lines(rgb)))
                    self.fm_strips72[self.observed+1]=fm_strip(rgb)
                    # The generic FM branch consumes unknown frames before
                    # trace_primary61 can prove a no-target handoff. Check
                    # only the current epoch's previously recorded base.
                    if (self.primary_handoff73(primary, lcd)
                            and self.trace_primary61()):
                        self.paint_pending73 = True
                        return True
        return super().transition57() or self.trace_primary61()

    def primary_handoff73(self, primary, lcd):
        return (self.phase57 == 'fm' and getattr(self, 'fm_cycle67', False)
                and self.rear_camera.started is None
                and getattr(self, 'notarget61', False)
                and getattr(self, 'primary_epoch61', None) == self.starts
                and bool(primary) and primary == lcd == getattr(self, 'primary61', None))


def config80(phone):
    """GET_CONFIGURATION on the enrolled normal handset before the long PC boot."""
    from i30_receiver.usb_pc import TransportError
    try:
        candidate, = phone.backend.devices()
        if (candidate.vendor,candidate.product)!=(0x04e8,0x6860) or candidate.mass_storage:
            raise ValueError('normal phone required for configuration check')
        raw=phone.backend.get_device(candidate)
        try:
            cfg=phone.backend.active_configuration(raw)
            if raw.bDeviceClass==9 or any(i.bInterfaceClass in (8,9) for i in cfg):
                raise ValueError('unexpected storage or hub function')
        finally:
            phone.backend.dispose(raw)
    except TransportError as exc:
        if (getattr(exc.__cause__, 'backend_error_code', None)==-3 or
                getattr(exc.__cause__, 'errno', None)==13):
            raise ValueError('Samsung configuration inaccessible before AOA. Check host USB ownership, including idle ADB.') from exc
        raise
    finally:
        phone.seen_samsung=False  # A subsequent mode change still requires fresh enrolment.


def launch(args, card, tmp, log):
    phone = g.Samsung(args.samsung_port)
    try:
        phone.require_normal()
        if args.stage64=='late71':
            config80(phone)
        bulk = Bulk(phone)
        tx = watch_tx(phone)
        args.metrics.watch(phone)
        from oasis59_flow import follow, gap_summary
        flow = follow(phone,args.metrics.wire,tx)
        if args.stage64:
            args.stages64.watch(phone)
        if args.probe60:
            from oasis60_pipe import Fragments, Lookahead
            from collections import Counter
            phone.controller.short_observer60=Counter()
            phone.controller.observe_only60=args.stock_in60
            video60=Fragments()
            def observe68(channel, flags):
                video60.header(channel, flags)
                if args.stage64 and channel == 3 and flags & 8:
                    # Wire includes the 4-byte message total on FIRST without LAST.
                    size = args.metrics.wire.left - (4 if flags & 3 == 1 else 0)
                    args.stages64.add(95, 3, video60.metrics['n'], size*4 + (flags & 3))
            args.metrics.wire.header_observer=observe68
            pipe=Lookahead(phone,args.ahead60) if args.ahead60 else None
        run = Fusion(g.ROM.read_bytes(),card,v.IgnoreViewerMessages(),SimpleQueue(),Event(),Event(),
            tmp/'trial',phone_port=phone,display_mode=2,auto_calibrate=True,
            assist_navi_start=True,assist_touch_calibration=True,usb_clock_units=64000000,
            virtual_bluetooth=True,virtual_radio=True,virtual_dmb=True,dmb_connected=False,virtual_camera=True)
        if args.ddi76:
            from oasis76_ddi import attach
            attach(run, args.output)
        run.tx58 = tx
        run.monitor(args,log)
        if args.controls:
            from oasis49_live import Controls
            run.operator58 = Controls(args.output/'controls')
        if args.inspect_dmb:
            run.stock_dmb58=run.inspect_dmb59
        if args.stage64 in ('ring66','ringbase66','admit68','peer70','split70','late71'):
            run.sync67 = args.stages64
        run.monitor = args.metrics
        run.monitor.clock = run.clock_ticks
        g.install_phone_event_guard(run)
        g.install_test_filetime(run,guest_hz=v.GUEST_TICKS_PER_SECOND,observer=run.observe)
        attach_playback(run,v.GUEST_TICKS_PER_SECOND)
        run.attach_dsp(args)
        if args.stage64 == 'late71':
            import oasis72_owner
            oasis72_owner.attach(run)
        if args.independent_dsp:
            run.options.worker69_origin = args.stages64.origin
            run.options.worker69_spans = []
        try:
            run.stock_renderer = v.GuestGL(run,g.lab.NAV)
            try:
                result = run.run_window(950+20*args.frames)
            finally:
                run.stock_renderer.close()
                if args.probe60:
                    if pipe:
                        pipe.stop()
                    print('probe60',dict(video=dict(video60.metrics),hcd=dict(phone.controller.short_observer60),
                                         depth=args.ahead60,pipe=dict(pipe.metrics) if pipe else {}),flush=True)
                u = run.uart.output
                print('diagnostics58', {k:u.count(k.encode()) for k in
                    ('FAULT:', 'FF10:', 'F58 wait IDR','OASIS38','i30 CE audio route: Android Auto USB.',
                     'Entering software fallback.', 'F58 X start','F58 D start')},flush=True)
                if args.idle62:
                    flow.update(quiet_ping=u.count(b'O62 quiet ping'),quiet_echo=u.count(b'O62 quiet echo'))
                if args.product61:
                    flow.update(status_sw=u.count(b'O61 SW visible'),status_dsp=u.count(b'O61 DSP visible'),
                                status_release=u.count(b'O61 release'),no_target=u.count(b'O61 DSP no target'),
                                lost_target=u.count(b'O61 lost target'))
                flow.update(read_calls=args.metrics.wire.read_calls,full512=args.metrics.wire.full512,
                            large=args.metrics.wire.large_reads,tx_music=tx.counts[4],
                            destroyed=u.count(v.MANUAL_DESTROYED),listener=u.count(v.LISTENER_STOPPED),
                            goodbye_sent=u.count(b'OASIS local GOODBYE sent.'),
                            goodbyes=u.count(b'OASIS authenticated GOODBYE reply.'),
                            rx_failure=u.count(b'could not receive a protected AAP message'),
                            poll_failure=u.count(b'USB receive interrupted by projection output failure'),
                            tx_video=tx.counts[3],rx_video=args.metrics.wire.counts[3])
                if args.stage64:
                    flow['cancel_failure64']=u.count(b'O64 IN cancellation failed.')
                    args.stages64.save(args.output)
                print('flow59',dict(flow),flush=True)
                if args.probe60:
                    print('gap63',gap_summary(flow,video60.metrics) if not args.metrics.wire.failed
                          else {'resume':'unknown'},flush=True)
                print('tx58', dict(tx.counts), tx.failed, tx.left, dict(bulk.stats),flush=True)
                print('stats58',dict(args.metrics.stats),flush=True)
                args.metrics.finish()
        finally:
            run.close_dsp()
            if args.independent_dsp:
                import json
                with (args.output/'worker69.json').open('x') as out:
                    json.dump(run.options.worker69_spans, out)
        # Write only after the last worker has stopped. The LCD observer can
        # legitimately miss a publication during a focus transition.
        from oasis78_returns import save
        save(args.output,run.options.surface,run.options.pictures)
        run.record('end',reason=run.reason,stop=result['stop'],released=run.released,sw=run.sw58,
                   irq26=run.irq_counts.get(26,0),received=run.received,
                   acknowledged=run.acknowledged,retired=run.options.surface.retired)
        assert run.released
        if args.stage64:
            assert not flow['cancel_failure64'], 'uncertain IN buffer quarantined'
            assert not args.stages64.dropped, 'incomplete PC timing trace'
        assert not run.unresolved57, 'unverified display during handoff'
        assert not hasattr(run, 'pending74'), 'unconfirmed camera DMA'
        assert not getattr(run, 'paint_dmb75', False), 'incomplete DMB paint'
        assert not getattr(run, 'paint_pending73', False), 'incomplete FM paint'
        if args.manual_exit:
            assert run.reason=='authenticated local exit' and run.verified>=4
            assert not tx.failed and not tx.left and not bulk.stats['write_failed']
            assert not args.metrics.stats['video_ack_failed'] and not args.metrics.stats['music_ack_failed']
        elif args.after_music:
            assert run.reason=='cycle' and args.metrics.stats['lc_frames']>=args.after_music
            assert run.starts==3, 'additional START: assisted run, not an automatic cycle'
        else:
            assert run.reason=='target' and run.verified==args.frames
        assert result['stop']!='guest_error' and run.received==run.acknowledged
        assert run.observed==run.options.surface.retired==len(run.options.pictures)
        assert args.metrics.bound and not args.metrics.wire.failed
        if args.guide60:
            s=args.metrics.stats
            assert s.get('advertised')==0 and s['rx_ch6'] and not s['rx_ch4']
            assert not s['music_data'] and not args.metrics.wire.counts[4] and not tx.counts[4]
        if args.interruptions:
            if args.manual_exit:
                assert run.verified>=max(run.aa57_count,run.epoch_base58)+4
            assert run.phase57=='return' and run.verified>run.aa57_count
            assert (run.dmb_verified58 if args.dmb58 else run.fm_verified57) and not run.unresolved57
        if args.sw_control75:
            assert run.sw58 >= 4 and not run.observed and not run.options.pictures
        if args.swap:
            assert run.sw58 and run.observed and run.starts >= 3
    finally:
        phone.shutdown()
        if args.controls:
            for name in ('lcd.png','lcd.tmp'):
                (args.output/'controls'/name).unlink(missing_ok=True)


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--preflight',action='store_true')
    group.add_argument('--samsung',action='store_true')
    parser.add_argument('--name', required=True)
    parser.add_argument('--first',choices=['sw','dsp'],default='sw')
    parser.add_argument('--swap',action='store_true')
    parser.add_argument('--controls',action='store_true',help='local operator actions during the trial')
    parser.add_argument('--interruptions',action='store_true')
    parser.add_argument('--enhanced',action='store_true',help='add Home, AV and BT only to this COW image')
    parser.add_argument('--prompt59',action='store_true',help='return59 plus ordered PCM guidance bursts')
    parser.add_argument('--return59',action='store_true',help='completed WaveOut recheck with original USB framing')
    parser.add_argument('--reclaim59',action='store_true',help='tail59 plus completed WaveOut header recheck')
    parser.add_argument('--tail59',action='store_true',help='use bounded final-packet aggregation on music and guidance')
    parser.add_argument('--trace-stall',action='store_true',help='instrument WaveOut recovery and mixer errors')
    parser.add_argument('--dmb',dest='dmb58',action='store_true',help='use stock no-signal DMB instead of FM')
    parser.add_argument('--frames',type=int,default=12)
    parser.add_argument('--after-music',type=int,default=0,
                        help='start stock interruptions after N decoded blocks and nonzero WaveOut')
    parser.add_argument('--manual-exit',action='store_true',help='require local GOODBYE and authenticated reply before release')
    parser.add_argument('--inspect-dmb',action='store_true',help='local source screenshots for manual review')
    parser.add_argument('--guide60',action='store_true',help='omit media service while retaining PCM guidance')
    parser.add_argument('--stock-in60',action='store_true',help='observe stock HCD without the PC short-IN redirect')
    parser.add_argument('--probe60',action='store_true',help='video boundary probe, separate local outputs')
    parser.add_argument('--ahead60',type=int,default=0,help='optional PC host FIFO depth, in 512-byte transfers')
    parser.add_argument('--stage64',choices=('wave1','null1','overlap1','base1','note65a','work65b','note65base','both65','pump65','edge65b','publish66','basic66','flow66','flowbase66','ring66','ringbase66','admit68','peer70','split70','late71'),help='strict PC profile with per-request timing')
    parser.add_argument('--idle62',action='store_true',help='PC only: check idle stock focus with an authenticated AAP ping')
    parser.add_argument('--product61',choices=('base','home60','home61','home62','home63'),
                        help='isolated COW branch, base never loads the enhanced overlay')
    parser.add_argument('--trace-primary61',action='store_true',
                        help='retain failed LCD verdict, observe shutdown on fully retired primary-only frames')
    parser.add_argument('--independent69', dest='independent_dsp', action='store_true',
                        help='PC only: shadow-memory DSP worker with host timing')
    group79 = parser.add_mutually_exclusive_group()
    group79.add_argument('--pack79', action='store_true',
                         help='PC only: alternate pinned PCM packer on lc78')
    group79.add_argument('--sat84', action='store_true', help='PC only, A8 saturating integer AAC')
    group79.add_argument('--integer82', choices=('arm1136jf-s','a8base'),
                         help='PC only: integer AAC with pinned ARM support libraries')
    group79.add_argument('--planes81', action='store_true',
                         help='isolated PC late71: planar fixed-point AAC clip loop')
    group79.add_argument('--clip79', action='store_true',
                         help='PC only: packed output and bounded scalar clipping on lc78')
    parser.add_argument('--join85', action='store_true', help='PC38 rear81 + media and camera guard, preflight only')
    parser.add_argument('--borrow85', action='store_true', help='PC preflight: no speculative IN without event; paired84 selects BT85')
    parser.add_argument('--poll86', action='store_true', help='PC preflight: isolated destination for polled USB IN')
    parser.add_argument('--setup86', action='store_true', help='PC preflight: isolate setup and version requests')
    parser.add_argument('--fence87', action='store_true', help='PC preflight: stop after uncertain notified USB cancellation')
    parser.add_argument('--open87', action='store_true', help='PC preflight: verify AAC ownership again after open')
    parser.add_argument('--post86', action='store_true', help='PC39 navigation ownership, offline combined preflight')
    parser.add_argument('--expose87', action='store_true', help='PC42 map child and media history, offline combined preflight')
    parser.add_argument('--menupaint87', action='store_true', help='PC44 native menu redraw check, offline only')
    parser.add_argument('--paired84', action='store_true', help='offline enhanced 31 with sat84')
    parser.add_argument('--paired83', action='store_true', help='PC enhanced 30 with guarded resume and borrow83')
    parser.add_argument('--borrow83', action='store_true', help='PC only: retain a retired batch until its suffix is consumed')
    parser.add_argument('--prefix81', action='store_true', help='PC only: avoid a redundant IN prefix copy')
    parser.add_argument('--lc78', action='store_true',
                        help='pinned late71 USB music with bounded AAC job and Wave observer')
    parser.add_argument('--gain74', action='store_true',
                        help='PC guidance-only A2DP comparison, reply GAIN to a full gain request')
    parser.add_argument('--guide73', action='store_true',
                        help='late71 PC worker with USB media omitted and PCM guidance retained')
    parser.add_argument('--sw-control75', action='store_true',
                        help='fixed SW control for the same enrolled guide73 DLL')
    parser.add_argument('--samsung-port', choices=('1-1','1-2'), default='1-1')
    parser.add_argument('--ddi76', action='store_true', help='observe .061 display allocations on PC only')
    args = parser.parse_args()
    if (args.pack79 or args.clip79 or args.planes81 or args.integer82) and not args.lc78:
        parser.error('pack79/clip79/planes81/integer82 require --lc78')
    if args.fence87 and not (args.preflight and args.setup86):
        parser.error('fence87 requires offline setup86 preflight')
    if args.open87 and not args.fence87:
        parser.error('open87 requires offline fence87 preflight')
    if args.expose87 and not (args.preflight and args.post86 and args.fence87):
        parser.error('expose87 requires offline post86 + fence87 preflight')
    if args.menupaint87 and not (args.expose87 and args.open87):
        parser.error('menupaint87 requires offline expose87 + open87 preflight')
    if args.setup86 and not (args.preflight and args.poll86):
        parser.error('setup86 requires offline poll86 preflight')
    if args.poll86 and not (args.preflight and args.borrow85):
        parser.error('poll86 requires an offline borrow85 preflight')
    if args.post86 and not (args.preflight and args.enhanced and args.join85 and args.poll86):
        parser.error('post86 requires enhanced offline poll86 + join85')
    if args.join85 and not (args.preflight and args.borrow85 and args.paired84):
        parser.error('join85 requires offline enhanced borrow85')
    if args.borrow85 and not (args.preflight and args.sat84 and not args.paired83):
        parser.error('borrow85 requires separate offline sat84 preflight')
    if args.sat84 and not (args.lc78 and args.borrow83 and args.independent_dsp and
                           (args.paired84 or args.product61=='base')):
        parser.error('sat84 requires lc78, borrow83 and independent DSP on base or paired84')
    if args.paired84 and not (args.preflight and args.sat84 and args.product61=='home63' and not args.idle62):
        parser.error('paired84 requires enhanced sat84 preflight')
    if args.paired83 and not (args.preflight and args.borrow83 and args.product61=='home63' and
                              args.integer82=='a8base' and args.independent_dsp and not args.idle62):
        parser.error('paired83 requires enhanced PC DSP preflight with borrow83, home63 and A8')
    if args.borrow83 and not args.prefix81:
        parser.error('borrow83 requires --prefix81')
    if args.prefix81 and not args.lc78:
        parser.error('prefix81 requires --lc78')
    if args.lc78 and (args.stage64 != 'late71' or args.guide73 or args.guide60):
        parser.error('lc78 needs late71 with USB music')
    if args.ddi76 and args.stage64 != 'late71':
        parser.error('DDI tracing requires the pinned late71 PC trial')
    if args.sw_control75 and (not args.guide73 or args.independent_dsp or args.first != 'sw'
                              or args.gain74 or args.swap or args.interruptions or args.dmb58):
        parser.error('SW control requires fixed SW with unmodified guide73 focus')
    if args.gain74 and not args.guide73:
        parser.error('gain74 requires --guide73')
    if args.guide73 and (args.stage64 != 'late71' or not (args.independent_dsp or args.sw_control75)
                         or args.guide60 or args.after_music):
        parser.error('guide73 requires independent late71 without a USB music target')
    if args.independent_dsp and (args.stage64 not in ('admit68','peer70','split70','late71') or args.first != 'dsp' or args.swap or args.dmb58):
        parser.error('independent69 requires fixed DSP on admit68, peer70, split70 or late71')
    if args.stage64:
        base64=args.stage64 in ('base1','note65base','basic66','flowbase66','ringbase66','admit68','peer70','split70','late71')
        if (args.ahead60 or args.stock_in60 or args.guide60 or not args.trace_primary61
                or (not (args.paired83 or args.paired84) and (args.product61!='base' if base64 else not args.idle62))):
            parser.error('stage64 needs direct PC USB, primary trace and matching base or idle62')
    if args.idle62 and args.product61 not in ('home62','home63'):
        parser.error('idle62 requires enhanced home62 or home63')
    if args.product61 in ('home62','home63') and (not args.trace_primary61 or args.swap or args.interruptions or args.dmb58):
        parser.error('home62/63 requires --trace-primary61 and manual controls, no uncalibrated stock screen references')
    if args.trace_primary61 and (args.product61 not in ('home61','base','home62','home63') or not args.manual_exit):
        parser.error('trace-primary61 requires status61 and manual exit')
    if args.product61:
        if args.guide60 and args.product61!='home60':
            parser.error('guide60 is a home60 control, not the status61 runtime')
        if args.enhanced != (args.product61 != 'base') or not args.prompt59 or not args.probe60:
            parser.error('product61 requires --prompt59 --probe60 and --enhanced only for home variants')
    if args.guide60 and (not args.probe60 or not args.prompt59 or args.after_music):
        parser.error('guide60 needs probe60, prompt59 and no USB music requirement')
    if args.stock_in60 and not args.probe60:
        parser.error('stock-in60 requires probe60')
    if args.ahead60 and (not args.probe60 or not 1<=args.ahead60<=256):
        parser.error('host queue requires --probe60 and 1..256 packets')
    if args.inspect_dmb and not (args.controls and args.dmb58 and args.enhanced):
        parser.error('private DMB inspection requires enhanced DMB with controls')
    if args.manual_exit:
        if args.after_music or not args.controls:
            parser.error('manual exit requires controls and cannot replace an after-music target')
        args.frames=512
    if args.after_music:
        if not args.controls or not 32<=args.after_music<=1024:
            parser.error('requires --controls and 32..1024 blocks')
        args.interruptions=True
        args.frames=512
    if args.swap or args.dmb58:
        args.interruptions=True
    if (not args.name.isascii() or not args.name.isalnum()
            or not (12 if args.interruptions else 2)<=args.frames<=512):
        parser.error('alphanumeric name and valid frame target required')
    if sum((args.tail59,args.trace_stall,args.reclaim59,args.return59,args.prompt59))>1:
        parser.error('choose one pinned transport')
    if args.samsung and (args.tail59 or args.reclaim59):
        parser.error("tail aggregation stalled before first IDR; preflight only")
    if args.prompt59:
        ROOT=g.WORK/'astra59'
        del PINS[BUILD/'i30usb.dll']
        PINS[ROOT/'prompt'/BUILD.relative_to(g.WORK/'astra58/pc3')/'i30usb.dll'] = (
            '260ac108726d31a10a5cd8183af841fc2ed5b2fe151d0f96d056091f27ecfc6f')
    elif args.return59:
        ROOT=g.WORK/'astra59'
        del PINS[BUILD/'i30usb.dll']
        PINS[ROOT/'return59'/BUILD.relative_to(g.WORK/'astra58/pc3')/'i30usb.dll'] = (
            'f88695e20790837471d1d508530e8203cb352ec1bf95d19743adde04c61419ac')
    elif args.reclaim59:
        ROOT=g.WORK/'astra59'
        del PINS[BUILD/'i30usb.dll']
        PINS[ROOT/'one'/BUILD.relative_to(g.WORK/'astra58/pc3')/'i30usb.dll'] = (
            '0eed1ad8486180ddc586dbe552b6e6184eb3b87f607c82d1ec231693935fe018')
    elif args.tail59:
        ROOT=g.WORK/'astra59'
        del PINS[BUILD/'i30usb.dll']
        PINS[ROOT/'tail'/BUILD.relative_to(g.WORK/'astra58/pc3')/'i30usb.dll'] = (
            '0d7ea4db476dd6160f58332603f9af4f5b0ed1fd9e275c71c9015bd4908d6993')
    elif args.trace_stall:
        del PINS[BUILD/'i30usb.dll']
        PINS[ROOT/'pcTrace'/BUILD.relative_to(ROOT/'pc3')/'i30usb.dll'] = (
            '19711f60518d60a6187c215b992ed8a05c0e161653d9f681e8f1a70a1d09dab2')
    if args.enhanced:
        from oasis59_product import fm, dmb
        ROOT=g.WORK/'astra59'
        Fusion.fm_body=staticmethod(fm)
        Fusion.stock_dmb58=staticmethod(dmb)
    if args.guide60:
        old=g.WORK/'astra59/prompt'/BUILD.relative_to(g.WORK/'astra58/pc3')/'i30usb.dll'
        del PINS[old]
        PINS[g.WORK/'astra60/guide'/BUILD.relative_to(g.WORK/'astra58/pc3')/'i30usb.dll']=(
            '0d8d4a5b70110940dea34bdbca6fbac2b49278516bcb81ee5965eff8868320f7')
    if args.probe60:
        ROOT=g.WORK/'astra60'
    if args.product61:
        ROOT=g.WORK/'astra61'
        if args.product61 in ('base','home61') and not args.guide60:
            profile=BUILD.relative_to(g.WORK/'astra58/pc3')/'i30usb.dll'
            del PINS[g.WORK/'astra59/prompt'/profile]
            if args.trace_primary61:
                PINS[ROOT/'visible'/profile]='355ce1a8ddf8a7d1571ae0f5aa137303fde7e10512db2ada8082f80cadc33a5a'
            else:
                PINS[ROOT/'status1'/profile]='41da60060a58c18b698ca7846c1a6b7d5719264c2caa3f9b30e3d8cbd1588d98'
        if args.product61 in ('home62','home63'):
            ROOT=g.WORK/'astra62'
            for name,digest in [('i30usb.dll','355ce1a8ddf8a7d1571ae0f5aa137303fde7e10512db2ada8082f80cadc33a5a'),
                                ('i30nav.dll','5823a7d2d2af3e3254c329469586e5467f513c162d695fbb8c7da0ddc9690b4b')]:
                old=next(p for p in PINS if p.name==name)
                del PINS[old]
                if args.idle62 and name=='i30usb.dll':
                    digest='79fd31d1408219801dd7ff28430975c252d59579be6483f7d053b2b01e1462fd'
                PINS[ROOT/('idle1' if args.idle62 else 'route1')/BUILD.relative_to(g.WORK/'astra58/pc3')/name]=digest
    if args.stage64:
        old=next(p for p in PINS if p.name=='i30usb.dll')
        del PINS[old]
        pins64={'late71':'c79157ff56bbdf6746474ce6aaf06182930f8cb3757a9be6b741d503dc91d912',
                'split70':'f90a5efb04fc880275d50c6e2058980c58f796b732a937dfad1f13b9a5d713ed',
                'peer70':'2e75b19090ac67cafa74002cf86643366862d5d6217091059bff8b41339eccf3',
                'admit68':'5490802fe9c9093dc415c3c05b7977408f6bde2ecbcd4603a733605653e31617',
                'ringbase66':'fae84b1cd0b65b984141568076041ad168a087b8cfc3830cfb46a4d24a3b1a3a',
                'ring66':'54ec6e33e1e44510c6fca9bb23cb64f6651baa07395dbae7422d840bb6f1dbc2',
                'flowbase66':'49828737ed5ad347b4cbe08089261a01f826771ca9cf33d5f0f1a852c01b528f',
                'flow66':'4be315d007cc5feec1569394f7dd8c339e8359dc80d6af341f44bca6c04e693b',
                'basic66':'747a7cc373443d45bcd8b0ed2165c573252c5790d5b6799e110e42e050154fc4',
                'publish66':'c5ddc2cea525d1b6353095d6190476595d9fb54800dc9ad8549ec934a52bd087',
                'edge65b':'d7118b95d0d46da7cdfb3acc1581118f046b9d0ee18890d749aa6184c00a46db',
                'pump65':'819a0e5cf100acdfb9d68d0c32d0bd2c7b9a11d6606d507497f01aa05d38e377',
                'both65':'b018e7df3ff78897bbe9ce3b4a2f4e2961a68345476948d463773986e393a1dd',
                'note65base':'81a14e5b1ea0f5b7ebd94ef5adf36f7cfd8141151c279a9112c61c9597a4690c',
                'work65b':'f65300dbdd3f9afdf001db74741cfbc8a313542d2bd06cb367e294770735a1e0',
                'note65a':'3e2955b3afb68caff1d326a71b97ea6e4fc68313367e323f826dfdc127385cc7',
                'base1':'3738ede675b06ff95dffafb381cbad075911063fe3799ccd5a4121cba940b51c',
                'overlap1':'ee4c9a3273db61805ce30f768fb28060b19cd21f1c3e5ee4fe7e62a6b99c9d33',
                'null1':'2b8290fdb21180e7d90a2fc2aa7950097a9415289ce2e373900625f8b61e9cce',
                'wave1':'d8709a30bbe9e504111d19a3fd36a38119584a7ff98affc410bfbf8a674078c1'}
        if args.borrow85:
            profile=('astra87/open' if args.open87 else 'astra87/fence' if args.fence87 else 'astra86/setup' if args.setup86
                     else 'astra86/poll' if args.poll86 else 'astra85/borrow')
            folder=g.WORK/profile/BUILD.relative_to(g.WORK/'astra58/pc3')
            if args.paired84:
                del PINS[next(p for p in PINS if p.name=='i30nav.dll')]
                PINS[folder/'i30nav.dll']='771c9d6724dcf84c20b1ef59f967edbe54ddcd560192a368bffe78314f639d04'
            PINS[folder/'i30usb.dll']=('c1e27445dce0909368e016ede558fccddccd9a33c38fbd77dd34f7c47e578a0f'
                    if args.open87 else '31b9a295bde59ded300674ff6902428440dc62533996f95d7f9285de69bc5305'
                    if args.fence87 else '8851f94a2c02504a4e5f8503ed766c9ba128aee9eccb9a325435124e67203498'
                    if args.setup86 else 'ef4c9b5be6b694df5e7cc52b4b13eba91fc48cfa01b912c66034dd1d02ee8473'
                    if args.poll86 else '1246170a6acf1ae87d1cabe9b0b74f55329bd8fc334f2309ac73b808e4fff67f')
        elif args.paired83 or args.paired84:
            folder=g.WORK/'astra83/exit'/BUILD.relative_to(g.WORK/'astra58/pc3')
            del PINS[next(p for p in PINS if p.name=='i30nav.dll')]
            PINS[folder/'i30nav.dll']='771c9d6724dcf84c20b1ef59f967edbe54ddcd560192a368bffe78314f639d04'
            PINS[folder/'i30usb.dll']='7c43aafecfb7c63ae73f6b7db533034f437145852f8178154d979152dc30dfa8'
        elif args.borrow83:
            PINS[g.WORK/'astra83/borrow'/BUILD.relative_to(g.WORK/'astra58/pc3')/'i30usb.dll'] = (
                '7c43aafecfb7c63ae73f6b7db533034f437145852f8178154d979152dc30dfa8')
        elif args.prefix81:
            PINS[g.WORK/'astra81/prefix'/BUILD.relative_to(g.WORK/'astra58/pc3')/'i30usb.dll'] = (
                '7c4b17a285e5fe64ec8bd166efe220a91a832d96e1bad2cf71d8dae0bf8b1727')
        elif args.lc78:
            PINS[g.WORK/'astra78/lease78'/BUILD.relative_to(g.WORK/'astra58/pc3')/'i30usb.dll'] = (
                '535943a82f9572d05aeeb43e4769e1d22588575473c9facbda84778135d176b8')
        elif args.guide73:
            # Keep the late71 owner checks and the guide60 no-music assertions.
            args.guide60 = True
            folder, digest = (
                ('astra74/gain74', 'f1cd7ffe6a1400020a814fec2ee0c6f0e8590d61b126e227c6de045526204590')
                if args.gain74 else
                ('astra73/guide73', 'fe487e4cd5f6674e7316dcdd753beb0094fe0ecf75b27c3d82b5c630bf6c67bf'))
            PINS[g.WORK/folder/BUILD.relative_to(g.WORK/'astra58/pc3')/'i30usb.dll'] = digest
        else:
            PINS[g.WORK/('astra71' if args.stage64=='late71' else 'astra70' if args.stage64 in ('peer70','split70') else 'astra68' if args.stage64=='admit68' else 'astra64')/args.stage64/BUILD.relative_to(g.WORK/'astra58/pc3')/'i30usb.dll']=pins64[args.stage64]
    if args.pack79 or args.clip79 or args.planes81 or args.integer82 or args.sat84:
        del PINS[g.WORK/'astra50/prepared/i30lc50.dll']
        if args.sat84:
            PINS[g.WORK/'astra84/sat84/i30lc50.dll'] = (
                '05aeb401263fac2bb639cd1502ceccf2bcc1b2fc199de7b12d9c18396f0365c9')
        elif args.integer82:
            PINS[g.WORK/'astra82'/args.integer82/'i30lc50.dll'] = {
                'arm1136jf-s':'c8d30635373c346a5ba6211d4070805a1ba4ee5147d78298f97e238d0a40a7da',
                'a8base':'6b12c439176523181783ea6f36232c95f597828faab820057ac6691ac3654e79'
            }[args.integer82]
        elif args.planes81:
            PINS[g.WORK/'astra81/planes/i30lc50.dll'] = (
                'bf71f3a23b8fa1ceb556eccd28ce155143ce43a2ddd2bb36594b6194cd962292')
        elif args.clip79:
            PINS[g.WORK/'astra79/clip/i30lc50.dll'] = (
                '30d750f2e0813c700d39562d2fe749bcbb3bcca70c77853d7682890190fe9542')
        else:
            PINS[g.WORK/'astra79/i30lc50.dll'] = (
                '48ae4004ed1f1f41e17306ed03c14efe8325877f3858c46b86eefa0ba4c3b2f9')
    g.guest(args, fusion=sys.modules[__name__])

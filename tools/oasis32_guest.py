"""OASIS A004-A008 full virtual AA peer on verified OEM-installed RAM sectors. No USB hardware."""
from hashlib import sha256
import json
import os
from pathlib import Path
import ssl
import argparse
import wave
import math
import struct
from queue import SimpleQueue
from threading import Event

import verify_gd13my_virtual_phone as v
from gd13my_guest_audio import GuestWaveTap, MCBSP_RATE, GuestAudioOutput, GuestAudioSettings, PcmCapture
from gd13my_guest_clock import install_test_filetime
from oasis32_view import Partition, PyFatBytesIOFS, lab, installed, seed, A004_ROOT, ROM


class Streams:
    """Separate accepted driver writes from both modeled DMA destinations."""
    def __init__(self,clock):
        self.clock=clock
        self.events=[]
        self.data={}
        self.rates={}
        self.saf=None

    def open_stream(self,handle,device,fmt,bits):
        if bits==16 and fmt.channels==2:
            self.rates[handle]=fmt.rate

    def control(self,device,handle,message,value):
        if handle in self.rates and len(self.events)<512:
            self.events.append((self.clock(),message,self.rates[handle],0))
    def unsupported_format(self): pass
    def has_stream(self,handle): return handle in self.rates
    def push(self,handle,data):
        if self.saf and self.rates[handle]==44100:
            self.saf.write(data)
        key=('wave',self.rates[handle])
        if len(self.events)<512:
            self.events.append((self.clock(),9,self.rates[handle],len(data)))
        if len(self.data.get(key,b''))<8<<20:
            self.data.setdefault(key,bytearray()).extend(data)

    def report(self):
        result={}
        for (name,rate),data in self.data.items():
            # 10 ms analysis with 50% overlap. Seek simultaneous 400 and
            # 1200 Hz on stable windows, rejecting boundary leakage.
            n=rate//100
            bases=[[complex(math.cos(i*math.tau*f/rate),math.sin(i*math.tau*f/rate))
                    for i in range(n)] for f in (400,450,1200,800)]
            windows=[]
            for index in range(0,len(data)-n*4+1,(n//2)*4):
                samples=struct.unpack_from('<'+'h'*2*n,data,index)[::2]
                if not any(samples):continue
                values=[round(2*abs(sum(x*y for x,y in zip(samples,z)))/n) for z in bases]
                # Mixed block expected 1000 and 2200 before downstream gain.
                a,b,c,d=values
                if c>50 and .33*c<a<.60*c and d<.13*c:
                    windows.append([index//4,a,c])
            result[name+str(rate)]=dict(bytes=len(data),mixed_windows=len(windows),examples=windows[:4])
        return result


class Dual(v.GearheadStartupPhone):
    """Synthetic phone. Obey one media credit per stream, including navigation."""
    guide_session = 45
    goodbye_sent = goodbye_seen = False

    def __init__(self,ctx,blocks=1):
        super().__init__(ctx,16,30,'request','playback','aa-usb',400)
        self.blocks=blocks
        self.pcm_burst=24//blocks
        self.flow=[]
        self.next_media=0
        self.paced=False
        self.active_rear=False
        self.stopped_by_rear=False
        self.post=None
        self.post_done=False
        self.post_ack=False
        self.guide_acks=0
        self.guide_first=False
        self.guide_busy=False
        self.guide=bytes(8)+v.pcm_bytes(round(2200*math.sin(math.tau*1200*i/16000)) for i in range(320))

    def send(self,code,data=b'',**options):
        # Keep the same number of PCM samples and ACK each complete packet.
        if code==0 and options.get('channel') in (4,6):
            if (self.guide_first and options['channel']==4 and self.pcm_session==36 and
                    self.guide_acks<12//self.blocks):
                assert not self.guide_busy
                self.guide_busy=True
                self.send(0,self.guide,channel=6)
            data=data[:8]+data[8:]*self.blocks
        return super().send(code,data,**options)

    def handle(self,m):
        key=m.channel,m.code
        if key in ((0,19),(4,0x8004),(6,0x8004)):
            self.flow.append((self.clock(),m.channel,m.code,self.pcm_session,self.pcm_remaining,m.payload.hex()))
        if self.active_rear and key==(0,19) and m.payload==bytes([8,3,16,1]):
            assert self.pcm_session==37 and self.playback_restart_ack and not self.pcm_stopped
            self.pcm_due=None
            self.pcm_stopped=self.stopped_by_rear=True
            self.send(0x8002,channel=4)
        if key==(0,16):
            assert self.goodbye_sent and not self.goodbye_seen and not m.payload
            assert self.controller.connected
            self.goodbye_seen=True
            self.steps.append('goodbye-reply')
            return
        if self.post is not None and key==(0,19) and m.payload==bytes([8,6,16,0]):
            # A new request from the phone after rear release. Do not re-open all services.
            assert self.pcm_stopped and self.pcm_session==37, (
                self.pcm_session,self.pcm_remaining,self.guide_acks,self.guide_busy)
            self.pcm_hz=800
            self.pcm_stopped=False
            self.pcm_start_tick=self.clock()
            self.pcm_last_ack_tick=None
            self.start_playback(38)
        elif key==(0,6):
            sdp=v.schema.parse(v.schema.CTL+'ServiceDiscoveryResponse',m.payload)
            advertised={service.id:service for service in sdp.channels}
            self.advertised_channels=sorted(advertised)
            assert set(advertised) in ({1,2,3,4,6},{1,2,3,4,5,6}),self.advertised_channels
            for channel in (4,6):
                assert advertised[channel].media_sink_service.available_type==1
            self.opens=iter([3,1,2,4,6])
            self.discovery=self.input_advertised=True
            self.steps.append('discovery')
            self.startup_audio_sent=v.monotonic(),self.clock()
            self.send(18,bytes([8,1]))
        elif key==(6,self.OPENED):
            assert m.payload==bytes([8,0])
            self.open_next()
        elif key==(4,self.CONFIG):
            assert m.payload==self.SETUP_READY
            self.send(self.SETUP,bytes([8,1]),channel=6)
        elif key==(6,self.CONFIG):
            assert m.payload==self.SETUP_READY
            self.steps.append('playback-setup')
            self.focus_ready()
        elif key==(6,0x8004):
            assert self.guide_busy and m.payload==bytes([8,self.guide_session,16,1])
            self.guide_busy=False
            self.guide_acks+=1
            if self.guide_acks==12//self.blocks:
                self.send(0x8002,channel=6)
        else:
            super().handle(m)
            if self.active_rear and key==(4,0x8004) and self.pcm_session==37 and not self.pcm_remaining:
                # Continue 450 Hz playback, with one credit, until focus loss.
                self.pcm_remaining=1
                self.pcm_due=v.monotonic()+.020
            if key==(4,0x8004) and self.pcm_session==38 and not self.pcm_remaining:
                self.post_ack=True

    def awaiting_pcm(self):
        if self.after_reverse or (self.post is not None and not self.post_done):
            return True
        if self.active_rear and self.pcm_session==37 and self.playback_restart_ack:
            return False
        return super().awaiting_pcm()

    def touch_report(self,event):
        super().touch_report(event)
        if self.post is not None and self.after_reverse and event['action']==1:
            self.after_reverse=self.feedback=False
            self.frames=max(self.frames,self.sent+3)
            self.steps.append('post-touch-up')

    def start_playback(self,session):
        if session==36:
            self.send(0x8001,bytes([8,self.guide_session,16,0]),channel=6)
        super().start_playback(session)

    def pump_playback(self):
        if self.stopped_by_rear and self.pcm_session==37:
            return
        before=self.pcm_remaining
        mixing=self.pcm_session==36 and before and self.guide_acks<12//self.blocks
        # The legacy sender waits 20 ms of host time after each credit.
        # Optionally enforce a lower bound in guest sample time as well.
        if self.paced and before and self.clock()<self.next_media:
            return
        if mixing and self.guide_busy:
            return
        super().pump_playback()
        if self.paced and before>self.pcm_remaining:
            self.next_media=self.clock()+(v.GUEST_TICKS_PER_SECOND*self.blocks+49)//50
        if mixing and not self.guide_first and before>self.pcm_remaining:
            self.guide_busy=True
            self.send(0,self.guide,channel=6)


class AutoProbe(v.NativeIntegrationRun):
    """Check untouched boot, then native menu activation, then a separate manual fallback."""
    menu_tick=None
    escalated=False
    automatic=False
    def publish_frame(self):
        super().publish_frame()
        if self.phone_port.version or self.projection_tap_sent or not self.menu_requested:
            return
        if not self.navigation_ready: return
        now=self.clock_ticks()
        if self.menu_tick is None:
            self.menu_tick=now
        age=(now-self.menu_tick)/v.GUEST_TICKS_PER_SECOND
        if self.strict:
            if age>=120:
                self.capture_evidence('auto-timeout')
                self.closing.set()
            return
        if age>=25 and not self.escalated:
            self.capture_evidence('before-second-menu')
            self.log_milestone('no-auto-after-first-menu')
            self.menu_button.set()
            self.escalated=True
        if age>=55 and not self.automatic:
            self.capture_evidence('before-manual')
            self.log_milestone('manual-fallback')
            self.automatic=True
            self.auto_projection=False
        if age>=100:
            self.closing.set()


class ClockTrial(v.NativeIntegrationRun):
    """Observe the unmodified guest clock. Never install a clock provider."""
    reason=None
    def publish_frame(self):
        recent=self.uart.output[-16384:]
        for msg in (b'guest UTC unavailable or invalid', b'trust CA outside device UTC validity',
                    b'head unit certificate expired at guest UTC',
                    b'head unit certificate is not yet valid at guest UTC',
                    b'identity outside device UTC validity',
                    b'phone certificate rejected at guest UTC',
                    b'device UTC changed or expired during handshake'):
            if b'i30 CE TLS '+msg in recent:
                self.reason=msg.decode()
                self.closing.set()
                return
        if b'i30 CE authenticated service discovery completed.' in recent:
            self.reason='authenticated'
            self.closing.set()
            return
        super().publish_frame()


class ReturnRun(v.NativeIntegrationRun):
    def touches_valid(self, touches, first):
        split=self.phone_port.post
        if split is None:
            return super().touches_valid(touches,first)
        return (super().touches_valid(touches[:split],first) and
                super().touches_valid(touches[split:],False))

    def inspect_projection(self):
        p=self.phone_port
        if self.goodbye and self.stage=='quiesce':
            now=v.monotonic()
            self.next_frame_time=now+.15
            assert p.controller.connected
            if not p.goodbye_sent:
                if p.pongs<p.pings_sent or p.outgoing:
                    assert now<self.detach_deadline, 'phone did not drain before GOODBYE'
                    return
                self.detached_at=len(self.uart.output)
                p.send(15,bytes([8,1]))
                p.goodbye_sent=True
                self.goodbye_limit=now+90
                self.log_milestone('goodbye-with-cable')
            # ce_aa_tls emits DISPLAY_RELEASED only when graceful is false.
            # Require teardown of both the listener and the manual window.
            elif (p.goodbye_seen and v.MANUAL_DESTROYED in self.uart.output[self.detached_at:]
                  and v.LISTENER_STOPPED in self.uart.output[self.detached_at:]):
                self.completed[-1]['display_released']=True
                self.log_milestone('goodbye-and-display-released')
                self.restore_at=now+1.5
                self.stage='map-button'
            elif now>self.goodbye_limit:
                raise TimeoutError('GOODBYE response and display release required')
            return
        before=self.stage
        super().inspect_projection()
        if p.active_rear and before=='touch' and self.stage=='camera':
            assert not p.pcm_stopped and p.pcm_session==37 and p.playback_restart_ack
            self.log_milestone('reverse-during-media',session=p.pcm_session)
        if self.stage!='drain' or self.camera_projection_tick is None or p.post_done:
            return
        if p.post is None:
            p.post=len(p.touches)
            self.log_milestone('return-request',touches=p.post)
            self.contact(self.gestures[0])
            p.send(18,bytes([8,1]))
        pixels=self.projection_pixels()
        # The phone can drain PCM before its touch response is visible.
        # Retain evidence at the failing boundary even if WFI stops guest time.
        progress=(p.acks,len(p.touches),p.pcm_session,p.post_ack,p.pcm_stopped)
        if progress!=getattr(self,'_return_progress',None):
            self._return_progress=progress
            self.log_milestone('return-progress',progress=progress,pixels=pixels,
                               idle_samples=self.idle_pointer_samples,
                               valid=self.touches_valid(p.touches,True))
        post_actions=[e['action'] for e in p.touches[p.post:]]
        if 1 in post_actions[:-1]:
            self.log_milestone('return-extra-input',actions=post_actions)
            self.closing.set()
            return
        if (not p.after_reverse and pixels and all(r>210 and g<35 and b<35 for r,g,b in pixels)
                and p.post_ack and p.pcm_stopped and self.touches_valid(p.touches,True)):
            self.log_milestone('return-red-after-touch-audio-ack',frames=p.acks)
            p.post_done=True
        elif self.clock_ticks()-self.camera_projection_tick>60*v.GUEST_TICKS_PER_SECOND:
            self.log_milestone('return-failed',pixels=pixels,pcm=p.pcm_session,ack=p.post_ack)
            self.closing.set()


def run(out,*,blocks=1,guide_first=False,av=False,waypoints=False,active_rear=False,four=False,paced=False,goodbye=False,auto_bt=False,strict=False,ram_mix=False,ram_wake=False,wake=False,a005=False,a006=False,rear=False,utc=False,ce_clock=False,a008=False,dd_chain=False):
    if dd_chain and (not a008 or ce_clock):
        raise ValueError("installed A008 display trial only")
    if ce_clock and (not (utc or a008) or active_rear or goodbye or auto_bt or paced or blocks!=1 or guide_first):
        raise ValueError('use the dedicated installed clock trial alone')
    if sum((av,a005,a006,rear,utc,a008))>1 or ((av or a005 or a006 or rear or utc or a008) and (wake or ram_wake or ram_mix or four or waypoints)):
        raise ValueError('Installed AV runs cannot substitute executables')
    if waypoints and not four:
        raise ValueError("Waypoint trial requires four-slot trial")
    if four and (not wake or ram_mix or ram_wake or auto_bt):
        raise ValueError("Four-slot RAM trial requires the wake USB snapshot")
    if (blocks not in (1,2,4) or (auto_bt and (blocks!=1 or ram_mix or goodbye or paced or active_rear or guide_first)) or
            ((ram_wake or strict) and not auto_bt) or (wake and (ram_mix or ram_wake))):
        raise ValueError('Incompatible profiles')
    if not __debug__ or lab.disk_usage(lab.WORK).free<10*1024**3:
        raise ValueError('Assertions and free space required')
    parent=lab.WORK/"astra40" if a008 else lab.WORK/"astra35" if utc else lab.WORK/"astra34" if a006 or rear else lab.WORK/'astra33' if a005 else A004_ROOT.parent
    folder=parent/out
    if folder.parent!=parent or folder.resolve()!=folder or not out.startswith('virtual-'):
        raise ValueError('New local scratch directory required')
    folder.mkdir()
    output=folder/('a008' if a008 else 'utc' if utc else 'rear' if rear else 'a006' if a006 else 'a005' if a005 else 'a004')
    v.kernel.VIRTUAL_CPU_UNITS_PER_SECOND=4500000
    journals=installed(wake,av,a005,a006,rear,utc,a008)
    assert lab.file_hash(ROM)=='272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e'
    assert lab.file_hash(lab.CLOCK)=='de47267a41d852c35871f4c6b45e0b4e4789f7e4c1915a2f584126e0540656e5'
    os.environ['GD13MY_CLOCK_DLL']=str(lab.CLOCK)
    v.verify_stock(v.NAVIGATION,lab.NAV.read_bytes())
    with (lab.hold(lab.STOCK,lab.MEDIA,journals),lab.MEDIA.open('rb') as m,lab.STOCK.open('rb') as a,
          v.test_identity(Path('C:/Program Files/Git/usr/bin/openssl.exe')) as (crt,key,ctx)):
        der=ssl.PEM_cert_to_DER_cert(crt.read_text('ascii'))
        credentials={'i30-aare-ca.der':der,'i30-aare-client.pem':crt.read_bytes(),
                     'i30-aare-client-key.pem':key.read_bytes(),
                     'i30-aare-peer-sha256.txt':sha256(der).hexdigest().encode()+b'\r\n'}
        image=v.AppPartitionOverlay(m,a)
        first=lab.DISK_START_LBA
        card=v.ReadOnlyHsMmc(image,first_lba=first,writable_lbas=(first,first+lab.MEDIA.stat().st_size//512))
        card.initial_sectors=seed(image,journals,credentials,not auto_bt,av,a005,a006,rear,utc,a008,dd_chain)
        if auto_bt:
            image.seek(0)
            bounds=lab.disk_partition_ranges(image.read(512))[0]['lba']
            with PyFatBytesIOFS(Partition(image,bounds,card.initial_sectors,True)) as prefs:
                assert not prefs.exists('/i30boot.opt')
                prefs.writebytes('/i30boot.opt',b'1\n')
            with PyFatBytesIOFS(Partition(image,bounds,card.initial_sectors)) as prefs:
                assert prefs.readbytes('/i30boot.opt')==b'1\n'
        if ram_wake:
            wake=(A004_ROOT.parent/'wake32.bin').read_bytes()
            assert sha256(wake).hexdigest()=='1a12e52d085ffe0b050eeccdac6b8b66e96ae5e126c08da776eefa0397928c45'
            target='/Application/uComH_New.exe'
            with PyFatBytesIOFS(Partition(image,bounds,card.initial_sectors,True)) as prefs:
                with prefs.openbin(target,'r+') as f:
                    assert sha256(f.read()).hexdigest()=='c0c4d29636521b4a52acc9c9b2ea35f379017448d94efc15995e9d28fb826aa9'
                    f.seek(0)
                    assert f.write(wake)==len(wake)
            with PyFatBytesIOFS(Partition(image,bounds,card.initial_sectors)) as prefs:
                assert prefs.readbytes(target)==wake
            print('RAM ONLY WAKE',sha256(wake).hexdigest())
        if ram_mix or four:
            # Isolated experiment only. Never count as OEM-installed bytes.
            source,pin=(('mix4-worker','80bc57d91c884b3a40fba98cfcbb93f4cedccc3411f104c75a9c58f59756e895')
                        if four else ('mix3-worker','9fdda94835c222521c896ed9cfed10fe9efaeb705701873415831584c7e44047'))
            dll=(A004_ROOT.parent/source/'i30usb.dll').read_bytes()
            assert sha256(dll).hexdigest()==pin
            image.seek(0)
            bounds=lab.disk_partition_ranges(image.read(512))[0]['lba']
            with PyFatBytesIOFS(Partition(image,bounds,card.initial_sectors,True)) as fs:
                with fs.openbin('/Application/NAVI/i30usb.dll','r+') as stream:
                    assert len(stream.read())==len(dll)
                    stream.seek(0)
                    assert stream.write(dll)==len(dll)
            with PyFatBytesIOFS(Partition(image,bounds,card.initial_sectors)) as fs:
                assert fs.readbytes('/Application/NAVI/i30usb.dll')==dll
            if waypoints:
                nav=(A004_ROOT.parent/'mix5-worker/i30nav.dll').read_bytes()
                assert sha256(nav).hexdigest()=='8bcb50e64b0b2d739f36ead3fd78e542684c15acbfadc2eb5ba0abf21870c399'
                target='/Application/NAVI/i30nav.dll'
                with PyFatBytesIOFS(Partition(image,bounds,card.initial_sectors,True)) as fs:
                    with fs.openbin(target,'r+') as stream:
                        original=stream.read()
                        assert len(original)==len(nav) and sha256(original).hexdigest()=='110f2e6ce07fe35ab54cf10974cbf9e62c065b7c14143604145c39d53ea0cba9'
                        stream.seek(0)
                        assert stream.write(nav)==len(nav)
                with PyFatBytesIOFS(Partition(image,bounds,card.initial_sectors)) as fs:
                    assert fs.readbytes(target)==nav
            print('RAM ONLY '+source,sha256(dll).hexdigest())
        peer=(v.GearheadStartupPhone(ctx,16,30,'request','inactive','stock-bt-compat')
              if auto_bt else Dual(ctx,blocks))
        if not auto_bt:
            peer.paced=paced
            peer.active_rear=active_rear
            peer.guide_first=guide_first
        runner=ClockTrial if ce_clock else AutoProbe if auto_bt else ReturnRun
        machine=runner(ROM.read_bytes(),card,v.IgnoreViewerMessages(),SimpleQueue(),Event(),
            Event(),output,phone_port=peer,auto_calibrate=True,usb_clock_units=64000000,
            virtual_bluetooth=True,virtual_camera=True,virtual_radio=True,virtual_dmb=True,dmb_connected=False,
            cycles=1,camera=True,restore_map=True,min_free_bytes=9<<30,display_mode=2,
            assist_navi_start=True,assist_touch_calibration=True)
        machine.native_menu_touch=(399,401)
        if dd_chain:
            machine.capture_ddraw=True
        machine.auto_projection=auto_bt
        machine.goodbye=goodbye
        if auto_bt:
            machine.strict=strict
            if machine.strict:
                machine.menu_requested=True  # suppress automatic harness NAVIMENU input
                machine.menu_tick=None
        peer.clock=machine.clock_ticks
        if not ce_clock:
            install_test_filetime(machine)
        machine.stock_renderer=v.GuestGL(machine,lab.NAV)
        wav=output.with_suffix('.wav')
        audio=GuestAudioOutput(PcmCapture(wav),GuestAudioSettings(volume=.25,source='dma',capture_only=True),
                               output.with_suffix('.audio.json'))
        trace=Streams(machine.clock_ticks)
        try:
            audio.attach(machine,v.GUEST_TICKS_PER_SECOND)
            GuestWaveTap(machine,trace)
            if a008 and not auto_bt and not ce_clock:
                from oasis40_saf import FillTrace
                trace.saf=FillTrace(machine)
            sink=machine.dma.playback_sink
            def observe(dst,data):
                sink(dst,data)
                key=(hex(dst)+'-',MCBSP_RATE)
                if len(trace.data.get(key,b''))<8<<20:
                    trace.data.setdefault(key,bytearray()).extend(data)
            machine.dma.playback_sink=observe
            machine.audio_output=audio
            machine.micom.media_changed=audio.set_stock_media
            audio.start()
            report=machine.run_window(1500)
        finally:
            audio.close()
            machine.stock_renderer.close()
            machine.flush_serial()
            print(json.dumps(dict(stage=machine.stage,steps=peer.steps,channels=peer.advertised_channels,
                                  wodm=trace.events,flow=getattr(peer,"flow",[]),goodbye=getattr(peer,'goodbye_seen',False),connected=peer.controller.connected,
                                  video=peer.acks,guide=getattr(peer,"guide_acks",0),completed=machine.completed,
                                  media=peer.playback_ack,restarted=peer.playback_restart_ack,
                                  tls=peer.tls.ready,map_returned=machine.map_returned,
                                  error=machine.camera_error,manual=machine.projection_tap_sent),default=str))
        if ce_clock:
            if not machine.reason or report['stop']=='guest_error':
                raise ValueError('no conclusive clock decision')
            lines=[line.decode('ascii','replace') for line in bytes(machine.uart.output).splitlines()
                   if b'i30 CE TLS clock UTC ' in line]
            if machine.reason!='authenticated':
                assert not peer.acks and not peer.playback_ack and not peer.discovery
            print(json.dumps(dict(native_guest_clock=True,reason=machine.reason,utc=lines[-4:])))
            return
        # Stock BT selection may leave the DMA capture unopened.
        tones=None
        if not auto_bt or wav.exists():
            with wave.open(str(wav)) as stream:
                trace.data[('host',stream.getframerate())]=stream.readframes(stream.getnframes())
            tones=v.captured_tones(wav,[400,450,1200,800])
        if trace.saf:
            print(json.dumps(dict(mixer=trace.saf.report())))
        levels = trace.report()
        print(json.dumps(levels))
        print(report['stop'],tones)
        if auto_bt:
            assert peer.tls.ready and not machine.projection_tap_sent and not peer.playback_ack
            assert 6 not in peer.advertised_channels
        else:
            if active_rear:
                assert peer.stopped_by_rear
            if goodbye:
                assert peer.goodbye_seen and peer.controller.connected
            assert peer.post_done and min(tones.values())>0
            if a008:
                for key in ('wave44100', '0x48074008-44100', 'host48000'):
                    assert levels[key]['mixed_windows'] > 0, key
            assert peer.guide_acks==12//blocks and peer.playback_ack and peer.playback_restart_ack
        assert report['stop']!='guest_error' and machine.completed and machine.map_returned
        assert machine.completed[0]['camera_resumed'] and machine.completed[0]['touch_cases_passed']


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('out')
    parser.add_argument('--blocks',type=int,default=1,choices=[1,2,4])
    for option in ('a008','dd-chain','guide-first','ce-clock','utc','rear','a006','a005','av','waypoints','active-rear','four','paced','goodbye','auto-bt','strict','ram-mix','ram-wake','wake'):
        parser.add_argument('--'+option,action='store_true')
    run(**vars(parser.parse_args()))

"""OASIS A004 full virtual AA peer on verified OEM-installed RAM sectors. No USB hardware."""
from hashlib import sha256
import json
import os
from pathlib import Path
import ssl
import sys
import math
from queue import SimpleQueue
from threading import Event

import verify_gd13my_virtual_phone as v
from gd13my_guest_audio import GuestAudioOutput, GuestAudioSettings, PcmCapture
from gd13my_guest_clock import install_test_filetime
from oasis32_view import Partition, PyFatBytesIOFS, lab, installed, seed, A004_ROOT, ROM


class Dual(v.GearheadStartupPhone):
    """Synthetic phone. Obey one media credit per stream, including navigation."""
    guide_session = 45

    def __init__(self,ctx):
        super().__init__(ctx,16,30,'request','playback','aa-usb',400)
        self.post=None
        self.post_done=False
        self.post_ack=False
        self.guide_acks=0
        self.guide_busy=False
        self.guide=bytes(8)+v.pcm_bytes(round(2200*math.sin(math.tau*1200*i/16000)) for i in range(320))

    def handle(self,m):
        key=m.channel,m.code
        if self.post is not None and key==(0,19) and m.payload==bytes([8,6,16,0]):
            # A new request from the phone after rear release. Do not re-open all services.
            assert self.pcm_stopped and self.pcm_session==37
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
            if self.guide_acks==12:
                self.send(0x8002,channel=6)
        else:
            super().handle(m)
            if key==(4,0x8004) and self.pcm_session==38 and not self.pcm_remaining:
                self.post_ack=True

    def awaiting_pcm(self):
        if self.after_reverse or (self.post is not None and not self.post_done):
            return True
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
        before=self.pcm_remaining
        mixing=self.pcm_session==36 and before and self.guide_acks<12
        if mixing and self.guide_busy:
            return
        super().pump_playback()
        if mixing and before>self.pcm_remaining:
            self.guide_busy=True
            self.send(0,self.guide,channel=6)


class ReturnRun(v.NativeIntegrationRun):
    def touches_valid(self, touches, first):
        split=self.phone_port.post
        if split is None:
            return super().touches_valid(touches,first)
        return (super().touches_valid(touches[:split],first) and
                super().touches_valid(touches[split:],False))

    def inspect_projection(self):
        super().inspect_projection()
        p=self.phone_port
        if self.stage!='drain' or self.camera_projection_tick is None or p.post_done:
            return
        if p.post is None:
            p.post=len(p.touches)
            self.log_milestone('return-request',touches=p.post)
            self.contact(self.gestures[0])
            p.send(18,bytes([8,1]))
        pixels=self.projection_pixels()
        if (not p.after_reverse and pixels and all(r>210 and g<35 and b<35 for r,g,b in pixels)
                and p.post_ack and p.pcm_stopped and self.touches_valid(p.touches,True)):
            self.log_milestone('return-red-after-touch-audio-ack',frames=p.acks)
            p.post_done=True
        elif self.clock_ticks()-self.camera_projection_tick>60*v.GUEST_TICKS_PER_SECOND:
            self.log_milestone('return-failed',pixels=pixels,pcm=p.pcm_session,ack=p.post_ack)
            self.closing.set()


def run(out):
    if not __debug__ or lab.disk_usage(lab.WORK).free<10*1024**3:
        raise ValueError('Assertions and free space required')
    folder=A004_ROOT.parent/out
    if folder.parent!=A004_ROOT.parent or folder.resolve()!=folder or not out.startswith('virtual-'):
        raise ValueError('New local scratch directory required')
    folder.mkdir()
    output=folder/'a004'
    v.kernel.VIRTUAL_CPU_UNITS_PER_SECOND=4500000
    journals=installed()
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
        card.initial_sectors=seed(image,journals,credentials,True)
        if out.startswith('virtual-mix3-'):
            # Isolated experiment only. Never count as OEM-installed bytes.
            dll=(A004_ROOT.parent/'mix3-worker/i30usb.dll').read_bytes()
            assert sha256(dll).hexdigest()=='9fdda94835c222521c896ed9cfed10fe9efaeb705701873415831584c7e44047'
            image.seek(0)
            bounds=lab.disk_partition_ranges(image.read(512))[0]['lba']
            with PyFatBytesIOFS(Partition(image,bounds,card.initial_sectors,True)) as fs:
                fs.writebytes('/Application/NAVI/i30usb.dll',dll)
            with PyFatBytesIOFS(Partition(image,bounds,card.initial_sectors)) as fs:
                assert fs.readbytes('/Application/NAVI/i30usb.dll')==dll
            print('RAM ONLY MIX3',sha256(dll).hexdigest())
        peer=Dual(ctx)
        machine=ReturnRun(ROM.read_bytes(),card,v.IgnoreViewerMessages(),SimpleQueue(),Event(),
            Event(),output,phone_port=peer,auto_calibrate=True,usb_clock_units=64000000,
            virtual_bluetooth=True,virtual_camera=True,virtual_radio=True,virtual_dmb=True,dmb_connected=False,
            cycles=1,camera=True,restore_map=True,min_free_bytes=9<<30,display_mode=2,
            assist_navi_start=True,assist_touch_calibration=True)
        machine.native_menu_touch=(399,401)
        peer.clock=machine.clock_ticks
        install_test_filetime(machine)
        machine.stock_renderer=v.GuestGL(machine,lab.NAV)
        wav=output.with_suffix('.wav')
        audio=GuestAudioOutput(PcmCapture(wav),GuestAudioSettings(volume=.25,source='dma',capture_only=True),
                               output.with_suffix('.audio.json'))
        try:
            audio.attach(machine,v.GUEST_TICKS_PER_SECOND)
            machine.audio_output=audio
            machine.micom.media_changed=audio.set_stock_media
            audio.start()
            report=machine.run_window(1500)
        finally:
            audio.close()
            machine.stock_renderer.close()
            machine.flush_serial()
            print(json.dumps(dict(stage=machine.stage,steps=peer.steps,channels=peer.advertised_channels,
                                  video=peer.acks,guide=peer.guide_acks,completed=machine.completed,
                                  media=peer.playback_ack,restarted=peer.playback_restart_ack,
                                  tls=peer.tls.ready,map_returned=machine.map_returned,
                                  error=machine.camera_error,manual=machine.projection_tap_sent),default=str))
        tones=v.captured_tones(wav,[400,450,1200,800])
        print(report['stop'],tones)
        assert peer.post_done and min(tones.values())>0
        assert report['stop']!='guest_error' and machine.completed and machine.map_returned
        assert peer.guide_acks==12 and peer.playback_ack and peer.playback_restart_ack
        assert machine.completed[0]['camera_resumed']


if __name__=='__main__':
    run(sys.argv[1])

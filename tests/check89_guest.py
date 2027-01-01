"""PC .061 SW only. Volatile test identities and a closed virtual composite peer."""
from contextlib import ExitStack
from hashlib import sha256
from time import monotonic,process_time_ns,perf_counter_ns
import json
import os
import sys
import struct
from PIL import Image
from check89_live import (chain,ROOT,lab,ROM,v,Event,SimpleQueue,read_sectors,read_files,
                          mount,PINS,config,PREF)
from check89_identity import bench
from oasis32_guest import Dual,Streams,GuestWaveTap,GuestAudioOutput,GuestAudioSettings,PcmCapture,install_test_filetime
from oasis50_compare import packets,wrap
from i30_receiver.protocol import codec
from oasis88_package import DYNAMIC,SW


AAC=codec('AUDIO_AAC_LC_ADTS')


class Adts(Dual):
    def __init__(self,ctx):
        super().__init__(ctx)
        self.clips=[wrap(bytes(p)) for p in packets()]
        assert len(self.clips)==33 and AAC==4
        self.pcm_burst=len(self.clips)
        self.frames=42
        self.paced=True
        self.ledger=[]
        self.sent_au=0
        self.config_wait=False
        self.config_ack=False

    def start_playback(self,session):
        # One credit for ASC, then one for each AU. Session 37 tests the
        # existing STOP/START path under the same SETUP without a second ASC.
        if session==36:self.config_wait=True
        super().start_playback(session)
        if session==36:
            self.send(1,bytes([0x11,0x90]),channel=4)

    def pump_playback(self):
        if not self.config_wait:
            super().pump_playback()

    def send(self,code,data=b'',**options):
        n=options.get('channel',0)
        if code==self.SETUP and n==4:
            assert data==b'\x08\x01'
            data=bytes([8,AAC])
        if code==0 and n==4:
            pos=self.sent_au%len(self.clips)
            data=struct.pack('>Q',pos*1024*1000000//48000)+self.clips[pos]
            self.sent_au+=1
        if n in (v.VIDEO_CHANNEL,4,6) and code in (0,1,0x8001,0x8002):
            self.ledger.append([self.clock(),'tx',n,code,len(data)])
        super().send(code,data,**options)

    def handle(self,m):
        key=m.channel,m.code
        if key==(0,6):
            sdp=v.schema.parse(v.schema.CTL+'ServiceDiscoveryResponse',m.payload)
            services={s.id:s for s in sdp.channels}
            self.advertised_channels=sorted(services)
            assert set(services) in ({1,2,3,4,6},{1,2,3,4,5,6}),self.advertised_channels
            types=[services[i].media_sink_service.available_type for i in (4,6)]
            assert types==[AAC,1],types
            self.opens=iter([3,1,2,4,6])
            self.discovery=self.input_advertised=True
            self.steps.append('discovery')
            self.startup_audio_sent=monotonic(),self.clock()
            self.send(18,bytes([8,1]))
            return
        if key[1]==0x8004 or key in ((0,19),(0,16)):
            self.ledger.append([self.clock(),'rx',*key,m.payload.hex()])
        if key==(4,0x8004) and self.config_wait:
            assert m.payload==bytes((8,36,16,1)) and not self.sent_au and not self.config_ack
            self.config_wait=False
            self.config_ack=True
            self.pump_playback()
            return
        super().handle(m)


class Traced(Adts):
    """Account only for the closed virtual peer. No extra poll or clock advancement."""
    def __init__(self,ctx):
        from oasis89_wire import Meter
        self.wire=Meter()
        super().__init__(ctx)

    def when(self):
        return self.clock(),perf_counter_ns()

    def send(self,code,data=b'',**options):
        ahead=len(self.outgoing)
        super().send(code,data,**options)
        ch=options.get('channel',0)
        if ch in (3,4,6) and code in (0,1):
            assert not self.guide_first
            self.wire.queued(ch,code,ahead,bytes(self.outgoing[ahead:]),self.when())

    def read(self,address,size):
        data=super().read(address,size)
        if data:self.wire.consume(len(data),self.when())
        return data

    def handle(self,m):
        if m.channel in (3,4,6) and m.code==0x8004:
            self.wire.ack(m.channel,self.when())
        super().handle(m)


class Pilot(Traced):
    def __init__(self,ctx):
        from check89_pilot import clips
        super().__init__(ctx)
        self.probes={i:clips(i) for i in (36,37)}
        self.surfaces=[]

    def start_playback(self,session):
        self.clips=self.probes[session]
        super().start_playback(session)

    def video_ack(self):
        from check89_pilot import snap
        super().video_ack()
        self.surfaces.append(snap(self.machine,self.acks))


class Pending89(Pilot):
    """Hold an idle streaming IN rather than fabricating an empty packet.

    The existing CE controller wakes the request from poll() when data
    becomes available. Do not change version, auth or AAP scheduling.
    """
    idle_requests=0
    paired92=False

    def poll(self):
        # Optional PC workload only. Keep ten of the same 42 AUs for the
        # second track. The normal peer still pumps audio, ping and USB.
        if not (self.paired92 and self.sent>=32 and self.sent_au<=33 and not self.video_paused):
            return super().poll()
        self.video_paused=True
        try:
            return super().poll()
        finally:
            self.video_paused=False

    def read(self,address,size):
        if address==0x81 and size>0 and self.video_started and not self.outgoing:
            from gd13my_musb import UsbTransferPending
            self.idle_requests+=1
            raise UsbTransferPending
        return super().read(address,size)


class Capture89(GuestAudioOutput):
    """Input-side counts by McBSP reset. Only bytes and sample positions, no audio content."""
    guidance117=False
    def destination89(self):
        from gd13my_mmio import OmapSdMa
        return OmapSdMa.MCBSP_GUIDANCE if self.guidance117 else OmapSdMa.MCBSP_TX

    def attach(self,run,timer_hz):
        self.periods=[0]
        super().attach(run,timer_hz)
        assert self.source=='dma'

    def push_mcbsp(self,destination,data):
        if destination==self.destination89():
            assert len(data)%4==0
            self.periods[-1]+=len(data)//4
        super().push_mcbsp(destination,data)

    def abort_mcbsp(self,destination):
        if destination==self.destination89() and self.periods[-1]:
            self.periods.append(0)
        super().abort_mcbsp(destination)

    def snapshot(self):
        data=super().snapshot()
        with self.lock:
            data.update(dma_periods=self.periods.copy(),queued_bytes=sum(len(s.queue) for s in self.streams.values()))
        return data


class Transfers89(Capture89):
    """Trace only the existing synthetic tap before host conversion. No extra RAM reads."""
    def attach(self,run,timer_hz):
        self.events89=[]
        self.data89=bytearray()
        self.tick89=run.clock_ticks
        super().attach(run,timer_hz)

    def push_mcbsp(self,destination,data):
        dma=self.dma
        assert destination==self.destination89() and len(self.data89)+len(data)<=8<<20
        (base,(half,end,start,n,_)),=[(k,v) for k,v in dma.playback.items() if v[-1]==destination]
        off=0 if half is not None else n//2
        assert len(data)==4*(n//2 if not off else n-off)
        # CCR/CLNK/CICR/CSR as stored before signal(), without read callbacks.
        regs=struct.unpack_from('<4I',dma.data,base)
        self.events89.append([self.tick89(),half if not off else end,base,start+4*off,
                              off,len(data)//4,*regs])
        self.data89.extend(data)
        super().push_mcbsp(destination,data)

    def abort_mcbsp(self,destination):
        if destination==self.destination89() and self.periods[-1]:
            assert len(self.events89)<1024
            self.events89.append([self.tick89(),None])
        super().abort_mcbsp(destination)

    def describe89(self,out):
        assert self.data89 and len(self.data89)==4*sum(self.periods)
        with (out/'bus44100.pcm').open('xb') as target:target.write(self.data89)
        return dict(events=self.events89,sha256=sha256(self.data89).hexdigest())


BAD_TIME=b'i30 CE TLS device UTC changed or expired during handshake.'


class Filetime89:
    """Retain only relative FILETIME observations from the validated driver."""
    anchor=None
    def __init__(self):
        self.points=[]

    def sample(self,lr,tick,ns):
        if self.anchor!=lr:return
        if not self.points:
            self.first_ns=ns
            self.first_tick=tick
        elapsed=tick-self.first_tick
        utc_ms=(ns//1000000000-self.first_ns//1000000000)*1000
        row=[elapsed,ns-self.first_ns,utc_ms,utc_ms*32768-elapsed*1000]
        self.points.append(row)
        print('filetime89',len(self.points),*row,flush=True)


class Guest(v.NativeMenuVideoRun):
    log_state=None
    last_preview=0
    finish=None
    exit_seen=False
    next_progress=0
    native_menu_touch=(399,401)

    def inspect_projection(self):
        v.WindowedRun.publish_frame(self)
        p=self.phone_port
        if p.pcm_stopped and p.acks==p.frames and p.guide_acks==12:
            p.quiescing=True
            if not p.goodbye_sent and p.pongs==p.pings_sent and not p.outgoing:
                self.finish=len(self.uart.output)
                p.send(15,bytes([8,1]))
                p.goodbye_sent=True
            if p.goodbye_seen and self.finish is not None:
                tail=self.uart.output[self.finish:]
                if v.MANUAL_DESTROYED in tail and v.LISTENER_STOPPED in tail:
                    self.exit_seen=True
                    self.closing.set()

    def publish_frame(self):
        super().publish_frame()
        t=self.clock_ticks()
        now=monotonic()
        p=self.phone_port
        state=(self.consent_tap_sent,self.navigation_ready,self.projection_tap_sent,
               p.version,p.tls.ready,p.discovery,p.acks,p.sent_au,p.guide_acks,p.goodbye_seen)
        if state!=self.log_state or t>=self.next_progress:
            self.log_state=state
            self.next_progress=t+1000000
            print('state89',t,round(now-self.begin,3),*(int(e) for e in state),flush=True)
        if now-self.last_preview>2 and self.last_frame is not None:
            self.last_preview=now
            header=b'P6\n800 480\n255\n'
            if (self.last_frame_size==(800,480) and self.last_frame.startswith(header)
                    and len(self.last_frame)==len(header)+1152000
                    and getattr(self,'previewed',None)!=self.last_frame):
                target=self.output.parent/'lcd.png'
                try:
                    tmp=target.with_suffix('.tmp')
                    Image.frombytes('RGB',(800,480),self.last_frame[len(header):]).save(tmp,format='PNG')
                    tmp.replace(target)
                    self.previewed=self.last_frame
                except PermissionError:
                    pass
        if not p.discovery and p.tls.ready and BAD_TIME in self.uart.output:
            self.closing.set()  # Terminal rejection, never retry or count a pass.
        if not p.goodbye_sent and b'i30 CE projection rejected AAP channel' in self.uart.output:
            self.closing.set()
        if t>38_000_000 or (t>23_000_000 and not p.discovery):
            self.closing.set()


def overlay(image,js,app,files,dll,art=None,*,renderer=False,host92=None,color=False,packed=False,rows92=False,
            pressure102=None,worker105=False,present109=False,fm49=False,commit123=False,scan127=False,lease141=False,fair144=False,view159=False,route170=False,worker194=False,voice199=None):
    if voice199 is not None and (not __debug__ or voice199 not in ('Fixed','Packet','TraceFixed','TracePacket','TraceRejoinPacket','TraceSlotsPacket','TraceEightPacket','TraceSixteenPacket','Route205Packet','Cadence206Packet') or
            renderer!=64 or worker194 or not route170 or pressure102 or art or host92 or
            not isinstance(image,v.AppPartitionOverlay)):
        raise ValueError('private PC64 split route only')
    if worker194 and (not __debug__ or renderer!=64 or not route170 or pressure102 or art or host92 or
                      not isinstance(image,v.AppPartitionOverlay)):
        raise ValueError('closed PC64 receiver trial only')
    if fair144 and not (lease141 and renderer==56):raise ValueError("isolated serial worker required")
    panel142=lease141 and renderer==63
    if view159 and not (panel142 and not fair144):raise ValueError('private long PC63 trial only')
    large_layout=fair144 or view159
    if lease141 and not scan127:raise ValueError("isolated lease comparison only")
    if scan127 and not commit123:
        raise ValueError('private voice credit test required')
    if commit123 and (worker105!='Worker' or not present109 or pressure102!='bt' or renderer!=(63 if panel142 else 56)):
        raise ValueError('isolated committed guidance only')
    if fm49 and (renderer!=49 or pressure102 is not None or host92 or art or rows92 or worker105 or present109):
        raise ValueError('standalone PC49 FM control required')
    if present109 and (renderer!=(63 if panel142 else 56) or pressure102!='bt' or worker105 not in (False,'Worker','Packed')):
        raise ValueError('requires PC56 serial or verified external worker trial')
    if worker105 and pressure102!='bt':
        raise ValueError('external-music worker requires the dedicated BT RAM overlay')
    if pressure102 is not None:
        if (not __debug__ or pressure102 not in ('bt','usb') or renderer not in (56,58,63) or art is not None or
                (renderer in (58,63) and (pressure102!='bt' or (worker105 and not panel142))) or
                host92 is not None or color or packed or rows92 or not isinstance(image,v.AppPartitionOverlay)):
            raise ValueError('private PC56 or isolated BT settings SW overlay only')
    parts,sectors=read_sectors(image,js)
    with mount(image,parts,sectors,0) as fs:
        assert read_files(fs)==app
    assert sha256(config(image,parts,sectors)).hexdigest()==PREF
    proof=art(image,parts,sectors,app) if art else None
    if renderer:
        from check89_renderer import install
        proof=install(image,parts,sectors,app,profile=renderer)
        assert sha256(config(image,parts,sectors)).hexdigest()==PREF
    prefix='/Application/NAVI/'
    if host92 is not None:
        from host92_video import install
        install(host92,image,parts,sectors,color=color,packed=packed)
        assert sha256(config(image,parts,sectors)).hexdigest()==PREF
    if present109:
        from build92_rows import install as install_present,PRESENT109
        install_present(image,parts,sectors,present109=True)
    if rows92:
        from build92_rows import install as install_rows, ROWS
        assert host92 is not None and color and packed and not renderer and art is None
        nav=prefix+'i30nav.dll'
        install_rows(image,parts,sectors)
    assert set(files)=={'i30-aare-client.der','i30-aare-client-key.pem'}
    dest=prefix+'i30usb.dll'
    with mount(image,parts,sectors,0,True) as fs:
        original=fs.readbytes(dest)
        assert sha256(original).hexdigest()==DYNAMIC[SW/'i30usb.dll']
        if fm49 or renderer in (53,54,55,56,57,58,60,62,63,64):
            from check96_route_extent import grow
            assert isinstance(image,v.AppPartitionOverlay) and proof['extra_sectors']==(5 if fm49 else 8)
            if pressure102 is not None:
                from check102_extent import grow102
                layout141=grow102(fs,dest,dll,original,worker='Fair144' if large_layout else 'Lease141' if lease141 else 'Scan127' if scan127 else 'Commit123' if commit123 else worker105)
            elif voice199 is not None:
                from check199_extent import retain199
                dll,proof['voice199']=retain199(fs,dest,dll,original,voice199)
            elif worker194:
                from check194_extent import retain
                dll,proof['worker194']=retain(fs,dest,dll,original)
            else:
                grow(fs,dest,dll,original,profile=renderer,route170=route170)
        else:
            assert len(original)==len(dll), ('PC image extent',len(original),len(dll))
            # Reuse the allocated chain. Truncation via writebytes on an existing
            # entry can leave pyfatfs pointing at the old, now-free cluster.
            with fs.openbin(dest,'r+') as stream:
                assert stream.write(dll)==len(original)
        for name,item in files.items():
            assert not fs.exists(prefix+name)
            fs.writebytes(prefix+name,item)
    with mount(image,parts,sectors,0) as fs:
        assert fs.readbytes(dest)==dll and all(fs.readbytes(prefix+n)==x for n,x in files.items())
        if lease141:
            from check89_layout import describe,runs
            installed,media=layout141
            entry=fs._get_dir_entry(dest)
            assert entry.filesize==(268800 if large_layout else 268288) and list(fs.fs.get_cluster_chain(entry.get_cluster()))==installed
            assert describe(fs)[0]==media
            proof['lease141']=dict(usb=runs(installed),media=runs(media),preserved=505,
                                   media_clusters=len(media),dll_bytes=entry.filesize)
        if present109:
            assert sha256(fs.readbytes(prefix+'i30nav.dll')).hexdigest()==PRESENT109
        if rows92:
            assert sha256(fs.readbytes(nav)).hexdigest()==ROWS
    with mount(image,parts,sectors,2,True) as fs:
        assert not fs.exists('/i30-aa-neon-bgra.opt') and not fs.exists('/i30-aa-accel.opt')
        marker='/i30-aa-usb-audio.opt'
        if pressure102=='bt' or voice199 is not None:
            if fs.exists(marker):
                assert fs.isfile(marker) and fs.readbytes(marker)==b''
                fs.remove(marker)
            assert not fs.exists(marker)
        else:
            if not fs.exists(marker):fs.writebytes(marker,b'')
            assert fs.isfile(marker)
    image.seek(0)
    return sectors,proof


def main(tag,kind,sample='plain',*,guest=Guest,art=None,home=False,renderer=False,preferences166=None,route170=False,rotations172=False,copy173=False,worker194=False,voice199=None,menu_a011=False):
    tuner_a011=rear_a011=False
    drained=full_mix=wave_only=attach_a011=False
    if menu_a011:
        from check111_controls import Controls,TAGS
        from check_a011_controls import TRIALS,TUNERS,IDLE_R13,REAR_R13,REAR_R14,REAR_R15,R14,R15,PAINT_R13,LAYERS_R13,WARNING_R14,DISPATCH_R14,ATTACH_R13,rejected_clock,R4,R7,R8,R9,R10,R11,R12,R13,DRAINED,MIX,WAVE,receipts,overlay as installed_overlay
        from check178_dmb import Notice,TAG as tuner_prefix
        versions=[v for v,(_,panel,_) in TRIALS.items() if tag==TAGS[64]+panel]
        versions.extend(v for n,v in TUNERS.items() if tag==tuner_prefix+n)
        isolated_clock=tag==TAGS[64]+IDLE_R13
        attach_a011=tag==TAGS[64]+ATTACH_R13
        if attach_a011:
            from check_a011_attach_ce import Attach
            versions.append(R13)
        paint_a011=tag==TAGS[64]+PAINT_R13
        layers_a011=tag==TAGS[64]+LAYERS_R13
        warning_a011=DISPATCH_R14 if tag==TAGS[64]+DISPATCH_R14 else tag==TAGS[64]+WARNING_R14
        rear14=tag==TAGS[64]+REAR_R14
        rear15=tag==TAGS[64]+REAR_R15
        rear_a011=rear15 or rear14 or warning_a011 or paint_a011 or layers_a011 or tag==TAGS[64]+REAR_R13
        if rear_a011:
            if rear15:
                from check_a011_aa_rear import InstalledR15 as Rear
            elif rear14:
                from check_a011_aa_rear import InstalledR14 as Rear
            elif warning_a011==DISPATCH_R14:
                from check_a011_aa_warning import Dispatch as Rear
            elif warning_a011:
                from check_a011_aa_warning import Warning as Rear
            elif layers_a011:
                from check_a011_aa_layers import Layers as Rear
            elif paint_a011:
                from check_a011_aa_paint import Paint as Rear
            else:
                from check_a011_aa_rear import Rear
            versions.append(R15 if rear15 else R14 if rear14 else R13)
        if isolated_clock:versions.append(R13)
        if len(versions)!=1:
            raise ValueError('isolated R4 or R6 through R13 menu trial required')
        version,=versions
        drained=version==DRAINED
        full_mix=version in (MIX,WAVE)
        wave_only=version==WAVE
        PROFILE,NUMBER,TUNER=TRIALS[version]
        if isolated_clock:NUMBER=rejected_clock(ROOT)
        if attach_a011:NUMBER=ATTACH_R13
        if rear_a011:NUMBER=REAR_R15 if rear15 else REAR_R14 if rear14 else DISPATCH_R14 if warning_a011==DISPATCH_R14 else WARNING_R14 if warning_a011 else LAYERS_R13 if layers_a011 else PAINT_R13 if paint_a011 else REAR_R13
        if tag.startswith(tuner_prefix):
            TUNER=tag.removeprefix(tuner_prefix)
            if TUNERS.get(TUNER)!=version:raise ValueError('isolated tuner required')
        tuner_a011=TUNER is not None and tag==tuner_prefix+TUNER and guest is Notice
        panel_a011=tag==TAGS[64]+NUMBER and guest is (Rear if rear_a011 else Attach if attach_a011 else Controls)
        if (not __debug__ or menu_a011 is not True or not worker194 or voice199 is not None or
                preferences166 is not None or not (tuner_a011 or panel_a011) or
                renderer!=64 or not route170 or rotations172 or copy173 or
                kind!='retire' or sample!='stages' or not home or art is not None):
            raise ValueError('isolated R4 or R6 through R13 enhanced controls only')
        receipts(version)
    elif tag.startswith(('mtls89renderTuner137','mtls89renderFooter174x')):
        from check_a011_controls import PANELS,TUNERS
        if (tag.removeprefix('mtls89renderTuner137') in TUNERS or
                tag.removeprefix('mtls89renderFooter174x') in PANELS):
            raise ValueError('reserved R4 or R6 through R13 installed trial tag')
    if voice199 is not None:
        from check199_profile import ExternalHome,Prompt,tag_for,confirm as confirm199
        if (guest is not ExternalHome or worker194 or not route170 or renderer!=64 or
                rotations172 or copy173 or preferences166 is not None or not home or
                kind!='retire' or sample!='stages' or art is not None or
                tag!=tag_for(voice199,tag.rsplit('x',1)[-1])):
            raise ValueError('isolated external PC64 voice trial only')
    if worker194 and (not __debug__ or not route170 or renderer!=64 or rotations172 or copy173):
        raise ValueError('dedicated SW receiver trial required')
    external104=tag.startswith('mtls89renderExternal104')
    route108=tag.startswith('mtls89renderExternal104Route')
    guidance117=tag.startswith('mtls89renderExternal104WaitPresentWorkerVoice')
    refill120=tag.startswith('mtls89renderExternal104WaitPresentWorkerVoiceRefill')
    deep121=tag.startswith('mtls89renderExternal104WaitPresentWorkerVoiceRefillDeep')
    commit123=tag.startswith('mtls89renderExternal104WaitPresentWorkerVoiceRefillDeepCommit')
    prime125=tag.startswith('mtls89renderExternal104WaitPresentWorkerVoiceRefillDeepCommitPrime')
    scan127=tag.startswith('mtls89renderExternal104WaitPresentWorkerVoiceRefillDeepCommitPrimeScan')
    serial128=tag.startswith('mtls89renderExternal104WaitPresentWorkerVoiceRefillDeepCommitPrimeScanSerial')
    queue132=tag.startswith('mtls89renderExternal104WaitPresentWorkerVoiceRefillDeepCommitPrimeScanSerialQueue')
    nine135=tag.startswith('mtls89renderExternal104WaitPresentWorkerVoiceRefillDeepCommitPrimeScanSerialQueueNine')
    from check136_profiles import variant
    extra,flow=variant(tag)
    controls114=tag.startswith('mtls89renderExternal104RouteControls')
    if renderer==58 and not route108:
        raise ValueError('PC58 requires its own private route')
    guarded_wait=worker105=waiting107=present109=False
    if external104:
        from check104_external import ExternalHome,Guidance,NoConcurrentVideo,Waiting,TAG,verify as verify104
        control104=tag.startswith(TAG+'Control')
        waiting107=tag.startswith(TAG+'Wait')
        present109=tag.startswith(TAG+'WaitPresent')
        if waiting107:
            from check109_present import Drain109
        prefix=TAG+('WaitPresent' if present109 else 'Wait' if waiting107 else 'RouteControls' if controls114 else 'Route' if route108 else '')
        worker105=next((s for s in ('Worker','Packed') if tag.startswith(prefix+s)),False)
        number=tag[len(prefix+('Control' if control104 else worker105 or '')):]
        if guidance117:
            from check117_voice import Voice117,Streams117
            if not (present109 and waiting107 and worker105=='Worker' and number.startswith('Voice')):
                raise ValueError('requires isolated external guidance')
            token='VoiceRefillDeep' if deep121 else 'VoiceRefill' if refill120 else 'Voice'
            number=number.removeprefix(token+('CommitPrimeScanSerialQueueNine' if nine135 else 'CommitPrimeScanSerialQueue' if queue132 else 'CommitPrimeScanSerial' if serial128 else 'CommitPrimeScan' if scan127 else 'CommitPrime' if prime125 else 'Commit' if commit123 else '')+extra)
        if route108:
            from check108_route import Route108,verify_route,ParkPeer
            if controls114:
                from check114_external import External as Route108,verify_route
        panel142=extra in ('Panel','TenPanel','View')
        if panel142:
            from check142_panel import Panel,ParkWaiting,verify_route
            if not (guest is Panel and renderer==63 and waiting107 and present109 and
                    worker105=='Worker' and guidance117 and queue132 and
                    (extra,nine135,flow) in (('Panel',True,'lease141'),('TenPanel',False,'ten143'),('View',False,'slice154'))):
                raise ValueError('isolated PC63 lease worker only')
            route108=controls114=True
        guarded_wait=panel142 or waiting107 and (not worker105 or present109) and guest is (Voice117 if guidance117 else Drain109)
        if (guest is not (Panel if panel142 else Voice117 if guidance117 else Route108 if route108 else Drain109 if present109 or guarded_wait else ExternalHome) or not home or
                renderer!=(63 if controls114 else 58 if route108 else 56) or (route108 and worker105 and not panel142)
                or (present109 and worker105 not in (False,'Worker','Packed')) or kind!='retire'
                or sample!='stages' or art is not None or not number.isascii() or not number.isdecimal()):
            raise ValueError('separate synthetic external-music trial required')
    pilot=sample in ('pilot','bus','gain','stages','pending','edge','heldedge')
    edge=sample in ('edge','heldedge')
    if edge and kind!='retire':raise ValueError('isolated retire89 only')
    if kind in ('inline90','fair90') and (home or renderer or art or sample not in ('stages','pending')
                             or not tag.startswith('mtls89p90')):
        raise ValueError('isolated PC90 AAC test only')
    if kind=='yield' and (home or renderer or art or sample not in ('stages','pending')
                           or not tag.startswith('mtls89p')):
        raise ValueError('limited PC scheduling comparison only')
    hold=sample in ('pending','heldedge')
    timed=sample=='stages' or hold or edge
    gain_probe=sample=='gain' or timed
    bus=sample=='bus' or gain_probe
    if sample!='plain' and (not pilot or kind not in ('wire','plane','retire','yield','prime92','gap92','color92','uy92','uydirect92','drain92','inline90','fair90')):
        raise ValueError('invalid PC pilot')
    virtual_video = tag.startswith('mtls89p92video')
    if (kind=='drain92') != tag.startswith('mtls89p92videoPendingDrain') or (
            kind=='drain92' and sample!='pending'):
        raise ValueError('isolated terminal audio trial only')
    if (kind=='uydirect92') != tag.startswith('mtls89p92videoPendingDirect') or (
            kind=='uydirect92' and sample!='pending'):
        raise ValueError('isolated direct presentation only')
    if (kind=='uy92') != tag.startswith('mtls89p92videoPendingUY') or (
            kind=='uy92' and sample!='pending'):
        raise ValueError('isolated UYVY trial only')
    if (kind=='color92') != tag.startswith('mtls89p92videoPendingColor') or (
            kind=='color92' and sample!='pending'):
        raise ValueError('isolated color trial only')
    if kind == 'gap92' and not tag.startswith('mtls89p92videoPendingGap'):
        raise ValueError('isolated gap trial only')
    if kind == 'prime92' and not tag.startswith('mtls89p92videoPendingPrime'):
        raise ValueError('isolated restart trial only')
    if virtual_video and ((kind=='wire') != tag.startswith('mtls89p92videoPendingSync') or
                          (kind=='wire' and sample!='pending')):
        raise ValueError('isolated synchronous reference only')
    if virtual_video and (kind not in ('wire','retire','prime92','gap92','color92','uy92','uydirect92','drain92') or sample not in ('stages','pending') or home or renderer or art):
        raise ValueError('separate PC planar test with synthetic media only')
    if (not __debug__ or not tag.isascii() or not tag.isalnum() or not tag.startswith('mtls89')
            or kind not in ('reference','packed','exact','phases','cell','wire','lead','plane','retire','yield','prime92','gap92','color92','uy92','uydirect92','drain92','inline90','fair90') or lab.disk_usage(lab.WORK).free<=10<<30):
        raise ValueError('invalid PC-only peer tag, mode or storage budget')
    assert all(lab.file_hash(p)==PINS[p] for p in (ROM,lab.CLOCK))
    os.environ['GD13MY_CLOCK_DLL']=str(lab.CLOCK)
    v.kernel.VIRTUAL_CPU_UNITS_PER_SECOND=4500000
    v.verify_stock(v.NAVIGATION,lab.NAV.read_bytes())
    out=ROOT/tag
    out.mkdir()
    if home and (art or not timed or guest is Guest):
        raise ValueError('use the enhanced PC route test without a menu replacement')
    if renderer and not (home and kind=='retire' and tag.startswith('mtls89render') and
                         sample in ('pending','stages')):
        raise ValueError('renderer trial is only for the isolated PC Home session')
    js,app=chain(PROFILE if menu_a011 else 'enhanced' if home else 'delta89first' if art else 'base')
    metered=kind in ('wire','lead','plane','retire','yield','prime92','gap92','color92','uy92','uydirect92','drain92','inline90','fair90')
    bus_tail92=tag.startswith('mtls89p92videoPendingDrainPairRowsCombinedSourcesFastBus')
    if bus_tail92:
        assert kind=='drain92' and virtual_video and hold and not home
    fm49=tag=='mtls89renderTouchFM3'
    tuner137=tag.startswith('mtls89renderTuner137')
    if tuner137:
        from check137_dmb import Tuner,TAG as tuner_tag
        number=tag.removeprefix(tuner_tag)
        if tuner_a011 or number.startswith('178'):
            from check178_dmb import Notice as Tuner
        if (renderer!=(64 if tuner_a011 else 63) or guest is not Tuner or sample!='stages' or kind!='retire' or not home or
                art is not None or not number.isascii() or not number.isdecimal()):
            raise ValueError('isolated PC63 RF-off test only')
    elif tag.startswith('mtls89renderBands129'):
        from check129_bands import Bands,TAG as band_tag
        number=tag.removeprefix(band_tag)
        if (renderer!=63 or guest is not Bands or sample!='stages' or kind!='retire' or not home or
                art is not None or not number.isascii() or not number.isdecimal()):
            raise ValueError('isolated PC63 band change test only')
    elif tag.startswith('mtls89renderPreset122'):
        from check122_presets import Home122,TAG as radio_tag
        number=tag.removeprefix(radio_tag)
        if (renderer!=63 or guest is not Home122 or sample!='stages' or kind!='retire' or not home or
                art is not None or not number.isascii() or not number.isdecimal()):
            raise ValueError('isolated PC63 preset touch only')
    elif fm49 or tag.startswith('mtls89renderFM118'):
        from check89_fm import FM
        number='3' if fm49 else tag[len('mtls89renderFM118'):]
        if (renderer!=(49 if fm49 else 63) or guest is not FM or sample!='stages' or kind!='retire' or not home or art is not None or
                not number.isascii() or not number.isdecimal()):
            raise ValueError('isolated PC63 FM rotation only')
    elif renderer in (60,62,63,64) and not controls114 and voice199 is None:
        from check111_controls import Controls,TAGS
        if guest is not (Rear if rear_a011 else Attach if attach_a011 else Controls) or sample!='stages' or not tag.startswith(TAGS[renderer]) or art is not None:
            raise ValueError('isolated settings only')
    if renderer==53 and (not tag.startswith('mtls89renderRoute96') or sample!='stages'):
        raise ValueError('isolated PC53 route study only')
    if renderer==54 and (not tag.startswith('mtls89renderCard96manual') or sample!='stages'):
        raise ValueError('isolated PC54 Home card study only')
    if renderer==57 and (not tag.startswith('mtls89renderPanel103manual') or sample!='stages'):
        raise ValueError('isolated PC57 session only')
    if renderer==56 and not external104 and (not tag.startswith('mtls89renderTrace100manual') or sample!='stages'):
        raise ValueError('isolated PC56 session diagnostics only')
    if renderer==55 and (not tag.startswith('mtls89renderNext99manual') or sample!='stages'):
        raise ValueError('isolated PC55 pending preference study only')
    voice_profile=flow or ('nine135' if nine135 else 'queue132' if queue132 else 'serial128' if serial128 else 'scan127' if scan127 else 'prime125' if prime125 else 'commit123' if commit123 else 'deep121' if deep121 else 'refill120' if refill120 else 'guidance117')
    if copy173 and not (renderer==64 and route170 and not rotations172):
        raise ValueError('copy173 requires the isolated PC64 scalar control')
    if renderer==64 and voice199 is None:
        from check111_controls import TAGS
        if not route170 or rotations172!=(not copy173 and not worker194 and tag!=TAGS[64]+'1742'):
            raise ValueError('only pinned PC64 controls retain the original AAC provider')
    if rotations172 and not route170:
        raise ValueError('private PC63 route170 required')
    if tuner_a011:
        if not (menu_a011 and worker194 and route170 and tuner137 and number==TUNER):
            raise ValueError('isolated installed menu tuner required')
    elif route170 and voice199 is None:
        from check111_controls import Controls,TAGS
        number=tag.removeprefix(TAGS[64 if renderer==64 else 63])
        if not (__debug__ and guest is (Rear if rear_a011 else Attach if attach_a011 else Controls) and renderer in (63,64) and home and sample=='stages' and
                kind=='retire' and number.startswith(NUMBER if menu_a011 else '194' if worker194 else '177' if copy173 else '174' if renderer==64 else '172' if rotations172 else '170') and number.isascii() and number.isdecimal() and
                not external104 and preferences166 is None and art is None):
            raise ValueError('isolated new PC63 SW route observations only')
    selected=bench
    if worker194:
        from check194_extent import isolated
        selected=isolated
    receiver_profile='Route205Packet' if menu_a011 else voice199
    if menu_a011 and version==R4:
        from check_a011_source import installed_r4
        selected=installed_r4
    elif full_mix:
        from check_a011_source import mix_r12
        selected=mix_r12
    elif drained:
        from check_a011_source import drained_r12
        selected=drained_r12
    elif attach_a011:
        from check_a011_source import attached_r13
        selected=attached_r13
    elif menu_a011 and version in (R14,R15):
        # R15 changes the AV and NAVI resource arrangement only. Its USB
        # product hash must equal R14 before selecting the same isolated build.
        from check_a011_source import installed_r14
        selected=installed_r14
    elif menu_a011 and version==R13:
        from check_a011_source import installed_r13
        selected=installed_r13
    elif menu_a011 and version==R12:
        from check_a011_source import installed_r12
        selected=installed_r12
    elif menu_a011 and version==R11:
        from check_a011_source import installed_r11
        selected=installed_r11
    elif menu_a011 and version==R10:
        from check_a011_source import installed_r10
        selected=installed_r10
    elif menu_a011 and version==R9:
        from check_a011_source import installed_r9
        selected=installed_r9
    elif menu_a011 and version==R8:
        from check_a011_source import installed_r8
        selected=installed_r8
    elif menu_a011 and version==R7:
        from check_a011_source import installed_r7
        selected=installed_r7
    elif receiver_profile is not None:
        from check199_extent import isolated199
        selected=isolated199
    with (selected(receiver_profile if receiver_profile is not None else 'worker194' if worker194 else 'copy173' if copy173 else 'route170' if route170 else voice_profile if guidance117 else {'Packed':'packed106','Worker':'worker105',False:'retire102'}[worker105] if external104 else 'route96' if fm49 or renderer in (53,54,55,56,57,60,62,63) else 'drainbus92' if bus_tail92 else kind if kind in ('lead','plane','retire','yield','prime92','gap92','color92','uy92','uydirect92','drain92','inline90','fair90') else None) as (ctx,files,dll),lab.hold(lab.STOCK,lab.MEDIA,js),
          lab.MEDIA.open('rb') as m,lab.STOCK.open('rb') as a,ExitStack() as devices):
        image=v.AppPartitionOverlay(m,a)
        start=lab.DISK_START_LBA
        card=v.ReadOnlyHsMmc(image,first_lba=start,writable_lbas=(start,start+lab.MEDIA.stat().st_size//512))
        if kind in ('inline90','fair90'):
            # PC linker text shrank by exactly one disk sector. Keep the on-disk
            # extent invariant, including a zero trailer outside every PE section.
            from check90_pe import fixed_extent
            dll=fixed_extent(dll)
        fixture=None
        packed=kind in ('uy92','uydirect92','drain92')
        color=packed or kind=='color92'
        if virtual_video:
            from build92_host import build
            from host92_video import VideoDevice
            fixture=build(color=color,packed=packed)
        rows92=tag.startswith('mtls89p92videoPendingDrainPairRows')
        combined=tag.startswith('mtls89p92videoPendingDrainPairRowsCombined')
        if rows92:
            assert virtual_video and hold and kind=='drain92' and packed and not home
        if menu_a011:
            card.initial_sectors,proof=installed_overlay(image,js,app,files,dll,version=version,attach=attach_a011,warning=warning_a011)
        else:
            card.initial_sectors,proof=overlay(image,js,app,files,dll,art,renderer=renderer,host92=fixture,
                                               color=color,packed=packed,rows92=rows92,
                                               pressure102='bt' if external104 else None,worker105=worker105,present109=present109,fm49=fm49,commit123=commit123,scan127=scan127,view159=extra=='View',route170=route170,worker194=worker194,voice199=voice199,lease141=extra in ('View','Lease','Panel','Ten','Fair','TenPanel','Recycle','Look','Burst','Last','Bound','Wide','Slice','Front','Lead'),fair144=extra in ('Fair','Recycle','Look','Slice','Lead'))
        if tuner137 and number.startswith('178'):
            from check178_dmb import install
            proof['notice178']=install(image,card.initial_sectors)
        if copy173:
            proof['copy173']=True
        if rotations172:
            from check172_route import install
            proof['aac172']=install(image,card.initial_sectors)
        if voice199 is not None:
            peer=Prompt(ctx)
        elif external104:
            if extra=='View':
                from check159_panel import LongPark
                assert panel142 and route108 and flow=='slice154' and renderer==63
                peer=LongPark(ctx)
            elif extra in ('Burst','Last','Bound','Wide','Slice','Front','Lead'):
                from check150_burst import Burst,Last
                assert waiting107 and guidance117 and not route108 and renderer==56
                assert flow=={'Bound':'boundary151','Wide':'long152','Slice':'slice154','Front':'long152','Lead':'slice154'}.get(extra,'ten143')
                peer=(Burst if extra in ('Burst','Front','Lead') else Last)(ctx)
            else:peer=(ParkWaiting if panel142 else ParkPeer if route108 else NoConcurrentVideo if control104 else Waiting if waiting107 else Guidance)(ctx)
        elif tag.startswith('mtls89renderTouchAudioLive'):
            from check89_soundcard import Live,Playback
            assert home and renderer==49 and guest is Live and sample=='stages'
            peer=Playback(ctx)
        else:
            peer=Pending89(ctx) if hold else Pilot(ctx) if pilot else Traced(ctx) if metered else Adts(ctx)
        if virtual_video:
            from check92_packets import pin as pin_packets, confirm
            pin_packets(peer)
            if tag.startswith(tuple('mtls89p92videoPending'+s+'Pair' for s in ('Drain','Direct','Sync'))):
                assert type(peer) is Pending89 and kind in ('drain92','uydirect92','wire')
                peer.paired92=True
        peer.controller.packed_irq89=kind!='reference'
        machine=guest(ROM.read_bytes(),card,v.IgnoreViewerMessages(),SimpleQueue(),Event(),Event(),
               out/'test',phone_port=peer,auto_calibrate=True,usb_clock_units=64000000,display_mode=2,
               virtual_bluetooth=True,virtual_radio=True,virtual_dmb=True,dmb_connected=False,dmb_rf_only=tuner137,
               virtual_camera=True,assist_navi_start=True,assist_touch_calibration=True)
        if virtual_video:
            assert type(peer) is (Pending89 if hold else Pilot) and machine.phone_port is peer
            page_trial=combined or tag.startswith('mtls89p92videoPendingDrainPairPage')
            if page_trial:
                assert peer.paired92 and kind=='drain92' and packed
            service92=VideoDevice(machine,fixture,color=color,packed=packed,page_trial=page_trial,
                                  native=tag.startswith('mtls89p92videoPendingColorFast'))
            devices.callback(service92.dispose)
        if preferences166 is not None:
            from check166_preferences import Carry166
            if (type(preferences166) is not Carry166 or renderer!=63 or not home or kind!='retire' or
                    sample!='stages' or art is not None or not __debug__):
                raise ValueError('private PC63 preference pair only')
            preferences166.observe(tag, image, card, machine)
        peer.clock=machine.clock_ticks
        if pilot:peer.machine=machine
        if home:machine.route_begin()
        if timed:
            # Reuse the scalar O50 PC monitor. Only require the hook for
            # synthetic peers that have enrolled their own temporary CA.
            from oasis50_audio import AudioMonitor
            from oasis64_stages import Stages
            from gd13my_arm import translate
            owned14=menu_a011 and version in (R14,R15)
            r13=menu_a011 and version in (R13,R14,R15)
            monitor=AudioMonitor(dll,drained_trial=drained,full_mix_trial=full_mix,r13_lab=r13 and not (owned14 or attach_a011),attach_lab=attach_a011,owned_lab=owned14)
            monitor.clock=machine.clock_ticks
            stages=Stages(monitor)
            clock89=Filetime89()
            import pefile
            from check89_clockarm import compare_site,observe as observe_clock
            with pefile.PE(data=dll) as pe:
                r12=menu_a011 and (version==R12 or drained or full_mix)
                if r12 or r13:
                    from check_a011_wave_boundary import Boundary
                    if full_mix:
                        from check_a011_wave_boundary import MixBoundary,WaveOnly
                        observer=WaveOnly if wave_only else MixBoundary
                        boundary=observer(pe,machine.clock_ticks)
                    else:
                        boundary=Boundary(pe,machine.clock_ticks,drained=drained,r13=r13,attach=attach_a011,owned=owned14)
                site89=compare_site(pe,external104=external104,worker194=worker194 or voice199 is not None,r12=r12,r13=r13,attach=attach_a011,owned=owned14)
                if worker194:
                    assert (monitor.lr,monitor.marker)==((0x3c8c,0x530c) if owned14 else (0x3c3c,0x52bc) if attach_a011 else (0x3ab4,0x5134) if r13 else (0x3a4c,0x50cc) if r12 else (0x3a34,0x50b4))
                if external104:
                    assert monitor.lr==0x44ec
                if edge:
                    from check89_edges import Edges
                    edges=Edges(pe,stages)
            elapsed89=[]
            def read(address,length):
                m=translate(machine.cpu,address)
                if m and m.physical and machine.contains_ram(m.physical,length):
                    return bytes(machine.cpu.mem_read(m.physical,length))
            def observe(cpu,lr):
                if cpu is not machine.cpu:raise RuntimeError('wrong timer instance')
                if virtual_video:
                    service92.bind(cpu,lr)
                first=not monitor.bound
                monitor.install(cpu,lr,read)
                if first and monitor.bound:
                    clock89.anchor=lr
                    observe_clock(cpu,lr-monitor.lr,site89,read,elapsed89)
                    if r12 or r13:boundary.install(cpu,lr-monitor.lr,read)
                    if edge:edges.install(cpu,lr-monitor.lr,read)
            install_test_filetime(machine,observer=observe,sample=clock89.sample)
        else:
            install_test_filetime(machine)
        machine.stock_renderer=v.GuestGL(machine,lab.NAV)
        tap=(Streams117 if guidance117 else Streams)(machine.clock_ticks)
        if kind=='cell':
            from oasis89_poll import reader
            assert type(machine).poll_irq is v.kernel.KernelRun.poll_irq and 'poll_irq' not in vars(machine)
            machine.poll_irq=reader(machine)
        output=Transfers89 if bus else Capture89
        if tuner_a011 and version in (R14,R15):
            from check_a011_controls import TUNER_CAPTURE_R14
            if number==(TUNER_CAPTURE_R14 if version==R14 else TRIALS[R15][2]):
                from check_a011_r14_capture import RetiredMedia
                assert output is Transfers89 and metered and not guidance117
                output=RetiredMedia
        audio=output(PcmCapture(out/'synthetic.wav'),
                    GuestAudioSettings(volume=.25,source='dma',capture_only=True,
                                       exact_capture=metered or kind in ('exact','phases','cell')))
        if guidance117:
            assert output is Transfers89
            audio.guidance117=True
        try:
            audio.attach(machine,v.GUEST_TICKS_PER_SECOND)
            GuestWaveTap(machine,tap)
            if gain_probe:
                from check89_gain import Gain
                gain=Gain(machine)
            machine.audio_output=audio
            machine.micom.media_changed=audio.set_stock_media
            audio.start()
            machine.begin=monotonic()
            cpu=process_time_ns()
            report=machine.run_window(1250)
        finally:
            audio.close()
            machine.stock_renderer.close()
            if kind=='cell':del machine.poll_irq
        summary=dict(kind=kind,capture=audio.snapshot(),stop=report['stop'],end=machine.clock_ticks(),exit_seen=machine.exit_seen,
             cpu_ns=process_time_ns()-cpu,elapsed=monotonic()-machine.begin,guest_version=peer.version,
             advertised=peer.advertised_channels,video=peer.acks,frames=peer.frames,ack=peer.timing,
             asc=peer.config_ack,audio_sent=peer.sent_au,guide=peer.guide_acks,media=peer.playback_ack,
             restart=peer.playback_restart_ack,goodbye=peer.goodbye_seen,tls=peer.tls.ready,
             lcd=machine.uart.output.count(v.FIRST_FRAME),wave=tap.events,ledger=peer.ledger,
             wave_pcm=[(k[1],len(a),sha256(a).hexdigest()) for k,a in tap.data.items()])
        if guidance117:
            summary['guidance117']=tap.devices
            if refill120:summary['refill120']=True
            if deep121:summary['deep121']=True
            if commit123:summary['commit123']=True
            if prime125:summary['prime125']=True
            if scan127:summary['scan127']=True
            if serial128:summary['serial128']=True
            if queue132:summary['queue132']=True
            if nine135:summary['nine135']=True
            if extra:summary['variant136']=extra
        if edge:
            summary['edge89']=sample
            summary['probes89']=edges.finish()
        if home:summary['navi']=machine.route_end()
        if renderer:summary['renderer']=proof
        if metered:
            summary['endpoint']=dict(acked=peer.wire.done,pending=peer.wire.active,
                                     consumed=peer.wire.consumed)
        if art:
            summary['factory']=dict(evidence=proof,tap=getattr(machine,'factory_tap',None))
        if timed:
            timing=dict(tick_hz=v.GUEST_TICKS_PER_SECOND,samples=clock89.points,
                        elapsed_utc_ms=elapsed89,terminal_time_error=BAD_TIME in machine.uart.output,
                        discovery=bool(peer.discovery),idle_in=getattr(peer,'idle_requests',None))
            with (out/'clock89.json').open('x') as f:json.dump(timing,f)
            if timing['terminal_time_error']:
                raise RuntimeError('strict clock validation rejected synthetic run')
            if peer.discovery:
                assert len(elapsed89)==1 and abs(elapsed89[0][0]-elapsed89[0][1])<=2000
        if virtual_video:
            summary['host92']=service92.finish()
            if rows92:
                from build92_rows import ROWS
                assert peer.paired92 and page_trial==combined
                if combined:
                    from entry92_pc import PIN as entry_pin
                    assert machine.entry92_pin==entry_pin
                    summary['entry92']=machine.entry92_pin
                    if tag.startswith('mtls89p92videoPendingDrainPairRowsCombinedSources'):
                        assert machine.source92['installed'] and machine.source92['routed']
                        summary['source92']=machine.source92
                        if tag.startswith('mtls89p92videoPendingDrainPairRowsCombinedSourcesFast'):
                            assert 2<=machine.preferred92<=4
                            summary['preferred92']=machine.preferred92
                            if bus_tail92:
                                summary['drain_periods92']=4
                summary['rows92']=ROWS
            if page_trial:
                from page92_pc import PIN as page_pin
                assert service92.pages is not None
                summary['page92']=page_pin
            if getattr(peer,'paired92',False):
                summary['resume_input92']=dict(first=32,second=10)
            confirm([(x['bytes'],x['h264_sha256']) for x in peer.timing])
            assert summary['host92']['frames']==peer.acks==peer.frames
        if hold or waiting107 or voice199 is not None:
            assert peer.idle_requests>0
            summary['idle_requests']=peer.idle_requests
            summary['pending_at_exit']=len(peer.controller.pending_reads)
        if timed:
            assert monitor.bound and stages.used and not stages.dropped
            stages.save(out)
            summary['stage_sha']=sha256((out/'stages64.bin').read_bytes()).hexdigest()
            if r12 or r13:summary['wave_submissions']=boundary.finish()
            if wave_only:
                assert not boundary.blocks and not boundary.intervals
                summary['mix_wave_only']=True
            elif full_mix:
                summary['full_mix_indices']=boundary.blocks
                summary['full_mix_intervals']=boundary.intervals
        if gain_probe:
            summary['saf']=dict(edges=gain.rows,transitions=gain.transitions,pending=len(gain.active))
        if bus:
            summary['bus']=audio.describe89(out)
        if pilot:
            from check89_pilot import pin
            summary['pilot']={i:pin(a) for i,a in peer.probes.items()}
            summary['surfaces']=peer.surfaces
            pcm,=tap.data.values()
            with (out/'pilot44100.pcm').open('xb') as fd:fd.write(pcm)
        if external104 or voice199 is not None:
            summary['external']=peer.evidence()
            if present109:
                from build92_rows import PRESENT109
                summary['present109']=PRESENT109
            if guarded_wait:
                summary['cleanup_timeout']=machine.cleanup_timeout
            if worker105:
                summary['worker_profile']=worker105
                summary['worker105']=machine.uart.output.count(b'i30 one-slot GDI video worker started.')
        (out/'closed89.json').write_text(json.dumps(summary,indent=2))
        print('end89',summary['stop'],summary['wave_pcm'],summary['exit_seen'],flush=True)
        assert summary['stop']=='guest_stopped' and machine.exit_seen and peer.goodbye_seen
        if voice199 is not None:
            confirm199(summary)
        elif external104:
            if route108:
                verify_route(summary)
            else:
                verify104(summary,control=control104)
            if waiting107:
                assert summary['pending_at_exit']==0
            if worker105:
                assert summary['worker105']==1
        else:
            assert peer.config_ack and peer.acks==peer.frames and peer.sent_au==66 and peer.guide_acks==12
            if home:assert summary['navi']['returned']
            assert peer.tls.ready and peer.playback_ack and peer.playback_restart_ack and summary['lcd']


if __name__=='__main__':
    main(*sys.argv[1:])

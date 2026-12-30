"""One synthetic external-music peer. No USB hardware, media channel or play key."""
from time import monotonic
from check89_guest import v,Traced,Guest
from check89_pilot import snap,marker
from check100_trace import CompleteHome

TAG='mtls89renderExternal104'


class Guidance(Traced):
    expected_guide=1

    def __init__(self,ctx):
        super().__init__(ctx)
        self.av_mode='external'
        self.mode='discover'
        self.decisions=[]
        self.surfaces=[]
        self.guided_at=[]
        self.due=None
        self.probes={}

    def send(self,code,data=b'',**options):
        if options.get('channel')==4:
            raise AssertionError('no USB media in external-music mode')
        super().send(code,data,**options)

    def video_ack(self):
        super().video_ack()
        self.surfaces.append(snap(self.machine,self.acks))
        if self.acks==3:
            assert self.mode=='configured' and self.focus==1
            self.mode='request'
            self.send(18,bytes([8,3]))

    def pump_playback(self):
        if self.due is None or self.clock()<self.due or self.quiescing:
            return
        if self.mode=='tail':
            self.mode='rejoin'
            self.due=None
            self.send(18,bytes([8,1]))
            return
        assert self.mode=='prompt' and self.guide_acks<12
        if not self.guide_busy:
            self.guide_busy=True
            self.guided_at.append([self.clock(),self.acks])
            self.send(0,self.guide,channel=6)
            self.due=self.clock()+(v.GUEST_TICKS_PER_SECOND+49)//50

    def handle(self,m):
        key=m.channel,m.code
        if key==(0,6):
            assert self.mode=='discover' and not self.discovery
            response=v.schema.parse(v.schema.CTL+'ServiceDiscoveryResponse',m.payload)
            services={s.id:s for s in response.channels}
            assert len(services)==len(response.channels) and set(services) in ({1,2,3,6},{1,2,3,5,6})
            assert services[6].media_sink_service.available_type==1
            self.advertised_channels=sorted(services)
            self.opens=iter([3,1,2,6])
            self.discovery=self.input_advertised=True
            self.steps.append('discovery')
            self.startup_audio_sent=monotonic(),self.clock()
            self.mode='startup'
            self.send(18,bytes([8,1]))
            return
        if key==(0,19):
            assert self.mode in ('startup','request','rejoin')
            decision=self.expected_guide if self.mode=='request' else 6
            assert m.payload==bytes([8,decision,16,0]),(self.mode,m.payload.hex())
            self.decisions.append([self.mode,decision,self.clock(),self.acks])
            if self.mode=='startup':
                self.mode='opening'
                super().handle(m)
            elif self.mode=='request':
                self.mode='prompt'
                self.send(0x8001,bytes([8,self.guide_session,16,0]),channel=6)
                self.due=self.clock()
            else:
                self.mode='done'
                self.pcm_stopped=True
            return
        if key==(v.SENSOR_CHANNEL,0x8003) and not self.startup_configured:
            assert self.mode=='opening'
            v.StreamingPhone.handle(self,m)
            self.steps.append('night-sensor-event')
            self.mode='setup'
            self.send(self.SETUP,bytes([8,1]),channel=6)
            return
        if key==(6,self.CONFIG):
            assert self.mode=='setup' and m.payload==self.SETUP_READY
            self.mode='configured'
        if key==(6,0x8004):
            assert self.mode=='prompt' and self.guide_busy and self.guide_acks<12
        if m.channel==4:
            raise AssertionError('unexpected USB media')
        super().handle(m)
        if key==(6,0x8004) and self.guide_acks==12:
            # Dual already issued STOP. Allow 240 ms of audio to drain.
            # A new explicit peer request cannot prove automatic BT resumption.
            self.mode='tail'
            self.due=self.clock()+(v.GUEST_TICKS_PER_SECOND*240+999)//1000

    def evidence(self):
        return dict(mode=self.mode,decisions=self.decisions,prompt=self.guided_at,
                    physical=False,automatic_resume_tested=False)


class ExternalHome(CompleteHome):
    def route_begin(self):
        super().route_begin()
        assert self.phone_port.frames==30
        self.checked_last=False

    def inspect_projection(self):
        peer=self.phone_port
        v.WindowedRun.publish_frame(self)
        if (peer.acks==peer.frames and not self.checked_last and
            marker(self.last_frame,29*11)['ok']):
            self.checked_last=True
            self.report_key('projected')
        if self.checked_last:
            Guest.inspect_projection(self)

    def route_end(self):
        return dict(events=self.history,steady=self.checked_last and self.phase=='projected'
                    and self.phone_port.tls is self.owner89 and self.phone_port.focus_history==[1])


class Waiting(Guidance):
    """PC control, same idle IN handling as Pending89 without its AAC pilot."""
    idle_requests=0

    def read(self,address,size):
        if address==0x81 and size>0 and self.video_started and not self.outgoing:
            from gd13my_musb import UsbTransferPending
            self.idle_requests+=1
            raise UsbTransferPending
        return super().read(address,size)


class NoConcurrentVideo(Guidance):
    """Negative control only. Withhold new peer frames during the prompt, never ACKs."""
    def video_ack(self):
        super().video_ack()
        if self.acks==3:
            self.video_paused=True

    def handle(self,m):
        prior=self.mode
        super().handle(m)
        if prior=='rejoin' and self.mode=='done':
            assert self.video_paused and self.sent==self.acks==3
            self.video_paused=False

    def evidence(self):
        return dict(super().evidence(),control_only=True)


def verify(summary,*,control=False):
    check_focus(summary,control,1)


def check_focus(summary,control,expected):
    p=summary['external']
    assert p['mode']=='done' and summary['tls'] and summary['lcd']
    assert [d[:2] for d in p['decisions']]==[['startup',6],['request',expected],['rejoin',6]]
    assert len(p['prompt'])==summary['guide']==12 and not summary['endpoint']['pending']
    if control:
        assert p['control_only'] and all(row[1]==3 for row in p['prompt']) and p['decisions'][-1][3]==3
    else:
        assert 'control_only' not in p
        assert p['prompt'][0][1]<p['prompt'][-1][1] and p['decisions'][-1][3]<summary['video']
    assert summary['frames']==summary['video']==len(summary['ack'])==30
    assert not summary['asc'] and not summary['audio_sent'] and 4 not in summary['advertised']
    assert summary['navi']['steady'] and [e['name'] for e in summary['navi']['events']]==['home','projected']
    assert len(summary['surfaces'])==30 and all(s['ok'] for s in summary['surfaces'])
    assert summary['exit_seen'] and summary['goodbye'] and summary['stop']=='guest_stopped'

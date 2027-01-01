"""Manually reopen the current FM1 station from Home during a PC AA session."""
from hashlib import sha256
import sys
from PIL import Image,ImageChops
from check89_navikey import DOC,screen,v,PARK,RESUME,map_match
from check89_renderer import Touch46,home_target
from check89_guest import main
from oasis86_stock import fm_powerup

HOME='b34d7b3a3d7ce1106fe27a7e6645921cc8df92ae0307c71832a0d126ca7d6259'
STATION='c846b9cbc41faec882ece27b6aa6d6ff1391184751bb31771a36c28b06fafec6'
CARD=(416,78,784,356)


def historical(file,digest):
    path=DOC/file
    assert path.resolve()==path and sha256(path.read_bytes()).hexdigest()==digest
    with Image.open(path) as im:
        assert im.size==(800,480)
        return im.convert('RGB')


def station(pic,reference):
    if not pic or pic.size!=(800,480):return False
    delta=ImageChops.difference(pic,reference)
    delta.paste((0,0,0),(307,10,493,68))
    return delta.getbbox() is None


class FM(Touch46):
    def route_begin(self):
        super().route_begin()
        fm_powerup(self.micom)
        self.fmhome=historical('oasis87/home40.png',HOME)
        self.dial=historical('oasis88/enhanced-fm.png',STATION)
        self.stable_from=None
        self.fm_seen=False
        self.fm_tap=None
        # Timestamp only virtual tuner exchanges. Never send, retry, or
        # fabricate a reply when the model does not implement a command.
        self.tuner_events=[]
        self.snapshots=[]
        radio=self.micom.radio
        receive=radio.receive
        def observe(request):
            result=receive(request)
            if request and request[0] in radio.BANDS and len(self.tuner_events)<512:
                self.tuner_events.append([self.clock_ticks(),request.hex(' '),
                                          result[2] if result else None])
            return result
        radio.receive=observe

    def launch_ready(self,pic):
        # A pending LCD publication must not replace the first failure or restart AA.
        if self.stop_reason:return False
        now=self.clock_ticks()
        if not hasattr(self,'first_home_tick'):self.first_home_tick=now
        state=[self.micom.radio.status_reports,
               self.uart.output.count(b'I30_HOME radio snapshot received'),pic.crop(CARD)==self.fmhome.crop(CARD)]
        if not self.snapshots or self.snapshots[-1][1:]!=state:
            self.snapshots.append([now,*state])
        if now-self.first_home_tick>10*v.GUEST_TICKS_PER_SECOND:
            self.stop_reason='absent-initial-station'
            print('initial station timeout',self.snapshots,self.tuner_events,flush=True)
            self.report_key('absent-initial-station')
            self.closing.set()
            return False
        if pic.crop(CARD)!=self.fmhome.crop(CARD):
            self.stable_from=None
            return False
        if self.stable_from is None:self.stable_from=now
        return now-self.stable_from>=16384

    def ready_button(self,pic,now):
        if self.fm_seen:return True
        if self.fm_tap or pic.crop(CARD)!=self.fmhome.crop(CARD):return False
        self.report_key('home-fm')
        self.fm_tap=now
        self.phase='opening-fm'
        self.tap(750,112)
        return False

    def inspect_projection(self):
        super().inspect_projection()
        if self.phase not in ('opening-fm','leaving-fm','fm-home'):return
        now=self.clock_ticks()
        p=self.phone_port
        u=self.uart.output
        assert p.tls is self.owner89 and p.sent==p.acks==30 and not p.in_flight
        assert u.count(PARK)==1 and not u.count(RESUME) and p.focus==2
        if now-self.fm_tap>16*v.GUEST_TICKS_PER_SECOND:
            self.stop_reason='timeout-'+self.phase
            self.report_key('timed-out')
            self.closing.set()
            return
        pic=screen(self.last_frame)
        if self.phase=='opening-fm':
            if not station(pic,self.dial):return
            if not self.fm_seen:
                self.report_key('fm')
                self.fm_seen=now
            if now-self.fm_seen>=32768:
                self.report_key('fm-nav')
                self.phase='leaving-fm'
                self.nav_tick=now
                self.micom.request_display('navigation')
        elif pic and now-self.nav_tick>=16384:
            if self.phase=='leaving-fm' and map_match(pic,self.full):
                self.report_key('fm-map-home')
                self.phase='fm-home'
                self.tap(142,34)
                self.previous_button=None
                return
            if (not home_target(pic,self.home) or pic.crop(CARD)!=self.fmhome.crop(CARD)
                    or u.count(b'I30_HOME enter')!=u.count(b'I30_HOME leave')+1):
                self.previous_button=None
                return
            if self.previous_button!='after-fm':
                self.previous_button='after-fm'
                self.button_tick=now
                return
            if now-self.button_tick>=16384:
                self.report_key('home-aa')
                self.phase='return'
                self.tap(664,30)

    def route_end(self):
        r=super().route_end()
        r['fm_stop']=self.stop_reason
        # Save a PC-only diagnostic before the stage monitor rejects a boot
        # that never reaches AA. No media or phone input is generated here.
        import json
        radio=self.micom.radio
        obs=dict(physical=False,phase=self.phase,stop=self.stop_reason,
                 tuner=radio.report(),selected=radio.selected,
                 timeline=self.tuner_events,home_state=self.snapshots,
                 received=self.uart.output.count(b'I30_HOME radio snapshot received'),
                 radio_commands=[q for q in self.micom.exchanges if q[:2] in ('71','81','82')],
                 frames=self.phone_port.acks,events=self.history)
        with (self.output.parent/'fm118.json').open('x') as f:
            json.dump(obs,f,indent=2)
        print('FM118',self.phase,self.stop_reason,obs['tuner'],obs['received'],flush=True)
        return r


if __name__=='__main__':
    tag,=sys.argv[1:]
    if not __debug__ or not tag.isalnum() or not tag.startswith('mtls89renderTouchFM'):
        raise ValueError('offline FM1 comparison')
    main(tag,'retire','stages',guest=FM,home=True,renderer=49)

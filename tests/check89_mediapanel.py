"""Independent PC Home observation. All input is via visible CE controls."""
import json,sys
from hashlib import sha256
from time import monotonic
from check89_fm import historical,HOME,STATION,station,CARD,fm_powerup
from check89_maphome import Control,run,v,WHOLE,BUTTON,screen,map_match
from check89_navikey import HEADER
from check89_display import unconnected


def home_matches(pic,ref):
    return all(pic.crop(b)==ref.crop(b) for b in (BUTTON,WHOLE,(0,0,280,60)))


class Panel(Control):
    stock_boot=True
    start_mode=2
    def prep(self):
        if self.stock_boot:
            assert self.controls is not None
            # In display_mode=3 the default readiness signal is the very
            # first LCD, even a disabled consent screen. As in the stock
            # comparison require the actual navigation acknowledgement.
            self.wait_for_navigation=True
        self.home=historical('oasis87/home40.png',HOME)
        self.stop_reason=None
        self.previews=0
        self.since=None
        self.contacts89=[]
        self.position89=None
        self.initial89=None
        self.late89=None
        self.phase='initial'
        self.stable=None

    def publish_frame(self):
        v.NativeMenuVideoRun.publish_frame(self)
        if self.closing.is_set():return
        tick=self.clock_ticks()
        if self.stock_boot and self.start_mode==3 and tick>=16_800_000 and self.position89 is None and self.consent_tap_sent:
            self.position89=tick
            self.controls.put('position')
        pic=screen(self.last_frame)
        if tick>32_000_000 or (self.since is not None and tick-self.since>=16*32768):
            self.stop_reason='missing '+self.phase
            if pic:self.record('timeout',pic,tick)
            self.closing.set()
            return
        if pic is None:return
        now=monotonic()
        if now-self.previews>2:
            self.previews=now
            dst=self.output.parent/'lcd.png'
            try:
                pic.save(dst.with_suffix('.tmp'),format='PNG')
                dst.with_suffix('.tmp').replace(dst)
            except PermissionError:pass
        if not self.navigation_ready:return
        if self.initial89 is None:self.initial89=tick
        if self.since is None:
            if tick-self.initial89>=16*32768 and self.late89 is None:
                self.late89=tick
                pic.save(self.output.parent/'late-initial.png')
            if b'I30_HOME enter' not in self.uart.output:return
            self.since=tick
        assert self.phone_port is None
        assert v.FIRST_FRAME not in self.uart.output
        self.observe(pic,tick)

    def home_visible(self,pic):
        return home_matches(pic,self.home)

    def record(self,name,pic,tick,action=None):
        assert HEADER+pic.tobytes()==self.last_frame
        with (self.output.parent/(name+'.png')).open('xb') as f:pic.save(f,format='PNG')
        u=self.uart.output
        event=dict(tick=tick,name=name,action=action,image=sha256(self.last_frame).hexdigest(),
                   enter=u.count(b'I30_HOME enter'),leave=u.count(b'I30_HOME leave'))
        self.contacts89.append(event)
        self.since=tick
        self.stable=None
        print('home-panel',name,tick,action,flush=True)

    def conclude(self,stop):
        r=dict(tag=self.output.parent.name,physical=False,proof=self.proof,stop=stop,
               phone=self.phone_port is not None,marker=v.FIRST_FRAME in self.uart.output,
               events=self.contacts89,phase=self.phase,failed=self.stop_reason,end=self.clock_ticks(),
               position=self.position89,ready=self.initial89,late=self.late89,settings=self.pref89,
               display_mode=self.start_mode,assisted=not self.stock_boot)
        with (self.output.parent/'panel89.json').open('x') as f:json.dump(r,f,indent=2)
        print(stop,self.phase,self.stop_reason,flush=True)
        assert not r['phone'] and not r['marker'] and not r['failed']
        assert not r['late'] and not r['settings']['different']
        assert 0<=self.contacts89[0]['tick']-self.initial89<16*32768
        if self.stock_boot:assert (r['position'] is not None)==(self.start_mode==3)
        assert stop=='guest_stopped' and self.phase=='end' and self.contacts89


class Station(Panel):
    def prep(self):
        super().prep()
        fm_powerup(self.micom)
        self.full=unconnected()
        self.fm=historical('oasis88/enhanced-fm.png',STATION)

    def observe(self,pic,tick):
        home=self.home_visible(pic) and pic.crop(CARD)==self.home.crop(CARD)
        dial=station(pic,self.fm)
        full=map_match(pic,self.full)
        expected={'initial':home,'fm':dial,'navi':home or full,'open':home,
                  'map':full,'restored':home}[self.phase]
        if not expected:
            self.stable=None
            return
        identity=(home,dial,full)
        if not self.stable or self.stable[0]!=identity:
            self.stable=(identity,tick)
            return
        if tick-self.stable[1]<(32768 if dial else 16384):return
        if self.phase=='initial':
            self.record('open-fm',pic,tick,[750,112])
            self.phase='fm'
            self.tap(750,112)
        elif self.phase=='fm':
            self.record('station',pic,tick,'navigation')
            self.phase='navi'
            self.micom.request_display('navigation')
        elif self.phase=='navi' and full:
            self.record('navi-map',pic,tick,[142,34])
            self.phase='open'
            self.tap(142,34)
        elif self.phase in ('navi','open') and home:
            self.record('full-map',pic,tick,[200,438])
            self.phase='map'
            self.tap(200,438)
        elif self.phase=='map':
            self.record('return-home',pic,tick,[142,34])
            self.phase='restored'
            self.tap(142,34)
        elif self.phase=='restored':
            self.record('station-restored',pic,tick)
            self.phase='end'
            self.closing.set()


class Samples(Panel):
    def prep(self):
        super().prep()
        self.samples89={}
        self.phase='sample'
        self.observed_at=0

    def observe(self,pic,tick):
        if not self.home_visible(pic):
            self.stable=None
            return
        u=self.uart.output
        key=b'O89 card'
        where=u.rfind(key)
        if where<0:return
        index=int(u[where+len(key):where+len(key)+1])
        assert 0<=index<=3
        region=pic.crop(CARD).tobytes()
        if not self.stable or self.stable!=(index,region):
            self.stable=(index,region)
            self.observed_at=tick
            return
        if tick-self.observed_at<16384 or index in self.samples89:return
        digest=sha256(region).hexdigest()
        assert digest not in self.samples89.values()
        self.samples89[index]=digest
        self.record('sample'+str(index),pic,tick)
        if len(self.samples89)==4:
            self.phase='end'
            self.closing.set()


class StationAV(Station):
    start_mode=3


class MapSamples(Samples):
    stock_boot=False


class MapStation(Station):
    stock_boot=False


if __name__=='__main__':
    tag,=sys.argv[1:]
    if tag.startswith('alone89mapStationAV'):run(tag,candidate=50,trial=StationAV)
    elif tag=='alone89mapStation5':run(tag,candidate=50,trial=MapStation)
    elif tag=='alone89mapSamples2':run(tag,candidate=51,trial=MapSamples)
    elif tag.startswith('alone89mapStation'):run(tag,candidate=50,trial=Station)
    elif tag.startswith('alone89mapSamples'):run(tag,candidate=51,trial=Samples)
    else:raise ValueError('new display observation only')

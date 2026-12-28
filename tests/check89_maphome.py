"""Unconnected PC44 Home / full map / Home / full map control, no AA or phone."""
import os,sys,json
from hashlib import sha256
from time import monotonic
from check89_display import Observed,PIN,NAV
from check89_navikey import HOME,MAP,BUTTON,ENTRY,distinct,reference,screen,map_match
from check89_live import (chain,ROOT,lab,ROM,v,Event,SimpleQueue,read_sectors,read_files,
                          mount,PINS,config,PREF)

FOOT=(0,420,800,480)
WHOLE=(0,397,400,480)


class Control(Observed):
    menu_requested=True
    auto_projection=True

    def prep(self):
        self.home=reference('home.png',HOME)
        self.full=reference('base-map.png',MAP)
        self.phase='home1'
        self.elapsed=None
        self.previews=0
        self.maps=[]
        self.contacts=[]
        self.observe_owners()

    def inspect_projection(self):
        raise AssertionError('not an unconnected control')

    def publish_frame(self):
        v.NativeMenuVideoRun.publish_frame(self)
        tick=self.clock_ticks()
        if tick>32_000_000 or (self.elapsed is not None and tick-self.elapsed>=8*v.GUEST_TICKS_PER_SECOND):
            self.stop_reason='missing '+self.phase
            self.closing.set()
            return
        if not self.last_frame:return
        pic=screen(self.last_frame)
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
        uart=self.uart.output
        enter,leave=(uart.count(b'I30_HOME '+name) for name in (b'enter',b'leave'))
        i=len(self.maps)+1
        if self.phase=='home'+str(i):
            if (enter,leave)!=(i,i-1):return
            if not all(pic.crop(box)==self.home.crop(box) for box in (BUTTON,WHOLE)):return
            x,y=200,438
            next_phase='map'+str(i)
        else:
            if (enter,leave)!=(i,i):return
            # Eligibility to tap the real icon, not a full-screen pass.
            if not all(pic.crop(box)==self.full.crop(box) for box in (ENTRY,FOOT)):return
            self.maps.append(pic)
            x,y=142,34
            next_phase='home2' if i==1 else 'end'
        self.contacts.append(dict(tick=tick,state=self.phase,
            frame=sha256(self.last_frame).hexdigest(),tap=[x,y] if next_phase!='end' else None))
        pic.save(self.output.parent/(self.phase+'.png'))
        print('map-button',self.phase,tick,flush=True)
        self.phase=next_phase
        self.elapsed=tick
        if next_phase=='end':self.closing.set()
        else:self.tap(x,y)

    def conclude(self,stop):
        equal=len(self.maps)==2 and map_match(*self.maps)
        full=[distinct(pic,self.full) for pic in self.maps]
        result=dict(physical=False,tag=self.output.parent.name,stop=stop,reference=MAP,
            active_phone=self.phone_port is not None,first_frame=v.FIRST_FRAME in self.uart.output,
            observations=[[*k,n] for k,n in sorted(self.disp.items())],
            changes=self.changes,operator=self.contacts,fail=self.stop_reason,
            original=full,repeated=equal,phase=self.phase,tick=self.clock_ticks())
        with (self.output.parent/'map-only.json').open('x') as f:json.dump(result,f,indent=2)
        print(stop,self.phase,full,equal,flush=True)
        assert stop=='guest_stopped' and equal and not self.stop_reason and self.phone_port is None
        assert self.phase=='end' and not result['first_frame'] and len(self.contacts)==4
        assert all(v['all_outside_clock'] is None for v in full),'map differs from pinned reference'


def run(tag,*,candidate=None,trial=None):
    if not __debug__ or not tag.startswith('alone89map') or not tag.isalnum():
        raise ValueError('isolated PC directory')
    if trial is not None:
        if candidate not in (50,51) or not issubclass(trial,Control):
            raise ValueError('offline Home observations only')
    elif candidate is not None:raise ValueError('missing trial')
    assert lab.disk_usage(lab.WORK).free>10<<30 and all(lab.file_hash(p)==PINS[p] for p in (ROM,lab.CLOCK))
    os.environ['GD13MY_CLOCK_DLL']=str(lab.CLOCK)
    v.kernel.VIRTUAL_CPU_UNITS_PER_SECOND=4500000
    v.verify_stock(v.NAVIGATION,lab.NAV.read_bytes())
    out=ROOT/tag
    out.mkdir()
    js,app=chain('enhanced')
    assert app[NAV].hex()==PIN
    with (lab.hold(lab.STOCK,lab.MEDIA,js), lab.MEDIA.open('rb') as m,lab.STOCK.open('rb') as a):
        image=v.AppPartitionOverlay(m,a)
        parts,sectors=read_sectors(image,js)
        with mount(image,parts,sectors,0) as fs:assert read_files(fs)==app
        assert sha256(config(image,parts,sectors)).hexdigest()==PREF
        if trial:
            from check89_renderer import install
            proof=install(image,parts,sectors,app,profile=candidate)
            assert sha256(config(image,parts,sectors)).hexdigest()==PREF
        image.seek(0)
        start=lab.DISK_START_LBA
        card=v.ReadOnlyHsMmc(image,first_lba=start,writable_lbas=(start,start+lab.MEDIA.stat().st_size//512))
        card.initial_sectors.update(sectors)
        # Standalone panel tests use the same unassisted PC controls as
        # the factory camera run. Do not recalibrate a saved DiskA3.
        assisted=not trial or not trial.stock_boot
        g=(trial or Control)(ROM.read_bytes(),card,v.IgnoreViewerMessages(),SimpleQueue(),Event(),Event(),
               out/'test',musb=None,auto_calibrate=assisted,usb_clock_units=64000000,
               display_mode=2 if assisted else trial.start_mode,controls=None if assisted else SimpleQueue(),
               virtual_bluetooth=True,virtual_radio=True,virtual_dmb=True,dmb_connected=False,
               virtual_camera=True,assist_navi_start=assisted,assist_touch_calibration=assisted)
        g.stock_renderer=v.GuestGL(g,lab.NAV)
        try:
            if trial:g.proof=proof
            g.prep()
            stop=g.run_window(700)['stop']
            if trial:
                before=config(image,parts,sectors)
                after=config(image,parts,card.initial_sectors|card.overlay)
                g.pref89=dict(size=len(after),before=sha256(before).hexdigest(),after=sha256(after).hexdigest(),
                              different=sum(i!=j for i,j in zip(before,after))+abs(len(before)-len(after)))
                if len(before)==len(after):
                    # Positions only. Never export the contents of saved settings.
                    g.pref89['offsets']=[i for i,(a,b) in enumerate(zip(before,after)) if a!=b][:32]
                with (out/'settings89.json').open('x') as f:json.dump(g.pref89,f)
                assert sha256(before).hexdigest()==PREF and len(before)==8118
            g.conclude(stop)
            if trial:assert after==before
        finally:g.stock_renderer.close()


if __name__=='__main__':run(*sys.argv[1:])

"""One CE Home contact, then two MICOM NAVI keys on a single PC-only SW session."""
from hashlib import sha256
from PIL import Image,ImageChops
import sys

from check89_guest import Guest,main,v
from check89_pilot import marker
from oasis88_package import DOC
from view_gd13my import NAVIGATION_MENU_PACKET

def resume_failure(peer):
    """Report only the already captured synthetic frames, after a failed check."""
    fields=('n','tick','x','hits','reason','sha256')
    report=dict(first_resume_keyframe=bool(peer.timing[30]['keyframe']),
                failed_scans=[{k:s[k] for k in fields if k in s}
                              for s in peer.surfaces[30:] if not s['ok']])
    # route_end never runs on an assertion. Preserve the frame already held
    # by Home46 only for the isolated 2216 peer, after the failed verdict.
    machine=getattr(peer,'machine',None)
    retained=getattr(machine,'bad_frame89',None)
    if retained and report['failed_scans']:
        from check89_guest import ROOT
        folder=machine.output.parent
        if folder==ROOT/'mtls89renderFooter174x2216':
            try:
                report['saved_scan']=save_failed_scan(folder,retained,report['failed_scans'][0])
            except (OSError,ValueError) as error:
                report['save_error']=type(error).__name__
    return report


def save_failed_scan(folder,retained,failed):
    n,raw=retained
    if (type(n) is not int or not 31<=n<=42 or n!=failed['n'] or
            not raw.startswith(HEADER) or len(raw)!=len(HEADER)+800*480*3 or
            sha256(raw).hexdigest()!=failed.get('sha256') or folder.resolve(strict=True)!=folder):
        raise ValueError('unmatched resume scan')
    path=folder/f'failed-resume-{n}.ppm'
    with path.open('xb') as out:out.write(raw)
    if path.read_bytes()!=raw:raise OSError('scan reread failed')
    return path.name


HOME='8b7b17c4b04baf1ab1f7c2009b84c4a6ad4d474b49df211e9fad62eb26376c35'
MAP='ac683cbb9209ffb753f4f84beb989aa0e6ea69e4d07497d94d95f7f172add6c6'
HEADER=b'P6\n800 480\n255\n'
BUTTON=(544,8,784,52)
CLOCK=(189,10,286,57)
PARK=b'O62 park\r\n'
RESUME=b'O62 resume\r\n'
WHY=b'busy absent thread owner stock tpeg shot declined'.split()


def reference(filename,pin):
    f=DOC/'oasis88'/filename
    assert f.resolve()==f and sha256(f.read_bytes()).hexdigest()==pin
    with Image.open(f) as image:
        assert image.size==(800,480)
        return image.convert('RGB')


def screen(frame):
    if frame and frame.startswith(HEADER) and len(frame)==len(HEADER)+1152000:
        return Image.frombytes('RGB',(800,480),frame[len(HEADER):])


ENTRY=(104,7,180,61)


def distinct(image,ref):
    delta=ImageChops.difference(image,ref)
    delta.paste((0,0,0),CLOCK)
    box=delta.getbbox()
    entry_changed=delta.crop(ENTRY).getbbox() is not None
    delta.paste((0,0,0),ENTRY)
    return dict(all_outside_clock=box,entry_changed=entry_changed,
                other=delta.getbbox(),other_pixels=sum(bool(any(p)) for p in delta.getdata()))


def map_match(image,reference):
    # Existing independent full CE map. Every pixel outside its changing clock
    # must match, including every map button. Save the entire actual frame too.
    box=ImageChops.difference(image,reference).getbbox()
    return not box or (CLOCK[0]<=box[0] and CLOCK[1]<=box[1] and
                       box[2]<=CLOCK[2] and box[3]<=CLOCK[3])


class Navi(Guest):
    def route_begin(self):
        self.home=reference('home.png',HOME)
        self.full=reference('base-map.png',MAP)
        self.history=[]
        self.phase='launch'
        self.auto_projection=True
        # First GOP. The virtual peer supplies the second IDR only on a
        # resumed focus grant. Audio and guidance keep their usual credits.
        self.phone_port.frames=30
        self.owner89=self.phone_port.tls
        self.map_tick=None
        self.last_delta=None
        self.last_counts=None
        self.last_map=None

    def report_key(self,name):
        p=self.phone_port
        u=self.uart.output
        event=dict(tick=self.clock_ticks(),name=name,video=p.acks,
                   parks=u.count(PARK),returns=u.count(RESUME),
                   focus=list(p.focus_history),image=sha256(self.last_frame).hexdigest())
        self.history.append(event)
        print('key89',event,flush=True)
        with (self.output.parent/('nav-'+name+'.png')).open('xb') as f:
            screen(self.last_frame).save(f,format='PNG')

    def launch_ready(self,pic):
        return True

    def publish_frame(self):
        self.menu_requested=True  # never send the launcher's automatic menu key
        super().publish_frame()
        p=self.phone_port
        u=self.uart.output
        counts=[u.count(b'O62 '+x) for x in WHY]
        now=(u.count(b'I30_HOME enter'),u.count(b'I30_HOME leave'),
             u.count(PARK),u.count(RESUME),u.count(b'OnHardKey_NAVIMENU'),counts,list(p.focus_history))
        if self.last_counts!=now:
            print('route89',self.clock_ticks(),now,flush=True)
            self.last_counts=now
        if self.phase=='launch' and self.navigation_ready and now[0]>now[1]:
            pic=screen(self.last_frame)
            if (pic and pic.crop(BUTTON).tobytes()==self.home.crop(BUTTON).tobytes()
                    and self.launch_ready(pic)):
                self.report_key('home')
                self.phase='projected'
                self.projection_tap_sent=True
                self.tap(664,30)

    def inspect_projection(self):
        if self.phase=='end':
            return super().inspect_projection()
        v.WindowedRun.publish_frame(self)
        p=self.phone_port
        u=self.uart.output
        if self.phase=='launch':
            raise AssertionError('AA started before Home contact')
        if self.phase=='projected':
            if (p.acks==30 and p.pcm_stopped and p.guide_acks==12 and p.focus==1
                    and marker(self.last_frame,29*11)['ok']):
                assert not p.in_flight and p.sent==30 and p.sent_au==66
                self.report_key('before')
                self.phase='park'
                self.submit_input(NAVIGATION_MENU_PACKET,self.clock_ticks())
        elif self.phase=='park' and u.count(PARK)==1 and p.focus==2:
            pic=screen(self.last_frame)
            if pic is None:return
            self.last_map=self.last_frame
            delta=ImageChops.difference(pic,self.full).getbbox()
            if self.last_delta!=delta:
                self.last_delta=delta
                print('map89',self.clock_ticks(),delta,flush=True)
            # The native receiver rejects a second key inside its 450ms debounce.
            # Gate the test on its observable map and on a fresh user operation.
            if map_match(pic,self.full):
                if self.map_tick is None:
                    self.report_key('map')
                    self.map_tick=self.clock_ticks()
                if (self.clock_ticks()-self.map_tick)*1000>=450*v.GUEST_TICKS_PER_SECOND:
                    assert p.sent==30 and not p.in_flight and not u.count(RESUME)
                    self.request_return()
        elif self.phase=='return' and u.count(RESUME)==1 and p.focus==1:
            assert p.sent==p.acks==30 and not p.in_flight
            self.report_key('granted')
            p.frames=42
            self.phase='picture'
        elif self.phase=='picture' and p.acks==42 and marker(self.last_frame,41*11)['ok']:
            assert p.timing[30]['keyframe'] and all(r['ok'] for r in p.surfaces[30:]),resume_failure(p)
            self.report_key('back')
            self.phase='end'

    def request_return(self):
        self.report_key('second')
        self.phase='return'
        self.submit_input(NAVIGATION_MENU_PACKET,self.clock_ticks())

    def route_end(self):
        p=self.phone_port
        u=self.uart.output
        same=p.tls is self.owner89 and p.steps.count('discovery')==1
        if self.phase!='end' and self.last_map:
            screen(self.last_map).save(self.output.parent/'nav-incomplete.png')
        ok=(self.phase=='end' and same and
            p.focus_history==[1,2,1] and u.count(PARK)==u.count(RESUME)==1 and
            p.sent==p.acks==42 and p.guide_acks==12 and p.sent_au==66 and
            not any(u.count(b'O62 '+x) for x in WHY))
        return dict(phase=self.phase,same_session=same,events=self.history,
                    counts=self.last_counts,returned=ok)


if __name__=='__main__':
    tag,=sys.argv[1:]
    if not tag.startswith('mtls89nav'):raise ValueError('separate route directory required')
    main(tag,'retire','stages',guest=Navi,home=True)

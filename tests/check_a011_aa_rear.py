"""One virtual R13 AA session. Inject only a MICOM reverse input on the PC simulator."""
from hashlib import sha256
import json
import sys
from types import SimpleNamespace

from check111_controls import Controls,TAGS,ROOT
from check89_guest import Guest,main,v
from check89_navikey import marker
from check_a011_controls import REAR_R13,R13,REAR_R14,R14,REAR_R15,R15,receipts,summary
from oasis74_camera import state
from oasis75_camera import FirstField,acquisition,STOCK_KEY_PIXELS,STOCK_PRIMARY

TAG=TAGS[64]+REAR_R13
HOLD_TICKS=1_000_000  # same R hold as check89_live


def assess(rows):
    """The long trace can never substitute for the first eight pairs."""
    if (len(rows)<2 or rows[0]['event']!='capture74' or rows[-1]['event']!='clear'
            or rows[-1]['ticks']-rows[0]['ticks']<HOLD_TICKS):
        raise ValueError('missing gear edges')
    return check_fields(rows)


def check_fields(rows):
    fields=rows[1:-1]
    if len(fields)!=128:raise ValueError('require exactly 64 recorded pairs')
    if any(r['event']!='camera75' or not rows[0]['ticks']<=r['tick75']<=rows[-1]['ticks']
           for r in fields):
        raise ValueError('unpaired camera trace')
    result={}
    for n in (8,64):
        part=fields[:2*n]
        try:
            if len(part)!=2*n:raise ValueError('short capture')
            if any(r.get('video_number')!=r['expected'] for r in part):
                raise ValueError('unverified camera plane')
            if any((r.get('primary565')!=STOCK_PRIMARY or r['keys']!=STOCK_KEY_PIXELS)
                   for r in part if r['number'] is not None):
                raise ValueError('stock 23223-pixel foreground mismatch')
            evidence,=acquisition([rows[0],*part,rows[-1]])
            if evidence['pairs']!=n:raise ValueError('wrong pair count')
            result[str(n)]=dict(ok=True,**evidence)
        except ValueError as exc:
            result[str(n)]=dict(ok=False,reason=str(exc))
    return result


class Rear(Controls):
    recording=TAG
    def route_begin(self):
        super().route_begin()
        if self.output.parent!=ROOT/self.recording or self.rear_camera.frame_observer is not None:
            raise ValueError('dedicated virtual R13 path required')
        from emulate_gd13my import TIMER_HZ
        assert TIMER_HZ==v.GUEST_TICKS_PER_SECOND==32768
        self.rear_camera.now=lambda:self.clock_ticks()/TIMER_HZ
        self.fields=[]
        self.gear_tick=self.clear_tick=None

    def remember(self,event,**fields):
        row=dict(event=event,ticks=self.clock_ticks(),**fields)
        self.fields.append(row)
        with (self.output.parent/'aa-rear.jsonl').open('a',encoding='ascii') as stream:
            stream.write(json.dumps(row)+'\n')

    def inspect_projection(self):
        if self.phase=='end':return Guest.inspect_projection(self)
        v.WindowedRun.publish_frame(self)
        p=self.phone_port
        cam=self.rear_camera
        tick=self.clock_ticks()
        if self.phase=='projected':
            if not (p.acks==30 and p.pcm_stopped and p.guide_acks==12 and p.focus==1
                    and marker(self.last_frame,29*11)['ok']):return
            assert self.navigation_ready and not p.in_flight and p.sent==30 and p.sent_au==66
            assert cam.started is None and not self.fields and p.tls is self.owner89
            self.report_key('before')
            self.gear_tick=tick
            self.remember('capture74',edge='request',epoch=1,isp=state(cam))
            proxy=SimpleNamespace(rear_camera=cam,display=self.display,starts=1,
                record=self.remember,clock_ticks=self.clock_ticks,cpu=self.cpu,
                args=SimpleNamespace(ddi76=True),contains_ram=self.contains_ram)
            self.probe=FirstField(proxy,trace_frames=64)
            self.probe.minimum_pairs=64
            cam.frame_observer=self.probe
            self.phase='reverse'
            self.micom.report_rear_view(True)
        elif self.phase=='reverse':
            if tick-self.gear_tick<HOLD_TICKS:return
            self.report_key('camera')
            self.clear_tick=tick
            self.remember('clear',numbers=len(self.probe.seen),isp=state(cam))
            self.micom.report_rear_view(False)
            self.phase='released'
        elif self.phase=='released':
            if cam.started is None and p.focus==1:
                assert p.tls is self.owner89 and p.sent==p.acks==30 and not p.in_flight
                self.report_key('released')
                p.frames=42
                self.phase='picture'
        elif self.phase=='picture':
            if p.acks==42 and marker(self.last_frame,41*11)['ok']:
                self.report_key('back')
                self.phase='end'
        else:raise ValueError('unexpected AA state')
        if self.clear_tick is not None and self.phase!='end' and tick-self.clear_tick>10*32768:
            self.report_key('incomplete')
            self.closing.set()

    def route_end(self):
        p=self.phone_port
        same=p.tls is self.owner89 and p.steps.count('discovery')==1
        ok=(self.phase=='end' and same and p.focus==1 and p.sent==p.acks==42
            and p.guide_acks==12 and p.sent_au==66 and p.timing[30]['keyframe']
            and len(p.surfaces)==42 and all(r['ok'] for r in p.surfaces)
            and self.rear_camera.started is None and not self.rear_camera.irq_pending())
        try:camera=assess(self.fields)
        except ValueError as e:camera={'failure':str(e)}
        passed=all(camera.get(n,{}).get('ok') for n in ('8','64'))
        return dict(phase=self.phase,events=self.history,same_session=same,aa_return=ok,
                    focus=p.focus_history,camera=camera,returned=bool(ok and passed))


class InstalledR14(Rear):
    recording=TAGS[64]+REAR_R14


class InstalledR15(Rear):
    recording=TAGS[64]+REAR_R15


def audit(*,integrated=False,side93=False):
    from check194_route import frames
    if side93 and not integrated:
        raise ValueError('R15 requires the full audio and timing audit')
    rev,number=(R15,REAR_R15) if side93 else (R14,REAR_R14) if integrated else (R13,REAR_R13)
    root=ROOT/(TAGS[64]+number)
    assert root.resolve(strict=True)==root
    raw=(root/'aa-rear.jsonl').read_bytes()
    camera=assess([json.loads(line) for line in raw.splitlines()])
    session=json.loads((root/'closed89.json').read_bytes())
    assert session['renderer']==summary(receipts(rev))
    clock=json.loads((root/'clock89.json').read_bytes())
    assert clock['discovery'] and not clock['terminal_time_error'] and clock['tick_hz']==32768
    (guest,utc),=clock['elapsed_utc_ms']
    assert abs(guest-utc)<=2000
    assert not any(session['capture'].get(k,0) for k in ('reset_discard_bytes','queued_bytes',
                                                        'output_errors','dropped_source_frames'))
    route=session['navi']
    assert camera==route['camera'] and route['returned'] and route['aa_return']
    assert route['same_session'] and all(camera[n]['ok'] for n in ('8','64'))
    assert [r['name'] for r in route['events']]==['home','before','camera','released','back']
    assert [r['video'] for r in route['events']]==[0,30,30,30,42]
    from PIL import Image
    for event in route['events']:
        with Image.open(root/('nav-'+event['name']+'.png')) as frame:
            assert frame.mode=='RGB' and frame.size==(800,480)
            assert sha256(b'P6\n800 480\n255\n'+frame.tobytes()).hexdigest()==event['image']
    assert session['stop']=='guest_stopped' and session['video']==session['frames']==42
    assert session['guide']==12 and session['audio_sent']==66 and not session['saf']['pending']
    assert all(session[k] for k in ('tls','asc','media','restart','exit_seen','goodbye','lcd'))
    for ack,surface,(wire,screen) in zip(session['ack'],session['surfaces'],frames(),strict=True):
        assert ack['h264_sha256']==wire and surface['sha256']==screen and surface['ok']
    result=dict(version=rev,physical=False,phone=False,trial=number,trace=sha256(raw).hexdigest(),
                route=route,exact_565=42,simultaneous_audio=False,release=False)
    if integrated:
        ticks=[x['tick'] for x in session['surfaces']]
        _,start,clear,resume,end=[x['tick'] for x in route['events']]
        assert len(ticks)==42 and ticks[29]<=start<clear<=resume<=ticks[30]<=ticks[-1]<=end
        calls=session['wave_submissions']
        assert calls and all(c['result']==0 and c['end']>=c['begin'] for c in calls)
        assert any(c['nonzero'] for c in calls)
        def gap(part):
            assert all(a<b for a,b in zip(part,part[1:]))
            return max(b-a for a,b in zip(part,part[1:]))
        result.update(tick_hz=32768,across_reverse_ticks=ticks[30]-ticks[29],
                      max_gap_before_ticks=gap(ticks[:30]),max_gap_after_ticks=gap(ticks[30:]),
                      resume_to_surface_ticks=ticks[30]-resume,submissions=len(calls),
                      nonzero=sum(bool(c['nonzero']) for c in calls),guide=session['guide'],
                      audio_units=session['audio_sent'],receiver=session['renderer']['receiver'],
                      cold=session['renderer']['cold'],closed=sha256((root/'closed89.json').read_bytes()).hexdigest())
    return result


def run(args):
    if __debug__ and args in (['--audit-r15'],['--run-r15']):
        if args==['--run-r15']:
            if (ROOT/InstalledR15.recording).exists():raise ValueError('preserve R15 trial')
            receipts(R15)
            main(InstalledR15.recording,'retire','stages',guest=InstalledR15,home=True,renderer=64,
                 route170=True,worker194=True,menu_a011=True)
        print(json.dumps(audit(integrated=True,side93=True),indent=2,allow_nan=False))
        return
    if __debug__ and args in (['--audit-r14'],['--run-r14']):
        if args==['--run-r14']:
            if (ROOT/InstalledR14.recording).exists():raise ValueError('preserve installed R14 trial')
            receipts(R14)
            main(InstalledR14.recording,'retire','stages',guest=InstalledR14,home=True,renderer=64,
                 route170=True,worker194=True,menu_a011=True)
        print(json.dumps(audit(integrated=True),indent=2,allow_nan=False))
        return
    if not __debug__ or args not in (['--audit'],['--run']):
        raise ValueError('one explicit PC mode required')
    if args==['--run']:
        if (ROOT/TAG).exists():raise ValueError('preserve original trial')
        main(TAG,'retire','stages',guest=Rear,home=True,renderer=64,route170=True,
             worker194=True,menu_a011=True)
    print(json.dumps(audit(),indent=2,allow_nan=False))


if __name__=='__main__':
    from check_a011_aa_rear import run as launch
    launch(sys.argv[1:])

"""Separate virtual R13 rear trial after 2227. Observe existing .061 paint and loader markers."""
from hashlib import sha256
import json
import sys

from check_a011_aa_rear import Rear,ROOT,TAGS,TAG as ORIGINAL,main,R13
from check_a011_controls import PAINT_R13,receipts
from check_a011_aa_rear_rejection import PINS

TAG=TAGS[64]+PAINT_R13


def prior():
    if not __debug__ or TAG==ORIGINAL:raise ValueError('isolated trace only')
    for name,pin in PINS.items():
        path=ROOT/ORIGINAL/name
        if path.resolve(strict=True)!=path or sha256(path.read_bytes()).hexdigest()!=pin:
            raise ValueError('prior rejection must be preserved')


class Watch:
    """Use the existing map-trial probes without touching AA or the camera producer."""
    owner80=stack80=None
    sample80=0
    layers80=True

    def __init__(self,guest):
        from check89_gcwatch import Observer
        from check89_live import Origin89
        from check89_path import Dispatch,APP
        from check_a011_camera import verify_radio,enhanced_media
        from check_a011_readback import record
        from unicorn import UC_HOOK_CODE
        app={APP:bytes.fromhex(record('enhanced',R13)['files'][APP])}
        verify_radio(R13,app)
        self.guest=guest
        self.cpu=guest.cpu
        self.clock_ticks=guest.clock_ticks
        self.contains_ram=guest.contains_ram
        self.log=[]
        self.sites80=Origin89.sites80
        self.gc89=Observer(self,enhanced_media(R13))
        self.dispatch89=Dispatch(self,app,'a011r13-enhanced')
        for pc in self.sites80:
            self.cpu.hook_add(UC_HOOK_CODE,self.observe,begin=pc,end=pc)

    @property
    def clock_units(self):
        return self.guest.clock_units

    @property
    def reverse64(self):
        return self.guest.phase=='reverse'

    @property
    def complete89(self):
        return not self.reverse64

    def observe(self,c,pc,size,ctx):
        if self.reverse64:
            from check89_live import Origin89
            Origin89.observe(self,c,pc,size,ctx)

    def log79(self,kind,**data):
        if len(self.log)>=256:raise ValueError('unbounded draw trace')
        self.log.append(dict(kind=kind,tick=self.clock_ticks(),frames=self.guest.rear_camera.frames,
                             pc=data['pc']))


class Paint(Rear):
    recording=TAG

    def route_begin(self):
        prior()
        super().route_begin()
        self.watch=Watch(self)

    def route_end(self):
        route=super().route_end()
        record=dict(trial=PAINT_R13,physical=False,draw=self.watch.log,loader=self.watch.gc89.report())
        with (self.output.parent/'rear-paint.json').open('x',encoding='ascii') as f:
            json.dump(record,f)
        return route


def launch():
    if sys.argv[1:]!=['--run']:raise ValueError('explicit isolated recording required')
    prior()
    if (ROOT/TAG).exists():raise ValueError('never overwrite a prior trial')
    receipts(R13)
    main(TAG,'retire','stages',guest=Paint,home=True,renderer=64,route170=True,
         worker194=True,menu_a011=True)


def diagnose(*,layers=False,warning=False):
    """Observe the trace even on a failed gate. Keep the strict verdict and original exit."""
    from check_a011_aa_rear import assess,STOCK_PRIMARY,STOCK_KEY_PIXELS,summary
    from check_a011_clock_return import elapsed
    from check194_route import frames
    from PIL import Image
    prior()
    from check_a011_controls import LAYERS_R13,WARNING_R14,DISPATCH_R14
    assert not (layers and warning)
    number=DISPATCH_R14 if warning==DISPATCH_R14 else WARNING_R14 if warning else LAYERS_R13 if layers else PAINT_R13
    root=ROOT/(TAGS[64]+number)
    pins={}
    def read(name):
        path=root/name
        assert path.resolve(strict=True)==path
        raw=path.read_bytes()
        pins[name]=sha256(raw).hexdigest()
        return raw
    data=json.loads(read('rear-paint.json'))
    assert data['physical'] is False and data['trial']==number
    rows=list(map(json.loads,read('aa-rear.jsonl').splitlines()))
    result=assess(rows)
    session=json.loads(read('closed89.json'))
    route=session['navi']
    expected=summary(receipts(R13))
    if warning:
        from check_a011_r14_warning import PIN,DISPATCH_PIN
        expected=dict(expected,ram_trial='warning-'+number,av_trial=DISPATCH_PIN if number==DISPATCH_R14 else PIN)
    assert session['renderer']==expected
    clock=elapsed(json.loads(read('clock89.json')))
    events=route['events']
    assert [r['name'] for r in events]==['home','before','camera','released','back']
    assert [r['video'] for r in events]==[0,30,30,30,42]
    t,clear=rows[0]['ticks'],rows[-1]['ticks']
    assert (events[1]['tick'],events[2]['tick'])==(t,clear)
    assert route['aa_return'] and route['same_session'] and route['camera']==result
    assert route['focus']==[1,2,1] and len(rows)==130
    assert route['returned']==all(result[k]['ok'] for k in ('8','64'))
    assert not any(session['capture'].get(k,0) for k in ('reset_discard_bytes','queued_bytes',
                                                        'output_errors','dropped_source_frames'))
    assert session['stop']=='guest_stopped' and session['video']==session['frames']==42
    assert session['guide']==12 and session['audio_sent']==66 and not session['saf']['pending']
    assert all(session[k] for k in ('tls','asc','media','restart','exit_seen','goodbye','lcd'))
    assert len(session['ack'])==42
    for ack,surface,(wire,screen) in zip(session['ack'],session['surfaces'],frames(),strict=True):
        assert ack['h264_sha256']==wire and surface['sha256']==screen and surface['ok']
    for event in events:
        path=root/('nav-'+event['name']+'.png')
        assert path.resolve(strict=True)==path
        with Image.open(path) as frame:
            assert frame.mode=='RGB' and frame.size==(800,480)
            assert sha256(b'P6\n800 480\n255\n'+frame.tobytes()).hexdigest()==event['image']
    loader=data['loader']
    assert loader['bound'] and not loader['active']
    calls=[dict(id=a[0],begin=a[2]-t,end=a[4]-t,rc=a[5]) for a in loader['events']
           if a[0] in (177,178,674) and a[2]<clear]
    transitions=[]
    for i,row in enumerate(rows[1:-1]):
        assert row['edge']==('dma','w1c')[i%2] and row['seq']==i//2+1
        assert row['video_number']==row['expected']==i//2
        assert row['asserted']==(i%2==0) and row['status']==(0 if i%2 else 256)
        assert row['key']==0xf818 and t<=row['tick75']<=clear
        if i:assert rows[i]['tick75']<=row['tick75']
        if row['keys']==384000:
            assert row['primary565']==sha256((0xf818).to_bytes(2,'little')*384000).hexdigest()
        valid=(row['keys']==STOCK_KEY_PIXELS and row['primary565']==STOCK_PRIMARY and
               row['number']==row['expected'])
        if not transitions or (transitions[-1]['complete'],transitions[-1]['keys'])!=(valid,row['keys']):
            transitions.append(dict(seq=row['seq'],edge=row['edge'],tick=row['tick75']-t,
                                    complete=valid,keys=row['keys']))
    draw=[dict(r,tick=r['tick']-t) for r in data['draw']]
    assert all(0<=r['tick']<=clear-t for r in draw)
    return dict(trial=number,version=R13,physical=False,release=False,phone=False,
                instrumented=True,rate=32768,pins=pins,prior=PINS,clock=clock,route=route,
                ack=42,exact_565=42,guide=12,audio_units=66,simultaneous_audio=False,
                transitions=transitions,loader=calls,draw=draw)


if __name__=='__main__':
    from check_a011_aa_paint import launch as start
    if sys.argv[1:]==['--audit']:print(json.dumps(diagnose(),indent=2,allow_nan=False))
    else:start()

"""Current split-capable receiver in USB mode with PC64 controls, RAM and test peer only."""
import sys
import json
from hashlib import sha256
from check174_route import ROOT,TAGS,Controls,main,renderer,audit,compare,EXPECTED


def frames():
    """Recreate every exact AU with the same four host CPUs, decode independently."""
    import av
    from fractions import Fraction
    import numpy as np
    y=np.arange(256,dtype=np.int32)
    l=298*(y-16)+128
    rgb=np.stack(((l+409*112)>>8,(l+100*38-208*112)>>8,(l-516*38)>>8),axis=1).clip(0,255)
    rr,gg,bb=(rgb>>[3,2,3]).T
    lut=np.stack([(rr<<3)|(rr>>2),(gg<<2)|(gg>>4),(bb<<3)|(bb>>2)],axis=1).astype('uint8')
    enc=av.CodecContext.create('libx264','w')
    enc.width,enc.height,enc.pix_fmt=800,480,'yuv420p'
    enc.time_base=Fraction(1,30)
    enc.options={'preset':'ultrafast','tune':'zerolatency','profile':'baseline','g':'30','sc_threshold':'0'}
    dec=av.CodecContext.create('h264','r')
    dec.thread_count=1
    for i in range(42):
        f=av.VideoFrame(800,480,'yuv420p')
        f.pts=i
        for plane,v in zip(f.planes,(81,90,240)):
            plane.update(bytes([v])*plane.buffer_size)
        for j in range(16,48):
            pos=j*f.planes[0].line_size+i*11
            memoryview(f.planes[0])[pos:pos+64]=bytes([235])*64
        p,=enc.encode(f)
        z,=dec.decode(av.Packet(bytes(p)))
        yuv=z.to_ndarray(format='yuv420p')
        assert (yuv[480:600]==90).all() and (yuv[600:]==240).all()
        out=lut[yuv[:480]]
        yield sha256(bytes(p)).hexdigest(),sha256(b'P6\n800 480\n255\n'+out.tobytes()).hexdigest()


def evidence(n,*,menu_a011=False):
    folder=ROOT/(TAGS[64]+n)
    control=ROOT/(TAGS[64]+'1742')
    r=audit(n,64)
    original=json.loads((control/'footer174.json').read_bytes())['checked']
    now=compare(64,n)
    assert now['match'] and now['footer']==EXPECTED and not now['delta']['pixels']
    assert r['visits']==23 and r['frames']==42 and r['aac']==66 and r['guide']==12
    assert r['restore']['pixels']==0 and r['signal']['coincident']>0
    assert r['rgb'].keys()==original['rgb'].keys() and len(r['rgb'])==30
    changed=[key for key,value in r['rgb'].items() if value!=original['rgb'][key]]
    assert changed==['before','back']
    prior,current=[json.loads((p/'closed89.json').read_bytes()) for p in (control,folder)]
    if menu_a011:
        from check_a011_controls import PANELS,receipts,summary
        assert n in PANELS and current['renderer']==summary(receipts(PANELS[n]))
    else:
        assert current['renderer']==prior['renderer']|dict(worker194=dict(
            preserved=505,bytes=250368,padding=8192,physical=False))
    assert current['pilot']==prior['pilot']
    assert [a['h264_sha256'] for a in current['ack']]==[a['h264_sha256'] for a in prior['ack']]
    for record in (prior,current):
        assert len(record['surfaces'])==42 and not record['saf']['pending']
        assert not any(record['capture'].get(k,0) for k in ('reset_discard_bytes','queued_bytes',
                                                            'output_errors','dropped_source_frames'))
        for i,s in enumerate(record['surfaces']):
            x=(i*11)%736
            assert s['ok'] and s['x']==x
    for a,s,(wire,screen) in zip(current['ack'],current['surfaces'],frames(),strict=True):
        assert a['h264_sha256']==wire and s['sha256']==screen,s['n']
    return dict(trial=n,reference='1742',camera_injected=False,physical=False,
                identical_ui=28,changed_aa=changed,exact_565=42,
                wave_bytes=[t['wave_pcm'][0][1] for t in (prior,current)],footer=now,checked=r)


if __name__=='__main__':
    n,=sys.argv[1:]
    tag=TAGS[64]+n
    if not __debug__ or not n.startswith('194') or not n.isascii() or not n.isdecimal() or (ROOT/tag).exists():
        raise ValueError('fresh PC64 SW trial required')
    target,pin,_=renderer.FOOTER
    assert sha256(target.read_bytes()).hexdigest()==pin
    main(tag,'retire','stages',guest=Controls,home=True,renderer=64,route170=True,worker194=True)
    print(json.dumps(evidence(n),indent=2))

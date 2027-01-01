"""Feature 3. Installed R4 or R6 through R12 radio and opaque DMB body, no live RF or phone."""
import json
import sys

from check178_dmb import check,controls,ROOT,TAG,Notice,main
from check_a011_controls import R4,R8,IDLE_R8,TRIALS,options,receipts,summary


def idle_receipt():
    from hashlib import sha256
    p=ROOT/(TAG+'2155')
    if p.resolve(strict=True)!=p or (p/'closed89.json').exists():
        raise ValueError('preserve the failed 2155 observation')
    data=(p/'clock89.json').read_bytes()
    assert sha256(data).hexdigest()=='67f89a983ffeb5e8053115b9e29736ee420c71f6e894680a0716de10735e76c3'
    clock=json.loads(data)
    assert clock['terminal_time_error'] and not clock['discovery']
    assert clock['elapsed_utc_ms']==[[1353,8000]]
    return IDLE_R8


def audit(version=R4,*,idle=False,retired=False):
    if idle and version!=R8:raise ValueError('idle trial is for R8 only')
    TUNER=idle_receipt() if idle else TRIALS[version][2]
    if retired:
        from check_a011_controls import R14,TUNER_CAPTURE_R14
        if idle or version!=R14:raise ValueError('R14 media trial only')
        TUNER=TUNER_CAPTURE_R14
    if TUNER is None:raise ValueError('menu-only trial')
    from check194_route import frames
    folder=ROOT/(TAG+TUNER)
    assert folder.resolve(strict=True)==folder
    row=check(TUNER)
    session=json.loads((folder/'closed89.json').read_bytes())
    assert session['renderer']==summary(receipts(version))
    assert row['same_session'] and not row['rf_signal'] and not row['phone']
    assert row['video_ack']==42 and row['underlay_visible']==0 and row['changed_pixels']==48
    for ack,surface,(wire,screen) in zip(session['ack'],session['surfaces'],frames(),strict=True):
        assert ack['h264_sha256']==wire and surface['sha256']==screen and surface['ok']
    assert not session['saf']['pending']
    assert not any(session['capture'].get(k,0) for k in ('reset_discard_bytes','queued_bytes',
                                                         'output_errors','dropped_source_frames'))
    return dict(**row,installed=session['renderer'],exact_565=42)


if __name__=='__main__':
    idle=sys.argv[1:] in (['--idle-r8'],['--audit','--idle-r8'])
    if idle:
        version,auditing=R8,sys.argv[1]=='--audit'
        TUNER=idle_receipt()
    else:
        version,auditing=options(sys.argv[1:],tuner=True)
        TUNER=TRIALS[version][2]
    if not auditing:
        if (ROOT/(TAG+TUNER)).exists():raise ValueError('preserve prior test')
        controls()
        receipts(version)
        main(TAG+TUNER,'retire','stages',guest=Notice,home=True,renderer=64,
             route170=True,worker194=True,menu_a011=True)
    if version=='A011-R15':
        from check_a011_r14_capture import verify
        from check_a011_clock_return import elapsed
        result=verify(version)
        result['clock']=elapsed(json.loads((ROOT/(TAG+TUNER)/'clock89.json').read_bytes()))
    else:
        result=audit(version,idle=idle)
    print(json.dumps(result,indent=2,allow_nan=False))

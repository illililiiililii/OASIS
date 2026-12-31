"""Feature 3. Installed R4 or R6 through R9 radio and opaque DMB body, no live RF or phone."""
import json
import sys

from check178_dmb import check,controls,ROOT,TAG,Notice,main
from check_a011_controls import R4,TRIALS,options,receipts,summary


def audit(version=R4):
    TUNER=TRIALS[version][2]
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
    version,auditing=options(sys.argv[1:])
    TUNER=TRIALS[version][2]
    if not auditing:
        if (ROOT/(TAG+TUNER)).exists():raise ValueError('preserve prior test')
        controls()
        receipts(version)
        main(TAG+TUNER,'retire','stages',guest=Notice,home=True,renderer=64,
             route170=True,worker194=True,menu_a011=True)
    print(json.dumps(audit(version),indent=2,allow_nan=False))

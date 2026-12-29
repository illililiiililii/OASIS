"""Reconcile the PC52 manual return with the independent failed map and session ledger."""
from hashlib import sha256
import json

from PIL import Image
from check89_live import ROOT
from check89_navikey import HEADER
from check89_renderer import STATUS_PIN
from check93_manual import visible_hint
from check93_status_report import inspect

BACK='940478b3c00c2731bf95c72e44a33dab1fbf0cdf4aa257a85bb3ad9203af95c1'


def verify():
    if not __debug__:
        raise ValueError('verification required')
    failure=inspect()
    directory=ROOT/'mtls89renderManual931'
    data=json.loads((directory/'closed89.json').read_bytes())
    log=(directory/'test.serial.log').read_bytes()
    assert data['kind']=='retire' and data['renderer']['trial']==STATUS_PIN
    assert data['stop']=='guest_stopped' and data['exit_seen'] and data['goodbye'] and data['tls']
    assert data['video']==data['frames']==len(data['ack'])==42 and data['restart']
    assert data['ack'][30]['keyframe'] and (data['audio_sent'],data['guide'])==(66,12)
    nav=data['navi']
    assert nav['phase']=='end' and nav['returned'] and nav['manual_key'] and nav['same_session']
    assert nav['status_visits']==len(failure['visits'])==12 and not nav['map_button_returned']
    hints=visible_hint(log)
    assert hints==[('map_return93',True),('map_return93',False)]
    assert nav['notices']==list(map(list,hints))
    assert nav['counts']==[2,2,1,1,3,[0]*8,[1,2,1]]
    seq=(b'O89 launch saved',b'O62 park',b'O63 exposed',b'CreateShot(24)',b'CreateShot(28)',
         b'CreateShot(101)',b'CreateShot(12)',b'O89 identity',b'O63 display',b'O62 resume')
    i=0
    for label in seq:
        i=log.index(label,i)+len(label)
    assert log.count(b'O62 park')==log.count(b'O62 resume')==1
    events=nav['events']
    assert [x['name'] for x in events]==['home','before','map','map-home','menu-contact',
        *failure['visits'],'missing-manual-key','granted','back']
    rgb={}
    for event in events:
        tag=event['name']
        with Image.open(directory/f'nav-{tag}.png') as im:
            assert im.mode=='RGB' and im.size==(800,480)
            raw=im.tobytes()
        assert sha256(HEADER+raw).hexdigest()==event['image']
        rgb[tag]=sha256(raw).hexdigest()
    for i,j in ((3,11),(4,10),(5,9),(6,8)):
        assert rgb[failure['visits'][i]]==rgb[failure['visits'][j]]
    assert rgb['visit7-status']==failure['status_rgb']
    assert rgb['missing-manual-key']==failure['return_rgb']
    assert rgb['back']==BACK
    key,granted,end=events[-3:]
    assert key['video']==30 and key['focus']==[1,2] and key['returns']==0
    assert end['video']==42 and end['parks']==end['returns']==1 and end['focus']==[1,2,1]
    assert key['tick']<granted['tick']<end['tick']
    return dict(profile=52,driver='retire',peer='synthetic',physical=False,assisted=True,
                same_session=True,focus=end['focus'],audio=66,guidance=12,video=end['video'],
                manual_micom_key=True,notices=nav['notices'],images=rgb,
                grant_ticks=granted['tick']-key['tick'],last_frame_ticks=end['tick']-key['tick'],
                map_button_returned=False,goodbye=True)


if __name__=='__main__':
    print(json.dumps(verify(),indent=2))

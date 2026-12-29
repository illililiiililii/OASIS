"""Validate both the new status view and the failed .061 OEM map return."""
from hashlib import sha256
import json
from PIL import Image,ImageChops

from check89_live import ROOT
from check89_navikey import HEADER,CLOCK,ENTRY,map_match
from check93_status_session import VISIT

ACTIVE='fadd9d7f050bd5de8423ac067b80e8d8a236bb3ce654e32924db1e612143081b'
ABSENT='6718b43e0532992cd011af892bcf6b29fc732a6bae405d0a97fe5136652dec72'


def inspect():
    if not __debug__:
        raise ValueError('checks required')
    folder=ROOT/'mtls89renderStatus931'
    data=json.loads((folder/'closed89.json').read_bytes())
    log=(folder/'test.serial.log').read_bytes()
    assert data['kind']=='retire' and data['tls'] and data['video']==30
    assert data['audio_sent']==66 and data['guide']==12 and not data['exit_seen']
    nav=data['navi']
    assert nav['phase']=='settings' and not nav['returned'] and nav['same_session']
    assert nav['status_visits']==12
    frames={}
    for event in nav['events']:
        name=event['name']
        with Image.open(folder/('nav-'+name+'.png')) as pic:
            im=pic.copy()
        assert im.mode=='RGB' and im.size==(800,480)
        assert sha256(HEADER+im.tobytes()).hexdigest()==event['image']
        assert name not in frames
        frames[name]=im
    visits=['visit%d-%s'%(i,t) for i,(t,_) in enumerate(VISIT[:-1])]
    tail=nav['events'][-13:]
    assert [x['name'] for x in tail]==visits+['incomplete-return']
    assert all(x['focus']==[1,2] and x['parks']==1 and x['returns']==0 and x['video']==30 for x in tail)
    elapsed=tail[-1]['tick']-tail[-2]['tick']
    assert elapsed>=18*32768
    for i,j in ((3,11),(4,10),(5,9),(6,8)):
        assert frames[visits[i]]==frames[visits[j]]
    assert sha256(frames[visits[7]].tobytes()).hexdigest()==ACTIVE
    after=frames['incomplete-return']
    assert sha256(after.tobytes()).hexdigest()==ABSENT
    assert not map_match(after,frames['map'])
    delta=ImageChops.difference(after,frames['map'])
    delta.paste((0,0,0),CLOCK)
    count=sum(any(p) for p in delta.getdata())
    assert delta.getbbox()==ENTRY and count==4104
    sequence=(b'O89 launch saved',b'O61 SW visible',b'O62 park',b'O63 exposed',
              b'CreateShot(24)',b'CreateShot(28)',b'CreateShot(101)',b'CreateShot(12)',
              b'O89 identity',b'O63 display')
    last=0
    for text in sequence:
        last=log.index(text,last)+len(text)
    assert b'O62 resume' not in log
    return dict(profile=52,peer='synthetic',driver='retire',physical=False,assisted=True,
                same_session=True,status_rgb=ACTIVE,video=30,audio=66,guidance=12,
                return_rgb=ABSENT,missing_box=ENTRY,pixels=count,elapsed_ticks=elapsed,
                visits=visits,map_return=False,goodbye=data['goodbye'],passed=False)


if __name__=='__main__':
    print(json.dumps(inspect(),indent=2))

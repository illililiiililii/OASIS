"""Collect PC53 UI captures offline. Unreviewed bodies cannot pass the audit."""
from hashlib import sha256
from PIL import Image
from check92_status import HEADER,screen_key
import json
import os
import sys
from unittest.mock import patch

import check89_renderer as renderer
import check92_status as original
from check92_status import ROOT, BACK, LAST, REFERENCE, isolated_desktop

PROFILE=(ROOT/'route96-1.pc','3f63c2aaaf351364aaf777b7625d97902a9c722ad9ac2c4a4a02577873ad5054',8)
VISIT=original.VISIT[:7]+(
    ('media',(620,240)),('media-refresh',(655,436)),('start-audio',(636,370)),
    ('connection-back',LAST),('media-again',(620,240)),('connection-again',BACK),
    ('start-back',BACK),('exit',BACK))
REVIEWED=dict(
    connection='2b5694d49a4384142bb7a4425cd1d78038e75999cae7a082e2a6ea60ca566f30',
    media='6c69aa926a93996e4ca8ffd1860814f6f2ef584db22a064e7e0a17c50548162e')


class Study(original.Visit):
    def __init__(self,folder):
        super().__init__(folder)
        self.ref.update(REVIEWED)


def audit(n):
    if not __debug__ or not n.isascii() or not n.isdecimal():
        raise ValueError('capture number required')
    folder=ROOT/('routeStudy96-'+n)
    data=json.loads((folder/'measurements.json').read_bytes())
    # First capture is explicitly observational. It did not know the two
    # new body hashes. Do not rewrite the original result as a validation.
    assert data['complete'] is (n!='1')
    frames={}
    for (tag,target),item in zip(VISIT,data['visits'],strict=True):
        assert item['tag']==tag and item['touch_delta']==(7 if isinstance(target,tuple) else 0)
        with Image.open(folder/(tag+'.png')) as im:
            assert im.size==(800,480) and im.mode=='RGB'
            raw=im.tobytes()
        key=screen_key(tag)
        assert sha256(raw[80*2400:]).hexdigest()==item['body']==(REFERENCE|REVIEWED)[key]
        assert sha256(HEADER+raw).hexdigest()==item['frame']==frames.setdefault(key,item['frame'])
    log=(ROOT/('route96study'+n+'.out')).read_text().splitlines()
    assert log[-1]=='user power off volatile' and not (ROOT/('route96study'+n+'.err')).stat().st_size
    assert not any(x.startswith(('phone92','A2DP91')) for x in log)
    samples=[list(map(float,x.split()[1:])) for x in log if x.startswith('live90 ')]
    assert samples and all(x[10:14]==[0,0,0,0] and x[-1]==0 for x in samples)
    return dict(capture=n,physical=False,phone=False,**data)


def run(n):
    if not __debug__ or not n.isascii() or not n.isdecimal():
        raise ValueError('fresh private COW required')
    folder=ROOT/('routeStudy96-'+n)
    folder.mkdir(exist_ok=False)
    install=renderer.install
    def candidate(image,parts,sectors,app,*,profile):
        assert profile==52
        return install(image,parts,sectors,app,profile=53)
    with patch.dict(renderer.PROFILES,{53:PROFILE}),patch.object(renderer,'install',candidate), \
            patch.object(original,'VISIT',VISIT),patch.dict(os.environ,
            OASIS_PC52_SCAN='',OASIS_PC52_GUIDE='',OASIS_PC52_REAR='',
            OASIS_PC52_PLANES='',OASIS_PC52_PRESENT=''):
        isolated_desktop('bt-status',folder,Study(folder))


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='audit':
        print(json.dumps(audit(sys.argv[2]),indent=2,allow_nan=False))
    else:
        run(*sys.argv[1:])

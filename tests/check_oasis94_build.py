"""A011 R16. Derive only from the independently pinned R15 pair, never change the receiver."""
from hashlib import sha256
from check_oasis93_stage import (PINS as SOURCE, UP as BEFORE, BACK as RETURN, readback as original,
                                HOME, read, hashes, TARGET, SIDE, OWN, OEM, OFFICIAL)
from check_oasis93_side import RADIO, RADIO_PIN, _stream_table, identify, budget, sizes
from check_a011_r14 import DRIVER, PIN, NAV
from check108_profile import build_profile
from check175_budget import UI

VERSION='A011-R16'
UP=HOME/(VERSION+'-enhanced-PC-HOLD')
BACK=HOME/(VERSION+'-restore11-PC-HOLD')
RUN=HOME/(VERSION+'-enhanced-cycle1')
PANEL='eb84c33d359669d23978744d44867bb132f1f8b9701d41253afc467f975ec682'


def build():
    if not __debug__:raise ValueError('checked .061 virtual pair required')
    stock,before,prior=original()
    assert before[NAV]==UI and before[DRIVER]==PIN and before[RADIO]==RADIO_PIN
    original_pair=read(BEFORE/'USB/GD13MY',SOURCE[0])
    undo=read(RETURN/'USB/GD13MY',SOURCE[1])
    panel=build_profile(65)
    assert len(panel)==6206976 and sha256(panel).hexdigest()==PANEL
    install=_stream_table(original_pair,set(hashes(original_pair)),{NAV:panel})
    delta,back=hashes(install),hashes(undo)
    target=stock | delta
    assert target==before|{NAV:PANEL} and stock[TARGET]==target[TARGET]
    assert set(delta)==OWN|set(back) and len(delta)==18 and len(back)==11
    assert {k:v for k,v in (target|back).items() if k not in OWN}==stock
    assert not any(k.endswith(('.pem','.key','.pc','.pfx')) for k in delta)
    base=sizes(read(OEM/'GD13MY',OFFICIAL))
    write=sizes(install)
    live={k:v for k,v in (base|write).items() if k not in OWN}
    capacity=dict(install=budget(base,write),restore=budget(live,sizes(undo)))
    assert sum(write[k] for k in OWN)==prior['owned_clusters']
    print(identify(install),capacity,flush=True)
    return install,undo,stock,target,capacity

if __name__=='__main__':build()

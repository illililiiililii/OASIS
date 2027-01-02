"""Rebuild the two original controls before observing the new map state."""
import json, os, sys
from hashlib import sha256
from pathlib import Path
import pefile

from check103_panel import PANEL,paired
import check89_renderer as r


def build_profile(profile):
    source=r.ROOT/'build/native-faces-lcd/app/GD13MY'
    pair=tuple((source/n).read_bytes() for n in r.ARCHIVE_NAMES)
    assert tuple(sha256(x).hexdigest() for x in pair)==r.HOME_SOURCE_SHA
    original=dict(r.app_files(*pair))[r.NAVI_EXE]
    cc=Path(os.environ['GD13MY_HOME_CC'])
    exp=r.rom_exports(Path(os.environ['GD13MY_HOME_EXPORTS']))
    if profile not in (44,57,58,59,60,61,62,63,64,65,66,67):raise ValueError('private profile required')
    raw=r.center_map_clock(r.patch_navigation(original,cc,exp,native_clock=True,
            home54=True,home55=True,native55=True,home56=True,home58=True,
            home59=True,home60=True,home61=True,home62=True,home63=True,
            map64=True,map65=profile))
    return raw


def measure(save=False):
    for profile in (44,57,58):
        raw=build_profile(profile)
        if profile==44:
            assert sha256(raw).hexdigest()==r.PIN
        if profile==57:
            assert paired(raw)==PANEL[0].read_bytes()
    assert raw!=PANEL[0].read_bytes()[:len(raw)]
    assert len(raw)%512==0 and len(raw)<=6209536
    trial=raw+bytes(6209536-len(raw))
    with pefile.PE(data=raw,fast_load=True) as a, pefile.PE(data=trial,fast_load=True) as b:
        assert a.OPTIONAL_HEADER.FileAlignment==512 and not a.OPTIONAL_HEADER.DATA_DIRECTORY[4].Size
        assert not a.get_overlay() and a.get_memory_mapped_image()==b.get_memory_mapped_image()
    result=dict(raw=sha256(raw).hexdigest(),paired=sha256(trial).hexdigest(),size=len(raw))
    if save:
        assert result==EXPECTED
        with TARGET.open('xb') as out:
            out.write(trial)
    return result


TARGET=PANEL[0].with_name('witness108.pc')
EXPECTED=dict(raw='49a54e535cea6a9db7e65054ceb9bba8051595965078b215cab7ebbb89c1edac',
              paired='77affc3f93c2e0f2364858ef0eeea569edf59f239343b0db657833418349feb1',
              size=6202368)

if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in ([],['save']):
        raise ValueError('checked PC navigation build only')
    print(json.dumps(measure(bool(sys.argv[1:])),indent=2))

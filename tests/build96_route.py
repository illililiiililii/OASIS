"""Build only the revised native navigation UI. No media, install or hardware access."""
from hashlib import sha256
from pathlib import Path
import os
from check89_renderer import (ROOT,FOLDER,ARCHIVE_NAMES,HOME_SOURCE_SHA,app_files,NAVI_EXE,NAV,
                               rom_exports,center_map_clock,patch_navigation,STATUS_PIN)


def build(n,variant='route'):
    if variant not in ('route','card','next'):
        raise ValueError('private audio UI only')
    card=variant in ('card','next')
    if not __debug__ or not n.isascii() or not n.isdecimal():
        raise ValueError('new numeric run required')
    dest=FOLDER.parent/'astra92'/(variant+'96-'+n+'.pc')
    if dest.resolve()!=dest or dest.exists():
        raise ValueError('fresh local UI required')
    source=ROOT/'build/native-faces-lcd/app/GD13MY'
    pair=tuple((source/k).read_bytes() for k in ARCHIVE_NAMES)
    assert tuple(sha256(x).hexdigest() for x in pair)==HOME_SOURCE_SHA
    image=dict(app_files(*pair))[NAVI_EXE]
    assert NAVI_EXE.casefold()==NAV
    cc=Path(os.environ['GD13MY_HOME_CC'])
    exp=rom_exports(Path(os.environ['GD13MY_HOME_EXPORTS']))
    for v in ((52,53,54,55) if variant=='next' else (52,53,54) if card else (52,53)):
        raw=center_map_clock(patch_navigation(image,cc,exp,native_clock=True,
            home54=True,home55=True,native55=True,home56=True,home58=True,
            home59=True,home60=True,home61=True,home62=True,home63=True,
            map64=True,map65=v))
        digest=sha256(raw).hexdigest()
        print(v,len(raw),digest,flush=True)
        if v==52:
            assert digest==STATUS_PIN and len(raw)==6209024
        else:
            assert digest!=STATUS_PIN and len(raw) in (6209024,6209536)
            assert '음향 경로 및 미디어'.encode('utf-16le') in raw
            if card and v==53:
                from check96_route_ui import PROFILE
                assert digest==PROFILE[1]
                continue
            if card:
                assert digest!=PROFILE[1] and '이번 연결   BT 음악 / USB 안내'.encode('utf-16le') in raw
            if variant=='next':
                from check96_route_session import CARD
                if v==54:
                    assert digest==CARD[1]
                    continue
                assert v==55 and digest!=CARD[1]
                for label in ('다음 연결 설정','다음 연결  Bluetooth','다음 연결  USB'):
                    assert label.encode('utf-16le') in raw
            with dest.open('xb') as f:
                f.write(raw)


if __name__=='__main__':
    import sys
    build(*sys.argv[1:])

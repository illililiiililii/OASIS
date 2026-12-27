"""Compare UART exceptions, keeping interleaved/unparsed records out of positive matches."""
import json
import re
from check87_entry import ROOT

PAIRS={'stock86v87ctrl':'ordinary','stock86v87a':'explorer','stock86v87acc':'explorer',
       'stock86v87cold':'cold','compare87before':'ordinary','compare87app':'installed',
       'compare87confirm':'returned','compare87icon42':'enhanced',
       'compare87cutcamera':'old_manager_copy','compare87cutcameraR':'old_manager_copy'}
PC=re.compile(rb"Exception '([^']+)'[^\n]*? '([^']+)', VM-active=[^\n]*? '([^']+)'\r\n"
              rb"PC=[0-9a-f]{8}\(([^)]+)\) RA=[0-9a-f]{8}\(([^)]+)\) [^\n]*?BVA=([0-9a-f]{8})")
EXPECTED=[
    ['Data Abort','NK.EXE','GDDMedia.exe','ddi.dll+0x00004e04','ddi.dll+0x00004dfc','00000000'],
    ['Data Abort','btHAbigP.exe','btHAbigP.exe','coredll.dll+0x0004fd68','btHAbigP.exe+0x00023b60','00000000'],
    ['Raised Exception','NK.EXE','btHAbigP.exe','k.coredll.dll+0x0001b578','kernel.dll+0x000064b4','ffffffff']]


def audit():
    runs={}
    for tag,phase in PAIRS.items():
        raw=(ROOT/tag/('monitor.bin' if tag.startswith('stock') else 'uart.bin')).read_bytes()
        matches=list(PC.finditer(raw))
        if (raw.count(b"Exception '")!=len(matches) or
                [[v.decode('ascii') for v in m.groups()] for m in matches]!=EXPECTED):
            raise ValueError('new or incomplete UART evidence '+tag)
        av,navi=[raw.lower().find(b'complete register process -- path_'+app) for app in (b'av',b'navi')]
        enter=raw.find(b'Can create explorer')
        offsets=[m.start() for m in matches]
        if not (offsets[0]<av<navi<offsets[1]<offsets[2] and
                (enter>matches[2].end() if phase=='explorer' else enter==-1)):
            raise ValueError('unexpected launch sequence '+tag)
        runs[tag]=dict(phase=phase,offsets=offsets,registered=[av,navi],explorer=enter if enter>0 else None)
    return dict(signatures=EXPECTED,uart_byte_offsets=runs,physical=False)


if __name__=='__main__':
    print(json.dumps(audit(),indent=2))

"""Validate the no-route CE run from the PCM-free COW slot editor profile."""
from pathlib import Path
from hashlib import sha256
import re
import sys
from PIL import Image
from oasis80_menu import EMPTY, DISABLED, STEPS, CHOSEN


def validate(folder, filename):
    raw=filename.read_bytes()
    text=raw.decode('utf-16' if raw.startswith(b'\xff\xfe') else 'utf-8-sig')
    if 'stop guest_stopped' not in text:
        raise ValueError('no clean CE exit')
    ops=re.findall(r"op \['tap', '(\d+)', '(\d+)'\] (\d+)",text)
    if [(int(x), int(y)) for x,y,_ in ops] != [(778,461),(86,145),(40,379),(39,378),
                                               (143,123),(708,435),(53,32),(86,145),(53,32)]:
        raise ValueError('touch sequence')
    events=[(int(t),int(s),int(pc,16)) for t,s,pc in re.findall(
        r'stock80 (\d+) (\d+) (0x[0-9a-f]+)',text)]
    def calls(i,j):
        return [pc for t,s,pc in events if int(ops[i][2])<=t<int(ops[j][2])]
    if (calls(1,2) != [0x101718,0x101f4c] or calls(6,7) != [0x10271c]
            or calls(7,8) or not any(t>int(ops[8][2]) and pc==0x10271c for t,_,pc in events)):
        raise ValueError('unexpected stock path or missing control')
    for i,expected in ((2,EMPTY),(8,DISABLED)):
        with Image.open(folder/f'before{i:02d}.png') as shot:
            pixels=shot.convert('RGB').crop((6,110,328,307)).tobytes()
            if shot.size!=(800,480) or sha256(pixels).hexdigest()!=expected:
                raise ValueError('wrong menu')
    for idx,(digest,_) in enumerate((*STEPS,(CHOSEN,None)),1):
        with Image.open(folder/f'step{idx}.png') as shot:
            if shot.size!=(800,480) or sha256(shot.convert('RGB').tobytes()).hexdigest()!=digest:
                raise ValueError('editor drift')
    print('CE no-route: positive dispatch, editor, save, inactive tap, subsequent render')


if __name__=='__main__':
    validate(Path(sys.argv[1]),Path(sys.argv[2]))

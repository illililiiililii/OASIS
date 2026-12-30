"""Bounded playback depth comparison in a temporary 202 trace build."""
import subprocess
from check188_worker import ROOT


def change(source,depth):
    if type(depth)!=int or depth not in (8,16):
        raise ValueError('closed eight or sixteen header comparison only')
    key='#elif defined(OASIS_PLAYBACK_FOUR)\n#define I30_PLAYBACK_SLOTS 4'
    assert source.count(key)==1
    return source.replace(key,
        '#elif defined(OASIS_PLAYBACK_FOUR)\n'
        '#if !defined(OASIS_PC_PACKET196) || !defined(OASIS_PC_IDLE191) || !defined(OASIS_PC_A010_SW)\n'
        '#error Only for the isolated packet comparison\n'
        '#endif\n'
        f'#define I30_PLAYBACK_SLOTS {depth}')


def reserve(path,depth):
    header=path.with_name('ce_wave.h')
    assert header.resolve()==header and header.parents[2]!=ROOT and header.parents[2].name.startswith('receiver188-')
    original=subprocess.check_output(['git','cat-file','blob','637a8d85:src/ce/ce_wave.h'],cwd=ROOT)
    src=original.decode().replace('\r\n','\n')
    assert header.read_text(encoding='utf8')==src
    header.write_text(change(src,depth),encoding='utf8',newline='\n')


if __name__=='__main__':
    import sys
    from check199_trace import observed
    from check202_slots import layout
    observed(layout,packet=True,trace=True,rejoin=True,slots=True,reserve_depth=int(sys.argv[1]))

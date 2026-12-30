"""Isolated PC56 diagnostic. Same PC55 visit, no fallback or identity changes."""
from hashlib import sha256
import sys
from unittest.mock import patch

from check99_route import NEXT, ROOT, Switch, renderer, main, check

TRACE = (NEXT[0].with_name('trace100-2.pc'),
         'fde2da68b2075e1579c7d0708d10f477d671402a7e4f4ab4e4f25bcb5d833979',8)
TAG = 'mtls89renderTrace100manual'


def full_pane(pic,home):
    keys = (420,370,785,474)
    return (pic.mode=='RGB' and pic.size==(800,480) and pic.crop(keys)==home.crop(keys)
            and sha256(pic.crop((400,60,800,480)).tobytes()).hexdigest()==
            '27cd1fee9a74b2dfc50f568f89c3b794c78fc74193ccab70b398cd78fde29108')


class CompleteHome(Switch):
    """Keep the first AA-ready frame even if the rest of Home has not painted."""
    first_tick100 = None

    def launch_ready(self,pic):
        if not super().launch_ready(pic):
            return False
        now = self.clock_ticks()
        if self.first_tick100 is None:
            self.first_tick100 = now
            with (self.output.parent/'first-home100.png').open('xb') as f:
                pic.save(f,format='PNG')
            print('first100',now,sha256(pic.tobytes()).hexdigest(),flush=True)
        # Require the entire right pane from the independent OASIS 89 Home,
        # including the last seven rows of the caption and all three keys.
        ready = full_pane(pic,self.home)
        if not ready and now-self.first_tick100>8*renderer.v.GUEST_TICKS_PER_SECOND:
            self.stop_reason='incomplete-home-paint'
            self.closing.set()
            return False
        if ready:
            print('paint100',now,now-self.first_tick100,flush=True)
        return ready


if __name__=='__main__':
    action,n = sys.argv[1:]
    if not __debug__ or not n.isascii() or not n.isdecimal():
        raise ValueError('numbered private trial required')
    with patch.dict(renderer.PROFILES,{56:TRACE}):
        if action=='prepare' and not TRACE[0].exists():
            renderer.build(56)
            check(next_connection=True,trace=True)
        elif action=='run' and not (ROOT/(TAG+n)).exists():
            main(TAG+n,'retire','stages',guest=CompleteHome,home=True,renderer=56)
        else:
            raise ValueError('invalid or occupied trial')

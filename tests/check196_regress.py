"""Run the original USB, split and preemption suite with per-slot size tracking."""
import json
from pathlib import Path
from unittest.mock import patch
from check189_session import Observed
from check191_integrated import all_routes
from check192_close import trial
from check196_fragment import Exact,check


def exercise(*args):
    old=Observed.LocalFree
    def release(g,h,*values):
        if h==getattr(g,'playback_base',None):
            return Exact.LocalFree(g,h,*values)
        return old(g,h,*values)
    with patch.object(Observed,'LocalFree',release):
        return dict(integrated=all_routes(*args),close=trial(*args,False))


if __name__=='__main__':
    result=check(exercise,split=True,idle=True,packet=True)
    doc=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis91'
    for name,control in [('integrated','combined191-arm'),('close','close192-after')]:
        prior=json.loads((doc/(control+'.json')).read_bytes())
        assert json.loads(json.dumps(result['session'][name]))==prior['session']
    print(json.dumps(result,indent=2))

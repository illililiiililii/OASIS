"""Exercise the matched guide/drag composition under unchanged pressure."""
import json
import sys
from unittest.mock import patch

from check_a011_guide_retry import verify,wrap,verify_pressure
from check_a011_handoff import reference
import check_a011_deadline as trial
from check_a011_resume_input import measure
from check_a011_pair import checksum


class Panel(trial.Moves):
    def SendMessageTimeout(self,w,code,request,detail,flags,timeout,result,*extra):
        if detail:
            assert (code,request,detail,flags,timeout)==(0x8002,0,0x4f415033,0,100)
        # All displacements here are +25. The real window returns the
        # existing lossless two-sample format for in-range swipes.
        return super().SendMessageTimeout(w,code,request,0x4f415032 if detail else 0,
                                           flags,timeout,result,*extra)


def exercise(dll,*args):
    assert checksum((dll.parent/'i30nav.dll').read_bytes())=='2edcd96d3bb46234aeacf846023075606d335ff72df32e8282827e24c492fd48'
    if not sys.argv[1:]:
        return wrap(dll,*args,swipe=True)
    old=reference('r9-input-pressure')['session']
    with patch.object(trial,'Moves',Panel):
        new=measure(dll,*args,full=True)
    return verify_pressure(old,new)


if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in ([],['--pressure']):raise ValueError('fixed ARM trial')
    print(json.dumps(verify(exercise,swipe=True),indent=2,allow_nan=False))

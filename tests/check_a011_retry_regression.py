"""Final private retry source against active rear, held slots and legacy media."""
import json
import sys
from unittest.mock import patch

from check188_worker import emu
from check205_arm import verify,checked
from check_a011_yield_rear import audit
from check_a011_retry_timing import runner,reference,R10,verify_handoff


def run():
    def compare(path,*args):
        verify_handoff((path.parent/'i30nav.dll').read_bytes(),R10)
        rear=checked(audit,path,*args)
        assert json.loads(json.dumps(rear))==reference('r10-yield-rear')['session']
        rings=runner.wrap(path,*args,swipe=True)
        assert json.loads(json.dumps(rings))==reference('r10-display-wrap')['session']
        # These older peers return one point per read. The pressure and
        # preemption peers above use the packed MOVE reader independently.
        original=emu.NativeUsbStress.SendMessageTimeout
        def scalar(g,w,code,request,detail,*values):
            if detail:assert (w,code,request,detail)==(0x9000,0x8002,0,0x4f415033)
            return original(g,w,code,request,0,*values)
        with patch.object(emu.NativeUsbStress,'SendMessageTimeout',scalar):
            media=verify(path,*args)
        return dict(held_slots=len(rings['cases']),preempt=len(rear['cases']),legacy_media=media)
    result=runner.verify(compare,swipe=True,display_retry=True,retry_read=True)
    assert not any(result[k] for k in ('installed','physical','release'))
    return result


if __name__=='__main__':
    if not __debug__ or sys.argv[1:]:raise ValueError('offline only')
    print(json.dumps(run(),indent=2,allow_nan=False))

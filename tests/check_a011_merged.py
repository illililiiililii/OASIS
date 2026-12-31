"""Private, non-installable regression with menu handoff, paired touch and display recheck."""
from functools import partial
import json
import sys
from unittest.mock import patch

import check188_worker as worker
from check188_worker import ce,ROOT,emu
from check205_arm import checked,candidate
from check_a011_preempt import exercise
from check_a011_moves import select
from check_a011_bt import run as bt
from check_a011_fault import run as failure
from check_a011_handoff import reference


def guard(build):
    def merged(*args,**kwargs):
        unit='src/ce/ce_aa_video.c'
        path=ce.ROOT/unit
        if (ce.ROOT==ROOT or not ce.ROOT.name.startswith('receiver188-') or
            path.resolve(strict=True)!=path or path.stat().st_nlink!=1 or path.samefile(ROOT/unit)):
            raise ValueError('private receiver build required')
        raw=path.read_bytes()
        assert raw==(ROOT/unit).read_bytes() and raw.count(b'#ifdef OASIS_RECHECK_565')==1
        path.write_bytes(b'#define OASIS_RECHECK_565 1\n'+raw)
        return build(*args,**kwargs)
    return merged


def run(*args):
    # These older fixtures only produce a single coordinate. They still
    # enforce the original window, request, flags, timeout and output order.
    timed=emu.NativeUsbStress.SendMessageTimeout
    def scalar(g,window,code,request,detail,*values):
        if detail:
            assert (window,code,request,detail)==(0x9000,0x8002,0,0x4f415032)
        return timed(g,window,code,request,0,*values)
    with patch.object(emu.NativeUsbStress,'SendMessageTimeout',scalar):
        display=checked(exercise,*args)
        ref=reference('r6-preempt')
        assert display==ref['guard']
        paths=checked(bt,*args)
        assert json.loads(json.dumps(paths))==reference('bt-return')['r2']['paths']
        print('display and BT return match',file=sys.stderr,flush=True)
        pressure=checked(failure,*args)
        assert [row['denied'] for row in pressure]==[0,99]
        assert all(x['video']==x['video_acks']==180 and not x['rejected_acks'] for x in pressure)
    return dict(guard_matches=True,bt_paths=len(paths),pressure=pressure,
                speaker_verified=False,paired_window=False)


if __name__=='__main__':
    if not __debug__ or sys.argv[1:]:raise ValueError('one private ARM receiver only')
    with patch.object(worker,'_build',partial(worker._build,handoff=True)), \
         patch.object(ce,'build',select(guard(ce.build))):
        row=candidate(run)
    assert not (row['installed'] or row['physical'] or row['release'])
    assert len(row['usb_cases'])==26 and row['controls']==10
    print(json.dumps(dict(physical=False,installed=False,sizes=row['sizes'],
                          usb_cases=26,controls=10,handoff=True,**row['session']),indent=2))

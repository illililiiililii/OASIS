"""Preflight both operator seeds without opening an operator DB, phone or window."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from check92_idle import ViewerMessages,TouchQueue,Event,SimpleQueue,machine
from check89_renderer import FRESH,install


class Ready(Exception):
    pass


def verify(edition):
    if not __debug__ or edition not in ('enhanced','bt-status'):
        raise ValueError('isolated operator seed required')
    seen=[]
    def overlay(*args,profile):
        assert profile==63
        result=install(*args,profile=profile)
        assert result['trial']==FRESH[1] and not result['physical']
        seen.append(result)
        return result
    def before_boot(*args,**kwargs):
        assert edition=='enhanced' and kwargs['phone_port'] is None
        raise Ready
    def before_enroll(*args,**kwargs):
        assert edition=='bt-status' and kwargs['external'] and kwargs['prompt'] and kwargs['carry']
        assert not kwargs['usb_audio'] and not kwargs['pressure']
        raise Ready

    with ExitStack() as stack:
        environment={'OASIS_PC52_'+k:'' for k in ('REAR','PLANES','SCAN','GUIDE','PRESENT')}
        stack.enter_context(patch.dict(os.environ,environment,OASIS_SETTINGS_UI='controls'))
        for entry in ('oasis92_standby.connect','oasis92_standby.receive_bt91',
                      'oasis90_fast.connect','oasis90_fast.receive_bt91','phone20.bench_files'):
            stack.enter_context(patch(entry,side_effect=AssertionError('offline seed only')))
        stack.enter_context(patch('check89_renderer.install',side_effect=overlay))
        stack.enter_context(patch('view_gd13my.WindowedRun.__init__',side_effect=before_boot))
        stack.enter_context(patch('oasis90_fast.enroll',side_effect=before_enroll))
        folder=Path(stack.enter_context(TemporaryDirectory(prefix='check113-')))
        try:
            machine(edition,ViewerMessages(),TouchQueue(),Event(),Event(),SimpleQueue(),folder)
        except Ready:
            assert len(seen)==1
            assert len(list(folder.glob('*.db')))==int(edition=='enhanced')
            return dict(edition=edition,trial=seen[0]['trial'],phone=False,boot=False)
        raise RuntimeError('unexpected return')


if __name__=='__main__':
    for name in ('enhanced','bt-status'):
        print(json.dumps(verify(name)),flush=True)

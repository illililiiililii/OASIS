"""Two CE SDK DLLs. A COM double rejects HIDE. No evidence of actual scan completion."""
from hashlib import sha256
import json
import os
from pathlib import Path
import emulate_ce_usb as ce
from verify_ce_ddraw_output import DirectDraw, FAILED, DRAW, OVERLAY, PRIMARY, verify


class Fault(DirectDraw):
    broken=True
    last_error=None

    def update(self,*args):
        response=super().update(*args)
        return FAILED if self.broken and args[4]==0x20 else response

    def wsprintfW(self,dest,fmt,error,*args):
        if 'hide failed' in self.text(fmt):
            self.last_error=error
        return 0


def run(path,guard):
    verify(path)
    result={}
    for mode in ('yield','lost','revoked','ok'):
        a=Fault(path)
        assert a.present_status()==1
        a.broken=mode!='ok'
        if mode=='lost':
            a.lose_surface=True
            assert a.present_status()==(0 if guard else 1)
        elif mode=='revoked':
            a.revoke_on_lock=True
            assert a.present_status()==0
            a.revoke_on_lock=False
            a.safe_to_present=True
        else:
            a.yield_output()
        assert a.lifecycle[:4]==['hide',OVERLAY,PRIMARY,DRAW]
        blocked=guard and mode!='ok'
        assert a.last_error==(FAILED if blocked else None)
        a.broken=False
        for _ in range(3):
            assert a.present_status()==int(not blocked)
        assert a.calls['create_draw']==(1 if blocked else 2)
        a.yield_output()
        assert not a.objects
        result[mode]=dict(draws=a.calls['create_draw'],hide_error=a.last_error)
    return dict(sha256=sha256(path.read_bytes()).hexdigest(),cases=result)


if __name__=='__main__':
    if not __debug__: raise RuntimeError('Assertions required')
    ce.FORMAT=Path(os.environ['GD13MY_HOME_EXPORTS'])
    print(json.dumps({k:run(Path('build')/('oasis28-'+k)/'i30ddraw.dll',k=='hide')
                      for k in ('control','hide')},indent=2))

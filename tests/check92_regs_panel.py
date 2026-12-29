"""Same offline PC50 with a private reader. No real phone, audio endpoint or user window."""
from contextlib import contextmanager
import json
import sys
from unittest.mock import patch

from check92_panel import check
from check92_panel_report import audit,ROOT
from check92_regs import registers,DLL,EXT
from check92_thunk_report import panels
from oasis92_preference import LocalThread
import oasis89_cp


def trial(number):
    if not number.isascii() or not number.isdecimal() or int(number)<5:
        raise ValueError('new isolated run required')
    thread=LocalThread()
    if thread.masks()!=(0xf00,4095) or thread.read() or thread.read(True):
        raise ValueError('expected efficient comparison cores')
    entries=[]
    @contextmanager
    def capture(cpu):
        if entries:
            raise ValueError('one desktop required')
        with registers(cpu):
            entries.append(True)
            yield
    with patch.object(oasis89_cp,'scalar_registers',capture):
        check(number)
    assert entries==[True] and thread.masks()==(0xf00,4095)
    data=audit(number)
    with (ROOT/('panel'+number)/'regs92.json').open('x') as out:
        json.dump(dict(source=data['source'],dll=DLL,adapter=EXT),out,indent=2)


def compare(number):
    data=audit(number)
    proof=json.loads((ROOT/('panel'+number)/'regs92.json').read_bytes())
    assert proof==dict(source=data['source'],dll=DLL,adapter=EXT)
    return dict(proof=proof,**panels(audit('2'),data))


if __name__=='__main__':
    if not __debug__:
        raise ValueError('checks required')
    if sys.argv[1:2]==['report']:
        print(json.dumps(compare(*sys.argv[2:]),indent=2,allow_nan=False))
    else:
        trial(*sys.argv[1:])

"""Paired full-paint observation. Preserve the original CE overlays and gates."""
from hashlib import sha256
import json
import sys
from unittest.mock import patch

from check100_trace import TRACE,CompleteHome,ROOT,main,renderer,check

RAW='3b5cef2d18a4d0c6ac41f9d51fcdd0dbbb31bba94d856dc3572eae6f62a8177f'
PANEL=(TRACE[0].with_name('panel103.pc'),
       'ead96199618bd5f1785980225b3c6e57ff512a2037adc0d27ff938611d668142',8)
TAG='mtls89renderPanel103manual'


def paired(raw):
    # Hold FAT positions constant for comparison with PC56. Never install
    # the comparison trailer. Check the mapped image and PE section bounds.
    import pefile
    assert len(raw)==6201856 and sha256(raw).hexdigest()==RAW
    trial=raw+bytes(7680)
    with pefile.PE(data=raw,fast_load=True) as a, pefile.PE(data=trial,fast_load=True) as b:
        assert [s.Name.rstrip(b'\0') for s in a.sections[-2:]]==[b'.i30hom',b'.i30hi']
        assert [s.SizeOfRawData for s in a.sections[-2:]]==[1631232,2048]
        assert a.OPTIONAL_HEADER.FileAlignment==512 and not a.OPTIONAL_HEADER.DATA_DIRECTORY[4].Size
        assert not a.get_overlay() and b.get_overlay()==bytes(7680)
        assert a.get_memory_mapped_image()==b.get_memory_mapped_image()
    assert sha256(trial).hexdigest()==PANEL[1]
    return trial


if __name__=='__main__':
    action,n=sys.argv[1:]
    if not __debug__ or not n.isascii() or not n.isdecimal():
        raise ValueError('numbered isolated session only')
    with patch.dict(renderer.PROFILES,{57:PANEL}):
        if action=='prepare' and not PANEL[0].exists():
            renderer.build(57)
            check(next_connection=True,panel=True)
        elif action=='run' and not (ROOT/(TAG+n)).exists():
            assert paired(PANEL[0].read_bytes()[:6201856])==PANEL[0].read_bytes()
            main(TAG+n,'retire','stages',guest=CompleteHome,home=True,renderer=57)
        elif action=='audit':
            from check100_return import inspect
            result=inspect(n,panel=True)
            assert result['first']==result['complete'] and result['paint_changes'] is None
            print(json.dumps(result,indent=2))
        else:
            raise ValueError('invalid or occupied PC57 trial')

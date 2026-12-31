"""Scoped R4 comparison. Preserve the original source tree and both install kits."""
from hashlib import sha256
import json
import sys
from unittest.mock import patch
from check_a011_partial import checked,candidate,run
from check_a011_source import ROOT,PROJECTION_PIN,R4,pinned_r4
from check188_worker import ce


def trial(yield_input,*,compact=False):
    build=ce.build
    def local(*args,**kwargs):
        path=ce.ROOT/'src/ce/ce_aa_projection.c'
        assert path.resolve()==path and ce.ROOT!=ROOT and ce.ROOT.name.startswith('receiver188-')
        src=path.read_bytes().replace(b'\r\n',b'\n')
        assert sha256(src).hexdigest()==PROJECTION_PIN[R4]
        before=b'        if (!touch_window(video, I30_TOUCH_READ, &sample)) {'
        assert src.count(before)==1
        if compact:
            cut=b'''            !send_touch(video, action, x, y))
            return 0;'''
            assert src.count(cut)==1
            path.write_bytes(src.replace(cut,cut+b'''
#ifdef OASIS_PC_RESERVE205
        if (video->external91 && video->busy_deadline) break;
#endif'''))
        elif yield_input:
            path.write_bytes(src.replace(before,b'''#ifdef OASIS_PC_RESERVE205
        if (i && video->external91 && video->busy_deadline &&
            GetTickCount()-now>=20U) break;
#endif
'''+before))
        return build(*args,**kwargs)
    with patch.object(ce,'build',local),pinned_r4():
        row=candidate(lambda *args:checked(lambda *a:run(*a,quick=not compact),*args))
    return dict(cases=row['session'],usb=len(row['usb_cases']),controls=row['controls'],sizes=row['sizes'])


if __name__=='__main__':
    if not __debug__:raise RuntimeError('checks required')
    if sys.argv[1:]==['compact']:
        print(json.dumps(trial(False,compact=True),indent=2))
    elif len(sys.argv)==1:
        print(json.dumps(dict(physical=False,before=trial(False),after=trial(True)),indent=2))
    else:
        raise ValueError('fixed PC comparisons only')

"""R9 private receiver with one bounded poll for a real driver refusal."""
from functools import partial
import json
import ssl
import sys
from check188_worker import _build,certificates
from check205_arm import checked
from check_a011_wrap_pressure import audit
from check_a011_readback import DOC


def verify(exercise,*,swipe=False):
    public,ctx,files=certificates()
    try:
        def run(path):
            assert ctx.verify_mode==ssl.CERT_REQUIRED
            return exercise(path,files,ctx)
        return _build(public,True,True,True,True,False,run,handoff=True,r7=True,r8=True,r9=True,retry=True,swipe=swipe)
    finally:
        files.clear()


def wrap(*args,swipe=False):
    old=json.loads((DOC/'oasis91/a011-r9-wrap-recovery.json').read_bytes())
    new=checked(partial(audit,retry=True,swipe=swipe),*args)
    assert old['revision']=='A011-R9' and new['revision']==('R10-private' if swipe else 'R9-private-retry')
    assert len(new['cases'])==len(old['cases'])==7
    for x,y in zip(old['cases'],new['cases'],strict=True):
        assert all(x[k]==y[k] for k in ('size','count','video','slot','denials',
                                         'picture_order','tail_gap_ms'))
        assert y['original_complete'] and y['original_credits']==12 and y['bytes']==147456
        assert y['sha256']==old['cases'][0]['sha256']
        if not x['denials']:assert x==y
    return new


def pressure(*args):
    from check_a011_resume_input import measure
    from check_a011_handoff import reference
    from check_a011_pair import verify_handoff,R9
    verify_handoff((args[0].parent/'i30nav.dll').read_bytes(),R9)
    old=reference('r9-input-pressure')['session']
    new=measure(*args,full=True)
    return verify_pressure(old,new)


def verify_pressure(old,new):
    assert all(new[k]==old[k] for k in ('clock','input_hash','output'))
    assert len(old['cases'])==len(new['cases'])==21
    for x,y in zip(old['cases'],new['cases'],strict=True):
        for k in ('after','refusals','picture_order','video_ack','blit_count','touch_count',
                  'pairs','resources_released','last_blit_gap_ms','acknowledgements'):
            assert x[k]==y[k],k
        if not x['refusals']:assert x==y
        if x['original_complete']:assert y['original_complete']
        if y['original_complete']:
            assert y['accepted_session']==12 and y['accepted_bytes']==12288
            assert y['sha256']==old['cases'][0]['sha256']
        if y['refusals']==99:
            assert not y['original_complete'] and y['lost_sessions'] and y['accepted_session']>12
    return new


def pressure(*args):
    from check_a011_resume_input import measure
    from check_a011_handoff import reference
    from check_a011_pair import verify_handoff,R9
    verify_handoff((args[0].parent/'i30nav.dll').read_bytes(),R9)
    old=reference('r9-input-pressure')['session']
    new=measure(*args,full=True)
    assert all(new[k]==old[k] for k in ('clock','input_hash','output'))
    assert len(old['cases'])==len(new['cases'])==21
    for x,y in zip(old['cases'],new['cases'],strict=True):
        for k in ('after','refusals','picture_order','video_ack','blit_count','touch_count',
                  'pairs','resources_released','last_blit_gap_ms','acknowledgements'):
            assert x[k]==y[k],k
        if not x['refusals']:assert x==y
        if x['original_complete']:assert y['original_complete']
        if y['original_complete']:
            assert y['accepted_session']==12 and y['accepted_bytes']==12288
            assert y['sha256']==old['cases'][0]['sha256']
        elif y['refusals']==99:
            assert y['lost_sessions'] and y['accepted_session']>12
    return new


if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in ([],['--pressure']):raise ValueError('fixed ARM trial')
    print(json.dumps(verify(pressure if sys.argv[1:] else wrap),indent=2,allow_nan=False))

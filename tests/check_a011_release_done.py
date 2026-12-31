"""Exercise a single change to R8's split guide release, only in a private ARM build."""
from unittest.mock import patch
import json
import sys

import oasis_a011_receiver as kit
from check188_worker import _build,certificates
from check_a011_release_edge import run,checked
from check_a011_handoff import reference
from check_a011_pair import verify_handoff,R8


def compare(*args):
    before=reference('r8-release-edge')
    assert not before['installed'] and not before['physical'] and before['profile']==R8
    actual=checked(run,*args)
    assert len(actual)==len(before['cases'])==6
    for a,b in zip(before['cases'],actual,strict=True):
        if a['when']!='read':
            assert a==b
            continue
        assert a['held']==list(range(5,10 if a['next_guide'] else 12))
        assert a['resets']==2 and not a['forced']
        assert b==dict(a,held=[9] if a['next_guide'] else [],resets=1+int(a['next_guide']))
    return actual


def pressure(*args):
    from hashlib import sha256
    import check_a011_deadline as trial
    ref=reference('r7-last-window')
    packets=tuple(trial.audio.emu.stress_frames(30,180,motion=True))
    digest=sha256()
    for frame,_ in packets:
        digest.update(len(frame).to_bytes(4,'little'))
        digest.update(frame)
    assert digest.hexdigest()==ref['input_hash']
    def frozen(fps,n,motion):
        assert (fps,n,motion)==(30,180,True)
        return list(packets)
    with patch.object(trial.audio.emu,'stress_frames',frozen):
        rows=trial.exercise(*args)
    for index,(a,b) in enumerate(zip(ref['cases'],rows,strict=True)):
        assert a==json.loads(json.dumps(b)),index
    return dict(input_hash=digest.hexdigest(),cases=rows,clock=ref['clock'],output=ref['output'])


def candidate(*,guards=False,stress=False):
    public,ctx,files=certificates()
    compose=kit.last_window

    def select(raw):
        return kit.returned_guide(compose(raw))

    def probe(path):
        import ssl
        assert ctx.verify_mode==ssl.CERT_REQUIRED
        verify_handoff((path.parent/'i30nav.dll').read_bytes(),R8)
        from check_a011_close import trial
        from check_a011_lease import suite
        from check188_worker import emu
        if stress:
            assert not guards
            return pressure(path,files,ctx)
        if guards:
            from check_a011_completion_flags import guards_only
            return checked(guards_only,path,files,ctx)
        cases=compare(path,files,ctx)
        timed=emu.NativeUsbStress.SendMessageTimeout
        def scalar(g,window,code,request,detail,*args):
            if detail:
                assert (window,code,request,detail)==(0x9000,0x8002,0,0x4f415032)
            return timed(g,window,code,request,0,*args)
        with patch.object(emu.NativeUsbStress,'SendMessageTimeout',scalar):
            routes=suite(path,files,ctx)
            assert json.loads(json.dumps(routes))==reference('r2-lease')
            closed=checked(lambda *a:trial(*a,prior=False),path,files,ctx)
            assert closed==reference('close')['after']['session']
        return dict(cases=cases,route_samples=sum(len(x['status_bits']) for x in routes['paths']),
                    closes=len(closed),speaker_verified=False)
    try:
        with patch.object(kit,'last_window',select):
            report=_build(public,True,True,True,True,False,probe,handoff=True,r7=True,r8=True)
        assert report['composition'][kit.UNIT]=='8c7fbac872490342a302936a9aa3b6f0a3a14c5c975e4a0a6b7feddfc86b0cb2'
        return report
    finally:
        files.clear()


if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in ([],['--guards'],['--pressure']):raise ValueError('fixed offline comparison only')
    print(json.dumps(candidate(guards='--guards' in sys.argv,stress='--pressure' in sys.argv),indent=2))

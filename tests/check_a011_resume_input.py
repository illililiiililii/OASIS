"""ARM-only comparison: recovering a prompt after a blocked window read."""
from functools import partial
from hashlib import sha256
import json
import ssl
import sys
from unittest.mock import patch

import check_a011_deadline as trial
import oasis_a011_receiver as kit
from check188_worker import _build,certificates
from check_a011_handoff import reference
from check_a011_pair import R8,verify_handoff


def measure(*args,full):
    control=reference('r7-last-window')
    packets=tuple(trial.audio.emu.stress_frames(30,180,motion=True))
    digest=sha256()
    for data,_ in packets:
        digest.update(len(data).to_bytes(4,'little'))
        digest.update(data)
    assert digest.hexdigest()==control['input_hash']
    def frozen(fps,n,motion):
        assert (fps,n,motion)==(30,180,True)
        return list(packets)
    with patch.object(trial.audio.emu,'stress_frames',frozen):
        if full:
            rows=trial.exercise(*args)
            baseline=control['cases']
        else:
            baseline=[r for r in control['cases'] if r['after']==3 and r['refusals'] in (1,2,3,4,6,7)]
            assert len(baseline)==6
            matrix=[(r['after'],r['refusals']) for r in baseline]
            runs=[]
            class Early(trial.Moves):
                def setup(self,*values):
                    super().setup(*values)
                    runs.append(self)
            with patch.object(trial.audio,'Partial',Early):
                rows=trial.audio.checked(partial(trial.audio.run_matrix,matrix=matrix),*args)
            for g,row in zip(runs,rows,strict=True):
                row.update(g.metrics())
    for a,b in zip(baseline,rows,strict=True):
        for k in ('after','refusals','video_ack','picture_order','blit_count','touch_count','pairs',
                  'acknowledgements','last_blit_gap_ms','resources_released'):
            assert a[k]==b[k],(k,a[k],b[k])
        if a['original_complete']:assert b['original_complete']
        if b['original_complete']:
            assert b['sha256']==control['cases'][0]['sha256'] and b['accepted_bytes']==12288
    return dict(clock=control['clock'],input_hash=digest.hexdigest(),output=control['output'],cases=rows)


def candidate(mode):
    public,ctx,files=certificates()
    def run(path):
        assert ctx.verify_mode==ssl.CERT_REQUIRED
        verify_handoff((path.parent/'i30nav.dll').read_bytes(),R8)
        if mode in ('--early','--late'):
            from check_a011_retry_rear import run as preempt
            return trial.audio.checked(partial(preempt,window=mode[2:]),path,files,ctx)
        return measure(path,files,ctx,full=mode=='--full')
    try:
        built=_build(public,True,True,True,True,False,run,handoff=True,r7=True,r8=True,r9=True)
        assert built['composition'][kit.UNIT]=='b6e1bf7a4aa724e02be0eeefa84f658504bab178164cd3076f889fe1470e1a77'
        return built
    finally:
        files.clear()


if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in (['--focus'],['--full'],['--early'],['--late']):
        raise ValueError('isolated ARM comparisons only')
    print(json.dumps(candidate(sys.argv[1]),indent=2,allow_nan=False))

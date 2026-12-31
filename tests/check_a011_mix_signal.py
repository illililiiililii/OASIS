"""Verify full guide/music, carry and AAC rejoin on the original five ARM inputs."""
from hashlib import sha256
from unittest.mock import patch
from functools import partial

from check_a011_music_head import (worker, DIR, payload, R12, Library, ASC, clips, checked, reference,
                                   measure, driver, sizing12, verify, emu)
from check_a011_wave_boundary import Boundary, verified_call, UC_HOOK_CODE
from oasis50_audio import check_full_mix_trial


class MixBoundary(Boundary):
    """Only count entry to the full stereo loop in the exact privately built receiver."""
    def __init__(self,pe,clock):
        image=pe.get_memory_mapped_image()
        check_full_mix_trial(pe,image)
        self.call,self.site=verified_call(pe,image,0x211f4)
        assert self.site==bytes.fromhex('0a00a0e1141081e21580ffeb003058e20130a013')
        self.clock=clock
        self.rows=[]
        self.pending=None
        self.bound=False
        self.blocks=[]

    def install(self,cpu,base,read):
        super().install(cpu,base,read)
        start=base+0x9030
        signature=bytes.fromhex('a4019fe5a4219fe5017081e2')
        def enter(uc,addr,size,_):
            assert uc is cpu and size==4 and addr==start and self.pending is None
            assert read(start,len(signature))==signature
            self.blocks.append(len(self.rows))
        cpu.hook_add(UC_HOOK_CODE,enter,begin=start,end=start)
        cpu.ctl_remove_cache(start,start+4)


def paths(frames,*args,observe=False):
    path=DIR/'i30lc50.dll'
    assert path.read_bytes()==payload(R12)
    au=clips(37)[0]
    decoder=Library(path)
    try:
        assert decoder.start(ASC)==0
        decoded=decoder.decode(au,True)
        assert decoder.stop()==0
    finally:
        decoder.detach()
    assert sha256(decoded).hexdigest()==reference('r12-restart-input')['first_decoded_sha256']
    baseline=reference('r12-drained-matrix')['cases'][0]
    assert baseline['source']==sizing12()['sources'][driver.UNIT]
    mix=worker.mix
    with patch.object(mix,'AudioMonitor',partial(mix.AudioMonitor,full_mix_trial=True)):
        if observe:
            sample=checked(partial(measure,path=path,frames=frames,au=au,decoded=decoded,
                                   mode='refusal',observe=True,full_mix_probe=True),*args)
            expected=baseline['paths']['refusal']['hashes']
            assert sample['hashes']==expected+[expected[-1]]
            return sample
        cases={}
        for mode in ('idle',18,2,19,'refusal'):
            sample=checked(partial(measure,path=path,frames=frames,au=au,decoded=decoded,mode=mode),*args)
            assert sample==baseline['paths'][str(mode)],mode
            cases[str(mode)]=sample
        return cases


def run():
    frames=tuple(emu.stress_frames(30,12,motion=True))
    assert sha256(b''.join(f for f,_ in frames)).hexdigest()==reference('r6-preempt')['guard']['motion']
    result=verify(partial(paths,frames,observe=True),swipe=True,display_retry=True,retry_read=True,
                  wave_open=True,version_return=True,full_mix=True)
    assert result['composition']==sizing12()['sources']|{driver.QUEUE:driver.MIX_COMPOSED}
    assert result['identity']=='temporary laboratory' and result['controls']==10 and len(result['usb_cases'])==26
    assert not any(result[k] for k in ('physical','installed','release'))
    return dict(physical=False,installed=False,release=False,synthetic=True,speaker_verified=False,
                source=driver.MIX_COMPOSED,**result['session'])


if __name__=='__main__':
    import sys
    import json
    if not __debug__ or sys.argv[1:]:raise ValueError('strict isolated observer required')
    print(json.dumps(run(),indent=2,allow_nan=False))

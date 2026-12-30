"""Prove coefficient, PCM and lifecycle equivalence on ARM before the closed CE trial."""
from hashlib import sha256
import json
from unicorn import UC_HOOK_BLOCK
from oasis50_dll import Library
from oasis50_fixed import Fixed
from oasis172_mdct import rotations
from check172_build import BASE,DIR,PIN
from check89_pilot import clips

ASC=b'\x11\x90'


def inspect(path):
    d=Library(path)
    pcm=[]
    starts=[]
    for session in (36,37,36,37):
        frames=clips(session)
        assert d.start(b'\x12\x10')==-1
        words=0
        def charge(cpu,pc,size,_):
            nonlocal words
            if size%4 or pc%4:
                raise AssertionError('expected ARM')
            words+=size//4
        handle=d.cpu.hook_add(UC_HOOK_BLOCK,charge)
        assert d.start(ASC)==0
        d.cpu.hook_del(handle)
        starts.append(words)
        assert d.start(ASC)==-1
        for malformed in (b'\xff',frames[0][:-1],frames[0]*2,b'\xff\xf1\x50'+frames[0][3:]):
            try:
                d.decode(malformed,True)
            except ValueError:
                continue
            raise AssertionError('invalid ADTS accepted')
        pcm.append(b''.join(d.decode(au,True) for au in frames))
        assert d.stop()==d.stop()==0
    d.detach()
    assert pcm[:2]==pcm[2:] and len(pcm[0])==len(pcm[1])==33*4096
    return pcm,dict(sha256=sha256(path.read_bytes()).hexdigest(),file_bytes=d.image,
                    mapped_bytes=d.static,peak_heap=d.peak,peak_committed=d.high,
                    startup_block_words=starts,freed=True)


def verify():
    if not __debug__ or sha256(BASE.read_bytes()).hexdigest()!=PIN:
        raise ValueError('pinned reference required')
    a=rotations(Fixed(DIR/'baseline.elf'))
    b=rotations(Fixed(DIR/'rotations.elf'))
    assert a==b and len(a)==11
    original,before=inspect(BASE)
    candidate,after=inspect(DIR/'i30lc50.dll')
    assert original==candidate
    assert before['peak_committed']==after['peak_committed'] and before['peak_heap']==after['peak_heap']
    assert all(x>y>0 for x,y in zip(before['startup_block_words'],after['startup_block_words'],strict=True))
    return dict(synthetic=True,physical=False,tables=len(a),coefficient_bytes=sum(map(len,a.values())),
                frames=132,pcm_sha256=sha256(b''.join(original)).hexdigest(),
                pcm_equal=True,invalid_rejected=16,before=before,after=after)


if __name__=='__main__':
    print(json.dumps(verify(),indent=2))

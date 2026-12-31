"""Compare the two installed AAC payloads under one immutable H.264 stimulus."""
from hashlib import sha256
import json
import subprocess
import sys
from functools import partial
from unittest.mock import patch
from unicorn.arm_const import UC_ARM_REG_SP

from check188_worker import ROOT,ce
from check_a011_aac import candidate,checked,compare,worker,payload
from check_a011_pair import PROJECTION_PIN,R3,R4,R6
from check_a011_source import r4_source
from oasis47_video import Phone


def run(version,packets):
    build=ce.build
    def select(*args,**kwargs):
        path=ce.ROOT/'src/ce/ce_aa_projection.c'
        assert path.resolve()==path and ce.ROOT!=ROOT and ce.ROOT.name.startswith('receiver188-')
        if path.stat().st_nlink!=1 or path.samefile(ROOT/'src/ce/ce_aa_projection.c'):
            raise ValueError('copied translation unit required')
        if version==R4:
            path.write_bytes(r4_source())
        elif version==R3:
            path.write_bytes(subprocess.check_output(['git','show','fc511f9d:src/ce/ce_aa_projection.c'],cwd=ROOT))
        assert sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()==PROJECTION_PIN[version]
        return build(*args,**kwargs)

    def frozen(fps,count,motion):
        assert (fps,count,motion)==(30,12,True)
        return list(packets)

    def test(*args):
        frames=[]
        old=Phone.StretchDIBits
        def capture(g,dc,x,y,width,*etc):
            address=g.word(g.cpu.reg_read(UC_ARM_REG_SP)+20)
            assert not g.rejected_rgb565 and width==800
            frames.append(sha256(g.cpu.mem_read(address,800*480*2)).hexdigest())
            return old(g,dc,x,y,width,*etc)
        with patch.object(worker.emu,'stress_frames',frozen),patch.object(Phone,'StretchDIBits',capture):
            result=checked(partial(compare,version=version),*args)
        assert len(frames)==72 and len(set(frames[:12]))==12 and frames==frames[:12]*6
        assert result.pop('profile')==version
        return dict(same_decoder=result,screen=frames[:12])

    with patch.object(ce,'build',select):
        return candidate(test)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enabled checks required')
    if sys.argv[1:] not in ([],['--r6']):raise ValueError('fixed version pair required')
    before,after=(R4,R6) if sys.argv[1:] else (R3,R4)
    assert payload(before)==payload(after)
    packets=tuple(worker.emu.stress_frames(30,12,motion=True))
    source=[sha256(x).hexdigest() for x,_ in packets]
    assert len(set(source))==12
    previous=run(before,packets)
    current=run(after,packets)
    assert previous==current
    print(json.dumps(dict(versions=[before,after],source=source,identical=True,**current),indent=2))

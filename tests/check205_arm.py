"""Require route-specific ARM allocation sizes and unchanged output on both paths."""
import json
from unittest.mock import patch
from check189_session import Observed
from check190_split import Split
from check196_fragment import Exact
from check198_compare import read
from check200_follow import integrated
from check203_ownership import trial
from check205_route import candidate


def checked(exercise,*args):
    allocations=set()

    def prepare(g,dev,hdr,size,*values):
        assert g.wave_opened and size==32 and dev==0x4321
        index=len(g.wave_slots)
        slots=16 if isinstance(g,Split) else 4
        assert index<slots and hdr not in g.wave_slots
        if index==0:
            g.playback_base=hdr-20
            g.slot_count=slots
        base=g.playback_base
        n,_,zero=g.allocations[base]
        assert n==612+3840*slots and zero and g.word(base+608)==slots
        assert hdr==base+20+32*index and g.word(hdr)==base+612+3840*index
        assert g.word(hdr+4)==3840 and g.word(hdr+16)==0
        allocations.add((slots,n))
        g.wave_slots.add(hdr)
        g.put(hdr+16,2)
        return 0

    def free(g,h,*values):
        if h!=getattr(g,'playback_base',None):
            return super(Observed,g).LocalFree(h,*values)
        size,mapped,zero=g.allocations[h]
        assert zero and size==612+3840*g.slot_count
        assert not g.wave_opened and not g.wave_slots
        assert g.word(h)==g.word(h+8)==0 and g.word(h+540)==g.submitted
        assert bytes(g.cpu.mem_read(h+532,8))==bytes(8)
        g.submitted=0
        g.cpu.mem_unmap(h,mapped)
        del g.allocations[h]
        g.playback_base=None
        return 0

    with patch.object(Observed,'waveOutPrepareHeader',prepare,create=True), \
            patch.object(Observed,'LocalFree',free),patch.object(Exact,'LocalFree',free), \
            patch.object(Exact,'reserve205',True,create=True):
        return exercise(allocations,*args)


def verify(*args):
    def suite(allocations,*args):
        depth=trial(*args,16)
        depth['playback_bytes']=62052
        assert allocations=={(16,62052)}
        follow=integrated(*args)
        assert json.loads(json.dumps(follow))==read('follow200')['session']
        assert allocations=={(16,62052),(4,15972)}
        return dict(allocations=sorted(allocations),follow200=True,ownership=depth)
    return checked(suite,*args)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enabled checks required')
    print(json.dumps(candidate(verify),indent=2))

"""C64x+ LDNDW request semantics. No physical DSP or hardware timing."""
from collections import Counter
import json
from check124_dsp import chroma,run,trace


def window(source,*,flags):
    return chroma(source,flags=(*flags,'-DOASIS_PACK138_WINDOW'))


def compare():
    if not __debug__:raise ValueError('full checks required')
    before=run(chroma)
    after=run(window)
    assert before==after
    pairs=Counter()
    for left in range(0,16,2):
        args=dict(group_luma=True,group_chroma=True,crop=left)
        old=trace(True,**args)
        new=trace(True,window=True,**args)
        assert len(old)==len(new)==16 and new==[300]*16
        pairs.update(old)
    assert sum(pairs.values())==128 and set(pairs)=={300,400,500,600}
    return dict(physical=False,hardware_timing=False,compiler=after['compiler'],
                source=after['source'],prior_loads_per_pair=pairs,window_loads_per_pair=300,
                reduced=128-pairs[300],same=pairs[300],input_bytes=2400,output_bytes=3200,
                differential=after['legacy'],preemptible=after['preemptible'],
                retired_bytes_at_first_store=after['retired_bytes_at_first_store'])


if __name__=='__main__':print(json.dumps(compare(),indent=2))

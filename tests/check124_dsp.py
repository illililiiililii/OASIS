"""Compare separately aligned decoded chroma against the luma producer."""
from itertools import product
import json
from check101_dsp import luma
from check100_dsp import run,trace


def chroma(source,*,flags):
    return luma(source,flags=(*flags,'-DOASIS_PACK124_CHROMA'))


def compare():
    control=run(luma)
    current=run(chroma)
    assert control==current
    cases=[]
    for left in range(0,16,2):
        old=trace(True,group_luma=True,crop=left)
        new=trace(True,group_luma=True,group_chroma=True,crop=left)
        for i,(y,u,v,dp) in enumerate(product((0,4),repeat=4)):
            aligned=(u+left//2)%8==(v+left//2)%8==0
            narrow=(y+left)%8!=0 or dp!=0
            if aligned and narrow:
                assert (old[i],new[i])==(600,500)
                cases.append([left,y,u,v,dp])
            else:
                assert old[i]==new[i]
    assert len(cases)==6
    return dict(physical=False,compiler=current['compiler'],source=current['source'],
                row_pairs=128,order='left y u v pitch (base addresses and pitch modulo 8)',
                changed=cases,loads_on_changed_pairs=[600,500],bytes_per_pair=2400,
                differential=current['legacy'],preemptible=current['preemptible'],
                retired_bytes_at_first_store=current['retired_bytes_at_first_store'])


if __name__=='__main__':
    print(json.dumps(compare(),indent=2))

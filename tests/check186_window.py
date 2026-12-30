"""Apply the original camera copy and owner checks to both desktop traces."""
import json
import sys
from array import array

from check185_acquisition import report,CONTROL,ROOT,TAG,digest
from check96_copy_window import window,stock85


def compare(n):
    evidence=report(n)
    pixels=stock85()
    positions=[i for i,v in enumerate(array('H',pixels)) if v==0xf818]
    assert len(positions)==360777
    result={}
    for label,folder in [('pc52',CONTROL),('pc64',ROOT/('rear'+n)/TAG)]:
        record=evidence[label]
        events=list(map(json.loads,(folder/'rear86.jsonl').read_bytes().splitlines()))
        request=events[0]['ticks']
        finish=json.loads((folder/'completion89.json').read_bytes())
        assert request==finish['operator89'][2][2] and finish['navi_ready_at_R']
        view=window(folder,record|dict(profile=label),pixels,positions,events,request)
        assert view['first_dma']==record['first_dma_ticks']
        loader=json.loads((folder/'gc89.json').read_bytes())
        art,=[r for r in loader['events'] if r[0]==674 and request<=r[2]<request+view['full']]
        assert art[1]==1 and art[5]==0 and request<art[2]<=art[4]<=request+view['owner']
        assert all(r['warning']==8005 and r['guide']==15218 and r['copied']==[480,0]
                   for r in view['overlap'])
        result[label]=dict(**view,resource_start=art[2]-request,resource_return=art[4]-request,
                           trace=record['sha256'],context=digest(folder/'input89.json'),
                           after_dma=view['copy_start']-view['first_dma'])
    return result


if __name__=='__main__':
    print(json.dumps(compare(*sys.argv[1:]),indent=2))

"""Keep one stream through all 1..20 ms message durations and reverse the order."""
import json
from check196_fragment import one,check


def sweep(*args):
    sizes=[n*32 for n in range(1,21)]
    a=one(*args,sizes,len(sizes),False)
    b=one(*args,sizes[::-1],len(sizes),True)
    assert a['bytes']==b['bytes']==40320 and a['blocks']==b['blocks']==20
    assert a['sha256']==b['sha256']
    return [a,b]


if __name__=='__main__':
    print(json.dumps(check(sweep,split=True,idle=True,packet=True),indent=2))

"""Keep 1702 as a failed UI run. Independently measure its closed audio evidence."""
import json
from check174_route import compare,ROOT,TAGS,fetch
from check89_closed import spectral
from check89_wire import summarize
from check172_signal import measure

if __name__=='__main__':
    if not __debug__:
        raise ValueError('checks required')
    home=compare(63,'1702')
    assert not home['match'] and home['delta']==dict(box=(0,53,400,86),pixels=12495)
    folder,r,_,_=fetch(63,'1702')
    assert not (folder/'route170.json').exists() and r['goodbye'] and r['exit_seen']
    assert all(e['ok'] for e in r['surfaces'])
    wire=summarize(r)
    assert [wire[k]['count'] for k in ('music','guide','video')]==[66,12,42]
    ref=json.loads((ROOT/(TAGS[63]+'1701')/'closed89.json').read_bytes())
    result=measure('1702',folder,r,ref,spectral(folder/'synthetic.wav'))
    print(json.dumps(dict(synthetic=True,physical=False,passed=False,home=home,diagnostic=result),indent=2))

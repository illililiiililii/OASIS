"""Fresh USB session including the PC SW decoders and native WaveOut cleanup."""
from hashlib import sha256
import json
import sys
from check111_controls import Controls,TAGS,ROOT,renderer,main
from check112_audit import audit


def run(n):
    tag=TAGS[63]+n
    if not __debug__ or not n.startswith('170') or not n.isascii() or not n.isdecimal() or (ROOT/tag).exists():
        raise ValueError('fresh isolated controls trial required')
    target,pin,_=renderer.FRESH
    assert sha256(target.read_bytes()).hexdigest()==pin
    main(tag,'retire','stages',guest=Controls,home=True,renderer=63,route170=True)
    r=audit(n)
    previous=json.loads((ROOT/(TAGS[63]+'1662')/'preferences166.json').read_bytes())['second']
    assert r['visits']==23 and r['frames']==42 and r['aac']==66 and r['guide']==12
    for key in ('visit12-media','visit17-media','visit21-full-map'):
        assert r['rgb'][key]==previous['rgb'][key],key
    with (ROOT/tag/'route170.json').open('x') as f:
        json.dump(r,f,indent=2)
    print('verified170',n,flush=True)


if __name__=='__main__':
    n,=sys.argv[1:]
    run(n)

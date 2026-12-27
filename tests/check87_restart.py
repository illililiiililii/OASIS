"""Compare synthetic ACC notification trials and a fresh boot after the stock Explorer trace."""
from hashlib import sha256
import json
from PIL import Image
from check87_entry import ROOT, HERE, dispatch
from oasis87_panel import AFTER

PAGES=dict(map='5a359d62a1df80b9558fb2c219b0af1725ef34e0a1da5fcb4e17f07b6f5a8c85',
           radio='78e3ca76328a49c2f664ecff2d42a59aec7d6f4217adb028b2e6fd7246c1bd4d',
           menu='b0b0bbe89c5ac9c82cf38e23dd67eb45bb0f104034ba9de1726e77659016cf72',
           info='8ce7b7a424b40e3a4a11b7ee1414c823847e08d7a14b438751b0b5d9183be586',
           version='64c7a5a872a595d5a892941c55aad6aebfe007c3fd17e7d9b8150c16d4532770')


def image(path,stem):
    with Image.open(path/(stem+'.png')) as screen:
        assert screen.size==(800,480)
        return sha256(screen.convert('RGB').tobytes()).hexdigest()


def read(tag):
    path=ROOT/('stock86v87'+tag)
    rows=list(map(json.loads,(path/'system.jsonl').read_text().splitlines()))
    assert [t for t,_,_ in rows]==sorted(t for t,_,_ in rows)
    return path,rows,(path/'monitor.bin').read_bytes()


def signals(tag):
    path,rows,serial=read(tag)
    stages=[(t,x[0],x[1]) for t,k,x in rows if k=='stage']
    assert [n for _,n,_ in stages]==[1,2,3,4]
    start,_,pos=stages[0]
    assert (b'Can create explorer' in serial[:pos])==(tag=='acc')
    assert [x for t,k,x in rows if t>=start and k=='MICOM']==['e0021100','e0021200','e0021b02']
    outbound=[(t-start,x) for t,k,x in rows if t>=start and k=='CE']
    assert [x for _,x in outbound]==([] if tag=='acc' else ['e0010c','e00101'])
    assert (b'CStateSystemShutdown::onEntry' in serial[pos:])==(tag=='ctrl')
    frames=[image(path,f'acc{i}') for i in range(1,5)]
    assert len(set(frames))==1
    return dict(stage_ticks=[t for t,n,v in stages],ce_delta=outbound,manager_lines=serial[pos:].count(b'SysMag'),
                frame_sha=frames[0],sampled_frames=4,rail_transition=False)


def restart():
    name,pin=AFTER
    assert sha256((ROOT/name/'cow.bin').read_bytes()).hexdigest()==pin
    trace=(HERE/'cold2.log').read_text(encoding='utf8')
    assert name in trace and "stop guest_stopped 0 False" in trace
    p,rows,u=read('cold')
    assert b'can create explorer' not in u.lower()
    assert all(b'complete register process -- path_'+app in u.lower() for app in (b'av',b'navi'))
    requests=[x for t,k,x in rows if k=='CE']
    assert requests[:2]==['e00103','e00102'] and 'e0010c' not in requests
    assert {x:image(p,x) for x in PAGES}==PAGES
    return dict(seed=pin,first_ce=requests[:2],rgb=PAGES,exceptions=u.count(b"Exception '"),
                physical_watchdog_verified=False,physical_ACC_verified=False)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    print(json.dumps(dict(dispatch=dispatch(),after_explorer=signals('acc'),control=signals('ctrl'),
                          restart=restart()),indent=2))

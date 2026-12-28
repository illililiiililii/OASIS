"""Frame budget of the observed model. Do not convert host execution time into target MHz."""
import json
from collections import Counter
from hashlib import sha256
from oasis88_package import DOC,lab
from oasis_surface import PIXELS,START, LIMIT
from oasis87_endpoints import evidence
from oasis89_traffic import bank,Traffic


def reject(fn):
    try: fn()
    except ValueError: return
    raise AssertionError('invalid DMA witness accepted')


def limits():
    assert bank(START,2,4,0)==('surface',START,START+2)
    assert bank(START+192,64,4,-64)==('surface',START,START+256)
    assert bank(LIMIT-128,32,4,32)==('surface',LIMIT-128,LIMIT)
    reject(lambda:bank(START,2,2,-1))
    reject(lambda:bank(LIMIT-127,32,4,32))
    reject(lambda:bank(0x10f0fff0,16,2,16))
    reject(lambda:bank(0x10f04000,0,2,16))
    reject(lambda:bank(0x10f04000,32,0,16))
    o=Traffic()
    reject(lambda:o.transfer(0,0,4))
    o.descriptor(0,0x8010020c,0xf0,0x10f04000,0x82800000,8,2,8,8,0)
    reject(lambda:o.transfer(0,0,15))
    reject(lambda:o.transfer(1,0,16))
    reject(lambda:o.descriptor(1,0x8010120c,0xf0,0x10f04000,0x82800000,8,2,8,8,0))
    o.transfer(0,0,16)
    assert o.by_path=={'l1d_to_pool':16}


def summarize(raw):
    obj=json.loads(raw)
    assert obj['verified'] and obj['frames']==8 and obj['neutral_control']
    assert obj['bridge_sha256']=='4e70275cd88034a63710cf863b663fb29d863811bf717b35a9bd2e70b9f665ae'
    assert obj['engine_sha256']=='03aef5dfd9c6e82766f9a1104733452ee42a0ee6bfa10e0467f7653f6348217e'
    assert obj['mail79']['read']==obj['mail79']['w1c']==len(obj['qdma'])==32
    assert [o['owner'] for o in obj['owners']]==['AA','DMB','AA']
    frames=[q for q in obj['qdma'] if q['command']==0x803]
    assert obj['retired']==len(frames)==len(obj['records'])==20
    flags=Counter()
    touched=Counter()
    for q,r in zip(frames,obj['records'],strict=True):
        a=q['traffic89']
        assert not r['missing'] and not r['outside'] and not r['dma_bytes'] and r['fenced']
        assert sum(a['bytes'].values())==sum(c['bytes'] for c in q['channels'])
        assert a['bytes']=={'l1d_to_pool':610560,'pool_to_pool':61056}
        assert a['flags']['descriptors']==a['flags']['final_enabled']==64
        assert a['flags']['normal_nonposted_final']==a['flags']['intermediate_enabled']==0
        assert not q['traffic']
        flags.update(a['flags'])
        touched.update(a['bytes'])
    assert all(not q['traffic89']['bytes'] for q in obj['qdma'] if q['command']!=0x803)
    qpool=(touched['l1d_to_pool']+2*touched['pool_to_pool'])//len(frames)
    assert qpool==732672 and PIXELS==768000
    return dict(raw_sha256=sha256(raw).hexdigest(),mail=obj['mail79'],owners=['AA','DMB','AA'],
                commands=len(obj['qdma']),pictures=len(frames),flags=flags,total_transfer_B=touched,
                flags87=evidence(obj),pool_B_per_picture=qpool,packed_B_per_picture=PIXELS,
                at_30_hz_Bps=dict(qdma_pool_addresses=qpool*30,packed_output=PIXELS*30,
                                  packed_scanout=PIXELS*30,additional_packed_copy=2*PIXELS*30),
                scope='Event bytes in PC model. Excludes CPU scratch/cache, display refresh, memory bus and bus arbitration.')


def verify_handoff(left,right):
    # Only independently scheduled ARM progress and host duration may differ.
    a,b=[json.loads(s) for s in (left,right)]
    x,y=[summarize(s) for s in (left,right)]
    assert {k for k in a.keys() | b.keys() if a.get(k)!=b.get(k)}<={'arm_progress','records'}
    assert a.keys()==b.keys()
    for picture,after in zip(a['records'],b['records'],strict=True):
        assert picture.keys()==after.keys()
        assert all(picture[k]==after[k] for k in picture if k not in ('submit','arm_steps','host_dsp_ns'))
    return dict(before=x['raw_sha256'],after=y['raw_sha256'],same_frames=y['pictures'],
                identical_qdma=len(b['qdma']),equal_irqs=y['mail'],owners=y['owners'])


if __name__=='__main__':
    if not __debug__: raise ValueError('assertions required')
    limits()
    proof=summarize((lab.WORK/'astra89/traffic.out').read_bytes())
    dest=DOC/'oasis89/traffic.json'
    blob=(json.dumps(proof,indent=2)+'\n').encode()
    if dest.exists():
        assert dest.read_bytes()==blob
    else:
        with dest.open('xb') as f:f.write(blob)
    print(proof['at_30_hz_Bps'])

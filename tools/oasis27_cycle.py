"""OASIS retained NAVI resource OEM experiment, virtual USB only."""
from oasis27_cut import setup
from oasis27_side import OLD, NEW, OUT
from oasis27_stage import PINS
from oasis26_oem import (MANIFEST, STOCK, ROOT, RUN, MEDIA, OEM, STOCK_PIN, TARGET, CLOCK,
                         RESTORE_UI, REPLAY, bound_snapshot, snapshot, hashes, load,
                         file_hash, phase, verify_stage, assess_pair, disk_partition_ranges,
                         read_update_journal)
from oasis27_analyze import analyze
from verify_av9_order import verify
import json

TRIAL=OUT/'install'
RETURN=OUT/'return'


def check(chain,restore=False):
    base=bound_snapshot(MEDIA,STOCK,OEM/'GD13MY',[],STOCK_PIN)
    official={p:bytes.fromhex(h) for p,h in hashes(base.payloads).items()}
    assert len(official)==119 and NEW not in official
    if not chain:
        cap=assess_pair(base,load(TRIAL/'archive'),PINS)
        assert not cap['conditions'][0]['reject']
        print(json.dumps(cap),flush=True)
    expected_path=TRIAL/'installed.json'
    assert file_hash(expected_path)=='25995fddfdd4cb5f43b7416d20885cd2975b1219ad177e7928d0d0367a7d4c1c'
    expected={k:bytes.fromhex(v) for k,v in json.loads(expected_path.read_bytes()).items()}
    assert len(expected)==124 and expected[OLD]==official[OLD] and expected[TARGET]==official[TARGET]
    volume=bytearray(base.volume)
    del base
    original=snapshot(volume,'initial',official,expected)
    with STOCK.open('rb') as f:
        parts=disk_partition_ranges(f.read(512))
    start,end=parts[0]['lba']
    protected=[]
    for key in (OLD,TARGET):
        item=original['resources'][key]
        assert item['contiguous']
        lba=start+3072+2*4608+item['first']-2
        protected.append(range(lba,lba+item['clusters']))
    for path,pin in chain:
        assert file_hash(path)==pin
        for lba,raw in read_update_journal(path,parts).items():
            if any(lba in span for span in protected):
                raise ValueError('Retained resource overwritten')
            if start<=lba<=end:
                index=(lba-start)*512
                volume[index:index+512]=raw
        assert file_hash(path)==pin
    if not chain:
        return original
    result=snapshot(volume,'initial' if restore else 'apply',official,expected)
    for key in (OLD,TARGET):
        assert original['resources'][key]==result['resources'][key]
    return result


def run():
    setup()
    assert file_hash(REPLAY)=='02df2976336c6019bb46613fa91637b9f1224192607d85f1124c4df1e4c8a38c'
    assert file_hash(RESTORE_UI)=='9ea90acc2516045740071487acda4f0ddc8c6a5b469861d81bf96c3c49632ad9'
    MANIFEST[TRIAL]='9b5b437a449a99d05d9452341cf2edfcc31d3ae56cab3ddef87cd74ddf0707b5'
    MANIFEST[RETURN]='259a8756808bdcad34f30a10a5de4fbead9d421d267381a0360be2c8ef543f2e'
    chain=[]
    for root in (TRIAL,RETURN):
        verify_stage(root)
    assert check(chain)['members']==119
    for root in (TRIAL,RETURN):
        back=root==RETURN
        for stage in ('prepared','applied','cold'):
            key='side27-'+root.name+'-'+stage
            phase(key,chain,None if stage=='cold' else stage,root,ordered=stage=='applied',restore=back)
            if stage=='applied':
                order=verify(RUN/key/'oem.allocation.jsonl',root/'archive',side=not back)
                print('Order',order['members'],order['bytes'],flush=True)
                print('Trace',json.dumps(analyze(RUN/key,chain[:-1])),flush=True)
            if stage!='prepared':
                outcome=check(chain,back)
                (RUN/(key+'.json')).write_text(json.dumps(outcome,indent=2))
                print(key,outcome['members'],outcome['volume_sha256'],
                      {k:v['breaks'] for k,v in outcome['resources'].items() if v['breaks']},flush=True)
        verify_stage(root)


if __name__=='__main__':
    run()

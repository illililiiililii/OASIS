"""Second interruption during a *real guest restore*, in an isolated RAM copy."""
from oasis27_results import PINS, CASES, review
from oasis27_cycle import RUN, RETURN, MANIFEST, analyze, check, file_hash, phase, verify_stage
from oasis27_cut import setup
from oasis27_post import mmap, apply, allocation_stats, fat32_inventory, STOCK
import json


def run():
    setup()
    MANIFEST[RETURN]='259a8756808bdcad34f30a10a5de4fbead9d421d267381a0360be2c8ef543f2e'
    verify_stage(RETURN)
    origin=RUN/CASES[1][0]
    seeds=[(RUN/name/'writes.bin',pin) for name,pin in PINS]
    target=RUN/'side27-restore-interrupted'
    if target.exists() or (origin/'cut-8.bin').exists():
        raise ValueError('Do not overwrite an earlier experiment')
    assert review(1)['ownership']['peak_unowned_command']['equal_orphan']==[69809,8]
    assert file_hash(origin/'oem.mmc')=='8b61d34c8a4f930be43215e52a2238f4a1f4ad51b40ee4d647d91ad98c3629b7'
    analyze(origin,seeds,emit=8)
    cut=origin/'cut-8.bin'
    seeds.append((cut,file_hash(cut)))
    def observe():
        with STOCK.open('rb') as f,mmap.mmap(f.fileno(),524288*512,access=mmap.ACCESS_COPY,
                                             offset=2048*512) as data:
            for p,h in seeds:
                assert file_hash(p)==h
                apply(data,p)
            assert fat32_inventory(data,2048)['fats_equal']
            return allocation_stats(data,512000)
    before=observe()
    assert before['unowned']==69809
    print('Cut',seeds[-1][1],before,flush=True)
    phase(target.name,seeds,'applied',RETURN,ordered=True,restore=True)
    verify_stage(RETURN)
    evidence=dict(before=before,after=observe(),cut=seeds[-2][1],trace=analyze(target,seeds[:-1]))
    print(json.dumps(evidence),flush=True)
    (target/'evidence.json').write_text(json.dumps(evidence,indent=2))
    # Fail closed even when the OEM UI reports success.
    assert check(seeds,True)['members']==119
    phase(target.name+'-cold',seeds,None,RETURN,restore=True)
    assert check(seeds,True)['members']==119


if __name__=='__main__':
    run()

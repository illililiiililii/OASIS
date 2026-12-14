"""Offline retained-resource audit. Never updates media. Journals are final sector sets."""
import argparse
from io import BytesIO
import json
from pathlib import Path
from audit_gd13my_oem_app import PyFatBytesIOFS, fat32_inventory
from av10_gate import check, ROOT, PAIR, JOURNALS, COLD, digest, disk_partition_ranges
from av10_keep import OEM, OFFICIAL, TARGET, LAB
from av11_cycle import inventory, overlay, snapshot


def chains(volume):
    with PyFatBytesIOFS(BytesIO(volume)) as fs:
        for p in sorted(fs.walk.files('/')):
            ent = fs._get_dir_entry(p)
            if ent.filesize:
                chain = list(fs.fs.get_cluster_chain(ent.get_cluster()))
                yield p.casefold(), chain


def observe(vol, mode, official, trial, anchor):
    summary = snapshot(vol, mode, official, trial)
    fragments = {}
    firsts = {}
    for p, seq in chains(vol):
        firsts[p] = seq[0]
        breaks = sum(b != a+1 for a,b in zip(seq,seq[1:]))
        if breaks:
            fragments[p] = breaks
    if summary['resources'][TARGET] != anchor or not anchor['contiguous']:
        raise ValueError('Retained extent not identical')
    return dict(sha256=digest(vol), members=summary['members'], owned=summary['owned'],
                fragmented=fragments, rb_breaks=fragments.get(TARGET,0)),firsts


def fault_probes(old,vol,firsts,mode,official,trial,anchor):
    # Lose one changed data sector without changing either FAT, or one FAT sector.
    # This models missing writes, not their order in a real power cut.
    meta = fat32_inventory(vol,2048)
    f1,f2 = (n-2048 for n in meta['fat_copy_lbas'])
    base = f2 + (f2-f1)
    if vol[13]!=1:
        raise ValueError('Expected 512 byte clusters')
    def changed(n):
        return old[n*512:n*512+512]!=vol[n*512:n*512+512]
    fat=next(n for n in range(f1,f2) if changed(n))
    path,sector=next((p,base+c-2) for p,c in sorted(firsts.items())
                     if p!=TARGET and p.endswith('.exe') and changed(base+c-2))
    results={}
    for kind,n,reason in [('one_fat',fat,'FAT disagreement'),
                          ('payload',sector,'APP content mismatch '+path),
                          ('retained',base+anchor['first']-2,'APP content mismatch '+TARGET)]:
        start=n*512
        damaged=bytearray(vol)
        if kind=='retained':
            damaged[start]^=1
        else:
            damaged[start:start+512]=old[start:start+512]
        try:
            snapshot(damaged,mode,official,trial)
        except ValueError as exc:
            if str(exc)!=reason:
                raise
            results[kind]=dict(relative_sector=n,rejected=str(exc))
        else:
            raise ValueError('Accepted damaged volume')
    return results


def evaluate(media,disk,cycle):
    baseline,raw=check(media,disk,[])
    official=inventory(OEM/'GD13MY',OFFICIAL)
    trial=inventory(ROOT/'archive',PAIR)
    trial[TARGET]=official[TARGET]
    raw_cycle=cycle.read_bytes().replace(b'\r\n', b'\n')
    if digest(raw_cycle)!='8268ba4946fd85478dc4c0d5fe99de3950f2a1722d400e6605f1a18b53e6ce14':
        raise ValueError('Unknown comparison evidence')
    stages=json.loads(raw_cycle)['stages']
    pins=[*JOURNALS,COLD,*[r['sha256'] for r in stages]]
    names=('keep-prepared','keep-applied','cold11','four-prepared','four-applied',
           'coldfour','again-prepared','again-applied','coldagain')
    parts=disk_partition_ranges(raw[:512])
    vol=bytearray(raw[1048576:])
    anchor=baseline['retained']
    report={'stock':observe(vol,'initial',official,trial,anchor)[0]}
    for i,(name,pin) in enumerate(zip(names,pins,strict=True)):
        if i%3==1:
            old=bytes(vol)
        record=overlay(vol,parts,LAB/name/'writes.bin',baseline['start'],anchor['clusters'])
        if record['sha256']!=pin or record['rb']:
            raise ValueError('Changed journal or retained write')
        if not i%3:
            continue
        mode='rollback' if i//3==1 else 'apply'
        row,firsts=observe(vol,mode,official,trial,anchor)
        if i%3==1:
            row['probes']=fault_probes(old,vol,firsts,mode,official,trial,anchor)
            del old
        elif report[names[i-1]]['sha256']!=row['sha256']:
            raise ValueError('DiskA changed on cold boot')
        report[name]=row
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('media','disk','cycle'):
        parser.add_argument(key,type=Path)
    args=parser.parse_args()
    print(json.dumps(evaluate(**vars(args)),indent=2))

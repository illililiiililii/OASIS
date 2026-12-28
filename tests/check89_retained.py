"""Detect transient data writes or FAT changes to retained .061 files."""
from contextlib import ExitStack
from hashlib import sha256
from struct import Struct
from collections import Counter
import sys
import json
from check89_tail import RES,FAT,ROOT,records,MANAGER
from check89_minimal import RUN,MANIFEST,AFTER,CHANGES,SEED
from check88_live import paths, mount, lab, v, read_sectors
from oasis88_package import DOC, TARGET, digest
from gates46_resume import stock

OUT=DOC/'oasis89'
BLOCK=Struct('<128I')


def inventory(image,parts,changes,excluded=CHANGES):
    retained=set(stock())-excluded
    assert len(retained)==119-len(excluded) and MANAGER not in retained
    assert (TARGET in retained)==(TARGET not in excluded)
    links={}
    ownership={}
    with mount(image,parts,changes,0) as fs:
        for name in fs.walk.files('/'):
            key=name.casefold()
            if key not in retained:continue
            node=fs._get_dir_entry(name)
            clusters=list(fs.fs.get_cluster_chain(node.get_cluster())) if node.filesize else []
            assert len(clusters)==(node.filesize+511)//512 and key not in links
            links[key]=clusters
            for c in clusters:
                assert 2<=c<512002 and c not in ownership
                ownership[c]=key
    assert set(links)==retained
    return links,ownership


def originals(image,start,changes,ids):
    def sector(k):
        if start+k in changes:return changes[start+k]
        image.seek((start+k-lab.DISK_START_LBA)*512)
        return image.read(512)
    out={}
    for k in {c//128 for c in ids}:
        a,b=sector(RES+k),sector(RES+FAT+k)
        assert a==b and len(a)==512
        out[k]=a
    return out


def written(stream,start,end,ids,prior):
    payload=Counter()
    fat_changed=set()
    cmds=sectors=data_hits=fat_hits=0
    copies=[0,0]
    for n,lba,raw in records(stream):
        width=len(raw)//512
        assert n==cmds+1 and start<=lba<=lba+width-1<=end
        cmds+=1
        sectors+=width
        for j in range(width):
            off=lba-start+j
            if off>=ROOT:
                c=off-ROOT+2
                if c in ids:
                    payload[ids[c]]+=1
                    data_hits+=1
            elif off>=RES:
                side,k=divmod(off-RES,FAT)
                copies[side]+=1
                if k not in prior:continue
                block=raw[512*j:512*(j+1)]
                if block==prior[k]:continue
                for i,(x,y) in enumerate(zip(BLOCK.unpack(block),BLOCK.unpack(prior[k]),strict=True)):
                    c=128*k+i
                    if c in ids and x!=y:
                        fat_hits+=1
                        fat_changed.add(ids[c])
    return dict(commands=cmds,sectors=sectors,fat_sector_writes=copies,payload_hits=data_hits,
                named_payload_files=len(payload),fat_link_hits=fat_hits,named_link_files=len(fat_changed),
                rb_payload=payload[TARGET],rb_link=TARGET in fat_changed)


def evidence(which,pin):
    excluded=CHANGES
    from check89_cycle import SELECTIVE
    key=which.removesuffix('undo')
    minimal=key in SELECTIVE
    if minimal:
        from check89_cycle import factory89
        from check89_factory_cycle import selection
        enhanced=SELECTIVE[key]
        excluded=selection(enhanced)[-1]
        js,_=factory89('restore-applied' if which.endswith('undo') else 'install-applied',enhanced=enhanced)
    elif which=='base88':
        js=paths('base','install-applied')
        assert pin==json.loads((OUT.parent/'oasis88/base-install-window.json').read_bytes())['trace']
    else:
        assert which=='delta89' and RUN.resolve()==RUN
        receipt=json.loads((RUN/'install-applied.json').read_bytes())
        assert receipt['manifest']==MANIFEST and receipt['expected']==AFTER and not receipt['physical']
        js=[SEED]+[(RUN/k/'writes.bin',receipt[k]['pin']) for k in ('install-prepared','install-applied')]
    p=js[-1][0].parent/'oem.mmc'
    with ExitStack() as stack:
        stack.enter_context(lab.hold(lab.STOCK,lab.MEDIA,js))
        stack.enter_context(lab.read_share(p))
        assert p.resolve()==p and digest(p)==pin
        image=v.AppPartitionOverlay(stack.enter_context(lab.MEDIA.open('rb')),
                                    stack.enter_context(lab.STOCK.open('rb')))
        parts,data=read_sectors(image,js[:-1])
        start,last=parts[0]['lba']
        assert start==lab.DISK_START_LBA+2048 and last-start==524287
        chains,ids=inventory(image,parts,data,excluded)
        prior=originals(image,start,data,ids)
        with p.open('rb') as stream:
            report=written(stream,start,last,ids,prior)
        data.update(lab.read_update_journal(js[-1][0],parts))
        after,_=inventory(image,parts,data,excluded)
        changed=sum(chains[name]!=after[name] for name in chains)
    result=dict(kind=which,pin=pin,journal=js[-1][1],watched_files=len(chains),clusters=len(ids),
                chain_digest=sha256(json.dumps(chains,sort_keys=True).encode()).hexdigest(),
                changed_chains=changed,**report)
    if TARGET in excluded:
        result.update(rb_payload=None,rb_link=None)
    if which=='delta89' or minimal:
        assert not (report['payload_hits'] or report['fat_link_hits'] or changed),result
    return result


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=3:raise ValueError('profile and frozen trace required')
    data=evidence(sys.argv[1],sys.argv[2])
    blob=(json.dumps(data,indent=2)+'\n').encode()
    out=OUT/(sys.argv[1]+'-retained.json')
    if out.exists():assert out.read_bytes()==blob
    else:
        with out.open('xb') as f:f.write(blob)
    print(data)

"""OASIS offline A003 rollback. Only private memory mappings, no device writer.

Leave an existing FAT divergence in place until every other byte has
been checked. This cannot make an interrupted FAT safe to mount.
"""
from contextlib import ExitStack
from hashlib import sha256
import json
import mmap
from oasis30_post import DOC, lab
from oasis30_recovery import (apply, read_share, records, STOCK, STOCK_SHA, SIZE,
                              STEP, BLOCK, RESERVED, DISK_START_LBA, summarize, undo)

A, B, DATA = (x*BLOCK for x in (3072, 7680, 12288))


def holdback(stock, image):
    if len(stock)!=SIZE or len(image)!=SIZE or stock[:A]!=image[:A] or stock[A:B]!=stock[B:DATA]:
        raise ValueError('untrusted layout or reserved region')
    for i in range(A, B, BLOCK):
        j = i+B-A
        if image[i:i+BLOCK] != image[j:j+BLOCK]:
            return i if image[i:i+BLOCK] != stock[i:i+BLOCK] else j
    raise ValueError('no existing split, separate recovery required')


def plan(stock, image, last):
    # No directory traversal or inference from either damaged FAT.
    for start, end in ((DATA,SIZE),(A,DATA)):
        for offset in range(start,end,STEP):
            n=min(end-offset,STEP)
            a,b=stock[offset:offset+n],image[offset:offset+n]
            if a!=b:
                for i in range(0,n,BLOCK):
                    if offset+i!=last and a[i:i+BLOCK]!=b[i:i+BLOCK]:
                        yield offset+i
    if summarize(stock,image)!=1 or last!=holdback(stock,image):
        raise ValueError('readback before final sector')
    yield last


def trial(side):
    root=lab.WORK/'astra30/cycle-A003'
    cycle=json.loads((DOC/'A003-cycle.json').read_bytes())
    cut=cycle['rollback_cut'] if side=='restore' else json.loads((DOC/'A003-cut.json').read_bytes())
    seeds=['install-prepared']
    if side=='restore':
        seeds+=['install-applied','install-cold','restore-prepared']
    trace=root/(side+'-applied')/'oem.mmc'
    pins=[(STOCK,STOCK_SHA),(trace,cut['trace'])]+[(root/name/'writes.bin',cycle[name]['journal']) for name in seeds]
    with ExitStack() as stack:
        for path,pin in pins:
            stack.enter_context(read_share(path))
            if lab.file_hash(path)!=pin:
                raise ValueError('untrusted input')
        f=stack.enter_context(STOCK.open('rb'))
        def view(access):
            return stack.enter_context(mmap.mmap(f.fileno(),SIZE,access=access,offset=2048*BLOCK))
        stock=view(mmap.ACCESS_READ)
        if sha256(stock).hexdigest()!=cut['stock_volume_sha256']:
            raise ValueError('wrong stock volume')
        def interrupted():
            image=view(mmap.ACCESS_COPY)
            for path,_ in pins[2:]:
                apply(image,path)
            with trace.open('rb') as stream:
                for n,lba,data in records(stream):
                    i=(lba-DISK_START_LBA-2048)*BLOCK
                    if i<A or i+len(data)>SIZE:
                        raise ValueError('out of domain')
                    image[i:i+len(data)]=data
                    if n==cut['interrupted_at']:
                        return image
            raise ValueError('no cut')
        old=interrupted()
        total=summarize(stock,old)
        undo(stock,old,total//2)
        old_equal=old[A:B]==old[B:DATA]
        left=summarize(stock,old)
        old.close()
        image=interrupted()
        last=holdback(stock,image)
        for n,pos in enumerate(plan(stock,image,last),1):
            if n>=total//2:
                # A torn sector on the second interruption.
                delta=[i for i in range(BLOCK) if image[pos+i]!=stock[pos+i]]
                if len(delta)<2:
                    image[pos:pos+BLOCK]=stock[pos:pos+BLOCK]
                    continue
                prefix=delta[len(delta)//2]
                image[pos:pos+prefix]=stock[pos:pos+prefix]
                if image[pos:pos+BLOCK]==stock[pos:pos+BLOCK]:
                    raise AssertionError('no partial sector')
                break
            image[pos:pos+BLOCK]=stock[pos:pos+BLOCK]
        last=holdback(stock,image)
        count=0
        for pos in plan(stock,image,last):
            if pos==last: break
            image[pos:pos+BLOCK]=stock[pos:pos+BLOCK]
            count+=1
        # Confirm a late mutation outside the FAT prevents final publication.
        image[DATA]^=1
        try:
            stale=plan(stock,image,last)
            if next(stale)!=DATA: raise AssertionError('wrong repair')
            next(stale) # deliberately suppress the requested repair
        except ValueError as err:
            if str(err)!='readback before final sector': raise
        else: raise AssertionError('unrepaired data accepted')
        image[DATA]^=1
        last=holdback(stock,image)
        if list(plan(stock,image,last))!=[last]: raise AssertionError('not at final step')
        image[last:last+BLOCK]=stock[last:last+BLOCK]
        if sha256(image).hexdigest()!=cut['stock_volume_sha256'] or lab.file_hash(STOCK)!=STOCK_SHA:
            raise AssertionError('volume verification failed')
        return dict(cut=cut['interrupted_at'],different=total,old_mid_fat_equal=old_equal,
                    old_mid_sectors_remaining=left,new_mid_split=True,torn_prefix=prefix,replanned_before_final=count,
                    missing_write_blocked=True,full_volume=cut['stock_volume_sha256'],physical=False)


if __name__=='__main__':
    if not __debug__: raise RuntimeError('requires assertions')
    print(json.dumps({s:trial(s) for s in ('install','restore')},indent=2))

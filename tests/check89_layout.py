"""RBMedia isolation within a private .061 rollback overlay. Never write the journal or disk."""
from hashlib import sha256
from itertools import groupby
from struct import pack_into, unpack_from
from check88_live import paths, expected, read_sectors, mount, read_files, lab, v, ExitStack
from oasis88_package import TARGET
from audit_gd13my_oem_app import allocation_stats
from gates46_resume import Partition

DATA = 12288
END = 512002
BLOCKS = (78216449 + 511) // 512


def runs(chain):
    return [(q[0][1], len(q)) for _, items in groupby(enumerate(chain), key=lambda x:x[1]-x[0])
            if (q := list(items))]


def plan(original, start, mode):
    """Same first cluster, free bitmap, length and count of occupied clusters in both controls."""
    if mode=='restore90':
        # Only the two reviewed normal-menu rollback chains, in disposable RAM.
        prefix=[(244637,17763),(264448,51993),(316448,2339),(322420,1)]
        suffix=[(394624,27),(394752,941),(5,1501),(11480,1223),(14408,52),(14732,7102)]
        if (start!=322422 or len(original)!=BLOCKS or
            runs(original) not in (prefix+middle+suffix for middle in
                                   ([(322422,1501),(324892,68324)],[(323391,69825)]))):
            raise ValueError('different normal rollback')
        return list(range(start,start+BLOCKS))
    if mode not in ('linear','cuts','shift89','early89'):
        raise ValueError(mode)
    lengths=[n for _,n in runs(original)]
    assert len(lengths)==27 and len(original)==BLOCKS and 2<=start<=END-BLOCKS
    if mode=='linear':
        return list(range(start,start+BLOCKS))
    if mode=='shift89':
        # Keep all 26 breaks, but move the exit from the ninth run four MiB earlier.
        # Still beyond the last boot artwork and before the late reverse artwork.
        if lengths[8]!=68320 or lengths[-1]!=7454 or sum(lengths[:9])!=130952:
            raise ValueError('different rollback layout')
        lengths[8]-=8192
        lengths[-1]+=8192
    if mode=='early89':
        # Preserve all 27 extents, but concentrate the breaks *before* RC177.
        # Only three lengths differ. Every record byte and allocated cluster stays.
        if (lengths[1],lengths[8],lengths[26])!=(54905,68320,7454):
            raise ValueError('different rollback layout')
        lengths[1]=lengths[8]=128
        lengths[26]=BLOCKS-sum(lengths[:26])
        assert sum(lengths[:26])==22344<27149
    # Use the same physical order across fragmented controls.
    off=start
    mapping={}
    for i in [0]+list(range(26,0,-1)):
        mapping[i]=off
        off+=lengths[i]
    new=[c for i,n in enumerate(lengths) for c in range(mapping[i],mapping[i]+n)]
    assert sorted(new)==list(range(start,start+BLOCKS))
    assert [n for _,n in runs(new)]==lengths
    return new


def describe(fs,*,compact=False):
    entry=next(p for p in fs.walk.files() if p.casefold()==TARGET)
    parent=fs._get_dir_entry(entry.rsplit('/',1)[0])
    record=fs._get_dir_entry(entry)
    assert record.filesize==(9473084 if compact else 78216449)
    chain=list(fs.fs.get_cluster_chain(record.get_cluster()))
    assert len(chain)==len(set(chain))==(record.filesize+511)//512 and min(chain)>=2 and max(chain)<END
    return chain,bytes(record)[-32:],list(fs.fs.get_cluster_chain(parent.get_cluster()))


def relocate(image,parts,sectors,mode,reference):
    """Controls are only for a fixed virtual FAT32 geometry and a complete stock APP."""
    if not __debug__ or mode not in ('linear','cuts','shift89','early89','restore90','tail14') or len(reference)!=119:
        raise ValueError('unsupported layout fixture')
    lo,hi=parts[0]['lba']
    assert lo==lab.DISK_START_LBA+2048 and hi-lo+1==524288
    delta=sectors.copy()
    volume=Partition(image,(lo,hi),delta,True)
    with mount(image,parts,sectors,0) as fs:
        assert read_files(fs)==reference
        chain,entry,parent=describe(fs)
        old=set(chain)
        free=lambda c: c in old or fs.fs.fat[c]==0
        if mode=='tail14':
            from check_a011_r14_tail_control import plan as swap_tail
            new=swap_tail(chain)
        else:
            region=next(cs for ok,g in groupby(range(2,END),key=free)
                        if ok and len(cs:=list(g))>=BLOCKS)
            new=plan(chain,region[0],mode)
    sec=volume.sector
    b=sec(lo)
    assert unpack_from('<HBHB',b,11)==(512,1,3072,2) and unpack_from('<I',b,36)[0]==4608
    def write(k,data):
        assert 0<=k<=hi-lo and len(data)==512
        delta[lo+k]=bytes(data)
    def data(c):
        return DATA+c-2
    slots=[(data(c),j) for c in parent for j in range(0,512,32)
           if sec(lo+data(c))[j:j+32]==entry]
    (k,j),=slots
    m=bytearray(sec(lo+k))
    pack_into('<H',m,j+20,new[0]>>16)
    pack_into('<H',m,j+26,new[0]&65535)
    write(k,m)
    fat=bytearray(b''.join(sec(lo+i) for i in range(3072,7680)))
    assert all(fat[i*512:(i+1)*512]==sec(lo+7680+i) for i in range(4608))
    for c in chain:
        pack_into('<I',fat,c*4,0)
    for c,n in zip(new,new[1:]+[0x0fffffff],strict=True):
        pack_into('<I',fat,c*4,n)
    for i in range(4608):
        buf=fat[i*512:(i+1)*512]
        if sec(lo+3072+i)!=buf:
            for base in (3072,7680):
                write(base+i,buf)
    # Read from the original even if the old and new cluster ranges overlap.
    source=Partition(image,(lo,hi),sectors)
    for c,d in zip(chain,new,strict=True):
        write(data(d),source.sector(lo+data(c)))
    if mode=='tail14':
        assert new[0]==chain[0] and set(new)==old
        for lba in delta.keys()|sectors.keys():
            if not lo+3072<=lba<lo+DATA and lba-lo-DATA+2 not in old:
                assert delta.get(lba)==sectors.get(lba) or (lba==lo+k and sec(lba)==source.sector(lba))
    with mount(image,parts,delta,0) as fs:
        assert read_files(fs)==reference and describe(fs)[0]==new
    blob=b''.join(sec(i) for i in range(lo,hi+1))
    stats=allocation_stats(blob,END-2)
    assert not stats['unowned'] and not stats['bad']
    proof=dict(mode=mode,before=runs(chain),after=runs(new),parent_sector=k,
               sha256=sha256(blob).hexdigest(),files=len(reference),ownership=stats,
               allocation=sha256(bytes(x!=0 for x in memoryview(fat).cast('I'))).hexdigest())
    return delta,proof


def verify():
    js=paths('enhanced','branch-cold')
    with ExitStack() as stack:
        stack.enter_context(lab.hold(lab.STOCK,lab.MEDIA,js))
        image=v.AppPartitionOverlay(stack.enter_context(lab.MEDIA.open('rb')),
                                    stack.enter_context(lab.STOCK.open('rb')))
        parts,original=read_sectors(image,js)
        a,b=[relocate(image,parts,original,m,expected('full119')) for m in ('linear','cuts')]
        assert a[1]['allocation']==b[1]['allocation'] and a[1]['sha256']!=b[1]['sha256']
        assert a[1]['after'][0][0]==b[1]['after'][0][0]
        start=parts[0]['lba'][0]
        sectors={start+DATA+c-2 for c in range(*[a[1]['after'][0][0],a[1]['after'][0][0]+BLOCKS])}
        for i in set(a[0])|set(b[0]):
            if i not in sectors and not start+3072<=i<start+DATA:
                assert a[0].get(i)==b[0].get(i)
        for _,p in (a,b):
            print(p['mode'],p['after'][0],len(p['after']),p['allocation'],p['sha256'],p['ownership'])


if __name__=='__main__':
    verify()


MEDIA95='01d6e604e73f93543a7286a36a97f2db03e144c0761a2f60da23e9c70f8b2ba7'
# Ten additional .061 records requested by the AM -> DMB path in av95-4.
DMB95=(589,29,33,167,123,64,497,80,117,528)


def av_order(mode):
    if mode=='media95':
        order=av_order('boot')+list(DMB95)
        assert len(order)==len(set(order))==86
        return order
    if mode=='hot':return ()
    if mode not in ('front','boot'):raise ValueError('unknown ordering control')
    order=[178,177,674]
    if mode=='boot':
        import json
        from oasis88_package import DOC
        record=(DOC/'oasis89/compare89gc89ref-loader.json').read_bytes().replace(b'\r\n',b'\n')
        assert sha256(record).hexdigest()=='70be7b87abc039ac9eac272fc4cc231aa1b08319880fe10612c7699880bed60b'
        first=json.loads(record)['prior_image_order']
        assert len(first)==73
        order.extend(first)
    return order


def hot(image,parts,sectors,reference,*,mode='hot'):
    from oasis89_hot import reorder
    with mount(image,parts,sectors,0) as fs:
        assert read_files(fs)==reference
        chain,entry,parent=describe(fs)
        name,=[p for p in fs.walk.files() if p.casefold()==TARGET]
        data=fs.readbytes(name)
    proof={}
    if mode=='compact':
        from check89_artsize import pair
        from check89_loader import PACK
        from oasis89_native_gcf import native
        before,after=pair()
        assert after==data
        encoded,_=native(before,after)
        assert sha256(encoded).hexdigest()==PACK
        proof.update(encoded_sha=PACK,encoded_bytes=len(encoded),unused_tail=len(data)-len(encoded))
        # Causal control only. Keep the original directory, size and every FAT link.
        # No active record references this zero tail; it is not a proposed shipping format.
        out=encoded.ljust(len(data),b'\0')
    else:
        out=reorder(data,reference[TARGET].hex(),prefix=av_order(mode))
    # No changes to the FATs, spare bytes, directory, settings, or any other file.
    update=sectors.copy()
    src=Partition(image,parts[0]['lba'],sectors)
    changed=0
    for i,c in enumerate(chain):
        block=out[512*i:512*i+512]
        if block!=data[512*i:512*i+512]:
            k=parts[0]['lba'][0]+DATA+c-2
            previous=src.sector(k)
            assert previous[:len(block)]==data[512*i:512*i+512]
            update[k]=block+previous[len(block):]
            changed+=1
    revised={**reference,TARGET:sha256(out).digest()}
    with mount(image,parts,update,0) as fs:
        assert read_files(fs)==revised and describe(fs)==(chain,entry,parent)
    return update,dict(**proof,mode=mode,sectors=changed,source=reference[TARGET].hex(),
                       result=revised[TARGET].hex(),untouched=len(revised)-1),revised

"""OASIS .061 offline provenance. No FAT repair or mounting."""
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from,pack
from oasis27_results import PINS, CASES
from oasis27_post import STOCK, RUN, apply, mmap, orphan_sets, file_hash
from oasis27_analyze import LAB, PREPARED, records, DISK_START_LBA

DOC = Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis27'
FAT=3072*512
COPY=4608*512


def read_doc(name):
    return json.loads((DOC/(name+'.json')).read_bytes())


def follow(data,c):
    chain={}
    while 2<=c<512002 and c not in chain:
        chain[c]=unpack_from('<I',data,FAT+c*4)[0]&0xfffffff
        c=chain[c]
    return chain,c


def digest(data,clusters):
    h=sha256()
    for c in clusters:
        p=(12288+c-2)*512
        h.update(pack('<I',c))
        h.update(data[p:p+512])
    return h.hexdigest()


def investigate(recovery):
    if not __debug__:
        raise RuntimeError('Assertions required')
    if recovery:
        origin=RUN/CASES[1][0]
        trace='8b61d34c8a4f930be43215e52a2238f4a1f4ad51b40ee4d647d91ad98c3629b7'
        seeds=[(RUN/k/'writes.bin',v) for k,v in PINS]
        n=8
        retry=RUN/'side27-restore-interrupted'
        result=read_doc('recut')
        cut=result['cut']
    else:
        origin=LAB
        trace=read_doc('old')['trace']
        seeds=[PREPARED]
        n=3555
        retry=RUN/'retry27-3555'
        result=read_doc('post3555')
        cut=result['cut_hash']
    def checked(data,path,pin):
        assert file_hash(path)==pin
        apply(data,path)
        assert file_hash(path)==pin
    assert file_hash(STOCK)=='a975ae598b23b0d9071b303fe5c323e4fc13816d4a08597c63badb1cfc1aa197'
    with STOCK.open('rb') as f,mmap.mmap(f.fileno(),524288*512,access=mmap.ACCESS_COPY,
                                         offset=2048*512) as data:
        for path,pin in seeds:
            checked(data,path,pin)
        checked(data,origin/f'cut-{n}.bin',cut)
        at_cut=sha256(data).digest()
        assert data[FAT:FAT+COPY]==data[FAT+COPY:FAT+2*COPY]
        lost=orphan_sets(data,512000)
        h=digest(data,sorted(lost))
        checked(data,retry/'writes.bin',result['trace']['journal'])
        assert data[FAT:FAT+COPY]==data[FAT+COPY:FAT+2*COPY]
        after=orphan_sets(data,512000)
        assert len(lost)==(69809 if recovery else 68505)
        assert lost==after
        unchanged=digest(data,sorted(after))==h
    changes=[]
    with STOCK.open('rb') as f,mmap.mmap(f.fileno(),524288*512,access=mmap.ACCESS_COPY,
                                         offset=2048*512) as data:
        for path,pin in seeds:
            checked(data,path,pin)
        candidates=[]
        for tag in (b'OASNAV~1GCF',b'NFDNAVIGGCF'):
            pos=data.find(tag)
            while pos>=0:
                if not pos%32 and pos>=12288*512:
                    hi,lo,size=unpack_from('<H4xHI',data,pos+20)
                    head=(hi<<16)|lo
                    chain,end=follow(data,head)
                    candidates.append(dict(name=tag.decode(),pos=pos,head=head,size=size,
                                           count=len(chain),end=end,lost=len(lost.intersection(chain))))
                pos=data.find(tag,pos+1)
        source,=[v for v in candidates if v['lost']]
        assert source['lost']==len(lost)
        assert source['name']==('OASNAV~1GCF' if recovery else 'NFDNAVIGGCF')
        assert file_hash(origin/'oem.mmc')==trace
        with (origin/'oem.mmc').open('rb') as stream:
            for seq,lba,raw in records(stream):
                offset=(lba-DISK_START_LBA-2048)*512
                assert 0<=offset<=len(data)-len(raw)
                for item in candidates:
                    p=item['pos']
                    if offset<=p<offset+len(raw) and data[p:p+32]!=raw[p-offset:p-offset+32]:
                        changes.append([seq,item['name'],raw[p-offset],raw[p-offset:p-offset+32].hex()])
                data[offset:offset+len(raw)]=raw
                if seq==n:
                    break
        assert seq==n and sha256(data).digest()==at_cut
        assert [step for step,key,mark,_ in changes if mark==229 and key==source['name']]==[8 if recovery else 3147]
        assert unchanged
        return dict(cut=n,unowned=len(lost),same_members=True,unchanged_sectors=unchanged,
                    indexed_payload_sha256=h,entries=candidates,changes=changes)


def reserved():
    origin=RUN/'side27-install-applied'
    pin=read_doc('full')['trace']['trace']
    assert file_hash(origin/'oem.mmc')==pin
    changed=[]
    values=[0xffffff8]*2
    with (origin/'oem.mmc').open('rb') as stream:
        for seq,lba,raw in records(stream):
            pos=lba-DISK_START_LBA-2048
            for i,base in enumerate((3072,7680)):
                if pos<=base<pos+len(raw)//512:
                    value=unpack_from('<I',raw,512*(base-pos))[0]
                    if value!=values[i]:
                        changed.append([seq,base,values[i],value])
                        values[i]=value
    assert changed==[[3902,3072,0xffffff8,210132],[3903,7680,0xffffff8,210132]]
    return changed


if __name__=='__main__':
    print(json.dumps(dict(cuts=[investigate(i) for i in (False,True)],fat0=reserved()),indent=2))

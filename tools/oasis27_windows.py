"""Count file ownership gaps at completed MMC boundaries. No disk writes."""
import ctypes as ct
from audit_gd13my_oem_app import reachable_clusters
import mmap
import json
import sys
from collections import Counter
from struct import Struct
from oasis27_analyze import records, LAB, PREPARED, RUN, STOCK, file_hash, DISK_START_LBA
from oasis27_side import OUT
from oasis27_post import apply, fat32_inventory, allocation_stats

WORDS=Struct('<128I')


def count(data, k):
    return sum(bool(v&0xfffffff) for i,v in enumerate(WORDS.unpack(data))
               if 2<=128*k+i<=512001)


def examine(data, folder, samples, *, initial="equal_accounted"):
    assert fat32_inventory(data,2048)['data_clusters']==512000
    dll=ct.CDLL(str(OUT/'walk.dll'))
    uint=ct.c_uint32
    dll.observe.restype=ct.c_int
    dll.observe.argtypes=[ct.c_void_p,uint,ct.POINTER(uint),uint,uint,ct.POINTER(uint)]
    seen=(uint*512002)()
    out=(uint*3)()
    addr=ct.addressof(ct.c_byte.from_buffer(data))
    begin=3072
    def sector(i):
        return data[i*512:(i+1)*512]
    diff={i for i in range(4608) if sector(begin+i)!=sector(begin+4608+i)}
    used=sum(count(sector(begin+i),i) for i in range(4608))
    stats=Counter()
    first={}
    peak={}
    observations={}
    def check(n):
        code=dll.observe(addr,len(data),seen,len(seen),n+1,out)
        owned,mismatch,head=out
        if code:
            state='broken'
        elif mismatch:
            state='size'
        elif used!=owned:
            state='orphan'
        else:
            state='accounted'
        key=('split_' if diff else 'equal_')+state
        if n:
            stats[key]+=1
            first.setdefault(key,n)
        if not code:
            assert used>=owned
            if n and used-owned>peak.get(key,[0])[0]:
                peak[key]=[used-owned,n]
        if n in samples or n==0:
            observations[n]=[key,code,owned,used,mismatch,head]
            if not code and not mismatch and diff:
                assert sum(reachable_clusters(data,512000))==owned
            elif not code and not mismatch:
                independent=allocation_stats(data,512000)
                assert independent['owned']==owned and independent['unowned']==used-owned
        return key
    assert check(0)==initial
    with (folder/'oem.mmc').open('rb') as stream:
        for n,lba,raw in records(stream):
            pos=lba-DISK_START_LBA-2048
            if pos<0 or pos*512+len(raw)>len(data):
                raise ValueError('Outside pinned partition')
            for i in range(max(begin,pos),min(begin+4608,pos+len(raw)//512)):
                off=(i-pos)*512
                used+=count(raw[off:off+512],i-begin)-count(sector(i),i-begin)
            data[pos*512:pos*512+len(raw)]=raw
            for i in range(max(begin,pos),min(begin+9216,pos+len(raw)//512)):
                k=(i-begin)%4608
                if sector(begin+k)!=sector(begin+k+4608):
                    diff.add(k)
                else:
                    diff.discard(k)
            state=check(n)
    assert state=='equal_accounted' and not samples-observations.keys()
    assert allocation_stats(data,512000)['owned']==out[0]==used
    return dict(boundaries=n,counts=stats,first=first,peak_unowned_command=peak,samples=observations)


def run(mode):
    if not __debug__ or mode not in ('old','install','return'):
        raise RuntimeError('Require explicit trace')
    assert file_hash(STOCK)=='a975ae598b23b0d9071b303fe5c323e4fc13816d4a08597c63badb1cfc1aa197'
    seeds=[PREPARED]
    folder=LAB
    if mode!='old':
        pins=dict(line.split() for line in (OUT/'cycle.log').read_text().splitlines()
                  if line.startswith('side27-') and len(line.split())==2)
        names=['install-prepared']
        if mode=='return':
            names+=['install-applied','install-cold','return-prepared']
        seeds=[(RUN/('side27-'+k)/'writes.bin',pins['side27-'+k]) for k in names]
        folder=RUN/('side27-'+mode+'-applied')
        assert file_hash(folder/'writes.bin')==pins[folder.name]
    trace=file_hash(folder/'oem.mmc')
    with STOCK.open('rb') as f,mmap.mmap(f.fileno(),524288*512,access=mmap.ACCESS_COPY,
                                         offset=2048*512) as data:
        for path,pin in seeds:
            assert file_hash(path)==pin
            apply(data,path)
        result=examine(data,folder,{3554,3555} if mode=='old' else set())
    assert trace==file_hash(folder/'oem.mmc')
    return dict(mode=mode,trace=trace,seeds=[pin for _,pin in seeds],**result)


if __name__=='__main__':
    print(json.dumps(run(sys.argv[1]),indent=2))

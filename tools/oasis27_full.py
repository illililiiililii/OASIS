"""Read-only postmortem for the rejected 27C image. Never mounts a damaged FAT."""
from oasis27_analyze import analyze, RUN, STOCK, file_hash
from oasis27_post import mmap, apply, fat32_inventory, unpack_from, allocation_stats
from oasis27_side import NEW, OUT, load, app_files
from hashlib import sha256
import json


def inspect():
    if not __debug__:
        raise RuntimeError('Assertions required')
    root=RUN/'side27-install-applied'
    prepared=(RUN/'side27-install-prepared/writes.bin','a7c46168962a97b697801dbf75ef9782acd3b070b8083d8366dc770e6b1b487d')
    report=json.loads((root/'report.json').read_bytes())
    assert not report['requested_stage_passed']
    trace=analyze(root,[prepared])
    assert trace['trace']=='722bf3840f783b4ea989cdecafc9791940ff27960fcf865cab27287acc11da06'
    assert trace['journal']=='0a1b764ac9f883033de3e9e86168f012e6580d8efb673d0c424b7f8e573cbabf'
    api=list(map(json.loads,(root/'oem.allocation.jsonl').read_bytes().splitlines()))
    last=[x for x in api if x.get('kind')=='create'][-1]
    assert last['path'].lower()=='/diska'+NEW
    target=next(b for p,b in app_files(*load(OUT/'install/archive')) if p.lower()==NEW)
    assert sha256(target).hexdigest()=='badf25b37b67758dc74a0316ed14fe9e2683f0c9527f039c1b04c9b72248be3e'
    with STOCK.open('rb') as f,mmap.mmap(f.fileno(),524288*512,access=mmap.ACCESS_COPY,
                                         offset=2048*512) as data:
        apply(data,prepared[0])
        apply(data,root/'writes.bin')
        meta=fat32_inventory(data,2048)
        assert meta['fats_equal']
        try:
            allocation_stats(data,512000)
        except ValueError as exc:
            refusal=str(exc)
        else:
            raise AssertionError('Unexpected ownership pass')
        offset=data.find(b'OASNAV~1GCF')
        assert offset>=0 and not offset%32 and data.find(b'OASNAV~1GCF',offset+1)<0
        hi,lo,n=unpack_from('<H4xHI',data,offset+20)
        head=c=hi*65536+lo
        def fat(i):
            return unpack_from('<I',data,3072*512+4*i)[0]&0xfffffff
        seen=set()
        turns=[]
        prefix=0
        while 2<=c<512002 and c not in seen:
            seen.add(c)
            pos=(12288+c-2)*512
            if prefix==512*(len(seen)-1) and data[pos:pos+512]==target[prefix:prefix+512]:
                prefix+=512
            nxt=fat(c)
            if nxt!=c+1:
                turns.append([c,nxt])
            last_cluster=c
            c=nxt
        assert c==0 and last_cluster==210132 and [393215,3] in turns
        return dict(trace=trace,stop=report['stop'],last_create=last,
                    errors112=(root/'oem.serial.log').read_bytes().count(b'err:112'),
                    refusal=refusal,matching_fats=meta['fats_equal'],dir_size=n,expected_size=len(target),
                    head=head,traversed=len(seen),tail=last_cluster,turns=turns[:8],
                    free_below=sum(not fat(i) for i in range(2,393216)),
                    free_above=sum(not fat(i) for i in range(393216,512002)),
                    contiguous_matching_bytes=prefix)


if __name__=='__main__':
    print(json.dumps(inspect(),indent=2))

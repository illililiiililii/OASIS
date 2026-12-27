"""Compare stock-produced recovery preparation with the synthetic COW fork."""
from check88_live import lab,HOME,v,read_sectors
from oasis88_package import DOC
import json


def verify():
    if not __debug__:raise ValueError('assertions required')
    here=DOC/'oasis88'
    fixture=json.loads((here/'cycle88.json').read_bytes())['enhanced_restore']['fixture']
    actual=json.loads((here/'prepared.json').read_bytes())['prepared']
    assert fixture['marker']==actual['marker']=='01'
    with lab.MEDIA.open('rb') as m,lab.STOCK.open('rb') as a:
        parts,_=read_sectors(v.AppPartitionOverlay(m,a),[])
        start,last=parts[0]['lba']
        def delta(p,pin):
            assert lab.file_hash(p)==pin
            rows=lab.read_update_journal(p,parts)
            return {n-start:b for n,b in rows.items() if start<=n<=last}
        model=delta(HOME/'return88enhanced1/fixture.bin',fixture['pin'])
        oem=delta(HOME/'enhanced88a/restore-prepared/writes.bin',actual['pin'])
    assert sorted(oem)==sorted(model)==[3083,7691,12288,13795]
    assert all(oem[k]==model[k] for k in (3083,7691))
    diffs=[i-256 for i,(a,b) in enumerate(zip(oem[12288],model[12288],strict=True)) if a!=b]
    assert diffs==[11,14,15,16,17,18,19,22,23,24,25]
    assert oem[12288][256:267]==model[12288][256:267]==b'INSTALL A  '
    assert oem[12288][284:288]==model[12288][284:288]==bytes([1,0,0,0])
    assert oem[13795][0]==model[13795][0]==1
    tail=sum(a!=b for a,b in zip(oem[13795][1:],model[13795][1:],strict=True))
    assert tail==508
    print('FAT pair identical; changed directory offsets',diffs,'changed bytes beyond EOF',tail)


if __name__=='__main__':
    verify()

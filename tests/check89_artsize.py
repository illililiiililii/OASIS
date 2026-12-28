"""In-memory feasibility of preserving RBMedia while retaining the reviewed AV theme."""
from oasis88_package import (directory,read,OFFICIAL,OEM,app_files,load,TARGET,DOC,digest,PINS)
from oasis89_hot import SOURCE89
from oasis58_av import STOCK, AV_CAMERA_RESOURCES, AV_PROTECTED_SHOTS, bitmap_layout,index_layout
from oasis27_delta import resources
from hashlib import sha256
import zlib,json


def pair():
    root=directory('enhanced')
    assert __debug__ and digest(root/'manifest.json')==PINS['enhanced'][0]
    def member(files,key):
        block,=[value for path,value in app_files(*files) if path.casefold()==TARGET]
        assert len(block)==78216449 and sha256(block).hexdigest()==key
        return block
    return member(read(OEM/'GD13MY',OFFICIAL),STOCK),member(load(root/'USB/GD13MY'),SOURCE89)


def spans(before,after):
    idx,count,first,shots=index_layout(before)
    assert count==675 and before[:first]==after[:first]
    _,records=resources(before)
    for i,(start,old) in enumerate(records):
        end=start+len(old)
        if after[start:end]==old:continue
        lo,hi,*_=bitmap_layout(before,start)
        assert before[start:lo]==after[start:lo] and before[hi:end]==after[hi:end]
        guid=before[idx+20*i:idx+20*i+16]
        assert i not in AV_CAMERA_RESOURCES and all(guid not in shots[z] for z in AV_PROTECTED_SHOTS)
        yield i,start,lo,hi


def audit():
    before,after=pair()
    rows=list(spans(before,after))
    print('edits',len(rows),'near rear',[i for i,_,_,_ in rows if i in (177,178,674)])
    report=[]
    for block in (32768,1<<24):
        packed={}
        rebuilt=bytearray(before)
        n=0
        for i,_,start,end in rows:
            for a in range(start,end,block):
                b=min(end,a+block)
                raw=after[a:b]
                if before[a:b]==raw:continue
                key=sha256(raw).digest()
                if key not in packed:packed[key]=zlib.compress(raw,9)
                rebuilt[a:b]=zlib.decompress(packed[key])
                n+=1
        assert bytes(rebuilt)==after
        report.append(dict(block=block,entries=n,unique=len(packed),largest=max(map(len,packed.values())),
                           compressed=sum(map(len,packed.values())),max_picture=max(b-a for _,_,a,b in rows)))
    print(report)
    return report


def xor(a,b):
    if len(a)!=len(b):raise ValueError('length mismatch')
    return (int.from_bytes(a,'little')^int.from_bytes(b,'little')).to_bytes(len(a),'little')


def make():
    from oasis89_atlas import build,Atlas
    before,after=pair()
    rows=list(spans(before,after))
    packed=build(before,after,rows,xor)
    pin=sha256(packed).hexdigest()
    return before,after,Atlas(packed,pin)


def compare():
    from oasis89_atlas import HEADER, BLOCK, MAX
    from collections import Counter
    before,after,atlas=make()
    result=bytearray(before)
    for ident,(a,n,*_) in atlas.pictures.items():
        result[a:a+n]=atlas.select(ident,a,before[a:a+n],xor)
    assert bytes(result)==after and len(atlas.pictures)==646
    packed=atlas.data
    table=list(BLOCK.iter_unpack(packed[atlas.index:atlas.start]))
    base=sum((len(blob)+511)//512 for _,blob in app_files(*load(directory('enhanced')/'archive')))
    info=dict(input=STOCK,output=SOURCE89,pack_sha=sha256(packed).hexdigest(),
              images=len(atlas.pictures),block=MAX,rows=len(table),
              kinds=dict(Counter(['direct','xor','same'][k] for _,_,k in table)),
              largest=max(l for _,l,_ in table),pixels=sum(n for _,n,*_ in atlas.pictures.values())//2,
              metadata=atlas.start,total=len(packed),base_clusters=base,
              final_with_pack=base+(len(packed)+511)//512,unique=len({p for p,l,k in table if l}))
    return info


if __name__=='__main__':
    import sys
    if sys.argv[1:]==['--proof']:
        evidence=dict(raw=audit(),delta=compare())
        print(evidence['delta'])
        path=DOC/'oasis89/atlas89.json'
        data=(json.dumps(evidence,indent=2)+'\n').encode()
        if path.exists():assert path.read_bytes()==data
        else:
            with path.open('xb') as f:f.write(data)
    elif not sys.argv[1:]:audit()
    else:raise ValueError('no path or device parameters')

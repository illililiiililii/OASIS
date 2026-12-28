"""Recheck genuine .061 warning artwork, access to startup and marker dispatch in ARM."""
from hashlib import sha256
import json
from oasis48_manager import leaves,exercise,cases,pefile
from oasis88_package import DOC, OEM, app_files, load, directory, PINS, digest
from oasis89_basic import stock_consent, BACKGROUND, MANAGER
from gates46_resume import mount, read_files, Partition, stock
from check89_tail import entry
from check89_layout import DATA, END


def pair():
    def objects(root):
        return {p.casefold():b for p,b in app_files(*load(root/'GD13MY'))
                if p.casefold() in (MANAGER,BACKGROUND)}
    normal=objects(OEM)
    base=objects(directory('base')/'USB')
    org=normal[MANAGER]
    current=base[MANAGER]
    changed=stock_consent(org,current)
    assert len(normal[BACKGROUND])==len(base[BACKGROUND])==768070
    return normal,base,{MANAGER:changed,BACKGROUND:normal[BACKGROUND]}


def check():
    normal,base,updates=pair()
    f,b,r=[j[MANAGER] for j in (normal,base,updates)]
    op,bp,rp=[pefile.PE(data=z) for z in (f,b,r)]
    assert leaves(op)==leaves(rp) and leaves(bp)!=leaves(rp)
    assert len(b)==len(r) and rp.get_data(0x4c84,0x1730)==op.get_data(0x4c84,0x1730)
    assert bp.get_data(0xffdc,4)==rp.get_data(0xffdc,4)!=op.get_data(0xffdc,4)
    assert rp.get_data(0x7b000,1024)==bp.get_data(0x7b000,1024) and len(rp.get_data(0x7b000,1024))==1024
    rect,branch=exercise(r)
    assert (rect,branch)==exercise(f) and rect==[336,405,129,53]
    assert cases(f)['cases']==cases(r,pc_consent89=True)['cases']
    pins=json.loads((directory('base')/'installed.json').read_bytes())
    assert digest(directory('base')/'installed.json')==PINS['base'][1]
    for k,v in updates.items():
        assert sha256(base[k]).hexdigest()==pins[k] and sha256(normal[k]).digest()==stock()[k]
    return dict(hashes={k:sha256(v).hexdigest() for k,v in updates.items()},
                changes=sum(a!=z for a,z in zip(b,r)),rect=rect,dispatch=branch)


def overlay(image,parts,sectors,reference):
    _,_,updates=pair()
    pins=json.loads((DOC/'oasis89/basic.json').read_bytes())['hashes']
    assert {k:sha256(v).hexdigest() for k,v in updates.items()}==pins
    with mount(image,parts,sectors,0) as fs:
        assert read_files(fs)==reference
        table={k:entry(fs,k) for k in updates}
    original=Partition(image,parts[0]['lba'],sectors)
    revised=sectors.copy()
    expect=reference.copy()
    touched=set()
    for path,data in updates.items():
        fingerprint,chain,_=table[path]
        assert fingerprint==reference[path].hex() and len(chain)==(len(data)+511)//512
        for i,c in enumerate(chain):
            assert 2<=c<END and c not in touched
            touched.add(c)
            k=parts[0]['lba'][0]+DATA+c-2
            before=original.sector(k)
            block=data[512*i:512*i+512]
            if block!=before[:len(block)]:
                revised[k]=block+before[len(block):]
        expect[path]=sha256(data).digest()
    with mount(image,parts,revised,0) as fs:
        assert read_files(fs)==expect and all(entry(fs,k)[1:]==table[k][1:] for k in updates)
    return revised,dict(mode='basic',changes=pins),expect


if __name__=='__main__':
    if not __debug__:raise ValueError('checks required')
    blob=json.dumps(check(),indent=2)+'\n'
    f=DOC/'oasis89/basic.json'
    if f.exists():
        assert f.read_text()==blob
    else:
        with f.open('x',newline='\n') as out:out.write(blob)
    print(blob)

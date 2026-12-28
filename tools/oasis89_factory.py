"""PC-only .061 menu alternative. Preserve A010 input integration and all factory controls."""
from hashlib import sha256
from struct import unpack_from, pack_into
from patch_gd13my_settings import patch_navigation,patch_resources,MENU_RECT,MENU_BUTTON_ID,BUTTON_ID
from retheme_gd13my_gcf import index_layout,MAIN_CONTROLS,AA_CONTROL
from oasis88_package import identical_records

RECT=(295,413,210,53)  # nonzero y remainder preserves the exact .i30nav layout
PRIOR='7720bd3b575142e5c6b1be95cf918e903af6ac4d5e4cf1007f57b09a7b0a5485'


def code(stock,current,compiler,exports):
    if not __debug__ or sha256(current).hexdigest()!=PRIOR:
        raise ValueError('not the A010 basic PE')
    def build(rect):
        return patch_navigation(stock,compiler,native_projection=True,menu_rect=rect,exports_path=exports)
    prev,addr=build(MAIN_CONTROLS[AA_CONTROL][1])
    nxt,addr2=build(RECT)
    start=len(stock)
    assert start==4566016 and addr==addr2==0xc65000
    assert len(nxt)==len(prev) and prev[start:]==current[start:len(prev)]
    # Only five ARM immediates may differ. Other .i30nav code, regular imports,
    # home hooks and the newer input handler remain byte-identical.
    edits=[i for i,(a,b) in enumerate(zip(prev,nxt,strict=True)) if a!=b]
    assert len(edits)==8 and {addr+((i-start)&~3) for i in edits}=={
        0xc65198,0xc6519c,0xc651a0,0xc651ac,0xc651b4}
    out=bytearray(current)
    for i in edits:out[i]=nxt[i]
    return bytes(out)


def overlaps(a,b):
    x,y,w,h=a
    u,v,m,n=b
    return x<u+m and u<x+w and y<v+n and v<y+h


def resources(stock):
    if not __debug__:raise ValueError('enable verification')
    idx,n,_,orig=index_layout(stock)
    art=bytearray(patch_resources(stock))
    new_idx,count,_,shots=index_layout(art)
    assert new_idx==idx and count==n+6 and len(orig)==len(shots)
    for i,(old,new) in enumerate(zip(orig,shots,strict=True)):
        if i not in (45,91):
            assert new==old
            continue
        assert old[8:]==new[8:len(old)] and len(new)==len(old)+150
        assert unpack_from('<H',old,2)[0]+1==unpack_from('<H',new,2)[0]
        assert unpack_from('<I',new,len(old)+20)[0]==(MENU_BUTTON_ID if i==45 else BUTTON_ID)
    assert len(orig[45])==AA_CONTROL and unpack_from('<4h',shots[45],AA_CONTROL+12)==MENU_RECT
    # Restore native positions including the two mutually exclusive route states.
    for offset,(original,_) in MAIN_CONTROLS.items():
        if offset==AA_CONTROL:continue
        assert unpack_from('<4hI',orig[45],offset+12)==original
        if overlaps(RECT,original[:4]):raise ValueError('stock control overlap',offset)
    first=unpack_from('<I',art,20)[0]
    item=first+unpack_from('<I',art,44+20*45+16)[0]+AA_CONTROL
    assert art[item:item+150]==shots[45][-150:]
    pack_into('<4h',art,item+12,*RECT)
    compact=identical_records(bytes(art))
    assert unpack_from('<4h',index_layout(compact)[3][45],AA_CONTROL+12)==RECT
    return compact

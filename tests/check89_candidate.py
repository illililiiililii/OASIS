"""Does selective OEM installation change the FAT layout of the same enhanced files?"""
from oasis89_delta import HOME,CHANGES,OWNED,OFFICIAL,OEM,read,load,hashes,json,digest,identify,app_files
from check89_minimal import charge
from oasis88_package import TARGET,rear89_root
from oasis89_hot import PAIR89,REORDERED89

REPLACED=CHANGES|{TARGET,'/application/bgnavi.bmp','/application/bt/bthabigp.exe','/application/bt/dhabiggui_lit.gcf'}


def pair_inputs():
    root=rear89_root()
    assert __debug__ and root.resolve()==root
    assert tuple(digest(root/f) for f in ('manifest.json','installed.json'))==PAIR89
    pair=load(root/'USB/GD13MY')
    baseline=read(OEM/'GD13MY',OFFICIAL)
    new=hashes(pair)
    old=hashes(baseline)
    assert new==json.loads((root/'installed.json').read_bytes())
    assert len(new)==125 and len(old)==119 and new[TARGET]==REORDERED89
    assert new.keys()-old.keys()==OWNED and {k for k in old if new[k]!=old[k]}==REPLACED
    def amounts(data):
        return {n.lower():(len(blob)+511)//512 for n,blob in app_files(*data)}
    a,b=amounts(baseline),amounts(pair)
    assert len(a)==119 and set(b)==set(new)
    up={k:n for k,n in b.items() if k in REPLACED|OWNED}
    down={k:n for k,n in a.items() if k in REPLACED}
    assert len(up)==18 and len(down)==12 and sum(b[k] for k in OWNED)==5687
    left={k:n for k,n in b.items() if k not in OWNED}
    print(identify(pair),sum(a.values()),sum(b.values()),flush=True)
    proof=[charge(a,up),max(charge(b,{}),charge(left,down))]
    print(proof,flush=True)
    return pair,baseline,new,old,proof


UPSTREAM=('ba2a71aa40eeb7ec8f72bf6fec01381d3c958268debfb25f3cdbf63086be243b',
          'e9b040fd2be4bfdc34fb6c1032c4fe25844ab365e291f9f22d2a0e587a1db728')


def partial():
    from oasis89_delta import _stream_table
    pair,baseline,new,old,budget=pair_inputs()
    assert identify(pair)==UPSTREAM and budget==[323427,323403]
    arm=_stream_table(pair,REPLACED|OWNED,{})
    back=_stream_table(baseline,REPLACED,{})
    assert set(hashes(arm))==REPLACED|OWNED and old|hashes(arm)==new
    assert set(hashes(back))==REPLACED
    assert {k:v for k,v in (new|hashes(back)).items() if k not in OWNED}==old
    return ((arm,new),(back,old))


ARCHIVES=(('adfa4e18fed11b914f6fa4d33a05f9df2cc0557aa21871b5de5faa327cadf55e',
           'e16cc9dd60b02ebad957e09f0504f4f08a73455d451deb814f8ce01aff77ed7d'),
          ('a8904b983feafc6695b649219fce8656bcda8d89337a75ea92b717a687909db2',
           '89b6ecf36b84fe6b298c3f28196630356dbb4ebeea9d3fdd10568298e31af8fe'))
FOLDERS=tuple(HOME/('A010-select'+n+'pc-PC-HOLD') for n in ('18','12'))


# Retain enhanced89selectA as the frozen 3,000-second stop for the
# exact read-prefix comparison. Do not reuse it as an applied image.
WORK=HOME/'enhanced89selectW'
PINS=(('89d00ea9186560671f23cfe40bcd6667a39157cf3597c95ef619d12f6fba8425',PAIR89[1]),
      ('c93a5684c72cbd8ca64ce82f9f36763732c4f2de9c06acfb7dfc64b1bde4ddc0',
       '66f98f7f2ea82664df7d78948aab017f5d9923468d28f81c233814217475e259'))


if __name__=='__main__':
    import sys
    if sys.argv[1:]==['--pc-pair']:
        from check89_pair import stage
        stage(enhanced=True)
    elif not sys.argv[1:]:
        for blob,result in partial():print(identify(blob),list(map(len,blob)),len(result),flush=True)
    else:raise ValueError('no external target')

from pathlib import Path
import json,os
from hashlib import sha256
from oasis88_package import app_files,OEM,load,directory,DOC
from oasis89_factory import code,resources,RECT
from verify_gd13my_native_menu_gate import run_case,pefile,rom_exports
from test_ce_audio_preemption import CC
from check89_minimal import DEST,AFTER,SHORT,read

PREFIX='/application/navi/'
NAV=PREFIX+'gddnavi.exe'
GCF=PREFIX+'nfdnavigui_lit.gcf'
LCS=PREFIX+'lccode_korean_lit.lcs'
RSC=PREFIX+'resource.rsc'
EXPORTS=Path(os.environ['GD13MY_HOME_EXPORTS'])


def build():
    from oasis88_package import OFFICIAL
    if not __debug__:raise ValueError('assertions required')
    src={n.casefold():d for n,d in app_files(*read(OEM/'GD13MY',OFFICIAL)) if n.casefold() in (NAV,GCF,LCS,RSC)}
    base={n.casefold():d for n,d in app_files(*read(DEST/'USB/GD13MY',SHORT)) if n.casefold() in src}
    swap={NAV:code(src[NAV],base[NAV],CC,EXPORTS),GCF:resources(src[GCF]),LCS:src[LCS],RSC:src[RSC]}
    return base,swap


def check_touch(blob):
    image=pefile.PE(data=blob)
    table=rom_exports(EXPORTS)
    names={table[k]:k for k in ('GetTickCount','GetFileAttributesW','GetProcAddressW','DispatchMessageW')}
    # The home extension has its own import table. A dict keyed only by
    # ordinal would bind the last descriptor and strand the original slot.
    imports={symbol:[row.address for dll in image.DIRECTORY_ENTRY_IMPORT
                     if dll.dll.lower()==b'coredll.dll' for row in dll.imports if row.ordinal==ordinal]
             for ordinal,symbol in names.items()}
    assert all(imports.values())
    x,y,w,h=RECT
    assert len(imports)==4
    release=(400,440)
    passed=[]
    def check(seq,launch):
        events=[(kind,1000+30*i,*point) for i,(kind,point) in enumerate(seq)]
        c=run_case(image,imports,events,{})
        assert c.get('LoadLibraryW',0)==int(launch),(events,c)
        passed.append([events,launch])
    for point in ((x,y),(x+w-1,y+h-1),(400,440),(x-1,y),(x,y-1),(x+w,y),(x,y+h),(272,390),(553,401)):
        ok=x<=point[0]<x+w and y<=point[1]<y+h
        check([(513,point),(514,point)],ok)
    check([(514,release)],False)
    for kind in (512,31,533):
        check([(513,release),(kind,(100,410)),(514,release)],False)
    return passed


def report():
    base,swap=build()
    checks=check_touch(swap[NAV])
    before,after=[{k:[len(v),sha256(v).hexdigest()] for k,v in data.items()} for data in (base,swap)]
    return dict(before=before,after=after,rect=RECT,checks=checks)


if __name__=='__main__':
    proof=report()
    print(proof['after'],len(proof['checks']))
    p=DOC/'oasis89'/'factory89arm.json'
    b=(json.dumps(proof,indent=2)+'\n').encode()
    if p.exists():assert b==p.read_bytes()
    else:
        with p.open('xb') as f:f.write(b)

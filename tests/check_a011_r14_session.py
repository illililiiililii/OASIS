"""Match both local payloads to the closed ARM test build. No physical phone or persistent enrollment."""
import json
import sys
from check_a011_readback import R14,PROFILES,folder,record,read,app_files
from check_a011_r14 import DRIVER,PIN,OWNER,checksum,check_driver,evidence
from check_a011_source import installed_r14
from check_a011_owned_session import overlap,emu,fixed_peer,reference
from check_a011_wave_boundary import Boundary
from check89_clockarm import compare_site
import pefile


def main():
    if not __debug__ or sys.argv[1:]:raise ValueError('fixed isolated R14 only')
    _,modules=evidence()
    assert PIN==modules['i30usb.dll']
    for profile in PROFILES:
        spec=record(profile,R14)
        pair=read(folder(profile,R14)/'USB/GD13MY',tuple(spec['archive']))
        check_driver(profile,pair)
        raw,=[v for k,v in app_files(*pair) if k.casefold()==DRIVER]
        assert checksum(raw)==spec['files'][DRIVER]==PIN and raw.count(OWNER)==1
    frames=tuple(emu.stress_frames(30,12,motion=True))
    with fixed_peer(frames) as motion:assert motion==reference('r13-switch-auth')['session']['motion']
    seen=[]
    def session(path,files,ctx):
        seen.append(overlap(frames,path,files,ctx))
    with installed_r14('Route205Packet',exercise=session) as (_,_,dll):
        assert len(seen)==1 and dll.count(OWNER)==1 and checksum(dll)!=PIN
        with pefile.PE(data=dll) as pe:
            assert compare_site(pe,worker194=True,r13=True,owned=True)[0]==0x578c
            assert Boundary(pe,lambda:0,r13=True,owned=True).call==0x21368
            for options in ({'r13':True},{'r13':True,'attach':True}):
                try:Boundary(pe,lambda:0,**options)
                except ValueError:continue
                raise AssertionError('crossed observer')
    return dict(version=R14,physical=False,phone=False,release=False,installed=False,
                public_driver=PIN,session=seen[0],identity='temporary laboratory',profiles=list(PROFILES))


if __name__=='__main__':
    from contextlib import redirect_stdout
    with redirect_stdout(sys.stderr):result=main()
    print(json.dumps(result,indent=2,allow_nan=False))

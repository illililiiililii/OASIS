"""A011-R14: two fixed local PC-HOLD paths. No field installer or device writes."""
from pathlib import Path
import json
import subprocess
import sys
from check_a011_pair import (R13,R14,HOME,PROFILES,OEM,OFFICIAL,PROJECTION_PIN,folder,digest,
                             checksum,read,assemble,stage,inventory,disk_usage,check_delta,hashes,
                             RADIO,interface,SYMBOLS,AAC,verify_handoff,PREFIX)
from check_a011_r14 import receiver,check_driver,DRIVER,PIN,record
from check_a011_r14_warning import DISPATCH_PIN


def compress_empty(path):
    # Avoid changing flags on old maps, any existing file, or a parent directory.
    allowed={HOME/f'{R14}-{p}-{suffix}' for p in PROFILES for suffix in ('cycle1','cycle2','PC-HOLD')}
    if not __debug__ or path not in allowed or path.resolve(strict=True)!=path or any(path.iterdir()):
        raise ValueError('require new, empty, private virtual test folder')
    subprocess.run(['compact.exe','/C','/Q',str(path)],check=True,stdout=subprocess.PIPE)
    if not path.stat().st_file_attributes & 2048:raise ValueError('NTFS compression unavailable')


def prep():
    if not __debug__ or any(folder(p,R14).exists() for p in PROFILES):
        raise ValueError('only unused R14 PC destinations')
    src=Path(__file__).resolve().parents[1]/'src/ce/ce_aa_projection.c'
    assert checksum(src.read_bytes().replace(b'\r\n',b'\n'))==PROJECTION_PIN[R14]
    assert disk_usage(HOME).free>(16<<30)+(390<<20)
    shared,report=receiver()
    assert report['sizes']['i30usb.dll']==254976
    interface(shared[AAC],SYMBOLS['i30lc50.dll'])
    verify_handoff(shared[PREFIX+'i30nav.dll'],R14)
    original=read(OEM/'GD13MY',OFFICIAL)
    jobs={}
    for profile in PROFILES:
        prior=record(profile,R13)
        old=folder(profile,R13)/'installed.json'
        assert old.resolve(strict=True)==old and digest(old)==prior['pins'][1]
        before=json.loads(old.read_bytes())
        pair,after,meta=assemble(profile,original,shared,R14)
        check_driver(profile,pair)
        updates={DRIVER:PIN}
        if profile=='enhanced':updates[RADIO]=DISPATCH_PIN
        assert after==before|updates and hashes(original)|hashes(pair)==after
        check_delta(R14,profile,prior,json.loads(json.dumps(meta)),{k for k in before if before[k]!=after[k]})
        assert meta['stages']==prior['stages'] and meta['owned_clusters']==5724
        assert meta['restored_inventory']==119
        jobs[profile]=(pair,after,meta)
    return jobs,report


def documented(name,pin):
    from check_a011_readback import DOC
    path=DOC/'oasis91'/('a011-r14-'+name+'.json')
    raw=path.read_bytes().replace(b'\r\n',b'\n')
    if checksum(raw)!=pin:raise ValueError('unexpected rehearsal receipt')
    return json.loads(raw)


def stage_verified():
    trial=documented('dispatch2232','2eb20479c2295ddc6514d5009f40cd1eb46c3ee8edbb2227fc9474c6d5519369')
    if (trial['trial']!='2232' or trial['physical'] or trial['release'] or not trial['route']['returned']
            or not trial['route']['aa_return'] or not trial['route']['same_session']
            or not all(trial['route']['camera'][str(n)]['ok'] for n in (8,64))
            or len(trial['transitions'])!=1 or not trial['transitions'][0]['complete']):
        raise ValueError('refuse partial camera field')
    receipt=documented('dispatch-pair','12c0bb64e6dc870913774245a0a76da08439512f43f185e4da6cb1228d72a7cb')
    jobs,report=prep()
    assert report['composition']==receipt['source']
    assert json.loads(json.dumps({p:v[2] for p,v in jobs.items()}))==receipt['profiles']
    source=inventory(OEM)
    profiles={}
    for p,(pair,expected,meta) in jobs.items():
        assert disk_usage(HOME).free>(16<<30)+(180<<20)
        profiles[p]=meta|stage(p,pair,expected,source,R14)
    return dict(version=R14,physical=False,release=False,virtual_install_verified=False,
                receiver=report,profiles=profiles)


def main():
    if __debug__ and sys.argv[1:]==['--stage-pc-hold']:return stage_verified()
    if not __debug__ or sys.argv[1:]!=['--preflight']:raise ValueError('offline assembly only')
    jobs,report=prep()
    return dict(version=R14,physical=False,release=False,installed=False,staged=False,
                profiles={k:v[2] for k,v in jobs.items()},source=report['composition'])


if __name__=='__main__':print(json.dumps(main(),indent=2,allow_nan=False))

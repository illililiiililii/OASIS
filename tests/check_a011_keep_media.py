"""R13 safety feasibility: exclude stock RBMedia in both directions. No CE or output kit."""
from hashlib import sha256
from struct import unpack_from
import json
import sys

from check_a011_readback import record,DOC
from check_a011_pair import (R13,OEM,OFFICIAL,folder,selection,read,app_files,hashes,
                             sizes,budget,TARGET,OWNED,digest,_stream_table)
from check180_notice import opaque,repack,PACK,candidate,occupied,SIZE
from oasis88_package import directory,load,PINS
from oasis89_hot import index_layout,SOURCE89
from oasis92_notice import PINS as ART
from oasis91_rear import MEDIA95


def resources(data):
    index,count,head,_=index_layout(data)
    if count!=675:raise ValueError('unexpected directory')
    ranges=[]
    records=[]
    for i in range(count):
        entry=index+20*i
        a=head+unpack_from('<I',data,entry+16)[0]
        if data[a:a+3]!=b'RC\x01':raise ValueError('missing record')
        b=a+7+unpack_from('<I',data,a+3)[0]
        ranges.append((a,b))
        records.append((data[entry:entry+16],sha256(memoryview(data)[a:b]).digest()))
    pos=head
    for a,b in sorted(ranges):
        if a!=pos or b>len(data):raise ValueError('overlap or gap')
        pos=b
    if pos!=len(data):raise ValueError('unclaimed suffix')
    return records


def image(pair,pin):
    item,=(v for k,v in app_files(*pair) if k.casefold()==TARGET)
    assert sha256(item).hexdigest()==pin
    return item


def overhead():
    prior=json.loads((DOC/'oasis91/notice180-arm.json').read_bytes())
    root=directory('enhanced')
    assert root.resolve(strict=True)==root and digest(root/'installed.json')==PINS['enhanced'][1]
    art=opaque(image(load(root/'USB/GD13MY'),SOURCE89))
    Fused,control,_,_=candidate()
    data=repack(control,art)
    probe=Fused.probe.replace(f'AV99_BYTES={SIZE}',f'AV99_BYTES={len(data)}')
    assert sha256(probe.encode()).hexdigest()==prior['compiled_probe']
    assert sha256(data).hexdigest()==PACK==prior['matched']['pack']
    assert sha256(art).hexdigest()==ART[SOURCE89]==prior['matched']['output']
    parts=occupied(probe)
    return resources(art),dict(pack=PACK,pack_bytes=len(data),arm_probe=parts,
        protected=prior['matched']['protected'],extra_clusters=(len(data)+511)//512+(sum(parts.values())+511)//512)


def stages(old,delta,back):
    current=old|delta
    retained={k:v for k,v in current.items() if k not in OWNED}
    return dict(install=budget(old,delta),before_release=budget(current,{}),
                no_release=budget(current,back),conditional_restore=budget(retained,back))


def run():
    if not __debug__ or sys.argv[1:]:raise ValueError('fixed R13 PC rehearsal only')
    art,extra=overhead()
    meta=record('enhanced',R13)
    _,roots,_,archives,changed=selection(True)
    plan=[]
    for root,pins,archive in [(folder('enhanced',R13),meta['pins'],meta['archive']),
                              (roots[1],meta['rollback_pins'],archives[1])]:
        assert root.resolve(strict=True)==root
        assert [digest(root/file) for file in ('manifest.json','installed.json')]==pins
        plan.append(read(root/'USB/GD13MY',tuple(archive)))
    up,down=plan
    original=read(OEM/'GD13MY',OFFICIAL)
    stock=hashes(original)
    assert len(stock)==119 and TARGET in changed and len(changed)==12
    installed=stock|hashes(up)
    assert installed==json.loads((folder('enhanced',R13)/'installed.json').read_bytes())
    assert hashes(down)=={k:stock[k] for k in changed}
    assert resources(image(up,ART[MEDIA95]))==art
    oem=resources(image(original,stock[TARGET]))
    assert all(oem[k]==art[k] for k in extra['protected']) and 674 in extra['protected']
    assert oem[674][1].hex()=='0b4b670f904569506ccb5268d1af70bd1c86962ec1859835191709acfbdc614b'
    old=sizes(original)
    assert stages(old,sizes(up),sizes(down))==meta['stages']
    keep=changed-{TARGET}
    forward=_stream_table(up,keep|OWNED,{})
    back=_stream_table(down,keep,{})
    write,undo=map(hashes,(forward,back))
    assert write.keys()==keep|OWNED and undo.keys()==keep
    assert stock|write==installed|{TARGET:stock[TARGET]}
    assert {k:v for k,v in (stock|write|undo).items() if k not in OWNED}==stock
    projection=stages(old,sizes(forward),sizes(back))
    # Charge the extra bytes for the whole interval. No credit for early deletion of the overlay.
    residual={k:v['margin']-extra['extra_clusters'] for k,v in projection.items()}
    return dict(version=R13,physical=False,virtual_ce=False,release=False,package_written=False,
                consumer_integrated=False,assumes_existing_container=True,stock_members=len(stock),
                untouched=len(stock)-len(keep),changed_members=[len(write),len(undo)],
                matched_by_id=len(art),stock_artwork674=oem[674][1].hex(),media_clusters=old[TARGET],
                saved_archive_bytes_before_overlay=[sum(map(len,a))-sum(map(len,b))
                                                    for a,b in zip(plan,(forward,back),strict=True)],
                isolated=extra,before_overlay=projection,margin_after_pack_and_probe=residual)


if __name__=='__main__':print(json.dumps(run(),indent=2))

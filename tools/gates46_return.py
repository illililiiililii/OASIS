"""Offline .061 only. Branch from the three immutable OASIS 42 A009 journals."""
import json
import os
import sys
from pathlib import Path
from shutil import copyfile
from hashlib import sha256
from gates45_check import baseline
from gates45_package import EXTRA, RB, META, host_files, LAB
from oasis40_cycle import FOLLOW_JOURNALS, FOLLOW_ROOT, FOLLOW_PINS, FOLLOW_DEST, lab
from av9_inventory import snapshot
from oasis29_explorer import ROM_SHA256

HOME = lab.WORK/'astra46'
ROOT = HOME/'APP-return45-PC-HOLD'
STEPS = ('prepared','applied','cold')


def setup():
    assert __debug__ and HOME.resolve()==HOME and lab.disk_usage(HOME).free>14*1024**3
    assert lab.file_hash(lab.OPS)=='87ec907c7a2a806027b77f9e493d8f1b955c54ce88f63e5bbdb8fd4de0e9a302'
    assert lab.file_hash(lab.CLOCK)=='de47267a41d852c35871f4c6b45e0b4e4789f7e4c1915a2f584126e0540656e5'
    assert lab.file_hash(lab.RESTORE_UI)=='9ea90acc2516045740071487acda4f0ddc8c6a5b469861d81bf96c3c49632ad9'
    rom=lab.BUILD.parent/'firmware/extracted/GD13MY/BSP/0002dfc7_kernel'
    assert lab.file_hash(rom)==ROM_SHA256
    os.environ.update(GD13MY_CLOCK_DLL=str(lab.CLOCK),GD13MY_OBSERVE_ROOT_STORE='1',
                      GD13MY_LOCAL_ROM=str(rom))
    inventory=baseline()['rollback']
    raw=json.dumps(dict(files=inventory),sort_keys=True,indent=2).encode()
    lab.MANIFEST[ROOT]=sha256(raw).hexdigest()
    if not ROOT.exists():
        factory=host_files(lab.OEM)
        patch=host_files(LAB/'review2/overlay')
        assert set(patch)==set(META) and inventory.keys()==factory.keys()
        ROOT.mkdir()
        for key,original in factory.items():
            path=ROOT/'USB'/original.relative_to(lab.OEM)
            path.parent.mkdir(parents=True,exist_ok=True)
            copyfile(patch.get(key,original),path)
        (ROOT/'manifest.json').write_bytes(raw)
    lab.verify_stage(ROOT)
    return [(FOLLOW_ROOT/('cycle-A009/install-'+step)/'writes.bin',pin)
            for step,pin in zip(STEPS,FOLLOW_JOURNALS,strict=True)]


def read_disk(journals):
    with lab.STOCK.open('rb') as f:
        parts=lab.disk_partition_ranges(f.read(512))
        f.seek(2048*512)
        data=bytearray(f.read(524288*512))
    first,last=parts[0]['lba']
    assert first==lab.DISK_START_LBA+2048 and last-first+1==524288
    for path,pin in journals:
        assert lab.file_hash(path)==pin
        for lba,sector in lab.read_update_journal(path,parts).items():
            if first<=lba<=last:
                start=(lba-first)*512
                data[start:start+512]=sector
    return data


def verify(journals):
    # The 119-member stock archive explicitly includes RBMedia. Measure
    # placement separately from FAT ownership and the content of every file.
    h=baseline()
    official={p:bytes.fromhex(x['sha256']) for p,x in h['stock_app'].items()}
    assert len(official)==119 and not EXTRA.intersection(official)
    with lab.hold(lab.STOCK,lab.MEDIA,journals):
        return snapshot(read_disk(journals),'rollback',official,{})


def run(name):
    assert name.isalnum()
    journals=setup()
    lab.RUN=HOME/name
    lab.RUN.mkdir()
    before=lab.inspect(journals,candidate=FOLLOW_DEST/'USB/GD13MY',archive_pins=FOLLOW_PINS)
    assert before['members']==123
    print('Initial RB',before['resources'][RB]['first'],flush=True)
    for stage in STEPS:
        label='restore-'+stage
        lab.phase(label,journals,None if stage=='cold' else stage,ROOT,restore=True)
        if stage!='prepared':
            result=verify(journals)
            (lab.RUN/(label+'.json')).write_text(json.dumps(result,indent=2))
            print(label,result['members'],result['resources'][RB]['first'],flush=True)
    lab.verify_stage(ROOT)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    run(*sys.argv[1:])
